"""The tools added from the second set of reference reels: new templates, diagram kinds, the speaker card and the end card. No paid call, no render."""
import cv2
import numpy as np
from conftest import make_faces, make_shots, make_words

from pipeline import graphic, scene_director as sd, scene_video as sv

TALK = make_words("They call me the podcast guy my friend. Honestly I felt lonely for a very long time. This is what we do every single day. "
                  "You need photos, reviews, and timings today. That is how you get more customers from your page.", step=.42).words
KIT = sd.templates()


def find(text):
    return next(i for i, w in enumerate(TALK) if w.text.strip(".,?!").lower() == text)


def one(name, a, b, *emphasis):
    return dict(template=name, first=find(a), last=find(b), emphasis=[dict(first=find(e), last=find(e)) for e in emphasis])


def plan(rules, matte=True, box=(.36, .22, .64, .42)):
    scenes = [one("arc_text", "they", "friend", "podcast"), one("script_accent", "honestly", "time", "lonely"), one("sticker_speaker", "this", "day", "day"),
              one("speaker_card", "you", "today", "photos", "reviews", "timings"), dict(template="speaker_title", first=find("today") + 1, last=len(TALK) - 1, emphasis=[dict(first=len(TALK) - 1, last=len(TALK) - 1)])]
    cut = sd.repair(sd.SceneCut.model_validate(dict(source="file", scenes=scenes, zooms=[], visuals=[])), TALK, KIT)
    return sv.build(cut, TALK, make_faces(box), make_shots(), rules, TALK[-1].end + .1, matte)


def test_new_templates_are_laid_out_inside_the_frame(rules):
    p = plan(rules)
    arc, script, sticker, card, last = p["scenes"]
    assert [s["type"] for s in p["scenes"]] == ["arc_text", "script_accent", "sticker_speaker", "speaker_card", "speaker_title"]
    a = arc["hero"][0]["arc"]
    assert arc["matte"] and a["cy"] - a["r"] - a["px"] >= 60 and a["px"] >= 54
    assert script["hero"][0]["top"] + script["hero"][0]["px"] <= script["band"][0] and script["band"][1] <= sv.SAFE_BOTTOM
    assert sticker["matte"] and sticker["outline"] == "hold"
    rows = [h["y"] for h in card["hero"]]
    assert card["shrink"] and len(rows) == 3 and rows[0] > sv.CARD[3] and rows[-1] + 86 <= card["band"][0] and card["band"][1] <= sv.SAFE_BOTTOM
    shown = {w["i"] for s in p["scenes"] for g in s["groups"] for l in g["lines"] for w in l["words"]} | {w["i"] for s in p["scenes"] for h in s.get("hero", []) for w in h["words"]}
    assert shown == set(range(len(TALK)))  # every spoken word is still on screen once


def test_camera_holds_the_sticker_line_and_the_card(rules):
    p = plan(rules)
    sticker, card = p["scenes"][2], p["scenes"][3]
    mid = lambda s: (s["start"] + s["end"]) / 2
    assert sv.value(p["camera"]["outline"], mid(sticker)) == 1 and sv.value(p["camera"]["outline"], mid(card)) == 0
    assert sv.value(p["camera"]["card"], mid(card)) == 1 and sv.value(p["camera"]["card"], mid(sticker)) == 0
    assert sv.value(p["camera"]["zoom"], mid(card)) == 1.0  # the card keeps its place


def test_without_a_cutout_the_cutout_tools_are_not_used(rules):
    kit = sd.templates(matte=False)
    assert "arc_text" not in kit and "sticker_speaker" not in kit and "speaker_card" in kit and "script_accent" in kit


