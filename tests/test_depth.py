import pytest

from pipeline import depth
from pipeline.schema import Word


def talk(text):
    return [Word(text=w, start=i * .4, end=i * .4 + .35) for i, w in enumerate(text.split())]


TALK = talk("You want bookings before your project is ready today. Buyers do not buy drawings, they buy the vision of home. Talk to StepStones today.")


@pytest.fixture(autouse=True)
def no_downloads(monkeypatch):
    monkeypatch.setattr(depth.archway, "find_picture", lambda q: q if q else None)
    monkeypatch.setattr(depth, "contact", lambda: None)


def plan(*beats):
    return depth.normalise(dict(beats=list(beats)), len(TALK))


def test_every_word_is_in_one_beat_and_no_tool_has_a_limit():
    beats = plan(*[dict(first=i * 3, last=i * 3 + 2, tool="giant", word=i * 3) for i in range(6)])
    assert [i for b in beats for i in range(b["first"], b["last"] + 1)] == list(range(len(TALK)))
    assert sum(b["tool"] == "giant" for b in beats) == 6


def test_a_word_shown_big_is_not_captioned_again():
    beats = plan(dict(first=0, last=8, tool="giant", word=2), dict(first=9, last=19, tool="stack", words=[12, 15]), dict(first=20, last=23, tool="layers", back=22, front=23))
    shows, items, _, _ = depth.layout(beats, TALK, TALK[-1].end + 1, chin=1000, hair=660)
    captions = " ".join(w["text"] for i in items if i["type"] == "cap" for w in i["words"]).split()
    assert "bookings" not in captions and "drawings," not in captions and "StepStones" not in captions
    assert len(captions) == len(TALK) - 1 - 4 - 2
    assert [r["tool"] for r in shows] == ["giant", "stack", "layers"]


def test_nothing_in_front_reaches_the_face_or_the_bottom_of_the_screen():
    beats = plan(dict(first=0, last=8, tool="labels", queries=["modern living room"], labels=[[2, 2], [5, 5], [8, 8]]),
                 dict(first=9, last=23, tool="layers", back=22, front=20))
    _, items, _, _ = depth.layout(beats, TALK, TALK[-1].end + 1, chin=1000, hair=660)
    front = [i for i in items if i["type"] in ("cap", "label", "front")]
    assert front and all(1040 <= i["y"] <= 1440 for i in front)


def test_a_wall_without_pictures_is_just_the_presenter(monkeypatch):
    monkeypatch.setattr(depth.archway, "find_picture", lambda q: None)
    shows, _, missing, _ = depth.layout(plan(dict(first=0, last=23, tool="wall", queries=["people meeting table"])), TALK, 10, 1000, 660)
    assert shows == [] and missing == ["people meeting table"]


def test_the_rules_plan_is_complete_when_the_director_is_off():
    beats = depth.normalise(depth.rules_plan(TALK), len(TALK))
    assert [i for b in beats for i in range(b["first"], b["last"] + 1)] == list(range(len(TALK)))


def test_the_room_blurs_only_while_something_stands_behind():
    spans = [(2.0, 4.0)]
    assert depth.focus(1.0, spans) == 0 and depth.focus(3.0, spans) == 1 and 0 < depth.focus(2.1, spans) < 1


def test_without_the_owners_logos_no_logo_is_shown(monkeypatch):
    monkeypatch.setattr(depth, "logos", lambda: [])
    shows, _, _, _ = depth.layout(plan(dict(first=0, last=23, tool="logos")), TALK, 10, 1000, 660)
    assert shows == []


def test_a_phrase_stacks_big_and_small_in_sentence_case():
    lines = depth.lockup(talk("waiting to be found"), [0, 3])
    assert [(x["text"], x["little"]) for x in lines] == [("Waiting", False), ("to be", True), ("found", False)]


def test_a_named_country_is_drawn_and_an_unknown_place_is_not():
    path, width, height = depth.outline("India")
    assert path.startswith("M") and width <= 941 and height <= 561
    assert depth.outline("UAE") and depth.outline("world") and depth.outline("Indore") is None
    shows, items, missing, _ = depth.layout(plan(dict(first=0, last=23, tool="map", words=[3, 3], place="Atlantis")), TALK, 10, 1000, 660)
    assert shows == [] and missing == ["map of Atlantis"] and all(i["type"] == "cap" for i in items)


def test_punch_words_come_one_at_a_time_and_only_the_last_takes_the_accent():
    _, items, _, _ = depth.layout(plan(dict(first=0, last=23, tool="punch", words=[12, 14])), TALK, 10, 1000, 660)
    huge = [i for i in items if i["type"] == "giant"]
    assert [i["white"] for i in huge] == [True, True, False] and huge[0]["to"] == huge[1]["at"]


def test_ready_graphics_show_only_what_was_said():
    from pipeline import depth_design, depth_presets
    assert len(depth_presets.PRESETS) >= 70
    for name, (_, example, _) in depth_presets.PRESETS.items():
        spoken = [w for x in example.values() for y in (x if isinstance(x, list) else [x]) for z in (y if isinstance(y, list) else [y]) for w in str(z).split()]
        why, shown = depth_design.check(depth_presets.build(name, example), spoken)
        assert not why and shown, (name, why)
    why, _ = depth_design.check(depth_presets.build("price_tag", {"price": "₹9 crore", "unit": "per home"}), ["a", "lovely", "home"])
    assert why  # a figure nobody said is refused
    assert depth_presets.build("no_such", {}) == "" and depth_presets.build("price_tag", {"wrong": 1}) == ""
