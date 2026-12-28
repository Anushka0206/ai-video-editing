import pytest

from pipeline import looks, scene_director as sd
from pipeline.schema import Word


@pytest.fixture(autouse=True)
def retired_styles(monkeypatch, tmp_path_factory):  # these tests are about the four earlier sheets, still readable by name
    four = tmp_path_factory.mktemp("four")
    for n in ("bold", "cool", "creator", "ferocious"):
        (four / f"{n}.json").write_bytes((looks.OLD / f"{n}.json").read_bytes())
    monkeypatch.setattr(looks, "FOLDER", four)


def test_every_style_survives_repair():
    words = [Word(text=f"word{i}", start=i * .4, end=i * .4 + .3, confidence=1.0) for i in range(20)]
    kit = sd.templates(True)
    assert len(looks.every()) >= 1
    for name in looks.every():
        cut = sd.SceneCut(look=name, scenes=[sd.Scene(template=sd.SPEAKER, first=0, last=19)], zooms=[])
        assert sd.repair(cut, words, looks.kit(kit, name)).look == name


def test_outputs_keep_changing_style(tmp_path, monkeypatch):
    monkeypatch.setattr(looks, "HISTORY", tmp_path / "looks.json")
    assert 1 <= len(looks.every()) <= 10  # the owner wants few styles, each close to its reference reels
    if len(looks.every()) < 4:  # one style is being mastered: it is the one every video gets
        assert looks.choose([], "same.mp4")[0] in looks.every()
        return
    got = []
    for _ in range(3):  # the last two styles are never taken again
        got.append(looks.choose([], "same.mp4")[0])
        looks.remember("same.mp4", got[-1])
    assert len(set(got)) == len(got)


def test_every_style_points_at_real_things():
    from pipeline import scene_theme, scene_video
    kit, themes = sd.templates(True), scene_theme.themes()
    for name, look in looks.every().items():
        assert set(look["themes"]) <= set(themes), name
        assert set(look["swap"]) <= set(scene_video.SWAP), name
        assert set(look["cover"]) <= set(scene_video.COVER) and set(look["reveal"]) <= set(scene_video.REVEAL), name
        assert look["brand"].get("grade", "natural") in scene_video.GRADES, name
        assert len(looks.kit(kit, name)) >= 10 and set(looks.BASE) <= set(looks.kit(kit, name)), name


def test_every_style_reaches_for_tools_that_exist_and_looks_like_itself():
    from pipeline import graphic
    kit, all_ = sd.templates(True), looks.every()
    assert 1 <= len(all_) <= 10
    seen = {}
    for name, look in all_.items():
        pre = look["prefer"]
        assert len(pre["templates"]) >= 5 and set(pre["templates"]) <= set(kit), name
        assert not set(pre["templates"]) & set(look.get("avoid", [])), name
        assert pre["graphics"] and set(pre["graphics"]) <= set(graphic.KINDS), name
        assert look.get("sfx") in ("soft", "sharp", "minimal"), name
        b = look.get("brand", {})
        face = (tuple(look["themes"]), b.get("cap"), b.get("bg"), b.get("fx"), b.get("grade"))
        assert face not in seen, f"{name} looks the same as {seen.get(face)}"
        seen[face] = name
    lists = [tuple(sorted(l["prefer"]["templates"])) for l in all_.values()]
    assert len(set(lists)) == len(lists)  # no two styles reach for the same set of tools


def test_director_is_told_what_the_style_reaches_for():
    words = [Word(text=f"word{i}", start=i * .4, end=i * .4 + .3, confidence=1.0) for i in range(20)]
    from conftest import make_shots
    said = sd.request(words, make_shots(), sd.templates(True), look=looks.get("red_agency"))
    assert '"prefer"' in said and "arc_text" in said and "How to choose a tool" in (sd.KIT / "guide.md").read_text(encoding="utf-8")


def test_every_style_is_a_sheet_learned_from_matching_reference_reels():
    """Each style comes from a group of reference reels that are edited alike, and uses only the tools seen in them."""
    from pipeline.schema import ROOT, read_json
    groups = read_json(ROOT / "scene_kit" / "reference" / "style_groups.json")["groups"]
    kit = sd.templates(True)
    for name, look in looks.every().items():
        group = groups[name]
        assert (look.get("owner_picked") or group["mean_match"] > (.4 if look.get("loose") else .5)) and len(group["videos"]) >= 3, name  # the owner's rule: more than half alike; a "loose" style was asked for by the owner although its reels match less
        assert look["learned_from"]["videos"] == [v["video"] for v in group["videos"]], name
        assert set(look["when"]) == set(look["only"]) <= set(kit), name  # every tool says when the reels use it
        assert set(looks.kit(kit, name)) == set(look["only"]) | set(looks.BASE), name
        assert not look["brand"].get("fx"), name  # no frame or recording marks over the whole video
        pace = look["pace"]
        assert 0 < pace["hidden"] <= .6 and pace["designed_per_30s"] <= (12 if look.get("fill") else 8) and pace["scene_seconds"][0] < pace["scene_seconds"][1], name
    for gone in ("cover_story", "couch_wall"):  # never seen in any of these reels (a chalkboard is in one of the creator reels, a glowing word in one of the cool reels)
        assert not any(gone in looks.kit(kit, n) for n in looks.every())


def test_older_styles_still_open_by_name_but_are_not_offered():
    assert "bold_creator" not in looks.every() and looks.get("bold_creator")["name"] == "bold_creator"
    assert looks.get("no_such_style") == {} and looks.get("") == {}


def test_a_reference_style_keeps_its_look_and_its_effects_limit(tmp_path):
    from pipeline import scene_video as sv
    from conftest import make_faces, make_shots
    words = [Word(text=f"word{i}", start=i * .4, end=i * .4 + .3, confidence=1.0) for i in range(40)]
    rules = __import__("pipeline.schema", fromlist=["x"]).read_json(sv.ROOT / "config" / "rules.json")
    scenes = [sd.Scene(template=sd.SPEAKER, first=k * 8, last=k * 8 + 7, emphasis=[sd.Emphasis(first=k * 8 + 3, last=k * 8 + 3)]) for k in range(5)]
    cut = sd.SceneCut(look="calm_explainer", source="file", scenes=scenes, zooms=[], design=dict(cap="pop", bg="rays", theme="rose"))
    p = sv.build(sd.repair(cut, words, looks.kit(sd.templates(True), "calm_explainer")), words, make_faces((.36, .22, .64, .42)), make_shots(), rules, 16.1, True)
    assert p["brand"]["cap"] == "twoweight" and not p["brand"].get("fx") and p["brand"].get("bg") != "rays"  # the director does not redesign a reference style
    swaps = [s["swap"] for s in p["scenes"] if s.get("swap")]
    assert swaps and set(swaps) <= set(looks.get("calm_explainer")["swap"]) and all(a != b for a, b in zip(swaps, swaps[1:]))
    assert sd.big_effects("calm_explainer") > 20  # effects are not counted: the context decides, and each comes once
    for name, look in looks.every().items():  # every sheet has both: effects and motion graphics
        assert len(look["only"]) >= 8 and len(look["prefer"]["graphics"]) >= 6 and look["pace"]["graphics_per_30s"] >= 2, name


