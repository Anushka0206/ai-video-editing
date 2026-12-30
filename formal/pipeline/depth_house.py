"""A bungalow built while you watch, in real 3D: the plinth, the walls rising, an upper floor, a pitched roof coming
down, then the windows light up. White and blue only, like the rest of this style.
"""
import cv2
import numpy as np

from .depth_tower import box, ease, line, poly, shade

W, H, SS = 900, 640, 3
TILT = np.radians(17)


class Camera:
    def __init__(self, yaw, unit):
        self.c, self.s, self.unit = np.cos(yaw), np.sin(yaw), unit

    def at(self, p):
        x, y, z = p
        x, z = x * self.c - z * self.s, x * self.s + z * self.c
        k = 30 / (30 + z)
        return (W / 2 + x * k * self.unit) * SS, (H * .8 - (y * np.cos(TILT) + z * np.sin(TILT)) * k * self.unit) * SS, z


def back(x):  # overshoots a little before it settles
    x = float(np.clip(x, 0, 1)) - 1
    return 1 + x * x * (2.7 * x + 1.7)


def draw(since):
    """The house `since` seconds into its line, as a BGRA sprite of W x H."""
    img = np.zeros((H * SS, W * SS, 4), np.uint8)
    cam = Camera(.42 + .07 * since, 86 * (.85 + .15 * back(since / .5)))
    wall, glass, warm, roof, trim = (238, 244, 252), (40, 104, 196), (214, 236, 255), (47, 128, 228), (20, 62, 128)

    def window(front, a, b, y0, y1, at, when, lit):
        q = back((since - when) / .35)
        if q <= 0:
            return
        mid, half, ym, hh = (a + b) / 2, (b - a) / 2 * q, (y0 + y1) / 2, (y1 - y0) / 2 * q
        P = (lambda u, v: (u, v, at - .02)) if front else (lambda u, v: (at - .02, v, u))
        for grow, colour in ((.07, (255, 255, 255)), (0, warm if since > lit else glass)):
            g = grow * q
            poly(img, cam, [P(mid - half - g, ym - hh - g), P(mid + half + g, ym - hh - g), P(mid + half + g, ym + hh + g), P(mid - half - g, ym + hh + g)], colour)
        line(img, cam, P(mid, ym - hh), P(mid, ym + hh), trim, 1.6)

    q = back(since / .45)
    box(img, cam, -4.2 * q, 4.2 * q, -.45, -.2, -2.9 * q, 2.9 * q, (36, 92, 170))
    box(img, cam, -3.5 * q, 3.5 * q, -.2, 0, -2.2 * q, 2.2 * q, (208, 222, 240))

    low = 1.7 * ease((since - .3) / .7)
    if low > .02:
        box(img, cam, -3.0, 3.0, 0, low, -1.7, 1.7, wall)
    if low > 1.6:
        box(img, cam, -3.15, 3.15, low, low + .16, -1.85, 1.85, roof)
        for k, (a, b) in enumerate(((-.35, .75), (1.25, 2.55))):
            window(True, a, b, .35, 1.3, -1.7, 1.0 + .1 * k, 2.6 + .12 * k)
        window(False, -1.0, .6, .35, 1.3, -3.0, 1.15, 2.75)
        q = back((since - 1.05) / .35)  # the door
        if q > 0:
            poly(img, cam, [(-2.25, 0, -1.72), (-1.25, 0, -1.72), (-1.25, 1.35 * q, -1.72), (-2.25, 1.35 * q, -1.72)], trim)
            line(img, cam, (-1.45, .6, -1.74), (-1.45, .75, -1.74), (255, 255, 255), 3)

    up = 1.55 * ease((since - 1.05) / .65)
    y = 1.86
    if up > .02:
        box(img, cam, -3.0, .9, y, y + up, -1.45, 1.45, wall)
    if up > 1.45:
        window(True, -2.55, -1.35, y + .3, y + 1.2, -1.45, 1.75, 2.9)
        window(True, -.75, .45, y + .3, y + 1.2, -1.45, 1.85, 3.0)
        window(False, -.7, .6, y + .3, y + 1.2, -3.0, 1.95, 3.1)
        rail = ease((since - 1.8) / .4)  # a terrace beside the upper floor
        for x in np.linspace(1.0, 3.0, 9):
            line(img, cam, (x, y, -1.75), (x, y + .5 * rail, -1.75), (255, 255, 255), 2)
        line(img, cam, (1.0, y + .5 * rail, -1.75), (3.0, y + .5 * rail, -1.75), (255, 255, 255), 3.5)

    drop = back((since - 1.8) / .5)  # the roof comes down on it
    if since > 1.8:
        eave = y + 1.55 + (1 - min(drop, 1.04)) * 2.2
        top, x0, x1, d = eave + 1.15, -3.3, 1.2, 1.75
        poly(img, cam, [(x0, eave, d), (x1, eave, d), (x1, top, 0), (x0, top, 0)], shade((32, 92, 176), (0, .8, .6), cam))
        poly(img, cam, [(-3.0, eave, -1.45), (-3.0, top - .2, 0), (-3.0, eave, 1.45)], shade(wall, (-1, 0, 0), cam))
        poly(img, cam, [(x0, eave, -d), (x1, eave, -d), (x1, top, 0), (x0, top, 0)], shade(roof, (0, .8, -.6), cam))
        line(img, cam, (x0, top, 0), (x1, top, 0), (255, 255, 255), 3.5)
        line(img, cam, (x0, eave, -d), (x1, eave, -d), (255, 255, 255), 2.5)
        line(img, cam, (x0, eave, -d), (x0, top, 0), (255, 255, 255), 2.5)

    for k, (x, z) in enumerate(((-3.8, -2.1), (3.75, -1.9), (3.9, .8))):  # trees spring up round it
        q = back((since - 1.5 - .15 * k) / .4)
        if q <= 0:
            continue
        line(img, cam, (x, -.2, z), (x, .5 * q, z), (255, 255, 255), 4)
        px, py, _ = cam.at((x, .95 * q, z))
        r = int(.46 * cam.unit * q * SS)
        cv2.circle(img, (int(px), int(py)), max(1, r), (228, 130, 58, 255), -1, cv2.LINE_AA)
        cv2.circle(img, (int(px - r * .25), int(py - r * .25)), max(1, int(r * .55)), (255, 180, 110, 255), -1, cv2.LINE_AA)

    out = cv2.resize(img, (W * 3 // 2, H * 3 // 2), interpolation=cv2.INTER_AREA)
    solid = np.maximum(out[..., 3:].astype(np.float32), 1) / 255
    out[..., :3] = np.clip(out[..., :3] / solid, 0, 255).astype(np.uint8)
    return out
