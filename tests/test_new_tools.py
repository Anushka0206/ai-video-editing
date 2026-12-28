"""The tools added from the second set of reference reels: new templates, diagram kinds, the speaker card and the end card. No paid call, no render."""
import json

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


def test_fourth_batch_templates_are_laid_out(rules):
    scenes = [one("ring_text", "they", "friend", "podcast"), one("floor_text", "honestly", "time", "lonely"), one("metal_text", "this", "day", "day"),
              one("outline_fill", "you", "today", "photos"), dict(template="speaker_title", first=find("today") + 1, last=len(TALK) - 1, emphasis=[dict(first=len(TALK) - 1, last=len(TALK) - 1)])]
    cut = sd.repair(sd.SceneCut.model_validate(dict(source="file", look="bold_creator", scenes=scenes, zooms=[], visuals=[])), TALK, KIT)
    p = sv.build(cut, TALK, make_faces((.36, .22, .64, .42)), make_shots(), rules, TALK[-1].end + .1, True)
    ring, floor, metal, fill, _ = p["scenes"]
    assert [s["type"] for s in p["scenes"]][:4] == ["ring_text", "floor_text", "metal_text", "outline_fill"]
    r = ring["hero"][0]["ring"]
    assert ring["matte"] and r["cy"] - r["r"] - r["px"] >= 40 and r["times"] >= 1
    assert floor["hero"][0]["lines"] and floor["band"][0] >= floor["hero"][0]["top"] + 200
    for s in (metal, fill):
        assert s["hero"][0]["top"] + s["hero"][0]["px"] * .86 <= s["band"][0] and s["band"][1] <= sv.SAFE_BOTTOM
    html = sv.write_project(p, __import__("pathlib").Path(__import__("tempfile").mkdtemp())).joinpath("index.html").read_text(encoding="utf-8")
    assert all(f"T.{n} =" in html for n in ("ring_text", "floor_text", "metal_text", "outline_fill"))


def test_fourth_batch_diagrams_need_their_content():
    w = lambda i, kind, **k: dict(word=i, kind=kind, **k)
    good = [w(1, "timer", value="8", title="seconds"), w(6, "calendar", value="14", title="2 weeks"), w(11, "slider", items=["Beginner", "Pro"], value="90"),
            w(16, "chat", title="Client", items=["Can you edit this?", "Yes, by Friday"]), w(21, "call", title="Client"), w(26, "people", value="3", title="of 10")]
    bad = [w(30, "timer", value="soon"), w(32, "calendar", value="45"), w(34, "slider", items=["only one"]), w(36, "chat", items=["one"]), w(38, "call"), w(40, "people", value="12")]
    got = graphic.choose(good + bad, TALK)
    assert [g["kind"] for g in got] == ["timer", "calendar", "slider", "chat", "call", "people"]


