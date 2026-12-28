"""Scene mode, cutout: which pixels are the speaker, so graphics can stand behind them (giant words, numbers, the paper ground).
The models are the ones of pipeline.segment; here they run on the finished speaker frame, only in the seconds that need it."""
import importlib.util

import cv2
import numpy as np

from .schema import ROOT, read_json


def config():
    return read_json(ROOT / "config" / "segment.json")


def ready(name, cfg):
    if name == "mediapipe":
        return importlib.util.find_spec("mediapipe") is not None
    return name in cfg and (ROOT / cfg[name]["path"]).exists() and importlib.util.find_spec("onnxruntime") is not None


def available(model=None):
    """Name of the cutout model scene mode will use, or None: then the templates that need a cutout are not offered."""
    cfg = config()
    return next((n for n in ([model] if model else cfg.get("scene_order", cfg["order"])) if ready(n, cfg)), None)


class Matte:
    """matte(frame) -> float32 alpha of the same size, 1 where the speaker is. Smoothed over time so the edge does not flicker."""

    def __init__(self, name, predict=None, scale=.5):
        self.cfg, self.scale, self.old, self.name = config(), scale, None, name
        if predict is None:
            from . import segment
            predict, _ = segment.load(name, self.cfg)
        self.predict = predict

    def reset(self):
        self.old = None

    def __call__(self, bgr):
        h, w = bgr.shape[:2]
        small = cv2.resize(bgr, (round(w * self.scale), round(h * self.scale)), interpolation=cv2.INTER_AREA)
        a = np.clip(np.asarray(self.predict(cv2.cvtColor(small, cv2.COLOR_BGR2RGB)), np.float32), 0, 1)
        if self.name == "mediapipe":  # its matte has faint patches on furniture and a soft edge: keep what it is sure of, and only the speaker's own shape
            a = np.clip((a - .4) / .3, 0, 1)
            a = a * a * (3 - 2 * a)
            n, ids, stats, _ = cv2.connectedComponentsWithStats((a > .5).astype(np.uint8))
            if n > 2:
                a = a * (ids == 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA])))
            solid = np.pad((a > .5).astype(np.uint8), 1)  # holes inside the speaker (a white shirt, a microphone) belong to the speaker
            outside = solid.copy()
            cv2.floodFill(outside, None, (0, 0), 2)
            a = np.maximum(a, (outside[1:-1, 1:-1] == 0).astype(np.float32))
        else:
            a = a * near_speaker(a)
        if self.old is not None and self.old.shape == a.shape:  # hold on to the last matte where little changed
            a += self.cfg["temporal"] * np.exp(-np.abs(a - self.old) / self.cfg["alpha_delta"]) * (self.old - a)
        self.old = a
        return cv2.GaussianBlur(cv2.resize(a, (w, h), interpolation=cv2.INTER_LINEAR), (0, 0), 1.2)


def near_speaker(a, least=.15, margin=9):
    """1 around the speaker's shape and around any other large one (a raised hand cut off by the frame), 0 on loose patches of the room."""
    n, ids, stats, _ = cv2.connectedComponentsWithStats((a > .5).astype(np.uint8))
    if n < 2:
        return np.ones_like(a)
    areas = stats[1:, cv2.CC_STAT_AREA]
    keep = np.isin(ids, 1 + np.flatnonzero(areas >= areas.max() * least)).astype(np.uint8)
    return cv2.dilate(keep, np.ones((margin, margin), np.uint8)).astype(np.float32)  # the soft edge stays


def under(img, back, alpha):
    """The back layer (BGRA) between the room and the speaker: it shows only where the speaker is not."""
    a = back[..., 3:].astype(np.float32) / 255 * (1 - alpha[..., None])
    return (img + (back[..., :3].astype(np.float32) - img) * a).astype(np.uint8)


def clones(img, plain, alpha, face, amount):
    """clone_trio: two smaller, greyed copies of the speaker stand left and right behind them. plain is the picture before anything was put behind the speaker; amount 0..1 slides the copies out."""
    h, w = img.shape[:2]
    out, k = img.astype(np.float32), .8
    dull = cv2.addWeighted(plain, .3, cv2.cvtColor(cv2.cvtColor(plain, cv2.COLOR_BGR2GRAY), cv2.COLOR_GRAY2BGR), .5, 0)
    k = .7
    for side in (-1, 1):
        m = np.float32([[k, 0, face["x"] * (1 - k) + side * amount * w * .33], [0, k, face["y"] * (1 - k) + 36]])  # smaller, their heads beside the speaker's head
        out += (cv2.warpAffine(dull, m, (w, h)).astype(np.float32) - out) * cv2.warpAffine(alpha, m, (w, h))[..., None]
    return (out + (img.astype(np.float32) - out) * alpha[..., None]).astype(np.uint8)


