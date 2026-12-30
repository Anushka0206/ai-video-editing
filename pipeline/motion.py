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
SHAPES = dict(rect=("x", "y", "w", "h"), circle=("cx", "cy", "radius"), line=("x1", "y1", "x2", "y2"), path=(), text=("x", "y"),
              graph=("x", "y", "w", "h"), counter=("x", "y"), icon=("cx", "cy", "size"), bubble=("cx", "cy", "radius"), card=("x", "y", "w", "h"))
WEIGHT = dict(graph=3, counter=2, card=2)  # how much of an animation one such block is on its own; every other shape counts 1
ICONS = ("house", "tower", "documents", "plan", "key", "pin", "rupee", "phone", "play", "vr", "handshake", "calendar", "chart", "people", "shield", "star",
         "clock", "search", "camera", "bulb", "sofa", "pool", "tree", "car", "school", "hospital", "cart", "train", "airplane")  # drawn by motion.js
SIGNS = ("", "%", "+", "x", "\u20b9", "$")
COLOURS = ("accent", "soft", "white", "dark", "glass", "none")
ENTRIES = ("fade", "draw", "pop", "grow-up", "grow-right", "drop", "rise", "from-left", "from-right", "spin", "type", "zoom")
IDLE = ("float", "pulse", "spin", "sway")
PATH = re.compile(r"[MmLlHhVvCcSsQqTtAaZz0-9eE+\-.,\s]{4,1500}\Z")
WIDTH = 1000
LEAST = 2  # new animations in one video: one for every few seconds, with no upper limit
LONGEST_GAP = 3.0  # seconds that may pass with no graphic on screen


def budget(duration, cfg=None):
    """How many new animations a video of this length gets. config "most" sets a ceiling only when the owner writes one."""
    own = (cfg or {}).get("motion") or {}
    wanted = max(LEAST, round(duration / float(own.get("every_s", 5))))
    return min(wanted, int(own["most"])) if own.get("most") else wanted


def gaps(spans, duration, longest=LONGEST_GAP):
    """The stretches of the video, longer than `longest`, in which nothing is drawn."""
    found, at = [], 0.0
    for a, b in sorted(spans) + [(duration, duration)]:
        if a - at > longest:
            found.append((at, min(a, duration)))
        at = max(at, b)
    return found


def chunks(words, stretches):
    """(first word, last word) of every place a graphic has to go: a long stretch is cut into parts of about four seconds."""
    out = []
    for start, end in stretches:
        inside = [i for i, w in enumerate(words) if start + .2 <= w.start < end - .4]
        if len(inside) < 2:
            continue
        parts = max(1, math.ceil((end - start) / 4.5))
        step = (end - start) / parts
        for k in range(parts):
            part = [i for i in inside if start + k * step <= words[i].start < start + (k + 1) * step]
            if len(part) >= 2:
                out.append((part[0], part[-1]))
    return out


def weighty(words, a, b, small, most=3, used=()):
    """The run of up to `most` words in a..b that says the most: what goes on screen when no drawing is to be had. Words already shown big are passed over."""
    value = lambda i: 0 if plain(words[i].text) in small or plain(words[i].text) in used else len(plain(words[i].text))
    runs = [(i, j) for i in range(a, b + 1) for j in range(i, min(b, i + most - 1) + 1) if value(i) and value(j)]
    return max(runs, key=lambda r: (sum(value(k) for k in range(r[0], r[1] + 1)) - 3 * sum(not value(k) for k in range(r[0], r[1] + 1)), -r[0])) if runs else (a, a)


def plain(word):
    return re.sub(r"[^\w']+", "", str(word).lower())


def number(value, low, high, default=None):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        return default
    return round(float(max(low, min(high, value))), 2)


def joined(said):
    """The transcript can cut one figure into pieces ("1" ".3" "-1" ".9"): each such run also counts as the single thing that was said."""
    out, glued = [], set()
    for word in said:
        if out and word[:1] in ".,-":
            out[-1] += word
            glued.add(len(out) - 1)
        else:
            out.append(word)
    return [out[i] for i in sorted(glued)]


def clean(spec, said, height):
    """(the script with everything unknown or unsafe taken out, or None when too little is left; what was wrong)."""
    problems, out = [], []
    said = [str(w) for w in said]
    said = said + joined(said)
    numbers = {float(n.replace(",", "")) for w in said for n in re.findall(r"\d[\d,]*(?:\.\d+)?", str(w)) if n.strip(",")}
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
        if shape == "graph":
            points = [number(v, 0, 100) for v in (raw.get("points") if isinstance(raw.get("points"), list) else [])[:12]]
            if len(points) < 3 or None in points:
                problems.append("a graph without 3 to 12 points was left out")
                continue
            item["points"] = points
        if shape == "counter":
            value = number(raw.get("value"), 0, 1e10)
            if value is None or value not in numbers:
                problems.append("a counter was left out: it may only count to a number the speaker says")
                continue
            item["value"] = int(value) if value == int(value) else value
            for key in ("prefix", "suffix"):
                word = str(raw.get(key) or "").strip()[:12]
                item[key] = word if word in SIGNS or (plain(word) and plain(word) in said) else ""
            item["size"] = min(number(raw.get("size"), 80, 260, 160), int(900 / (.6 * max(3, len(str(item["value"])) + len(item["prefix"] + item["suffix"])))))
        if shape in ("icon", "bubble"):
            if raw.get("name") not in ICONS:
                problems.append(f"an {shape} without a known icon name was left out")
                continue
            item["name"] = raw["name"]
        if shape == "card":
            found = re.findall(r"[A-Za-z]+", str(raw.get("query") or ""))[:6]
            if len(found) < 2:
                problems.append("a picture card without 2 or more search words was left out")
                continue
            item["query"], item["tilt"] = " ".join(found).lower(), number(raw.get("tilt"), -20, 20, 0)
        if shape == "path":
            item["d"] = str(raw.get("d") or "")
            if not PATH.match(item["d"]) or item["d"].lstrip()[:1] not in "Mm":
                problems.append("a path that is not valid SVG path data was left out")
                continue
        if shape == "rect":
            item["r"] = number(raw.get("r"), 0, 200, 0)
        lettering = shape in ("text", "counter")
        item["fill"] = raw.get("fill") if raw.get("fill") in COLOURS else ("white" if lettering else "dark" if shape == "bubble" else "none")
        item["stroke"] = raw.get("stroke") if raw.get("stroke") in COLOURS else ("none" if lettering or item["fill"] != "none" else "white")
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
    if sum(WEIGHT.get(i["shape"], 1) for i in out if i["shape"] != "text") < 3:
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


