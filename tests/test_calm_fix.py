import pytest

from pipeline import scene_director as sd, scene_video
from pipeline.schema import Word

GOOD = '{"scenes": [{"template": "speaker_title", "first": 0, "last": 3}]'


def test_text_after_the_answer_is_ignored():
    assert sd.load_answer(GOOD + "}\nI hope this helps")["scenes"]


def test_object_closed_too_early_keeps_the_later_lists():
    out = sd.load_answer(GOOD + '},\n"brolls": [{"word": 1}],\n"zooms": []}')
    assert out["scenes"] and out["brolls"] == [{"word": 1}] and out["zooms"] == []


def test_calm_style_stops_instead_of_using_old_rules():
    words = [Word(text=t, start=i * .4, end=i * .4 + .3) for i, t in enumerate("ye flat bahut accha hai".split())]

    class Shots:
        shots = []
    asked = []

    def call(user, cfg, system=None, **kw):
        asked.append(1)
        return "not json"
    with pytest.raises(RuntimeError, match="could not plan"):
        sd.decide(words, Shots(), dict(read_first=False, icons=False), call=call, look="gold_script")
    assert len(asked) == 3


def test_captions_keep_phrases_together_and_sit_low():
    words = [dict(i=i, text=t, start=i * .3) for i, t in enumerate("aapke paas, kitni badhi facility ho jaati hai".split())]
    s = dict(groups=[dict(lines=[dict(style="small", words=words)])], fullscreen=False)
    scene_video.caption_chunks(s, dict(chin=700), low=True)
    sizes = [sum(len(line["words"]) for line in g["lines"]) for g in s["groups"]]
    assert sum(sizes) == len(words) and min(sizes) >= 2
    assert s["band"] == [1170, 1440]
    assert scene_video.low_band(dict(chin=1300, top=900), False) == [610, 880]


def test_from_to_and_nested_broll_are_understood():
    cut, _ = sd.parse('{"scenes":[{"from":0,"to":5,"template":"story_scene","style":"big","emphasis":[3,4],"broll":{"word":2,"search":"club house interior"}}]}')
    assert (cut.scenes[0].first, cut.scenes[0].last) == (0, 5) and cut.scenes[0].emphasis[0].last == 4
    assert cut.brolls[0].query == "club house interior"


def test_a_property_talk_gets_spread_accents():
    from pipeline import accents
    text = "namaste dosto ye flat dekhiye yahan nineteen hundred square feet hai aur andar aaiye ye kamra pasand aayega sabko dmart and hospital paas hai bilkul ye dream home".split()
    words = [Word(text=t, start=i * .5, end=i * .5 + .4) for i, t in enumerate(text)]
    scenes = [sd.Scene(template="speaker_title", first=i, last=min(i + 2, len(words) - 1)) for i in range(0, len(words), 3)]
    cut = accents.add(sd.SceneCut(source="ai", scenes=scenes, zooms=[], visuals=[]), words, ["story_scene", "giant_word"])
    assert any(g.kind == "stat" and g.value == "1900" for g in cut.graphics)
    marked = [i for i, s in enumerate(cut.scenes) if s.template != "speaker_title" or any(s.first <= g.word <= s.last for g in cut.graphics)]
    assert len(marked) >= 3 and all(b - a > 1 for a, b in zip(marked, marked[1:]))


def test_caption_colours_follow_the_background():
    from pipeline import caption_colours as cc
    assert cc.palette(220, None, 0)["ink"] != "#ffffff" and cc.palette(40, None, 0)["ink"] == "#ffffff"
    assert cc.palette(40, 60, 0)["accent"] != cc.ACCENTS["emerald"][1]  # not green on a green room


def test_the_directors_caption_choice_wins():
    from pipeline import caption_colours as cc
    p = cc.palette(40, None, 0, "violet", "dark")
    assert p["ink"] == "#101b33" and p["accent"] == cc.ACCENTS["violet"][0]
    cut, _ = sd.parse('{"scenes":[{"template":"speaker_title","first":0,"last":3,"caption_colour":"coral","caption_look":"chip"}]}')
    assert (cut.scenes[0].caption_colour, cut.scenes[0].caption_look) == ("coral", "chip")