def test_bold_is_the_one_style_and_never_shrinks_the_speaker():
    from pipeline import scene_video as sv
    from pipeline.schema import ROOT, read_json
    from conftest import make_faces, make_shots
    bold = looks.every()["bold"]
    review = read_json(ROOT / "scene_kit" / "reference" / "tool_review.json")
    assert set(review["used"]) == set(bold["only"]) and set(review["used"]) | set(review["always"]) | set(review["left_out"]) == set(sd.templates(True))  # every tool was looked at
    assert bold["themes"] == ["acid"] and bold["brand"]["cap"] == "twoweight"  # the same look on every video
    assert len(bold["learned_from"]["videos"]) == 18 and all(v.startswith("A") for v in bold["learned_from"]["videos"])  # all the unwork reels
    words = [Word(text=f"word{i}", start=i * .4, end=i * .4 + .3, confidence=1.0) for i in range(40)]
    rules = read_json(sv.ROOT / "config" / "rules.json")
    scenes = [sd.Scene(template=sd.SPEAKER, first=k * 8, last=k * 8 + 7, emphasis=[sd.Emphasis(first=k * 8 + 3, last=k * 8 + 3)]) for k in range(5)]
    cut = sd.SceneCut(look="bold", source="file", scenes=scenes, zooms=[], graphics=[sd.Graphic(word=10, kind="tags", items=["one", "two", "three"])])
    p = sv.build(sd.repair(cut, words, looks.kit(sd.templates(True), "bold")), words, make_faces((.2, .1, .8, .5)), make_shots(), rules, 16.1, True)  # a close-up
    s = next(s for s in p["scenes"] if "graphic" in s)
    assert "shrink" not in s and not s.get("roomy") and s["graphic"]["y"] > p["faces"][0]["chin"] and s["band"][0] >= s["graphic"]["y"] + s["graphic"]["h"]


def test_in_bold_a_count_gets_its_giant_number_and_an_icon_does_not_fill_the_screen():
    texts = ("there is a man called rocky . he could not win the match . but he was standing still at the 15th round . "
             "and that hurt me in business a lot . so I keep going every single day now").replace(" .", "").split()
    words = [Word(text=x, start=i * .4, end=i * .4 + .3, confidence=1.0) for i, x in enumerate(texts)]
    f = texts.index
    cuts = [(0, f("rocky")), (f("he"), f("match")), (f("but"), f("round")), (f("and"), f("lot")), (f("so"), len(texts) - 1)]
    scenes = [sd.Scene(template=sd.SPEAKER, first=a, last=b, emphasis=[sd.Emphasis(first=b, last=b)]) for a, b in cuts]
    scenes[3].template = "visual_scene"
    cut = sd.SceneCut(look="bold", source="ai", scenes=scenes, zooms=[], graphics=[sd.Graphic(word=f("15th"), kind="timer", value="15")], visuals=[sd.Visual(word=f("business"), icon="tabler:briefcase")])
    out = sd.enrich(cut, words, looks.kit(sd.templates(True), "bold"), dict(check_photos=False), lambda *a, **k: "{}")
    assert out.scenes[2].template == "chapter_number" and not any(cuts[2][0] <= g.word <= cuts[2][1] for g in out.graphics)
    assert out.scenes[3].template == sd.SPEAKER and any("icon alone" in w for w in out.warnings)


def test_ferocious_is_the_barsol_style_in_red_with_its_own_tools():
    from pipeline import scene_video as sv
    from pipeline.schema import ROOT, read_json
    from conftest import make_faces, make_shots
    fer, bold = looks.every()["ferocious"], looks.every()["bold"]
    review = read_json(ROOT / "scene_kit" / "reference" / "tool_review_ferocious.json")
    assert set(review["used"]) == set(fer["only"]) and set(review["used"]) | set(review["always"]) | set(review["left_out"]) == set(sd.templates(True))
    assert fer["themes"] == ["crimson"] and fer["brand"]["cap"] == "ferocious" and all(v.startswith("B") for v in fer["learned_from"]["videos"])
    assert len(set(fer["only"]) ^ set(bold["only"])) >= 20  # the two styles reach for different tools
    words = [Word(text=f"word{i}", start=i * .4, end=i * .4 + .3, confidence=1.0) for i in range(24)]
    rules = read_json(sv.ROOT / "config" / "rules.json")
    scenes = [sd.Scene(template="giant_word" if k == 1 else sd.SPEAKER, first=k * 8, last=k * 8 + 7, emphasis=[sd.Emphasis(first=k * 8 + 3, last=k * 8 + 3)]) for k in range(3)]
    for name, grey in (("ferocious", False), ("bold", False), ("", True)):  # both reference styles keep the picture in colour behind the word, as their reels do; the older styles keep the black and white moment
        cut = sd.SceneCut(look=name, source="file", scenes=[s.model_copy(deep=True) for s in scenes], zooms=[])
        p = sv.build(cut, words, make_faces((.36, .22, .64, .42)), make_shots(), rules, 9.7, True)
        assert bool(p["scenes"][1].get("mono")) is grey, name
    assert looks.choose([], "a.mp4")[0] in looks.every()  # with two styles neither is blocked: what is said decides


def test_a_low_close_face_still_gets_its_diagrams_and_pictures_in_both_styles():
    """The owner's video: the face is large and sits low. Every diagram the director asks for must be shown, above the head, with the words under the chin."""
    from pipeline import scene_video as sv
    from pipeline.schema import read_json
    from conftest import make_faces, make_shots
    words = [Word(text=f"word{i}", start=i * .4, end=i * .4 + .3, confidence=1.0) for i in range(40)]
    rules = read_json(sv.ROOT / "config" / "rules.json")
    scenes = [sd.Scene(template=sd.SPEAKER, first=k * 8, last=k * 8 + 7, emphasis=[sd.Emphasis(first=k * 8 + 3, last=k * 8 + 3)]) for k in range(5)]
    graphics = [sd.Graphic(word=10, kind="tags", items=["one", "two", "three"]), sd.Graphic(word=18, kind="versus", items=["old", "new"]), sd.Graphic(word=34, kind="checklist", items=["a", "b"])]
    face = (.23, .41, .6, .62)  # as measured in that video
    for name in ("bold", "ferocious"):
        cut = sd.SceneCut(look=name, source="file", scenes=[s.model_copy(deep=True) for s in scenes], zooms=[], graphics=graphics)
        p = sv.build(cut, words, make_faces(face), make_shots(), rules, 16.1, True)
        shown = [s for s in p["scenes"] if s.get("graphic")]
        assert len(shown) == 3 and not any("no room" in w for w in p["warnings"]), (name, p["warnings"])
        head = p["faces"][0]
        assert round(head["k"], 2) == 1.0  # the picture is not cropped in: the room above the head stays
        for s in shown:
            g = s["graphic"]
            assert g["y"] + g["h"] <= head["top"] and s["band"][0] >= head["chin"] - 60 and "shrink" not in s, (name, g, s["band"])
    old = sv.build(sd.SceneCut(look="", source="file", scenes=[s.model_copy(deep=True) for s in scenes], zooms=[], graphics=graphics), words, make_faces(face), make_shots(), rules, 16.1, True)
    assert round(old["faces"][0]["k"], 2) > 1.0  # the styles from before keep their own framing