def outline(img, alpha, colour, amount, px=7, until=None, gap=0, march=None):
    """A sticker line around the speaker. colour is BGR, amount 0..1. until=(y0, y1): the line fades out between these heights, because the cutout is unsure where legs meet furniture.
    gap leaves room between speaker and line; march (pixels moved so far) breaks the line into dashes that walk."""
    disc = lambda r: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))
    inner = cv2.dilate(alpha, disc(gap)) if gap else alpha
    ring = np.clip(cv2.dilate(alpha, disc(gap + px)) - inner, 0, 1)[..., None] * amount
    if march is not None:
        yy, xx = np.ogrid[0:img.shape[0], 0:img.shape[1]]
        ring = ring * (((xx + yy + int(march)) % 64) < 38)[..., None]
    if until:
        ring = ring * np.clip((until[1] - np.arange(img.shape[0], dtype=np.float32)) / max(1, until[1] - until[0]), 0, 1)[:, None, None]
    return (img + (np.float32(colour) - img) * ring).astype(np.uint8)


def tiny(img, alpha, ground, scale, amount):
    """tiny_speaker_big_word: the speaker alone, small, standing on the bottom edge at the right of a plain ground. amount 0..1 lets them rise into place."""
    h, w = img.shape[:2]
    left = w * (1 - scale)  # flush right: there the edge of the source is the edge of the picture
    m = np.float32([[scale, 0, left], [0, scale, h * (1 - scale) + (1 - amount) * 160]])
    fade = np.clip(np.arange(w, dtype=np.float32) / (w * .16), 0, 1)  # where the source frame cut the shoulder, no hard straight edge
    crown = np.clip(np.arange(h, dtype=np.float32) / (h * .05), 0, 1)  # the same for hair that left the top of the source
    a = cv2.warpAffine(alpha * fade[None] * crown[:, None], m, (w, h))[..., None]
    return (ground + (cv2.warpAffine(img, m, (w, h)).astype(np.float32) - ground) * a).astype(np.uint8)


def collage(img, box, amount, border=12, zoom=1.6, floor=None, colour=False):
    """face_collage: the picture turns grey, and the speaker's eyes and mouth are pasted over it as enlarged colour pieces.
    box = the face (x0, y0, x1, y1) in this picture; amount 0..1 pops the pieces in; floor = the pieces stay above this height (the captions)."""
    H, W = img.shape[:2]
    x0, y0, x1, y1 = box
    wide, tall_ = x1 - x0, y1 - y0
    out = (img.astype(np.float32) * (1 - .4 * min(1.0, amount * 2))).astype(np.uint8) if colour else grey(img, min(1.0, amount * 2))  # colour: the picture only dims, as in the barsol reels
    floor = floor or H - 24
    # (height on the face, part of the face width, part of its height, where the piece goes, widest it may be, lean)
    for at_, part_w, part_h, (px, py), most, lean in ((.32, .9, .24, ((x0 + x1) / 2 - wide * .28, y0 - tall_ * .28), .7, -4), (.78, .56, .2, ((x0 + x1) / 2 + wide * .34, y1 + tall_ * .2), .46, 5)):
        cx, cy = (x0 + x1) / 2, y0 + at_ * tall_
        cw, ch = max(8, round(wide * part_w)), max(8, round(tall_ * part_h))
        crop = cv2.getRectSubPix(img, (cw, ch), (float(cx), float(cy)))
        k = min(zoom, W * most / cw) * min(1.0, amount)
        if k < .05:
            continue
        piece = cv2.resize(crop, (max(1, round(cw * k)), max(1, round(ch * k))), interpolation=cv2.INTER_CUBIC)
        piece = cv2.copyMakeBorder(piece, border, border, border, border, cv2.BORDER_CONSTANT, value=(255, 255, 255))
        ph, pw = piece.shape[:2]
        px = min(max(px, pw / 2 + 24), W - pw / 2 - 24)
        py = min(max(py, 230 + ph / 2), floor - ph / 2 - 20)
        m = cv2.getRotationMatrix2D((pw / 2, ph / 2), lean, 1)
        m[:, 2] += (px - pw / 2, py - ph / 2)
        mask = cv2.warpAffine(np.full((ph, pw), 255, np.uint8), m, (W, H), flags=cv2.INTER_LINEAR)
        shadow = cv2.GaussianBlur(np.roll(mask, (18, 12), (0, 1)), (0, 0), 14).astype(np.float32)[..., None] / 255 * .45
        out = (out * (1 - shadow)).astype(np.float32)
        a = mask.astype(np.float32)[..., None] / 255
        out = (out + (cv2.warpAffine(piece, m, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE) - out) * a).astype(np.uint8)
    return out


