"""Cleans the speaker's voice for the final video. Timing is not changed, so captions stay in step.

Noise removal uses DeepFilterNet (tools/deep-filter.exe) when it is there, else FFmpeg's own denoiser.
It reduces steady noise and hum, repairs clipped peaks, softens harsh "s" sounds, evens out the level and sets a moderate loudness.
"""
from .media import run
from .schema import ROOT

DEEP = ROOT / "tools" / "deep-filter.exe"

# a quiet recording is brought up first: the noise tool takes a very quiet voice for noise and erases it
REPAIR = "highpass=f=75,adeclip,dynaudnorm=f=200:g=11:p=0.9:m=20"
KEEP = 20        # dB: the most the noise tool may take away, so speech is never wiped out
DENOISE = "afftdn=nr=14:nf=-32:tn=1"
POLISH = ("deesser=i=0.35,equalizer=f=250:t=q:w=1:g=-2,equalizer=f=3200:t=q:w=1.2:g=2.5,"
          "acompressor=threshold=-20dB:ratio=2.5:attack=8:release=160:makeup=2,loudnorm=I=-16:TP=-1.5:LRA=9,aresample=48000")


def convert(source, target, filters):
    run(["ffmpeg", "-nostdin", "-y", "-v", "error", "-i", source, "-map", "0:a:0", "-af", filters, "-ar", "48000", "-c:a", "pcm_s16le", target])


def enhance(video, folder):
    """A cleaned WAV of the video's sound, in folder."""
    out = folder / "voice_clean.wav"
    if DEEP.exists():
        raw, deep = folder / "voice_raw.wav", folder / "deep"
        convert(video, raw, REPAIR)
        run([DEEP, "-D", "-a", str(KEEP), "-o", deep, raw])
        convert(deep / raw.name, out, POLISH)
    else:
        convert(video, out, f"{REPAIR},{DENOISE},{POLISH}")
    return out
