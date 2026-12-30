"""Look at the motion graphics of a scene cut in a browser, without a video, FFmpeg or a render.

  python tools/preview_scenes.py                                   the sample talk, scenes chosen by the rules
  python tools/preview_scenes.py --timing samples/timing.json --scenes output/<run>/scenes.json --theme acid
  python tools/preview_scenes.py --demo                            one scene of every template, to check the look

It writes output/preview/project_scenes_both/index.html. Open that folder through a local web server
(python -m http.server --directory output/preview/project_scenes_both 8765) and open http://localhost:8765 .
A drawn stand-in takes the place of the speaker; the camera moves, black and white and the shift are shown on it."""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from pipeline import scene_director as sd, scene_theme, scene_video as sv  # noqa: E402
from pipeline.schema import FaceFrame, Faces, Shot, Shots, Timing, load_rules, read_json, write_json  # noqa: E402

DEMO = ("You are doing this wrong. First reason is simple. Why? How? What? Nobody asks that. Stop posting without a plan. Now here is the reason. "
        "People open your page on the phone, they scroll, and they leave. You need photos, reviews, and timings. One page per service, not one for all. "
        "That is how you get customers.")
DEMO_CUT = [("speaker_title", 5, [(4, 4)]), ("chapter_number", 4, [(8, 8)]), ("kinetic_words", 6, [(9, 9), (10, 10), (11, 11)]), ("giant_word", 5, [(15, 15)]),
            ("paper_cutout", 5, [(24, 24)]), ("phone_steps", 12, [(28, 28), (31, 31), (33, 33), (36, 36)]), ("stack_cards", 6, [(39, 39), (40, 40), (42, 42)]),
            ("floating_cards", 8, [(43, 44), (46, 46)]), ("fullscreen_text", 6, [(56, 56)])]


def demo():
    words, t = [], .3
    for w in DEMO.split():
        words.append(dict(text=w, start=round(t, 3), end=round(t + .3, 3), confidence=1))
        t += .36 + (.25 if w[-1] in ".?!" else 0)
    scenes, at = [], 0
    for name, count, spans in DEMO_CUT:
        scenes.append(dict(template=name, first=at, last=at + count - 1, emphasis=[dict(first=a, last=b, style="pill" if name == "fullscreen_text" else "big") for a, b in spans]))
        at += count
    assert at == len(words), (at, len(words))
    return Timing.model_validate(dict(words=words)).words, sd.SceneCut.model_validate(dict(source="file", scenes=scenes, zooms=[dict(word=4, move="punch")], visuals=[]))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--timing", type=Path, default=ROOT / "samples" / "timing.json")
    ap.add_argument("--scenes", type=Path, help="a scenes.json; without it the rules cut the talk")
    ap.add_argument("--demo", action="store_true", help="one scene of every new template")
    ap.add_argument("--theme", choices=sorted(scene_theme.themes()), default="acid")
    ap.add_argument("--face", type=float, nargs=4, default=(.36, .2, .64, .4), metavar=("X0", "Y0", "X1", "Y1"), help="where the stand-in face is, as shares of the frame")
    ap.add_argument("--look", help="an editing style in scene_kit/styles, to see its captions and colours")
    ap.add_argument("--no-cutout", action="store_true", help="as on a computer without a cutout model")
    a = ap.parse_args()
    kit = sd.templates(matte=not a.no_cutout)
    if a.demo:
        words, cut = demo()
        cut = sd.repair(cut, words, kit)
    else:
        words = Timing.model_validate(read_json(a.timing)).words
        cut = sd.repair(sd.SceneCut.model_validate(read_json(a.scenes)), words, kit) if a.scenes else sd.by_rules(words, kit)
    cut.theme = a.theme
    if a.look:
        from pipeline import looks
        cut.look, cut.theme = a.look, (looks.get(a.look).get("themes") or [a.theme])[0]
    seconds = words[-1].end + .6
    faces = Faces(width=1080, height=1920, fps=30, duration=seconds, frames=[FaceFrame(t=i / 30, boxes=[tuple(a.face)]) for i in range(int(seconds * 30))])
    plan = sv.build(cut, words, faces, Shots(shots=[Shot(start=0, end=seconds)]), load_rules(), seconds, matte=not a.no_cutout)
    out = ROOT / "output" / "preview"
    out.mkdir(parents=True, exist_ok=True)
    write_json(out / "scene_plan.json", plan)
    project = sv.write_project(plan, out, "both", preview=True)
    sv.describe(plan)
    for w in plan["warnings"]:
        print("        note:", w)
    print(f"\npreview: {project / 'index.html'}\nserve it:  python -m http.server --directory \"{project}\" 8765   then open http://localhost:8765")


if __name__ == "__main__":
    main()
