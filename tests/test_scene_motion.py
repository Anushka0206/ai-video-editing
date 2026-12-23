"""Scene mode, motion templates: graphics behind the speaker, hero words, transitions and the cutout, without a render."""
import numpy as np
import pytest
from conftest import make_faces, make_shots, make_words

from pipeline import scene_director as sd, scene_matte as sm, scene_video as sv

TALK = make_words("You are doing this all wrong my friend. First reason is very simple indeed. Why? How? What? Nobody ever asks that. "
                  "Never post without a clear plan. People open your page on the phone and leave. You need photos, reviews, and timings today. "
                  "That is how you get customers.", step=.42).words
KIT = sd.templates()


def cut(scenes):
    return sd.repair(sd.SceneCut.model_validate(dict(source="file", scenes=scenes, zooms=[], visuals=[])), TALK, KIT)


def find(text):
    return next(i for i, w in enumerate(TALK) if w.text.strip(".,?!").lower() == text)


def one(name, a, b, *emphasis):
    return dict(template=name, first=find(a), last=find(b), emphasis=[dict(first=find(e), last=find(e)) for e in emphasis])


def full():
    return cut([one("speaker_title", "you", "friend", "wrong"), one("chapter_number", "first", "indeed", "simple"), one("kinetic_words", "why", "that", "why", "how", "what"),
                one("giant_word", "never", "plan", "never"), one("phone_steps", "people", "leave", "page", "phone"), one("stack_cards", "need", "today", "photos", "reviews", "timings")
                | dict(first=find("leave") + 1), dict(template="paper_cutout", first=find("today") + 1, last=len(TALK) - 1, emphasis=[dict(first=len(TALK) - 1, last=len(TALK) - 1)])])


def plan(c, rules, matte=True, box=(.36, .2, .64, .4)):
    return sv.build(c, TALK, make_faces(box), make_shots(), rules, TALK[-1].end + .1, matte)


def shown(p):
    text = [w["i"] for s in p["scenes"] for g in s["groups"] for l in g["lines"] for w in l["words"]]
    # kinetic_words repeats its poster words in the text block; every other hero word leaves the text
    return sorted(text + [w["i"] for s in p["scenes"] for h in s.get("hero", []) for w in h["words"] if w["i"] not in text])


def test_number_reading():
    words = make_words("my first point and reason two then 3 reasons but two people came do it").words
    assert sd.chapter(0, 2, words) == (1, "01") and sd.chapter(3, 5, words) == (5, "02") and sd.chapter(6, 8, words) == (7, "3")
    assert sd.chapter(9, 14, words) is None  # "two people", "do": a number alone is not a chapter


def test_templates_behind_the_speaker_need_a_cutout():
    without = sd.templates(matte=False)
    assert {"giant_word", "chapter_number", "paper_cutout"} <= set(KIT) and not {"giant_word", "chapter_number", "paper_cutout"} & set(without)
    assert "kinetic_words" in without and sd.repair(sd.SceneCut.model_validate(full().model_dump()), TALK, without).scenes[3].template == "speaker_title"


def test_rules_read_the_words_instead_of_rotating():
    used = [s.template for s in sd.by_rules(TALK, KIT).scenes]
    assert used[0] == "speaker_title" and {"chapter_number", "kinetic_words", "giant_word"} <= set(used), used
    assert len(set(used)) >= 5
    plain = [s.template for s in sd.by_rules(TALK, sd.templates(matte=False)).scenes]
    assert "kinetic_words" in plain and not {"giant_word", "chapter_number", "paper_cutout"} & set(plain)


def test_every_word_is_shown_once_and_heroes_leave_the_text(rules):
    c = full()
    assert [s.template for s in c.scenes] == ["speaker_title", "chapter_number", "kinetic_words", "giant_word", "phone_steps", "stack_cards", "paper_cutout"]
    p = plan(c, rules)
    assert shown(p) == list(range(len(TALK)))
    by = {s["type"]: s for s in p["scenes"]}
    assert by["chapter_number"]["hero"][0]["text"] == "01" and [h["text"] for h in by["kinetic_words"]["hero"]] == ["Why", "How", "What"]
    assert by["giant_word"]["hero"][0]["lines"][0]["text"] == "Never" and len(by["stack_cards"]["hero"]) == 3 and len(by["phone_steps"]["beats"]) >= 2
    for s in p["scenes"]:
        for g in s["groups"]:
            for l in g["lines"]:
                room = s["col"]["width"] if "col" in s else sv.MAX_W
                assert l["px"] >= rules["text"]["min_font_px"] and sv.width(" ".join(w["text"] for w in l["words"]), l["style"], p["brand"]) * l["px"] <= room + 2


def test_poster_words_fit_the_frame(rules):
    p = plan(full(), rules)
    for s in p["scenes"]:
        for h in s.get("hero", []):
            for l in h.get("lines", []):
                assert sv.width(l["text"].upper(), "display", p["brand"]) * l["px"] <= 1005
            if s["type"] == "kinetic_words":
                half = sv.width(h["text"].upper(), "display", p["brand"]) * h["px"] / 2
                assert 0 <= h["x"] - half and h["x"] + half <= 1080 and s["start"] <= h["at"] < h["out"] <= s["end"] + .01


