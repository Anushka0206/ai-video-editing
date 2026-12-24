from pipeline import looks, scene_director as sd
from pipeline.schema import Word


def test_every_style_survives_repair():
    words = [Word(text=f"word{i}", start=i * .4, end=i * .4 + .3, confidence=1.0) for i in range(20)]
    kit = sd.templates(True)
    assert len(looks.every()) >= 2
    for name in looks.every():
        cut = sd.SceneCut(look=name, scenes=[sd.Scene(template=sd.SPEAKER, first=0, last=19)], zooms=[])
        assert sd.repair(cut, words, looks.kit(kit, name)).look == name


def test_outputs_keep_changing_style(tmp_path, monkeypatch):
    monkeypatch.setattr(looks, "HISTORY", tmp_path / "looks.json")
    assert len(looks.every()) >= 15
    got = []
    for _ in range(len(looks.every()) - looks.FRESH + 1):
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
        assert len(looks.kit(kit, name)) >= 10, name
