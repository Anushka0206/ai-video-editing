"""Scene mode, picture: scene cut -> typeset words, camera and transitions -> graphics (HyperFrames) + speaker (OpenCV) -> final.mp4 + QC."""
import base64
import colorsys
import hashlib
import json
import math
import re
import shutil
import subprocess
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from itertools import islice
from pathlib import Path
from types import SimpleNamespace

from functools import partial

import cv2
import numpy as np
from PIL import ImageFont

from . import accents, features, ai_director, beats, caption_colours, broll, custom, graphic, learned, light, looks, compose, media, music, qc, render, scene_director, scene_library, scene_matte, scene_rules, depth_design, ready, scene_sfx, scene_theme, scene_visuals, sound_clean
from .fill_templates import DEVANAGARI
from .rulebook import CLAUSE_END, SENTENCE_END, norm
from .schema import ROOT, QCReport, read_json, write_json

KIT = scene_director.KIT
MAX_W = 900
# Instagram Reels draws its caption, buttons and header over the video: all words stay between these lines of the 1080x1920 frame
SAFE_TOP, SAFE_BOTTOM = 220, 1440


def safe(band):
    low = min(band[1], SAFE_BOTTOM)
    return [max(SAFE_TOP, min(band[0], low - 200)), low]
# preferred size, smallest size, letter spacing (em), line height (em), font, weight
STYLE = dict(small=(66, 48, -.03, 1.2, "sans", 600), big=(158, 92, -.055, 1.0, "sans", 800), serif=(184, 104, -.035, 1.0, "serif", None), pill=(166, 96, -.03, 1.42, "serif", None), display=(300, 96, -.01, .86, "display", 900))
ZOOM = dict(punch=.07, close_up=.14, pull_back=0.0)  # small and slow: the owner does not want a picture that keeps jumping at the face
SHAKY = ("punch", "defocus", "through")  # scene changes that move or blur the speaker's own picture: not used, the drawn ones take their place
SHAPES = dict(phone_frame=dict(box=(290, 250, 790, 1130), scale=.5, radius=60), avatar_timeline=dict(box=(320, 260, 760, 700), scale=.46, radius=220),
              split_screen=dict(box=(0, 960, 1080, 1920), scale=1.0, radius=0),
              freeze_frame=dict(box=(170, 330, 910, 1130), scale=.72, radius=4), cinema_strip=dict(box=(0, 400, 1080, 1010), scale=1.0, radius=0, soft=True))  # full size, so the picture still fills the width  # where the shrunk speaker sits in these templates
ROOM = dict(box=(170, 236, 910, 900), scale=.62, radius=44)  # a close-up: the speaker steps back into this card to make room below it
CARD = (210, 236, 870, 900)  # speaker_card: where the shrunk speaker sits (left, top, right, bottom)
COVER = ("circle", "wipe", "bars")  # to a full-screen scene: the accent colour takes the frame
REVEAL = ("slide_up", "iris", "shutter", "dissolve")  # back to the speaker
SWAP = ("punch", "defocus", "flash", "through", "whip", "glitch", "pop", "pixel", "strips", "liquid", "tilt", "tear", "morph", "peel", "leak", "editorial", "scribble", "wordwall", "blink", "clock", "blocks", "slash", "spin")  # from one speaker scene to the next, as in the reference reels
# how the hero words arrive, in turn, so two scenes of the same kind do not move the same way
ANIM = {None: ("rise", "blur", "letters", "streak"), "speaker_title": ("blur", "rise", "letters", "streak"), "fullscreen_text": ("rise", "slam", "letters"), "blur_text": ("blur", "slam"),
        "visual_scene": ("rise", "blur"), "giant_word": ("rise",), "phone_comments": ("blur",)}


# ---------- type ----------
@lru_cache(None)
def font(name, weight):
    f = ImageFont.truetype(str(ROOT / "assets" / "fonts" / name), 200)
    if weight:
        try:
            f.set_variation_by_axes([weight])
        except OSError:
            pass  # not a variable font
    return f


def width(text, style, brand):
    """Width in em, words .24 em apart as in base.html."""
    if " " in text:
        parts = text.split(" ")
        return sum(width(p, style, brand) for p in parts) + .24 * (len(parts) - 1)
    _, _, space, _, family, weight = STYLE[style]
    if brand.get("caps") and style in ("small", "big"):
        text = text.upper()
    total = 0
    for k, part in enumerate(DEVANAGARI.split(text)):
        if part:
            total += font(brand["hindi"], None).getlength(part) / 200 if k % 2 else font(brand.get(family) or brand["sans"], weight).getlength(part) / 200
    return (total + space * len(text)) * (brand.get("squeeze", 1) if family == "display" else 1)


def make_lines(idx, words, style_of, brand, max_w=MAX_W):
    """Neighbouring words with the same style share a line; a line that is too wide is divided."""
    runs = []
    for i in idx:
        key = style_of.get(i, ("small", None))
        if runs and runs[-1][0] == key:
            runs[-1][1].append(i)
        else:
            runs.append((key, [i]))
    lines = []
    for (style, _), run in runs:
        preferred, smallest, *_ = STYLE[style]
        if style in ("big", "serif") and brand.get("hero_px"):  # a style may keep its key phrase smaller than the app's own
            preferred, smallest = min(preferred, brand["hero_px"]), min(smallest, brand["hero_px"])
        limit = max_w - (116 if style == "pill" else 0)
        em = lambda part: width(" ".join(show(words[i].text) for i in part), style, brand)
        rows = [run]
        while any(em(r) * (preferred if style == "small" else smallest * 1.25) > limit * (.62 if style == "small" and len(r) > 5 else 1) and len(r) > 1 for r in rows) and len(rows) < len(run):
            count = len(rows) + 1
            cuts = [round(k * len(run) / count) for k in range(count + 1)]
            rows = [run[a:b] for a, b in zip(cuts, cuts[1:]) if b > a]
        px = min(preferred, *(limit / max(.01, em(r)) for r in rows))
        lines += [dict(style=style, accent=style == "serif", px=round(px, 1), idx=r) for r in rows]
    return lines


def show(text):
    return text.strip(" .,;:…") or text


def tall(lines):
    return sum(l["px"] * STYLE[l["style"]][3] + 18 for l in lines)


def make_groups(first, last, scene, words, band, brand, skip=(), max_w=MAX_W):
    """Words that are on screen together. Every word of the scene is in exactly one group."""
    style_of = {i: (e.style, n) for n, e in enumerate(scene.emphasis) for i in range(e.first, e.last + 1)}
    if brand.get("one_word"):  # one word at a time, in the middle of the band
        return [make_lines([i], words, style_of, brand, max_w) for i in range(first, last + 1) if i not in skip]
    room = band[1] - band[0]
    chunks, cur = [], []
    for i in range(first, last + 1):
        if i not in skip:  # a rolling number or a hero element replaces its word
            cur.append(i)
        if not cur:
            continue
        inside = i < last and i in style_of and style_of.get(i + 1) == style_of[i]  # never break inside an emphasis
        pause = i < last and words[i + 1].start - words[i].end > .45
        if i == last or (not inside and (SENTENCE_END.search(words[i].text) or pause or (CLAUSE_END.search(words[i].text) and len(cur) >= 3))):
            chunks.append(cur)
            cur = []

    def fits(idx):
        lines = make_lines(idx, words, style_of, brand, max_w)
        return tall(lines) <= room and len(lines) <= 5 and len(idx) <= 10 and sum(l["style"] != "small" for l in lines) <= 3

    def split(idx):
        if len(idx) == 1 or fits(idx):
            return [idx]
        cuts = [k for k in range(1, len(idx)) if not (idx[k] in style_of and style_of.get(idx[k - 1]) == style_of[idx[k]])] or list(range(1, len(idx)))
        after_hero = lambda k: idx[k - 1] in style_of
        k = min(cuts, key=lambda k: abs(k - len(idx) / 2) - (1.5 if after_hero(k) else 0))
        return split(idx[:k]) + split(idx[k:])

    parts = [p for c in chunks for p in split(c)]
    # a flash of a word or two is hard to read: join it to a neighbour when there is room
    i = 0
    while i < len(parts):
        nxt = words[parts[i][-1] + 1].start if parts[i][-1] + 1 < len(words) else words[parts[i][-1]].end + .5
        if len(parts) > 1 and nxt - words[parts[i][0]].start < .65:
            for a, b in ((i, i + 1), (i - 1, i)):
                if 0 <= a and b < len(parts) and fits(parts[a] + parts[b]):
                    parts[a:b + 1] = [parts[a] + parts[b]]
                    i = max(0, a - 1)
                    break
            else:
                i += 1
            continue
        i += 1
    # a group with only small words looks empty: its longest meaningful word becomes big
    for p in parts:
        options = [i for i in p if len(norm(words[i].text)) >= 4 and norm(words[i].text) not in scene_director.WEAK | scene_director.DULL]
        if options and not any(i in style_of for i in p):
            i = max(options, key=lambda i: (len(norm(words[i].text)), i))
            style_of[i] = ("big", f"auto{i}")
            if not fits(p):
                del style_of[i]
    if brand.get("lockup"):  # no plain line of small words: each group is a lockup of small words and one key word
        for p in parts:
            if any(i in style_of for i in p):
                continue
            meant = [i for i in p if norm(words[i].text) not in scene_director.WEAK | scene_director.DULL and len(norm(words[i].text)) > 2]
            if meant:
                i = max(meant, key=lambda i: (len(norm(words[i].text)), i))
                style_of[i] = ("big", f"key{i}")
                if not fits(p):
                    del style_of[i]
    return [make_lines(p, words, style_of, brand, max_w) for p in parts]


def enlarge(lines, band, brand, words, most=1.3):
    """Centred scenes have the whole frame, so their type grows until it reaches the margins."""
    def widest(l):
        return width(" ".join(show(words[i].text) for i in l["idx"]), l["style"], brand) * l["px"] + (116 if l["style"] == "pill" else 0)
    k = min([most, (band[1] - band[0]) / tall(lines)] + [MAX_W / widest(l) for l in lines])
    for l in lines:
        l["px"] = round(l["px"] * max(1, k), 1)


# ---------- plan ----------
def wave_width(text, wdth=100, spacing=0.0):
    """Width of the text in the effect font at 100 px; spacing is extra letter spacing in em."""
    f = ImageFont.truetype(str(ROOT / "assets" / "fonts" / "Anybody.ttf"), 100)
    f.set_variation_by_axes([{b"Weight": 800, b"Width": wdth}.get(a["name"], a["default"]) for a in f.get_variation_axes()])
    return max(1, f.getlength(text.upper()) + spacing * 100 * len(text))