def test_fifth_batch_templates_and_diagrams(rules, tmp_path):
    scenes = [one("scribble_circle", "they", "friend", "podcast"), one("strike_replace", "honestly", "time", "lonely", "long"), one("extruded_word", "this", "day", "day"),
              one("liquid_stretch", "you", "today", "photos"), dict(template="speaker_title", first=find("today") + 1, last=len(TALK) - 1, emphasis=[dict(first=len(TALK) - 1, last=len(TALK) - 1)])]
    cut = sd.repair(sd.SceneCut.model_validate(dict(source="file", look="bold_creator", scenes=scenes, zooms=[], visuals=[])), TALK, KIT)
    p = sv.build(cut, TALK, make_faces((.36, .22, .64, .42)), make_shots(), rules, TALK[-1].end + .1, True)
    assert [s["type"] for s in p["scenes"]][:4] == ["scribble_circle", "strike_replace", "extruded_word", "liquid_stretch"]
    for s in p["scenes"][:4]:
        assert all(h["px"] > 40 for h in s["hero"]) and s["band"][0] >= s["hero"][0]["top"] + s["hero"][0]["px"] * .8 and s["band"][1] <= sv.SAFE_BOTTOM
    assert len(p["scenes"][1]["hero"]) == 2
    html = sv.write_project(p, tmp_path).joinpath("index.html").read_text(encoding="utf-8")
    assert all(f"T.{n} =" in html for n in ("scribble_circle", "strike_replace", "extruded_word", "liquid_stretch"))
    w = lambda i, kind, **k: dict(word=i, kind=kind, **k)
    good = [w(1, "nodes", title="Media", items=["TV", "Radio", "Phones"]), w(6, "hexes", items=["Losing prospects", "Losing momentum"]), w(11, "steps", value="1", title="Background", items=["White", "Grid"]),
            w(16, "prompt", title="Edit my reel"), w(21, "swatches", items=["black", "white", "red"]), w(26, "voice", title="Instant replies")]
    bad = [w(30, "nodes", items=["a", "b", "c"]), w(32, "hexes", items=["one"]), w(34, "steps", title="x", items=["a", "b"]), w(36, "prompt"), w(38, "swatches", items=["red"])]
    assert [g["kind"] for g in graphic.choose(good + bad, TALK)] == ["nodes", "hexes", "steps", "prompt", "swatches", "voice"]


