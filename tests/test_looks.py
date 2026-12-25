from pipeline import looks, scene_director as sd
from pipeline.schema import Word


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
        assert 0 < pace["hidden"] <= .6 and pace["designed_per_30s"] <= 8 and pace["scene_seconds"][0] < pace["scene_seconds"][1], name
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
