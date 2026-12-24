"""Brightens badly lit footage. One correction for the whole video (measured on a frame per second), so the light never flickers.

Only dark video is touched, and only part of the way to normal: a gentle lift that keeps blacks black and whites white.
"""
import numpy as np

from .media import run

TARGET = 115     # a comfortable middle brightness (0-255) for the part of the picture where the speaker is
DARK = 98        # below this the video counts as badly lit
STRENGTH = .75   # how far towards TARGET
MOST = .6        # strongest correction (smaller gamma = brighter)


def gamma_for(frames):
    """frames: grey pictures. The power curve to apply (1.0 = leave the video as it is)."""
    h, w = frames.shape[1:]
    middle = float(np.median(frames[:, int(h * .15):int(h * .65), int(w * .2):int(w * .8)]))  # face and body; a bright window at the side does not count
    if middle >= DARK:
        return 1.0
    aim = middle + (TARGET - middle) * STRENGTH
    return round(float(np.clip(np.log(aim / 255) / np.log(max(middle, 8) / 255), MOST, 1.0)), 3)


def measure(video):
    raw = run(["ffmpeg", "-nostdin", "-v", "error", "-i", video, "-vf", "fps=1,scale=180:320,format=gray", "-f", "rawvideo", "-"])
    frames = np.frombuffer(raw, np.uint8)
    return gamma_for(frames[:len(frames) // 57600 * 57600].reshape(-1, 320, 180)) if len(frames) >= 57600 else 1.0


def curve(gamma):
    """Lookup table for cv2.LUT."""
    return np.uint8(np.clip((np.arange(256) / 255) ** gamma * 255 + .5, 0, 255))
