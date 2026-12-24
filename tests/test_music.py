import json

from pipeline import music


def test_mood_comes_from_the_ai_and_is_warm_when_it_cannot():
    assert music.mood_of(["go", "do", "it"], dict(enabled=True), lambda *a, **k: json.dumps(dict(mood="motivational"))) == "motivational"
    assert music.mood_of(["hello"], dict(enabled=True), lambda *a, **k: "not json") == "warm"
    assert music.mood_of(["hello"]) == "warm"


def test_every_mood_has_a_track(tmp_path):
    for mood in music.MOODS:
        assert music.pick(mood, tmp_path).exists()


def test_the_mix_runs_and_keeps_the_length(tmp_path):
    from pipeline.media import run
    voice, out = tmp_path / "voice.wav", tmp_path / "out.wav"
    run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "sine=f=220:d=3", "-ar", "48000", voice])
    music.mix(voice, music.pick("warm", tmp_path), out, 3)
    assert abs(out.stat().st_size - 3 * 48000 * 2) < 20000
