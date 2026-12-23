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
        self.cfg, self.scale, self.old = config(), scale, None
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
        if self.old is not None and self.old.shape == a.shape:  # hold on to the last matte where little changed
            a += self.cfg["temporal"] * np.exp(-np.abs(a - self.old) / self.cfg["alpha_delta"]) * (self.old - a)
        self.old = a
        return cv2.GaussianBlur(cv2.resize(a, (w, h), interpolation=cv2.INTER_LINEAR), (0, 0), 1.2)


def under(img, back, alpha):
    """The back layer (BGRA) between the room and the speaker: it shows only where the speaker is not."""
    a = back[..., 3:].astype(np.float32) / 255 * (1 - alpha[..., None])
    return (img + (back[..., :3].astype(np.float32) - img) * a).astype(np.uint8)


def outline(img, alpha, colour, amount, px=7):
    """A sticker line around the speaker. colour is BGR, amount 0..1."""
    ring = np.clip(cv2.dilate(alpha, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * px + 1, 2 * px + 1))) - alpha, 0, 1)[..., None] * amount
    return (img + (np.float32(colour) - img) * ring).astype(np.uint8)


def grey(img, amount):
    """Black and white with a little more contrast, mixed in by amount 0..1."""
    g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY).astype(np.float32)
    g = np.clip((g - 128) * 1.12 + 128, 0, 255).astype(np.uint8)
    return cv2.addWeighted(img, 1 - amount, cv2.merge([g, g, g]), amount, 0)
