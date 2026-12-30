"""Depth's real-estate pieces, drawn here: price cards, a floor plan in 3D, and one frame split between two places.

Each is a BGRA layer that stands behind the presenter, in the real room. They carry only words that were spoken.
"""
import re

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from . import depth_crane, depth_house, depth_plot, depth_tower
from .depth_polish import polish
from .schema import ROOT

W, H = 1080, 1920
NIGHT, CREAM, BLUE, RED = (9, 18, 30), (250, 250, 252), (61, 151, 245), (226, 74, 62)
SPLIT = (940, 540)


def ease(x):
    x = float(np.clip(x, 0, 1))
    return 1 - (1 - x) ** 3


def font(text, size, weight=800):
    if re.search("[\u0900-\u097F]", text):
        return ImageFont.truetype(str(ROOT / "assets" / "fonts" / "Mukta-ExtraBold.ttf"), size)
    f = ImageFont.truetype(str(ROOT / "assets" / "fonts" / "InterTight.ttf"), size)
    f.set_variation_by_axes([weight if a["name"] in (b"Weight", "Weight") else a["default"] for a in f.get_variation_axes()])
    return f


def fitted(d, text, size, room, weight=800):
    f = font(text, size, weight)
    while size > 22 and d.textlength(text, font=f) > room:
        size -= 2
        f = font(text, size, weight)
    return f


def sprite(im):
    return cv2.cvtColor(np.array(im), cv2.COLOR_RGBA2BGRA)


def price_card(title, line):
    w, h = 500, 160
    im = Image.new("RGBA", (w, h))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, w - 1, h - 1), 34, fill=CREAM + (250,))
    d.ellipse((24, 42, 100, 118), fill=BLUE)
    d.line((44, 82, 58, 98, 84, 66), fill=CREAM, width=9, joint="curve")
    d.text((130, 62 if line else 80), title, font=fitted(d, title, 46, w - 150), fill=NIGHT, anchor="lm")
    if line:
        d.text((130, 112), line, font=fitted(d, line, 32, w - 150, 500), fill=(84, 96, 114), anchor="lm")
    return sprite(im)


def chip(text):
    probe = ImageDraw.Draw(Image.new("L", (1, 1)))
    f = fitted(probe, text, 42, 330, 700)
    w = int(probe.textlength(text, font=f)) + 108
    im = Image.new("RGBA", (w, 96))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, w - 1, 95), 48, fill=CREAM + (255,))
    d.ellipse((30, 34, 58, 62), fill=BLUE)
    d.text((76, 48), text, font=f, fill=NIGHT, anchor="lm")
    return sprite(im)


def iso(x, y, z):
    return ((x - y) * .866, (x + y) * .5 - z)


def box(d, at, x, y, w, dp, h, top, left, right, edge=None):
    def p(a, b, c):
        u, v = iso(a, b, c)
        return at[0] + u, at[1] + v
    for pts, fill in (([p(x, y + dp, 0), p(x + w, y + dp, 0), p(x + w, y + dp, h), p(x, y + dp, h)], left),
                      ([p(x + w, y, 0), p(x + w, y + dp, 0), p(x + w, y + dp, h), p(x + w, y, h)], right),
                      ([p(x, y, h), p(x + w, y, h), p(x + w, y + dp, h), p(x, y + dp, h)], top)):
        d.polygon(pts, fill=fill, outline=edge)


def floor_plan():
    im = Image.new("RGBA", (760, 560))
    d = ImageDraw.Draw(im)
    at = (340, 110)
    box(d, (at[0], at[1] + 14), 0, 0, 470, 380, 14, (236, 229, 214, 255), (150, 138, 116, 255), (184, 172, 148, 255))
    walls = [(0, 0, 470, 16), (0, 0, 16, 380), (200, 0, 14, 170), (200, 230, 14, 150), (0, 190, 110, 14), (214, 170, 120, 14),
             (400, 170, 70, 14), (454, 0, 16, 380), (0, 364, 470, 16)]
    for x, y, w, h, colour in ((16, 16, 184, 174, (196, 150, 98)), (214, 16, 240, 154, (120, 164, 176)),
                               (16, 204, 184, 160, (204, 190, 160)), (214, 184, 240, 180, (168, 126, 88))):
        d.polygon([(at[0] + u, at[1] + v) for u, v in (iso(x, y, 0), iso(x + w, y, 0), iso(x + w, y + h, 0), iso(x, y + h, 0))],
                  fill=colour + (255,))
    pieces = [(*p, 96) for p in walls] + [(40, 40, 96, 120, 34), (260, 40, 130, 56, 30), (60, 240, 60, 90, 44), (270, 250, 130, 60, 36)]
    for x, y, w, h, z in sorted(pieces, key=lambda v: v[0] + v[1]):
        wall = z == 96
        box(d, at, x, y, w, h, z, *(((250, 246, 236, 255), (176, 162, 136, 255), (212, 200, 176, 255)) if wall else
                                     ((226, 88, 66, 255), (142, 48, 36, 255), (180, 66, 50, 255))))
    return sprite(im)