def pictures(spec, a, b, words, kept, cfg, folder, call):
    """Finds and checks a picture for every card. What has no fitting picture is taken out: a wrong picture is worse than none."""
    from . import archway
    wanted = [i for i in spec["elements"] if i["shape"] == "card" and i["query"] not in kept]
    if wanted and cfg and cfg.get("enabled") and cfg.get("check_photos"):  # a new picture is used only after the director has looked at it
        shots = [dict(query=i["query"], first=a, last=b) for i in wanted]
        try:
            archway.check_footage([dict(show="gallery", shots=shots)], words, cfg, folder, call)
        except (RuntimeError, ValueError, OSError):
            shots = [dict(shot, query="") for shot in shots]  # not looked at, so not used
        for item, shot in zip(wanted, shots):
            path = archway.find_picture(shot["query"]) if shot["query"] else None
            if path:
                kept[item["query"]] = str(path)
    spec["elements"] = [i for i in spec["elements"] if i["shape"] != "card" or i["query"] in kept]
    return spec


def dress(spec, kept):
    """A copy of the script with each card's picture inside it, ready for the page."""
    from . import archway
    out = []
    for item in spec["elements"]:
        if item["shape"] == "card":
            path = kept.get(item["query"])
            frame = archway.Source(path).at(1.0) if path and Path(path).is_file() else None
            if frame is None:
                continue
            small = archway.cover(frame, max(2, int(min(500, item["w"]))), max(2, int(min(500, item["w"]) * item["h"] / max(1, item["w"]))))
            item = dict(item, src="data:image/jpeg;base64," + base64.b64encode(cv2.imencode(".jpg", small, [1, 86])[1]).decode())
        out.append(item)
    return dict(spec, elements=out)


def write(line, idea, height, seconds, words, cfg, accent, backdrop, top, folder, spent, call=None, span=(0, 0), kept=None):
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
        kept = {} if kept is None else kept
        spec = pictures(spec, span[0], span[1], words, kept, cfg, folder, call)
        if sum(WEIGHT.get(i["shape"], 1) for i in spec["elements"] if i["shape"] != "text") < 3:
            why = "no fitting picture was found for the cards, and too little is left without them."
            continue
        img = picture(dress(spec, kept), accent, folder)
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


def fill(wanted, raw, words, cfg, folder, accent, frame_at, hair, call=None, most=LEAST):
    """Gives every wanted place its script. `wanted`: (holder, first word, last word, idea, seconds). The scripts are kept in raw["drawings"], so
    that the same plan can be rendered again without paying twice. Returns (made, dropped reasons, cost in dollars)."""
    kept, found = raw.setdefault("drawings", {}), raw.setdefault("drawing_pictures", {})
    top, height = canvas(hair)
    made, dropped, spent, broken = 0, [], [], 0
    for holder, a, b, idea, seconds in wanted[:most]:
        line = " ".join(w.text for w in words[a:b + 1])
        key = f"{a}-{b}"
        spec = clean(kept[key], [w.text for w in words], height)[0] if key in kept else None
        if not spec and can_write(cfg, folder) and broken < 2:
            try:
                spec, why = write(line, idea, height, seconds, words, cfg, accent, frame_at(words[a].start), top, folder, spent, call, (a, b), found)
                broken = 0
            except (RuntimeError, ValueError, KeyError, OSError, subprocess.SubprocessError) as e:
                spec, why = None, str(e)[:200]
                broken += isinstance(e, RuntimeError)  # twice in a row: the service is down or out of credit, so no more is asked
            if not spec:
                dropped.append(f"'{line[:50]}': {why}")
        if spec:
            spec = pictures(spec, a, b, words, found, cfg, folder, call) if folder else spec
            ready = dress(spec, found)
            if sum(WEIGHT.get(i["shape"], 1) for i in ready["elements"] if i["shape"] != "text") < 3:
                dropped.append(f"'{line[:50]}': its pictures are gone, and too little is left without them")
                continue
            holder["spec"], kept[key] = ready, spec
            made += 1
    return made, dropped, sum(spent)


def can_write(cfg, folder):
    return bool(folder and cfg and cfg.get("enabled") and (cfg.get("motion") or {}).get("enabled", True))


def words_written(spec):
    return {plain(w) for i in spec["elements"] if i["shape"] == "text" for w in i["text"].split()}
