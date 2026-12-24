import json

import numpy as np

from pipeline import light, proofread


def clip(level):
    return np.full((3, 320, 180), level, np.uint8)


def test_only_dark_video_is_brightened():
    assert light.gamma_for(clip(130)) == 1.0
    g = light.gamma_for(clip(50))
    assert light.MOST <= g < 1
    curve = light.curve(g)
    assert curve[0] == 0 and curve[255] == 255 and curve[50] > 70


def test_bright_window_does_not_hide_a_dark_face():
    frames = clip(220)
    frames[:, 40:230, 30:150] = 45
    assert light.gamma_for(frames) < 1


def test_proofreader_changes_only_unsure_words_one_for_one():
    words = [dict(text="furo", confidence=.53), dict(text="sure", confidence=.99), dict(text="lege,", confidence=.7), dict(text="4", confidence=.3)]
    answer = {"fixes": {"0": "pura", "1": "changed", "2": "do words", "3": "5", "9": "x"}}
    assert proofread.proofread(words, dict(enabled=True), lambda *a, **k: json.dumps(answer)) == 1
    assert [w["text"] for w in words] == ["pura", "sure", "lege,", "4"] and words[0]["heard"] == "furo"


def test_proofreader_keeps_the_words_when_the_ai_fails():
    def broken(*a, **k):
        raise RuntimeError("offline")
    words = [dict(text="furo", confidence=.5)]
    assert proofread.proofread(words, dict(enabled=True), broken) is None and words[0]["text"] == "furo"


def test_a_word_repeated_over_noise_is_dropped():
    from pipeline.transcribe import no_loops
    words = [dict(text=t) for t in "chalo bahut bahut accha nan nan nan nan nan".split()]
    assert [w["text"] for w in no_loops(words)] == ["chalo", "bahut", "bahut", "accha"]