def grey(img, amount):
    """Black and white with a little more contrast, mixed in by amount 0..1."""
    g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY).astype(np.float32)
    g = np.clip((g - 128) * 1.12 + 128, 0, 255).astype(np.uint8)
    return cv2.addWeighted(img, 1 - amount, cv2.merge([g, g, g]), amount, 0)


class Room:
    """The light of a style (brand.room): walls and furniture go dark and take one colour, the speaker keeps their own colours.
    This is what makes the reels of one maker look alike whatever room the video was shot in."""

    def __init__(self, colour, W, H, x=.5, y=.33):
        w, h = W // 2, H // 2
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        fall = .16 + .84 * np.exp(-(((xx - w * x) / (w * .62)) ** 2 + ((yy - h * y) / (h * .36)) ** 2))
        g = np.arange(256, dtype=np.float32) / 255
        self.walls = np.clip((.07 + .93 * g ** 1.3) * 255, 0, 255).astype(np.uint8)
        self.who = np.clip(255 * g ** 1.16, 0, 255).astype(np.uint8)
        self.tint = cv2.merge([np.clip(fall * int(colour[k:k + 2], 16), 0, 255).astype(np.uint8) for k in (5, 3, 1)])
        low = np.clip((np.arange(H, dtype=np.float32) / H - .62) / .38, 0, 1) * .6
        self.floor = cv2.merge([np.repeat((255 * (1 - low)).astype(np.uint8)[:, None], W, 1)] * 3)

    def __call__(self, img, alpha, world=None):
        h, w = img.shape[:2]
        small = cv2.LUT(cv2.cvtColor(cv2.resize(img, (w // 2, h // 2), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2GRAY), self.walls)
        back = cv2.resize(cv2.multiply(cv2.cvtColor(small, cv2.COLOR_GRAY2BGR), self.tint, scale=1 / 255), (w, h), interpolation=cv2.INTER_LINEAR)
        if world is not None:  # a photograph stands where the wall was
            back = world
        a = cv2.resize(alpha, (w // 2, h // 2), interpolation=cv2.INTER_AREA)
        a = cv2.GaussianBlur(np.clip((cv2.erode(a, np.ones((3, 3), np.uint8)) - .12) / .8, 0, 1), (0, 0), .8)  # a little inside the edge: no bright line of the old wall
        near = np.clip((cv2.GaussianBlur(a, (0, 0), 4.5) - .5) * 2.4, 0, 1)  # near the edge the speaker catches the light of the room
        a, near = (cv2.resize(x, (w, h), interpolation=cv2.INTER_LINEAR) for x in (a, near))
        deep = cv2.LUT(img, self.who)
        who = cv2.blendLinear(deep, cv2.multiply(deep, back, scale=1 / 120), near, 1 - near)
        return cv2.multiply(cv2.blendLinear(who, back, a, 1 - a), self.floor, scale=1 / 255)


class Backdrop:
    """A photograph behind the speaker, filling the frame, as the reference reels place them into a cinema or a street:
    black and white with the colour of the style's light, dark enough that the speaker stays first, slowly pushing in."""

    def __init__(self, path, colour, W, H):
        img = cv2.imdecode(np.fromfile(str(path), np.uint8), cv2.IMREAD_COLOR)
        h, w = img.shape[:2]
        k = max(W / w, H * .8 / h)  # fills the width; a wide photo stands behind head and shoulders, its foot fades into the dark
        img = cv2.resize(img, (max(W, round(w * k)), round(h * k)), interpolation=cv2.INTER_CUBIC)
        x = (img.shape[1] - W) // 2
        img = img[:H, x:x + W]
        g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY).astype(np.float32) / 255
        g = np.clip((g - .5) * 1.18 + .5, 0, 1) * .72
        tint = np.float32([int(colour[k:k + 2], 16) for k in (5, 3, 1)])
        tint = tint / max(1.0, tint.max()) * 255
        col = .45 * tint + .55 * 255
        pic = g[..., None] * col
        fade = np.clip((pic.shape[0] - np.arange(pic.shape[0], dtype=np.float32)) / (pic.shape[0] * .3), 0, 1)[:, None, None]
        self.img = np.zeros((H, W, 3), np.uint8)
        under = tint * .1
        self.img[:] = under
        self.img[:pic.shape[0]] = np.clip(pic * fade + under * (1 - fade), 0, 255).astype(np.uint8)
        self.W, self.H = W, H

    def __call__(self, progress):
        k = 1.04 + .07 * min(1.0, max(0.0, progress))
        m = np.float32([[k, 0, (1 - k) * self.W / 2], [0, k, (1 - k) * self.H * .32]])
        return cv2.warpAffine(self.img, m, (self.W, self.H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
