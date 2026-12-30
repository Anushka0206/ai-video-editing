"""What the director learned from the reference videos, and what it did recently.

scene_kit/learned/examples.json holds every studied edit with its reason. For each new talk the moments whose words are closest are
picked and sent to the AI with the general principles, so it reasons from examples instead of copying one layout.
output/edit_history.json remembers the graphic kinds of the last videos, so the next video does something else."""
import json
import math
import re
from functools import lru_cache

from .schema import ROOT, read_json, write_json

FILE = ROOT / "scene_kit" / "learned" / "examples.json"
HISTORY = ROOT.parent / "output" / "formal" / "edit_history.json"
STOP = set("a an the and or but if is are was to of in on at for with that this it its be you your we our they their so as by from not no do does have has will can just like more".split())


@lru_cache(None)
def library():
    return read_json(FILE) if FILE.exists() else dict(principles=[], videos=[])


def tokens(text):
    return [t[:6] for t in re.findall(r"[a-z0-9%]+", text.lower()) if t not in STOP and len(t) > 1]


def similar(transcript, most=16, per_video=3):
    """The studied moments that are closest to this talk (rare shared words count for more), a few per video so the answers stay varied."""
    moments = [dict(m, content=v["content"], video=v["video"]) for v in library()["videos"] for m in v["moments"]]
    if not moments:
        return []
    docs = [set(tokens(m["said"] + " " + m["content"] + " " + m["why"])) for m in moments]
    rare = {t: math.log(len(docs) / sum(t in d for d in docs)) for d in docs for t in d}
    talk = set(tokens(transcript))
    order = sorted(range(len(moments)), key=lambda i: -sum(rare[t] for t in docs[i] & talk) / math.sqrt(len(docs[i]) or 1))
    out, used = [], {}
    for i in order:
        m = moments[i]
        if used.get(m["video"], 0) < per_video:
            used[m["video"]] = used.get(m["video"], 0) + 1
            out.append({k: m[k] for k in ("content", "said", "edit", "why")})
        if len(out) == most:
            break
    return out


def recent(video=""):
    try:
        past = read_json(HISTORY) if HISTORY.exists() else []
    except ValueError:
        past = []
    return [k for p in past[-4:] if p.get("video") != video for k in p.get("kinds", [])]


def remember(video, kinds):
    past = [p for p in (read_json(HISTORY) if HISTORY.exists() else []) if p.get("video") != video]
    HISTORY.parent.mkdir(parents=True, exist_ok=True)
    write_json(HISTORY, (past + [dict(video=video, kinds=kinds)])[-20:])


def brief(transcript, video=""):
    """The part of the AI request that carries the learning."""
    return dict(learned=dict(principles=library()["principles"], examples_from_reference_videos=similar(transcript), graphic_kinds_used_in_last_videos=recent(video)))
