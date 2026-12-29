"""New animations: only the listed shapes and said words get through, a bad drawing is dropped, and both styles place a good one."""
import json

import numpy as np

from pipeline import archway, motion
from pipeline.schema import Word


def talk(text):
    return [Word(text=w, start=i * .4, end=i * .4 + .35) for i, w in enumerate(text.split())]


TALK = talk("We transform a simple construction site into a premium living experience today with cinematic films.")
BOX = dict(shape="rect", x=100, y=100, w=600, h=200, fill="accent")
GOOD = dict(elements=[BOX, dict(shape="circle", cx=500, cy=200, radius=80, stroke="white", anim="draw"),
                      dict(shape="path", d="M 100 300 L 500 100 L 900 300 Z", stroke="white"), dict(shape="text", x=500, y=350, text="construction site")])


def test_only_listed_shapes_and_spoken_words_get_through():
    spec, problems = motion.clean(dict(elements=GOOD["elements"] + [
        dict(shape="script", code="fetch('x')"), dict(shape="path", d="url(file:///secret)"), dict(shape="text", x=1, y=1, text="50 lakh only"),
        dict(shape="rect", x="a", y=0, w=1, h=1), dict(BOX, fill="url(#x)", anim="eval", onload="alert(1)")]), [w.text for w in TALK], 480)
    assert [e["shape"] for e in spec["elements"]] == ["rect", "circle", "path", "text", "rect"]
    assert "onload" not in spec["elements"][-1] and spec["elements"][-1]["fill"] == "none" and spec["elements"][-1]["anim"] == "fade"
    assert len(problems) == 4


def test_words_alone_are_not_an_animation():
    spec, _ = motion.clean(dict(elements=[dict(shape="text", x=500, y=200, text="premium living")] * 5), [w.text for w in TALK], 480)
    assert spec is None


def test_a_drawing_the_director_rejects_twice_is_dropped(tmp_path, monkeypatch):
    seen = np.zeros((480, 1000, 4), np.uint8)
    seen[50:400, 100:900] = 255
    monkeypatch.setattr(motion, "picture", lambda *a: seen)
    calls = []

    def call(user, cfg, system=None, images=(), usage=None):
        calls.append(cfg["model"])
        return json.dumps(GOOD if not images else dict(ok=False, why="unclear"))

    cfg = dict(enabled=True, provider="openrouter", model="director", extra_body={}, motion=dict(enabled=True, model="writer"))
    holder, raw = {}, {}
    made, dropped, _ = motion.fill([(holder, 0, 7, "a site becomes a home", 3.0)], raw, TALK, cfg, tmp_path, "#b45309",
                                   lambda t: np.zeros((1920, 1080, 3), np.uint8), 660, call)
    assert made == 0 and "spec" not in holder and "unclear" in dropped[0]
    assert calls == ["writer", "director", "writer", "director"]


def test_a_kept_drawing_is_used_again_without_asking():
    holder, raw = {}, dict(drawings={"0-7": GOOD})
    made, _, cost = motion.fill([(holder, 0, 7, "", 3.0)], raw, TALK, None, None, "#b45309", None, 660)
    assert made == 1 and cost == 0 and holder["spec"]["elements"]


def test_archway_takes_two_new_drawings_at_most():
    rows = [dict(first=i * 4, last=i * 4 + 3, show="speaker", visual=dict(kind="custom", items=[[i * 4, i * 4 + 3]], idea="x")) for i in range(3)]
    beats = archway.normalise(dict(beats=rows), len(TALK), TALK)
    assert [bool(b["visual"]) for b in beats[:3]] == [True, True, False] and beats[0]["visual"]["idea"] == "x"
    long = archway.normalise(dict(beats=[dict(first=0, last=14, show="speaker", visual=dict(kind="custom", items=[[2, 12]], idea="x"))]), len(TALK), TALK)
    assert long[0]["visual"]["items"] == [[2, 12]]
