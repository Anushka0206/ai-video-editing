import threading
import time

import pytest

from pipeline import ai_director, claude_director


def test_the_directors_request_waits_for_claudes_answer(tmp_path, monkeypatch):
    monkeypatch.setattr(claude_director, "BOX", tmp_path)
    monkeypatch.setattr(claude_director, "POLL_S", .05)
    guide = (claude_director.ROOT / "scene_kit" / "archway" / "guide.md").read_text(encoding="utf-8")
    assert not claude_director.wanted(guide)  # switched off
    (tmp_path / "ON").write_text("")
    assert claude_director.wanted((claude_director.ROOT / "scene_kit" / "shared" / "motion.md").read_text(encoding="utf-8"))
    assert claude_director.wanted(guide + "\n\nmore") and not claude_director.wanted("fix the spelling")

    def reply():
        while not list(tmp_path.glob("*/user.txt")):
            time.sleep(.02)
        (next(tmp_path.glob("*/user.txt")).parent / "answer.json").write_text('{"beats": []}', encoding="utf-8")

    threading.Thread(target=reply, daemon=True).start()
    assert ai_director.call_api("the words", {}, system=guide) == '{"beats": []}'


def test_no_answer_falls_back(tmp_path, monkeypatch):
    monkeypatch.setattr(claude_director, "BOX", tmp_path)
    monkeypatch.setattr(claude_director, "WAIT_S", 0)
    (tmp_path / "ON").write_text("")
    assert claude_director.ask("words", "guide") is None


def test_zero_cost_sends_everything_to_the_chat_and_never_to_the_api(tmp_path, monkeypatch):
    monkeypatch.setattr(claude_director, "BOX", tmp_path)
    monkeypatch.setattr(claude_director, "WAIT_S", 0)
    (tmp_path / "ON").write_text("")
    (tmp_path / "ZERO").write_text("")
    assert claude_director.wanted("fix the spelling") and claude_director.wanted(None)
    with pytest.raises(RuntimeError, match="zero-cost"):
        ai_director.call_api("words", {}, system="fix the spelling")
