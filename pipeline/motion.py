"""New animations for each video.

A stronger model writes a drawing script (shapes, short words and movements) for one line of the talk. It is data, never program code: the page
draws only the shapes and movements listed here (scene_kit/shared/motion.js). The script is cleaned, drawn once, checked for being visible,
looked at by the director, and only then used. When any of that fails the video goes on without it.
"""
import base64
import json
import math
import re
import subprocess
from pathlib import Path

import cv2
import numpy as np

from . import ai_director
from .schema import ROOT

KIT = ROOT / "scene_kit" / "shared"
SHAPES = dict(rect=("x", "y", "w", "h"), circle=("cx", "cy", "radius"), line=("x1", "y1", "x2", "y2"), path=(), text=("x", "y"))
COLOURS = ("accent", "soft", "white", "dark", "glass", "none")
ENTRIES = ("fade", "draw", "pop", "grow-up", "grow-right", "drop", "rise", "from-left", "from-right", "spin", "type")
IDLE = ("float", "pulse", "spin", "sway")
PATH = re.compile(r"[MmLlHhVvCcSsQqTtAaZz0-9eE+\-.,\s]{4,1500}\Z")
WIDTH = 1000
MOST_PER_VIDEO = 2


def plain(word):
    return re.sub(r"[^\w']+", "", str(word).lower())


def number(value, low, high, default=None):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        return default
    return round(float(max(low, min(high, value))), 2)


def clean(spec, said, height):
    """(the script with everything unknown or unsafe taken out, or None when too little is left; what was wrong)."""
    problems, out = [], []
    said = {plain(w) for w in said}
    listed = spec.get("elements") if isinstance(spec, dict) else None
    for raw in (listed if isinstance(listed, list) else [])[:60]:
        if not isinstance(raw, dict) or raw.get("shape") not in SHAPES:
            problems.append("an unknown shape was left out")
            continue
        shape = raw["shape"]
        item = dict(shape=shape)
        for key in SHAPES[shape]:
            item[key] = number(raw.get(key), -200, 1200)
        if any(item[key] is None for key in SHAPES[shape]):
            problems.append(f"a {shape} without its {'/'.join(SHAPES[shape])} was left out")
            continue
        if shape == "path":
            item["d"] = str(raw.get("d") or "")
            if not PATH.match(item["d"]) or item["d"].lstrip()[:1] not in "Mm":
                problems.append("a path that is not valid SVG path data was left out")
                continue
        if shape == "rect":
            item["r"] = number(raw.get("r"), 0, 200, 0)
        item["fill"] = raw.get("fill") if raw.get("fill") in COLOURS else ("white" if shape == "text" else "none")
        item["stroke"] = raw.get("stroke") if raw.get("stroke") in COLOURS else ("none" if shape == "text" or item["fill"] != "none" else "white")
        item["width"] = number(raw.get("width"), 0, 40, 8)
        item["anim"] = raw.get("anim") if raw.get("anim") in ENTRIES else "fade"
        if item["anim"] == "draw" and item["stroke"] == "none":
            item["stroke"] = "accent"
        item["at"], item["dur"] = number(raw.get("at"), 0, 4, 0), number(raw.get("dur"), .05, 3, .5)
        if raw.get("idle") in IDLE:
            item["idle"] = raw["idle"]
        move = raw.get("move")
        if isinstance(move, dict):
            item["move"] = dict(dx=number(move.get("dx"), -900, 900, 0), dy=number(move.get("dy"), -900, 900, 0),
                                at=number(move.get("at"), 0, 5, 0), dur=number(move.get("dur"), .1, 4, 1))
        if shape == "text":
            text = " ".join(str(raw.get("text") or "").split())[:28]
            unsaid = [w for w in text.split() if plain(w) and plain(w) not in said]
            if not text or unsaid:
                problems.append(f"the text '{text}' was left out: only words the speaker says may be written")
                continue
            item["text"], item["font"] = text, "big" if raw.get("font") == "big" else "clean"
            item["size"] = min(number(raw.get("size"), 60, 190, 80), int(920 / (.56 * max(3, len(text)))))
        out.append(item)
    if sum(i["shape"] != "text" for i in out) < 3:
        return None, problems + ["fewer than three drawn shapes: that is not an animation"]
    return dict(elements=out, height=int(height)), problems