def test_speaker_card_shrinks_the_picture_onto_the_stage():
    img = np.full((1920, 1080, 3), 200, np.uint8)
    ground = np.full((1920, 1080, 3), 10, np.uint8)
    out = sv.carded(img, 1.0, dict(x=540.0, y=620.0), ground)
    x0, y0, x1, y1 = sv.CARD
    assert out[(y0 + y1) // 2, (x0 + x1) // 2].tolist() == [200] * 3 and out[y0 - 20, 540].tolist() == [10] * 3 and out[y1 + 20, 540].tolist() == [10] * 3
    assert out[y0 + 3, x0 + 3].tolist() == [10] * 3  # rounded corner
    assert np.array_equal(sv.carded(img, 0.0, dict(x=540.0, y=620.0), ground), img)


def test_new_diagram_kinds_need_their_content():
    w = lambda i, kind, **k: dict(word=i, kind=kind, **k)
    got = graphic.choose([w(1, "profile", title="maria", value="200", items=["26 posts", "32 following"]), w(8, "alerts", title="Stripe", items=["You received $2,000", "You received $1,200"]),
                          w(15, "ring", value="64%", title="reach"), w(20, "profile", value="200"), w(24, "alerts", title="x", items=["one"]), w(28, "ring", value="many")], TALK)
    assert [g["kind"] for g in got] == ["profile", "alerts", "ring"]


def test_page_knows_the_new_tools(rules, tmp_path):
    p = plan(rules)
    html = sv.write_project(p, tmp_path).joinpath("index.html").read_text(encoding="utf-8")
    for name in ("arc_text", "script_accent", "sticker_speaker", "speaker_card"):
        assert f"T.{name} =" in html
    for word in ('g.kind === "profile"', 'g.kind === "alerts"', 'g.kind === "ring"', 's.swap === "pop"', "cap-marker", "P.end"):
        assert word in html
    assert p["end"] and p["end"]["text"] and p["end"]["at"] < p["duration"] - 1


def test_end_card_stays_away_from_a_busy_last_scene(rules):
    p = plan(rules)
    assert p["scenes"][-1]["type"] == "speaker_title" and "hero" not in p["scenes"][-1]


def test_clones_stand_behind_the_speaker():
    from pipeline import scene_matte as sm
    img = np.full((192, 108, 3), 40, np.uint8)
    img[60:192, 44:64] = 220  # the speaker: a bright column in the middle
    alpha = np.zeros((192, 108), np.float32)
    alpha[60:192, 44:64] = 1
    out = sm.clones(img, img, alpha, dict(x=54.0, y=90.0), 1.0)
    assert out[150, 54].tolist() == [220] * 3  # the speaker is untouched, on top
    assert out[150, 18, 0] > 60 and out[150, 90, 0] > 60 and out[150, 18, 0] < 220  # a dimmer copy on each side
    assert out[20, 20].tolist() == [40] * 3  # nothing above the copies
    assert np.array_equal(sm.clones(img, img, alpha, dict(x=54.0, y=90.0), 0.0)[:, :30], img[:, :30])


def looks_plan(rules, first="text_window"):
    scenes = [one(first, "they", "friend", "podcast"), one("face_hud", "honestly", "time", "lonely"), one("duotone_wash", "this", "day", "day"),
              one("speaker_title", "you", "today", "photos"), dict(template="spotlight_dim", first=find("today") + 1, last=len(TALK) - 1, emphasis=[dict(first=len(TALK) - 1, last=len(TALK) - 1)])]
    cut = sd.repair(sd.SceneCut.model_validate(dict(source="file", look="bold_creator", scenes=scenes, zooms=[], visuals=[])), TALK, KIT)
    return sv.build(cut, TALK, make_faces((.36, .22, .64, .42)), make_shots(), rules, TALK[-1].end + .1, True)


def test_speaker_looks_reach_the_camera(rules):
    p = looks_plan(rules)
    window, hud, duo, plain, spot = p["scenes"]
    assert [s["type"] for s in p["scenes"]] == ["text_window", "face_hud", "duotone_wash", "speaker_title", "spotlight_dim"]  # three big effects is the most a video gets
    mid = lambda s: (s["start"] + s["end"]) / 2
    dots = looks_plan(rules, "halftone_speaker")["scenes"][0]
    assert dots["type"] == "halftone_speaker" and dots["look"] == "dots"
    for scene, key in ((duo, "duo"), (spot, "spot")):
        assert sv.value(p["camera"][key], mid(scene)) == 1 and sv.value(p["camera"][key], mid(hud)) == 0
    x0, y0, x1, y1 = hud["hud"]
    assert 0 < x0 < x1 < 1080 and y0 < y1 < hud["band"][0]
    assert len(window["hero"][0]["text"]) <= 8  # a long word leaves only a slit to look through
    assert window["edge"] and window["hero"][0]["win"]["y"] < window["band"][0] <= sv.SAFE_BOTTOM - 200


def test_looks_change_the_picture_only_when_on():
    img = np.random.default_rng(1).integers(0, 255, (384, 216, 3), dtype=np.uint8)
    face, ink, accent = dict(x=108.0, y=120.0), [10, 10, 20], [40, 220, 255]
    for key in ("spot", "duo", "dots"):
        out = sv.styled(img, key, 1.0, face, ink, accent)
        assert out.shape == img.shape and out.dtype == np.uint8 and not np.array_equal(out, img)
    spot = sv.styled(np.full((384, 216, 3), 200, np.uint8), "spot", 1.0, face, ink, accent)
    assert spot[120, 108, 0] == 200 and spot[380, 5, 0] < 80  # light on the face, dark in the corner
    dots = sv.styled(img, "dots", 1.0, face, ink, accent)
    assert len(np.unique(dots.reshape(-1, 3), axis=0)) == 2  # print has two colours


def test_ranking_price_and_tags_need_their_content():
    w = lambda i, kind, **k: dict(word=i, kind=kind, **k)
    got = graphic.choose([w(1, "tiers", items=["CapCut", "Premiere", "Paint"], highlight=0), w(8, "price", title="AI plan", value="₹0", items=["₹2,000"]),
                          w(15, "tags", items=["clear", "sharp", "intentional", "fast", "simple", "honest", "extra"]), w(20, "tiers", items=["one"]), w(24, "price", value="free"), w(28, "tags", items=["a", "b"])], TALK)
    assert [g["kind"] for g in got] == ["tiers", "price", "tags"] and len(got[2]["items"]) == 6


def test_every_new_template_is_offered_to_the_second_pass():
    for name in ("arc_text", "script_accent", "sticker_speaker", "speaker_card", "neon_word", "clone_trio", "text_window", "face_hud", "spotlight_dim", "duotone_wash", "halftone_speaker"):
        assert name in KIT and name in sd.EXTRA and name in sd.ENRICH
