import pytest
"""The Archway engine: whatever the director sends, every word is shown once and the arch stays rare."""
from types import SimpleNamespace as NS

from pipeline import archway


def said(text):
    return [NS(text=w, start=i * .4, end=i * .4 + .3) for i, w in enumerate(text.split())]


TALK = said("You want bookings before your project is ready? Buyers buy the vision of a future home. "
            "See the interiors, amenities and lifestyle. Talk to StepStones.")


def covered(beats):
    return [i for b in beats for i in range(b["first"], b["last"] + 1)]


def test_a_broken_plan_still_covers_every_word_once():
    raw = dict(beats=[dict(first=5, last=3, headline=dict(big=[99, 99])), dict(first=2, last=12, show="nonsense"), dict(first=10, last=900)])
    assert covered(archway.normalise(raw, len(TALK))) == list(range(len(TALK)))


def test_at_most_two_arches_and_never_side_by_side():
    raw = dict(beats=[dict(first=i * 4, last=i * 4 + 3, show="arch_drawing", query="modern building") for i in range(6)])
    shows = [b["show"] for b in archway.normalise(raw, 24)]
    assert sum(s == "arch_drawing" for s in shows) <= 2
    assert not any(a == b == "arch_drawing" for a, b in zip(shows, shows[1:]))


def test_headline_parts_keep_the_spoken_order_and_big_is_short():
    h = archway.clean_headline(dict(before=[0, 9], big=[2, 8], after=[0, 12]), 0, 12)
    assert h["big"] == [2, 4] and h["before"] == [0, 1] and h["after"][0] > h["big"][1]


def test_no_word_is_dropped_or_shown_twice(monkeypatch):
    monkeypatch.setattr(archway, "find_picture", lambda q: None)
    beats = archway.normalise(archway.rules_plan(TALK), len(TALK))
    shapes, show, items, _ = archway.layout(beats, TALK, TALK[-1].end + .5, chin=1000, hair=660)
    drawn = []
    for it in items:
        if it["type"] == "line":
            drawn += [w for text, _ in it["words"] for w in text.split()]
        elif it["type"] == "cap":
            drawn += [w for w, _, _ in it["words"]]
    assert sorted(archway.plain(w) for w in drawn) == sorted(archway.plain(w.text) for w in TALK)


def test_the_speaker_keeps_room_over_the_head():
    faces = NS(width=720, height=1280, frames=[NS(boxes=[(.436, .375, .638, .49)])])
    matrix, hair, chin = archway.framing(faces)
    assert 560 <= hair <= 720 and chin < 1150
    assert matrix[0][0] >= 1.5 and matrix[1][2] <= 130


def test_every_visual_and_layout_shows_each_word_once(monkeypatch):
    monkeypatch.setattr(archway, "find_picture", lambda q: "clip.mp4")
    text = " ".join(f"word{i}" for i in range(12 * 8)) + " 40 90"
    talk = said(text)
    kinds = ["list", "checklist", "tags", "steps", "versus", "stat", "icons", "drawing", "badge", "pin", "crossed"]
    beats = [dict(first=i * 8, last=i * 8 + 7, show="speaker", visual=dict(kind=k, items=[[i * 8 + 1, i * 8 + 1], [i * 8 + 3, i * 8 + 4]][:archway.VISUALS[k][1]],
                  value=[i * 8 + 1, i * 8 + 1], label=[i * 8 + 3, i * 8 + 4])) for i, k in enumerate(kinds)]
    beats.append(dict(first=88, last=97, show="gallery", shots=[dict(first=88, last=90, query="modern living room", label=True), dict(first=91, last=93, query="villa swimming pool", label=True)]))
    plan = archway.normalise(dict(beats=beats), len(talk), talk)
    assert [b["visual"]["kind"] for b in plan if b["visual"]] == kinds
    _, _, items, _ = archway.layout(plan, talk, talk[-1].end + .5, chin=1000, hair=660, captions="block")
    drawn = []
    for it in items:
        if it["type"] == "line":
            drawn += [w for t, _ in it["words"] for w in t.split()]
        elif it["type"] == "cap":
            drawn += [w for w, _, _ in it["words"]]
        elif it["type"] == "pill":
            drawn += [w for w, _ in it["words"]]
        elif "entries" in it:
            drawn += [w for e in it["entries"] for w, _ in e["words"]]
    assert sorted(drawn) == sorted(w.text for w in talk)


