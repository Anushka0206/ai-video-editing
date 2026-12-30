"""The Archway style: its own engine beside the scene styles, which it does not touch.

The AI director plans beats over the numbered words and picks everything from the toolbox in scene_kit/archway/guide.md: accent colour, layout,
footage, visuals, captions and transitions. Python checks the plan, frames the speaker from the face boxes and lays the pictures;
HyperFrames draws the lettering and line art over them.
"""
import colorsys
import json
import re
import shutil
import subprocess
from pathlib import Path

import cv2
import numpy as np

from . import ai_director, broll, media, motion, music, render, scene_sfx, scene_theme, sound_clean, transcribe
from . import depth_design, ready
from .schema import ROOT, read_json, write_json

KIT = ROOT / "scene_kit" / "archway"
W, H, FPS = 1080, 1920, 30
IVORY = (224, 237, 243)  # BGR
MAIN = (90, 560, 900, 1360, 450)  # x, y, width, height, radius of the arch
FULL = (0, 0, W, H, 0)
PHONE = (290, 560, 500, 980)
SPLIT_AT, SPLIT_SHIFT = 760, 210  # the foot of the upper picture, and how far the speaker moves down under it
MOST_ARCHES = 2
SHOWS = ("speaker", "footage", "arch_drawing", "before_after", "split", "gallery", "phone")
VISUALS = dict(list=(2, 4), checklist=(2, 4), tags=(2, 5), steps=(2, 4), bars=(2, 4), versus=(2, 2), stat=(1, 2), icons=(1, 4), drawing=(1, 1), crossed=(1, 3), badge=(1, 1), pin=(1, 1), custom=(1, 1), ready=(1, 1))
ICONS = motion.ICONS
ICON_WORDS = (("brochure|document|paper|voucher|leaflet", "documents"), ("plan|map|layout", "plan"), ("key|possession", "key"), ("price|money|invest|lakh|crore|emi", "rupee"),
              ("video|film|walkthrough", "play"), ("virtual|vr", "vr"), ("phone|call|app|online", "phone"), ("trust|safe|secure", "shield"), ("location|near|road", "pin"),
              ("book|date|month|year", "calendar"), ("growth|increase|return", "chart"), ("buyer|family|people|customer", "people"), ("deal|partner", "handshake"),
              ("tower|building|project", "tower"), ("photo|image|shoot", "camera"), ("idea|vision", "bulb"), ("interior|living", "sofa"), ("pool", "pool"),
              ("garden|park|green", "tree"), ("school", "school"), ("hospital", "hospital"), ("metro|station", "train"), ("airport", "airplane"))
TRANSITIONS = ("rise", "wipe", "slide", "fade", "arch")
CAPTIONS = ("pill", "block", "underline")
SMALL_WORDS = set("a an the and or but so to of for at in on is are was be it its this that these those you your we our they their them i he she "
                  "with from as by if then than just also very still even while will would can could may might must do does did not no how what who "
                  "when where why here there now let like into about".split())
ALL_PHOTOS_OK = ("pexels", "pixabay", "coverr", "pixabay content license", "pexels license", "cc0", "cc cc0 1.0", "public domain", "cc pdm 1.0", "no restrictions")


def plain(word):
    return re.sub(r"[^\w']+", "", word.lower())


def ease(x):
    x = min(1.0, max(0.0, x))
    return 4 * x ** 3 if x < .5 else 1 - (-2 * x + 2) ** 3 / 2


# ------------------------------------------------------------------ colour: the director's accent, or one that suits the picture
def hsv_of(text):
    text = str(text or "").strip()
    if not re.fullmatch(r"#[0-9a-fA-F]{6}", text):
        return None
    return colorsys.rgb_to_hsv(*(int(text[i:i + 2], 16) / 255 for i in (1, 3, 5)))


def hexed(h, s, v):
    return "#" + "".join(f"{round(c * 255):02x}" for c in colorsys.hsv_to_rgb(h % 1, s, v))


def bgr(text):
    return tuple(int(text[i:i + 2], 16) for i in (5, 3, 1))


def theme(wanted, page, seen=None):
    """One accent in two strengths (for dark and for light grounds) and the dark page that goes with it."""
    got = hsv_of(wanted)
    if got:
        h, s, v = got
    else:  # an empty hue of this picture, warm ones first, never party pink
        hues, centres = np.array((seen or {}).get("hues") or [0] * 36, float), np.arange(36) * 10 + 5
        crowd = lambda d: float(hues[np.abs((centres - d + 180) % 360 - 180) <= 40].sum() / max(hues.sum(), 1e-6))
        d = min(range(0, 360, 10), key=lambda d: crowd(d) + (.15 if 260 <= d <= 350 else 0) + min(abs(d - 20), 360 - abs(d - 20)) / 1800)
        h, s, v = d / 360, .7, .9
    s = max(s, .45) if s >= .12 else s  # a near grey stays neutral
    ground = hsv_of(page)
    page = hexed(*ground) if ground and ground[2] <= .3 else hexed(h + .42, .6 if s >= .12 else .15, .2)
    return dict(acc=hexed(h, min(s, .62), .96), accd=hexed(h, min(.9, max(s, .72)) if s >= .12 else s, min(max(v, .45), .62)), page=page, ink=hexed(*hsv_of(page)[:2], .16))


# ------------------------------------------------------------------ the plan: what the director says, made safe
def span(value, first, last):
    """[a, b] word numbers inside first..last, or None."""
    try:
        a, b = int(value[0]), int(value[-1])
    except (TypeError, ValueError, IndexError, KeyError):
        return None
    a, b = max(first, min(a, b)), min(last, max(a, b))
    return [a, b] if a <= b else None


def clean_headline(raw, first, last):
    """before / big / after, in the order spoken and never overlapping. The big words are at most three."""
    if not isinstance(raw, dict):
        return None
    big = span(raw.get("big"), first, last)
    if not big:
        return None
    big[1] = min(big[1], big[0] + 2)
    before, after = span(raw.get("before"), first, big[0] - 1), span(raw.get("after"), big[1] + 1, last)
    if before:
        before = [max(before[0], before[1] - 7), before[1]]
    if after:
        after = [after[0], min(after[1], after[0] + 6)]
    mark = "strike" if raw.get("strike") else raw.get("mark") if raw.get("mark") in ("underline", "circle", "strike") else None
    return dict(before=before, big=big, after=after, mark=mark)


def clean_query(text):
    words = re.findall(r"[A-Za-z]+", str(text or ""))[:6]
    return " ".join(words).lower() if len(words) >= 2 else ""


def number_in(words, a, b):
    for i in range(a, b + 1):
        m = re.search(r"\d[\d,]*(\.\d+)?", words[i].text) if words else None
        if m:
            return float(m.group().replace(",", ""))
    return None


