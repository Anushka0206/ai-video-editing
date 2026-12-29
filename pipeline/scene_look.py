"""Lets the AI director see. Before it plans: a sheet of frames from the video. After the plan: one still of every scene,
checked by code for text on text, then shown to the director, which may change the scenes that look wrong. Once."""
import html
import json
import re
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import cv2
import numpy as np

from . import media, scene_director, scene_matte, scene_video as sv

SEEK = "<script>addEventListener('load',()=>document.fonts.ready.then(()=>{const t=+new URLSearchParams(location.search).get('t');for(const k in window.__timelines)window.__timelines[k].seek(t,false)}))</script>"
HITS = "<script>addEventListener('load',()=>document.fonts.ready.then(()=>{const p=document.createElement('pre');p.id='hits';p.textContent=JSON.stringify(window.__textHits());document.body.appendChild(p)}))</script>"
ORDER = """You are a strict art director checking a vertical reel. The picture shows one still of every scene, numbered #0, #1, ... in the corner.
Name only the scenes that are clearly wrong: text over text, text on the face, words hidden behind the head or unreadable on their background,
an empty or nearly blank frame, a picture that does not fit the words said, a crowded or broken layout. Do not name a scene only because you would have chosen differently.
For each give "use": one tool from allowed_tools that fits its words better ("speaker_title" is the plain, safe one), and "drop": true when its diagram or photo is the problem.
Answer with JSON only: {"bad": [{"scene": 3, "why": "short", "use": "speaker_title", "drop": false}]}. At most 5. {"bad": []} when all is well."""


def chrome():
    return next(iter(sorted((Path.home() / ".cache" / "hyperframes" / "chrome").rglob("chrome-headless-shell.exe"))), None)


def save(tiles, columns, out):
    tiles += [np.zeros_like(tiles[0])] * (-len(tiles) % columns)
    out.parent.mkdir(parents=True, exist_ok=True)
    cv2.imencode(".jpg", np.vstack([np.hstack(tiles[k:k + columns]) for k in range(0, len(tiles), columns)]), [1, 80])[1].tofile(str(out))
    return out


def frames_sheets(video, words, duration, out, most=30, per=12):
    """One frame of every two seconds of the talk, each marked with its time and the number of the word said then, on sheets of twelve:
    the director can match what it sees (face, hands, light, free room) with the line. A long video is thinned to `most` frames."""
    reader, tiles = cv2.VideoCapture(str(video)), []
    count = min(most, max(1, round(duration / 2)))
    for k in range(count):
        at = duration * (k + .5) / count
        reader.set(cv2.CAP_PROP_POS_MSEC, at * 1000)
        ok, picture = reader.read()
        if not ok:
            continue
        tile = cv2.resize(picture, (270, 480), interpolation=cv2.INTER_AREA)
        said = next((i for i, w in enumerate(words) if w.end >= at), len(words) - 1)
        for ink, thick in (((0, 0, 0), 5), ((255, 255, 255), 2)):
            cv2.putText(tile, f"{at:.1f}s  w{said}", (8, 24), cv2.FONT_HERSHEY_SIMPLEX, .7, ink, thick, cv2.LINE_AA)
        tiles.append(tile)
    reader.release()
    out = Path(out)
    return [save(tiles[k:k + per], 4, out.with_name(f"{out.stem}_{k // per + 1}{out.suffix}")) for k in range(0, len(tiles), per)]