def test_tools_built_from_the_deep_study_of_the_reels(tmp_path):
    from pipeline import scene_video as sv
    from pipeline.schema import read_json
    from conftest import make_faces, make_shots
    texts = "nobody really cares about your logo here are 3 things that matter and it goes round and round again".split()
    words = [Word(text=x, start=i * .4, end=i * .4 + .3, confidence=1.0) for i, x in enumerate(texts)]
    f = texts.index
    span = lambda a, b: sd.Emphasis(first=f(a), last=f(b))
    scenes = [sd.Scene(template="type_stack", first=0, last=f("logo"), emphasis=[span("nobody", "nobody"), span("cares", "cares"), span("logo", "logo")]),
              sd.Scene(template="chapter_number", first=f("here"), last=f("matter"), emphasis=[span("things", "things")]),
              sd.Scene(template="ring_text", first=f("and"), last=len(texts) - 1, emphasis=[span("round", "round")])]
    rules = read_json(sv.ROOT / "config" / "rules.json")
    p = sv.build(sd.SceneCut(look="ferocious", source="file", scenes=scenes, zooms=[]), words, make_faces((.36, .22, .64, .42)), make_shots(), rules, len(texts) * .4 + .2, True)
    stack, count, ring = p["scenes"]
    assert stack["type"] == "type_stack" and [h["kind"] for h in stack["hero"]] == ["thin", "heavy", "script"] and stack["stack"]["side"] in ("left", "right", "centre")
    assert all(a["y"] < b["y"] for a, b in zip(stack["hero"], stack["hero"][1:]))  # the lines stand under each other
    assert count["hero"][0]["text"] == "3" and count["hero"][0]["label"] == "things"  # the number never stands without its word
    assert ring["hero"][0]["ring"]["tilt"] and ring["hero"][0]["ring"]["r"] >= 480  # round the body, not the head
    html = sv.write_project(p, tmp_path).joinpath("index.html").read_text(encoding="utf-8")
    assert all(x in html for x in ("T.type_stack =", "chlabel", "ringtilt", "glead", "stcard"))
    bold = sv.build(sd.SceneCut(look="bold", source="file", scenes=[sd.Scene(template=sd.SPEAKER, first=0, last=len(texts) - 1, emphasis=[span("logo", "logo")])], zooms=[]), words, make_faces((.36, .22, .64, .42)), make_shots(), rules, len(texts) * .4 + .2, True)
    assert max(l["px"] for g in bold["scenes"][0]["groups"] for l in g["lines"]) <= 118  # the key phrase is about 1.6 times the small words


def test_a_wall_of_photos_needs_three_pictures_and_shows_them(tmp_path, monkeypatch):
    from pipeline import scene_video as sv, broll
    from pipeline.schema import read_json
    from conftest import make_faces, make_shots
    import cv2, numpy as np
    pics = []
    for k in range(4):
        p = tmp_path / f"p{k}.jpg"; cv2.imwrite(str(p), np.full((60, 80, 3), 40 * k, np.uint8)); pics.append(p)
    words = [Word(text=f"word{i}", start=i * .4, end=i * .4 + .3, confidence=1.0) for i in range(24)]
    rules = read_json(sv.ROOT / "config" / "rules.json")
    scenes = [sd.Scene(template=sd.SPEAKER, first=0, last=11, emphasis=[sd.Emphasis(first=3, last=3)]), sd.Scene(template="photo_wall", first=12, last=23, emphasis=[sd.Emphasis(first=15, last=15)])]
    for count, shown in ((4, True), (2, False)):
        names = {f"thing {k}": pics[k] for k in range(count)}
        monkeypatch.setattr(broll, "find", lambda subject, fetch=None, query="", kind="name": (names.get(subject), "", None))
        cut = sd.SceneCut(look="ferocious", source="file", scenes=[s.model_copy(deep=True) for s in scenes], zooms=[], brolls=[sd.Broll(word=2 + k, subject=f"thing {k}") for k in range(count)])
        p = sv.build(cut, words, make_faces((.36, .22, .64, .42)), make_shots(), rules, 9.7, True)
        last = p["scenes"][1]
        assert (last["type"] == "photo_wall" and len(last["wall"]) == 4) if shown else (last["type"] == sd.SPEAKER and any("fewer than 3" in w for w in p["warnings"]))
        if shown:
            html = sv.write_project(p, tmp_path / "out").joinpath("index.html").read_text(encoding="utf-8")
            assert "T.photo_wall =" in html and "_wall3" in html and (tmp_path / "out").rglob("*_wall0.jpg")
    assert all("photo_wall" in looks.every()[n]["only"] for n in ("bold", "ferocious"))


def test_without_the_ai_a_reference_style_still_shows_something_on_every_part_of_the_talk():
    """The owner's video was made while the AI key's limit was used up: it came out as plain text. That must not happen again."""
    texts = ("I'm building something I wish existed years ago. See, I'm a business owner and all I've seen in the market for 80 or 90 % of the times are softwares or CRMs "
             "that offer you features. But those are not something that solve your problems end to end. That's why I decided let's build something that observes your problems, "
             "offers you features that solves it. And that's where the concept of Aiden comes from.").split()
    words = [Word(text=w, start=i * .34, end=i * .34 + .3, confidence=1.0) for i, w in enumerate(texts)]

    def refused(*a, **k):
        raise RuntimeError("HTTP 403 for openrouter / x: Key limit exceeded (total limit).")

    for name in ("bold", "ferocious"):
        cut = sd.decide(words, __import__("conftest").make_shots(), dict(read_first=True, icons=True), call=refused, look=name)
        assert cut.source == "rules" and cut.warnings[0].startswith("AI not used (HTTP 403") and "Key limit" in cut.warnings[0]
        seen = lambda s: s.template != sd.SPEAKER or any(s.first <= x.word <= s.last for x in [*cut.graphics, *cut.brolls, *(cut.visuals or [])])
        assert sum(seen(s) for s in cut.scenes) >= len(cut.scenes) - 1, [(s.template, s.first) for s in cut.scenes if not seen(s)]
        assert cut.graphics and cut.brolls and sum(s.template != sd.SPEAKER for s in cut.scenes) >= 2  # diagrams and photos carry the other parts
        assert {s.template for s in cut.scenes} <= set(looks.kit(sd.templates(True), name))
        assert not any(w.lower() in ("existed", "ago", "only", "let's") for g in cut.graphics for item in g.items for w in item.split())