def clean_visual(raw, first, last, words=None):
    if not isinstance(raw, dict) or raw.get("kind") not in VISUALS:
        return None
    kind = raw["kind"]
    least, most = VISUALS[kind]
    wanted = [raw.get("value"), raw.get("label")] if kind == "stat" and not raw.get("items") else (raw.get("items") or [])
    items, at = [], first
    for item in wanted[:most]:
        got = span(item, at, last) if item is not None else None
        if got:
            got[1] = min(got[1], got[0] + (40 if kind in ("custom", "ready") else 5))  # a new drawing belongs to a whole line
            items.append(got)
            at = got[1] + 1
    if len(items) < least:
        return None
    values = [number_in(words, a, b) for a, b in items]
    if kind == "bars" and any(v is None for v in values):
        kind = "list"  # a chart only for numbers that were really said
    icons = [str(x) for x in (raw.get("icons") or [])]
    visual = dict(kind=kind, items=items, icons=[x if x in ICONS else None for x in icons][:len(items)])
    if kind == "ready":
        visual.update({k: raw.get(k) for k in ("preset", "values", "model", "html")})
    if kind == "custom":
        visual["idea"] = " ".join(str(raw.get("idea") or "").split())[:240]
    return visual


def clean_beat(raw, a, b, words=None):
    show = raw.get("show") if raw.get("show") in SHOWS else "speaker"
    beat = dict(first=a, last=b, show=show, headlines=[], shots=[], visual=None,
                transition=raw.get("transition") if raw.get("transition") in TRANSITIONS else "rise")
    heads = raw.get("headlines") or ([raw["headline"]] if raw.get("headline") else [])
    at = a
    for h in (heads[:4] if isinstance(heads, list) else []):
        got = clean_headline(h, at, b)
        if got:
            beat["headlines"].append(got)
            at = max(x[1] for x in (got["before"], got["big"], got["after"]) if x) + 1
    if show in ("footage", "gallery"):
        at = a
        for s in (raw.get("shots") or [])[:8 if show == "footage" else 4]:
            got = span([s.get("first"), s.get("last")], at, b) if isinstance(s, dict) else None
            query = clean_query(s.get("query")) if got else ""
            if query:
                beat["shots"].append(dict(first=got[0], last=got[1], query=query, label=bool(s.get("label"))))
                at = got[1] + 1
        if not beat["shots"] and show == "footage" and clean_query(raw.get("query")):
            beat["shots"] = [dict(first=a, last=b, query=clean_query(raw.get("query")), label=False)]
        if len(beat["shots"]) < (2 if show == "gallery" else 1):
            beat.update(show="speaker", shots=[])
    if show in ("split", "phone"):
        beat["query"] = clean_query(raw.get("query"))
        if not beat["query"]:
            beat["show"] = "speaker"
    if show in ("arch_drawing", "before_after"):
        beat["drawing"] = "tower" if str(raw.get("drawing")) == "tower" else "house"
        beat["query"] = clean_query(raw.get("query")) or "modern apartment building"
        beat["before_query"] = clean_query(raw.get("before_query")) or "construction crane building"
        got = span([raw.get("at"), raw.get("at")], a + 1, b)
        beat["at"] = got[0] if got else a + max(1, (b - a) // 2)
    if beat["show"] in ("speaker", "footage"):
        visual = raw.get("visual") or next((dict(kind=k, items=raw[k]) for k in ("list", "crossed") if raw.get(k)), None)
        beat["visual"] = clean_visual(visual, a, b, words)
        if beat["visual"] and beat["visual"]["kind"] == "custom" and beat["show"] != "speaker":
            beat["visual"] = None  # a new drawing is checked against the speaker's picture, so it stands there only
    if beat["visual"]:  # what stands at the top: only the headlines said before the visual begins
        start = beat["visual"]["items"][0][0]
        beat["headlines"] = [h for h in beat["headlines"] if max(x[1] for x in (h["before"], h["big"], h["after"]) if x) < start]
    if beat["show"] in ("split", "gallery"):
        beat["headlines"] = []  # the top of these layouts is taken by pictures
    return beat


def normalise(raw, count, words=None, custom=motion.LEAST):
    """Every word 0..count-1 in exactly one beat, in order; at most two arches and never side by side."""
    beats, at = [], 0
    listed = raw.get("beats") if isinstance(raw.get("beats"), list) else []
    for item in sorted((x for x in listed if isinstance(x, dict)), key=lambda x: x.get("first", 0) if isinstance(x.get("first"), int) else 0):
        got = span([item.get("first"), item.get("last")], at, count - 1)
        if not got:
            continue
        if got[0] > at:
            beats.append(clean_beat({}, at, got[0] - 1))
        beats.append(clean_beat(item, *got, words=words))
        at = got[1] + 1
    if at < count:
        beats.append(clean_beat({}, at, count - 1))
    arches = 0
    for k, beat in enumerate(beats):
        if beat["show"] not in ("arch_drawing", "before_after"):
            continue
        if arches >= MOST_ARCHES or (k and beats[k - 1]["show"] in ("arch_drawing", "before_after")):
            beat.update(show="footage", shots=[dict(first=beat["first"], last=beat["last"], query=beat["query"], label=False)])
        else:
            arches += 1
    own = [b for b in beats if b["visual"] and b["visual"]["kind"] == "custom"]
    for beat in own[custom:]:
        beat["visual"] = None
    return beats


KEYWORDS = (("construction|site|work", "construction crane building"), ("interior|interiors|room|rooms|kitchen", "modern living room interior"),
            ("pool|amenities|amenity|club", "villa swimming pool"), ("garden|park|green", "residential garden walkway"),
            ("home|house|flat|apartment|family", "family living room"), ("project|projects|building|tower", "modern apartment building"))


def rules_plan(words):
    """When the director cannot be asked: a headline on every other sentence, footage where a word clearly calls for it."""
    sentences, start = [], 0
    for i, w in enumerate(words):
        if w.text.rstrip().endswith((".", "?", "!")) or i - start >= 13 or i == len(words) - 1:
            sentences.append((start, i))
            start = i + 1
    beats, used = [], set()
    for n, (a, b) in enumerate(sentences):
        beat = dict(first=a, last=b, show="speaker")
        said = " ".join(plain(words[i].text) for i in range(a, b + 1))
        hit = next((q for keys, q in KEYWORDS if q not in used and re.search(rf"\b({keys})\b", said)), None)
        strong = max(range(a, b + 1), key=lambda i: (plain(words[i].text) not in SMALL_WORDS, len(plain(words[i].text))))
        if hit and n and n % 2:
            used.add(hit)
            beat.update(show="footage", query=hit)
        elif n % 2 == 0 or n == len(sentences) - 1:
            beat["headline"] = dict(before=[a, strong - 1], big=[strong, strong], after=[strong + 1, b])
        beats.append(beat)
    return dict(beats=beats, mood="warm")


def ask_director(words, cfg, frames):
    text = " ".join(f"{i}:{w.text}" for i, w in enumerate(words))
    user = f"The talk, {len(words)} words, numbered 0 to {len(words) - 1}:\n{text}\n\nStarting second of each sentence: " + \
        ", ".join(f"word {i} at {w.start:.1f}s" for i, w in enumerate(words) if i == 0 or words[i - 1].text.rstrip().endswith((".", "?", "!")))
    guide = (KIT / "guide.md").read_text(encoding="utf-8") + ready.guide("Archway")
    user += f"\n\nThis talk is {words[-1].end:.0f} seconds long: give up to {motion.budget(words[-1].end, cfg)} beats a custom visual, one for every line that a new animation can show."
    try:
        said = ai_director.call_api(user, cfg, system=guide, images=frames)
    except RuntimeError:
        if not frames:
            raise
        said = ai_director.call_api(user, cfg, system=guide)  # a model that takes no pictures still plans from the words
    raw = json.loads(said[said.find("{"):said.rfind("}") + 1])
    if not raw.get("beats"):
        raise ValueError("the director sent no beats")
    return raw


# ------------------------------------------------------------------ footage
# a stock building or skyline passes for the client's own project, so only the owner's files may show one
BUILDINGS = re.compile(r"\b(building|buildings|skyline|cityscape|city|skyscrapers?|towers?|facade|exterior|high.?rise|township|aerial)\b", re.I)


def find_picture(query):
    """A clip or a licence-free photo for these words, or None. Nothing that asks for a credit line."""
    if not query:
        return None
    if BUILDINGS.search(query):
        name = broll.slug(query).replace("-", " ")
        clips, said = broll.own_clips(), set(name.split())
        return clips.get(name) or next((p for n, p in clips.items() if set(n.split()) <= said), None) or broll.own_files().get(name)
    path, _ = broll.find_clip(query, None, query, "photo")
    if path:
        return Path(path)
    found = broll.find(query, None, query, "photo")[0]
    if not found:
        return None
    note = Path(found).with_suffix(".json")
    if note.is_file() and str(read_json(note).get("licence", "")).lower() not in ALL_PHOTOS_OK:
        return None
    return Path(found)


class Source:
    """The frames of a clip by the second, read forwards; a photo is one frame."""

    def __init__(self, path):
        self.still = cv2.imdecode(np.fromfile(path, np.uint8), cv2.IMREAD_COLOR) if Path(path).suffix.lower() in (".jpg", ".jpeg", ".png", ".webp") else None
        self.cap = None if self.still is not None else cv2.VideoCapture(str(path))
        self.fps = (self.cap.get(cv2.CAP_PROP_FPS) or 30) if self.cap else 30
        self.seconds = self.cap.get(cv2.CAP_PROP_FRAME_COUNT) / self.fps if self.cap else 0
        self.i, self.last = -1, None

    def at(self, t):
        if self.still is not None:
            return self.still
        if self.seconds:
            t = min(t, max(0.0, self.seconds - .1))
        want = max(0, int(t * self.fps))
        if want < self.i or want > self.i + 90:
            self.cap.set(cv2.CAP_PROP_POS_FRAMES, want)
            self.i = want - 1
        while self.i < want:
            ok, f = self.cap.read()
            if not ok:
                break
            self.last, self.i = f, self.i + 1
        return self.last if self.last is not None else np.zeros((H, W, 3), np.uint8)


def cover(frame, w, h, focus=.5, push=1.0):
    fh, fw = frame.shape[:2]
    s = max(w / fw, h / fh) * push
    cw, ch = w / s, h / s
    x = min(max(0, focus * fw - cw / 2), fw - cw)
    y = (fh - ch) / 2
    return cv2.warpAffine(frame, np.float32([[s, 0, -x * s], [0, s, -y * s]]), (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)


# ------------------------------------------------------------------ the director looks at what was found
CHECK = """You check stock footage for a premium property advertisement. The pictures show what a search found, one row per place in the video,
each row marked with its number and showing three moments of the clip. For each row you are told the words spoken there and what was searched.
A row is bad when a viewer would not connect it with those words or it cheapens the advertisement: an unrelated thing, a cartoon or drawing,
fireworks, a party or holiday decoration, food, a close-up of an object or machine part, a blank or very dark picture, anything confusing.
A building seen from outside, a row of buildings or a city view is always bad, however handsome: only the owner's own files may show
buildings. Search for rooms, people, hands, plans or work at close range instead. When in doubt it is bad: showing the speaker instead is always acceptable. For each bad row you may give a better search of 3 to 5 plain English
words for a filmable thing. Answer JSON only: {"bad":[{"n":2,"query":"bright modern living room"}]}. {"bad":[]} when all fit."""


def pictures_asked(beats):
    """Every place a picture is wanted: (where the search words are held, their key, first word, last word)."""
    for beat in beats:
        if beat["show"] in ("footage", "gallery"):
            for shot in beat["shots"]:
                yield shot, "query", shot["first"], shot["last"]
        elif beat["show"] in ("split", "phone"):
            yield beat, "query", beat["first"], beat["last"]
        elif beat["show"] in ("arch_drawing", "before_after"):
            yield beat, "query", beat["at"], beat["last"]
            if beat["show"] == "before_after":
                yield beat, "before_query", beat["first"], beat["at"]


def moments(path, number):
    """Three moments of a picture side by side, cut as they would be shown full screen, marked with the row number."""
    src = Source(path)
    row = np.hstack([cover(src.at(t), 180, 320) for t in (.6, 2.0, 3.6)])
    cv2.rectangle(row, (0, 0), (54, 36), (0, 0, 0), -1)
    cv2.putText(row, str(number), (8, 27), 0, .9, (0, 255, 255), 2, cv2.LINE_AA)
    return row


def check_footage(beats, words, cfg, folder, call=None):
    """Wrong pictures are searched once more with the director's better words; what is still wrong is dropped, so the speaker stays.
    Returns (looked at, replaced, dropped)."""
    call = call or ai_director.call_api
    looked, replaced, dropped, fine = 0, 0, 0, set()
    folder = Path(folder)
    for attempt in (0, 1):
        asked = []
        for holder, key, a, b in pictures_asked(beats):
            if (id(holder), key) in fine or not holder.get(key):
                continue
            path = find_picture(holder[key])
            if path:
                asked.append((holder, key, a, b, path))
        if not asked:
            break
        sheets = []
        for start in range(0, len(asked), 8):  # eight rows to a sheet, two sheets side by side would be too small to judge
            rows = [moments(x[4], start + i + 1) for i, x in enumerate(asked[start:start + 8])]
            sheet = folder / f"footage_{attempt + 1}_{start // 8 + 1}.jpg"
            cv2.imencode(".jpg", np.vstack(rows), [1, 80])[1].tofile(str(sheet))
            sheets.append(sheet)
        user = "\n".join(f'{i + 1}. spoken: "{" ".join(w.text for w in words[a:b + 1])}" | searched: {holder[key]}' for i, (holder, key, a, b, _) in enumerate(asked))
        said = call(user, cfg, system=CHECK, images=sheets)
        bad = {}
        for x in json.loads(said[said.find("{"):said.rfind("}") + 1]).get("bad") or []:
            if isinstance(x, dict) and isinstance(x.get("n"), int) and 1 <= x["n"] <= len(asked):
                bad[x["n"]] = clean_query(x.get("query"))
        looked += len(asked)
        for i, (holder, key, a, b, _) in enumerate(asked, 1):
            if i not in bad:
                fine.add((id(holder), key))
                continue
            better = bad[i] if attempt == 0 and bad[i] != holder[key] else ""
            holder[key] = better
            replaced += bool(better)
            dropped += not better
        if not bad:
            break
    return looked, replaced, dropped


# ------------------------------------------------------------------ the speaker
def framing(faces):
    """(2x3 matrix that puts the source on the 1080x1920 frame, top of the hair, chin) from the median face box."""
    boxes = [max(f.boxes, key=lambda b: (b[2] - b[0]) * (b[3] - b[1])) for f in faces.frames if f.boxes]
    cover_scale = max(W / faces.width, H / faces.height)
    if not boxes:
        s = cover_scale
        return np.float32([[s, 0, (W - faces.width * s) / 2], [0, s, (H - faces.height * s) / 2]]), 420, 900
    x0, y0, x1, y1 = np.median(np.array(boxes), axis=0)
    cx, top, chin = (x0 + x1) / 2 * faces.width, y0 * faces.height, y1 * faces.height
    face = chin - top
    hair = top - .45 * face
    s = cover_scale * min(1.3, max(1.0, 215 / max(1.0, face * cover_scale)))  # a small face is brought a little closer
    ty = min(130.0, max(H - faces.height * s, 660 - hair * s))  # room for a headline over the head; a plain wall may be stretched a little
    tx = min(0.0, max(W - faces.width * s, W / 2 - cx * s))
    return np.float32([[s, 0, tx], [0, s, ty]]), float(hair * s + ty), float(chin * s + ty)


# ------------------------------------------------------------------ the pictures
def rounded(w, h, r, top_only=False):
    """A mask of 0..255: round top corners (an arch when r is half the width), or all four."""
    r = max(0, min(r, w // 2, h // (1 if top_only else 2)))
    m = np.zeros((h, w), np.uint8)
    if r < 2:
        m[:] = 255
        return m
    if top_only and r == w // 2:
        cv2.ellipse(m, (w // 2, r), (w // 2, r), 0, 180, 360, 255, -1, cv2.LINE_AA)
        m[r:, :] = 255
        return m
    m[r:h - (0 if top_only else r), :] = 255
    m[:, r:w - r] = 255
    for cx, cy in ((r, r), (w - r - 1, r), *(() if top_only else ((r, h - r - 1), (w - r - 1, h - r - 1)))):
        cv2.circle(m, (cx, cy), r, 255, -1, cv2.LINE_AA)
    return m


def paste(img, pic, x, y, mask):
    h, w = mask.shape
    x0, y0, x1, y1 = max(0, x), max(0, y), min(W, x + w), min(H, y + h)
    if x1 <= x0 or y1 <= y0:
        return
    m = mask[y0 - y:y1 - y, x0 - x:x1 - x, None].astype(np.uint16)
    under = img[y0:y1, x0:x1].astype(np.uint16)
    img[y0:y1, x0:x1] = ((under * (255 - m) + pic[y0 - y:y1 - y, x0 - x:x1 - x].astype(np.uint16) * m) // 255).astype(np.uint8)


def arch_line(img, x, y, w, h, r, gap, colour, strength):
    if strength <= .02 or r < 2:
        return
    top = img.copy()
    cx, edge = x + w // 2, w // 2 + gap
    cv2.ellipse(top, (cx, y + r), (edge, r + gap), 0, 180, 360, colour, 3, cv2.LINE_AA)
    for side in (cx - edge, cx + edge):
        cv2.line(top, (side, y + r), (side, min(H, y + h)), colour, 3, cv2.LINE_AA)
    cv2.addWeighted(top, strength, img, 1 - strength, 0, img)


def blend(img, over):
    """The drawn layer over the picture, only where something is drawn."""
    alpha = over[..., 3]
    rows = np.flatnonzero(alpha.any(axis=1))
    if not rows.size:
        return img
    y0, y1 = rows[0], rows[-1] + 1
    cols = np.flatnonzero(alpha[y0:y1].any(axis=0))
    x0, x1 = cols[0], cols[-1] + 1
    a = cv2.multiply(np.ascontiguousarray(alpha[y0:y1, x0:x1]), 1 / 255, dtype=cv2.CV_32F)  # on all processor cores
    img[y0:y1, x0:x1] = cv2.blendLinear(np.ascontiguousarray(img[y0:y1, x0:x1]), np.ascontiguousarray(over[y0:y1, x0:x1, :3]), 1 - a, a)
    return img


class Stage:
    def __init__(self, video, matrix, shapes, show, colours):
        self.video, self.matrix, self.shapes, self.show, self.sources = video, matrix, shapes, show, {}
        self.page, self.accent = bgr(colours["page"]), bgr(colours["acc"])
        self.deep = tuple(int(c * .8) for c in self.page)

    def source(self, key, path):
        if key not in self.sources:
            self.sources[key] = Source(path)
        return self.sources[key]

    def shape(self, t):
        k = max(i for i, (at, _) in enumerate(self.shapes) if at <= t)
        now = self.shapes[k][1]
        if k:
            a = ease((t - self.shapes[k][0]) / .55)
            now = tuple(p + (q - p) * a for p, q in zip(self.shapes[k - 1][1], now))
        return tuple(int(round(v)) for v in now)

    def clip(self, k, path, t, since, w, h, key="", start=0.0):
        src = self.source(f"{k}{key}", path)
        a = min(1.0, max(0.0, (t - since) / 3.5))
        if src.still is not None:  # a photo: a slow move across it and closer
            return cover(src.still, w, h, .42 + .16 * a, 1.02 + .08 * a)
        return cover(src.at(start + max(0.0, t - since)), w, h, .5, 1.0 + .05 * a)

    def speaker(self, t):
        return cv2.warpAffine(self.source("speaker", self.video).at(t), self.matrix, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)

    def inside(self, k, t, w, h):
        row = self.show[k]
        what = row["what"]
        if what == "speaker":
            full = self.speaker(t)
            return full if (w, h) == (W, H) else cover(full, w, h)
        if what == "plan":
            out = np.full((h, w, 3), self.deep, np.uint8)
            line = tuple(min(255, c + 16) for c in self.deep)
            for x in range(w // 2 % 60, w, 60):
                cv2.line(out, (x, 0), (x, h), line, 1)
            for y in range(0, h, 60):
                cv2.line(out, (0, y), (w, y), line, 1)
            return out
        if what == "upper":  # a picture above, the speaker below it
            out = cv2.warpAffine(self.speaker(t), np.float32([[1, 0, 0], [0, 1, SPLIT_SHIFT]]), (W, H), borderMode=cv2.BORDER_REPLICATE)
            panel = self.clip(k, row["path"], t, row["from"], W, SPLIT_AT + 60)
            mask = np.zeros((SPLIT_AT + 60, W), np.uint8)
            mask[:SPLIT_AT] = 255
            cv2.ellipse(mask, (W // 2, SPLIT_AT), (int(W * .72), 56), 0, 0, 180, 255, -1, cv2.LINE_AA)
            paste(out, panel, 0, 0, mask)
            cv2.ellipse(out, (W // 2, SPLIT_AT + 8), (int(W * .72), 56), 0, 0, 180, self.accent, 4, cv2.LINE_AA)
            return out
        if what == "gallery":
            out = np.full((H, W, 3), self.page, np.uint8)
            for n, tile in enumerate(row["tiles"]):
                x, y, tw, th = tile["rect"]
                a = ease((t - tile["at"] + .2) / .4)
                arch_line(out, x, y, tw, th, tw // 2, 12, self.accent, .28 * (1 - a))  # where the next one will stand
                if a <= 0:
                    continue
                pic = self.clip(k, tile["path"], t, tile["at"] - .2, tw, th, f"g{n}")
                yy = int(y + (1 - a) * 90)
                paste(out, pic, x, yy, (rounded(tw, th, tw // 2, True) * a).astype(np.uint8))
                arch_line(out, x, yy, tw, th, tw // 2, 12, self.accent, a)
            return out
        if what == "phone":
            out = np.full((H, W, 3), self.page, np.uint8)
            x, y, pw, ph = PHONE
            paste(out, np.full((ph + 36, pw + 36, 3), 18, np.uint8), x - 18, y - 18, rounded(pw + 36, ph + 36, 76))
            paste(out, self.clip(k, row["path"], t, row["from"], pw, ph), x, y, rounded(pw, ph, 60))
            cv2.rectangle(out, (x + pw // 2 - 62, y + 16), (x + pw // 2 + 62, y + 46), (18, 18, 18), -1)
            return out
        if what == "split":  # before wipes into after
            out = self.clip(k, row["before"], t, row["from"], w, h, "a")
            a = ease((t - row["wipe"]) / 1.2)
            if a > 0:
                after = self.clip(k, row["path"], t, row["from"], w, h, "b")
                edge = int(a * w)
                out[:, :edge] = after[:, :edge]
                if edge < w - 2:
                    cv2.line(out, (edge, 0), (edge, h), IVORY, 7, cv2.LINE_AA)
                    cv2.circle(out, (edge, h // 2), 34, IVORY, -1, cv2.LINE_AA)
                    for d in (-1, 1):
                        cv2.polylines(out, [np.int32([(edge + d * 8, h // 2 - 11), (edge + d * 19, h // 2), (edge + d * 8, h // 2 + 11)])], False, self.deep, 4, cv2.LINE_AA)
            return out
        return self.clip(k, row["path"], t, row["from"], w, h, "", row.get("start", 0.0))

    def change(self, old, new, a, how):
        """The next picture arrives in the way the director asked."""
        h, w = new.shape[:2]
        if how == "fade":
            return cv2.addWeighted(new, a, old, 1 - a, 0)
        out = old.copy()
        if how == "wipe":
            out[:, :int(w * a)] = new[:, :int(w * a)]
        elif how == "slide":
            off = int(w * a)
            if off:
                out[:, :w - off] = old[:, off:]
                out[:, w - off:] = new[:, :off]
        elif how == "arch":
            mask = np.zeros((h, w), np.uint8)
            cv2.circle(mask, (w // 2, h), max(1, int(a * np.hypot(w / 2, h))), 255, -1, cv2.LINE_AA)
            paste(out, new, 0, 0, mask)
        else:
            cut = int(h * (1 - a))
            out[cut:] = new[:h - cut]
        return out

    def frame(self, t, over=None):
        x, y, w, h, r = self.shape(t)
        k = max(i for i, row in enumerate(self.show) if row["from"] <= t)
        since = self.show[k]["from"]
        pic = self.inside(k, t, w, h)
        a = ease((t - since) / .36)
        if k and a < 1 and self.show[k]["what"] != "split":
            pic = self.change(self.inside(k - 1, t, w, h), pic, a, self.show[k].get("how", "rise"))
        if (x, y, w, h, r) == FULL:
            img = pic.copy()
        else:
            img = np.full((H, W, 3), self.page, np.uint8)
            rr = max(0, min(r, w // 2, h))
            paste(img, pic, x, y, rounded(w, h, rr, True))
            arch_line(img, x, y, w, h, rr, 22, self.accent, min(1.0, rr / 300))
        return blend(img, over) if over is not None else img


# ------------------------------------------------------------------ the layout: beats become pictures and lettering
def guess_icon(text):
    return next((icon for keys, icon in ICON_WORDS if re.search(rf"\b({keys})", text)), "house")


def gallery_rects(n):
    if n == 2:
        return [(85, 420, 440, 900), (555, 420, 440, 900)]
    if n == 3:
        return [(85, 250, 440, 620), (555, 250, 440, 620), (320, 900, 440, 620)]
    return [(85, 250, 440, 620), (555, 250, 440, 620), (85, 900, 440, 620), (555, 900, 440, 620)]


def layout(beats, words, duration, chin, hair, captions="pill", accent="#c9a45c"):
    """(window shapes, pictures shown, things drawn, queries that found nothing)."""
    at = lambda i: max(0.0, round(words[i].start - .08, 3))
    end_of = lambda n: at(beats[n + 1]["first"]) if n + 1 < len(beats) else round(duration, 3)
    shown = lambda i: re.sub(r"[.,;:]+$", "", words[i].text)
    pairs = lambda a, b: [[shown(i), at(i)] for i in range(a, b + 1)]
    text_of = lambda a, b: " ".join(shown(i) for i in range(a, b + 1))
    shapes, show, items, missing = [(0.0, FULL)], [], [], []
    headroom = hair - 200  # the space over the head for a headline
    low = headroom < 230
    cap_top = int(min(1330, max(1262, chin + 230)))

    def see(t, what, how="rise", **kw):
        if show and what == "speaker" and show[-1]["what"] == "speaker":
            return
        show.append(dict(what=what, how=how, **{"from": t}, **kw))

    def picture(query):
        path = find_picture(query)
        if not path and query:
            missing.append(query)
        return path

    for n, beat in enumerate(beats):
        start, stop = (0.0 if not n else at(beat["first"])), end_of(n)
        used, full, arched, kind, how = set(), True, False, beat["show"], beat["transition"]
        if kind == "footage":
            for k, s in enumerate(beat["shots"]):
                since = start if not k else at(s["first"])
                until = at(beat["shots"][k + 1]["first"]) if k + 1 < len(beat["shots"]) else stop
                path = picture(s["query"])
                if not path:
                    see(since, "speaker", how)
                    continue
                see(since, "clip", how if not k else "rise", path=str(path), start=.5)
                if s["label"]:
                    a, b = s["first"], min(s["last"], s["first"] + 3)
                    text = text_of(a, b)
                    items.append(dict(type="scrim", at=since, to=until))
                    items.append(dict(type="line", cls="serif", words=[[text, at(a)]], top=1190, px=int(min(200, 960 / (.43 * max(5, len(text))))), at=since, to=until, check=False))
                    used.update(range(a, b + 1))
        elif kind == "gallery":
            found = [(k, s, path) for k, s in enumerate(beat["shots"]) if (path := picture(s["query"]))]
            tiles = []
            if len(found) >= 2:  # one picture alone on a page of arches looks broken: the speaker stays instead
                for (k, s, path), rect in zip(found, gallery_rects(len(found))):
                    since = start if not tiles else at(s["first"])
                    tiles.append(dict(at=since, rect=list(rect), path=str(path)))
                    if s["label"]:
                        a, b = s["first"], min(s["last"], s["first"] + 3)
                        items.append(dict(type="pill", words=pairs(a, b), x=rect[0] + rect[2] // 2, y=min(1370, rect[1] + rect[3] - 110), at=max(since, at(a)), to=stop))
                        used.update(range(a, b + 1))
                see(start, "gallery", how, tiles=tiles)
            else:
                see(start, "speaker", how)
        elif kind in ("split", "phone"):
            path = picture(beat["query"])
            see(start, ("upper" if kind == "split" else "phone") if path else "speaker", how, **(dict(path=str(path)) if path else {}))
        elif kind in ("arch_drawing", "before_after"):
            after = picture(beat["query"])
            before = picture(beat["before_query"]) if kind == "before_after" else None
            if after and (before or kind == "arch_drawing"):
                full, arched = False, True
                shapes.append((start, MAIN))
                turn = at(beat["at"])
                if kind == "arch_drawing":
                    see(start, "plan")
                    see(max(turn, start + 1.0), "clip", path=str(after), start=1.0)
                    items.append(dict(type="draw", kind=beat["drawing"], at=start + .05, to=max(turn, start + 1.0) + .25))
                else:
                    see(start, "split", path=str(after), before=str(before), wipe=turn)
            else:
                see(start, "speaker", how)
        else:
            see(start, "speaker", how)
        if full and shapes[-1][1] != FULL:
            shapes.append((start, FULL))
        on_screen = show[-1]["what"]
        # headlines, one after another at the top
        visual = beat["visual"]
        first_below = visual["items"][0][0] if visual else None
        starts = [min(x[0] for x in (h["before"], h["big"], h["after"]) if x) for h in beat["headlines"]]
        for k, h in enumerate(beat["headlines"] if on_screen not in ("upper", "gallery") else []):
            since = start if not k else at(starts[k])
            until = at(starts[k + 1]) if k + 1 < len(starts) else (at(first_below) if first_below is not None else stop)
            big = text_of(*h["big"])
            room = 999 if arched or low else 320 if on_screen == "phone" else headroom
            px = int(min(206, 940 / (.43 * max(4, len(big))), max(90, room - (130 if h["before"] else 40) - (60 if h["after"] else 0))))
            y = 1010 if low and not arched and on_screen != "phone" else 214
            if h["before"]:
                items.append(dict(type="line", cls="sans", words=pairs(*h["before"]), top=y, px=54, at=since, to=until, check=True))
                y += 72
            mark = dict(mark=h["mark"], mark_at=at(h["big"][1]) + .45) if h["mark"] else {}
            items.append(dict(type="line", cls="serif", words=pairs(*h["big"]), top=y, px=px, at=since, to=until, check=True, **mark))
            y += int(px * 1.06)
            if h["after"]:
                items.append(dict(type="line", cls="sans", words=pairs(*h["after"]), top=y + 6, px=46, at=since, to=until, check=True))
            for key in ("before", "big", "after"):
                if h[key]:
                    used.update(range(h[key][0], h[key][1] + 1))
        if visual and visual["kind"] == "custom":
            spec = visual.get("spec")
            if spec and not low:  # an animation written for this line alone; the captions go on underneath
                a, b = visual["items"][0]
                items.append(dict(type="motion", spec=spec, x=40, y=motion.canvas(hair)[0], w=motion.WIDTH, h=spec["height"], at=at(a), to=min(stop, at(a) + 4.0)))
                written = motion.words_written(spec)
                used.update(i for i in range(beat["first"], beat["last"] + 1) if plain(words[i].text) in written)
        elif visual and visual["kind"] == "ready":
            a, b = visual["items"][0]
            made, written, why = ready.item(visual, [words[i].text for i in range(a, b + 1)], "archway", accent, at(a), stop, hair)
            if made:
                items.append(made)
                used.update(i for i in range(a, b + 1) if depth_design.plain(words[i].text) in written)
            else:
                print(f"        a ready graphic was left out: {why}")
        elif visual and not low:
            entries = []
            for i, (a, b) in enumerate(visual["items"]):
                said = " ".join(plain(words[j].text) for j in range(a, b + 1))
                icon = (visual["icons"][i] if i < len(visual["icons"]) else None) or guess_icon(said)
                entries.append(dict(words=pairs(a, b), at=at(a), icon=icon, value=number_in(words, a, b)))
                used.update(range(a, b + 1))
            items.append(dict(type=visual["kind"], entries=entries, at=entries[0]["at"], to=stop, check=True))
        # every word not already on the screen goes on the caption, a few at a time
        chunk = []
        top = min(1340, max(cap_top, chin + SPLIT_SHIFT + 80)) if on_screen == "upper" else 1300 if on_screen in ("gallery", "phone") else cap_top

        def flush(until):
            if chunk:
                strong = max(chunk, key=lambda i: (plain(words[i].text) not in SMALL_WORDS, len(plain(words[i].text))))
                items.append(dict(type="cap", style=captions, check=captions == "underline", top=int(top), at=at(chunk[0]), to=max(at(chunk[0]) + .3, until),
                                  words=[[words[i].text, at(i), i == strong and plain(words[i].text) not in SMALL_WORDS] for i in chunk]))
                chunk.clear()

        for i in range(beat["first"], beat["last"] + 1):
            if i in used:
                flush(at(i))
                continue
            chunk.append(i)
            if len(chunk) == 4 or words[i].text.rstrip().endswith((".", "?", "!", ",")) or sum(len(words[j].text) + 1 for j in chunk) >= 20:
                flush(at(i + 1) if i < beat["last"] else stop)
        flush(stop)
    return shapes, show, items, missing


def shade(accent, level):
    """The accent in the depth that reads on a ground of this brightness (0..255): deeper on a pale ground, paler on a middling one."""
    h, s, _ = hsv_of(accent)
    if level > 145:
        v, s = .70 - .20 * min(1.0, (level - 145) / 90), max(s, .78) if s >= .12 else s
    else:
        v, s = .97, (.68 - .32 * min(1.0, max(0.0, level - 30) / 115)) if s >= .12 else s
    return hexed(h, s, v)


def set_tones(items, stage, accent):
    """Lettering is dark where the picture behind it is light and light where it is dark; the accent's depth follows the brightness."""
    for item in items:
        if not item.pop("check", False):
            continue
        frame = stage.frame(min(item["to"] - .05, item["at"] + .5))
        y0 = int(item.get("top", 226))
        y1 = int(min(H, y0 + (item["px"] + 20 if "px" in item else 100 if item["type"] == "cap" else 320)))
        grey = cv2.cvtColor(frame[y0:y1, 180:900], cv2.COLOR_BGR2GRAY)
        level = float(grey.mean())
        item["light"] = level > 145
        item["glare"] = not item["light"] and float(np.percentile(grey, 85)) > 165  # white letters over pale patches
        item["colour"] = shade(accent, level)


def sounds(show, items, duration):
    """A soft whoosh where the picture changes and a pop where a graphic arrives."""
    scenes = [dict(start=0, end=row["from"] + .2, swap=sorted(scene_sfx.WHOOSH)[0]) for k, row in enumerate(show) if k and row["from"] > .3]
    scenes += [dict(start=0, end=it["at"], graphic=dict(at=it["at"])) for it in items if it["type"] in VISUALS or it["type"] in ("draw", "motion")]
    return dict(duration=duration, scenes=scenes)


# ------------------------------------------------------------------ making the video
def project(folder, items, duration, colours):
    if folder.exists():
        shutil.rmtree(folder)
    (folder / "assets" / "fonts").mkdir(parents=True)
    shutil.copytree(ROOT / "assets" / "vendor", folder / "assets" / "vendor")
    for f in ("InstrumentSerif-Italic.ttf", "InterTight.ttf", "Mukta-Bold.ttf"):
        shutil.copy(ROOT / "assets" / "fonts" / f, folder / "assets" / "fonts")
    html = (KIT / "page.html").read_text(encoding="utf-8")
    items = ready.write_models(items, folder)
    data = json.dumps(dict(items=items, duration=round(duration, 3), theme=colours), ensure_ascii=False).replace("</", "<\\/")
    html = html.replace("{{MOTION}}", (motion.KIT / "motion.js").read_text(encoding="utf-8")).replace("{{READY}}", ready.HOST)
    (folder / "index.html").write_text(html.replace("{{DURATION}}", f"{duration:.3f}").replace("{{DATA}}", data), encoding="utf-8")
    return folder


def encode(stage, layer, voice, final, duration):
    cmd = ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", str(voice or stage.video),
           "-map", "0:v", "-map", "1:a:0?", "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
           "-t", f"{duration:.3f}", "-movflags", "+faststart", str(final)]
    enc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    over, last = media.frames(layer, FPS, W, H, "bgra"), None
    for i in range(int(round(duration * FPS))):
        raw = next(over, None)
        if raw is not None:
            last = np.asarray(raw if isinstance(raw, np.ndarray) else np.frombuffer(raw, np.uint8)).reshape(H, W, 4)
        enc.stdin.write(stage.frame(i / FPS, last).tobytes())
    enc.stdin.close()
    if enc.wait():
        raise RuntimeError("FFmpeg could not write the video")


def check(final, duration, beats, count):
    failures = []
    info = media.probe(final)
    if abs(info["duration"] - duration) > .3:
        failures.append(f"the video is {info['duration']:.1f} s, the talk is {duration:.1f} s")
    if not info.get("audio"):
        failures.append("there is no sound")
    if (info.get("width"), info.get("height")) != (W, H):
        failures.append("the picture is not 1080x1920")
    if [i for b in beats for i in range(b["first"], b["last"] + 1)] != list(range(count)):
        failures.append("some words are missing from the plan")
    return failures


def carve(beats, a, b):
    """Gives words a..b a beat of their own where the speaker is shown with nothing on screen; None when there is no such place."""
    for k, beat in enumerate(beats):
        if beat["first"] <= a <= beat["last"] and beat["show"] == "speaker" and not beat["visual"]:
            b = min(b, beat["last"])
            if b - a < 1 or any(h[x] and h[x][1] >= a for h in beat["headlines"] for x in ("before", "big", "after")):
                return None
            new = clean_beat({}, a, b)
            parts = ([dict(beat, last=a - 1)] if beat["first"] < a else []) + [new] + ([clean_beat({}, b + 1, beat["last"])] if b < beat["last"] else [])
            beats[k:k + 1] = parts
            return new
    return None


def covered(beats, words, duration, chin, hair, captions):
    """The seconds during which something is drawn or shown (captions do not count)."""
    _, show, items, _ = layout(beats, words, duration, chin, hair, captions)
    spans = [(i["at"], i["to"]) for i in items if i["type"] not in ("cap", "scrim")]
    spans += [(s["from"], show[k + 1]["from"] if k + 1 < len(show) else duration) for k, s in enumerate(show) if s["what"] != "speaker"]
    waiting = [b["visual"]["items"][0][0] for b in beats if b["visual"] and b["visual"]["kind"] == "custom" and not b["visual"].get("spec")]
    return spans + [(words[i].start, words[i].start + 4.0) for i in waiting]


def more_drawings(beats, raw, words, duration, chin, hair, captions, most, can):
    """Stretches with nothing on screen get a new drawing of what is said there, while the video's number of drawings lasts."""
    have = sum(bool(b["visual"] and b["visual"]["kind"] == "custom") for b in beats)
    if hair - 200 < 230:
        return  # no room above the head for a drawing
    for a, b in motion.chunks(words, motion.gaps(covered(beats, words, duration, chin, hair, captions), duration)):
        end = min(b, a + 11)
        if have >= most or not (can or f"{a}-{end}" in (raw.get("drawings") or {})):
            continue
        new = carve(beats, a, b)
        if new:
            new["visual"] = dict(kind="custom", items=[[a, min(end, new["last"])]], icons=[], idea="")
            have += 1


def fill_gaps(beats, words, duration, chin, hair, captions):
    """What is still empty gets the line's weightiest word as a headline, which costs nothing."""
    used = set()
    for a, b in motion.chunks(words, motion.gaps(covered(beats, words, duration, chin, hair, captions), duration)):
        new = carve(beats, a, b)
        if new:
            i, j = motion.weighty(words, new["first"], new["last"], SMALL_WORDS, 2, used)
            used.update(motion.plain(words[k].text) for k in range(i, j + 1))
            new["headlines"] = [dict(before=None, big=[i, j], after=None, mark=None)]


def plan_video(video, raw, words, faces, shots, check=None, cfg=None, folder=None):
    """Everything that is decided before drawing: beats, colours, framing, pictures and lettering."""
    most = motion.budget(faces.duration, cfg)
    beats = normalise(raw, len(words), words, most)
    for x in (raw.get("ready") or []):  # the list every style's director may give; it becomes the beat's visual where the beat is free
        first = x.get("first") if isinstance(x, dict) else None
        b = next((b for b in beats if isinstance(first, int) and b["first"] <= first <= b["last"]), None)
        if b and b["show"] == "speaker" and not b["visual"]:
            last = x.get("last") if isinstance(x.get("last"), int) else b["last"]
            b["visual"] = clean_visual(dict(x, kind="ready", items=[[first, max(first, min(last, b["last"]))]]), b["first"], b["last"], words)
            b["headlines"] = []
    if check:
        check(beats)
    colours = theme(raw.get("accent"), raw.get("page"), scene_theme.look(faces, shots))
    matrix, hair, chin = framing(faces)
    captions = raw.get("captions") if raw.get("captions") in CAPTIONS else "pill"
    more_drawings(beats, raw, words, faces.duration, chin, hair, captions, most, motion.can_write(cfg, folder))
    wanted = []
    for n, b in enumerate(beats):
        if b["visual"] and b["visual"]["kind"] == "custom" and hair - 200 >= 230:
            first, last = b["visual"]["items"][0]
            stop = words[beats[n + 1]["first"]].start if n + 1 < len(beats) else faces.duration
            wanted.append((b["visual"], first, last, b["visual"]["idea"], min(4.0, max(1.5, stop - words[first].start))))
    still = Stage(video, matrix, [(0.0, FULL)], [], colours).speaker
    new = motion.fill(wanted, raw, words, cfg, folder, colours["acc"], still, hair, most=most) if wanted else (0, [], 0.0)
    for b in beats:
        if b["visual"] and b["visual"]["kind"] == "custom" and not b["visual"].get("spec"):
            b["visual"] = None  # no drawing: a headline below may take its place
    fill_gaps(beats, words, faces.duration, chin, hair, captions)
    shapes, show, items, missing = layout(beats, words, faces.duration, chin, hair, captions, colours["acc"])
    set_tones(items, Stage(video, matrix, shapes, show, colours), colours["accd"])
    return dict(beats=beats, colours=colours, matrix=matrix, shapes=shapes, show=show, items=items, missing=missing, captions=captions, new=new)


def run(a, rules, step, analyse_cached, load_ai, load_env, Timing):
    """Called by run.py --mode scenes --look archway."""
    timing = Timing.model_validate(read_json(a.timing))
    faces, shots = step("2 analyse (faces, shots)", analyse_cached, a.video, rules, a.max_seconds)
    words = [w for w in timing.words if w.start < faces.duration]
    if not words:
        raise SystemExit("the timing file has no words inside the video")
    duration = faces.duration
    n = 1
    while (out := ROOT / "output" / f"{a.video.stem}_archway_{n}").joinpath("final.mp4").exists():
        n += 1
    out.mkdir(parents=True, exist_ok=True)

    warnings, source = [], "rules"
    if a.scenes_file:
        raw, source = read_json(a.scenes_file), "file"
    else:
        raw = None
        if not a.no_ai:
            load_env()
            cfg = load_ai()
            if cfg["enabled"]:
                try:
                    from . import scene_look
                    frames = scene_look.frames_sheets(a.video, words, duration, out / "frames.jpg") if cfg.get("see_frames") else []
                    raw, source = step("3 AI director", ask_director, words, cfg, frames), "ai"
                except (RuntimeError, ValueError, KeyError, OSError) as e:
                    warnings.append(str(e)[:300])
        if raw is None:
            raw = rules_plan(words)
    if warnings:
        print("WARNING: The AI director did not run, so this video was edited by simple rules and is weaker than usual. Reason: " + warnings[0])
    write_json(out / "archway_plan.json", raw)

    def look_at_footage(beats):
        try:
            looked, replaced, dropped = check_footage(beats, words, cfg, out)
            print(f"        footage checked: {looked} looked at, {replaced} searched again, {dropped} dropped for the speaker")
        except (RuntimeError, ValueError, OSError) as e:  # the video must still be made
            warnings.append(f"footage not checked: {str(e)[:200]}")
            print(f"        note: the footage could not be checked ({str(e)[:200]})")

    cfg = None
    if not a.no_ai:
        load_env()
        cfg = load_ai()
    p = step("4 scene plan", plan_video, a.video, raw, words, faces, shots, look_at_footage if cfg and cfg["enabled"] and cfg.get("check_photos") else None, cfg, out)
    write_json(out / "archway_plan.json", raw)  # now with the new drawings, so the same plan can be rendered again without paying twice
    made, dropped, cost = p.get("new", (0, [], 0.0))
    if made or dropped:
        print(f"        new animations: {made} made, {len(dropped)} dropped, cost ${cost:.3f}")
    for why in dropped:
        warnings.append(f"no new animation for {why}")
        print(f"        note: no new animation for {why}")
    used = sorted({b["show"] for b in p["beats"]} | {b["visual"]["kind"] for b in p["beats"] if b["visual"]})
    print(f"        editing style: archway\n        scenes chosen by: {source} | {len(p['beats'])} beats | accent {p['colours']['acc']} | captions {p['captions']}")
    print(f"        tools used: {', '.join(used)}")
    for q in p["missing"]:
        print(f"        note: no free footage found for '{q}', so the speaker stays")
    write_json(out / "archway_layout.json", {k: p[k] for k in ("colours", "shapes", "show", "items")})

    layer = out / "graphics.webm"
    step("5 graphics (HyperFrames)", render.render, project(out / "project", p["items"], duration, p["colours"]), layer,
         {**rules, "render": {**rules["render"], "quality": "high"}}, 2)

    def export():
        voice = None
        if media.probe(a.video).get("audio"):
            try:
                voice = sound_clean.enhance(a.video, out)
            except (RuntimeError, OSError) as e:
                print(f"        sound: could not be cleaned, the original is used ({e})")
        if voice:
            mood = raw.get("mood") if raw.get("mood") in music.MOODS else "warm"
            try:
                track = music.pick(mood)
                voice = music.mix(voice, track, out / "voice_music.wav", duration)
                credit = music.credit(track)
                if credit:
                    (out / "credits.txt").write_text(credit, encoding="utf-8")
                    print(f"        music: {mood} ({track.name}); put this in the post: {credit}")
            except (RuntimeError, OSError) as e:
                print(f"        music: could not be added ({e})")
            try:
                voice = scene_sfx.mix(voice, sounds(p["show"], p["items"], duration), out / "voice_sfx.wav", "soft")
            except (RuntimeError, OSError) as e:
                print(f"        sound effects: could not be added ({e})")
        encode(Stage(a.video, p["matrix"], p["shapes"], p["show"], p["colours"]), layer, voice, out / "final.mp4", duration)

    step("6 pictures, lettering and export", export)
    failures = step("7 QC", check, out / "final.mp4", duration, p["beats"], len(words))
    write_json(out / "qc.json", dict(passed=not failures, failures=failures, warnings=warnings + [f"no footage: {q}" for q in p["missing"]]))
    print("\nQC:", "PASSED, now watch the video once yourself" if not failures else "FAILED")
    for f in failures:
        print("  -", f)
    print("video:", out / "final.mp4")
    return 0 if not failures else 2


def stills(video, raw, words, faces, shots, times, out, check=None, cfg=None):
    """One sheet of composed frames at these seconds, to judge a plan without making the video."""
    from . import scene_look
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    p = plan_video(video, raw, words, faces, shots, check, cfg, out)
    page = project(out / "project", p["items"], faces.duration, p["colours"]) / "index.html"
    page.write_text(page.read_text(encoding="utf-8").replace("</body>", scene_look.SEEK + "</body>"), encoding="utf-8")
    stage, tiles = Stage(video, p["matrix"], p["shapes"], p["show"], p["colours"]), []
    for t in times:
        png = (out / "_still.png").resolve()
        subprocess.run([str(scene_look.chrome()), "--headless", "--hide-scrollbars", "--allow-file-access-from-files", "--default-background-color=00000000",
                        f"--window-size={W},{H}", "--virtual-time-budget=4000", f"--screenshot={png}", f"{page.resolve().as_uri()}?t={t:.3f}"], capture_output=True, timeout=120)
        over = cv2.imread(str(png), cv2.IMREAD_UNCHANGED)
        png.unlink()
        tile = cv2.resize(stage.frame(t, over), (270, 480), interpolation=cv2.INTER_AREA)
        cv2.putText(tile, f"{t:g}", (6, 472), 0, .5, (0, 255, 255), 2, cv2.LINE_AA)
        tiles.append(tile)
    while len(tiles) % 6:
        tiles.append(np.zeros_like(tiles[0]))
    cv2.imwrite(str(out / "stills.jpg"), np.vstack([np.hstack(tiles[i:i + 6]) for i in range(0, len(tiles), 6)]), [1, 88])
    return p
