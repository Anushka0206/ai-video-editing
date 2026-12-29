import pytest
from conftest import make_faces, make_shots
from pipeline import looks, scene_director as sd, scene_video as sv
from pipeline.schema import ROOT, Word, read_json

TEXT = ("you want bookings before your project is ready todays buyers dont invest just looking at vouchers or floor plans they buy the vision of how the space will "
        "make them feel so show them the lobby the gym and the pool with our luxury walkthrough starting at 50 lakh in gomti nagar call us now for your dream home").split()
WORDS = [Word(text=t, start=i * .35, end=i * .35 + .3, confidence=1.0) for i, t in enumerate(TEXT)]
GRAPHICS = [("stat", dict(value="50", title="Lakh")), ("price", dict(value="50 lakh", title="Home")), ("tags", dict(items=["Lobby", "Gym", "Pool"])),
            ("checklist", dict(items=["Lobby", "Gym"])), ("search", dict(title="luxury homes")), ("call", dict(title="Agent")), ("chat", dict(items=["Hi", "Hello"])),
            ("alerts", dict(title="Booking", items=["New booking"])), ("profile", dict(title="builder", value="10K"))]


@pytest.mark.parametrize("name", sorted(looks.every()))
@pytest.mark.parametrize("face", [(.36, .22, .64, .42), (.2, .1, .8, .6)])
def test_a_plan_is_built_whatever_the_director_asks_for(name, face):
    """Her run of 28 December crashed: a part asked for footage, none was found, and the plan step stopped."""
    kit = looks.kit(sd.templates(True), name)
    tools = sorted(set(looks.get(name)["only"]) & set(kit))
    scenes = [sd.Scene(template=(tools + [sd.SPEAKER])[k % (len(tools) + 1)], first=a, last=min(a + 4, len(WORDS) - 1), emphasis=[sd.Emphasis(first=a + 1, last=a + 1)])
              for k, a in enumerate(range(0, len(WORDS), 5))]
    graphics = [sd.Graphic(word=scenes[i].first, kind=kind, **more) for i, (kind, more) in zip(range(1, len(scenes), 2), GRAPHICS)]
    cut = sd.SceneCut(look=name, source="ai", scenes=scenes, zooms=[], graphics=graphics)
    plan = sv.build(sd.repair(cut, WORDS, kit), WORDS, make_faces(face), make_shots(), read_json(ROOT / "config" / "rules.json"), len(WORDS) * .35 + .5, True)
    assert plan["scenes"]


def test_named_features_get_pictures(tmp_path):
    from pipeline import features
    words = [Word(text=t, start=i * .4, end=i * .4 + .3, confidence=1.0) for i, t in enumerate("we create 3d images videos and walkthroughs for your interiors today".split())]
    kit = looks.kit(sd.templates(True), "cine_promo")
    cut = sd.SceneCut(look="cine_promo", source="ai", scenes=[sd.Scene(template=sd.SPEAKER, first=0, last=6), sd.Scene(template=sd.SPEAKER, first=7, last=10)], zooms=[])
    got = features.apply(cut, words, kit)
    assert [s.template for s in got.scenes] == ["photo_cards", "story_scene"]
    assert [b.subject for b in got.brolls] == ["3D images", "Videos", "Walkthrough", "Interiors"]


def test_gold_headline_uses_its_own_cards():
    from pipeline import features
    words = [Word(text=t, start=i * .4, end=i * .4 + .3, confidence=1.0) for i, t in enumerate("this is the digital era for you and the gym is here".split())]
    kit = looks.kit(sd.templates(True), "gold_headline")
    cut = sd.SceneCut(look="gold_headline", source="ai", scenes=[sd.Scene(template=sd.SPEAKER, first=0, last=6), sd.Scene(template=sd.SPEAKER, first=7, last=11)], zooms=[])
    got = features.apply(cut, words, kit)
    assert got.scenes[0].template == "icon_orbit" and got.scenes[1].template in ("story_scene", "top_photo")
    plan = sv.build(sd.repair(got, words, kit), words, make_faces((.36, .22, .64, .42)), make_shots(), read_json(ROOT / "config" / "rules.json"), 6, True)
    assert plan["scenes"]


def test_earthy_uses_its_cards():
    from pipeline import features
    words = [Word(text=t, start=i * .4, end=i * .4 + .3, confidence=1.0) for i, t in enumerate("ruko yah teen galti kabhi mat karna aapka paisa doob sakta kaha hai ye nayi jagah".split())]
    kit = looks.kit(sd.templates(True), "earthy")
    cut = sd.SceneCut(look="earthy", source="ai", scenes=[sd.Scene(template=sd.SPEAKER, first=a, last=a + 3) for a in (0, 4, 8, 12)], zooms=[])
    got = features.apply(cut, words, kit)
    assert got.scenes[0].template == "label_box" and "story_scene" in [s.template for s in got.scenes]
    plan = sv.build(sd.repair(got, words, kit), words, make_faces((.36, .22, .64, .42)), make_shots(), read_json(ROOT / "config" / "rules.json"), 7, True)
    assert plan["scenes"]


def test_a_picture_the_review_refused_does_not_come_back():
    from pipeline import features
    words = [Word(text=t, start=i * .4, end=i * .4 + .3, confidence=1.0) for i, t in enumerate("we show the pool to all".split())]
    cut = sd.SceneCut(look="earthy", source="ai", scenes=[sd.Scene(template=sd.SPEAKER, first=0, last=5)], zooms=[])
    kit = looks.kit(sd.templates(True), "earthy")
    assert features.apply(cut, words, kit).scenes[0].template != sd.SPEAKER
    cut.avoid = [[0, "story_scene"]]
    got = features.apply(cut, words, kit)
    assert got.scenes[0].template == sd.SPEAKER and not got.brolls