def test_the_reason_the_ai_refused_is_shown_without_links_or_keys():
    from pipeline import scene_rules
    said = scene_rules.reason("HTTP 403 for openrouter / m: Key limit exceeded. $5.00 of $5.00 used Manage it using https://openrouter.ai/keys/abc sk-or-v1-abcdefgh123456")
    assert said == "HTTP 403 for openrouter / m: Key limit exceeded. $5.00 of $5.00 used"


def test_creator_has_its_figure_and_framed_photo_tools_and_changes_the_page_colour(tmp_path, monkeypatch):
    from pipeline import scene_video as sv, broll
    from pipeline.schema import read_json
    from conftest import make_faces, make_shots
    import cv2, numpy as np
    pic = tmp_path / "p.jpg"; cv2.imwrite(str(pic), np.full((60, 80, 3), 90, np.uint8))
    monkeypatch.setattr(broll, "find", lambda subject, fetch=None, query="", kind="name": (pic, "", None))
    texts = "the market is at 230 percent now and i go to the office at six every single day".split()
    words = [Word(text=w, start=i * .4, end=i * .4 + .3, confidence=1.0) for i, w in enumerate(texts)]
    rules = read_json(sv.ROOT / "config" / "rules.json")
    cut = sd.SceneCut(look="creator", source="file", zooms=[], brolls=[sd.Broll(word=12, subject="office", kind="photo")], scenes=[
        sd.Scene(template="number_flip", first=0, last=6, emphasis=[sd.Emphasis(first=4, last=4)]),
        sd.Scene(template="taped_photo", first=7, last=len(texts) - 1, emphasis=[sd.Emphasis(first=12, last=12)])])
    p = sv.build(cut, words, make_faces((.36, .22, .64, .42)), make_shots(), rules, len(texts) * .4 + .3, True)
    figure, photo = p["scenes"]
    assert figure["type"] == "number_flip" and figure["hero"][0]["text"] == "230" and figure["hero"][0]["label"] == "percent"
    assert photo["type"] == "taped_photo" and photo["photo"] and photo["label"] == "Office"
    html = sv.write_project(p, tmp_path / "out").joinpath("index.html").read_text(encoding="utf-8")
    assert "T.number_flip =" in html and "T.taped_photo =" in html and p["brand"]["pages"][0] != p["brand"]["pages"][1]
    look = looks.every()["creator"]
    assert look["brand"]["cap"] == "creator" and look["themes"] == ["tangerine"] and {"number_flip", "taped_photo", "photo_wall"} <= set(look["only"])
    assert not {"number_flip", "taped_photo"} & (set(looks.every()["bold"]["only"]) | set(looks.every()["ferocious"]["only"]))


def test_cool_counts_its_points_on_step_dots_and_puts_a_diagram_on_the_split_panel(tmp_path):
    """The reels of this style (josephswork and the ones the owner put with them) track their numbered points on a row of dots and explain a rule on a white panel."""
    from pipeline import graphic, scene_video as sv
    from pipeline.schema import read_json
    from conftest import make_faces, make_shots
    look = looks.every()["cool"]
    assert look["brand"]["cap"] == "cool" and look["themes"] == ["azure"] and look["hero"] == "serif" and look["brand"]["tint"] == "cool"
    assert {"split_screen", "neon_word", "script_accent"} <= set(look["only"]) and "chapter_number" not in look["only"] and look["prefer"]["graphics"][0] == "stepper"
    assert set(look["prefer"]["graphics"]) <= set(graphic.KINDS)
    texts = ("these three mistakes make your edits look cheap here is what to do number one stop oversizing everything make every element smaller "
             "number two stop overusing effects less is more and number three use more dull colors so change these three things today").split()
    words = [Word(text=w, start=i * .4, end=i * .4 + .3, confidence=1.0) for i, w in enumerate(texts)]
    find = lambda w, nth=0: [i for i, t in enumerate(texts) if t == w][nth]
    cuts = [0, find("here"), find("number"), find("make", 1), find("number", 1), find("less"), find("and"), find("so"), len(texts)]
    scenes = [sd.Scene(template=sd.SPEAKER, first=a, last=b - 1) for a, b in zip(cuts, cuts[1:])]
    dots = sd.tracker(scenes, words)
    assert [(g.value, g.items) for g in dots] == [("0", ["3"]), ("1", ["3"]), ("2", ["3"]), ("3", ["3"]), ("3", ["3"])]  # announced, 1, 2, 3, and all full when the count is named again
    kept = graphic.choose([g.model_dump() for g in dots], words)
    assert [g["value"] for g in kept] == ["0", "1", "2", "3", "3"]  # the tracker may come back all through the video
    assert len(graphic.choose([dict(word=0, kind="stepper", value="5", items=["3"])], words)) == 0  # point 5 of 3 is nonsense
    # without the AI the points are still counted
    cut = sd.by_rules(words, looks.kit(sd.templates(True), "cool"), "cool")
    assert [g.value for g in cut.graphics if g.kind == "stepper"][:3] == ["0", "1", "2"] and {s.template for s in cut.scenes} <= set(looks.kit(sd.templates(True), "cool"))
    # a diagram on a split-screen line stands on the panel, and the words move to the speaker's half
    rules = read_json(sv.ROOT / "config" / "rules.json")
    a, b = find("make", 1), find("number", 1)
    cut = sd.SceneCut(look="cool", source="file", zooms=[], graphics=[sd.Graphic(word=a + 1, kind="slider", items=["Huge", "Smaller"], value="25")], scenes=[
        sd.Scene(template=sd.SPEAKER, first=0, last=a - 1), sd.Scene(template="split_screen", first=a, last=b - 1, emphasis=[sd.Emphasis(first=a + 1, last=a + 2)]),
        sd.Scene(template=sd.SPEAKER, first=b, last=len(texts) - 1)])
    p = sv.build(cut, words, make_faces((.36, .22, .64, .42)), make_shots(), rules, len(texts) * .4 + .3, True)
    split = p["scenes"][1]
    assert split["type"] == "split_screen" and split["graphic"]["kind"] == "slider" and 300 <= split["graphic"]["y"] and split["graphic"]["y"] + split["graphic"]["h"] <= 960
    assert split["band"][0] >= 960 and p["brand"]["tint"] == "cool"
    html = sv.write_project(p, tmp_path / "out").joinpath("index.html").read_text(encoding="utf-8")
    assert 'g.kind === "stepper"' in html and "cap-cool" in html and "tint-cool" in html
    assert (sv.ROOT / "assets" / "fonts" / look["brand"]["script"]).exists() and (tmp_path / "out" / "project_scenes" / "assets" / "fonts" / look["brand"]["script"]).exists()  # the handwriting font travels with the project
    assert f'assets/fonts/{look["brand"]["script"]}' in html and "{{SCRIPT}}" not in html


