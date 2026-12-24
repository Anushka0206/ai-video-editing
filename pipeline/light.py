"""Brightens badly lit footage. One correction for the whole video (measured on a frame per second), so the light never flickers.

Only dark video is touched, and only part of the way to normal: a gentle lift that keeps blacks black and whites white.
"""
import cv2
import numpy as np

from .media import run

TARGET = 128     # a comfortable middle brightness (0-255) for the part of the picture where the speaker is
DARK = 112       # below this the video counts as badly lit
STRENGTH = .55   # how far towards TARGET
MOST = .6        # strongest correction (smaller gamma = brighter)
BRIGHT = 165     # above this the video counts as washed out
LEAST = 1.2      # strongest toning down
WHITE = 240      # highlights are not lifted past this


def gamma_for(frames):
    """frames: grey pictures. The power curve to apply (1.0 = leave the video as it is)."""
    h, w = frames.shape[1:]
    part = frames[:, int(h * .15):int(h * .65), int(w * .2):int(w * .8)]  # face and body; a bright window at the side does not count
    middle, top = float(np.median(part)), float(np.percentile(part, 98))
    if DARK <= middle <= BRIGHT:
        return 1.0  # already natural
    if middle > BRIGHT:  # washed out: brought down a little
        return round(float(min(LEAST, np.log((middle + (BRIGHT - middle) * STRENGTH) / 255) / np.log(middle / 255))), 3)
    aim = middle + (TARGET - middle) * STRENGTH
    gamma = np.log(aim / 255) / np.log(max(middle, 8) / 255)
    # the lightest things (shirt, paper) must not burn out into flat white
    floor = np.log(WHITE / 255) / np.log(max(top, 1) / 255) if top < WHITE else .85
    return round(float(np.clip(max(gamma, floor), MOST, 1.0)), 3)

def measure(video):
    raw = run(["ffmpeg", "-nostdin", "-v", "error", "-i", video, "-vf", "fps=1,scale=180:320,format=gray", "-f", "rawvideo", "-"])
    frames = np.frombuffer(raw, np.uint8)
    return gamma_for(frames[:len(frames) // 57600 * 57600].reshape(-1, 320, 180)) if len(frames) >= 57600 else 1.0


def balance_for(frames):
    """frames: BGR pictures. -> (blue, green, red) gains that take most of a yellow/orange room light out, or None.
    Judged on the pale parts (shirt, wall, paper): skin and coloured things are left out, so they are not "corrected" to grey."""
    pixels = frames.reshape(-1, 3).astype(np.float32)
    high, low = pixels.max(1), pixels.min(1)
    pale = pixels[(high > 50) & (high < 235) & (high - low < high * .45)]
    if len(pale) < len(pixels) * .03:
        return None
    b, g, r = pale.mean(0)
    if r < b * 1.08:  # not warm: leave the colours alone
        return None
    return tuple(round(float(np.clip(((b + g + r) / 3 / max(c, 1)) ** .7, .85, 1.18)), 3) for c in (b, g, r))


ORANGE = (5, 35)  # OpenCV hues of orange to yellow
RICH = 132        # skin and walls more saturated than this look yellow


def calm_for(frames):
    """frames: BGR pictures. -> how much of its saturation orange-yellow keeps (1.0 = all). For warm light that paints the face."""
    h, w = frames.shape[1:3]
    part = frames[:, int(h * .15):int(h * .85), int(w * .2):int(w * .8)]
    hsv = cv2.cvtColor(part.reshape(1, -1, 3), cv2.COLOR_BGR2HSV)[0]
    warm = hsv[(hsv[:, 0] >= ORANGE[0]) & (hsv[:, 0] <= ORANGE[1]) & (hsv[:, 2] > 40) & (hsv[:, 1] > 50), 1]
    if len(warm) < len(hsv) * .02 or np.median(warm) <= RICH:
        return 1.0
    return round(max(.68, float(RICH / np.median(warm))), 3)


def calm(frame, keep):
    """The same picture with orange-yellow less saturated; other colours (blue, green, red) stay."""
    hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
    hue = np.arange(256)
    weight = np.clip(np.minimum(hue - (ORANGE[0] - 5), (ORANGE[1] + 8) - hue) / 6, 0, 1)  # soft edges, so no patches
    share = cv2.LUT(hsv[..., 0], np.uint8(weight * 255))
    less = cv2.LUT(hsv[..., 1], np.uint8(np.arange(256) * keep))
    hsv[..., 1] = hsv[..., 1] - cv2.multiply(hsv[..., 1] - less, share, scale=1 / 255)
    return cv2.cvtColor(hsv, cv2.COLOR_HSV2BGR)


def colour(video):
    """-> (white balance gains or None, saturation kept in orange-yellow)"""
    raw = run(["ffmpeg", "-nostdin", "-v", "error", "-i", video, "-vf", "fps=1,scale=180:320", "-pix_fmt", "bgr24", "-f", "rawvideo", "-"])
    frames = np.frombuffer(raw, np.uint8)
    if len(frames) < 172800:
        return None, 1.0
    frames = frames[:len(frames) // 172800 * 172800].reshape(-1, 320, 180, 3)
    return balance_for(frames), calm_for(frames)


def curve(gamma):
    """Lookup table for cv2.LUT."""
    return np.uint8(np.clip((np.arange(256) / 255) ** gamma * 255 + .5, 0, 255))
