"""Counts the pieces of text that reach the speaker's face in the finished pages, in every style, without rendering a video.
python tools/face_check.py VIDEO_NAME [VIDEO_NAME ...] --app <folder with output/> [--look ferocious]"""
import argparse
import glob
import html
import json
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from pipeline import looks, scene_director as sd, scene_rules, scene_video as sv  # noqa: E402
from pipeline.schema import Faces, Shots, Timing, read_json  # noqa: E402

REPORT = "<script>addEventListener('load',()=>document.fonts.ready.then(()=>{const p=document.createElement('pre');p.id='hits';p.textContent=JSON.stringify(window.__faceHits());document.body.appendChild(p)}))</script>"


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("videos", nargs="+")
    ap.add_argument("--app", type=Path, required=True)
    ap.add_argument("--look", nargs="+")
    ap.add_argument("--work", type=Path, required=True)
    a = ap.parse_args()
    chrome = sorted((Path.home() / ".cache" / "hyperframes" / "chrome").rglob("chrome-headless-shell.exe"))[0]
    rules, jobs = read_json(ROOT / "config" / "rules.json"), []
    for name in a.videos:
        words = Timing.model_validate(read_json(a.app / "output" / "_enhanced" / f"{name}.words.json")).words
        folder = Path(glob.glob(str(a.app / "output" / "_analysis" / f"{name}_*"))[0])
        faces, shots = Faces.model_validate(read_json(folder / "faces.json")), Shots.model_validate(read_json(folder / "shots.json"))
        words = [w for w in words if w.start < faces.duration]
        old = sorted(glob.glob(str(a.app / "output" / f"{name}_scenes_*" / "scenes.json")))
        for look in a.look or looks.every():
            kit = looks.kit(sd.templates(True), look)
            cut = sd.SceneCut.model_validate(read_json(old[-1])) if old else None
            if cut is None or cut.scenes[-1].last != len(words) - 1:
                cut = sd.by_rules(words, kit, look)
            for s in cut.scenes:
                if s.template not in kit:
                    s.template = sd.SPEAKER
            cut.look, cut.theme = look, looks.get(look)["themes"][0]
            cut, plan = sv.build_full(scene_rules.fill(cut, words, kit), words, faces, shots, rules, faces.duration)
            page = sv.write_project(plan, a.work / f"{name[:12]}_{len(jobs)}", "front") / "index.html"
            page.write_text(page.read_text(encoding="utf-8").replace("</body>", REPORT + "</body>"), encoding="utf-8")
            jobs.append((name, look, plan, page))

    def run(job):
        name, look, plan, page = job
        dom = subprocess.run([str(chrome), "--headless", "--allow-file-access-from-files", "--window-size=1080,1920", "--virtual-time-budget=8000", "--dump-dom", page.resolve().as_uri()],
                             capture_output=True, text=True, encoding="utf-8", errors="replace").stdout
        found = re.search(r'<pre id="hits">(.*?)</pre>', dom, re.S)
        return json.loads(html.unescape(found.group(1))) if found else None
    with ThreadPoolExecutor(2) as pool:
        for (name, look, plan, page), hits in zip(jobs, pool.map(run, jobs)):
            faced = sum("face" in s for s in plan["scenes"])
            if hits is None:
                print(f"??  {name[:12]} {look:9} the page did not answer")
                continue
            bad = sorted({(h["at"], h["scene"]) for h in hits})
            print(f"{'OK ' if not bad else 'HIT'} {name[:12]} {look:9} {faced} scenes with a face, {len(bad)} with text on it", [f"{s}@{t:.0f} {next(h['rect'] for h in hits if h['at'] == t)} face {next(h['face'] for h in hits if h['at'] == t)}" for t, s in bad][:3])


if __name__ == "__main__":
    main()