TALK_OWNER = ("I'm building something I wish existed years ago. See, I'm a business owner and all I've seen in the market for 80 or 90 % of the times are softwares or CRMs "
              "that offer you features. But those are not something that solve your problems end to end. That's why I decided let's build something that observes your problems, "
              "offers you features that solves it. And that's where the concept of Aiden comes from.").split()


def owner_words():
    return [Word(text=w, start=i * .34, end=i * .34 + .3, confidence=1.0) for i, w in enumerate(TALK_OWNER)]


def test_ferocious_leaves_no_plain_line_even_when_the_ai_was_shy():
    """Her edit of 25 December: the AI ran, but only 3 of 10 scenes had an effect of the style, so it looked nothing like the reels."""
    from pipeline import scene_rules
    words, look = owner_words(), looks.every()["ferocious"]
    kit = looks.kit(sd.templates(True), "ferocious")
    n = len(words)
    shy = sd.SceneCut(look="ferocious", source="ai", zooms=[], scenes=[sd.Scene(template=sd.SPEAKER, first=a, last=b, emphasis=[]) for a, b in ((0, 12), (13, 31), (32, n - 1))],
                      graphics=[sd.Graphic(word=20, kind="stat", value="90%"), sd.Graphic(word=40, kind="versus", items=["a", "b"]), sd.Graphic(word=55, kind="flow", items=["a", "b"])])
    cut = scene_rules.fill(shy, words, kit)
    assert [(s.first, s.last) for s in cut.scenes][0][0] == 0 and cut.scenes[-1].last == n - 1
    assert all(x.last + 1 == y.first for x, y in zip(cut.scenes, cut.scenes[1:]))
    bare = [s for s in cut.scenes if s.template == sd.SPEAKER and not any(s.first <= g.word <= s.last for g in cut.graphics)]
    assert len(bare) <= 1 and len(cut.scenes) >= 7
    assert all(x.template != y.template for x, y in zip(cut.scenes, cut.scenes[1:]) if x.template != sd.SPEAKER)  # never the same treatment twice in a row
    assert {"stat", "versus", "flow"} <= {g.kind for g in cut.graphics} and len(cut.graphics) >= 3  # what the director drew is never taken out
    typed = sum(s.template in scene_rules.TYPE for s in cut.scenes)
    assert typed <= len(cut.scenes) / 2  # moving type is one tool of many
    assert cut.scenes[0].template == look["hook"] == "giant_word"
    allowed = look["again"]
    for name in {s.template for s in cut.scenes} - {sd.SPEAKER}:
        assert sum(s.template == name for s in cut.scenes) <= allowed.get(name, 1), name
        low, high = kit[name]["seconds"]
        assert all(low <= scene_rules.seconds(s.first, s.last, words) <= high for s in cut.scenes if s.template == name), name


def test_the_room_takes_the_light_of_the_style_and_the_speaker_does_not():
    import numpy as np
    from pipeline import scene_matte
    img = np.full((640, 360, 3), 200, np.uint8)
    img[200:, 100:260] = (90, 120, 180)
    alpha = np.zeros((640, 360), np.float32); alpha[200:, 100:260] = 1
    out = scene_matte.Room(looks.every()["ferocious"]["brand"]["room"], 360, 640)(img, alpha)
    wall, skin = out[180, 40].astype(int), out[300, 180].astype(int)
    assert wall[2] > 3 * max(wall[0], wall[1]) and wall.mean() < 90  # dark and red
    assert abs(skin - (90, 120, 180)).max() < 30  # the speaker keeps their colours
    assert out.shape == img.shape and out.dtype == np.uint8


def test_a_phrase_over_a_face_at_the_side_stays_in_the_frame_and_a_heavy_word_is_clear_of_the_captions():
    import numpy as np
    from pipeline import scene_video as sv
    from pipeline.schema import read_json
    from conftest import make_faces, make_shots
    words, rules = owner_words(), read_json(sv.ROOT / "config" / "rules.json")
    n = len(words)
    find = lambda t: next(i for i, w in enumerate(words) if w.text.startswith(t))
    a, b = find("See"), find("and")
    cut = sd.SceneCut(look="ferocious", source="file", zooms=[], scenes=[
        sd.Scene(template=sd.SPEAKER, first=0, last=a - 1), sd.Scene(template="arc_text", first=a, last=b - 1, emphasis=[sd.Emphasis(first=b - 2, last=b - 1)]),
        sd.Scene(template=sd.SPEAKER, first=b, last=n - 10), sd.Scene(template="extruded_word", first=n - 9, last=n - 1, emphasis=[sd.Emphasis(first=n - 3, last=n - 3)])])
    p = sv.build(cut, words, make_faces((.23, .41, .60, .66)), make_shots(), rules, n * .34 + .3, True)
    arc = next(s for s in p["scenes"] if s["type"] == "arc_text")["hero"][0]
    length = sv.width(arc["text"].upper(), "big", p["brand"]) * arc["arc"]["px"]
    reach = np.sin(min(np.pi / 2, length / arc["arc"]["r"] / 2)) * (arc["arc"]["r"] + arc["arc"]["px"] * .8)
    assert arc["arc"]["cx"] - reach >= -10 and arc["arc"]["cx"] + reach <= 1090
    heavy = next(s for s in p["scenes"] if s["type"] == "extruded_word")
    top, tall = heavy["hero"][0]["top"], heavy["hero"][0]["px"] * .86
    assert top + tall <= heavy["band"][0] or top >= heavy["band"][1]