def wave_size(text):
    """Size and number of the repeated lines of font_wave: the widest form (wdth 125) fills the frame between y 240 and 1160."""
    px = min(260, round(1000 * 100 / wave_width(text, 125)))
    lines = max(3, min(11, int(920 // (px * .86))))
    return dict(px=px, lines=lines, top=round(700 - lines * px * .86 / 2))


def spread_size(text):
    """The lines of type_spread at their widest letter spacing."""
    px = min(170, round(1000 * 100 / wave_width(text, 100, .5)))
    lines = max(3, min(6, int(900 // (px * 1.15))))
    return dict(px=px, lines=lines, top=round(700 - lines * px * 1.15 / 2))


def under_chin(head, w, h):
    """A small card right under the chin, with one line of captions below it. None when the chin is too low for both."""
    y = round(head["chin"] + 20)
    h = min(h, SAFE_BOTTOM - 210 - y)  # the captions keep 200 pixels below it
    return dict(x=(1080 - w) // 2, y=y, w=w, h=h, band=[y + h + 10, SAFE_BOTTOM]) if h >= 120 else None


def under(head, w, h):
    """under_chin, moving the speaker up when the chin is too low for it as they stand: (spot, lift)."""
    spot = under_chin(head, w, h)
    if spot:
        return spot, 0
    up = max(0, min(260, round(head["top"] - .45 * (head["chin"] - head["top"]) - 90)))
    spot = up and under_chin({**head, "top": head["top"] - up, "chin": head["chin"] - up}, w, h)
    return (spot, up) if spot else (None, 0)


def said_again(groups, words, drawn):
    """(groups, word numbers) without the caption groups that only repeat what a diagram or a photo label already shows."""
    keep, gone = [], []
    for g in groups:
        idx = [k for l in g for k in l["idx"]]
        content = [k for k in idx if scene_director.norm(words[k].text) not in scene_director.WEAK and len(scene_director.norm(words[k].text)) > 1]
        if content and all(scene_director.norm(words[k].text) in drawn for k in content):
            gone += idx
        else:
            keep.append(g)
    return keep, gone


def lifted(place, head, H):
    """(spot, lift). A card under the chin needs room: the speaker is moved up by `lift` pixels, keeping the hair below the top."""
    spot = place(head, H)
    if spot and not spot["band"]:
        return spot, 0  # above the hair: nobody has to move
    hh = head["chin"] - head["top"]
    lift = max(0, min(260, round(head["top"] - .45 * hh - 90)))
    moved = place({**head, "top": head["top"] - lift, "chin": head["chin"] - lift}, H)
    return (moved, lift) if moved else (spot, 0)


# where the speaker's face belongs: in the middle across, in the upper part down the frame
FACE_Y, MOST_CROP = .32, 1.18


def framing(box):
    """How much to crop in (1.0 = not at all) so that a face that sits low or to one side can be moved to the upper centre."""
    x, y = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2
    down = (1 - FACE_Y) / max(.05, 1 - y) if y > FACE_Y + .04 else 1.0
    across = .5 / max(.05, min(x, 1 - x)) if abs(x - .5) > .04 else 1.0
    return float(min(MOST_CROP, max(1.0, down, across)))


def shot_faces(faces, shots, W, H, headroom=False):
    """Per source shot: where the main face sits in the output frame at zoom 1, and the crop offset.
    headroom: the picture is kept as it was shot unless the face sits far to one side or very low, so the room above the head stays free
    for diagrams and photo cards, as in the reference reels; and the chin is where it usually is, not where it was at its lowest once."""
    k = max(W / faces.width, H / faces.height)
    sw, sh, out = faces.width * k, faces.height * k, []
    for s in shots.shots:
        boxes = [max(f.boxes, key=lambda b: (b[2] - b[0]) * (b[3] - b[1])) for f in faces.frames if s.start <= f.t < s.end and f.boxes]
        x0, y0, x1, y1 = np.median(boxes, axis=0) if boxes else (.4, .2, .6, .4)
        e = framing((x0, y0, x1, y1)) if boxes else 1.0
        if headroom and boxes and .28 <= (x0 + x1) / 2 <= .72 and (y0 + y1) / 2 <= .62:
            e = 1.0
        kk, sw_, sh_ = k * e, sw * e, sh * e
        ox = min(0, max(W - sw_, W / 2 - (x0 + x1) / 2 * sw_))
        oy = min(0, max(H - sh_, H * FACE_Y - (y0 + y1) / 2 * sh_)) if sh_ > H + 1 else 0
        worst = max((b[3] for b in boxes), default=y1)
        if headroom and boxes:
            worst = float(np.percentile([b[3] for b in boxes], 92)) - .04 * (y1 - y0)  # with the margin below: the usual chin, a little generous
        out.append(dict(start=s.start, k=kk, ox=float(ox), oy=float(oy), l=float(x0 * sw_ + ox), r=float(x1 * sw_ + ox), x=float((x0 + x1) / 2 * sw_ + ox), y=float((y0 + y1) / 2 * sh_ + oy),
                        top=float(y0 * sh_ + oy), chin=float((worst + .12 * (y1 - y0)) * sh_ + oy), found=bool(boxes)))
    return out


def head_boxes(faces, heads, camera, t0, t1):
    """Every head with hair and ears, in output pixels, as the moving camera shows it between two times."""
    out = []
    for f in faces.frames[::3]:
        if t0 - .1 <= f.t <= t1 + .1:
            h, z = face_at(heads, f.t), value(camera["zoom"], f.t)
            sw, sh = faces.width * h["k"], faces.height * h["k"]
            for x0, y0, x1, y1 in f.boxes:
                w, tall_ = x1 - x0, y1 - y0
                x0, x1, y0, y1 = (x0 - .3 * w) * sw + h["ox"], (x1 + .3 * w) * sw + h["ox"], (y0 - .5 * tall_) * sh + h["oy"], (y1 + .15 * tall_) * sh + h["oy"]
                out.append([h["x"] + (x0 - h["x"]) * z, h["y"] + (y0 - h["y"]) * z, h["x"] + (x1 - h["x"]) * z, h["y"] + (y1 - h["y"]) * z])
    return out


FIGURES = ("stat", "ring", "price", "timer", "calendar", "people", "progress", "dots", "profile")  # diagrams whose picture IS a number


def fullscreen_heroes(m):
    return bool(m.get("fullscreen")) and m.get("hero") == "all"


LEFT_ALONE = scene_director.WEAK | {"are", "is", "am", "was", "were", "be", "or", "and", "of", "to", "that", "the", "a", "an"}  # say nothing on their own


def dress(group, scene):
    """The director's own size and colour for one line. Placing keeps it off the face afterwards."""
    size = dict(small=.82, large=1.18).get(scene.text_size)
    for line in group:
        if size:
            line["px"] = round(line["px"] * size)
        if scene.text_color in ("accent", "white"):
            line["accent"] = scene.text_color == "accent" and line["style"] != "small"


def said_by(drawing, scene, words):
    """The words of this scene that the diagram already shows as its figure ('80 or 90 %' under a big 80-90%): they are left out of the captions."""
    if drawing.kind not in FIGURES:
        return set()
    last = scene.quote.first - 1 if scene.quote else scene.last
    number = lambda i: bool(re.search(r"\d", words[i].text)) or scene_director.norm(words[i].text) in scene_director.CARDINAL or words[i].text.strip(" .,") in ("%", "percent", "per", "cent")
    out = {i for i in range(scene.first, last + 1) if number(i)}
    out |= {i for i in range(scene.first + 1, last) if i - 1 in out and i + 1 in out and scene_director.norm(words[i].text) in ("or", "to", "ya", "se")}
    if not any(re.search(r"\d", words[i].text) or scene_director.norm(words[i].text) in scene_director.CARDINAL for i in out):
        return set()
    i = min(out) - 1
    if i >= scene.first and scene_director.norm(words[i].text) in ("for", "about", "around", "nearly", "almost"):
        out.add(i)  # 'for 80 or 90 % of the times' goes as one piece: what is left must still read
    i = max(out) + 1
    for allowed in (("of",), ("the",), ("time", "times")):
        if i <= last and scene_director.norm(words[i].text) in allowed:
            out.add(i)
            i += 1
        else:
            break
    return out


# The text styles of the barsolmedia reels, for the few lines that should hit hardest; the other lines keep the style's own captions.
ACCENTS = ("cascade", "script", "poster", "duo", "editorial", "slam", "wipe", "sweep", "pill")
FACES_OF = dict(round="Poppins-ExtraBold.ttf", mid="Poppins-Medium.ttf", hand="GreatVibes-Regular.ttf", serif="InstrumentSerif-Italic.ttf", sans="InterTight.ttf")


def row_size(text, kind, most, room=940):
    """Font size for one row of an accent lockup so that it fits the frame."""
    wide = wave_width(text, 55) / 100 if kind == "tall" else font(FACES_OF[kind], 0).getlength(text) / 200
    return round(min(most, room / max(.01, wide)))


def accent_rows(name, idx, keys, words):
    """The rows of one lockup: [dict(words, font, px, tone, caps, dx)]. keys: the word numbers set large."""
    text = lambda ks, caps: " ".join(words[k].text.upper() if caps else words[k].text for k in ks)
    row = lambda ks, kind, most, tone="white", caps=False, dx=0: dict(
        words=[dict(i=k, text=words[k].text.upper() if caps else words[k].text, start=words[k].start) for k in ks],
        font=kind, px=row_size(text(ks, caps), kind, most), tone=tone, dx=dx)
    first, last = idx.index(keys[0]), idx.index(keys[-1])
    before, big, after = idx[:first], idx[first:last + 1], idx[last + 1:]
    if name == "cascade":  # words falling across the frame, the key word red and larger
        chunks, cur = [], []
        for k in idx:
            if k in keys:
                chunks += [cur] if cur else []
                chunks.append([k])
                cur = []
            else:
                cur.append(k)
                if len(cur) == 2:
                    chunks.append(cur)
                    cur = []
        chunks += [cur] if cur else []
        return [row(c, "round", 176 if c[0] in keys else 100, "accent" if c[0] in keys else "white", False, (-130, 70, -50, 120)[n % 4]) for n, c in enumerate(chunks)]
    some = lambda ks, n: [ks[i:i + n] for i in range(0, len(ks), n)]
    if name == "editorial":  # quiet words, then the one that matters in a large slanted serif
        return ([row(before, "sans", 88, dx=-30)] if before else []) + [row(big, "serif", 250, "accent")] + ([row(after, "sans", 88, dx=30)] if after else [])
    if name == "slam":  # tall capitals that slam in from the sides, the key word the largest
        chunks = [c for c in ([*some(before, 2), big, *some(after, 2)]) if c]
        return [row(c, "tall", 290 if c == big else 150, "accent" if c == big else "white", True) for c in chunks]
    if name in ("wipe", "sweep"):  # rows of capitals uncovered word by word; "sweep" runs a bar of colour behind the word being said
        chunks = [c for c in ([*some(before, 2), big, *some(after, 2)]) if c]
        return [row(c, "round", 150 if c == big else 96, "accent" if c == big and name == "wipe" else "white", True) for c in chunks]
    if name == "pill":  # a white bar in which each word turns dark as it is said
        return [row(c, "mid", 74) for c in some(idx, 3)]
    if name == "script":  # a thin handwritten lead over a tall condensed word
        return ([row(before, "hand", 112, dx=-70)] if before else []) + [row(big, "tall", 300, "accent", True)] + ([row(after, "hand", 112, dx=90)] if after else [])
    if name == "poster":  # a small line, one enormous word, a small line
        return ([row(before, "mid", 60, caps=True)] if before else []) + [row(big, "round", 210, "white", True)] + ([row(after, "mid", 60, caps=True)] if after else [])
    return ([row(before, "round", 118, "accent", False, -60)] if before else []) + [row(big, "round", 180, "white" if before else "accent", True)] + ([row(after, "round", 96, "accent", False, 60)] if after else [])


def add_accents(scenes, words, duration, picked=()):
    """Gives the strongest caption groups an accent lockup: the opening line first, then lines with a figure or a heavy word, well apart."""
    plain = ("speaker_title", "blur_text", "spotlight_dim", "floating_cards", "story_scene", "arc_text", "script_accent")  # not where a giant word already stands
    found = []
    for s in scenes:
        if s["type"] not in plain or s.get("broll"):
            continue
        busy = bool(s.get("graphic") or s.get("hero"))  # something large is there already: the lockup is smaller
        for g in s["groups"]:
            idx = [w["i"] for l in g["lines"] for w in l["words"]]
            meant = [i for i in idx if norm(words[i].text) not in scene_director.WEAK | scene_director.DULL and (len(norm(words[i].text)) >= 4 or re.search(r"\d", words[i].text))]
            if not meant or not 1 <= len(idx) <= 7:
                continue
            large = [w["i"] for l in g["lines"] if l["style"] != "small" for w in l["words"] if w["i"] in meant]
            key = large[0] if large else max(meant, key=lambda i: len(norm(words[i].text)))
            score = 4 * bool(set(idx) & set(picked)) + 3 * (words[idx[0]].start < 2) + bool(large) + bool(re.search(r"\d", words[key].text)) + len(norm(words[key].text)) / 12 + .3 * (len(idx) <= 5)
            found.append((score - 1.5 * busy, words[idx[0]].start, idx, key, g, busy))
    taken = []
    for score, at, idx, key, g, busy in sorted(found, key=lambda f: -f[0]):
        if len(taken) < max(3, round(duration / 7)) and all(abs(at - t[0]) >= 3.5 for t in taken):
            taken.append((at, idx, key, g, busy))
    first = sum(len(w.text) for w in words) % len(ACCENTS)  # another video starts with other letters
    for n, (at, idx, key, g, busy) in enumerate(sorted(taken, key=lambda t: t[0])):
        name = ACCENTS[(first + n) % len(ACCENTS)]
        if busy:  # a diagram or large words are there: only a low, compact lockup fits beside them
            name = ("pill", "wipe", "sweep")[(first + n) % 3]
        rows = accent_rows(name, idx, [key], words)
        if busy:
            rows = [{**r, "px": round(r["px"] * .7), "dx": round(r["dx"] * .7)} for r in rows]
        g.update(fx=name, rows=rows)


def head_now(faces, head, begin, end):
    """The head of a shot as it is between two times. The camera stays where it is; only the things drawn around the head follow it."""
    boxes = [max(f.boxes, key=lambda b: (b[2] - b[0]) * (b[3] - b[1])) for f in faces.frames if begin <= f.t < end and f.boxes]
    if len(boxes) < 3 or not head["found"]:
        return head
    x0, y0, x1, y1 = np.median(boxes, axis=0)
    worst = max(float(np.percentile([b[3] for b in boxes], 85)), y1)
    X, Y = (lambda x: float(x * faces.width * head["k"] + head["ox"])), (lambda y: float(y * faces.height * head["k"] + head["oy"]))
    return {**head, "l": X(x0), "r": X(x1), "x": X((x0 + x1) / 2), "y": Y((y0 + y1) / 2), "top": Y(y0), "chin": Y(worst + .1 * (y1 - y0))}


def face_at(shots, t):
    return next((s for s in reversed(shots) if t >= s["start"] - 1e-6), shots[0])


def fit(text, style, brand, room, most):
    """Font size at which the text is `room` pixels wide, at most `most`."""
    return round(min(most, room / max(.01, width(text, style, brand))), 1)


def cutout_column(head, W):
    """paper_cutout: the speaker moves left and the words get a column beside the face. None when the face leaves no room."""
    dx = round(max(-340, min(0, 250 - head["x"])))
    left = round(head["r"] + .34 * (head["r"] - head["l"]) + dx + 44)  # past hair and ear
    return dict(dx=dx, left=left, width=W - 56 - left) if W - 56 - left >= 330 else None


def make_heroes(s, m, words, begin):
    """The words a template shows as its own large element instead of in the text block."""
    kind = m.get("hero")
    if kind == "figure":  # the first number said in digits, with the word it counts
        i = next((i for i in range(s.first, s.last + 1) if re.search(r"\d", words[i].text)), None)
        if i is None:
            return []
        text = re.sub(r"[^\d%$₹.,]", "", words[i].text).strip(".,")
        after = [j for j in range(i + 1, min(s.last, i + 3) + 1) if len(norm(words[j].text)) > 2 and norm(words[j].text) not in scene_director.WEAK]
        label = "percent" if "%" in text or (i + 1 <= s.last and words[i + 1].text.startswith("%")) else (show(words[after[0]].text) if after else "")
        ws = [dict(i=i, text=show(words[i].text), start=words[i].start)]
        return [dict(text=text.replace("%", ""), label=label.strip(".,!?"), words=ws, at=round(max(begin + .04, words[i].start - .1), 3))]
    if kind == "number":
        found = scene_director.chapter(s.first, s.last, words)
        spans = [(found[0], found[0], found[1])] if found else []
        near = [j for j in (found[0] + 1, found[0] - 1, found[0] + 2) if s.first <= j <= s.last] if found else []
        unit = next((j for j in near if norm(words[j].text) in scene_director.CUE), next((j for j in near[:1] if norm(words[j].text) not in scene_director.WEAK and len(norm(words[j].text)) > 2), None))
    elif kind == "one" and s.emphasis:
        e = max(s.emphasis, key=lambda e: max(len(norm(words[i].text)) for i in range(e.first, e.last + 1)))
        spans = [(e.first, e.last, None)]
    elif kind == "all":
        spans = [(e.first, e.last, None) for e in sorted(s.emphasis, key=lambda e: e.first)][:m.get("most", 4)]
    else:
        return []
    out = []
    for a, b, label in spans:
        ws = [dict(i=i, text=show(words[i].text), start=words[i].start) for i in range(a, b + 1)]
        out.append(dict(text=label or " ".join(w["text"] for w in ws).strip("?!\"'“”"), words=ws, at=round(max(begin + .04, words[a].start - .06), 3)))
    if kind == "number" and out and unit is not None:
        out[0]["label"] = show(words[unit].text).strip("?!\"'“”")  # "3 things", "15th round", "signal 01": the number never stands without its word
    return out


def make_beats(s, words, begin, end, least, most):
    """Moments on which a template adds a part: the emphasised words, filled up evenly when there are too few."""
    times = {round(max(begin + .12, words[e.first].start - .06), 3) for e in s.emphasis}
    for k in range(1, least + 1):
        if len(times) < least:
            times.add(round(begin + (end - begin) * k / (least + 1), 3))
    out = []
    for t in sorted(times):
        if t < end - .35 and (not out or t - out[-1] >= .2):
            out.append(t)
    return out[:most] or [round(begin + .12, 3)]


def place_chips(beats, head, W):
    """floating_cards: a row above the hair when there is room, else left and right of the head. [{t, x, y, size}], x and y are the top left corner."""
    hh, wide = head["chin"] - head["top"], head["r"] - head["l"]
    hair = head["top"] - .5 * hh
    if hair - 36 - 150 >= 190:
        left = min(max(head["x"], len(beats) * 86 + 40), W - len(beats) * 86 - 40) - (len(beats) * 172 - 22) / 2
        return [dict(t=t, x=round(left + k * 172), y=round(hair - 186), size=150) for k, t in enumerate(beats)]
    sides = [max(40, head["l"] - .34 * wide - 166), min(W - 190, head["r"] + .34 * wide + 16)]
    return [dict(t=t, x=round(sides[k % 2]), y=round(max(200, head["top"] - .3 * hh) + (k // 2) * 186 + (k % 2) * 60), size=150) for k, t in enumerate(beats)]


def own_brand():
    """The handle and the end logo from config/brand.json; nothing is drawn for what is left empty."""
    f = ROOT / "config" / "brand.json"
    got = read_json(f) if f.exists() else {}
    out = dict(handle=str(got.get("handle") or "").strip())
    logo = Path(str(got.get("logo") or "").strip())
    logo = logo if logo.is_absolute() else ROOT / logo
    if got.get("logo") and logo.is_file():
        kind = "svg+xml" if logo.suffix.lower() == ".svg" else logo.suffix.lower().lstrip(".")
        out["logo"] = f"data:image/{kind};base64," + base64.b64encode(logo.read_bytes()).decode()
    return out


def lay_out(name, item, hero, head, band, brand, W, matte, nth=0):
    """Sizes and places of a template's own elements. Measured here, because the browser may not have the fonts yet when it builds the page."""
    hh, end = head["chin"] - head["top"], item["end"]

    def room_for(tall):
        """(top of an element `tall` pixels high, the caption band). It stands at the head of the band with the captions under it; when
        the band cannot hold both (a face that sits low), the element goes above the head and the captions stay where they are."""
        if band[1] - band[0] >= tall + 150 or not head["found"]:
            return band[0], safe([round(band[0] + tall), band[1]])
        top = round(max(SAFE_TOP, head["top"] - .4 * hh - tall))
        if band[0] < top + tall and band[1] > top:  # the captions were up there too: they go under the chin, or below the element
            low = round(head["chin"]) + 10
            return top, [low, SAFE_BOTTOM] if SAFE_BOTTOM - low >= 120 else [round(top + tall), max(band[1], round(top + tall) + 130)]
        return top, band

    if name == "word_lockup":
        text = hero[0]["text"].strip(".,!?")
        parts = text.split()
        if len(text) > 10 and len(parts) > 1:  # a long phrase stands on two lines, so its letters stay huge
            cut_ = min(range(1, len(parts)), key=lambda k: max(len(" ".join(parts[:k])), len(" ".join(parts[k:]))))
            parts = [" ".join(parts[:cut_]), " ".join(parts[cut_:])]
        else:
            parts = [text]
        px = round(min(320, 960 / max(1, max(map(len, parts))) / .58))
        tall, room = px * len(parts), 120 if hero[0].get("lead", True) else 0
        hair = head["top"] - .3 * (head["chin"] - head["top"])  # the face box starts at the forehead: the hair is higher
        top = max(SAFE_TOP + room, hair - tall + .22 * px)  # only the foot of the word goes behind the hair
        low = head["found"] and hair - top < .6 * px  # too little room above: the word stands on the chest, in front
        low = low or (brand.get("lockup") == "gold" and nth % 2 == 1)  # every second headline lies on the chest
        if low:
            px = min(px, 190)
            top = min(head["chin"] + 190, SAFE_BOTTOM - px * len(parts) - 230)
        hero[0].update(text="\n".join(parts), px=px, top=round(top))
        item.update(matte=not low, front=low, **(dict(band=safe([round(top + px * len(parts)) + 20, round(top + px * len(parts)) + 220])) if low else {}))
    elif name in ("giant_word", "chapter_number"):
        number, h = name == "chapter_number", hero[0]
        texts = [h["text"]] if number else [w["text"] for w in h["words"]][:3]
        lines = [dict(text=t, px=fit(t.upper(), "display", brand, 860 if number else 930, 900)) for t in texts]
        total = sum(l["px"] * .86 for l in lines)
        if total > 1100:
            for l in lines:
                l["px"] = round(l["px"] * 1100 / total, 1)
            total = 1100
        centre = head["top"] - hh * .3 if number else head["top"] + hh * .3  # a number rises from behind the head, a word stands behind the face
        h.update(lines=lines, top=round(max(60, centre - total / 2)), x=round(head["x"]), y=round(head["y"]), r=round(hh * .9))
        item.update(matte=True, outline=brand.get("giant_outline", True), mono=not number and brand.get("giant_mono", True))  # a style may keep the picture in colour behind its giant word
        if not number:  # most of the word must stand clear of the head
            room = head["top"] - .15 * hh - 90
            if room >= 210:
                if total > room:
                    for l in lines:
                        l["px"] = round(l["px"] * room / total, 1)
                    total = room
                h.update(top=round(head["top"] - .15 * hh - total))
            else:  # no room above the hair: the word stands in front of the chest
                if total > 520:
                    for l in lines:
                        l["px"] = round(l["px"] * 520 / total, 1)
                    total = 520
                h.update(top=round(min(head["chin"] + 60, SAFE_BOTTOM - 260 - total)))
                item.update(front=True, outline=False, band=safe([h["top"] + round(total) + 20, h["top"] + round(total) + 260]))
    elif name in ("font_wave", "font_letters"):
        hero[0].update(wave=wave_size(hero[0]["text"]))
    elif name == "type_spread":
        hero[0].update(wave=spread_size(hero[0]["text"]))
    elif name in ("scramble_swap", "typewriter", "text_roll"):
        for h in hero:  # fit: alone on one line; roll: in the reel, where the active word steps to the right
            h.update(fit=min(220, round(960 * 100 / wave_width(h["text"]))), roll=min(130, round(930 * 100 / (wave_width(h["text"]) + 70))))
    elif name == "kinetic_words":
        for k, h in enumerate(hero):
            right, em = k % 2 == 0, width(h["text"].upper(), "display", brand)
            if matte:  # behind the speaker: the word may run under the head
                px = fit(h["text"].upper(), "display", brand, 640, 400)
                x = min(W - 45 - em * px / 2, head["r"] + em * px * .3) if right else max(45 + em * px / 2, head["l"] - em * px * .3)
            else:  # in front: beside the head, or above it when the side is too narrow
                room = (W - head["r"] if right else head["l"]) - 75
                px = round(min(300, room / max(.01, em)), 1)
                x = head["r"] + 30 + em * px / 2 if right else head["l"] - 30 - em * px / 2
            y = head["y"] + (-.25, -1.0, -.62)[k % 3] * hh
            if px < 96:
                px = fit(h["text"].upper(), "display", brand, 900, 240)
                x, y = W / 2, head["top"] - .5 * hh - px * .5
            y = min(max(y, 190 + px * .43), band[0] - 60 - px * .43)
            nxt = hero[k + 1]["at"] if k + 1 < len(hero) else end
            h.update(x=round(x), y=round(y), px=px, rot=(-7, 6, -5, 8)[k % 4], dir=1 if right else -1, out=round(max(h["at"] + .3, nxt), 3))
        item["matte"] = bool(matte)
    elif name in ("couch_wall", "ui_world", "framework", "orbit"):
        room, most = dict(couch_wall=(350, 110), ui_world=(520, 100), framework=(600, 76), orbit=(230, 64))[name]
        for k, h in enumerate(hero):
            h.update(px=fit(h["text"], "big", brand, 780 if name == "framework" and k == 0 else room, most))
        if name == "orbit":
            cy = round(min(head["chin"] + 110, 1050))
            item.update(matte=True, ring=[cy], band=safe([cy + 190, cy + 470]))
    elif name in ("chart_grow", "headline_wall", "pull_back_reveal"):
        h = hero[0]
        room, most = dict(chart_grow=(900, 260), headline_wall=(900, 330), pull_back_reveal=(540, 320))[name]
        h.update(px=fit(h["text"].upper(), "display", brand, room, most))
    elif name in ("cover_story", "neon_word"):
        h = hero[0]
        h.update(px=fit(h["text"].upper(), "display", brand, 940, 430))
        h.update(top=round(max(70, min(head["top"] - h["px"] * .62, 420))))
        item["matte"] = True
    elif name == "arc_text":
        h = hero[0]
        r = round(min(hh + 70, max(hh * .8, head["y"] - 260)))  # clear of the hair when there is room, else behind the head
        aside = max(200, min(head["x"], W - head["x"]) - 50)  # the whole curve stays inside the frame
        half = np.arcsin(min(.97, aside / (r + 90)))
        h.update(arc=dict(cx=round(head["x"]), cy=round(head["y"]), r=r, px=max(54, fit(h["text"].upper(), "big", brand, 2 * half * r * .94, 130))))
        item["matte"] = True
    elif name == "type_stack":
        left, right = head["l"] - 70, W - head["r"] - 70
        wide, side = (left, "left") if left >= right else (right, "right")
        if wide < 330:  # a close-up: the stack stands across the chest
            wide, side = 880, "centre"
        y = head["top"] + hh * .1 if side != "centre" else head["chin"] + 30
        for k, h in enumerate(hero):
            kind = ("thin", "heavy", "script", "heavy")[k % 4]
            text, style = (h["text"].upper(), "display") if kind == "heavy" else (h["text"], "serif" if kind == "script" else "small")
            px = max(44, fit(text, style, brand, wide, 190 if kind == "heavy" else 118))
            h.update(px=px, kind=kind, y=round(y))
            y += px * (.9 if kind == "heavy" else 1.04)
        item.update(stack=dict(side=side, x=60 if side == "left" else W - 60 if side == "right" else 0))
        if side == "centre":
            item["band"] = safe([round(y) + 16, SAFE_BOTTOM])
    elif name == "ring_text":
        h = hero[0]
        r = round(min(hh * 1.05 + 40, head["y"] - 150, 430))
        px = max(50, min(84, round(r * .2)))
        body = brand.get("ring") == "body"  # as in the barsol reels: a big tilted ring round the chest, the near half in front of the speaker
        if body:
            r, px = 500, 104
        around = 2 * math.pi * r / px
        times = max(1, round(around / (width(h["text"].upper() + "  •  ", "big", brand) + .09 * (len(h["text"]) + 5))))
        h.update(ring=dict(cx=round(head["x"]), cy=round(head["chin"] + hh * .35) if body else round(head["y"]), r=r, px=px, times=times, **({"tilt": 64} if body else {})))
        item["matte"] = True
    elif name == "floor_text":
        h = hero[0]
        parts = [w["text"] for w in h["words"]][:3]
        h.update(lines=[dict(text=t, px=fit(t.upper(), "big", brand, 560, 170)) for t in parts[:2]], top=band[0] - 60)  # the ground widens towards the viewer, so the words start narrow
        item.update(front=True, band=safe([band[0] + 210, band[1]]))
    elif name == "ribbon_text":
        h = hero[0]
        y = round(min(band[0] + 60, SAFE_BOTTOM - 420))
        h.update(ribbon=dict(y=y, px=max(54, fit(h["text"].upper(), "big", brand, 900, 96))))
        item.update(front=True, edge=True, band=safe([y + 170, band[1]]))
    elif name == "depth_words":
        low = head["chin"] + 330 > SAFE_BOTTOM - 150  # no room under the chin: the side words stand beside the face, the captions under it
        spots = [(head["x"], max(SAFE_TOP + 110, head["top"] - .15 * hh)), (max(190, head["l"] - 150), head["top"] + .45 * hh if low else head["chin"] + 90),
                 (min(W - 190, head["r"] + 150), head["top"] + .8 * hh if low else head["chin"] + 220)]
        for k, h in enumerate(hero[:3]):
            h.update(x=round(spots[k][0]), y=round(spots[k][1]), px=fit(h["text"].upper(), "big", brand, 940 if k == 0 else 330, 330 if k == 0 else 110))
        item.update(matte=True, front=True, band=safe([round(head["chin"] + (20 if low else 330)), SAFE_BOTTOM]))
    elif name == "selection_box":
        h = hero[0]
        h.update(px=fit(h["text"], "big", brand, 760, 150))
        top, under = room_for(h["px"] * 1.4 + 60)
        h.update(top=top + 10)
        item.update(front=True, band=under)
    elif name == "callout":
        h = hero[0]
        right = head["x"] <= W / 2
        px = fit(h["text"], "big", brand, 360, 70)
        x1 = round(head["r"] + 10 if right else head["l"] - 10)
        x3 = round(min(W - 60 - width(h["text"], "big", brand) * px - px, x1 + 150) if right else max(60 + width(h["text"], "big", brand) * px + px, x1 - 150))
        h.update(px=px, call=dict(right=right, x1=x1, y1=round(head["y"]), x2=round((x1 + x3) / 2), y2=round(max(SAFE_TOP + 40, head["top"] - .35 * hh)), x3=x3))
    elif name == "tape_label":
        h = hero[0]
        h.update(px=fit(h["text"], "big", brand, 760, 130), top=band[0])
        item.update(front=True, band=safe([round(band[0] + h["px"] * 1.5 + 40), band[1]]))
    elif name == "echo_stack":
        h = hero[0]
        px = fit(h["text"].upper(), "display", brand, 980, 330)
        h.update(px=px, top=round(max(90, min(head["y"] - px * .86 * 1.5, 520))))
        item["matte"] = True
    elif name == "side_text":
        h = hero[0]
        widest = max(h["words"], key=lambda w: width(w["text"], "big", brand))["text"]
        px = max(64, fit(widest, "big", brand, max(240, head["l"] - 110), 124))
        h.update(px=px, left=56, top=round(max(SAFE_TOP + 20, head["y"] - px * len(h["words"]) / 2)))
    elif name == "playing_cards":
        for h in hero:
            h.update(px=min(fit(max(h["text"].split(), key=len), "big", brand, 250, 70), 70))
    elif name == "strike_replace":
        for k, h in enumerate(hero[:2]):
            h.update(px=fit(h["text"], "big", brand, 900, 104 if k == 0 else 150))
        top, under = room_for(hero[0]["px"] * 1.05 + hero[-1]["px"] * 1.05 + 40)
        for h in hero[:2]:
            h.update(top=top)
        item.update(front=True, band=under)
    elif name == "outline_echo":
        h = hero[0]
        px = fit(h["text"].upper(), "display", brand, 900, 190)
        top, under = room_for(px * 1.5 + 30)
        h.update(px=px, top=round(top + px * .55))
        item.update(front=True, band=under)
    elif name in ("outline_fill", "metal_text", "scribble_circle", "extruded_word", "liquid_stretch"):
        h = hero[0]
        px = fit(h["text"].upper(), "display", brand, 940, 300 if name == "extruded_word" else 220)
        top, under = room_for(px * .86 + 30)  # above the head when the space under the chin cannot hold the word and the captions
        h.update(px=px, top=top)
        item.update(front=True, band=under)
    elif name == "tiny_speaker_big_word":
        h = hero[0]
        px = fit(h["text"].upper(), "display", brand, 960, 420)
        top = SAFE_TOP + 40
        band_ = [round(top + px * .86 + 40), round(top + px * .86 + 340)]
        h.update(px=px, top=top)
        hair = head["top"] - .4 * hh
        item.update(matte=True, front=True, max_zoom=1.0, band=band_, tiny=round(max(.32, min(.6, (1920 - band_[1] - 30) / max(1, 1920 - hair))), 3))
    elif name == "pixel_block_text":
        h = hero[0]
        px = min(190, int(940 / max(1, len(h["text"]))))  # every letter of the pixel font is one size wide
        h.update(px=px, top=band[0] + 20)
        item.update(front=True, band=safe([round(band[0] + px * 1.3 + 50), band[1]]))
    elif name == "card_orbit":
        for h in hero:
            h.update(px=fit(max(h["text"].split(), key=len), "big", brand, 490, 140))
    elif name == "text_window":
        h = hero[0]
        px = fit(h["text"].upper(), "display", brand, 1000, 760)
        h.update(win=dict(px=px, y=round(min(head["y"] + px * .36, SAFE_BOTTOM - 320)), squeeze=brand.get("squeeze", 1)))
        item.update(edge=True, max_zoom=1.0, front=True, band=safe([round(min(head["y"] + px * .36, SAFE_BOTTOM - 320)) + 70, SAFE_BOTTOM]))
    elif name == "script_accent":
        h = hero[0]
        if brand.get("script"):  # this style writes the word in a real handwriting font: sized by that font's own widths
            h.update(px=round(min(250, 840 / max(.01, font(brand["script"], 0).getlength(h["text"]) / 200)), 1), top=band[0])
        else:
            h.update(px=fit(h["text"], "serif", brand, 860, 190), top=band[0])
        item.update(front=True, band=safe([round(band[0] + h["px"] * (1.35 if brand.get("script") else 1.05) + 50), band[1]]))
    elif name == "avatar_timeline":
        box_ = SHAPES[name]["box"]
        for h in hero:
            h.update(px=fit(h["text"], "big", brand, 620 / len(hero), 60))  # the labels stand side by side
        item.update(shrink=SHAPES[name], cardbox=list(box_), max_zoom=1.0, front=True, band=safe([box_[3] + 290, SAFE_BOTTOM]))
    elif name == "split_screen":
        h = hero[0]
        shared = item.pop("shared", False)  # a diagram stands on the panel too
        h.update(px=fit(h["text"], "big", brand, 900, 104 if shared else 150))
        item.update(shrink=SHAPES[name], cardbox=list(SHAPES[name]["box"]), max_zoom=1.0, edge=True, front=True, band=[980, 1130] if shared else [620, 900])  # the words stand on the panel, above the speaker
    elif name == "speaker_card":
        for k, h in enumerate(hero):
            h.update(y=CARD[3] + 40 + k * 98, px=fit(h["text"], "big", brand, 600, 62))
        item.update(shrink=True, cardbox=list(CARD), max_zoom=1.0, front=True, band=safe([CARD[3] + 46 + len(hero) * 98, SAFE_BOTTOM]))
    elif name == "stack_cards":
        top = 620 - (len(hero) * 170 + (len(hero) - 1) * 26) / 2
        for k, h in enumerate(hero):
            h.update(y=round(top + k * 196), px=fit(h["text"], "big", brand, 600, 76))


GOLD = "#f2c318"  # the headline colour of the owner's reference reel


def video_accent(seen):
    """The reference's gold comes first: its letters have a dark edge, so only a picture that is nearly all gold hides it. Else the colour that suits this picture best."""
    if scene_theme.closeness(dict(accent=GOLD), seen) <= .9:
        return GOLD
    hues, centres = np.array(seen["hues"]), np.arange(36) * 10 + 5
    crowd = lambda h: float(hues[np.abs((centres - h + 180) % 360 - 180) <= 40].sum() / max(hues.sum(), 1e-6))
    free = min(range(0, 360, 10), key=lambda h: crowd(h) + (.15 if 260 <= h <= 350 else 0) + min(abs(h - 45), 360 - abs(h - 45)) / 3600)  # empty in the picture, not a party pink, nearer gold if equal
    return "#" + "".join(f"{round(c * 255):02x}" for c in colorsys.hsv_to_rgb(free / 360, .72, .95))


def archive_photo(path):
    """A picture from the open archives: often a leaflet or an old print, never an advertisement's own shot."""
    note = Path(path).with_suffix(".json")
    return note.is_file() and str(read_json(note).get("licence", "")).lower() not in ("pexels", "pixabay", "coverr", "pixabay content license", "pexels license")


def readable_accent(wanted, fallback):
    """The director's colour, kept bright and clear enough to read as lettering. Anything that is not #rrggbb gives the style's own."""
    text = str(wanted or "").strip()
    if len(text) != 7 or text[0] != "#" or any(c not in "0123456789abcdefABCDEF" for c in text[1:]):
        return fallback
    h, s, v = colorsys.rgb_to_hsv(*(int(text[i:i + 2], 16) / 255 for i in (1, 3, 5)))
    s = min(s, .9) if s < .15 else min(max(s, .4), .9)  # a near-white or grey stays neutral, a colour stays a colour
    return "#" + "".join(f"{round(c * 255):02x}" for c in colorsys.hsv_to_rgb(h, s, max(v, .78)))


def build(cut, words, faces, shots, rules, duration, matte=True, fetch=False, beats=()):
    """matte: a cutout of the speaker will be made, so graphics may stand behind them. beats: moments of the music, for scene changes to land on."""
    kit, sets = scene_director.templates(), scene_theme.themes()
    look = looks.get(cut.look)
    strict = bool(look.get("only"))  # a style learned from the reference reels: its look is kept exactly, the director does not redesign it
    if look.get("accents"):
        cut = accents.add(cut, words, [n for n in kit if n in look["only"] and (matte or "matte" not in kit[n].get("needs", ()))])
        if look.get("features"):  # a named feature is shown, not only said
            cut = features.apply(cut, words, kit)
        if matte and look.get("lockups"):
            cut = accents.lockups(cut, words)
    if look.get("calm"):  # only the speaker and the few tools of a clean reel: no white pages, no decorations
        kept = [x if x.template in ("speaker_title", *look["only"]) else x.model_copy(update=dict(template="speaker_title")) for x in cut.scenes]
        if "story_scene" in look["only"]:
            for k, x in enumerate(kept):
                named = any(x.first <= b.word <= x.last for b in cut.brolls or [])
                beside = any(0 <= j < len(kept) and kept[j].template == "story_scene" for j in (k - 1, k + 1))
                if k and named and x.template == "speaker_title" and not beside and [x.first, "story_scene"] not in (cut.avoid or []):
                    kept[k] = x.model_copy(update=dict(template="story_scene"))
        cut = cut.model_copy(update=dict(visuals=[], scenes=kept))
    own = {} if strict else custom.design(cut.design, sets)  # in the older styles what the director chose wins over the editing style
    brand = {**read_json(KIT / "brand.json"), **sets.get(cut.theme, sets[scene_theme.DEFAULT]), **look.get("brand", {}), **{k: v for k, v in own.items() if k != "theme"}}
    if brand.get("accent_by_director"):  # one accent for the whole video, chosen by the director to suit the picture
        picked = video_accent(scene_theme.look(faces, shots))  # the director gave none: the reference's gold, or a colour made from this picture
        brand["accent"] = readable_accent((cut.design or {}).get("accent"), picked)
    turn = lambda own, every: tuple(own) if strict and own else tuple(dict.fromkeys([*(own or ()), *every]))  # the style's own take turns; the older styles add every other one after them
    swaps_of = tuple(x for x in turn(look.get("swap"), SWAP) if x not in SHAKY)
    covers_of, reveals_of = turn(look.get("cover"), COVER), turn(look.get("reveal"), REVEAL)
    if look.get("hero"):  # this style sets its strong words in italic, or in heavy letters
        cut = cut.model_copy(deep=True)
        for s in cut.scenes:
            for e in s.emphasis:
                e.style = look["hero"] if e.style != "pill" else e.style
    if look.get("zooms") == "few":
        cut = cut.model_copy(update=dict(zooms=cut.zooms[::2]))
    W, H, fps = (rules["frame"][k] for k in ("width", "height", "fps"))
    snap = lambda t: round(round(t * fps) / fps, 4)
    headroom = look.get("brand", {}).get("framing") == "headroom"
    place_card, place_diagram = (partial(broll.place, least=300), partial(graphic.place, least=220)) if headroom else (broll.place, graphic.place)
    heads, scenes, warnings, used = shot_faces(faces, shots, W, H, headroom), [], list(cut.warnings), {}
    on_beat = 0
    chest = look.get("brand", {}).get("close_up") == "chest"
    # the speaker stepping back into a card is a change of picture: never twice in a row, and in at most a third of the scenes
    may_step_back = lambda: not (scenes and scenes[-1].get("roomy")) and sum(bool(x.get("roomy")) for x in scenes) < max(2, len(cut.scenes) // 3)
    sfx_family = look.get("sfx") or ("sharp" if look.get("zooms") == "many" else "soft")  # loud styles get the sharper sounds
    for i, s in enumerate(cut.scenes):
        begin = 0.0 if i == 0 else scenes[-1]["end"]
        if i + 1 < len(cut.scenes):
            nxt = cut.scenes[i + 1].first
            end = snap(max(words[nxt].start - .04, min(words[nxt - 1].end, words[nxt].start)))
            near = beat_near(beats, end, min(words[nxt - 1].end, words[nxt].start), words[nxt].start)
            if near is not None and snap(near) > begin + .3:
                end, on_beat = snap(near), on_beat + 1
        else:
            end = snap(duration)
            if words[s.last].end < duration - 2:  # nobody speaks any more: do not freeze the last words on screen
                end = snap(words[s.last].end + .8)
        name, head = s.template, face_at(heads, begin + .01)
        behind_ = None
        if headroom:  # the speaker moves about: big words, curves and captions go by where the face is in THIS scene
            head = head_now(faces, head, begin, end)
        m = kit[name]
        lift, card_spot, roomy, picture = 0, None, False, next((b for b in cut.brolls if s.first <= b.word <= s.last), None)
        if m.get("alone"):  # the template owns the whole picture: no photo card, diagram or icon on top
            picture = None
        if picture and not m["fullscreen"] and not s.quote and name not in ("photo_cards", "top_photo"):
            path, credit, note = broll.find(picture.subject, fetch, picture.query, picture.kind)
            if path and matte and brand.get("backdrop"):  # the owner does not want small photo cards: the speaker is put into the photo
                behind_, path = (str(path), credit), None
            card_spot, lift = lifted(place_card, head, H) if path else (None, 0)
            warnings += [note] if note else []
            if path and not card_spot and chest:  # a close-up in a style that never shrinks the speaker: the picture sits on the chest
                card_spot, lift = under(head, 700, 230)
            if path and not card_spot and (chest or not may_step_back()):
                warnings.append(f"{begin:.1f} s: no room beside the face for the picture of {picture.subject}")
            elif path and not card_spot:  # a close-up: the speaker steps back and the picture stands under them
                card_spot, roomy = dict(x=190, y=ROOM["box"][3] + 36, w=700, h=290, band=[ROOM["box"][3] + 340, SAFE_BOTTOM]), True
        photo = clip = None
        if name == "story_scene" and picture:  # a moving picture first
            clip, note = broll.find_clip(picture.subject, fetch, picture.query, picture.kind)
            warnings += [note] if note else []
        if name in ("story_scene", "taped_photo") and not clip:  # the picture given for this scene becomes the frame's picture
            photo = broll.find(picture.subject, fetch, picture.query, picture.kind)[0] if picture else None
            if photo and brand.get("lockup") == "earthy":  # a still stock picture as the whole frame looked cheap: her own footage or the speaker
                photo = None
            if not photo:
                calm = bool(look.get("calm"))  # the reference reels have no plain page: the speaker stays
                warnings.append(f"{begin:.1f} s: no picture for {name}, so " + ("the speaker stays" if calm else "the words are shown on a plain ground"))
                name = "speaker_title" if calm else "fullscreen_text"
                m = kit[name]
        shots_ = []
        if name in ("photo_cards", "top_photo"):
            for b in [b for b in cut.brolls if s.first <= b.word <= s.last][:3]:
                found = broll.find(b.subject, fetch, b.query, b.kind)[0]
                if found and not (brand.get("lockup") == "earthy" and archive_photo(found)):
                    shots_.append((str(found), b.subject, words[b.word].start))
            moving = None
            if not shots_ and brand.get("lockup") == "earthy" and picture:  # no photo arrived: show a video of it instead
                moving = broll.find_clip(picture.subject, fetch, picture.query, picture.kind)[0]
            if moving:
                name, clip = "story_scene", moving
                m = kit[name]
            elif not shots_:
                warnings.append(f"{begin:.1f} s: no picture for {name}, so the speaker stays")
                name = "speaker_title"
                m = kit[name]
        wall = []
        if name == "photo_wall":  # the pictures already found for this video, the nearest ones first
            for b in sorted(cut.brolls, key=lambda b: abs(b.word - s.first)):
                found = broll.find(b.subject, fetch, b.query, b.kind)[0]
                if found and str(found) not in wall:
                    wall.append(str(found))
            if len(wall) < 3:
                warnings.append(f"{begin:.1f} s: fewer than 3 pictures for the photo wall, so the speaker is shown with a title")
                name = scene_director.SPEAKER
                m = kit[name]
        hero = make_heroes(s, m, words, begin)
        column = cutout_column(head, W) if name == "paper_cutout" else None
        if ("matte" in m.get("needs", ()) and not matte) or (m.get("hero") and not hero) or (len(hero) < m.get("least", 0)) or (m.get("face") and not head["found"]) or (name == "paper_cutout" and not column) or (name == "text_window" and hero and len(hero[0]["text"]) > 8) or ((m.get("textfx") or m.get("latin")) and not all(h["text"].isascii() or h["text"].replace("’", "'").isascii() for h in hero)):
            warnings.append(f"{begin:.1f} s: {name} is not possible here, so the speaker is shown with a title")
            name, hero, column = scene_director.SPEAKER, [], None
            m = kit[name]
        band, full, max_zoom = safe(m["band"]), m["fullscreen"], 1.42
        if name == "story_scene" and brand.get("story") == "card":  # the words stand large on the picture, not in a strip under it
            band = [880, 1300]
        if not full and name != "paper_cutout" and (headroom or "matte" not in m.get("needs", ())):  # words never sit on the face
            here = [head] if headroom and head["found"] else [h for k, h in enumerate(heads) if h["start"] < end and (heads[k + 1]["start"] if k + 1 < len(heads) else duration) > begin and h["found"]]
            spare = 0 if m.get("under_face") else .35  # elsewhere words may sit on the speaker and partly on the lower face
            free = lambda z: all(h["y"] + (h["chin"] - h["y"]) * z <= band[0] + spare * (h["chin"] - h["top"]) for h in here)
            if here and not free(1.0) and band[1] > min(h["top"] for h in here):  # the face sits low: use the space under it, else the space above it
                low = max(h["chin"] for h in here) + 10
                top = min(h["top"] - .45 * (h["chin"] - h["top"]) for h in here) - 10
                bottom = min(SAFE_BOTTOM, round(rules["zones"]["bottom_unsafe"][0] * H))
                if bottom - low >= (130 if headroom else 200):  # with headroom the room above the head belongs to diagrams and pictures: the words stay under the chin, as in the reference reels
                    band = [round(low), bottom]
                elif headroom and "matte" in m.get("needs", ()):  # the room above belongs to the big word
                    band = [bottom - 190, bottom]
                elif top - H * .1 >= 260:
                    band = [round(H * .1), round(top)]
                else:
                    warnings.append(f"{begin:.1f} s: no free space for text beside the face")
            while max_zoom > 1 and band[0] > H * .3 and not free(max_zoom):
                max_zoom = round(max_zoom - .02, 2)
        drawing, spot_g = next((g for g in cut.graphics if s.first <= g.word <= s.last), None), None
        if drawing and name == "split_screen" and {scene_director.norm(t) for h in hero for t in h["text"].split()} <= {scene_director.norm(t) for x in [drawing.title, *drawing.items] for t in str(x).split()}:
            drawing = None  # the panel already says it
        if drawing and name == "split_screen" and drawing.kind not in graphic.PICTURES and not s.quote and not card_spot:
            spot_g = dict(x=80, y=330, w=920, h=540, band=[980, 1130])  # the diagram stands on the panel, under its phrase; the words go to the top of the speaker's half
        elif drawing and not m["fullscreen"] and not m.get("alone") and not s.quote and not card_spot:
            spot_g, lift = lifted(place_diagram, head, H)
            if not spot_g and chest:
                spot_g, lift = under(head, 900, 210)
            if not spot_g and (chest or not may_step_back()):
                warnings.append(f"{begin:.1f} s: no room beside the face for the {drawing.kind} graphic")
            elif not spot_g:  # a close-up: the speaker steps back and the diagram stands under them
                spot_g, roomy = dict(x=80, y=ROOM["box"][3] + 30, w=920, h=300, band=[ROOM["box"][3] + 344, SAFE_BOTTOM]), True
        max_w = MAX_W
        if spot_g:
            band, max_zoom = spot_g["band"] or band, min(max_zoom, 1.08)
        if card_spot:
            band, max_zoom = card_spot["band"] or band, min(max_zoom, 1.08)
        above = next((x for x in (spot_g, card_spot) if x and not x["band"]), None)
        if above and band[0] < above["y"] + above["h"] + 10 and head["found"]:  # the words were up there too: they go under the chin
            band = [round(head["chin"]) + 10, SAFE_BOTTOM]
        if column:
            band, max_w = [max(170, round(head["y"] - 380)), round(head["y"] + 380)], column["width"] - 40
        band = safe(band)
        last = s.quote.first - 1 if s.quote else s.last
        icon = None if m.get("visual") is False or m.get("alone") or card_spot or spot_g or behind_ else next((v for v in cut.visuals or [] if s.first <= v.word <= s.last and (v.icon == scene_visuals.NUMBER or "number" not in v.icon)), None)
        digits = scene_visuals.number(words[icon.word].text) if icon and icon.icon == scene_visuals.NUMBER else None
        echo = bool(m.get("echo")) and not strict  # the reference styles never show the same words twice, large and again as captions
        skip = (set() if echo else {w["i"] for h in hero for w in h["words"]}) | ({icon.word} if digits else set())
        says = said_by(drawing, s, words) if spot_g and drawing else set()  # the owner's rule: the same text is never shown twice
        skip |= says
        if spot_g and drawing and not echo:  # nor is a phrase the diagram shows set large again in the captions
            drawn = {scene_director.norm(t) for x in [drawing.title, *drawing.items] for t in str(x).split()} - {""}
            s = s.model_copy(update=dict(emphasis=[e for e in s.emphasis if not all(scene_director.norm(words[i].text) in drawn for i in range(e.first, e.last + 1))]))
        groups = make_groups(s.first, last, SimpleNamespace(emphasis=[]) if echo else s, words, band, brand, skip, max_w) if last >= s.first else []
        lifted_out = sorted({w["i"] for h in hero for w in h["words"]}) if not echo else []
        between = {k for a, b in zip(lifted_out, lifted_out[1:]) if strict and 1 < b - a <= 3 and all(scene_director.norm(words[j].text) in scene_director.WEAK for j in range(a + 1, b)) for k in range(a + 1, b)}
        if strict and len(lifted_out) > 1 and fullscreen_heroes(m):
            k = lifted_out[0] - 1
            while k >= s.first and scene_director.norm(words[k].text) in ("are", "is", "or", "and", "the", "a", "an"):
                between.add(k)
                k -= 1
        for h in lifted_out if strict else []:
            k = h + 1
            if (k <= last and k not in lifted_out and scene_director.norm(words[k].text) in ("for", "of", "to", "and", "or", "with", "on", "at", "in")
                    and (k == last or k + 1 in lifted_out)):
                between.add(k)
        if strict and fullscreen_heroes(m) and len(lifted_out) > 1 and s.first < lifted_out[0] and lifted_out[-1] < last:
            between |= set(range(s.first, last + 1)) - set(lifted_out)  # words taken from the middle of a line leave a broken one: the cards carry it
        if between:  # 'softwares or CRMs' stand large: the lone 'or' left behind in the captions reads as a mistake
            groups = make_groups(s.first, last, s, words, band, brand, skip | between, max_w)
        label = " ".join([*([drawing.title, *drawing.items] if spot_g and drawing and drawing.kind not in graphic.PICTURES else []), picture.subject if card_spot and picture else ""])
        groups, said = said_again(groups, words, {scene_director.norm(t) for t in label.split()} - {""}) if strict and label.strip() and not echo else (groups, [])
        if strict and (skip or between or said):  # a caption of joiners alone ('are' left under a big figure) reads as a mistake
            lone = [g for g in groups if all(scene_director.norm(words[k].text) in LEFT_ALONE for l in g for k in l["idx"])]
            groups = [g for g in groups if g not in lone]
            said = sorted({*said, *(k for g in lone for l in g for k in l["idx"])})
        order = ANIM.get(name, ANIM[None])
        item = dict(type=name, start=begin, end=end, fullscreen=full, band=band, max_zoom=max_zoom, first=s.first, last=s.last, reason=s.reason, anim=order[used.get(name, 0) % len(order)], groups=[])
        used[name] = used.get(name, 0) + 1
        said = sorted({*said, *between})
        if said:
            item["said"] = said
        if behind_:
            item.update(backdrop=behind_[0], credit=behind_[1], matte=True)
        if name == "split_screen" and spot_g:
            item["shared"] = True
        for g in groups:
            if band[1] - band[0] > 700 and not column:
                enlarge(g, band, brand, words)
            dress(g, s)
            item["groups"].append(dict(first=g[0]["idx"][0], lines=[dict(style=l["style"], accent=l["accent"], px=l["px"],
                                  words=[dict(i=k, text=show(words[k].text), start=words[k].start) for k in l["idx"]]) for l in g]))
        if hero:
            lay_out(name, item, hero, head, band, brand, W, matte, sum(x.get("type") == "word_lockup" for x in scenes))
            item["hero"] = hero
            if item.get("front"):
                item["groups"] = []
                for g in make_groups(s.first, last, SimpleNamespace(emphasis=[]) if echo else s, words, item["band"], brand, skip, max_w) if last >= s.first else []:
                    item["groups"].append(dict(first=g[0]["idx"][0], lines=[dict(style=l["style"], accent=l["accent"], px=l["px"],
                                          words=[dict(i=k, text=show(words[k].text), start=words[k].start) for k in l["idx"]]) for l in g]))
        if name in ("green_screen", "line_art", "money_rain"):
            if name == "money_rain" and brand.get("lockup") == "earthy" and matte:  # real notes fall behind the speaker
                rain = broll.find_clip("Rupee notes", fetch, "indian rupee notes falling", "photo")[0]
                if rain:
                    item["rain"] = str(rain)
            item["matte"] = bool(matte)  # it has no large words, so lay_out() is not called for it
        if m.get("world"):
            item["world"] = True
        if photo:
            item["photo"] = str(photo)
        if name == "top_photo":
            item.update(matte=True, front=False, shots=dict(pics=[shots_[0][0]], items=[dict(h=round(max(640, min(900, head["chin"] + 60))))]))
        if name == "photo_cards":  # beside and above the head, behind the cut-out speaker
            hair = head["top"] - .3 * (head["chin"] - head["top"])
            y = round(max(SAFE_TOP + 20, hair - 300))
            spots = {1: [(250, max(SAFE_TOP + 20, round(hair - 400)), 580, 420, -2)], 2: [(30, y, 430, 380, -5), (620, y + 70, 430, 380, 5)],
                     3: [(30, y + 120, 390, 340, -6), (660, y + 150, 390, 340, 6), (340, SAFE_TOP + 10, 400, 300, 0)]}[len(shots_)]
            item.update(matte=True, front=False, shots=dict(pics=[p for p, _, _ in shots_], items=[dict(x=x, y=top, w=w, h=h, tilt=tilt, label=label, at=round(max(begin + .05, at - .1), 3))
                                                                                                    for (x, top, w, h, tilt), (_, label, at) in zip(spots, shots_)]))
        if clip:
            item["clip"] = str(clip)
            item.pop("world", None)  # the page stays clear: the clip is under it
        if m.get("look"):  # spotlight, two colours, print dots: the camera draws these on the speaker
            item["look"] = m["look"]
        if name == "face_hud":
            wide, tall_ = head["r"] - head["l"], head["chin"] - head["top"]
            item["hud"] = [round(head["l"] - .22 * wide), round(max(SAFE_TOP - 60, head["top"] - .38 * tall_)), round(head["r"] + .22 * wide), round(head["chin"] + .08 * tall_)]
            item["max_zoom"] = 1.04  # the frame must stay on the face
        if name in ("freeze_frame", "cinema_strip"):
            item.update(shrink=SHAPES[name], cardbox=list(SHAPES[name]["box"]), max_zoom=1.0, band=safe([SHAPES[name]["box"][3] + (150 if name == "freeze_frame" else 60), SAFE_BOTTOM]), **({"freeze": True} if name == "freeze_frame" else {"edge": True}))
            item["groups"] = [dict(first=g[0]["idx"][0], lines=[dict(style=l["style"], accent=l["accent"], px=l["px"], words=[dict(i=k, text=show(words[k].text), start=words[k].start) for k in l["idx"]]) for l in g])
                              for g in make_groups(s.first, last, s, words, item["band"], brand, skip, max_w)] if last >= s.first else []
        if name == "phone_frame":
            item.update(shrink=SHAPES[name], cardbox=list(SHAPES[name]["box"]), max_zoom=1.0, band=safe([SHAPES[name]["box"][3] + 50, SAFE_BOTTOM]))
            item["groups"] = [dict(first=g[0]["idx"][0], lines=[dict(style=l["style"], accent=l["accent"], px=l["px"], words=[dict(i=k, text=show(words[k].text), start=words[k].start) for k in l["idx"]]) for l in g])
                              for g in make_groups(s.first, last, s, words, item["band"], brand, skip, max_w)] if last >= s.first else []
        if name == "clone_trio":
            item.update(matte=True, clones=True)
        if name == "sticker_speaker":
            item.update(matte=True, outline="hold", burst=[round(head["x"]), round(head["y"])])
        if name == "photo_wall":
            item["wall"] = wall[:6]
        if name == "taped_photo" and picture:
            item["label"] = picture.subject.title()[:28]
        if name == "dashed_outline":
            item.update(matte=True, outline="dash")
        if name == "face_collage":
            item.update(collage=face_track(faces, heads, begin, end) or [[begin, head["l"], head["top"], head["r"], head["chin"]]], max_zoom=1.0, band=[1180, SAFE_BOTTOM])
            item["groups"] = [dict(first=g[0]["idx"][0], lines=[dict(style=l["style"], accent=l["accent"], px=l["px"], words=[dict(i=k, text=show(words[k].text), start=words[k].start) for k in l["idx"]]) for l in g])
                              for g in make_groups(s.first, last, s, words, item["band"], brand, skip, max_w)] if last >= s.first else []
        if column:
            item.update(matte=True, shift=column["dx"], col=dict(left=column["left"], width=column["width"]), glow=[round(head["x"] + column["dx"]), round(head["y"])])
        if name == "floating_cards":
            item["chips"] = place_chips(make_beats(s, words, begin, end, 2, 3), head, W)
        if name == "phone_steps":
            item["beats"] = make_beats(s, words, begin, end, 2, 4)
        if name == "chart_grow":
            said = " ".join(norm(words[k].text) for k in range(s.first, s.last + 1))
            item["down"] = bool(re.search(r"\b(down|fall|falls|fell|drop|dropped|loss|lose|losing|less|decline|worse|girta|gira|ghata|kam|nuksaan)\b", said))
        if name == "doodle_boil":
            wide = head["r"] - head["l"]
            item["doodle"] = dict(left=round(head["l"] - .2 * wide), right=round(head["r"] + .2 * wide), top=round(max(230, head["top"] - .25 * (head["chin"] - head["top"]))), eye=round(head["y"]))
        if icon:
            item["visual"] = dict(word=icon.word, icon=icon.icon, at=round(max(begin + .1, words[icon.word].start - .08), 3), out=end)
            if digits:
                item["visual"].update(digits=digits, px=round(min(430, 860 / (width(digits, "big", brand) + .05 * len(digits)))))
            elif icon.icon.startswith("emoji:"):
                item["visual"].update(emoji=True)
            else:
                curated = scene_visuals.index().get(icon.icon)
                item["visual"].update(paths=scene_visuals.paths(icon.icon) if curated else scene_library.paths(icon.icon), motion=curated["motion"] if curated else "pop")
        pics = None
        if spot_g and drawing.kind in graphic.PICTURES:  # a diagram made of pictures: only the items whose picture exists are shown
            how, need = graphic.PICTURES[drawing.kind]
            got = [(it, broll.find(it, fetch, it, how)[0]) for it in drawing.items]
            got = [(it, str(p)) for it, p in got if p]
            if len(got) < need:
                warnings.append(f"{begin:.1f} s: too few pictures for the {drawing.kind} graphic, so it is left out")
                spot_g = None
            else:
                was = drawing.items[drawing.highlight] if 0 <= drawing.highlight < len(drawing.items) else None
                drawing = drawing.model_copy(update=dict(items=[it for it, _ in got], highlight=next((k for k, (it, _) in enumerate(got) if it == was), -1)))
                pics = [p for _, p in got]
        if spot_g:
            at = max(begin + .08, words[drawing.word].start - .1)
            at = max(begin + (.45 if name == "split_screen" else .08), min(at, end - 1.4))  # on the split panel: once the panel is there
            item["graphic"] = dict(kind=drawing.kind, title=drawing.title, items=drawing.items, value=drawing.value, values=drawing.values, highlight=drawing.highlight,
                                   bad=drawing.bad, at=round(at, 3), out=round(end, 3), says=sorted(says), **{k: spot_g[k] for k in ("x", "y", "w", "h")}, **({"pics": pics} if pics else {}))
        if roomy and "shrink" not in item and (("graphic" in item) or card_spot):
            item.update(shrink=ROOM, cardbox=list(ROOM["box"]), max_zoom=1.0, roomy=True)
        if lift:
            item["lift"] = lift
        if card_spot and not look.get("calm"):
            at = max(begin + .1, words[picture.word].start - .08)
            at = max(begin + .1, min(at, end - 1.7))  # long enough to be seen
            item["broll"] = dict(src=str(path), whole=picture.kind == "name", label=picture.subject.title(), credit=credit, at=round(at, 3), out=round(min(end, at + 3.6), 3),
                                 **{k: card_spot[k] for k in ("x", "y", "w", "h")})
        for k in ("caption_colour", "caption_letters", "caption_look"):  # what the director chose for this scene's captions
            if getattr(s, k):
                item[k] = getattr(s, k).strip().lower()
        if s.quote:
            card = [dict(i=k, text=words[k].text, start=words[k].start) for k in range(s.quote.first, s.quote.last + 1)]
            letters = sum(len(w["text"]) + 1 for w in card)
            item.update(card=card, card_px=82 if letters <= 46 else 68 if letters <= 80 else 56, feed_at=round(begin + .22, 3))
        for e in ([] if strict else custom.effects(cut.effects, len(words))):  # shapes the director invents are not in the reference reels
            if s.first <= e["word"] <= s.last:
                at = round(min(max(begin, words[e["word"]].start - .08), max(begin, end - .5)), 3)
                shown = [custom.height(m) for m in item.get("made", []) if m["out"] > at and m["at"] < at + e["seconds"]]
                spot = custom.place(e, head, full, item["band"] if item["groups"] else None, shown)
                if spot:
                    item.setdefault("made", []).append({**e, **spot, "at": at, "out": round(min(end, at + e["seconds"]), 3)})
        scenes.append(item)

    if scenes[-1]["end"] < duration - .1:
        scenes.append(dict(type="outro", start=scenes[-1]["end"], end=snap(duration), fullscreen=False, band=[0, 0], max_zoom=1.1, first=len(words), last=len(words) - 1, reason="no speech", groups=[]))

    covers = reveals = swaps = 0  # the transitions take turns, the style's own first
    if brand.get("captions"):  # the captions of the reference reels: a few words at a time, two lines, low on the chest
        for s in scenes:
            if s["type"] == "word_lockup" and s.get("hero"):
                pick = next((x.lettering for x in cut.scenes if x.first == s.get("first")), "")
                s["lettering"] = pick if pick in ("italic", "script") else ""
                lockup_lead(s, under=brand.get("lockup") == "gold")
            if brand["captions"] == "word":
                one_word_captions(s, face_at(heads, s["start"] + .01), stacked=brand.get("motion") == "reveal")
            else:
                caption_chunks(s, face_at(heads, s["start"] + .01), low=brand["captions"] == "gold")
        if brand["captions"] == "gold":  # hand-written, heavy gold, gold label: the second line changes its lettering in turn
            looks_ = dict(script=0, highlight=1, chip=2, underline=3, lockup=4, stack=5)
            for k, (s, g) in enumerate((s, g) for s in scenes for g in s["groups"] if g.get("duo")):
                g["v"] = looks_.get(s.get("caption_look"), (4, 1, 0, 3, 4, 2, 5)[k % 7])
                if g["v"] == 5 and sum(len(line["words"]) for line in g["lines"]) > 3:
                    g["v"] = 4  # a stack of more than three words would run out of its band
    seen_exits = []
    for i, s in enumerate(scenes):
        nxt = scenes[i + 1] if i + 1 < len(scenes) else None
        chosen = cut.scenes[i].transition.strip().lower() if i < len(cut.scenes) else ""  # the director's choice comes first
        if nxt is not None and brand.get("captions") and looks.get(cut.look).get("calm"):  # these reels cut cleanly, with a soft move at about every second change
            own = looks.get(cut.look)["swap"]
            s["exit"] = None
            pick = chosen if chosen in own else "" if chosen == "cut" or i % 2 else own[(i // 2) % len(own)]
            if pick and nxt["type"] != "outro":
                s["swap"] = pick
        elif nxt is not None and chosen == "cut":
            s["exit"] = None
        elif nxt is not None and nxt["fullscreen"] and chosen in COVER and chosen not in seen_exits[-2:]:
            s["exit"] = chosen
        elif nxt is not None and not nxt["fullscreen"] and s["fullscreen"] and chosen in REVEAL and chosen not in seen_exits[-2:]:
            s["exit"] = chosen
            if chosen == "iris":
                h = face_at(heads, nxt["start"] + .01)
                s["eye"] = [round(h["x"]), round(h["y"])]
        elif nxt is not None and not nxt["fullscreen"] and not s["fullscreen"] and chosen in SWAP and chosen not in SHAKY and chosen not in seen_exits[-3:] and not (chosen == "spin" and "spin" in seen_exits) and nxt["type"] != "outro":  # a spin only once in a video
            s["exit"], s["swap"] = None, chosen
        elif nxt is None:
            s["exit"] = None
        elif nxt["fullscreen"]:
            last_lines = s["groups"][-1]["lines"] if s["groups"] else []
            if s["type"] == "fullscreen_text" and any(l["style"] == "pill" for l in last_lines):
                s["exit"] = "zoom_through"
            else:
                s["exit"], covers = covers_of[covers % len(covers_of)], covers + 1
        elif s["fullscreen"]:
            s["exit"] = "slide_up" if nxt["type"] == "outro" else reveals_of[reveals % len(reveals_of)]
            reveals += 1
            if s["exit"] == "iris":
                h = face_at(heads, nxt["start"] + .01)
                s["eye"] = [round(h["x"]), round(h["y"])]
        else:
            s["exit"] = None
            if nxt["type"] != "outro":
                s["swap"], swaps = swaps_of[swaps % len(swaps_of)], swaps + 1
        seen_exits.append(s.get("exit") or s.get("swap"))
        s["from_flood"] = i > 0 and scenes[i - 1]["exit"] in COVER + ("zoom_through",)
        stop = s["card"][0]["start"] - .2 if "card" in s else s["end"]
        for k, g in enumerate(s["groups"]):
            g["in"] = s["start"] if k == 0 else round(max(s["start"], g["lines"][0]["words"][0]["start"] - .06), 3)
        for k, g in enumerate(s["groups"]):
            g["out"] = round(max(g["in"] + .2, s["groups"][k + 1]["in"] if k + 1 < len(s["groups"]) else stop), 3)
            g["hold"] = k + 1 == len(s["groups"]) and "card" not in s and (s["exit"] is not None or nxt_is_end(s, duration))
    camera = make_camera(scenes, cut.zooms, words)
    for s in (s for s in scenes if "visual" in s):
        v = s["visual"]
        if s["type"] == scene_visuals.SCENE:
            v.update(place="large", x=W // 2, y=690, size=620)
        elif s["type"] in ("blur_text", "fullscreen_text"):
            top = (s["band"][0] + s["band"][1] - max(tall(g["lines"]) for g in s["groups"])) / 2
            v.update(place="badge", x=W // 2, y=round(top - 150), size=220)
        else:
            spot = scene_visuals.place_badge(head_boxes(faces, heads, camera, v["at"], v["out"]), s["band"][0], W)
            room = s["band"][1] - s["band"][0] - max(tall(g["lines"]) for g in s["groups"]) if s["groups"] else 0
            if spot:
                v.update(place="badge", **spot)
            elif room >= 120:  # a close-up: on top of the text, under the chin
                size = min(190, round(room) - 14)
                v.update(place="badge", x=W // 2, y=s["band"][0] + size // 2, size=size)
                s["band"] = [s["band"][0] + size + 14, s["band"][1]]
            else:
                warnings.append(f"{v['at']:.1f} s: no free space beside the face for {v['icon']}")
                del s["visual"]
    for s in scenes:  # where the face is on screen in each scene: the page keeps every text off it (keepFaceClear in base.html)
        rect = not s["fullscreen"] and face_rect(faces, heads, camera, s)
        if rect:
            if s.get("col"):
                rect[2] = max(rect[0] + 1, min(rect[2], s["col"]["left"] - 8))
            s["face"] = rect
    if brand.get("accents"):  # the lines the director names as the ones that must hit hardest come first
        picked = [int(m["word"]) for m in ((cut.analysis or {}).get("key_moments") or []) if isinstance(m, dict) and m.get("as") == "type" and str(m.get("word", "")).isdigit()]
        add_accents(scenes, words, duration, picked)
    placed = ready_graphics(cut, words, scenes, brand, warnings)
    cutout = [[s["start"], s["end"]] for s in scenes if s.get("matte")]
    close, last = brand.get("end_card") or {}, scenes[-1]
    ending = None
    if close.get("text") and duration >= 12 and not last["fullscreen"] and not any(k in last for k in ("graphic", "broll", "hero", "visual", "chips", "doodle", "burst")):
        ending = dict(text=str(close["text"])[:28], handle=str(close.get("handle") or "")[:24], at=round(max(last["start"] + .3, duration - 2.2), 3))
    return dict(version=2, ready=placed, end=ending, sfx_family=sfx_family, source=cut.source, theme=cut.theme or scene_theme.DEFAULT, width=W, height=H, fps=fps, duration=round(duration, 3), brand=brand, intro=True, scenes=scenes, camera=camera, faces=heads,
                matte=cutout, zooms=[z.model_dump() | dict(t=words[z.word].start, text=words[z.word].text) for z in cut.zooms], warnings=warnings, beat_cuts=on_beat)


def lockup_lead(s, under=False):
    """The words said just before the huge word lie over it, so they leave the running captions: nothing is shown twice."""
    first = min(w["i"] for w in s["hero"][0]["words"])
    flat = [w for g in s["groups"] for line in g["lines"] for w in line["words"]]
    lead = [w for w in flat if w["i"] < first][-3:]
    while lead and sum(len(w["text"]) + 1 for w in lead) > 20:
        lead = lead[1:]
    s["lead"] = lead
    taken = {w["i"] for w in lead}
    if under:  # this style also writes a short line under the huge word
        last = max(w["i"] for w in s["hero"][0]["words"])
        tail = [w for w in flat if w["i"] > last][:2]
        if tail and sum(len(w["text"]) + 1 for w in tail) <= 18:
            h = s["hero"][0]
            s["tail"], s["tail_top"] = tail, round(h["top"] + h["px"] * (h["text"].count("\n") + 1) * 1.02)
            taken |= {w["i"] for w in tail}
    for g in s["groups"]:
        for line in g["lines"]:
            line["words"] = [w for w in line["words"] if w["i"] not in taken]
        g["lines"] = [line for line in g["lines"] if line["words"]]
    s["groups"] = [g for g in s["groups"] if g["lines"]]


NEVER_BIG = set("they them their we us our you your don't dont while even just will with this that then there here before after into from have has can let at is are the and or but so to of for how what when who why".split())


def one_word_captions(s, head, stacked=False):
    """One large word at a time at the chest; a very short word goes with the next."""
    flat = [(w, line["style"] != "small") for g in s["groups"] for line in g["lines"] for w in line["words"]]
    chunks, cur = [], []
    for pair in flat:
        cur.append(pair)
        if len(str(pair[0]["text"]).strip(".,!?")) > 3 or len(cur) == 2:
            chunks.append(cur)
            cur = []
    if cur:
        chunks.append(cur)
    if stacked:  # the reference reels: up to three words, the one that matters large, the others small above and below it
        chunks, cur = [], []
        for pair in flat:
            cur.append(pair)
            if len(cur) == 3 or str(pair[0]["text"]).rstrip().endswith((".", "?", "!", ",")):
                chunks.append(cur)
                cur = []
        if cur:
            chunks.append(cur)
    s["groups"] = [dict(first=c[0][0]["i"], word=True, lines=[dict(style="small", accent=any(k for _, k in c), px=100, words=[w for w, _ in c])]) for c in chunks]
    if stacked:  # as in the reference: most words small and plain; now and then one strong word, large, with the others around it, above the head
        high = round(head["top"] - .45 * (head["chin"] - head["top"]))  # the hair starts above the face box
        big, variant, lines = False, 0, int(s["start"] * 10)
        for g, c in zip(s["groups"], chunks):
            size = [(len(str(w["text"]).strip(".,!?")) + (4 if k else 0)) * (0 if norm(w["text"]) in scene_director.WEAK | scene_director.DULL | NEVER_BIG else 1) for w, k in c]
            big = not big and max(size) >= 5 and s["type"] in ("speaker_title", "story_scene") and not s.get("graphic")  # never on top of a headline or a graphic
            g.update(stack=size.index(max(size)) if big else -1)
            if not big:  # a small line is designed too: its strong word takes the video's colour, on a strip or with a line under it
                g.update(hot=size.index(max(size)) if max(size) >= 3 else len(size) - 1, mark=("colour", "strip", "line")[lines % 3])
                lines += 1
            if big:
                g.update(variant="ab"[variant % 2])
                variant += 1
                if not s["fullscreen"] and high - 340 >= SAFE_TOP:
                    g.update(top=high - 340, height=340)
    if s["fullscreen"]:
        s["band"] = [1160, 1350]
    elif head["chin"] + 70 <= SAFE_BOTTOM - (330 if stacked else 190):
        top = max(round(head["chin"]) + 70, 1040)
        s["band"] = [top, top + (330 if stacked else 190)]
    else:  # a close-up with the face low: where the two-line captions would stand, clear of the face
        s["band"] = low_band(head, False)


def caption_chunks(s, head, low=False):
    """Re-cuts a scene's captions into pieces of at most four words: a first line, and a second line that starts at the word that matters."""
    flat = [(w, line["style"]) for g in s["groups"] for line in g["lines"] for w in line["words"]]
    if not flat:
        return
    chunks, cur = [], []
    for word, style in flat:
        cur.append((word, style))
        if len(cur) == 5 or sum(len(str(w["text"])) + 1 for w, _ in cur) >= 20 or (len(cur) >= 3 and str(word["text"]).rstrip().endswith((".", "?", "!", ","))):
            chunks.append(cur)
            cur = []
    if len(cur) == 1 and chunks and len(chunks[-1]) < 5:
        chunks[-1] += cur
    elif cur:
        chunks.append(cur)
    groups = []
    for c in chunks:
        key = next((k for k, (_, style) in enumerate(c) if k > 1 and style != "small"), 0) or (0 if len(c) == 1 else len(c) - (1 if len(c) < 4 else 2))
        lines = [dict(style="small", accent=False, px=60, words=[x for x, _ in c[:key]]), dict(style="serif", accent=True, px=110, words=[x for x, _ in c[key:]])]
        groups.append(dict(first=c[0][0]["i"], duo=True, lines=[line for line in lines if line["words"]]))
    s["groups"] = groups
    top = 1180 if s["fullscreen"] else min(max(round(head["chin"]) + 40, 1150), SAFE_BOTTOM - 260)
    s["band"] = [top, SAFE_BOTTOM]
    if low:
        s["band"] = low_band(head, s["fullscreen"])


def low_band(head, fullscreen):
    """Where the two caption lines stand in the reference styles: as low as Instagram's own caption area allows (above y=1440),
    under the chin; above the head when the face itself is that low."""
    chin = 0 if fullscreen else round(head["chin"]) + 40
    if chin <= SAFE_BOTTOM - 270:
        return [SAFE_BOTTOM - 270, SAFE_BOTTOM]
    above = round(head.get("top", 0)) - 20
    if above - 270 >= SAFE_TOP:
        return [above - 270, above]
    return [min(chin, SAFE_BOTTOM - 200), SAFE_BOTTOM]


def beat_near(beats, end, earliest, latest, reach=.15):
    """The beat a scene change may move to: close to it, and in the silence between the two words, so no word is cut."""
    near = [b for b in beats if abs(b - end) <= reach and earliest - .005 <= b <= latest + .005]
    return min(near, key=lambda b: abs(b - end)) if near else None


def face_track(faces, heads, begin, end):
    """[t, x0, y0, x1, y1] of the main face on the output frame, for every analysed frame of the scene, smoothed."""
    rows = []
    for f in faces.frames:
        if begin - .1 <= f.t <= end + .1 and f.boxes:
            h = face_at(heads, f.t)
            sw, sh = faces.width * h["k"], faces.height * h["k"]
            x0, y0, x1, y1 = max(f.boxes, key=lambda b: (b[2] - b[0]) * (b[3] - b[1]))
            rows.append([f.t, x0 * sw + h["ox"], y0 * sh + h["oy"], x1 * sw + h["ox"], y1 * sh + h["oy"]])
    return [[round(r[0], 3)] + [round(float(np.median([q[k] for q in rows[max(0, i - 2):i + 3]]))) for k in range(1, 5)] for i, r in enumerate(rows)]


def nxt_is_end(s, duration):
    return s["end"] >= duration - .05


def face_rect(faces, heads, camera, s):
    """[x0, y0, x1, y1] of the face in output pixels over one scene, as the camera shows it (zoom, slide, the card or the small speaker).
    It covers most of where the face goes while the speaker moves; None when no face is seen."""
    out = []
    for f in faces.frames[::3]:
        if not (s["start"] <= f.t < s["end"]) or not f.boxes:
            continue
        b = max(f.boxes, key=lambda b: (b[2] - b[0]) * (b[3] - b[1]))
        h, z = face_at(heads, f.t), value(camera["zoom"], f.t)
        sw, sh = faces.width * h["k"], faces.height * h["k"]
        dx, dy = value(camera.get("shift", []), f.t), -value(camera.get("lift", []), f.t)
        x0, x1 = (h["x"] + (b[k] * sw + h["ox"] - h["x"]) * z + dx for k in (0, 2))
        y0, y1 = (h["y"] + (b[k] * sh + h["oy"] - h["y"]) * z + dy for k in (1, 3))
        c = value(camera.get("card", []), f.t)
        if s.get("shrink") and c > 0:  # the same move as carded()
            shape = s["shrink"] if isinstance(s["shrink"], dict) else None
            card, small = (shape["box"], shape["scale"]) if shape else (CARD, .62)
            k = 1 - c * (1 - small)
            tx = h["x"] + ((card[0] + card[2]) / 2 - h["x"]) * c - k * h["x"]
            ty = h["y"] + ((card[1] + card[3]) / 2 - 20 - h["y"]) * c - k * h["y"]
            x0, x1, y0, y1 = k * x0 + tx, k * x1 + tx, k * y0 + ty, k * y1 + ty
        if s.get("tiny"):
            k = s["tiny"]
            x0, x1, y0, y1 = k * x0 + 1080 * (1 - k), k * x1 + 1080 * (1 - k), k * y0 + 1920 * (1 - k), k * y1 + 1920 * (1 - k)
        out.append((x0, y0, x1, y1))
    if not out:
        return None
    a = np.array(out)
    x0, y0, x1, y1 = np.percentile(a[:, 0], 10), np.percentile(a[:, 1], 10), np.percentile(a[:, 2], 90), np.percentile(a[:, 3], 90)
    w, h_ = x1 - x0, y1 - y0
    return [round(float(x0 - .02 * w)), round(float(y0 - .06 * h_)), round(float(x1 + .02 * w)), round(float(y1 + .05 * h_))]


def make_camera(scenes, zooms, words):
    """Keyframes [time, value]. Zooms come from the chosen words; the speaker is already in place when a full-screen scene leaves.
    mono = black and white, shift = pixels the speaker moves sideways, outline = the sticker line around the cutout."""
    zoom, blur, dim, mono, shift, line, lift, whip, glitch, card, clones = [], [], [], [], [], [], [], [], [], [], []
    looks_, tilt = dict(spot=[], duo=[], dots=[]), []
    for i, s in enumerate(scenes):
        if s["fullscreen"]:
            continue
        before = scenes[i - 1] if i else None
        t0, soft = s["start"] - (.4 if before and before["fullscreen"] else 0), s["type"] == "blur_text"
        rest = 1.0  # every speaker scene starts from the same framing, so a scene change is not a jump of the face
        mine = [x for x in zooms if s["first"] <= x.word <= s["last"]]
        if mine and mine[0].move == "pull_back":
            rest = 1.2  # there must be something to pull back from
        rest = min(rest, s["max_zoom"])
        z = rest
        came = before.get("swap") if before else None
        out = s.get("swap")
        whip += [[t0, 460 if came == "whip" else 0], [t0 + .3, 0], [s["end"] - .26, 0], [s["end"] - .001, -460 if out == "whip" else 0]]
        tilt += [[t0, -5 if came == "tilt" else 0], [t0 + .3, 0], [s["end"] - .22, 0], [s["end"] - .001, 5 if out == "tilt" else 0]]
        if came == "spin":  # the picture comes out of a turn and settles; it goes into one at the end
            tilt[-4:-2] = [[t0, -30], [t0 + .3, 0]]
        if out == "spin":
            tilt[-2:] = [[s["end"] - .26, 0], [s["end"] - .001, 30]]
        glitch += [[t0, 1 if came == "glitch" else 0], [t0 + .22, 0], [s["end"] - .2, 0], [s["end"] - .001, 1 if out == "glitch" else 0]]
        if came == "through":  # out of the zoom: from very close, settling
            zoom += [[t0, 1.34], [t0 + .42, z]]
        elif came == "punch":  # arrive close and settle
            zoom += [[t0, min(z + .16, 1.42)], [t0 + .38, z]]
        else:
            zoom.append([t0, z])
        for x in mine:
            t = max(t0 + (.44 if came in ("punch", "through") else .02), words[x.word].start - .06)
            zoom.append([t, z])
            if x.move == "push":
                z = min(z + .08, s["max_zoom"])
                zoom.append([max(t + .3, s["end"] - .35), z])
                continue
            z = min(rest + ZOOM[x.move] if x.move != "pull_back" else 1.0, s["max_zoom"])
            zoom.append([t + (.7 if x.move != "pull_back" else .8), z])
        leaving = s["exit"] in COVER
        if not mine:
            z = min(z + .03, s["max_zoom"])  # a slow drift over the whole scene, never a jump
        zoom.append([s["end"] - (.32 if leaving else .034), z])
        if leaving:
            zoom.append([s["end"], z + .3])
        elif s.get("swap") == "through":  # into the picture
            zoom.append([s["end"], 1.75])
        elif s.get("swap") == "punch":
            zoom.append([s["end"], min(z + .22, 1.42)])
        level = 28 if soft else 0
        if came == "spin":
            blur += [[t0, 16], [t0 + .3, level]]
            dim.append([t0, .42 if soft else 0])
        elif came in ("defocus", "through"):  # comes into focus
            blur += [[t0, 22], [t0 + .34, level]]
            dim.append([t0, .42 if soft else 0])
        elif soft and before and not before["fullscreen"]:
            blur += [[t0, 0], [t0 + .4, level]]
            dim += [[t0, 0], [t0 + .4, .42]]
        elif not soft and before and before["type"] == "blur_text":
            blur += [[t0, 28], [t0 + .36, 0]]
            dim += [[t0, .42], [t0 + .36, 0]]
        else:
            blur.append([t0, level])
            dim.append([t0, .42 if soft else 0])
        end = s["end"] - (.32 if leaving else .26 if s.get("swap") in ("defocus", "through", "spin") else .034)
        blur.append([end, level])
        dim.append([end, .42 if soft else 0])
        if leaving:
            blur.append([s["end"], max(14, level)])
        elif s.get("swap") in ("defocus", "through"):
            blur.append([s["end"], 24])
        elif s.get("swap") == "spin":
            blur.append([s["end"], 16])
        on, off, dx = s["start"], s["end"] - .034, s.get("shift", 0)
        mono += [[on, 0], [on + .07, 1], [off - .07, 1], [off, 0]] if s.get("mono") else [[on, 0]]  # snaps, never fades
        up = s.get("lift", 0)
        before_up, after_up = (scenes[j].get("lift", 0) if 0 <= j < len(scenes) and not scenes[j]["fullscreen"] else 0 for j in (i - 1, i + 1))
        lift += [[on, before_up], [on + .34, up], [off - .28, up], [off, up if after_up else 0]] if up else [[on, 0]]
        shift += [[on, 0], [on + .34, dx], [off - .32, dx], [off, 0]] if dx else [[on, 0]]
        if s.get("outline") in ("hold", "dash"):  # the sticker or dashed line stays for the whole scene
            line += [[on, 0], [on + .12, 1], [off - .12, 1], [off, 0]]
        else:
            line += [[on, 0], [on + .1, 1], [min(on + .7, off - .3), 1], [min(on + 1.0, off), 0]] if s.get("outline") else [[on, 0]]
        card += [[on, 0], [on + .4, 1], [off - .3, 1], [off, 0]] if s.get("shrink") else [[on, 0]]
        clones += [[on, 0], [on + .4, 1], [off - .25, 1], [off, 0]] if s.get("clones") else [[on, 0]]
        for key, keys in looks_.items():  # spotlight fades, the print looks snap on the cut
            fade = .35 if key == "spot" else .05
            keys += [[on, 0], [on + fade, 1], [off - fade, 1], [off, 0]] if s.get("look") == key else [[on, 0]]
    clean = lambda keys: [[round(max(0, t), 3), round(v, 3)] for t, v in keys]
    return dict(zoom=clean(zoom), blur=clean(blur), dim=clean(dim), mono=clean(mono), shift=clean(shift), outline=clean(line), lift=clean(lift), whip=clean(whip), glitch=clean(glitch), card=clean(card), clones=clean(clones), tilt=clean(tilt), **{k: clean(v) for k, v in looks_.items()})


def value(keys, t):
    if not keys:
        return 0.0
    if t <= keys[0][0]:
        return keys[0][1]
    for (a, x), (b, y) in zip(keys, keys[1:]):
        if t < b:
            u = max(0.0, (t - a) / max(1e-6, b - a))
            return x + (y - x) * u * u * (3 - 2 * u)
    return keys[-1][1]


# ---------- picture ----------
def ready_graphics(cut, words, scenes, brand, warnings):
    """The director's `ready` list: each stands above the head on a scene with nothing else there, and its words leave the captions."""
    out, last = [], -ready.EVERY
    for x in sorted((x for x in cut.ready if isinstance(x, dict) and isinstance(x.get("first"), int) and 0 <= x["first"] < len(words)), key=lambda x: x["first"]):
        first = x["first"]
        end = min(len(words) - 1, max(first, x["last"])) if isinstance(x.get("last"), int) else first
        s = next((s for s in scenes if s.get("first", 0) <= first <= s.get("last", -1)), None)
        at = max(0.0, words[first].start - .08)
        until = at + min(5.0, max(2.8, words[end].end - at + .8))  # long enough to be seen, even past a short scene
        taken = lambda s: s["fullscreen"] or any(k in s for k in ("graphic", "broll", "photo", "wall", "card", "chips", "hero", "visual", "made"))
        busy = not s or any(taken(o) for o in scenes if o["start"] < until and o["end"] > at)
        if busy or at - last < ready.EVERY:
            warnings.append(f"{at:.1f} s: a ready graphic was left out, the line already has something or one was just shown")
            continue
        hair = s["face"][1] - .25 * (s["face"][3] - s["face"][1]) if s.get("face") else 0  # the face box already holds the forehead
        item, written, why = ready.item(x, [w.text for w in words[first:end + 1]], cut.look, brand["accent"], at, until, hair)
        if not item:
            warnings.append(f"{at:.1f} s: a ready graphic was left out: {why}")
            continue
        out.append(item)
        last = at
        for scene in scenes:  # never the same words twice on screen
            for g in scene.get("groups", []):
                for line in g["lines"]:
                    line["words"] = [w for w in line["words"] if not (item["at"] - .1 <= w["start"] < item["to"] and depth_design.plain(str(w.get("text") or w.get("t") or "")) in written)]
                g["lines"] = [line for line in g["lines"] if line["words"]]
            if "groups" in scene:
                scene["groups"] = [g for g in scene["groups"] if g["lines"]]
    return out


def write_project(plan, folder, layer="front", preview=False):
    """layer: front = over the speaker, back = under the cut-out speaker, both = one page with a stand-in speaker, to look at in a browser."""
    project = folder / ("project_scenes" + ("" if layer == "front" else "_" + layer))
    if project.exists():
        shutil.rmtree(project)
    (project / "assets" / "fonts").mkdir(parents=True)
    shutil.copytree(ROOT / "assets" / "vendor", project / "assets" / "vendor")
    brand = {**plan["brand"], "display": plan["brand"].get("display") or plan["brand"]["sans"], **own_brand()}
    said_end = max((w["start"] for s in plan["scenes"] for g in s.get("groups", []) for line in g["lines"] for w in line["words"]), default=0) + .6
    for extra in ("Anybody.ttf", "PressStart2P.ttf", brand.get("script") or brand["serif"], *FACES_OF.values()):
        shutil.copy(ROOT / "assets" / "fonts" / extra, project / "assets" / "fonts")
    for key in ("sans", "serif", "hindi", "display"):
        shutil.copy(ROOT / "assets" / "fonts" / brand[key], project / "assets" / "fonts")
    read = lambda name: "\n".join(p.read_text(encoding="utf-8") for p in sorted((KIT / "templates").glob(f"*/{name}")))
    html = (KIT / "base.html").read_text(encoding="utf-8")
    pages = []
    for k, s in enumerate(plan["scenes"]):
        if s.get("graphic", {}).get("kind") == "frames" and plan.get("video"):
            (project / "assets" / "broll").mkdir(exist_ok=True)
            shots_ = []
            for n in range(3):
                out_ = project / "assets" / "broll" / f"{k}_shot{n}.jpg"
                done = subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", f"{plan['duration'] * (n + .5) / 3:.2f}", "-i", plan["video"], "-frames:v", "1", "-vf", "scale=-2:640", str(out_)], capture_output=True)
                shots_ += [f"assets/broll/{out_.name}"] if not done.returncode and out_.exists() else []
            s = {**s, "graphic": {**s["graphic"], "shots": shots_}}
        for key in ("graphic", "photo", "shots"):  # pictures of a picture diagram, or of a full-screen photo scene
            got = s.get(key, {}).get("pics") if key in ("graphic", "shots") else ([s["photo"]] if s.get("photo") else None)
            if got:
                (project / "assets" / "broll").mkdir(exist_ok=True)
                names = []
                for n, p in enumerate(got):
                    shutil.copy(p, project / "assets" / "broll" / f"{k}_{key}{n}{Path(p).suffix}")
                    names.append(f"assets/broll/{k}_{key}{n}{Path(p).suffix}")
                s = {**s, key: {**s[key], "pics": names}} if key in ("graphic", "shots") else {**s, "photo": names[0]}
        if s.get("wall"):
            (project / "assets" / "broll").mkdir(exist_ok=True)
            names = []
            for n, p in enumerate(s["wall"]):
                shutil.copy(p, project / "assets" / "broll" / f"{k}_wall{n}{Path(p).suffix}")
                names.append(f"assets/broll/{k}_wall{n}{Path(p).suffix}")
            s = {**s, "wall": names}
        if "broll" in s:  # the page gets its own copy of the picture
            src = Path(s["broll"]["src"])
            (project / "assets" / "broll").mkdir(exist_ok=True)
            shutil.copy(src, project / "assets" / "broll" / f"{k}{src.suffix}")
            cut_ = lifted_subject(src, project / "assets" / "broll" / f"{k}_cut.png")
            s = {**s, "broll": {**s["broll"], "src": f"assets/broll/{k}{src.suffix}", **({"cut": f"assets/broll/{k}_cut.png"} if cut_ else {})}}
        pages.append(s)
    above = ready.write_models(plan.get("ready") or [], project) if layer != "back" else []
    data = dict(ready=above, brand=brand, said_end=said_end, scenes=pages, duration=plan["duration"], intro=plan.get("intro", False), end=plan.get("end"))
    if preview:
        data.update(camera=plan["camera"], faces=plan["faces"], fps=plan["fps"])
    data["scenes"] = [{**s, "visual": {**s["visual"], "lottie": scene_library.lottie(s["visual"]["icon"])}} if s.get("visual", {}).get("emoji") else s for s in data["scenes"]]
    for key, val in dict(SANS=brand["sans"], SERIF=brand["serif"], HINDI=brand["hindi"], DISPLAY=brand["display"], SCRIPT=brand.get("script") or brand["serif"], LAYER=layer, CSS=read("style.css") + "\n" + (KIT / "skin.css").read_text(encoding="utf-8"), JS=read("build.js"),
                         PREVIEW=(KIT / "preview.js").read_text(encoding="utf-8") if preview else "", READY=ready.HOST,
                         DURATION=plan["duration"], FPS=plan["fps"], DATA=json.dumps(data, ensure_ascii=False).replace("</", "<\\/")).items():
        html = html.replace("{{" + key + "}}", str(val))
    (project / "index.html").write_text(html, encoding="utf-8")
    write_json(project / "meta.json", dict(id="scenes", name="scenes"))
    return project


def lifted_subject(photo, out):
    """The main subject of a photo cut out as a PNG, for the depth card. False when the photo has no clear person, or no cutout model can be run."""
    try:
        img = cv2.imdecode(np.fromfile(str(photo), np.uint8), cv2.IMREAD_COLOR)
        if img is None or not scene_matte.available("mediapipe"):
            return False
        big = max(img.shape[:2])
        if big > 1400:
            img = cv2.resize(img, None, fx=1400 / big, fy=1400 / big, interpolation=cv2.INTER_AREA)
        alpha = scene_matte.Matte("mediapipe", scale=1.0)(img)
        if not .08 <= float((alpha > .5).mean()) <= .8:
            return False
        ok, data = cv2.imencode(".png", np.dstack([img, np.uint8(alpha * 255)]))
        if ok:
            data.tofile(str(out))
        return bool(ok)
    except Exception:  # a picture card must never stop the video
        return False


def graphics(plan, folder, rules):
    """{"front": webm, "back": webm}. The back layer is rendered only when a scene puts something behind the speaker."""
    out = {}
    for name in ["front"] + (["back"] if plan.get("matte") else []):
        out[name] = folder / ("graphics_scenes.webm" if name == "front" else "graphics_scenes_back.webm")
        render.render(write_project(plan, folder, name), out[name], {**rules, "render": {**rules["render"], "quality": "high"}}, 4)
    return out


def covered(plan):
    """Times when a full-screen scene hides the speaker completely, so the speaker need not be drawn."""
    scenes = plan["scenes"]
    return [(s["start"] + .1, s["end"] + (.11 if i + 1 < len(scenes) and scenes[i + 1]["fullscreen"] else -.42)) for i, s in enumerate(scenes) if s["fullscreen"]]


# colour grades of the speaker: (gamma, blue green red, saturation, lift, vignette)
GRADES = dict(natural=(1.12, (.93, .98, 1.04), 1.0, 0, .42), crimson_film=(1.18, (.86, .9, 1.1), .86, 4, .55), bright_clean=(.94, (1.02, 1.0, 1.0), 1.02, 8, .18),
              cool_night=(1.16, (1.14, .98, .88), 1.05, 2, .5), faded=(1.0, (.9, .98, 1.02), .76, 22, .3), mono_warm=(1.1, (.9, .98, 1.05), .22, 6, .5),
              punchy=(1.2, (.96, 1.0, 1.04), 1.12, -6, .4), vivid=(1.06, (.99, 1.01, 1.02), 1.12, 0, .25), sepia=(1.05, (.74, .93, 1.1), .3, 16, .45),
              mono=(1.2, (1.0, 1.0, 1.0), 0.0, -4, .55), warm=(1.05, (.86, .99, 1.1), 1.08, 6, .34), golden=(1.0, (.76, .99, 1.14), 1.12, 8, .4),
              lofi=(1.04, (1.1, .9, 1.02), .82, 18, .36))


def styled(img, key, amount, face, ink, accent):
    """A look on the speaker's picture, mixed in by amount 0..1. spot: dark room, light on the face. duo: two colours of the theme. dots: printed halftone."""
    H, W = img.shape[:2]
    if key == "spot":
        yy, xx = np.ogrid[0:H, 0:W]
        d = ((xx - face["x"]) / (W * .5)) ** 2 + ((yy - face["y"]) / (H * .3)) ** 2
        light_ = 1 - amount * .82 * np.clip((d - .25) / 1.1, 0, 1) ** .7
        return (img * light_[..., None]).astype(np.uint8)
    grey = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    if key == "duo":
        ramp = (np.arange(256) / 255.0) ** .85
        lut = np.clip(np.float32(ink)[None] * (1 - ramp[:, None]) * .9 + np.float32(accent)[None] * ramp[:, None] * 1.05, 0, 255).astype(np.uint8)
        look = lut[grey]
    else:  # dots: each 14 px cell holds one dot, larger where the picture is darker
        cell = 14
        yy, xx = np.mgrid[0:H, 0:W]
        u, v = (xx + yy) % cell - cell / 2, (xx - yy) % cell - cell / 2
        mask = np.hypot(u, v) / (cell * .72) < 1 - cv2.GaussianBlur(grey, (0, 0), 3).astype(np.float32) / 255 * 1.05
        look = np.where(mask[..., None], np.uint8(ink), np.uint8([226, 236, 240]))
    return cv2.addWeighted(img, 1 - amount, look.astype(np.uint8), amount, 0)


def carded(img, c, face, ground, shape=None):
    """The speaker's picture shrunk into a rounded card (or a phone, a circle, the lower half) on the dark stage. c runs from 0 (full frame) to 1 (in place)."""
    H, W = img.shape[:2]
    CARD, small_, round_ = (shape["box"], shape["scale"], shape["radius"]) if shape else (globals()["CARD"], .62, 46)
    s = 1 - c * (1 - small_)
    cx, cy = face["x"] + ((CARD[0] + CARD[2]) / 2 - face["x"]) * c, face["y"] + ((CARD[1] + CARD[3]) / 2 - 20 - face["y"]) * c
    small = cv2.warpAffine(img, np.float32([[s, 0, cx - s * face["x"]], [0, s, cy - s * face["y"]]]), (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)
    x0, y0, x1, y1 = (round(a * c + b * (1 - c)) for a, b in zip(CARD, (0, 0, W, H)))
    r, mask = round(round_ * c), np.zeros((H, W), np.uint8)
    cv2.rectangle(mask, (x0 + r, y0), (x1 - r, y1), 255, -1)
    cv2.rectangle(mask, (x0, y0 + r), (x1, y1 - r), 255, -1)
    for px, py in ((x0 + r, y0 + r), (x1 - r, y0 + r), (x0 + r, y1 - r), (x1 - r, y1 - r)):
        cv2.circle(mask, (px, py), r, 255, -1, cv2.LINE_AA)
    m = cv2.merge([mask] * 3)
    if shape and shape.get("soft"):  # around the strip: the same picture, blurred and dark
        soft = cv2.resize(cv2.GaussianBlur(cv2.resize(img, (W // 8, H // 8), interpolation=cv2.INTER_AREA), (0, 0), 6), (W, H), interpolation=cv2.INTER_LINEAR)
        ground = cv2.addWeighted(img, 1 - c, cv2.convertScaleAbs(soft, alpha=.5), c, 0)
    return cv2.add(cv2.multiply(small, m, scale=1 / 255), cv2.multiply(ground, cv2.bitwise_not(m), scale=1 / 255))


def clip_frames(path, fps, W, H):
    """A b-roll clip filling the frame, over and over for as long as it is asked for."""
    cmd = ["ffmpeg", "-v", "error", "-stream_loop", "-1", "-i", str(path), "-map", "0:v:0", "-vf",
           f"fps={fps},scale={W}:{H}:force_original_aspect_ratio=increase:flags=bicubic,crop={W}:{H}", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"]
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE)
    try:
        while True:
            buf = proc.stdout.read(W * H * 3)
            if len(buf) < W * H * 3:
                return
            yield np.frombuffer(buf, np.uint8).reshape(H, W, 3)
    finally:
        proc.kill()
        proc.wait()


def speaker_frames(video, plan, back=None, model=None, matte=None, only=None):
    """The speaker with camera, grade and, in the seconds that need it, the cutout: back layer under the speaker, black and white, outline."""
    W, H, fps, cam = plan["width"], plan["height"], plan["fps"], plan["camera"]
    info, total = media.probe(video), round(plan["duration"] * plan["fps"])
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    gamma, gains, saturation, lift, shade = GRADES.get(plan["brand"].get("grade"), GRADES["natural"])
    v = 1 - shade * np.clip(((xx - W / 2) / (W * .75)) ** 2 + ((yy - H * .4) / (H * .72)) ** 2, 0, 1)
    vignette = cv2.merge([np.uint8(v * 255)] * 3)
    grain = [cv2.merge([np.clip(np.random.default_rng(i).normal(128, 2.2, (H, W)), 0, 255).astype(np.uint8)] * 3) for i in range(6)]
    if plan["brand"].get("captions"):  # the footage as it was filmed: no dark edges, no grain
        vignette, grain = np.full((H, W, 3), 255, np.uint8), [np.full((H, W, 3), 128, np.uint8)] * 6
    hidden, black = covered(plan), bytes(W * H * 3)
    cutout = plan.get("matte") or []
    room = scene_matte.Room(plan["brand"]["room"], W, H) if plan["brand"].get("room") and (model or matte) else None  # the style's own light on the walls
    if (cutout or room) and matte is None:
        if not model:
            raise RuntimeError("this scene plan puts graphics behind the speaker, but no cutout model is installed (python fetch_model.py modnet)")
        matte = scene_matte.Matte(model)
    behind = media.frames(back, fps, W, H, "bgra") if back else None
    bright = light.measure(video)
    bright_curve = light.curve(bright) if bright != 1 else None
    white, keep = light.colour(video)
    white_lut = np.dstack([np.uint8(np.clip(np.arange(256) * c + .5, 0, 255)) for c in white]) if white else None
    if white or keep < 1:  # a yellow room light: the style's own warm tint is halved too
        gains = tuple(1 + (c - 1) * .5 for c in gains)
        saturation = min(saturation, 1.0)
        print(f"        colour: yellow light toned down (white balance {white}, orange keeps {keep})")
    if (white or keep < 1 or bright_curve is not None) and not plan["brand"].get("captions"):  # dull footage: darken the edges less
        vignette = cv2.merge([np.uint8((1 - (1 - v) * .5) * 255)] * 3)
    print(f"        lighting: {'dark video, brightened' if bright < 1 else 'too bright, toned down' if bright > 1 else 'fine, left as it is'} (gamma {bright})")
    accent = [int(plan["brand"]["accent"][k:k + 2], 16) for k in (5, 3, 1)]
    ink = min(([int(plan["brand"][n][k:k + 2], 16) for k in (5, 3, 1)] for n in ("ink", "paper")), key=sum)  # the dark one: a style with a dark page has light ink
    glow = np.exp(-(((xx - W / 2) / 620) ** 2 + ((yy - 560) / 760) ** 2))[..., None]  # speaker_card's stage: dark, with a soft light of the accent colour
    stage = np.clip(np.float32(ink) * .55 + 14 + np.float32(accent) * .2 * glow, 0, 255).astype(np.uint8)
    stickers = [(s["start"], s["end"]) for s in plan["scenes"] if s.get("outline") == "hold"]
    dashes = [(s["start"], s["end"]) for s in plan["scenes"] if s.get("outline") == "dash"]
    paper = np.full((H, W, 3), [int(plan["brand"]["paper"][k:k + 2], 16) for k in (5, 3, 1)], np.uint8)
    paper[::7, ::7] = (paper[::7, ::7] * .9).astype(np.uint8)  # the dots of the full-screen grounds
    small = [s for s in plan["scenes"] if s.get("tiny")]
    pasted = [s for s in plan["scenes"] if s.get("collage")]

    clips = [(s["start"], s["end"], k) for k, s in enumerate(plan["scenes"]) if s.get("clip")]
    rains, falling = [(s["start"], s["end"], k) for k, s in enumerate(plan["scenes"]) if s.get("rain")], {}
    clip_at = lambda i: next((k for a, b, k in clips if a <= i / fps < b), None)

    def draw(job):
        i, frame = job
        t = i / fps
        if clip_at(i) is not None:  # a b-roll clip is the whole picture here: nothing of the speaker is drawn
            return frame, None, frame
        if any(a < t < b for a, b in hidden) or (only is not None and i not in only):
            return None
        if white_lut is not None:
            frame = cv2.LUT(frame, white_lut)
        if keep < 1:
            frame = light.calm(frame, keep)
        if bright_curve is not None:  # badly lit footage is lifted first, so every style's grade starts from a good picture
            frame = cv2.LUT(frame, bright_curve)
        f, z = face_at(plan["faces"], t), value(cam["zoom"], t)
        k = f["k"] * z  # scale around the face, so it stays where it is
        m = np.float32([[k, 0, f["x"] * (1 - z) + f["ox"] * z + value(cam.get("shift", []), t)], [0, k, f["y"] * (1 - z) + f["oy"] * z - value(cam.get("lift", []), t)]])
        img = cv2.warpAffine(frame, m, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT_101 if value(cam.get("lift", []), t) > 1 else cv2.BORDER_REPLICATE)
        slide = value(cam.get("whip", []), t)
        if abs(slide) > 4:  # a whip pan: the picture flies sideways, smeared
            img = cv2.warpAffine(img, np.float32([[1, 0, slide], [0, 1, 0]]), (W, H), borderMode=cv2.BORDER_REFLECT_101)
            img = cv2.blur(img, (int(abs(slide) / 3) | 1, 1))
        lean = value(cam.get("tilt", []), t)
        if abs(lean) > .15:  # the frame leans into the cut
            img = cv2.warpAffine(img, cv2.getRotationMatrix2D((W / 2, H / 2), lean, 1 + abs(lean) * .03), (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)
        broken = value(cam.get("glitch", []), t)
        if broken > .05:  # a digital glitch: the colours come apart and a few bands jump
            d = max(1, int(34 * broken))
            img = img.copy()
            img[..., 2], img[..., 0] = np.roll(img[..., 2], d, 1), np.roll(img[..., 0], -d, 1)
            jump = np.random.default_rng(i)
            for _ in range(7):
                y0, tall_band = int(jump.integers(0, H - 90)), int(jump.integers(14, 90))
                img[y0:y0 + tall_band] = np.roll(img[y0:y0 + tall_band], int(jump.integers(-120, 120) * broken), 1)
        px = value(cam["blur"], t)
        if px > .5:
            small = cv2.GaussianBlur(cv2.resize(img, (W // 4, H // 4), interpolation=cv2.INTER_AREA), (0, 0), px / 4)
            img = cv2.addWeighted(img, max(0, 1 - px / 6), cv2.resize(small, (W, H), interpolation=cv2.INTER_CUBIC), min(1, px / 6), 0)
        else:
            img = cv2.addWeighted(img, 1.35, cv2.GaussianBlur(img, (0, 0), 2.2), -.35, 0)
        curve = (np.arange(256) / 255) ** gamma * 255 * (1 - value(cam["dim"], t))
        lut = np.dstack([np.clip(curve * c + lift, 0, 255) for c in gains]).astype(np.uint8)
        if saturation != 1:
            img = cv2.addWeighted(img, saturation, cv2.cvtColor(cv2.cvtColor(img, cv2.COLOR_BGR2GRAY), cv2.COLOR_GRAY2BGR), 1 - saturation, 0)
        img = cv2.multiply(cv2.LUT(img, lut), vignette, scale=1 / 255)
        img = cv2.addWeighted(img, 1, grain[i % 6], 1, -128)
        plain = img  # the cutout is made from the picture before any look: printed dots or a dark spotlight hide the speaker from the model
        for key in ("spot", "duo", "dots"):
            amount = value(cam.get(key, []), t)
            if amount > .01:
                img = styled(img, key, amount, f, ink, accent)
        boxed = value(cam.get("card", []), t)
        shape = next((s["shrink"] for s in plan["scenes"] if isinstance(s.get("shrink"), dict) and s["start"] <= t < s["end"]), None)
        return img, (boxed, f, stage, shape) if boxed > .004 else None, plain

    needs = lambda i: any(a <= i / fps < b for a, b in cutout)

    def alphas(imgs):
        """The cutouts of a few frames. With a room light every frame needs one: every second is made, the one between is the mean of its neighbours."""
        out = {}
        for n, (i, got) in enumerate(imgs):
            if got is None or not matte or not (room or needs(i)):
                if matte:
                    matte.reset()
            elif needs(i) and got[1] is None or n % 2 == 0 or n == len(imgs) - 1:
                out[i] = matte(got[2])
        for i, got in imgs:
            if got is not None and room and i not in out:
                near = [out[j] for j in (i - 1, i + 1) if j in out]
                out[i] = cv2.addWeighted(near[0], .5, near[1], .5, 0) if len(near) == 2 else near[0] if near else matte(got[2])
        return out

    worlds = [(s["start"], s["end"], scene_matte.Backdrop(s["backdrop"], plan["brand"].get("room") or "#808080", W, H)) for s in plan["scenes"] if s.get("backdrop")] if room else []

    def lit(job):
        i, got, alpha = job
        if got is None or not room or alpha is None or clip_at(i) is not None:
            return got
        t = i / fps
        world = next((w((t - a) / max(.1, b - a)) for a, b, w in worlds if a <= t < b), None)
        return room(got[0], alpha, world), got[1], got[2]

    def finish(i, got, layer, alpha):
        t = i / fps
        if got is None:
            return black
        img, card, _ = got
        if not needs(i):
            alpha = None
        if card:  # the speaker stands in a card: a cutout is made of the picture as it is shown
            img = carded(img, *card)
            alpha = matte(img) if matte and needs(i) else None
        grey = value(cam.get("mono", []), t)
        if grey > .01:
            img = scene_matte.grey(img, grey)
        if alpha is not None:
            plain = img
            k = next((k for a, b, k in rains if a <= t < b), None)
            if k is not None:  # the notes of the footage, its black taken out, lie behind the speaker
                if k not in falling:
                    falling[k] = [clip_frames(plan["scenes"][k]["rain"], fps, W, H), None]
                falling[k][1] = next(falling[k][0], falling[k][1])
                notes = falling[k][1]
                if notes is not None:
                    notes = (notes if isinstance(notes, np.ndarray) else np.frombuffer(notes, np.uint8)).reshape(H, W, 3)
                    solid = np.clip((notes.max(axis=2).astype(np.float32) - 22) * 6, 0, 255).astype(np.uint8)
                    img = scene_matte.under(img, np.dstack([notes, solid]), alpha)
            if layer is not None and layer[..., 3].any():
                img = scene_matte.under(img, layer, alpha)
            crowd = value(cam.get("clones", []), t)
            if crowd > .02:
                img = scene_matte.clones(img, plain, alpha, face_at(plan["faces"], t), crowd)
            ring = value(cam.get("outline", []), t)
            if ring > .02:
                sticker = any(a <= t < b for a, b in stickers)
                dash = any(a <= t < b for a, b in dashes)
                f = face_at(plan["faces"], t)
                tall_ = f["chin"] - f["top"]
                fade = (f["chin"] + 1.1 * tall_, f["chin"] + 2.0 * tall_) if sticker or dash else None
                if dash:
                    img = scene_matte.outline(img, alpha, [20, 20, 20], ring * .55, 24, fade, gap=10)  # a dark bed, so the white dashes show on a bright wall
                    img = scene_matte.outline(img, alpha, [255, 255, 255], ring, 14, fade, gap=15, march=t * 90)
                else:
                    img = scene_matte.outline(img, alpha, [255, 255, 255] if sticker else accent, ring, 12 if sticker else 7, fade)
            s = next((s for s in small if s["start"] <= t < s["end"]), None)
            if s:
                img = scene_matte.tiny(img, alpha, paper, s["tiny"], min(1.0, (t - s["start"]) / .25))
        s = next((s for s in pasted if s["start"] <= t < s["end"]), None)
        if s:
            box = [float(np.interp(t, [r[0] for r in s["collage"]], [r[k] for r in s["collage"]])) for k in range(1, 5)]
            img = scene_matte.collage(img, box, min(1.0, (t - s["start"]) / .2), floor=s["band"][0], colour=plan["brand"].get("collage") == "colour")
        return img.tobytes()

    jobs, last = enumerate(media.frames(video, fps, info["width"], info["height"])), None
    frozen, held = [(s["start"], s["end"]) for s in plan["scenes"] if s.get("freeze")], {}
    count, playing = 0, {}
    with ThreadPoolExecutor(3) as pool:  # few frames at once: small laptops run out of memory
        while count < total:
            chunk = [(i, f) for i, f in islice(jobs, min(6, total - count))]
            if not chunk:  # the source is a frame or two short
                if last is None:
                    raise RuntimeError("the source video has no frames")
                chunk = [(count, last)]
            last = chunk[-1][1]
            for n, (i, frame) in enumerate(chunk):  # freeze_frame: every frame of the scene is the one it began with
                span = next(((a, b) for a, b in frozen if a + .12 <= i / fps < b - .3), None)
                if span and held.get(span) is None:
                    held[span] = frame
                if span:
                    chunk[n] = (i, held[span])
            for n, (i, frame) in enumerate(chunk):  # b-roll clips are read in order, one frame for one frame
                k = clip_at(i)
                if k is not None:
                    if k not in playing:
                        playing[k] = [clip_frames(plan["scenes"][k]["clip"], fps, W, H), frame]
                    playing[k][1] = next(playing[k][0], playing[k][1])
                    chunk[n] = (i, playing[k][1])
            drawn = [(i, got) for (i, _), got in zip(chunk, pool.map(draw, chunk))]
            cuts = alphas(drawn)
            for (i, _), got in zip(drawn, pool.map(lit, [(i, got, cuts.get(i)) for i, got in drawn])):
                made = finish(i, got, next(behind, None) if behind else None, cuts.get(i))
                if only is None or i in only:
                    yield made
            count += len(chunk)


def export(video, plan, layer, final, rules, back=None, model=None):
    """Same stacking and export settings as compose.compose, with the scene camera. The back layer is put under the speaker in speaker_frames."""
    cfg, info = rules["export"], media.probe(video)
    voice = None
    if info["audio"]:
        try:
            voice = sound_clean.enhance(video, final.parent)
            print(f"        sound: cleaned ({'DeepFilterNet' if sound_clean.DEEP.exists() else 'FFmpeg denoiser'})")
        except (RuntimeError, OSError) as e:  # the video must still be made
            print(f"        sound: could not be cleaned, the original is used ({e})")
    if voice and plan.get("music"):
        try:
            voice = music.mix(voice, Path(plan["music"]), final.parent / "voice_music.wav", plan["duration"])
        except (RuntimeError, OSError) as e:
            print(f"        music: could not be added ({e})")
    if voice and plan["brand"].get("sfx", True):
        try:
            voice = scene_sfx.mix(voice, plan, final.parent / "voice_sfx.wav", plan.get("sfx_family", "soft"))
            print(f"        sound effects: {len(scene_sfx.events(plan))} added")
        except (RuntimeError, OSError) as e:
            print(f"        sound effects: could not be added ({e})")
    plan["enhanced_audio"] = bool(voice)  # the checks then expect different audio
    cmd = ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{plan['width']}x{plan['height']}", "-r", str(plan["fps"]), "-i", "-",
           *compose.layer_inputs({"front": layer}), "-i", str(video), *(["-i", str(voice)] if voice else []), "-filter_complex", compose.filter_graph({"front": layer}) + ",scale=out_color_matrix=bt709:out_range=tv,format=yuv420p[v]",
           "-map", "[v]", "-map", "3:a:0" if voice else "2:a:0?", "-t", str(plan["duration"]), "-c:v", "libx264", "-preset", cfg["preset"], "-crf", str(cfg["crf"]), "-maxrate", cfg["maxrate"], "-bufsize", cfg["bufsize"],
           "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-r", str(plan["fps"])]
    cmd += ["-c:a", "copy"] if not voice and info["audio"] and info["audio"]["codec_name"] == "aac" else ["-c:a", "aac", "-b:a", cfg["audio_bitrate"]]
    matte = scene_matte.Matte(model) if (plan.get("matte") or plan["brand"].get("room")) and model else None  # loaded first: a missing model must stop the run with its own message
    enc = subprocess.Popen(cmd + ["-movflags", "+faststart", str(final)], stdin=subprocess.PIPE)
    try:
        for raw in speaker_frames(video, plan, back, model, matte):
            enc.stdin.write(raw)
        enc.stdin.close()
    except (BrokenPipeError, OSError):
        pass  # the exit code below says why
    if enc.wait():
        raise RuntimeError("FFmpeg could not write the final video (see the message above)")


# ---------- checks ----------
def check(final, video, layer, plan, words, rules, sheet):
    fails, fps = [], plan["fps"]
    checks = dict(stream=qc.check_stream(final, video, SimpleNamespace(**{k: plan[k] for k in ("width", "height", "fps", "duration")}), rules, fails, plan.get("enhanced_audio", False)))
    shown = [w["i"] for s in plan["scenes"] for g in s["groups"] for l in g["lines"] for w in l["words"]] + [w["i"] for s in plan["scenes"] for w in s.get("card", [])]
    shown += [s["visual"]["word"] for s in plan["scenes"] if s.get("visual", {}).get("digits")]
    shown += [w["i"] for s in plan["scenes"] for h in s.get("hero", []) for w in h["words"] if w["i"] not in shown]
    shown += [i for s in plan["scenes"] for i in [*s.get("graphic", {}).get("says", []), *s.get("said", [])] if i not in shown]  # a figure the diagram shows is not written again under it
    shown += [w["i"] for s in plan["scenes"] for w in [*s.get("lead", []), *s.get("tail", [])]]  # the words lying over a huge word
    if sorted(shown) != list(range(len(words))):
        fails.append(f"{len(set(range(len(words))) - set(shown))} spoken words are missing on screen or some appear twice")
    # a video clip fills its scene through a see-through page on purpose: the clip's frames stand where the speaker would
    hidden = [h for h, s in zip(covered(plan), [s for s in plan["scenes"] if s["fullscreen"]]) if not s.get("clip")]
    see_through, wide, empty = 0, {}, {i: not s.get("matte") for i, s in enumerate(plan["scenes"])}
    count, edges = 0, []
    for n, alpha in enumerate(media.frames(layer, fps, 270, 480, "gray", filters="alphaextract,")):
        t, count = n / fps, n + 1
        see_through += any(a < t < b for a, b in hidden) and alpha.min() < 245
        k = next((k for k, s in enumerate(plan["scenes"]) if s["start"] <= t < s["end"]), None)
        if k is not None and (alpha > 200).sum() > 60:
            empty[k] = False
        if k is not None and not plan["scenes"][k]["fullscreen"]:
            s = plan["scenes"][k]
            if not s.get("edge") and s["start"] + .4 < t < s["end"] - .4:
                edges.append((k, np.hstack([alpha[55:360, :9], alpha[55:360, -9:]]) > 235))
    if edges:  # a style's frame (a border, film strips) stands at the edge in every frame: only what comes and goes there is text
        always = np.mean([e for _, e in edges], axis=0) > .85
        for k, e in edges:
            if (e & ~always).sum() > 3:
                wide[k] = wide.get(k, 0) + 1
    if count < plan["duration"] * fps - 2:
        fails.append(f"the graphics have {count} frames, expected {plan['duration'] * fps:.0f}")
    if see_through:
        fails.append(f"the speaker shows through a full-screen scene on {see_through} frames")
    fails += [f"scene {k + 1} at {plan['scenes'][k]['start']:.1f} s draws nothing" for k, e in empty.items() if e and plan["scenes"][k]["type"] != "outro"]
    fails += [f"scene {k + 1} at {plan['scenes'][k]['start']:.1f} s: text runs into the side margin" for k in sorted(wide) if wide[k] > fps * .2]  # shorter is a flash frame
    smallest = min((l["px"] for s in plan["scenes"] for g in s["groups"] for l in g["lines"]), default=99)
    if smallest < rules["text"]["min_font_px"]:
        fails.append(f"text is only {smallest:.0f} px")
    full = sum(s["end"] - s["start"] for s in plan["scenes"] if s["fullscreen"])
    checks.update(scenes=len(plan["scenes"]), templates_used=sorted({s["type"] for s in plan["scenes"]}), theme=plan["theme"], visuals=[s["visual"]["icon"] for s in plan["scenes"] if "visual" in s], zooms=len(plan["zooms"]), fullscreen_share=round(full / plan["duration"], 2), smallest_text_px=smallest,
                  cutout_seconds=round(sum(b - a for a, b in plan.get("matte", [])), 1), transitions=sorted({s.get("exit") or s["swap"] for s in plan["scenes"] if s.get("exit") or s.get("swap")}))
    times = [s["start"] + (s["end"] - s["start"]) * k for s in plan["scenes"] for k in (.45, .88)]
    cap, tiles = cv2.VideoCapture(str(final)), []
    for t in times:
        cap.set(cv2.CAP_PROP_POS_FRAMES, round(t * fps))
        ok, frame = cap.read()
        if not ok or frame.mean() < 4:
            fails.append(f"the frame at {t:.1f} s is black or unreadable")
            continue
        tile = cv2.resize(frame, (270, 480), interpolation=cv2.INTER_AREA)
        cv2.putText(tile, f"{t:.1f}", (8, 28), cv2.FONT_HERSHEY_SIMPLEX, .8, (0, 0, 0), 5)
        cv2.putText(tile, f"{t:.1f}", (8, 28), cv2.FONT_HERSHEY_SIMPLEX, .8, (255, 255, 255), 2)
        tiles.append(tile)
    cap.release()
    if tiles:
        tiles += [np.zeros_like(tiles[0])] * (-len(tiles) % 8)
        cv2.imencode(".jpg", np.vstack([np.hstack(tiles[i:i + 8]) for i in range(0, len(tiles), 8)]))[1].tofile(str(sheet))
    src, warnings = media.probe(video), list(plan["warnings"])
    if src["width"] < 1080 or src["height"] < 1920:
        warnings.append(f"Input {src['width']}x{src['height']} is below 1080x1920, so the speaker looks soft.")
    return QCReport(passed=not fails, failures=fails, warnings=warnings, checks=checks)


def shows(scene):
    """Does this scene of the finished plan really show an animation or a visualisation?"""
    return scene["type"] not in scene_rules.UNSEEN or any(scene.get(k) for k in ("graphic", "broll", "visual", "photo", "clip", "chips", "backdrop"))


def build_full(cut, words, *rest, matte=True, **more):
    """build(), and then the owner's floor of animations is counted on what was really placed. A diagram or a picture that found no room
    beside the face, or an effect that was not possible, is replaced by something that does fit, and the plan is made again."""
    plan, best = build(cut, words, *rest, matte, **more), None
    if not looks.get(cut.look).get("fill"):
        return cut, plan
    need, banned = scene_rules.least(words), {tuple(x) for x in cut.avoid}
    pics = scene_rules.photos_wanted(words[-1].end - words[0].start)
    for turn in range(5):
        count = sum(shows(s) for s in plan["scenes"] if s["type"] != "outro")
        shown_pics = min(pics, sum(scene_rules.photos_in(s) for s in plan["scenes"]))
        if best is None or (shown_pics, count) > (best[0], best[1]):
            best = shown_pics, count, cut, plan
        if count >= need and shown_pics >= pics or turn == 4:
            break
        trial = cut.model_copy(deep=True)
        for s in trial.scenes:
            got = next((p for p in plan["scenes"] if p["type"] != "outro" and p["first"] == s.first), None)
            if got is not None and not scene_rules.photos_in(got) and any(s.first <= b.word <= s.last for b in trial.brolls):
                banned.add((s.first, "photo"))  # the photo given to this line was not placed: another line gets one
                trial.brolls = [b for b in trial.brolls if not s.first <= b.word <= s.last]
            if got is None or shows(got):
                continue
            banned.add((s.first, s.template))
            if s.template not in scene_rules.UNSEEN:
                s.template = scene_director.SPEAKER
            inside = lambda x: s.first <= x.word <= s.last
            if any(inside(b) for b in trial.brolls):
                banned.add((s.first, "photo"))  # it found no room here: the same photo must not be put back
            trial.graphics = [g for g in trial.graphics if not inside(g)]
            trial.brolls = [b for b in trial.brolls if not inside(b)]
            trial.visuals = [v for v in trial.visuals or [] if not inside(v)]
            banned.add((s.first, "diagram"))
        cut = scene_rules.fill(trial, words, looks.kit(scene_director.templates(matte), cut.look), banned, more.get("fetch", False))
        plan = build(cut, words, *rest, matte, **more)
    shown_pics, count, cut, plan = best
    plan["animations"] = count
    if shown_pics < pics:
        plan["warnings"].append(f"only {shown_pics} photo(s) could be placed ({pics} wanted): no usable free photo was found")
    if count < need:
        plan["warnings"].append(f"only {count} animations or visualisations could be placed ({need} wanted)")
    return cut, plan


def describe(plan):
    for s in plan["scenes"]:
        text = " / ".join(" ".join(("*" + w["text"] + "*") if l["style"] != "small" else w["text"] for l in g["lines"] for w in l["words"]) for g in s["groups"])
        text += "".join(f"  [{h['text'].upper()}]" for h in s.get("hero", []))
        if "card" in s:
            text += " [comment: " + " ".join(w["text"] for w in s["card"]) + "]"
        if "graphic" in s:
            text += f"  {{graphic: {s['graphic']['kind']} at {s['graphic']['at']:.1f} s}}"
        if "broll" in s:
            text += f"  {{picture: {s['broll']['label']} at {s['broll']['at']:.1f} s}}"
        if "visual" in s:
            text += f"  <{s['visual'].get('digits') or scene_library.label(s['visual']['icon'])} at {s['visual']['at']:.1f} s>"
        print(f"        {s['start']:5.1f}-{s['end']:4.1f}s  {s['type']:<16} {text}" + (f"  -> {s['exit'] or s.get('swap')}" if s.get("exit") or s.get("swap") else ""))
    for z in plan["zooms"]:
        print(f"        {z['t']:5.1f}s  zoom {z['move']} on \"{z['text']}\"")


def run(a, rules, step, analyse_cached, load_ai, load_env, Timing):
    """Called by run.py --mode scenes."""
    timing = Timing.model_validate(read_json(a.timing))
    faces, shots = step("2 analyse (faces, shots)", analyse_cached, a.video, rules, a.max_seconds)
    words = [w for w in timing.words if w.start < faces.duration]
    if not words:
        raise SystemExit("the timing file has no words inside the video")
    seed = a.seed if a.seed is not None else 1
    model = scene_matte.available(getattr(a, "mask_model", None))
    kit = scene_director.templates(matte=bool(model))
    out = ROOT / "output" / f"{a.video.stem}_scenes_{seed}"
    while a.seed is None and (out / "final.mp4").exists():
        seed += 1
        out = ROOT / "output" / f"{a.video.stem}_scenes_{seed}"
    if a.scenes_file:
        cut = scene_director.SceneCut.model_validate(read_json(a.scenes_file))
        cut.source, cut.warnings = "file", []
        if cut.scenes[-1].last != len(words) - 1:
            raise SystemExit(f"{a.scenes_file} covers {cut.scenes[-1].last + 1} words, but this video has {len(words)}: it belongs to another video or timing file")
        cut = scene_director.repair(cut, words, kit)  # saved pictures are kept as they are
        cut.theme = a.theme or cut.theme or scene_theme.DEFAULT
        cut.look = getattr(a, "look", None) or cut.look
    else:
        cfg, seen = None, scene_theme.look(faces, shots)
        if not a.no_ai and not a.ai_mock:
            load_env()
            cfg = load_ai()
            cfg = cfg if cfg["enabled"] else None
        look, look_note = looks.choose(words, a.video.name, cfg, ai_director.call_api, getattr(a, "look", None))
        from . import scene_look
        sheets = scene_look.frames_sheets(a.video, words, faces.duration, out / "frames.jpg") if cfg and cfg.get("see_frames") else []
        kept = ROOT / "output" / "_director" / (hashlib.sha1((look + " ".join(w.text for w in words)).encode()).hexdigest()[:16] + ".json")
        saved = scene_director.SceneCut.model_validate(read_json(kept)) if cfg and kept.exists() else None
        if saved:
            print("        scene director: the answer of the last, unfinished run is used again (no AI cost)")
        cut = saved or step("3 scene director", scene_director.decide, words, shots, cfg, a.ai_mock, picture={**scene_theme.for_ai(seen, a.video.name), **({"voice": scene_look.voice(a.video, words)} if cfg else {})}, recent=scene_library.recent(a.video.name), matte=bool(model), look=look, frames=sheets)
        if cfg and cut.source == "ai":
            kept.parent.mkdir(parents=True, exist_ok=True)
            write_json(kept, cut.model_dump())
        cut.warnings += [look_note] if look_note else []
        colours = looks.get(look).get("themes") or []
        clear = [n for n in colours if scene_theme.closeness(scene_theme.themes()[n], seen) <= scene_theme.CLOSE]
        mine = None if looks.get(look).get("only") else custom.design(cut.design, scene_theme.themes()).get("theme")
        wanted = a.theme or mine or (clear or colours or [None])[0]  # the director's colours, else the style's own
        wanted = wanted or read_json(KIT / "brand.json").get("theme")  # brand.json "theme": "auto" lets the AI choose
        cut.theme, note = (wanted, None) if wanted and wanted != "auto" else scene_theme.choose(cut.theme, seen, a.video.name)
        cut.warnings += [note] if note else []
    out.mkdir(parents=True, exist_ok=True)
    track = mood = None
    if not a.plan_only:
        key = None
        if not a.no_ai and not a.ai_mock:
            load_env()
            key = load_ai()
        mood = looks.get(cut.look).get("music") or music.mood_of([w.text for w in words], key if key and key["enabled"] else None)
        track = music.pick(mood)
    moments = []
    if track and read_json(KIT / "brand.json").get("beat_cuts"):
        try:
            moments = beats.find(track, faces.duration)
        except (RuntimeError, OSError) as e:
            print(f"        beats: not found, cuts stay on the words ({e})")
    cut, plan = step("4 scene plan", lambda: build_full(cut, words, faces, shots, rules, faces.duration, matte=bool(model), fetch=None, beats=moments))
    if not a.scenes_file and not a.no_ai and not a.ai_mock and cut.source == "ai":
        check_cfg = load_ai()
        if check_cfg["enabled"] and check_cfg.get("review"):
            from . import scene_look
            cut, plan = step("4 scene review", scene_look.review, a.video, cut, plan, words, looks.kit(kit, cut.look), check_cfg,
                             lambda c: build_full(c, words, faces, shots, rules, faces.duration, matte=bool(model), fetch=None, beats=moments), out / "review", model, ai_director.call_api)
    print(f"        animations and visualisations: {sum(shows(s) for s in plan['scenes'] if s['type'] != 'outro')} in {faces.duration:.0f} seconds")
    if moments:
        print(f"        beats: {plan['beat_cuts']} of {len(plan['scenes']) - 1} scene changes land on the music")
    write_json(out / "scenes.json", cut)
    write_json(out / "visuals.json", [dict(word=words[v.word].text, second=words[v.word].start, concept=v.concept, picture=scene_library.label(v.icon), id=v.icon, score=v.score) for v in cut.visuals or []])
    write_json(out / "scene_plan.json", plan)
    learned.remember(a.video.name, [s["graphic"]["kind"] for s in plan["scenes"] if "graphic" in s])
    print(f"        editing style: {cut.look or 'none'}")
    print(f"        scenes chosen by: {cut.source} | theme: {plan['theme']} | cutout: {model or 'none (scenes behind the speaker are off; install one with: python fetch_model.py modnet)'}")
    describe(plan)
    for w in plan["warnings"]:
        print("        note:", w)
    failed = next((w for w in plan["warnings"] if w.startswith("AI not used")), "")
    if failed:  # app.py shows this line on the result page: a video made without the director must never look like a normal one
        print("WARNING: The AI director did not run, so this video was edited by simple rules and is weaker than usual. Reason: "
              + scene_rules.reason(failed.removeprefix("AI not used (").removesuffix("); simple rules made the scenes")))
    if a.plan_only:
        print("scenes:", out / "scenes.json", "\nEdit it if you like, then render it with --scenes-file")
        return 0
    plan["video"] = str(a.video)  # the page may show moments of this same video
    caption_colours.paint(plan, a.video)  # each caption takes the colours that stand out on what is behind it
    write_json(out / "scene_plan.json", plan)
    layers = step("5 graphics (HyperFrames)", graphics, plan, out, rules)
    layer = layers["front"]
    final = out / "final.mp4"
    plan["music"] = str(track)
    note = "\n".join(x for x in [music.credit(track), *sorted({f"Photo: {s['credit']}" for s in plan["scenes"] if s.get("backdrop") and s.get("credit")})] if x)
    if note:  # some licences ask for the artist to be named where the video is posted
        (out / "credits.txt").write_text(note, encoding="utf-8")
    print(f"        music: {mood} ({track.name})" + (f"; put this in the post: {note}" if note else ""))
    step("6 speaker, zoom, blur, cutout and export", export, a.video, plan, layer, final, rules, layers.get("back"), model)
    report = step("7 QC", check, final, a.video, layer, plan, words, rules, out / "qc_sheet.jpg")
    write_json(out / "qc.json", report)
    if report.passed:
        scene_theme.remember(a.video.name, plan["theme"])
        if cut.look:
            looks.remember(a.video.name, cut.look)
        if not a.plan_only and not a.scenes_file:
            for done in (ROOT / "output" / "_director").glob("*.json"):
                done.unlink()  # this video is made: the next one is planned afresh
        scene_library.remember(a.video.name, [s["visual"]["icon"] for s in plan["scenes"] if "visual" in s and s["visual"]["icon"] != "number"])
    print("\nQC:", "PASSED, now watch the video once yourself" if report.passed else "FAILED")
    for f in report.failures:
        print("  -", f)
    print("video:", final, "\nsheet:", out / "qc_sheet.jpg")
    return 0 if report.passed else 2
