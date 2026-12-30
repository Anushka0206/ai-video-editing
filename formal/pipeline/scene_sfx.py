"""Scene mode, sound effects: a whoosh on a moving cut, a hit on a hard one, a pop when a card or diagram lands. Quiet, under the voice."""
import subprocess
from pathlib import Path

from .schema import ROOT

FOLDER = ROOT / "assets" / "sound"
WHOOSH, HIT = ("whip", "through", "liquid", "strips", "wipe", "bars", "circle", "slide_up", "shutter", "tear", "morph", "peel", "clock", "slash", "spin"), ("punch", "pop", "glitch", "flash", "pixel", "zoom_through", "tilt", "blocks")
GAP, MOST, LEVEL = .4, 28, dict(whoosh=.3, hit=.34, pop=.26, riser=.22)


def events(plan):
    """[(seconds, kind)], in order, never two within GAP seconds."""
    found = []
    for s in plan["scenes"]:
        move = s.get("exit") or s.get("swap")
        if move in WHOOSH:
            found.append((s["end"] - .2, "whoosh"))
        elif move in HIT:
            found.append((s["end"] - .03, "hit"))
        found += [(s[k]["at"], "pop") for k in ("graphic", "broll", "visual") if k in s]
        if s.get("fullscreen") and s["end"] - s["start"] >= 2.4 and s.get("world"):
            found.append((s["start"] - .9, "riser"))  # a rise before the frame opens into another world
        if s.get("hero") and s.get("matte"):
            found.append((s["hero"][0]["at"], "hit"))  # a large word behind the speaker lands with weight
    out = []
    for t, kind in sorted(found):
        if 0 < t < plan["duration"] - .3 and (not out or t - out[-1][0] >= GAP):
            out.append((round(t, 3), kind))
    return out[:MOST]


def files(family="soft", folder=FOLDER):
    """The wav of each kind in this family; a kind the family lacks is taken from another family."""
    got = {}
    for kind in LEVEL:
        got[kind] = next((p for f in (family, "soft", "sharp", "minimal") for p in [folder / f"sfx_{f}_{kind}.wav"] if p.exists()), None)
    return got


def mix(voice, plan, out, family="soft", folder=FOLDER):
    """voice + the effects, each at its second. Returns voice unchanged when there is nothing to add."""
    wavs, marks = files(family, folder), events(plan)
    marks = [(t, k) for t, k in marks if wavs.get(k)]
    if not marks:
        return voice
    cmd, graph = ["ffmpeg", "-nostdin", "-y", "-v", "error", "-i", str(voice)], []
    for n, (t, kind) in enumerate(marks, 1):
        cmd += ["-i", str(wavs[kind])]
        graph.append(f"[{n}:a]aresample=48000,volume={LEVEL[kind]},adelay={round(t * 1000)}:all=1[s{n}]")
    graph.append("[0:a]aresample=48000[v];[v]" + "".join(f"[s{n}]" for n in range(1, len(marks) + 1)) + f"amix=inputs={len(marks) + 1}:duration=first:normalize=0,alimiter=limit=0.89:level=false[a]")
    done = subprocess.run(cmd + ["-filter_complex", ";".join(graph), "-map", "[a]", "-t", f"{plan['duration']:.3f}", "-ar", "48000", "-c:a", "pcm_s16le", str(out)], capture_output=True, text=True)
    if done.returncode:
        raise RuntimeError(done.stderr.strip()[-300:])
    return Path(out)