def test_every_video_in_every_style_has_at_least_ten_animations_or_visualisations():
    """The owner's rule: 'koi si bhi style ka ho, at least 10 animation ya visualisation'. Moving type and captions do not count."""
    from pipeline import scene_rules
    words = owner_words()
    n = len(words)
    assert scene_rules.least(words) == 10 and scene_rules.least([Word(text="a", start=i * 1.0, end=i + .9, confidence=1.0) for i in range(30)]) == 10 and scene_rules.least([Word(text="a", start=i * 1.0, end=i + .9, confidence=1.0) for i in range(60)]) > 15  # more in a longer video
    for name in looks.every():
        kit = looks.kit(sd.templates(True), name)
        for made in ([(0, n - 1)], [(0, 12), (13, 31), (32, n - 1)], [(i, min(i + 9, n - 1)) for i in range(0, n, 10)]):
            lazy = sd.SceneCut(look=name, source="ai", zooms=[], scenes=[sd.Scene(template=sd.SPEAKER, first=a, last=b, emphasis=[]) for a, b in made])
            cut = scene_rules.fill(lazy, words, kit)
            assert sum(scene_rules.shown(s, cut) for s in cut.scenes) >= scene_rules.least(words), (name, len(cut.scenes), [s.template for s in cut.scenes])
            assert cut.scenes[0].first == 0 and cut.scenes[-1].last == n - 1 and all(x.last + 1 == y.first for x, y in zip(cut.scenes, cut.scenes[1:]))
            hidden = sum(scene_rules.seconds(s.first, s.last, words) for s in cut.scenes if kit[s.template]["fullscreen"])
            assert hidden <= .65 * (words[-1].end - words[0].start), name  # the speaker is still seen


def test_what_could_not_be_placed_is_replaced_until_the_finished_plan_has_ten():
    """A close-up leaves no room for diagrams: they must not just disappear, as in her first Bold edits."""
    from pipeline import scene_rules, scene_video as sv
    from pipeline.schema import read_json
    from conftest import make_faces, make_shots
    words, rules = owner_words(), read_json(sv.ROOT / "config" / "rules.json")
    n = len(words)
    for name in looks.every():
        kit = looks.kit(sd.templates(True), name)
        cut = sd.SceneCut(look=name, source="ai", zooms=[], scenes=[sd.Scene(template=sd.SPEAKER, first=a, last=min(a + 7, n - 1), emphasis=[]) for a in range(0, n, 8)],
                          graphics=[sd.Graphic(word=a + 1, kind="flow", items=["one", "two"]) for a in (8, 24, 40)])
        cut.theme = looks.get(name)["themes"][0]
        cut, plan = sv.build_full(scene_rules.fill(cut, words, kit), words, make_faces((.2, .12, .8, .62)), make_shots(), rules, n * .34 + .3)
        assert sum(sv.shows(s) for s in plan["scenes"] if s["type"] != "outro") >= 8, (name, [(s["type"], s.get("graphic", {}).get("kind")) for s in plan["scenes"]])  # 23 seconds of talk


def test_a_figure_is_not_written_twice_and_doodles_only_come_in_a_playful_talk():
    from pipeline import scene_rules, scene_video as sv
    from pipeline.schema import read_json
    from conftest import make_faces, make_shots
    words, rules = owner_words(), read_json(sv.ROOT / "config" / "rules.json")
    n = len(words)
    a = next(i for i, w in enumerate(words) if w.text == "80")
    cut = sd.SceneCut(look="bold", source="file", zooms=[], graphics=[sd.Graphic(word=a, kind="stat", value="80-90%", title="feature based")], scenes=[
        sd.Scene(template=sd.SPEAKER, first=0, last=a - 5), sd.Scene(template=sd.SPEAKER, first=a - 4, last=a + 3, emphasis=[sd.Emphasis(first=a, last=a + 2)]), sd.Scene(template=sd.SPEAKER, first=a + 4, last=n - 1)])
    p = sv.build(cut, words, make_faces((.36, .22, .64, .42)), make_shots(), rules, n * .34 + .3, True)
    scene = next(s for s in p["scenes"] if "graphic" in s)
    written = [w["text"] for g in scene["groups"] for l in g["lines"] for w in l["words"]]
    assert not {"80", "90", "%"} & set(written) and "market" in written and scene["graphic"]["says"] == [a - 1, a, a + 1, a + 2, a + 3]  # '80 or 90 %' is the diagram's figure
    kit = looks.kit(sd.templates(True), "bold")
    serious = sd.SceneCut(look="bold", source="ai", zooms=[], scenes=[sd.Scene(template="doodle_boil", first=0, last=12), sd.Scene(template=sd.SPEAKER, first=13, last=n - 1)])
    assert "doodle_boil" not in {s.template for s in scene_rules.fill(serious, words, kit).scenes}
    funny = serious.model_copy(update=dict(analysis=dict(summary="A funny, playful story about a party")))
    assert scene_rules.fill(funny, words, kit).scenes[0].template == "doodle_boil"


def test_every_style_gets_one_or_two_real_photos_where_a_line_names_something(tmp_path, monkeypatch):
    """The owner's rule: '1-2 photos jaha use ho sakti thi', in every style. Only photos that exist are used."""
    from pipeline import broll, scene_rules
    import cv2, numpy as np
    pic = tmp_path / "p.jpg"; cv2.imwrite(str(pic), np.full((60, 80, 3), 90, np.uint8))
    words = owner_words()
    n = len(words)
    for name in looks.every():
        kit = looks.kit(sd.templates(True), name)
        lazy = sd.SceneCut(look=name, source="ai", zooms=[], scenes=[sd.Scene(template=sd.SPEAKER, first=a, last=min(a + 7, n - 1), emphasis=[]) for a in range(0, n, 8)])
        monkeypatch.setattr(broll, "find", lambda subject, fetch=None, query="", kind="name": (pic, "", None))
        cut = scene_rules.fill(lazy, words, kit)
        assert 1 <= len(cut.brolls) <= 2 and len({b.subject for b in cut.brolls}) == len(cut.brolls), (name, cut.brolls)
        for b in cut.brolls:  # each on a scene of its own that shows the speaker or the photo, never on the hook
            scene = next(s for s in cut.scenes if s.first <= b.word <= s.last)
            assert scene.first > 0 and not any(scene.first <= g.word <= scene.last for g in cut.graphics), name
        monkeypatch.setattr(broll, "find", lambda subject, fetch=None, query="", kind="name": (None, "", "nothing"))
        assert scene_rules.fill(lazy, words, kit).brolls == []  # no photo found: none is invented


def test_in_auto_the_director_has_every_tool_and_is_not_held_to_one_style():
    """The owner: 'jo bhi tools, animation, visualisations hai wo sab ai director decide kare'."""
    from pipeline import scene_rules
    every, kit = looks.every(), sd.templates(True)
    look = looks.get("auto_cool")
    union = {n for s in every.values() for n in s["only"]} - set(looks.BASE)
    assert union <= set(look["only"]) and len(look["only"]) > max(len(s["only"]) for s in every.values()) + 15
    assert not looks.UNWANTED & set(look["only"]) and set(look["when"]) == set(look["only"]) and set(look["fill"]) <= set(look["only"])
    assert look["brand"]["cap"] == "cool" and set(looks.kit(kit, "auto_cool")) == set(look["only"]) | set(looks.BASE)
    assert {g for s in every.values() for g in s["prefer"]["graphics"]} == set(look["prefer"]["graphics"])
    words = owner_words()
    lazy = sd.SceneCut(look="auto_cool", source="ai", zooms=[], scenes=[sd.Scene(template=sd.SPEAKER, first=a, last=min(a + 9, len(words) - 1), emphasis=[]) for a in range(0, len(words), 10)])
    cut = scene_rules.fill(lazy, words, looks.kit(kit, "auto_cool"))
    assert sum(scene_rules.shown(s, cut) for s in cut.scenes) >= scene_rules.least(words)
    assert looks.get("auto_nothing") == {}