def test_the_directors_colour_is_used_and_kept_readable():
    c = archway.theme("#1fa58a", None)
    assert c["acc"] != c["accd"]
    assert archway.shade(c["accd"], 230) != archway.shade(c["accd"], 60)
    assert archway.theme("not a colour", None, dict(hues=[0] * 36))["acc"].startswith("#")


def test_a_wrong_clip_is_searched_again_and_then_the_speaker_stays(monkeypatch, tmp_path):
    import numpy as np
    monkeypatch.setattr(archway, "find_picture", lambda q: q)
    monkeypatch.setattr(archway, "moments", lambda path, n: np.zeros((320, 540, 3), np.uint8))
    beats = archway.normalise(dict(beats=[dict(first=0, last=9, show="footage", query="modern living room"),
                                          dict(first=10, last=19, show="footage", query="villa swimming pool")]), len(TALK), TALK)
    answers = iter(['{"bad":[{"n":1,"query":"bright apartment interior"}]}', '{"bad":[{"n":1,"query":"another try here"}]}'])
    looked, replaced, dropped = archway.check_footage(beats, TALK, {}, tmp_path, call=lambda *a, **k: next(answers))
    assert (looked, replaced, dropped) == (3, 1, 1)
    assert beats[0]["shots"][0]["query"] == "" and beats[1]["shots"][0]["query"] == "villa swimming pool"


def test_a_gallery_with_one_picture_left_becomes_the_speaker(monkeypatch):
    monkeypatch.setattr(archway, "find_picture", lambda q: "a.mp4" if q == "modern living room" else None)
    beats = archway.normalise(dict(beats=[dict(first=0, last=len(TALK) - 1, show="gallery",
                                               shots=[dict(first=0, last=3, query="modern living room", label=True), dict(first=4, last=7, query="villa swimming pool", label=True)])]), len(TALK), TALK)
    _, show, items, _ = archway.layout(beats, TALK, TALK[-1].end + .5, chin=1000, hair=660)
    assert [r["what"] for r in show] == ["speaker"] and not [i for i in items if i["type"] == "pill"]


def test_a_building_is_shown_only_from_the_owners_own_files(monkeypatch):
    asked = []
    monkeypatch.setattr(archway.broll, "find_clip", lambda *a, **k: (asked.append(a) or "stock.mp4", None))
    monkeypatch.setattr(archway.broll, "own_clips", dict)
    monkeypatch.setattr(archway.broll, "own_files", dict)
    for query in ("apartment building exterior", "city skyline at sunset", "aerial view of towers"):
        assert archway.find_picture(query) is None
    assert not asked and str(archway.find_picture("bright living room interior")) == "stock.mp4"


@pytest.mark.parametrize("style", ["archway", "depth"])
def test_a_whole_run_reaches_the_quality_check(style, monkeypatch, tmp_path):
    """The steps that draw and encode are left out; everything else of run() is called as the app calls it."""
    import types

    from pipeline import depth, media
    module = {"archway": archway, "depth": depth}[style]
    words = tmp_path / "words.json"
    words.write_text("{}", encoding="utf-8")
    monkeypatch.setattr(module, "ROOT", tmp_path)
    monkeypatch.setattr(media, "probe", lambda p: dict(duration=TALK[-1].end + .5, audio=True, width=1080, height=1920))
    plan = dict(beats=[dict(first=0, last=len(TALK) - 1, show="speaker", tool="speaker", visual=None)], colours=dict(acc="#000000"), accent="#000000",
                captions="pill", missing=[], shapes=[], show=[], shows=[], items=[], moves=[], relight=None, matrix=None)
    skipped = {"4": plan, "5": None, "6": None}

    def step(name, fn, *args):
        if name.startswith("2"):
            return types.SimpleNamespace(duration=TALK[-1].end + .5), []
        return skipped[name[0]] if name[0] in skipped else fn(*args)

    a = types.SimpleNamespace(timing=words, video=tmp_path / "v.mp4", max_seconds=None, no_ai=True, scenes_file=None)
    timing = types.SimpleNamespace(model_validate=lambda _: types.SimpleNamespace(words=TALK))
    monkeypatch.setattr(module, "project", lambda folder, *a: folder)
    assert module.run(a, {"render": {}}, step, None, None, None, timing) == 0
