"""A tower crane in real 3D: it picks a box up, swings it through 90 degrees and sets it down somewhere else.
The quarter turn is drawn on the ground as it happens. White and blue only, like the rest of this style.
"""
import cv2
import numpy as np

from .depth_tower import box, ease, line, poly

W, H, SS = 760, 700, 3
TILT = np.radians(34)
FROM, TO = np.radians(225), np.radians(315)  # front left to front right: a quarter turn, passing nearest us
REACH, TOP = 4.3, 5.8
WHITE, PALE, BLUE, NAVY = (255, 255, 255), (130, 195, 255), (61, 151, 245), (20, 62, 128)


class Camera:
    c, s = 1.0, 0.0  # it stands still, so the turn is easy to read

    def __init__(self, unit):
        self.unit = unit

    def at(self, p):
        x, y, z = p
        k = 26 / (26 + z * np.cos(TILT))
        return (W / 2 + x * k * self.unit) * SS, (H * .68 - (y * np.cos(TILT) + z * np.sin(TILT)) * k * self.unit) * SS, z


def smooth(since, a, b):
    x = float(np.clip((since - a) / (b - a), 0, 1))
    return x * x * (3 - 2 * x)


def on(angle, r=REACH, y=0.0):
    return r * np.cos(angle), y, r * np.sin(angle)


def arrow(img, cam, start, end, r, y, colour, thick):
    if end - start < .03:
        return
    pts = [on(a, r, y) for a in np.linspace(start, end, 30)]
    for p, q in zip(pts, pts[1:]):
        line(img, cam, p, q, colour, thick)
    a = end + .11
    poly(img, cam, [on(a, r, y), on(end - .04, r - .34, y), on(end - .04, r + .34, y)], colour)


def draw(since, long=4.0):
    """The crane `since` seconds into its line, as a BGRA sprite of W x H."""
    img = np.zeros((H * SS, W * SS, 4), np.uint8)
    t = since * 4.0 / float(np.clip(long, 3.0, 5.0))  # the moves below are laid out over four seconds
    rise = ease(t / .45)
    cam = Camera(70 * (.85 + .15 * rise))
    turn = FROM + (TO - FROM) * smooth(t, 1.35, 2.75)

    # the two landing pads and the quarter circle between them
    for angle in (FROM, TO):
        x, _, z = on(angle)
        q = ease((t - .15) / .4)
        box(img, cam, x - .95 * q, x + .95 * q, -.16, 0, z - .7 * q, z + .7 * q, PALE if angle == TO and t > 3.0 else NAVY)
        for p, r in (((-1, -1), (1, -1)), ((1, -1), (1, 1)), ((1, 1), (-1, 1)), ((-1, 1), (-1, -1))):
            line(img, cam, (x + p[0] * .95 * q, .01, z + p[1] * .7 * q), (x + r[0] * .95 * q, .01, z + r[1] * .7 * q), WHITE, 2)
    for a in np.linspace(FROM, TO, 24)[::2]:
        line(img, cam, on(a, REACH - 1.5, 0), on(a + .045, REACH - 1.5, 0), PALE, 2.5)
    arrow(img, cam, FROM, turn, REACH - 1.5, .02, WHITE, 5)

    # the mast
    h, w = TOP * rise, .34
    box(img, cam, -.8, .8, -.3, 0, -.6, .6, BLUE)
    for x, z in ((-w, w), (w, w), (-w, -w), (w, -w)):
        line(img, cam, (x, 0, z), (x, h, z), WHITE, 4)
    y = 0.0
    while y + .7 <= h:
        for a, b in (((-w, -w), (w, -w)), ((w, -w), (w, w))):
            line(img, cam, (a[0], y, a[1]), (b[0], y + .7, b[1]), PALE, 2)
            line(img, cam, (a[0], y + .7, a[1]), (b[0], y + .7, b[1]), PALE, 2)
        y += .7

    # where the hook and the box are
    low, up = .95, 3.6
    hook = TOP - 1.0 - (TOP - 1.0 - low) * smooth(t, .4, .95) + (up - low) * smooth(t, 1.0, 1.45) - (up - low) * smooth(t, 2.75, 3.3)
    hook += (TOP - 1.0 - low) * smooth(t, 3.45, 3.95)
    if t < 1.0:
        bx, by, bz = on(FROM)
    elif t < 3.35:
        bx, _, bz = on(turn)
        by = hook - low
        if 1.45 < t < 2.75:
            by += .05 * np.sin(t * 9)
    else:
        bx, by, bz = on(TO)
    hx, _, hz = on(turn)

    def load():
        q = ease((t - .25) / .35)
        if q <= 0:
            return
        by_ = by + (1 - q) * 1.2 if t < .7 else by
        half, tall = .58, .8
        box(img, cam, bx - half, bx + half, by_, by_ + tall, bz - half * .8, bz + half * .8, BLUE)
        front = bz - half * .8 - .01
        poly(img, cam, [(bx - .1, by_, front), (bx + .1, by_, front), (bx + .1, by_ + tall, front), (bx - .1, by_ + tall, front)], WHITE)
        line(img, cam, (bx - half, by_ + tall, front), (bx + half, by_ + tall, front), WHITE, 2.5)
        if 1.0 <= t < 3.35:  # the slings
            for dx in (-half, half):
                line(img, cam, (bx + dx, by_ + tall, bz), (hx, hook + .25, hz), WHITE, 2)

    def jib():
        tip, tail = on(turn, REACH + .8, h), on(turn + np.pi, 1.7, h)
        peak = (0, h + 1.0, 0)
        for dy in (0, .28):
            line(img, cam, (tail[0], h + dy, tail[2]), (tip[0], h + dy, tip[2]), WHITE, 4.5)
        steps = 12
        for i in range(steps):
            a, b = (np.array(tail) + (np.array(tip) - np.array(tail)) * k / steps for k in (i, i + 1))
            line(img, cam, tuple(a), (b[0], h + .28, b[2]), PALE, 2)
        for end in (tip, tail):
            line(img, cam, peak, (end[0], h + .28, end[2]), PALE, 2)
        line(img, cam, (0, h, 0), peak, WHITE, 4)
        x, _, z = tail
        box(img, cam, x - .42, x + .42, h - .55, h - .05, z - .35, z + .35, BLUE)  # counterweight
        box(img, cam, -.45, .45, h - .7, h - .05, -.45, .45, (236, 244, 255))  # cab
        line(img, cam, (hx, h, hz), (hx, min(h, hook + .25), hz), WHITE, 2.5)
        box(img, cam, hx - .2, hx + .2, hook + .12, hook + .42, hz - .16, hz + .16, WHITE)

    load()
    if rise > .2:
        jib()

    out = cv2.resize(img, (W * 3 // 2, H * 3 // 2), interpolation=cv2.INTER_AREA)
    solid = np.maximum(out[..., 3:].astype(np.float32), 1) / 255
    out[..., :3] = np.clip(out[..., :3] / solid, 0, 255).astype(np.uint8)
    return out