def test_every_edit_has_a_photo_even_when_nothing_is_named(tmp_path, monkeypatch):
    """The owner: photos not only where a name is spoken, and at least 1-2 in every edit."""
    from pipeline import broll, scene_rules, scene_video as sv
    from pipeline.schema import read_json
    from conftest import make_faces, make_shots
    import cv2, numpy as np
    pic = tmp_path / "p.jpg"; cv2.imwrite(str(pic), np.full((600, 800, 3), 90, np.uint8))
    monkeypatch.setattr(broll, "find", lambda subject, fetch=None, query="", kind="name": (pic, "", None))
    texts = "so this is just a quick plan for the next four days and we complete the whole cycle properly before anyone says anything about it okay then".split()
    words = [Word(text=w, start=i * .5, end=i * .5 + .4, confidence=1.0) for i, w in enumerate(texts)]
    assert not [w for w in texts if w in scene_rules.PHOTOS]
    rules = read_json(sv.ROOT / "config" / "rules.json")
    for name in [*looks.every(), "auto_bold"]:
        kit = looks.kit(sd.templates(True), name)
        cut = sd.SceneCut(look=name, source="ai", zooms=[], scenes=[sd.Scene(template=sd.SPEAKER, first=a, last=min(a + 4, len(words) - 1), emphasis=[]) for a in range(0, len(words), 5)])
        cut.theme = looks.get(name)["themes"][0]
        cut, plan = sv.build_full(scene_rules.fill(cut, words, kit), words, make_faces((.36, .22, .64, .42)), make_shots(), rules, len(words) * .5 + .3)
        assert sum(scene_rules.photos_in(s) for s in plan["scenes"]) >= 1, (name, [(s["type"], s.get("graphic", {}).get("kind")) for s in plan["scenes"]])
    assert scene_rules.photos_wanted(30) == 2 and scene_rules.photos_wanted(8) == 1


def test_the_strongest_lines_get_a_barsol_lockup_and_the_others_keep_their_captions(tmp_path):
    """The owner loved the text styles of the barsolmedia reels: they come at the strong moments only."""
    from pipeline import scene_video as sv
    from pipeline.schema import read_json
    from conftest import make_faces, make_shots
    words, rules = owner_words(), read_json(sv.ROOT / "config" / "rules.json")
    n = len(words)
    cut = sd.SceneCut(look="ferocious", source="file", zooms=[], scenes=[sd.Scene(template=sd.SPEAKER, first=a, last=min(a + 7, n - 1), emphasis=[]) for a in range(0, n, 8)])
    p = sv.build(cut, words, make_faces((.36, .22, .64, .42)), make_shots(), rules, n * .34 + .3, True)
    groups = [g for s in p["scenes"] for g in s["groups"]]
    accented = [g for g in groups if g.get("fx")]
    assert 2 <= len(accented) <= 4 and len(accented) < len(groups) and len({g["fx"] for g in accented}) == len(accented)
    for g in accented:
        said = [w["i"] for l in g["lines"] for w in l["words"]]
        assert [w["i"] for r in g["rows"] for w in r["words"]] == said  # every word once, in order
        assert all(20 <= r["px"] <= 300 and r["font"] in sv.FACES_OF | {"tall": 0} for r in g["rows"])
    html = sv.write_project(p, tmp_path / "out").joinpath("index.html").read_text(encoding="utf-8")
    assert f'"fx": "{accented[0]["fx"]}"' in html and (tmp_path / "out" / "project_scenes" / "assets" / "fonts" / "Poppins-ExtraBold.ttf").exists()


def test_the_ten_tools_taken_from_hyperframes_are_wired_in():
    """Five caption lockups, four scene changes and a name card, adapted from the HyperFrames registry."""
    from pipeline import graphic, scene_video as sv
    from pipeline.schema import Word
    words = [Word(text=t, start=i * .4, end=i * .4 + .3, confidence=1.0) for i, t in enumerate("that is why the concept of agentic software wins".split())]
    for name in sv.ACCENTS:
        rows = sv.accent_rows(name, list(range(len(words))), [6], words)
        assert sorted(w["i"] for r in rows for w in r["words"]) == list(range(len(words))), name  # every word once
        assert all(20 <= r["px"] <= 300 for r in rows), name
    assert {"editorial", "slam", "wipe", "sweep", "pill"} <= set(sv.ACCENTS)
    base = (sd.KIT / "base.html").read_text(encoding="utf-8")
    for move in ("leak", "editorial", "scribble", "wordwall"):
        assert move in sv.SWAP and f's.swap === "{move}"' in base and any(move in s["swap"] for s in looks.every().values())
    for move in ("blink", "clock", "blocks", "slash"):
        assert move in sv.SWAP and f's.swap === "{move}"' in base and all(move in s["swap"] for s in looks.every().values())
    assert "spin" in sv.SWAP and "spin" not in sv.SHAKY
    assert "lower" in graphic.KINDS and all("lower" in s["prefer"]["graphics"] for s in looks.every().values())
    assert graphic.choose([dict(word=1, kind="lower", title="Aiden", items=["AI agent"])], words) and not graphic.choose([dict(word=1, kind="lower", items=["x"])], words)
    assert "jsdelivr" not in base and "googleapis" not in base  # nothing is loaded from outside


