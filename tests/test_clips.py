from pipeline import broll, scene_video as sv


def test_own_clip_wins_and_a_name_never_gets_a_stock_clip(tmp_path, monkeypatch):
    monkeypatch.setattr(broll, "FOLDER", tmp_path)
    monkeypatch.setattr(broll, "CACHE", tmp_path / "cache")
    monkeypatch.setenv("COVERR_API_KEY", "")
    monkeypatch.setenv("PEXELS_API_KEY", "")
    monkeypatch.setenv("PIXABAY_API_KEY", "")
    (tmp_path / "swimming-pool.mp4").write_bytes(b"x")
    assert broll.find_clip("The swimming pool", False, "pool", "photo")[0].name == "swimming-pool.mp4"
    assert broll.find_clip("Ravi Kumar", True, "", "name") == (None, None)
    assert broll.find_clip("office", True, "office", "photo") == (None, None)


def test_coverr_takes_a_free_upright_clip_that_matches(monkeypatch):
    import json
    monkeypatch.setenv("COVERR_API_KEY", "k" * 30)
    hit = lambda i, **k: dict(dict(id=i, title="city road", tags=[], duration=8, urls=dict(mp4="https://example.test/" + i)), **k)
    hits = [hit("paid", is_premium=True), hit("wide"), hit("tall", is_vertical=True), hit("other", title="a cat")]
    monkeypatch.setattr(broll, "get", lambda url, headers=None: json.dumps(dict(hits=hits)).encode())

    class Answer:
        def __init__(self, url): self.url = url
        def __enter__(self): return self
        def __exit__(self, *a): pass
        def read(self, n): return b"v" * 5000

    monkeypatch.setattr(broll.urllib.request, "urlopen", lambda r, timeout=0: Answer(r.full_url))
    assert broll.from_coverr("city road")[1]["id"] == "tall"
    assert broll.from_coverr("city road", taken={"tall"})[1]["id"] == "wide"


def test_a_clip_fills_the_frame_and_repeats(tmp_path):
    import subprocess
    clip = tmp_path / "c.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc=size=320x180:rate=10:duration=1", str(clip)], check=True)
    got = sv.clip_frames(clip, 10, 108, 192)
    frames = [next(got) for _ in range(25)]
    got.close()
    assert frames[0].shape == (192, 108, 3)


def test_pixabay_gives_a_clip_with_the_photo_key(monkeypatch):
    import json
    monkeypatch.setenv("PIXABAY_API_KEY", "k" * 30)
    hit = lambda i, w, h, tags="city road": dict(id=i, tags=tags, duration=9, user="u", videos=dict(medium=dict(url=f"https://example.test/{i}", width=w, height=h)))
    monkeypatch.setattr(broll, "get", lambda url, headers=None: json.dumps(dict(hits=[hit(1, 1920, 1080), hit(2, 1080, 1920), hit(3, 1080, 1920, "cat")])).encode())

    class Answer:
        def __enter__(self): return self
        def __exit__(self, *a): pass
        def read(self, n): return b"v" * 5000

    monkeypatch.setattr(broll.urllib.request, "urlopen", lambda r, timeout=0: Answer())
    assert broll.from_pixabay_video("city road")[1]["id"] == "px2"
    assert broll.from_pixabay_video("city road", taken={"px2"})[1]["id"] == "px1"
