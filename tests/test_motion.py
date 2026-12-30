"""New animations: only the listed shapes and said words get through, a bad drawing is dropped, and both styles place a good one."""
import json

import numpy as np

from pipeline import archway, depth, motion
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


def test_depth_places_a_new_drawing_and_does_not_caption_its_words_again():
    spec, _ = motion.clean(GOOD, [w.text for w in TALK], 480)
    beats = depth.normalise(dict(beats=[dict(first=0, last=14, tool="custom", words=[2, 8], idea="x")]), len(TALK))
    beats[0]["spec"] = spec
    shows, items, _, _ = depth.layout(beats, TALK, 8.0, 1000, 660)
    drawn = [i for i in items if i["type"] == "motion"]
    said = " ".join(w["text"] for i in items if i["type"] == "cap" for w in i["words"]).split()
    assert drawn and drawn[0]["y"] + drawn[0]["h"] <= 660 and "construction" not in said and "films." in said
    assert shows[0]["tool"] == "custom"


def test_archway_takes_two_new_drawings_at_most():
    rows = [dict(first=i * 4, last=i * 4 + 3, show="speaker", visual=dict(kind="custom", items=[[i * 4, i * 4 + 3]], idea="x")) for i in range(3)]
    beats = archway.normalise(dict(beats=rows), len(TALK), TALK)
    assert [bool(b["visual"]) for b in beats[:3]] == [True, True, False] and beats[0]["visual"]["idea"] == "x"
    long = archway.normalise(dict(beats=[dict(first=0, last=14, show="speaker", visual=dict(kind="custom", items=[[2, 12]], idea="x"))]), len(TALK), TALK)
    assert long[0]["visual"]["items"] == [[2, 12]]


def test_ready_blocks_only_show_what_was_said_and_never_take_a_file_from_the_writer():
    said = [w.text for w in talk("Bookings rose 40% with films and virtual tours")]
    spec, problems = motion.clean(dict(elements=[
        dict(shape="graph", x=50, y=50, w=900, h=300, points=[10, 40, 90]), dict(shape="counter", x=500, y=200, value=40, suffix="%"),
        dict(shape="counter", x=500, y=300, value=90), dict(shape="bubble", cx=100, cy=100, radius=90, name="phone"),
        dict(shape="icon", cx=300, cy=100, size=200, name="rocket"), dict(shape="graph", x=0, y=0, w=10, h=10, points=[1]),
        dict(shape="card", x=10, y=10, w=300, h=300, query="family floor plan", src="file:///secret", file="C:/secret.png")]), said, 480)
    assert [e["shape"] for e in spec["elements"]] == ["graph", "counter", "bubble", "card"] and len(problems) == 3
    assert "src" not in spec["elements"][-1] and "file" not in spec["elements"][-1]
    assert motion.dress(spec, {})["elements"][-1]["shape"] == "bubble"  # a card without a picture is not drawn


def test_a_longer_video_gets_more_new_drawings_and_empty_stretches_are_found():
    assert [motion.budget(s) for s in (8, 30, 90)] == [2, 6, 18]
    assert motion.gaps([(1.0, 3.0), (10.0, 12.0)], 14.0) == [(3.0, 10.0)]
    words = talk(" ".join(["word"] * 40))
    parts = motion.chunks(words, [(0.0, 10.0)])
    assert len(parts) == 3 and all(a < b for a, b in parts) and parts[0][1] < parts[1][0]


LONG = talk("Today buyers want premium interiors before they invest their lifetime savings. A floor plan alone cannot show sunlight, space or comfort. "
            "Our walkthrough films let families explore every room from anywhere. Bookings arrive months earlier and your team answers fewer doubts.")


def test_neither_style_leaves_a_long_stretch_with_only_captions():
    for style in (depth, archway):
        if style is depth:
            beats = depth.fill_gaps(depth.normalise(dict(beats=[]), len(LONG)), LONG, 19.2, 1000, 660)
            found = depth.covered(beats, LONG, 19.2, 1000, 660)
        else:
            beats = archway.normalise(dict(beats=[]), len(LONG), LONG)
            archway.fill_gaps(beats, LONG, 19.2, 1000, 660, "pill")
            found = archway.covered(beats, LONG, 19.2, 1000, 660, "pill")
        assert [i for b in beats for i in range(b["first"], b["last"] + 1)] == list(range(len(LONG)))
        assert found and sum(b - a for a, b in motion.gaps(found, 19.2)) < 6


def test_the_app_asks_for_drawings_itself_where_the_director_left_nothing():
    raw = dict(beats=[])
    beats = depth.more_drawings(depth.normalise(raw, len(LONG)), raw, LONG, 19.2, 1000, 660, 4, True)
    assert 2 <= sum(b["tool"] == "custom" for b in beats) <= 4
    assert not any(b["tool"] == "custom" for b in depth.more_drawings(depth.normalise(raw, len(LONG)), raw, LONG, 19.2, 1000, 660, 4, False))
    other = archway.normalise(raw, len(LONG), LONG)
    archway.more_drawings(other, raw, LONG, 19.2, 1000, 660, "pill", 4, True)
    assert 2 <= sum(bool(b["visual"]) for b in other) <= 4