def test_the_owner_can_add_photos_and_photo_keys_from_the_app(tmp_path, monkeypatch):
    import app
    from pipeline import broll
    from pipeline.schema import Word
    monkeypatch.setattr(app, "ROOT", tmp_path)
    monkeypatch.setattr(app, "PHOTOS", tmp_path / "broll")
    monkeypatch.delenv("PEXELS_API_KEY", raising=False)
    (tmp_path / ".env").write_bytes(b"OPENROUTER_API_KEY=abc\r\nPEXELS_API_KEY=\r\n# note\r\n")
    assert not app.has_key("PEXELS_API_KEY")
    app.save_key("PEXELS_API_KEY", "k" * 30)
    assert (tmp_path / ".env").read_bytes() == b"OPENROUTER_API_KEY=abc\r\nPEXELS_API_KEY=" + b"k" * 30 + b"\r\n# note\r\n"
    assert app.has_key("PEXELS_API_KEY")
    monkeypatch.delenv("PEXELS_API_KEY")
    jpg = b"\xff\xd8\xff" + b"0" * 20
    assert app.save_photo("Office Desk", jpg) == "office-desk.jpg" and app.save_photo("Office Desk", jpg) == "office-desk-2.jpg"
    assert app.save_photo("x", b"not a picture") is None and app.save_photo("../../run", jpg) == "run.jpg"
    assert not app.remove_photo("../.env") and app.remove_photo("run.jpg") and "run.jpg" not in app.my_photos()
    monkeypatch.setattr(broll, "FOLDER", tmp_path / "broll")
    words = [Word(text=t, start=i * .4, end=i * .4 + .3, confidence=1.0) for i, t in enumerate("we met in the office today".split())]
    assert (4, "office desk") in broll.named_in(words)
    assert broll.find("office desk", fetch=False, kind="photo")[0].name == "office-desk.jpg"


def test_the_director_sees_frames_and_its_review_changes_only_what_it_names():
    from pipeline import scene_look
    from pipeline.schema import Word
    words = [Word(text=t, start=i * .4, end=i * .4 + .3, confidence=1.0) for i, t in enumerate("we build tools that solve your problems today".split())]
    kit = looks.kit(sd.templates(True), "bold")
    cut = sd.SceneCut(source="ai", scenes=[sd.Scene(template="giant_word", first=0, last=3), sd.Scene(template="giant_word", first=4, last=7)])
    plan = dict(scenes=[dict(type="giant_word", first=0, last=3), dict(type="giant_word", first=4, last=7)])
    fixed, notes = scene_look.apply(cut, plan, [dict(scene=1, why="blank", use="no_such_tool"), dict(scene=9)], words, kit)
    assert [s.template for s in fixed.scenes] == ["giant_word", sd.SPEAKER] and len(notes) == 1 and cut.scenes[1].template == "giant_word"
    base = (sd.KIT / "base.html").read_text(encoding="utf-8")
    assert "__textHits" in base and "window.__textHits()" in scene_look.HITS


def test_the_director_may_size_and_colour_a_line():
    from pipeline import scene_video as sv
    line = lambda: [dict(style="big", accent=False, px=100), dict(style="small", accent=False, px=50)]
    g = line(); sv.dress(g, sd.Scene(template=sd.SPEAKER, first=0, last=1, text_size="large", text_color="accent"))
    assert [l["px"] for l in g] == [118, 59] and [l["accent"] for l in g] == [True, False]
    g = line(); sv.dress(g, sd.Scene(template=sd.SPEAKER, first=0, last=1, text_size="nonsense"))
    assert g == line()


def test_the_director_gets_one_marked_frame_for_every_two_seconds(tmp_path):
    import cv2
    import numpy as np
    from pipeline import scene_look
    from pipeline.schema import Word
    path = str(tmp_path / "v.avi")
    writer = cv2.VideoWriter(path, cv2.VideoWriter_fourcc(*"MJPG"), 2, (108, 192))
    for k in range(60):
        writer.write(np.full((192, 108, 3), k * 4, np.uint8))
    writer.release()
    words = [Word(text="hi", start=i, end=i + .5, confidence=1.0) for i in range(30)]
    sheets = scene_look.frames_sheets(path, words, 30, tmp_path / "frames.jpg")
    assert [p.name for p in sheets] == ["frames_1.jpg", "frames_2.jpg"]
    assert cv2.imread(str(sheets[0])).shape == (1440, 1080, 3)
    assert len(scene_look.frames_sheets(path, words, 30, tmp_path / "few.jpg", most=12)) == 1


def test_loose_patches_leave_the_cutout_and_the_voice_is_measured(tmp_path):
    import wave
    import numpy as np
    from pipeline import scene_look, scene_matte
    from pipeline.schema import Word
    a = np.zeros((100, 100), np.float32)
    a[30:100, 20:70] = 1
    a[80:90, 90:98] = .9  # a loose patch of the room
    a[10:40, 80:100] = 1  # a large second shape, a hand
    kept = a * scene_matte.near_speaker(a)
    assert kept[60, 40] == 1 and kept[20, 90] == 1 and kept[85, 93] == 0
    path = str(tmp_path / "v.wav")
    t = np.arange(8000 * 8) / 8000
    sound = np.sin(t * 2000) * np.where((t >= 2) & (t < 2.6), 20000, 3000)
    with wave.open(path, "wb") as f:
        f.setnchannels(1), f.setsampwidth(2), f.setframerate(8000)
        f.writeframes(sound.astype(np.int16).tobytes())
    words = [Word(text="word", start=i, end=i + .5, confidence=1.0) for i in range(8)]
    heard = scene_look.voice(path, words)
    assert heard["stressed_words"] == [2] and heard["pause_after_words"] == list(range(7))


def test_the_tick_marker_and_compare_diagrams_are_wired_in():
    from pipeline import graphic
    from pipeline.schema import Word
    words = [Word(text="w", start=i * 1.5, end=i * 1.5 + .4, confidence=1.0) for i in range(8)]
    wanted = [dict(word=0, kind="done", title="Solved"), dict(word=2, kind="marker", title="solve it end to end", items=["end to end"]),
              dict(word=4, kind="compare", title="Aiden", items=["Offers features", "Solves problems"]), dict(word=6, kind="marker", title="no such", items=["words"])]
    assert [g["kind"] for g in graphic.choose(wanted, words)] == ["done", "marker", "compare"]
    base, css = (sd.KIT / "base.html").read_text(encoding="utf-8"), (sd.KIT / "skin.css").read_text(encoding="utf-8")
    for kind, cls in (("done", ".dg .done"), ("marker", ".dg .mrk"), ("compare", ".dg .cmp")):
        assert f'g.kind === "{kind}"' in base and cls in css


def test_the_second_batch_of_diagrams_is_wired_in():
    from pipeline import graphic
    from pipeline.schema import Word
    words = [Word(text="w", start=i * 1.5, end=i * 1.5 + .4, confidence=1.0) for i in range(14)]
    abc = ["a", "b", "c"]
    wanted = [dict(word=0, kind="funnel", items=abc), dict(word=4, kind="stars", value="4"),
              dict(word=6, kind="equation", items=abc), dict(word=8, kind="stamp", title="More tools help", bad=True),
              dict(word=12, kind="stars", value="9")]
    assert [g["kind"] for g in graphic.choose(wanted, words)] == ["funnel", "stars", "equation", "stamp"]
    base = (sd.KIT / "base.html").read_text(encoding="utf-8")
    assert all(f'g.kind === "{k}"' in base for k in ("funnel", "stars", "equation", "stamp"))
