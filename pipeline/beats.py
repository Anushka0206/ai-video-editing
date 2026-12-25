"""The beats of a music track, so scene changes can land on them. Plain numpy: onset strength, then the most regular pulse."""
import subprocess

import numpy as np

RATE, HOP, SIZE = 22050, 512, 1024


def pulse(samples):
    """Beat times in seconds of mono samples at RATE, [] when there is no steady pulse to be found."""
    if len(samples) < RATE * 4:
        return []
    frames = np.lib.stride_tricks.sliding_window_view(samples, SIZE)[::HOP]
    spectrum = np.log1p(np.abs(np.fft.rfft(frames * np.hanning(SIZE), axis=1)))
    onset = np.maximum(0, np.diff(spectrum, axis=0)).sum(1)  # how much new sound starts in each frame
    onset = np.maximum(0, onset - np.convolve(onset, np.ones(16) / 16, "same"))
    if onset.max() <= 0:
        return []
    per_second = RATE / HOP
    lags = np.arange(int(per_second * 60 / 180), int(per_second * 60 / 70) + 1)  # 70 to 180 beats a minute
    strength = np.array([np.dot(onset[:-k], onset[k:]) / (len(onset) - k) for k in lags])
    lag = int(lags[np.argmax(strength)])
    # the beat length is rarely a whole number of frames: refine it, then find where the first beat falls
    best = max(((onset[np.round(np.arange(start, len(onset) - 1, step)).astype(int)].mean(), step, start)
                for step in np.arange(lag - .5, lag + .51, .05) for start in np.arange(0, step, 1.0)), key=lambda x: x[0])
    _, step, start = best
    return [round(float((i + 1) * HOP + SIZE / 2) / RATE, 3) for i in np.arange(start, len(onset), step)]


def find(track, duration):
    """Beat times over `duration` seconds, with the track repeated as the export repeats it."""
    done = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-i", str(track), "-ac", "1", "-ar", str(RATE), "-f", "f32le", "-"], capture_output=True)
    if done.returncode:
        raise RuntimeError(done.stderr.decode(errors="replace").strip() or "the music could not be read")
    samples = np.frombuffer(done.stdout, np.float32)
    if not len(samples):
        return []
    need = int(duration * RATE) + 1
    looped = np.tile(samples, need // len(samples) + 1)[:need]
    return [t for t in pulse(looped) if t <= duration]
