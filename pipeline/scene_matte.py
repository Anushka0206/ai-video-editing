"""Scene mode, cutout: which pixels are the speaker, so graphics can stand behind them (giant words, numbers, the paper ground).
The models are the ones of pipeline.segment; here they run on the finished speaker frame, only in the seconds that need it."""
import importlib.util

import cv2
import numpy as np

from .schema import ROOT, read_json


def config():
    return read_json(ROOT / "config" / "segment.json")


def ready(name, cfg):
    if name == "mediapipe":
        return importlib.util.find_spec("mediapipe") is not None
    return name in cfg and (ROOT / cfg[name]["path"]).exists() and importlib.util.find_spec("onnxruntime") is not None


def available(model=None):
    """Name of the cutout model scene mode will use, or None: then the templates that need a cutout are not offered."""
    cfg = config()
    return next((n for n in ([model] if model else cfg.get("scene_order", cfg["order"])) if ready(n, cfg)), None)


class Matte:
    """matte(frame) -> float32 alpha of the same size, 1 where the speaker is. Smoothed over time so the edge does not flicker."""

    def __init__(self, name, predict=None, scale=.5):
        self.cfg, self.scale, self.old, self.name = config(), scale, None, name
        if predict is None:
            from . import segment
            predict, _ = segment.load(name, self.cfg)
        self.predict = predict

    def reset(self):
        self.old = None

    def __call__(self, bgr):
        h, w = bgr.shape[:2]
        small = cv2.resize(bgr, (round(w * self.scale), round(h * self.scale)), interpolation=cv2.INTER_AREA)
        a = np.clip(np.asarray(self.predict(cv2.cvtColor(small, cv2.COLOR_BGR2RGB)), np.float32), 0, 1)
        if self.name == "mediapipe":  # its matte has faint patches on furniture and a soft edge: keep what it is sure of, and only the speaker's own shape
            a = np.clip((a - .4) / .3, 0, 1)
            a = a * a * (3 - 2 * a)
            n, ids, stats, _ = cv2.connectedComponentsWithStats((a > .5).astype(np.uint8))
            if n > 2:
                a = a * (ids == 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA])))
            solid = np.pad((a > .5).astype(np.uint8), 1)  # holes inside the speaker (a white shirt, a microphone) belong to the speaker
            outside = solid.copy()
            cv2.floodFill(outside, None, (0, 0), 2)
            a = np.maximum(a, (outside[1:-1, 1:-1] == 0).astype(np.float32))
        if self.old is not None and self.old.shape == a.shape:  # hold on to the last matte where little changed
            a += self.cfg["temporal"] * np.exp(-np.abs(a - self.old) / self.cfg["alpha_delta"]) * (self.old - a)
        self.old = a
        return cv2.GaussianBlur(cv2.resize(a, (w, h), interpolation=cv2.INTER_LINEAR), (0, 0), 1.2)


def under(img, back, alpha):
    """The back layer (BGRA) between the room and the speaker: it shows only where the speaker is not."""
    a = back[..., 3:].astype(np.float32) / 255 * (1 - alpha[..., None])
    return (img + (back[..., :3].astype(np.float32) - img) * a).astype(np.uint8)


def clones(img, plain, alpha, face, amount):
    """clone_trio: two smaller, greyed copies of the speaker stand left and right behind them. plain is the picture before anything was put behind the speaker; amount 0..1 slides the copies out."""
    h, w = img.shape[:2]
    out, k = img.astype(np.float32), .8
    dull = cv2.addWeighted(plain, .3, cv2.cvtColor(cv2.cvtColor(plain, cv2.COLOR_BGR2GRAY), cv2.COLOR_GRAY2BGR), .5, 0)
    k = .7
    for side in (-1, 1):
        m = np.float32([[k, 0, face["x"] * (1 - k) + side * amount * w * .33], [0, k, face["y"] * (1 - k) + 36]])  # smaller, their heads beside the speaker's head
        out += (cv2.warpAffine(dull, m, (w, h)).astype(np.float32) - out) * cv2.warpAffine(alpha, m, (w, h))[..., None]
    return (out + (img.astype(np.float32) - out) * alpha[..., None]).astype(np.uint8)


def outline(img, alpha, colour, amount, px=7, until=None):
    """A sticker line around the speaker. colour is BGR, amount 0..1. until=(y0, y1): the line fades out between these heights, because the cutout is unsure where legs meet furniture."""
    ring = np.clip(cv2.dilate(alpha, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * px + 1, 2 * px + 1))) - alpha, 0, 1)[..., None] * amount
    if until:
        ring = ring * np.clip((until[1] - np.arange(img.shape[0], dtype=np.float32)) / max(1, until[1] - until[0]), 0, 1)[:, None, None]
    return (img + (np.float32(colour) - img) * ring).astype(np.uint8)


def grey(img, amount):
    """Black and white with a little more contrast, mixed in by amount 0..1."""
    g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY).astype(np.float32)
    g = np.clip((g - 128) * 1.12 + 128, 0, 255).astype(np.uint8)
    return cv2.addWeighted(img, 1 - amount, cv2.merge([g, g, g]), amount, 0)
