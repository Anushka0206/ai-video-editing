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


def outline(img, alpha, colour, amount, px=7, until=None, gap=0, march=None):
    """A sticker line around the speaker. colour is BGR, amount 0..1. until=(y0, y1): the line fades out between these heights, because the cutout is unsure where legs meet furniture.
    gap leaves room between speaker and line; march (pixels moved so far) breaks the line into dashes that walk."""
    disc = lambda r: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))
    inner = cv2.dilate(alpha, disc(gap)) if gap else alpha
    ring = np.clip(cv2.dilate(alpha, disc(gap + px)) - inner, 0, 1)[..., None] * amount
    if march is not None:
        yy, xx = np.ogrid[0:img.shape[0], 0:img.shape[1]]
        ring = ring * (((xx + yy + int(march)) % 64) < 38)[..., None]
    if until:
        ring = ring * np.clip((until[1] - np.arange(img.shape[0], dtype=np.float32)) / max(1, until[1] - until[0]), 0, 1)[:, None, None]
    return (img + (np.float32(colour) - img) * ring).astype(np.uint8)


def tiny(img, alpha, ground, scale, amount):
    """tiny_speaker_big_word: the speaker alone, small, standing on the bottom edge at the right of a plain ground. amount 0..1 lets them rise into place."""
    h, w = img.shape[:2]
    left = w * (1 - scale)  # flush right: there the edge of the source is the edge of the picture
    m = np.float32([[scale, 0, left], [0, scale, h * (1 - scale) + (1 - amount) * 160]])
    fade = np.clip(np.arange(w, dtype=np.float32) / (w * .16), 0, 1)  # where the source frame cut the shoulder, no hard straight edge
    crown = np.clip(np.arange(h, dtype=np.float32) / (h * .05), 0, 1)  # the same for hair that left the top of the source
    a = cv2.warpAffine(alpha * fade[None] * crown[:, None], m, (w, h))[..., None]
    return (ground + (cv2.warpAffine(img, m, (w, h)).astype(np.float32) - ground) * a).astype(np.uint8)


def collage(img, box, amount, border=12, zoom=1.6, floor=None, colour=False):
    """face_collage: the picture turns grey, and the speaker's eyes and mouth are pasted over it as enlarged colour pieces.
    box = the face (x0, y0, x1, y1) in this picture; amount 0..1 pops the pieces in; floor = the pieces stay above this height (the captions)."""
    H, W = img.shape[:2]
    x0, y0, x1, y1 = box
    wide, tall_ = x1 - x0, y1 - y0
    out = (img.astype(np.float32) * (1 - .4 * min(1.0, amount * 2))).astype(np.uint8) if colour else grey(img, min(1.0, amount * 2))  # colour: the picture only dims, as in the barsol reels
    floor = floor or H - 24
    # (height on the face, part of the face width, part of its height, where the piece goes, widest it may be, lean)
    for at_, part_w, part_h, (px, py), most, lean in ((.38, .86, .22, ((x0 + x1) / 2 - wide * .28, y0 - tall_ * .28), .7, -4), (.78, .56, .2, ((x0 + x1) / 2 + wide * .34, y1 + tall_ * .2), .46, 5)):
        cx, cy = (x0 + x1) / 2, y0 + at_ * tall_
        cw, ch = max(8, round(wide * part_w)), max(8, round(tall_ * part_h))
        crop = cv2.getRectSubPix(img, (cw, ch), (float(cx), float(cy)))
        k = min(zoom, W * most / cw) * min(1.0, amount)
        if k < .05:
            continue
        piece = cv2.resize(crop, (max(1, round(cw * k)), max(1, round(ch * k))), interpolation=cv2.INTER_CUBIC)
        piece = cv2.copyMakeBorder(piece, border, border, border, border, cv2.BORDER_CONSTANT, value=(255, 255, 255))
        ph, pw = piece.shape[:2]
        px = min(max(px, pw / 2 + 24), W - pw / 2 - 24)
        py = min(max(py, 230 + ph / 2), floor - ph / 2 - 20)
        m = cv2.getRotationMatrix2D((pw / 2, ph / 2), lean, 1)
        m[:, 2] += (px - pw / 2, py - ph / 2)
        mask = cv2.warpAffine(np.full((ph, pw), 255, np.uint8), m, (W, H), flags=cv2.INTER_LINEAR)
        shadow = cv2.GaussianBlur(np.roll(mask, (18, 12), (0, 1)), (0, 0), 14).astype(np.float32)[..., None] / 255 * .45
        out = (out * (1 - shadow)).astype(np.float32)
        a = mask.astype(np.float32)[..., None] / 255
        out = (out + (cv2.warpAffine(piece, m, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE) - out) * a).astype(np.uint8)
    return out


def grey(img, amount):
    """Black and white with a little more contrast, mixed in by amount 0..1."""
    g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY).astype(np.float32)
    g = np.clip((g - 128) * 1.12 + 128, 0, 255).astype(np.uint8)
    return cv2.addWeighted(img, 1 - amount, cv2.merge([g, g, g]), amount, 0)
