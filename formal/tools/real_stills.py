"""Stills of an edit on the REAL video, without rendering it: the speaker with light and cutout, and both graphics layers, one picture per scene.
python tools/real_stills.py VIDEO --timing WORDS.json --scenes SCENES.json --look ferocious --out sheet.jpg"""
import argparse
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from pipeline import broll, looks, scene_director as sd, scene_matte, scene_rules, scene_video as sv  # noqa: E402
from pipeline.schema import Faces, Shots, Timing, read_json  # noqa: E402

SEEK = "<script>addEventListener('load',()=>document.fonts.ready.then(()=>{const t=+new URLSearchParams(location.search).get('t');for(const k in window.__timelines)window.__timelines[k].seek(t,false)}))</script>"


def chrome():
    return next(iter(sorted((Path.home() / ".cache" / "hyperframes" / "chrome").rglob("chrome-headless-shell.exe"))), None)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("video", type=Path)
    ap.add_argument("--timing", type=Path, required=True)
    ap.add_argument("--scenes", type=Path, required=True)
    ap.add_argument("--faces", type=Path, required=True, help="the folder in output/_analysis with faces.json and shots.json")
    ap.add_argument("--look", required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--at", type=float, nargs="+", default=[.72], help="where in each scene, 0 to 1")
    ap.add_argument("--plan-only", action="store_true")
    a = ap.parse_args()
    words = Timing.model_validate(read_json(a.timing)).words
    faces, shots = Faces.model_validate(read_json(a.faces / "faces.json")), Shots.model_validate(read_json(a.faces / "shots.json"))
    kit = looks.kit(sd.templates(True), a.look)
    cut = sd.SceneCut.model_validate(read_json(a.scenes))
    cut.look, cut.theme = a.look, looks.get(a.look)["themes"][0]
    for scene in cut.scenes:  # a saved cut of another style: its own effects become plain lines before this style's pass
        if scene.template not in kit:
            scene.template = sd.SPEAKER
    cut = scene_rules.fill(cut, words, kit, fetch=None)
    cut, plan = sv.build_full(cut, words, faces, shots, read_json(ROOT / "config" / "rules.json"), faces.duration, fetch=None)
    sv.describe(plan)
    print("animations and visualisations:", sum(sv.shows(x) for x in plan["scenes"] if x["type"] != "outro"))
    for w in plan["warnings"]:
        print("        note:", w[:170])
    if a.plan_only:
        return
    work = a.out.parent / (a.out.stem + "_layers")
    work.mkdir(parents=True, exist_ok=True)
    spots = [(s, s["start"] + (s["end"] - s["start"]) * share) for s in plan["scenes"] for share in a.at]
    shots_, pages = {}, {}
    for layer in ["front"] + (["back"] if plan.get("matte") else []):
        page = sv.write_project(plan, work, layer) / "index.html"
        page.write_text(page.read_text(encoding="utf-8").replace("</body>", SEEK + "</body>"), encoding="utf-8")
        pages[layer] = page.resolve().as_uri()
    for n, (s, t) in enumerate(spots):
        for layer, page in pages.items():
            if layer == "back" and not s.get("matte"):
                continue
            png = (work / f"{layer}_{n}.png").resolve()
            subprocess.run([str(chrome()), "--headless", "--hide-scrollbars", "--allow-file-access-from-files", "--default-background-color=00000000", "--window-size=1080,1920",
                            "--virtual-time-budget=4000", f"--screenshot={png}", f"{page}?t={t:.3f}"], capture_output=True)
            got = cv2.imread(str(png), cv2.IMREAD_UNCHANGED)
            shots_[layer, n] = got if got.shape[2] == 4 else cv2.cvtColor(got, cv2.COLOR_BGR2BGRA)  # a picture without a clear spot is saved without alpha
    model, fps = scene_matte.available(), plan["fps"]
    where = {round(t * fps): n for n, (_, t) in enumerate(spots)}

    class Back:  # the back layer of the frame that is being drawn
        def __init__(self): self.i = -1
        def __iter__(self): return self
        def __next__(self):
            self.i += 1
            return shots_.get(("back", where.get(self.i)))
    real, sv.media.frames = sv.media.frames, None
    sv.media.frames = lambda v, f, w, h, *x: Back() if x else real(v, f, w, h)
    tiles, order = [], sorted(where)
    for i, raw in zip(order, sv.speaker_frames(a.video, plan, "back" if "back" in pages else None, model, None, set(order))):
        img, (s, t) = np.frombuffer(raw, np.uint8).reshape(plan["height"], plan["width"], 3).copy(), spots[where[i]]
        top = shots_["front", where[i]]
        al = top[..., 3:].astype(np.float32) / 255
        img = (img * (1 - al) + top[..., :3] * al).astype(np.uint8)
        tile = cv2.resize(img, (360, 640), interpolation=cv2.INTER_AREA)
        cv2.rectangle(tile, (0, 614), (360, 640), (25, 25, 25), -1)
        cv2.putText(tile, f"{t:.1f}s {s['type']}" + (" + " + s["graphic"]["kind"] if "graphic" in s else ""), (6, 633), cv2.FONT_HERSHEY_SIMPLEX, .52, (255, 255, 255), 1, cv2.LINE_AA)
        tiles.append(tile)
    wide = 5
    tiles += [np.zeros_like(tiles[0])] * (-len(tiles) % wide)
    cv2.imencode(".jpg", np.vstack([np.hstack(tiles[k:k + wide]) for k in range(0, len(tiles), wide)]), [1, 88])[1].tofile(str(a.out))
    print("stills:", a.out)


if __name__ == "__main__":
    main()
