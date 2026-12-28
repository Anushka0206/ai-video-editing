import numpy as np

from pipeline import sarvam, transcribe


def test_long_sound_is_cut_in_pauses_and_nothing_is_lost():
    got = sarvam.pieces([(0, 24), (26, 50), (51, 70)], 70)
    assert got[0] == (0.0, 25.0) and got[-1][1] == 70
    assert all(a[1] == b[0] for a, b in zip(got, got[1:])) and all(b - a <= 28 for a, b in got)


def test_times_are_counted_from_the_start_of_the_video(monkeypatch):
    sent = []
    monkeypatch.setattr(sarvam, "request", lambda sound, key, terms=(): sent.append(len(sound)) or dict(words=[dict(text="haan", start=1.0, end=1.4)]))
    got = sarvam.words(np.zeros(16000 * 40, np.float32), [(0, 20), (22, 40)], "k")
    assert len(sent) == 2 and [w["start"] for w in got] == [1.0, 22.0]
    assert transcribe.tidy(got + [dict(text="late", start=50, end=51)], 40)[-1]["text"] == "haan"


def test_the_request_carries_the_key_in_its_header_and_the_sound(monkeypatch):
    seen = {}

    class Answer:
        def __enter__(self): return self
        def __exit__(self, *a): pass
        def read(self): return b'{"words": []}'

    monkeypatch.setattr(sarvam.urllib.request, "urlopen", lambda r, timeout=0: seen.update(headers=dict(r.header_items()), body=r.data) or Answer())
    sarvam.request(sarvam.wav(np.zeros(100, np.float32)), "secret-key", ["Aiden"])
    assert seen["headers"]["Api-subscription-key"] == "secret-key" and b"saaras:v4" in seen["body"] and b"RIFF" in seen["body"] and b"secret-key" not in seen["body"]
    assert seen["body"].count(b"\r\n") >= 8 and b"\\r" not in seen["body"]