def voice(video, words):
    """Where the voice is raised and where the speaker pauses, measured from the sound, so the director can hear the talk in words."""
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(video), "-vn", "-ac", "1", "-ar", "8000", "-f", "s16le", "-"], capture_output=True, timeout=300).stdout
    sound = np.frombuffer(raw[:len(raw) // 2 * 2], np.int16).astype(np.float32)
    pauses = [i for i, (a, b) in enumerate(zip(words, words[1:])) if b.start - a.end >= .45]
    loud = {}
    for i, w in enumerate(words):
        piece = sound[int(w.start * 8000):int(w.end * 8000)]
        if len(piece) >= 400 and len(w.text.strip(".,!?")) > 2:  # very short words say little about stress
            loud[i] = float(np.sqrt(np.mean(piece ** 2)))
    stressed = []
    if len(loud) >= 4:
        usual = float(np.median(list(loud.values())))
        top = sorted(loud, key=loud.get, reverse=True)[:max(1, len(loud) // 7)]
        stressed = sorted(i for i in top if loud[i] > usual * 1.25)
    return dict(stressed_words=stressed, pause_after_words=pauses)


def text_hits(plan, work):
    """[{scene, at}] where two different pieces of a scene are drawn on each other. Measured in the page itself."""
    page = sv.write_project(plan, work, "front") / "index.html"
    page.write_text(page.read_text(encoding="utf-8").replace("</body>", HITS + "</body>"), encoding="utf-8")
    dom = subprocess.run([str(chrome()), "--headless", "--allow-file-access-from-files", "--window-size=1080,1920", "--virtual-time-budget=8000", "--dump-dom", page.resolve().as_uri()],
                         capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=180).stdout
    found = re.search(r'<pre id="hits">(.*?)</pre>', dom, re.S)
    return json.loads(html.unescape(found.group(1))) if found else []


def stills_sheet(video, plan, work, model, out):
    """One composed still of every scene on the real video, without rendering it."""
    spots = [s["start"] + (s["end"] - s["start"]) * .72 for s in plan["scenes"]]
    pages = {}
    for layer in ["front"] + (["back"] if plan.get("matte") else []):
        page = sv.write_project(plan, work, layer) / "index.html"
        page.write_text(page.read_text(encoding="utf-8").replace("</body>", SEEK + "</body>"), encoding="utf-8")
        pages[layer] = page.resolve().as_uri()

    def shot(job):
        layer, n = job
        png = (Path(work) / f"{layer}_{n}.png").resolve()
        subprocess.run([str(chrome()), "--headless", "--hide-scrollbars", "--allow-file-access-from-files", "--default-background-color=00000000", "--window-size=1080,1920",
                        "--virtual-time-budget=4000", f"--screenshot={png}", f"{pages[layer]}?t={spots[n]:.3f}"], capture_output=True, timeout=120)
        got = cv2.imread(str(png), cv2.IMREAD_UNCHANGED)
        return got if got.shape[2] == 4 else cv2.cvtColor(got, cv2.COLOR_BGR2BGRA)
    jobs = [(layer, n) for n, s in enumerate(plan["scenes"]) for layer in pages if layer != "back" or s.get("matte")]
    with ThreadPoolExecutor(2) as pool:
        drawn = dict(zip(jobs, pool.map(shot, jobs)))
    fps = plan["fps"]
    where = {round(t * fps): n for n, t in enumerate(spots)}

    class Back:  # the back layer of the frame that is being composed
        def __init__(self): self.i = -1
        def __iter__(self): return self
        def __next__(self):
            self.i += 1
            return drawn.get(("back", where.get(self.i)))
    real, tiles, order = media.frames, [], sorted(where)
    media.frames = lambda v, f, w, h, *x: Back() if x else real(v, f, w, h)
    try:
        for i, raw in zip(order, sv.speaker_frames(video, plan, "back" if "back" in pages else None, model, None, set(order))):
            n = where[i]
            picture = np.frombuffer(raw, np.uint8).reshape(plan["height"], plan["width"], 3).copy()
            top = drawn["front", n]
            alpha = top[..., 3:].astype(np.float32) / 255
            tile = cv2.resize((picture * (1 - alpha) + top[..., :3] * alpha).astype(np.uint8), (270, 480), interpolation=cv2.INTER_AREA)
            cv2.rectangle(tile, (0, 0), (52, 26), (0, 0, 0), -1)
            cv2.putText(tile, f"#{n}", (6, 20), cv2.FONT_HERSHEY_SIMPLEX, .6, (0, 255, 255), 2, cv2.LINE_AA)
            tiles.append(tile)
    finally:
        media.frames = real
    return save(tiles, 5, Path(out))


def apply(cut, plan, bad, words, kit):
    """The director's corrections, put into the cut. Returns a copy and a line for every change."""
    cut, notes = cut.model_copy(deep=True), []
    for fix in bad[:5]:
        k, use = fix.get("scene"), str(fix.get("use") or scene_director.SPEAKER)
        if not isinstance(k, int) or not 0 <= k < len(plan["scenes"]) or "first" not in plan["scenes"][k]:
            continue
        a, b = plan["scenes"][k]["first"], plan["scenes"][k]["last"]
        for scene in cut.scenes:
            if scene.first <= b and scene.last >= a:
                cut.avoid += [[scene.first, plan["scenes"][k].get("type", scene.template)], [scene.first, scene.template], *([[scene.first, "diagram"], [scene.first, "photo"]] if fix.get("drop") else [])]
                scene.template = use if use in kit else scene_director.SPEAKER
        if fix.get("drop"):
            cut.graphics = [g for g in cut.graphics if not a <= g.word <= b]
            cut.brolls = [p for p in cut.brolls if not a <= p.word <= b]
        notes.append(f"review: scene {k} (words {a}-{b}) became {use}: {str(fix.get('why', ''))[:100]}")
    return cut, notes


def review(video, cut, plan, words, kit, cfg, build, work, model, call):
    """(cut, plan) after up to cfg["review_rounds"] looks at the stills: the corrected plan is looked at again, until nothing is changed."""
    for n in range(cfg.get("review_rounds", 1)):
        notes = [w for w in plan["warnings"] if w.startswith("review")]
        fixed, again = look_once(video, cut, plan, words, kit, cfg, build, Path(work) / f"round{n + 1}", model, call)
        if fixed is cut:
            break
        again["warnings"] += [w for w in notes if w not in again["warnings"]]
        cut, plan = fixed, again
    return cut, plan


def look_once(video, cut, plan, words, kit, cfg, build, work, model, call):
    """(cut, plan) after one look at the stills. Never stops an edit: on any problem the given plan stays, with a note."""
    try:
        hits = text_hits(plan, work / "first")
        sheet = stills_sheet(video, plan, work / "first", model, work / "stills.jpg")
        scenes = [dict(scene=k, words=" ".join(w.text for w in words[s["first"]:s["last"] + 1]) if "first" in s else "", tool=s["type"],
                       diagram=s.get("graphic", {}).get("kind"), text_on_text=any(abs(h["at"] - s["start"]) < .01 for h in hits)) for k, s in enumerate(plan["scenes"])]
        said = call(json.dumps(dict(scenes=scenes, allowed_tools=sorted(kit)), ensure_ascii=False), cfg, images=[sheet], system=ORDER)
        bad = json.loads(said[said.find("{"):said.rfind("}") + 1]).get("bad") or []
        bad += [dict(scene=k, why="text on text", use=scene_director.SPEAKER, drop=False) for k, s in enumerate(scenes)
                if s["text_on_text"] and not any(x.get("scene") == k for x in bad if isinstance(x, dict))]
        fixed, notes = apply(cut, plan, [x for x in bad if isinstance(x, dict)], words, kit)
        if not notes:
            plan["warnings"].append(f"review: the director looked at all {len(scenes)} scenes and changed none")
            return cut, plan
        fixed, again = build(scene_director.repair(fixed, words, kit))
        if len(text_hits(again, work / "second")) > len(hits):
            plan["warnings"].append("review: the corrected plan had more text on text, so the first one was kept")
            return cut, plan
        again["warnings"] += notes
        return fixed, again
    except Exception as e:  # a check must never cost the owner the video
        plan["warnings"].append(f"review: not done ({type(e).__name__}: {str(e)[:120]})")
        return cut, plan
