"""B-roll: which names get a picture, where the card goes, and that the face stays free. No network."""
from types import SimpleNamespace

from pipeline import broll


def said(text, gap=.5):
    return [SimpleNamespace(text=t, start=i * gap, end=i * gap + .3) for i, t in enumerate(text.split())]


def test_names_written_with_capitals_are_found(tmp_path, monkeypatch):
    monkeypatch.setattr(broll, "FOLDER", tmp_path)  # no files of the user
    words = said("a character played by Sylvester Stallone called Rocky. And I think so")
    assert broll.named_in(words) == [(4, "Sylvester Stallone")]


def test_own_file_triggers_on_its_name(tmp_path, monkeypatch):
    (tmp_path / "rocky.png").write_bytes(b"x")
    monkeypatch.setattr(broll, "FOLDER", tmp_path)
    assert (1, "rocky") in broll.named_in(said("watch Rocky tonight"))
    assert broll.find("Rocky", fetch=False)[0] == tmp_path / "rocky.png"


def test_each_subject_once_and_well_apart():
    words = said(" ".join(["x"] * 40))
    w = lambda i, s, **k: dict(word=i, subject=s, **k)
    got = broll.choose([w(1, "Sylvester Stallone"), w(2, "Rocky"), w(20, "Stallone"), w(30, "Boxing ring", query="boxer in ring", kind="photo"), w(99, "Out")], words)
    assert [(g["word"], g["subject"], g["kind"]) for g in got] == [(1, "Sylvester Stallone", "name"), (30, "Boxing ring", "photo")] and got[1]["query"] == "boxer in ring"


def test_a_thing_is_searched_as_a_photo_and_a_name_as_an_article_first():
    assert broll.sources("photo") == (broll.from_pexels, broll.from_pixabay, broll.from_openverse, broll.from_commons) and broll.sources("name")[0] is broll.from_web


def test_no_stock_key_no_stock_request(monkeypatch):
    monkeypatch.delenv("PEXELS_API_KEY", raising=False)
    monkeypatch.setattr(broll, "get", lambda *a, **k: (_ for _ in ()).throw(AssertionError("network used")))
    assert broll.from_pexels("boxing ring") is None


def test_nothing_is_fetched_when_the_web_is_off(tmp_path, monkeypatch):
    monkeypatch.setattr(broll, "FOLDER", tmp_path)
    monkeypatch.setattr(broll, "CACHE", tmp_path / "cache")
    monkeypatch.setattr(broll, "get", lambda url: (_ for _ in ()).throw(AssertionError("network used")))
    path, _, note = broll.find("Nobody", fetch=False)
    assert path is None and "Nobody" in note


def test_card_never_covers_the_face_or_fills_the_frame():
    for head in (dict(top=250, chin=700), dict(top=900, chin=1300), dict(top=150, chin=900)):
        card = broll.place(head, 1920)
        assert card["w"] < 1080 and card["h"] <= 540
        assert card["y"] >= head["chin"] or card["y"] + card["h"] <= head["top"]


def test_no_room_no_card():
    assert broll.place(dict(top=200, chin=1500), 1920) is None