def stamp(text):
    probe = ImageDraw.Draw(Image.new("L", (1, 1)))
    text = text.upper()
    f = fitted(probe, text, 130, 800, 900)
    w, h = int(probe.textlength(text, font=f)) + 90, f.size + 90
    im = Image.new("RGBA", (w, h))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((5, 5, w - 6, h - 6), 26, fill=(255, 255, 255, 235), outline=RED, width=12)
    d.text((w / 2, h / 2), text, font=f, fill=RED, anchor="mm")
    return sprite(im)


def tick_row(text, done):
    im = Image.new("RGBA", (660, 108))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, 659, 107), 30, fill=CREAM + (248,))
    d.ellipse((24, 24, 84, 84), fill=BLUE if done else (206, 214, 228))
    if done:
        d.line((38, 56, 50, 68, 72, 42), fill=CREAM, width=8, joint="curve")
    d.text((106, 54), text, font=fitted(d, text, 44, 530, 700), fill=NIGHT, anchor="lm")
    return sprite(im)


def up(t, delay, length=.4):
    return ease((t - delay) / length)


def draw(row, since, hair, cache, stick, pictures):
    """The layer for this moment. `pictures` are the two sides of a split, already cut to SPLIT."""
    canvas = np.zeros((H, W, 4), np.uint8)
    out = min(1.0, max(0.0, (row["stop"] - row["start"] - since) / .25))
    spec = row["spec"]

    def made(key, make):
        if key not in cache:
            cache[key] = make()
        return cache[key]

    def put(img, cx, cy, p, scale=1.0, turn=0.0, shadow=True):
        if p <= 0:
            return
        h, w = img.shape[:2]
        k = scale * (.8 + .2 * p + .04 * np.sin(np.pi * p))
        c, s = np.cos(np.radians(turn)), np.sin(np.radians(turn))
        corners = np.float32([(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)]) * k
        quad = corners @ np.float32([[c, s], [-s, c]]) + (cx, cy + 50 * (1 - p))
        stick(canvas, img[..., :3], np.float32(quad), out * min(1.0, p * 2), img[..., 3], halo=8, shadow=shadow)

    if row["tool"] == "build":  # two buildings are built behind the presenter, one at each side
        long = float(np.clip(row["stop"] - row["start"] - .7, 1.4, 2.6))
        base = float(np.clip(hair + 270, 700, 1150))  # high enough that they stand clear of the shoulders and the chair
        big, small = min(1.0, base / 1000), min(.85, base / 1080)
        for x, y, scale, kw in ((0, base - 990 * big, big, dict(floors=13, turn=.55)),
                                (W - 405 * small / .85, base - 960 * small, small, dict(floors=12, turn=-.5, with_crane=False, late=.2, width=3.8))):
            img = polish(depth_tower.draw(since, long=long, **kw))
            w, h = int(depth_tower.W * scale), int(depth_tower.H * scale)
            stick(canvas, img[..., :3], np.float32([(x, y), (x + w, y), (x + w, y + h), (x, y + h)]), out * min(1.0, since * 5),
                  img[..., 3], halo=9, shadow=True)
    elif row["tool"] == "plot":  # one plot, turning all the way round, above the head
        img = polish(depth_plot.draw(since, long=float(np.clip(row["stop"] - row["start"], 3.0, 6.0))))
        scale = float(np.clip((hair - 60) / 480, .9, 1.45))
        w, h = int(depth_plot.W * scale), int(depth_plot.H * scale)
        x, y = (W - w) / 2, max(60.0, hair + 60 - h)
        stick(canvas, img[..., :3], np.float32([(x, y), (x + w, y), (x + w, y + h), (x, y + h)]), out * min(1.0, since * 5),
              img[..., 3], halo=9, shadow=True)
    elif row["tool"] == "crane":  # it carries a box a quarter turn, above the head
        img = polish(depth_crane.draw(since, long=float(row["stop"] - row["start"]) - .3))
        scale = float(np.clip((hair + 40) / 640, .9, 1.3))
        w, h = int(depth_crane.W * scale), int(depth_crane.H * scale)
        x, y = (W - w) / 2, max(50.0, hair + 110 - h)
        stick(canvas, img[..., :3], np.float32([(x, y), (x + w, y), (x + w, y + h), (x, y + h)]), out * min(1.0, since * 5),
              img[..., 3], halo=9, shadow=True)
    elif row["tool"] == "house":  # a bungalow built above the head, its sides showing past the shoulders
        img = polish(depth_house.draw(since))
        scale = float(np.clip((hair + 200) / 640, 1.0, 1.2))
        w, h = int(depth_house.W * scale), int(depth_house.H * scale)
        x, y = (W - w) / 2, max(40.0, hair + 190 - h)
        stick(canvas, img[..., :3], np.float32([(x, y), (x + w, y), (x + w, y + h), (x, y + h)]), out * min(1.0, since * 5),
              img[..., 3], halo=9, shadow=True)
    elif row["tool"] == "stamp":
        p = up(since, 0, .22)
        put(made("stamp", lambda: stamp(spec["labels"][0])), W / 2, float(np.clip(hair - 170, 260, 620)), p, 1 + 1.3 * (1 - p), -7)
    elif row["tool"] == "checklist":
        y = float(np.clip(hair - 360, 190, 330))
        for k, (text, at) in enumerate(zip(spec["labels"], spec["ats"])):
            when = max(0.0, at - row["start"])
            done = since > when + .35
            put(made(("row", text, done), lambda: tick_row(text, done)), W / 2, y + 122 * k, up(since, when, .3))
    elif row["tool"] == "tags":
        cards = spec["tags"][:2]
        y = int(np.clip(hair - 130, 300, 620))
        for k, card in enumerate(cards):
            x = W / 2 if len(cards) == 1 else (285, 795)[k]
            put(made(("card", card["title"], card["line"]), lambda: price_card(card["title"], card["line"])), x,
                y + 6 * np.sin(since * 1.3 + 2 * k), up(since, .15 + .35 * k), 1.0, (-3, 3)[k] if len(cards) > 1 else 0)
    elif row["tool"] == "plan":
        room = float(np.clip(hair - 190, 260, 480))
        scale = room / 460
        cy = 190 + room / 2
        put(made("plan", floor_plan), W / 2, cy + 5 * np.sin(since * 1.1), up(since, .05, .6), scale)
        for k, text in enumerate(spec["labels"][:2]):
            put(made(("chip", text), lambda: chip(text)), (230, 850)[k], cy - room / 2 + (40, 90)[k], up(since, .5 + .3 * k))
    elif row["tool"] == "split":
        p = up(since, 0, .5)
        if p > 0 and len(pictures) == 2:
            w, h = SPLIT
            at = int(w * (.02 + .48 * up(since, .25, .7)))  # the line slides across and uncovers the first place
            pic = pictures[1].copy()
            pic[:, :at] = pictures[0][:, :at]
            cv2.rectangle(pic, (at - 4, 0), (at + 4, h), CREAM[::-1], -1)
            cv2.circle(pic, (at, h // 2), 42, CREAM[::-1], -1, cv2.LINE_AA)
            for side in (-1, 1):
                tip = np.int32([(at + side * 28, h // 2), (at + side * 9, h // 2 - 19), (at + side * 9, h // 2 + 19)])
                cv2.fillConvexPoly(pic, tip, NIGHT[::-1], cv2.LINE_AA)
            shape = made("split-shape", lambda: sprite(rounded_mask(w, h))[..., 3])
            y0 = float(np.clip(hair - 480, 150, 420)) + 180 * (1 - p)
            stick(canvas, pic, np.float32([(70, y0), (1010, y0), (1010, y0 + h), (70, y0 + h)]), out * min(1.0, p * 2), shape, shadow=True)
            for k, text in enumerate(spec["labels"][:2]):
                img = made(("chip", text), lambda: chip(text))
                half = img.shape[1] / 2
                put(img, (105 + half, 975 - half)[k], y0 + 75, up(since, .45 + .4 * k))
    return canvas


def rounded_mask(w, h, r=48):
    im = Image.new("RGBA", (w, h))
    ImageDraw.Draw(im).rounded_rectangle((0, 0, w - 1, h - 1), r, fill=(255, 255, 255, 255))
    return im