def test_sixth_batch_shapes_and_worlds(rules, tmp_path):
    scenes = [one("phone_frame", "they", "friend", "podcast"), one("avatar_timeline", "honestly", "time", "lonely", "long"), one("chalkboard", "this", "day", "day"),
              one("split_screen", "you", "today", "photos"), dict(template="speaker_title", first=find("today") + 1, last=len(TALK) - 1, emphasis=[dict(first=len(TALK) - 1, last=len(TALK) - 1)])]
    cut = sd.repair(sd.SceneCut.model_validate(dict(source="file", look="bold_creator", scenes=scenes, zooms=[], visuals=[])), TALK, KIT)
    p = sv.build(cut, TALK, make_faces((.36, .22, .64, .42)), make_shots(), rules, TALK[-1].end + .1, True)
    phone, avatar, board, split, _ = p["scenes"]
    assert [s["type"] for s in p["scenes"]][:4] == ["phone_frame", "avatar_timeline", "chalkboard", "split_screen"]
    for s in (phone, avatar):
        assert isinstance(s["shrink"], dict) and s["band"][0] > s["cardbox"][3] and s["band"][1] <= sv.SAFE_BOTTOM
        assert sv.value(p["camera"]["card"], (s["start"] + s["end"]) / 2) == 1
    assert board["fullscreen"] and split["edge"] and split["band"][1] <= 960
    img, ground = np.full((1920, 1080, 3), 200, np.uint8), np.full((1920, 1080, 3), 10, np.uint8)
    for name, shape in sv.SHAPES.items():
        out, (x0, y0, x1, y1) = sv.carded(img, 1.0, dict(x=540.0, y=620.0), ground, shape), shape["box"]
        assert out[(y0 + y1) // 2, (x0 + x1) // 2].tolist() == [200] * 3, name
        assert out[max(0, y0 - 30), 540].tolist() == [10] * 3 or y0 == 0 or shape.get("soft"), name
    html = sv.write_project(p, tmp_path).joinpath("index.html").read_text(encoding="utf-8")
    assert all(f"T.{n} =" in html for n in ("phone_frame", "avatar_timeline", "split_screen", "chalkboard", "clipboard_note", "cinema_screen"))
    assert all(f's.swap === "{n}"' in html for n in ("pixel", "strips", "liquid"))


def test_seventh_batch_and_sound_effects(rules, tmp_path):
    from pipeline import scene_sfx
    scenes = [one("tape_label", "they", "friend", "podcast"), one("echo_stack", "honestly", "time", "lonely"), one("side_text", "this", "day", "single", "day"),
              one("playing_cards", "you", "today", "photos", "reviews", "timings"), dict(template="speaker_title", first=find("today") + 1, last=len(TALK) - 1, emphasis=[dict(first=len(TALK) - 1, last=len(TALK) - 1)])]
    scenes[2]["emphasis"] = [dict(first=find("single"), last=find("day"))]
    cut = sd.repair(sd.SceneCut.model_validate(dict(source="file", look="bold_creator", scenes=scenes, zooms=[], visuals=[])), TALK, KIT)
    p = sv.build(cut, TALK, make_faces((.36, .22, .64, .42)), make_shots(), rules, TALK[-1].end + .1, True)
    assert [s["type"] for s in p["scenes"]][:4] == ["tape_label", "echo_stack", "side_text", "playing_cards"]
    tape, echo, side, cards = p["scenes"][:4]
    assert tape["band"][0] > tape["hero"][0]["top"] and echo["matte"] and side["hero"][0]["left"] < 100 and len(cards["hero"]) == 3
    html = sv.write_project(p, tmp_path).joinpath("index.html").read_text(encoding="utf-8")
    assert all(f"T.{n} =" in html for n in ("tape_label", "echo_stack", "side_text", "sky_world", "playing_cards")) and "streak:" in html
    marks = scene_sfx.events(p)
    assert marks and all(0 < t < p["duration"] for t, _ in marks) and all(b[0] - a[0] >= scene_sfx.GAP for a, b in zip(marks, marks[1:]))
    assert {k for _, k in marks} <= {"whoosh", "hit", "pop", "riser"} and p["sfx_family"] in ("soft", "sharp", "minimal")
    assert all(scene_sfx.files(p["sfx_family"]).values())
    w = lambda i, kind, **k: dict(word=i, kind=kind, **k)
    got = graphic.choose([w(1, "fan", items=["Reels", "Ads", "Vlogs"]), w(8, "source", title="How to edit", value="YouTube"), w(15, "book", title="Atomic Habits", items=["James Clear"]), w(22, "fan", items=["a"]), w(26, "book")], TALK)
    assert [g["kind"] for g in got] == ["fan", "source", "book"]


def test_eighth_batch(rules, tmp_path):
    from pipeline import scene_sfx
    scenes = [one("callout", "they", "friend", "podcast"), one("depth_words", "honestly", "time", "lonely", "long"), one("ribbon_text", "this", "day", "day"),
              one("selection_box", "you", "today", "photos"), dict(template="outline_echo", first=find("today") + 1, last=len(TALK) - 1, emphasis=[dict(first=len(TALK) - 1, last=len(TALK) - 1)])]
    scenes[2]["emphasis"] = [dict(first=find("single"), last=find("day"))]
    cut = sd.repair(sd.SceneCut.model_validate(dict(source="file", look="bold_creator", scenes=scenes, zooms=[], visuals=[])), TALK, KIT)
    p = sv.build(cut, TALK, make_faces((.36, .22, .64, .42)), make_shots(), rules, TALK[-1].end + .1, True)
    assert [s["type"] for s in p["scenes"]] == ["callout", "depth_words", "ribbon_text", "selection_box", "outline_echo"]
    call = p["scenes"][0]["hero"][0]["call"]
    assert 0 < call["x3"] < 1080 and call["y2"] >= sv.SAFE_TOP
    assert p["scenes"][1]["matte"] and all(0 < h["x"] < 1080 for h in p["scenes"][1]["hero"])
    assert set(p["camera"]) >= {"tilt", "card", "clones", "spot"}
    html = sv.write_project(p, tmp_path).joinpath("index.html").read_text(encoding="utf-8")
    assert all(f"T.{n} =" in html for n in ("callout", "depth_words", "ribbon_text", "selection_box", "outline_echo")) and all(f's.swap === "{n}"' in html for n in ("tear", "morph"))
    w = lambda i, kind, **k: dict(word=i, kind=kind, **k)
    got = graphic.choose([w(1, "post", title="Anmol", items=["A certain insight about editing"], value="900 views"), w(8, "dashboard", items=["67% reach", "22s watch"]), w(15, "button", title="Book a call"), w(22, "post", title="x"), w(26, "button")], TALK)
    assert [g["kind"] for g in got] == ["post", "dashboard", "button"]
    img = np.full((192, 108, 3), 90, np.uint8)
    assert sv.styled(img, "duo", 0.0, dict(x=54.0, y=60.0), [0, 0, 0], [255, 255, 255]).shape == img.shape


def test_ninth_batch(rules, tmp_path):
    scenes = [one("cinema_strip", "they", "friend", "podcast"), one("freeze_frame", "honestly", "time", "lonely"), one("speaker_title", "this", "day", "day"),
              one("speaker_title", "you", "today", "photos"), dict(template="speaker_title", first=find("today") + 1, last=len(TALK) - 1, emphasis=[dict(first=len(TALK) - 1, last=len(TALK) - 1)])]
    cut = sd.repair(sd.SceneCut.model_validate(dict(source="file", look="bold_creator", scenes=scenes, zooms=[], visuals=[])), TALK, KIT)
    p = sv.build(cut, TALK, make_faces((.36, .22, .64, .42)), make_shots(), rules, TALK[-1].end + .1, True)
    strip, frozen = p["scenes"][:2]
    assert strip["type"] == "cinema_strip" and frozen["type"] == "freeze_frame" and frozen["freeze"] and strip["edge"]
    for s in (strip, frozen):
        assert s["band"][0] > s["cardbox"][3] and s["band"][1] <= sv.SAFE_BOTTOM
    img, ground = np.random.default_rng(2).integers(0, 255, (1920, 1080, 3), dtype=np.uint8), np.full((1920, 1080, 3), 10, np.uint8)
    out = sv.carded(img, 1.0, dict(x=540.0, y=620.0), ground, sv.SHAPES["cinema_strip"])
    assert out.shape == img.shape and out[100].std() < img[100].std()  # outside the strip the picture is soft
    html = sv.write_project(p, tmp_path).joinpath("index.html").read_text(encoding="utf-8")
    assert "T.freeze_frame =" in html and "T.cinema_strip =" in html and 's.swap === "peel"' in html and 'g.kind === "frames"' in html
    w = lambda i, kind, **k: dict(word=i, kind=kind, **k)
    got = graphic.choose([w(1, "folders", items=["Clients", "Reels"]), w(8, "frames", items=["10K views", "2K views", "50K views"]), w(15, "folders", items=["one"]), w(22, "frames", items=["a"])], TALK)
    assert [g["kind"] for g in got] == ["folders", "frames"]
    assert "first two seconds" in (sd.KIT / "guide.md").read_text(encoding="utf-8").lower()


def test_picture_diagrams_and_story_scene(rules, tmp_path, monkeypatch):
    from pipeline import broll
    pics = {}
    for name in ("acme", "globex", "night road"):
        p = tmp_path / f"{name.replace(' ', '-')}.png"
        cv2.imencode(".png", np.full((60, 90, 3), 120, np.uint8))[1].tofile(str(p))
        pics[name] = p
    monkeypatch.setattr(broll, "find", lambda subject, fetch=None, query="", kind="name": (pics.get(subject.lower()), "", None))
    scenes = [one("speaker_title", "they", "friend", "podcast"), one("story_scene", "honestly", "time", "lonely"), one("speaker_title", "this", "day", "day"),
              one("speaker_title", "you", "today", "photos"), dict(template="speaker_title", first=find("today") + 1, last=len(TALK) - 1, emphasis=[dict(first=len(TALK) - 1, last=len(TALK) - 1)])]
    graphics = [dict(word=find("this"), kind="logos", items=["Acme", "Globex", "Missing"]), dict(word=find("you"), kind="faces", items=["Missing", "Acme", "Globex"])]
    cut = sd.SceneCut.model_validate(dict(source="file", look="bold_creator", scenes=scenes, zooms=[], visuals=[], graphics=graphics, brolls=[dict(word=find("lonely"), subject="Night road", kind="photo")]))
    cut = sd.repair(cut, TALK, KIT)
    assert cut.scenes[1].template == "story_scene" and len(cut.brolls) == 1
    p = sv.build(cut, TALK, make_faces((.36, .22, .64, .42)), make_shots(), rules, TALK[-1].end + .1, True)
    story, with_logos = p["scenes"][1], [s for s in p["scenes"] if "graphic" in s]
    assert story["type"] == "story_scene" and story["fullscreen"] and story["photo"].endswith("night-road.png")
    assert len(with_logos) == 1 and with_logos[0]["graphic"]["items"] == ["Acme", "Globex"] and len(with_logos[0]["graphic"]["pics"]) == 2
    assert any("too few pictures" in w for w in p["warnings"])
    project = sv.write_project(p, tmp_path / "run")
    html = project.joinpath("index.html").read_text(encoding="utf-8")
    assert "T.story_scene =" in html and len(list((project / "assets" / "broll").glob("*_graphic*.png"))) == 2 and len(list((project / "assets" / "broll").glob("*_photo0.png"))) == 1


def test_the_speaker_keeps_most_of_the_video():
    names = ["speaker_title", "chalkboard", "speaker_title", "sky_world", "fullscreen_text"]
    cuts = [("they", "friend", "podcast"), ("honestly", "time", "lonely"), ("this", "day", "day"), ("you", "today", "photos")]
    scenes = [one(n, *c) for n, c in zip(names, cuts)] + [dict(template=names[4], first=find("today") + 1, last=len(TALK) - 1, emphasis=[dict(first=len(TALK) - 1, last=len(TALK) - 1)])]
    cut = sd.repair(sd.SceneCut.model_validate(dict(source="file", look="bold_creator", scenes=scenes, zooms=[], visuals=[])), TALK, KIT)
    total = TALK[-1].end - TALK[0].start
    hidden = sum(sd.seconds(s, TALK) for s in cut.scenes if KIT[s.template]["fullscreen"])
    assert hidden <= sd.SPEAKER_HIDDEN * total and any("hidden for too much" in w for w in cut.warnings)
    assert any(KIT[s.template]["fullscreen"] for s in cut.scenes)  # not every full-screen scene is taken away


def test_a_close_up_makes_room_for_a_diagram(rules, tmp_path):
    scenes = [one("speaker_title", "they", "friend", "podcast"), one("speaker_title", "honestly", "time", "lonely"), one("speaker_title", "this", "day", "day"),
              one("speaker_title", "you", "today", "photos"), dict(template="speaker_title", first=find("today") + 1, last=len(TALK) - 1, emphasis=[dict(first=len(TALK) - 1, last=len(TALK) - 1)])]
    cut = sd.SceneCut.model_validate(dict(source="file", look="bold_creator", scenes=scenes, zooms=[], visuals=[], graphics=[dict(word=find("honestly"), kind="tags", items=["honest", "lonely", "long"])]))
    p = sv.build(sd.repair(cut, TALK, KIT), TALK, make_faces((.2, .1, .8, .62)), make_shots(), rules, TALK[-1].end + .1, True)  # a face that fills the frame
    s = next(s for s in p["scenes"] if "graphic" in s)
    assert s["roomy"] and s["shrink"] == sv.ROOM and s["graphic"]["y"] > sv.ROOM["box"][3] and s["band"][0] >= s["graphic"]["y"] + s["graphic"]["h"]
    assert sv.value(p["camera"]["card"], (s["start"] + s["end"]) / 2) == 1 and not any("no room" in w for w in p["warnings"])
    assert "s.roomy" in sv.write_project(p, tmp_path).joinpath("index.html").read_text(encoding="utf-8")


def test_second_pass_asks_for_the_style_tools():
    scenes = [one("speaker_title", "they", "friend", "podcast"), one("speaker_title", "honestly", "time", "lonely"), one("speaker_title", "this", "day", "day"),
              one("speaker_title", "you", "today", "photos"), dict(template="speaker_title", first=find("today") + 1, last=len(TALK) - 1, emphasis=[dict(first=len(TALK) - 1, last=len(TALK) - 1)])]
    cut = sd.SceneCut.model_validate(dict(source="ai", look="red_agency", scenes=scenes, zooms=[], visuals=[]))
    asked = []

    def call(user, cfg, system=None):
        asked.append(json.loads(user))
        return json.dumps(dict(graphics=[], scenes=[dict(number=1, template="arc_text", emphasis=[dict(first=find("lonely"), last=find("lonely"), style="big")])]))
    out = sd.enrich(cut, TALK, KIT, dict(check_photos=False), call)
    assert "arc_text" in asked[0]["style_tools"]["templates"] and any("style's own tools" in m for m in asked[0]["missing"])
    assert out.scenes[1].template == "arc_text"


def test_tenth_batch_templates(rules, tmp_path):
    scenes = [one("tiny_speaker_big_word", "they", "friend", "podcast"), one("face_collage", "honestly", "time", "lonely"), one("dashed_outline", "this", "day", "day"),
              one("card_orbit", "you", "today", "photos", "reviews", "timings"), dict(template="pixel_block_text", first=find("today") + 1, last=len(TALK) - 1, emphasis=[dict(first=len(TALK) - 1, last=len(TALK) - 1)])]
    cut = sd.SceneCut.model_validate(dict(source="file", look="bold_creator", scenes=scenes, zooms=[], visuals=[]))  # not repaired: all five are big effects
    p = sv.build(cut, TALK, make_faces((.36, .22, .64, .42)), make_shots(), rules, TALK[-1].end + .1, True)
    tiny, collage, dash, orbit, pixel = p["scenes"]
    assert [s["type"] for s in p["scenes"]] == ["tiny_speaker_big_word", "face_collage", "dashed_outline", "card_orbit", "pixel_block_text"]
    assert tiny["matte"] and tiny["band"][0] > tiny["hero"][0]["top"] + tiny["hero"][0]["px"] * .8 and .3 < tiny["tiny"] <= .6
    assert collage["collage"] and collage["groups"] and collage["band"][0] >= 1180
    assert dash["outline"] == "dash" and sv.value(p["camera"]["outline"], (dash["start"] + dash["end"]) / 2) == 1
    assert orbit["fullscreen"] and len(orbit["hero"]) == 3
    assert pixel["hero"][0]["px"] * len(pixel["hero"][0]["text"]) <= 940
    shown = {w["i"] for s in p["scenes"] for g in s["groups"] for l in g["lines"] for w in l["words"]} | {w["i"] for s in p["scenes"] for h in s.get("hero", []) for w in h["words"]}
    assert shown == set(range(len(TALK)))
    project = sv.write_project(p, tmp_path)
    html = project.joinpath("index.html").read_text(encoding="utf-8")
    assert all(f"T.{s['type']} =" in html for s in p["scenes"]) and (project / "assets" / "fonts" / "PressStart2P.ttf").exists()
    assert all(s["type"] in sd.EXTRA and s["type"] in sd.ENRICH for s in p["scenes"])


def test_one_word_style_shows_one_word_at_a_time(rules):
    brand = dict(one_word=True, sans="InterTight.ttf", serif="InstrumentSerif-Italic.ttf", hindi="Mukta-ExtraBold.ttf", display="InterTight.ttf")
    cut = sd.SceneCut.model_validate(dict(source="file", look="minimal_focus", scenes=[dict(template=sd.SPEAKER, first=0, last=len(TALK) - 1)], zooms=[], visuals=[]))
    p = sv.build(cut, TALK, make_faces((.36, .22, .64, .42)), make_shots(), rules, TALK[-1].end + .1, True)
    assert all(len([w for l in g["lines"] for w in l["words"]]) == 1 for g in p["scenes"][0]["groups"])
    assert len(p["scenes"][0]["groups"]) == len(TALK) and brand["one_word"]


def test_dashes_leave_gaps_and_the_collage_keeps_colour_only_in_the_pieces():
    from pipeline import scene_matte as sm
    img = np.full((192, 108, 3), 40, np.uint8)
    alpha = np.zeros((192, 108), np.float32)
    alpha[40:192, 30:78] = 1
    solid = sm.outline(img, alpha, [255, 255, 255], 1.0, 5, gap=3)
    dashed = sm.outline(img, alpha, [255, 255, 255], 1.0, 5, gap=3, march=0)
    assert 0 < int((dashed[..., 0] > 200).sum()) < int((solid[..., 0] > 200).sum())
    assert not np.array_equal(dashed, sm.outline(img, alpha, [255, 255, 255], 1.0, 5, gap=3, march=9))  # the dashes walk
    frame = np.full((1920, 1080, 3), (30, 90, 200), np.uint8)
    out = sm.collage(frame, (380, 420, 700, 840), 1.0)
    assert len(set(out[1800, 100].tolist())) == 1  # grey away from the pieces
    assert int((np.abs(out.astype(int) - [30, 90, 200]).sum(2) < 12).sum()) > 20000  # colour in the pieces


def test_cuts_move_only_into_a_silence_and_beats_are_found():
    from pipeline import beats
    assert sv.beat_near([2.05], 2.0, 1.95, 2.10) == 2.05
    assert sv.beat_near([2.12], 2.0, 1.95, 2.10) is None  # would cut into the next word
    assert sv.beat_near([2.4], 2.0, 1.5, 2.6) is None  # too far
    clicks = np.zeros(beats.RATE * 12, np.float32)
    for k in range(24):  # 120 beats a minute
        clicks[int(k * .5 * beats.RATE):int(k * .5 * beats.RATE) + 300] = 1
    found = beats.pulse(clicks)
    assert abs(float(np.median(np.diff(found))) - .5) < .01
    assert max(abs(t - round(t * 2) / 2) for t in found) < .08


def test_every_style_holds_the_same_standard():
    from pipeline import looks
    for name, look in ((n, looks.get(n)) for n in ("bold", "cool", "creator", "ferocious")):
        assert len(look["prefer"]["templates"]) >= 8 and len(look["prefer"]["graphics"]) >= 6, name
    scenes = [one("speaker_title", "they", "friend", "podcast"), one("speaker_title", "honestly", "time", "lonely"), one("speaker_title", "this", "day", "day"),
              one("speaker_title", "you", "today", "photos"), dict(template="speaker_title", first=find("today") + 1, last=len(TALK) - 1, emphasis=[dict(first=len(TALK) - 1, last=len(TALK) - 1)])]
    for name in ("calm_explainer", "red_agency"):  # the calmest and the loudest: the same steady camera, and no transition twice before its others
        cut = sd.SceneCut.model_validate(dict(source="file", look=name, scenes=scenes, zooms=[dict(word=find("friend"), move="punch"), dict(word=find("podcast"), move="punch")], visuals=[]))
        cut = sd.repair(cut, TALK, KIT)
        p = sv.build(cut, TALK, make_faces((.36, .22, .64, .42)), make_shots(), __import__("pipeline.schema", fromlist=["x"]).read_json(sv.ROOT / "config" / "rules.json"), TALK[-1].end + .1, True)
        swaps = [s["swap"] for s in p["scenes"] if s.get("swap")]
        assert all(x != y for x, y in zip(swaps, swaps[1:])) and len(set(swaps)) >= min(len(swaps), 3) and not set(swaps) & set(sv.SHAKY), (name, swaps)
        assert max(v for _, v in p["camera"]["zoom"]) <= 1.2, name
