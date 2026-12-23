from types import SimpleNamespace as W

from pipeline import graphic, learned

WORDS = [W(text=f"w{i}", start=i * .5, end=i * .5 + .4) for i in range(60)]


def g(word, kind, **kw):
    return dict(word=word, kind=kind, title="t", items=["a", "b"], value="17%", **kw)


def test_library_covers_every_reference_video_with_reasons():
    videos = learned.library()["videos"]
    assert [v["video"] for v in videos] == list(range(1, 19))
    assert all(m["said"] and m["edit"] and m["why"] for v in videos for m in v["moments"])


def test_examples_follow_the_talk():
    near = learned.similar("our search keywords convert badly, people type one word queries")
    assert any("search" in m["content"] for m in near[:4])
    assert near != learned.similar("behind the scenes of our jewellery shoot at an old mandir with the whole team")


def test_no_repeats_and_no_empty_graphics():
    out = graphic.choose([g(0, "flow"), g(4, "flow"), g(8, "stat"), g(12, "flow"), g(16, "bars"), g(20, "flow"), g(24, "nope"),
                          dict(word=28, kind="stat"), dict(word=32, kind="versus", items=["one"])], WORDS)
    assert [(x["word"], x["kind"]) for x in out] == [(0, "flow"), (8, "stat"), (12, "flow"), (16, "bars")]


def test_graphic_never_covers_the_face():
    for top, chin in [(700, 1100), (200, 700), (90, 1000)]:
        spot = graphic.place(dict(top=top, chin=chin), 1920)
        if spot:
            assert spot["y"] + spot["h"] <= top or spot["y"] >= chin


def test_history_skips_the_same_video(tmp_path, monkeypatch):
    monkeypatch.setattr(learned, "HISTORY", tmp_path / "h.json")
    learned.remember("a.mp4", ["flow", "stat"])
    learned.remember("b.mp4", ["bars"])
    assert learned.recent("b.mp4") == ["flow", "stat"]


def test_words_stay_inside_the_reels_frame():
    from pipeline import broll, scene_video
    for band in ([1150, 1560], [1500, 1800], [100, 400]):
        low, high = scene_video.safe(band)
        assert scene_video.SAFE_TOP <= low < high <= scene_video.SAFE_BOTTOM
    for place in (broll.place, graphic.place):
        for chin in (700, 850, 1100):
            spot = place(dict(top=chin - 450, chin=chin), 1920)
            if spot and spot["band"]:
                assert spot["band"][1] <= scene_video.SAFE_BOTTOM