def test_camera_turns_grey_shifts_and_outlines_only_where_asked(rules):
    p = plan(full(), rules)
    by, cam = {s["type"]: s for s in p["scenes"]}, p["camera"]
    mid = lambda s: (s["start"] + s["end"]) / 2
    assert sv.value(cam["mono"], mid(by["giant_word"])) == 1 and sv.value(cam["mono"], mid(by["chapter_number"])) == 0
    assert sv.value(cam["shift"], mid(by["paper_cutout"])) == by["paper_cutout"]["shift"] < 0 and sv.value(cam["shift"], mid(by["speaker_title"])) == 0
    assert sv.value(cam["outline"], by["giant_word"]["start"] + .3) == 1
    assert p["matte"] == [[s["start"], s["end"]] for s in p["scenes"] if s.get("matte")] and len(p["matte"]) == 4
    assert all(a[0] <= b[0] for keys in cam.values() for a, b in zip(keys, keys[1:]))


def test_without_a_cutout_nothing_goes_behind_the_speaker(rules):
    p = plan(full(), rules, matte=False)
    assert not p["matte"] and shown(p) == list(range(len(TALK)))
    assert [s["type"] for s in p["scenes"]].count("speaker_title") == 4 and any("not possible" in w for w in p["warnings"])
    k = next(s for s in p["scenes"] if s["type"] == "kinetic_words")
    f = p["faces"][0]
    for h in k["hero"]:  # in front of the speaker now: never across the face
        half = sv.width(h["text"].upper(), "display", p["brand"]) * h["px"] / 2
        assert h["x"] - half >= f["r"] or h["x"] + half <= f["l"] or h["y"] + h["px"] * .43 <= f["top"]


def test_transitions_take_turns(rules):
    scenes = []
    for k in range(0, 60, 10):
        scenes += [dict(template="speaker_title", first=k, last=k + 4), dict(template="fullscreen_text", first=k + 5, last=min(k + 9, len(TALK) - 1))]
    p = plan(sd.repair(sd.SceneCut.model_validate(dict(scenes=[s for s in scenes if s["first"] < len(TALK)])), TALK, KIT), rules)
    to_full = [s["exit"] for s in p["scenes"] if s["exit"] in sv.COVER]
    to_speaker = [s["exit"] for s in p["scenes"] if s["exit"] in sv.REVEAL]
    assert len(set(to_full)) == 3 and len(set(to_speaker)) >= 2
    assert all(b["from_flood"] for a, b in zip(p["scenes"], p["scenes"][1:]) if a["exit"] in sv.COVER)
    assert all("eye" in s for s in p["scenes"] if s["exit"] == "iris")


def test_both_layers_reach_the_page(rules, tmp_path):
    p = plan(full(), rules)
    front, back = sv.write_project(p, tmp_path), sv.write_project(p, tmp_path, "back")
    assert front != back and 'data-layer="front"' in (front / "index.html").read_text(encoding="utf-8")
    html = (back / "index.html").read_text(encoding="utf-8")
    assert 'data-layer="back"' in html and "{{" not in html and "T.giant_word" in html and "https://" not in html.replace("http://www.w3.org", "")
    assert "__seek" not in html and "__seek" in (sv.write_project(p, tmp_path, "both", preview=True) / "index.html").read_text(encoding="utf-8")


def test_back_layer_shows_only_where_the_speaker_is_not():
    img, back = np.full((4, 4, 3), 100, np.uint8), np.zeros((4, 4, 4), np.uint8)
    back[:, :2] = (0, 255, 255, 255)
    alpha = np.zeros((4, 4), np.float32)
    alpha[:2] = 1
    out = sm.under(img, back, alpha)
    assert (out[:2] == 100).all() and (out[2:, :2] == (0, 255, 255)).all() and (out[2:, 2:] == 100).all()
    assert (sm.grey(np.dstack([np.full((2, 2), v, np.uint8) for v in (10, 200, 90)]), 1).std(axis=2) == 0).all()
    wide = np.zeros((40, 40), np.float32)
    wide[15:25, 15:25] = 1
    ring = sm.outline(np.zeros((40, 40, 3), np.uint8), wide, (0, 255, 255), 1, px=3)
    assert ring[13, 20, 1] == 255 and ring[20, 20, 1] == 0 and ring[2, 2, 1] == 0


def test_matte_is_smoothed_and_full_size():
    calls = []

    def predict(rgb):
        calls.append(rgb.shape)
        return np.full(rgb.shape[:2], 1.0 if len(calls) == 1 else .8, np.float32)
    m = sm.Matte("test", predict)
    frame = np.zeros((200, 100, 3), np.uint8)
    assert m(frame).shape == (200, 100) and calls[0] == (100, 50, 3)
    assert .8 < float(m(frame).mean()) < 1  # held towards the frame before
    m.reset()
    assert float(m(frame).mean()) == pytest.approx(.8, abs=.01)
