"""The finishing coat on a 3D piece: light falling from above and a glow round whatever is lit.
"""
import cv2
import numpy as np


def polish(img):
    """A BGRA sprite in, the finished one out (same size)."""
    alpha = img[..., 3]
    x, y, w, h = cv2.boundingRect((alpha > 40).astype(np.uint8))
    if w < 8 or h < 8:
        return img
    rows = np.clip((np.arange(img.shape[0], dtype=np.float32) - y) / h, 0, 1)[:, None, None]
    colour = img[..., :3].astype(np.float32) * (1.05 - .22 * rows)  # brighter at the top, deeper at the foot

    lit = np.clip((img[..., :3].min(axis=2).astype(np.float32) - 236) / 18, 0, 1) * (alpha.astype(np.float32) / 255)
    glow = cv2.GaussianBlur(lit, (0, 0), 9)
    colour += glow[..., None] * np.float32((70, 48, 22))  # a cool bloom (BGR)

    a = alpha.astype(np.float32) / 255
    halo = np.clip(glow * .8, 0, .35) * (1 - a)  # light spills past the edges
    total = a + halo
    out = colour * a[..., None] + np.float32((255, 185, 110)) * halo[..., None]
    out /= np.maximum(total, 1e-3)[..., None]
    return np.dstack([np.clip(out, 0, 255), np.clip(total, 0, 1) * 255]).astype(np.uint8)