def ask(call, user, cfg, system, images, spent):
    usage = {}
    try:
        said = call(user, cfg, system=system, images=images, usage=usage)
    finally:
        spent.append(float(usage.get("cost") or 0))
    return json.loads(said[said.find("{"):said.rfind("}") + 1])


def writer_settings(cfg):
    """The director's settings with the stronger model of config/ai.json "motion" (through OpenRouter)."""
    own = cfg.get("motion") or {}
    if cfg.get("provider") != "openrouter" or not own.get("model"):
        return dict(cfg, max_tokens=16000, attempts=1, timeout_s=300)
    return dict(cfg, model=own["model"], max_tokens=own.get("max_tokens", 16000), extra_body=own.get("extra_body", cfg["extra_body"]), attempts=1, timeout_s=300)


def page(spec, accent, at, folder):
    """A page that shows the script alone, at second `at` of its own time."""
    height = spec["height"]
    data = json.dumps(dict(spec=spec, x=0, y=0, w=WIDTH, h=height, at=0, to=at + .5), ensure_ascii=False).replace("</", "<\\/")
    fonts = (ROOT / "assets" / "fonts").as_uri()
    html = f"""<!doctype html><meta charset="utf-8"><style>
@font-face{{font-family:MBig;font-weight:100 900;font-stretch:50% 150%;src:url("{fonts}/Anybody.ttf")}}
@font-face{{font-family:MClean;font-weight:100 900;src:url("{fonts}/InterTight.ttf")}}
html,body{{margin:0;background:transparent}}#root{{position:relative;width:{WIDTH}px;height:{height}px;--acc:{accent};--mbig:MBig;--mclean:MClean;--mstretch:60%;font-family:MClean}}
</style><div id="root"></div>
<script src="{(ROOT / 'assets' / 'vendor' / 'gsap.min.js').as_uri()}"></script>
<script>{(KIT / 'motion.js').read_text(encoding='utf-8')}</script>
<script>const tl = gsap.timeline({{ paused: true }}); Motion.draw(document.getElementById("root"), tl, {data}); tl.seek({at});</script>"""
    path = Path(folder) / "_motion.html"
    path.write_text(html, encoding="utf-8")
    return path


def picture(spec, accent, folder):
    """The finished drawing as BGRA."""
    from . import scene_look
    end = max(i["at"] + i["dur"] for i in spec["elements"]) + .2
    source = page(spec, accent, end, folder)
    shot = (Path(folder) / "_motion.png").resolve()
    subprocess.run([str(scene_look.chrome()), "--headless", "--hide-scrollbars", "--allow-file-access-from-files", "--default-background-color=00000000",
                    f"--window-size={WIDTH},{spec['height']}", "--virtual-time-budget=4000", f"--screenshot={shot}", source.resolve().as_uri()], capture_output=True, timeout=120)
    img = cv2.imdecode(np.fromfile(str(shot), np.uint8), cv2.IMREAD_UNCHANGED) if shot.is_file() else None
    source.unlink(missing_ok=True)
    shot.unlink(missing_ok=True)
    return img


def faint(img):
    """What makes a drawing useless before anyone needs to look at it, or None."""
    if img is None or img.ndim != 3 or img.shape[2] != 4:
        return "the drawing could not be drawn"
    seen = img[..., 3] > 60
    if seen.mean() < .015:
        return "almost nothing is visible: use larger shapes, thicker lines and some filled areas"
    cols = np.flatnonzero(seen.any(axis=0))
    if cols[-1] - cols[0] < img.shape[1] * .3:
        return "the drawing is tiny: use most of the canvas width"
    return None


LOOK = """You check one new animation for a premium advertisement before it is used. The picture shows its finished state over the video, above the
speaker. You are told the words spoken there and what it was meant to show. It is good only if a viewer understands it at a glance, it looks neat and
professional, shapes and words do not collide or get cut off, and it has nothing to do with anything else than these words. Answer JSON only:
{"ok":true} or {"ok":false,"why":"one short sentence saying what to change"}."""


