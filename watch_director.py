"""Prints one line for every director request that waits for an answer, and one when the app's job ends.

Run it while Claude is the director: python -u watch_director.py
A request is reported again after a minute if it is still unanswered, so none is lost.
"""
import json
import time
import urllib.request
from pathlib import Path

FOLDER = Path(__file__).resolve().parent / "output" / "claude_director"
OLDEST = 1800  # the app gives up on a request after this many seconds


def waiting(folder, now):
    """Names of the requests that can still be answered, oldest first."""
    return sorted(d.name for d in folder.iterdir()
                  if d.is_dir() and (d / "user.txt").exists() and not (d / "answer.json").exists() and now - (d / "user.txt").stat().st_mtime < OLDEST)


def job():
    try:
        request = urllib.request.Request("http://127.0.0.1:8000/api/status", headers={"X-App": "1"})
        with urllib.request.urlopen(request, timeout=5) as reply:
            return json.load(reply).get("state")
    except (OSError, ValueError):
        return None


def main():
    told, ran = {}, False
    while True:
        now = time.time()
        for name in waiting(FOLDER, now):
            if now - told.get(name, 0) > 60:
                print(f"REQUEST {name}", flush=True)
                told[name] = now
        state = job()
        ran = ran or state == "running"
        if ran and state not in (None, "running"):
            print(f"JOB {state}", flush=True)
            return
        time.sleep(2)


if __name__ == "__main__":
    main()
