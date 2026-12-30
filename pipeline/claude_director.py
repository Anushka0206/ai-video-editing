"""Claude as the director: while output/claude_director/ON exists, the director's request is left in a folder and the run waits
for the answer written there by the Claude chat. The drawn animations are written the same way. Small helper calls (spelling, music mood, checks) still use the API.

To switch it off, delete output/claude_director/ON. With no answer in time, the usual API director is used.
While output/claude_director/ZERO also exists, every request (the small checks too) waits for the chat and the API is never called."""
import json
import re
import shutil
import tempfile
import time
from pathlib import Path

from .schema import ROOT

BOX = ROOT / "output" / "claude_director"
GUIDES = ("guide.md", "guide_calm.md", "archway/guide.md", "depth/guide.md", "shared/motion.md")
WAIT_S = 1800
POLL_S = 3


def zero():
    """The owner wants nothing spent on the API."""
    return (BOX / "ON").exists() and (BOX / "ZERO").exists()


def wanted(system):
    """Only the director's own requests: their instructions begin with one of the director guides."""
    if zero():
        return True
    if not system or not (BOX / "ON").exists():
        return False
    return any(path.exists() and system.startswith(path.read_text(encoding="utf-8")) for path in (ROOT / "scene_kit" / g for g in GUIDES))


def ask(user, system, images=()):
    """The answer text, or None when nobody answered in time."""
    BOX.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix=f"{time.time_ns()}_", dir=BOX))  # several animations may ask at once
    pictures = []
    for i, image in enumerate(images):
        pictures.append(folder / f"frames_{i}{Path(image).suffix or '.jpg'}")
        shutil.copyfile(image, pictures[-1])
    (folder / "system.md").write_text(system, encoding="utf-8")
    (folder / "pictures.txt").write_text("\n".join(map(str, pictures)), encoding="utf-8")
    (folder / "user.tmp").write_text(user, encoding="utf-8")
    (folder / "user.tmp").replace(folder / "user.txt")  # appears only when the request is complete
    print(f"        director: waiting for Claude in your chat ({folder.name})", flush=True)
    answer, end = folder / "answer.json", time.time() + WAIT_S
    while time.time() < end and (BOX / "ON").exists():
        if answer.exists():
            text = answer.read_text(encoding="utf-8-sig").strip()
            try:
                json.loads(re.sub(r"^```(?:json)?\s*|\s*```$", "", text))
                print("        director: Claude answered", flush=True)
                return text
            except ValueError:
                pass  # still being written
        time.sleep(POLL_S)
    print("        director: no answer from Claude, using the usual AI director", flush=True)
    return None