def looked_at(img, backdrop, top):
    """The drawing laid on the video frame where it will stand."""
    frame = (backdrop.astype(np.float32) * .8).astype(np.uint8)
    h, w = img.shape[:2]
    x, y = 40, max(0, min(top, frame.shape[0] - h))
    part = frame[y:y + h, x:x + w]
    a = img[:part.shape[0], :part.shape[1], 3:].astype(np.float32) / 255
    part[:] = (part + (img[:part.shape[0], :part.shape[1], :3].astype(np.float32) - part) * a).astype(np.uint8)
    return cv2.resize(frame, (540, 960), interpolation=cv2.INTER_AREA)


def write(line, idea, height, seconds, words, cfg, accent, backdrop, top, folder, spent, call=None):
    """A checked script for this line, or (None, why). Two tries: the second is told what was wrong with the first."""
    call = call or ai_director.call_api
    system = (KIT / "motion.md").read_text(encoding="utf-8")
    said = [w.text for w in words]
    user = (f"The whole talk: {' '.join(said)}\n\nThe line this animation belongs to: \"{line}\"\nWhat to show: {idea or 'the meaning of the line'}\n"
            f"Canvas: {WIDTH} wide, {height} high. It is on screen for {seconds:.1f} seconds.")
    why = "no answer"
    for attempt in range(1, 1 + int((cfg.get("motion") or {}).get("attempts", 2))):
        ask_for = user if attempt == 1 else f"{user}\n\nYour last drawing was rejected: {why} Draw it again with that put right."
        try:
            spec, problems = clean(ask(call, ask_for, writer_settings(cfg), system, [], spent), said, height)
        except (ValueError, KeyError) as e:
            why = f"the answer was not valid JSON ({str(e)[:80]})."
            continue
        if not spec:
            why = "; ".join(problems[-3:])
            continue
        img = picture(spec, accent, folder)
        why = faint(img)
        if why:
            continue
        sheet = Path(folder) / f"motion_look_{attempt}.jpg"
        cv2.imencode(".jpg", looked_at(img, backdrop, top), [1, 85])[1].tofile(str(sheet))
        verdict = ask(call, f'Spoken: "{line}". Meant to show: {idea or line}', dict(cfg, max_tokens=8000), LOOK, [sheet], spent)
        if verdict.get("ok") is True:
            return spec, None
        why = str(verdict.get("why") or "it did not read clearly")[:200]
    return None, why


def canvas(hair):
    """(top, height) of the free space above the head, where a drawing hides nothing."""
    top = int(max(170, hair - 640))
    return top, int(min(620, max(300, hair - top - 10)))


def fill(wanted, raw, words, cfg, folder, accent, frame_at, hair, call=None):
    """Gives every wanted place its script. `wanted`: (holder, first word, last word, idea, seconds). The scripts are kept in raw["drawings"], so
    that the same plan can be rendered again without paying twice. Returns (made, dropped reasons, cost in dollars)."""
    kept = raw.setdefault("drawings", {})
    top, height = canvas(hair)
    made, dropped, spent = 0, [], []
    for holder, a, b, idea, seconds in wanted[:MOST_PER_VIDEO]:
        line = " ".join(w.text for w in words[a:b + 1])
        key = f"{a}-{b}"
        spec = clean(kept[key], [w.text for w in words], height)[0] if key in kept else None
        if not spec and folder and cfg and cfg.get("enabled") and (cfg.get("motion") or {}).get("enabled", True):
            try:
                spec, why = write(line, idea, height, seconds, words, cfg, accent, frame_at(words[a].start), top, folder, spent, call)
            except (RuntimeError, ValueError, KeyError, OSError, subprocess.SubprocessError) as e:
                spec, why = None, str(e)[:200]
            if not spec:
                dropped.append(f"'{line[:50]}': {why}")
        if spec:
            holder["spec"], kept[key] = spec, spec
            made += 1
    return made, dropped, sum(spent)


def words_written(spec):
    return {plain(w) for i in spec["elements"] if i["shape"] == "text" for w in i["text"].split()}
