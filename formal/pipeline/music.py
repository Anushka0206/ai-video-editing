"""Background music that matches what is being said, kept well under the voice.

The AI names the mood of the talk; a track of that mood is taken from assets/music/<mood>/ (put any mp3 or wav there).
When a folder is empty, a simple built-in track is used. Tracks that need a credit are listed in assets/music/credits.json.
"""
import json
import random

from . import ai_director
from .media import run
from .schema import ROOT, read_json, write_json

FOLDER = ROOT / "assets" / "music"
LAST = ROOT.parent / "output" / "formal" / "music_history.json"
MOODS = dict(motivational="drive_minor", peaceful="calm_minor", upbeat="upbeat_major", serious="urgent_minor", warm="warm_major")  # mood -> built-in track

SYSTEM = """You choose background music for a short talking video. Read what is said and answer JSON {"mood": "..."} with one of:
motivational (pushing the viewer to act, ambition, fitness, business drive), peaceful (quiet, simple, reflective, explaining gently),
upbeat (fun, announcements, demos, tips), serious (problems, warnings, news), warm (personal stories, gratitude, family)."""


def mood_of(words, cfg=None, call=ai_director.call_api):
    """words: the text of every spoken word. "warm" suits most talk when the AI cannot be asked."""
    if cfg:
        try:
            mood = json.loads(call(" ".join(words)[:6000], cfg, system=SYSTEM)).get("mood")
            if mood in MOODS:
                return mood
        except Exception as e:  # the video must still be made
            print(f"        music: the AI could not name the mood ({e})")
    return "warm"


def pick(mood, folder=FOLDER):
    """A track of this mood, not the one used last time when there is a choice."""
    tracks = sorted(p for p in (folder / mood).glob("*") if p.suffix.lower() in (".mp3", ".wav", ".m4a", ".ogg"))
    if not tracks:
        return ROOT / "assets" / "sound" / f"music_{MOODS[mood]}.wav"
    used = read_json(LAST) if LAST.exists() else []
    choice = random.choice([t for t in tracks if t.name not in used[-max(1, len(tracks) - 1):]] or tracks)
    LAST.parent.mkdir(exist_ok=True)
    write_json(LAST, (used + [choice.name])[-20:])
    return choice


def credit(track, folder=FOLDER):
    notes = folder / "credits.json"
    return read_json(notes).get(track.name) if notes.exists() else None


def mix(voice, track, out, duration):
    """voice (already cleaned, moderate loudness) + the track looped under it: quieter while someone speaks, faded at both ends."""
    fade = max(0, duration - 1.8)
    graph = (f"[1:a]aresample=48000,loudnorm=I=-32:TP=-9:LRA=7,aresample=48000,afade=t=in:d=0.8,afade=t=out:st={fade:.2f}:d=1.8[m];"
             "[0:a]aresample=48000,asplit=2[v][key];"
             "[m][key]sidechaincompress=threshold=0.02:ratio=6:attack=40:release=500[d];"
             "[v][d]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.89:level=false[a]")
    run(["ffmpeg", "-nostdin", "-y", "-v", "error", "-i", voice, "-stream_loop", "-1", "-i", track, "-filter_complex", graph,
         "-map", "[a]", "-t", f"{duration:.3f}", "-ar", "48000", "-c:a", "pcm_s16le", out])
    return out
