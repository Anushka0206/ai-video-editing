"""A plot of land in real 3D that turns once all the way round: the ground rises, its boundary draws itself in light,
survey posts stand up at the corners and a pin drops on it. White and blue only, like the rest of this style.
"""
import cv2
import numpy as np

W, H, SS = 620, 520, 3  # the sprite, and how much larger it is drawn before being scaled down
TILT = np.radians(31)  # how far we look down on it
CORNERS = [(-3.3, -2.2), (2.7, -2.6), (3.4, 1.9), (-2.8, 2.5)]  # no plot is a perfect square
LIGHT = np.array((-.5, -.6))


def ease(x):
    x = float(np.clip(x, 0, 1))
    return 1 - (1 - x) ** 3


def back(x):  # overshoots a little before it settles
    x = float(np.clip(x, 0, 1)) - 1
    return 1 + x * x * (2.7 * x + 1.7)


def draw(since, long=4.0):
    """The plot `since` seconds into its line, as a BGRA sprite of W x H; one full turn takes `long` seconds."""
    img = np.zeros((H * SS, W * SS, 4), np.uint8)
    turn = 2 * np.pi * since / max(long, 2.5) + .5
    c, s = np.cos(turn), np.sin(turn)
    unit = 66 * (.72 + .28 * back(since / .5))

    def at(x, y, z):
        x, z = x * c - z * s, x * s + z * c
        k = 26 / (26 + z * np.cos(TILT))
        return int((W / 2 + x * k * unit) * SS), int((H * .66 - (y * np.cos(TILT) + z * np.sin(TILT)) * k * unit) * SS)

    def paint(colour, alpha=255):
        return int(colour[2]), int(colour[1]), int(colour[0]), int(alpha)

    def fill(points, colour, alpha=255):
        pts = np.array([at(*p) for p in points], np.int32)
        if alpha >= 255:
            cv2.fillConvexPoly(img, pts, paint(colour), cv2.LINE_AA)
            return
        layer = img.copy()
        cv2.fillConvexPoly(layer, pts, paint(colour), cv2.LINE_AA)
        cv2.addWeighted(layer, alpha / 255, img, 1 - alpha / 255, 0, img)

    def line(a, b, colour, thick=1.0, alpha=255):
        cv2.line(img, at(*a), at(*b), paint(colour, alpha), max(1, int(thick * SS)), cv2.LINE_AA)

    # the ring under it, with an arrow that runs round
    ring = [(4.3 * np.cos(a), -.9, 4.3 * np.sin(a)) for a in np.linspace(0, 2 * np.pi, 97)]
    shown = int(96 * ease(since / .8))
    for i in range(shown):
        if i % 4 < 3:
            line(ring[i], ring[i + 1], (130, 195, 255), 1.6, 210)
    if shown > 8:
        head = -turn * 1.6
        tip = lambda a, r: (r * np.cos(a), -.9, r * np.sin(a))
        fill([tip(head + .2, 4.3), tip(head, 3.95), tip(head, 4.65)], (255, 255, 255))

    # the block of ground: sides that face us, farthest first, then the top
    deep = .75
    sides = []
    for (ax, az), (bx, bz) in zip(CORNERS, CORNERS[1:] + CORNERS[:1]):
        n = np.array((bz - az, ax - bx))
        n = n / np.linalg.norm(n)
        nx, nz = n[0] * c - n[1] * s, n[0] * s + n[1] * c
        if nz < .02:
            sides.append(((ax + bx) * s / 2 + (az + bz) * c / 2, ax, az, bx, bz, max(0.0, float(np.array((nx, nz)) @ LIGHT))))
    for _, ax, az, bx, bz, lit in sorted(sides, reverse=True):
        for top, low, colour in ((0, -.22, (70, 150, 236)), (-.22, -deep, (20, 62, 128))):
            fill([(ax, low, az), (bx, low, bz), (bx, top, bz), (ax, top, az)], [v * (.6 + .55 * lit) for v in colour])
    top = [(x, 0, z) for x, z in CORNERS]
    fill(top, (38, 104, 190))

    a, b, d, e = (np.array(p, float) for p in (CORNERS[0], CORNERS[1], CORNERS[2], CORNERS[3]))
    on = lambda u, v: ((a + (b - a) * u) * (1 - v) + (e + (d - e) * u) * v)
    grid = ease((since - .3) / .7)
    for i in range(1, 6):
        for p, q in ((on(i / 6, 0), on(i / 6, grid)), (on(0, i / 6), on(grid, i / 6))):
            line((p[0], .01, p[1]), (q[0], .01, q[1]), (150, 205, 255), .8, 255)

    lit = ease((since - .7) / .7)  # the marked part of the plot fills with light
    if lit > 0:
        inner = [on(u, v) for u, v in ((.12, .14), (.88, .14), (.88, .86), (.12, .86))]
        fill([(p[0], .03, p[1]) for p in inner], (120, 190, 255), 150 * lit)
        for p, q in zip(inner, inner[1:] + inner[:1]):
            for k in range(0, 10, 2):
                u, v = p + (q - p) * k / 10, p + (q - p) * (k + 1) / 10
                line((u[0], .05, u[1]), (v[0], .05, v[1]), (255, 255, 255), 1.6)

    run = ease((since - .25) / 1.0) * 4  # the boundary draws itself
    for i, (p, q) in enumerate(zip(top, top[1:] + top[:1])):
        part = min(1.0, run - i)
        if part > 0:
            end = tuple(np.array(p) + (np.array(q) - np.array(p)) * part)
            line(p, end, (120, 190, 255), 8, 255)
            line(p, end, (255, 255, 255), 3.6, 255)

    far = sorted(range(4), key=lambda i: -(CORNERS[i][0] * s + CORNERS[i][1] * c))
    post = lambda i: back((since - .55 - .14 * i) / .45)
    half = lambda front: [i for i in far if ((CORNERS[i][0] * s + CORNERS[i][1] * c) < 0) == front]

    def posts(which):
        for i in which:
            h = post(i)
            if h <= 0:
                continue
            x, z = CORNERS[i]
            line((x, 0, z), (x, 1.05 * h, z), (255, 255, 255), 4.5)
            cv2.circle(img, at(x, 1.05 * h, z), int(10 * SS), paint((61, 151, 245)), -1, cv2.LINE_AA)
            cv2.circle(img, at(x, 1.05 * h, z), int(10 * SS), paint((255, 255, 255)), int(2.5 * SS), cv2.LINE_AA)

    posts(half(False))
    drop = back((since - 1.1) / .55)
    if since > 1.1:
        for k in range(2):  # rings spreading from where the pin lands
            q = ((since - 1.5) * .8 + k * .5) % 1
            if since > 1.5:
                pts = np.array([at(1.5 * q * np.cos(t), .06, 1.5 * q * np.sin(t)) for t in np.linspace(0, 2 * np.pi, 48)], np.int32)
                cv2.polylines(img, [pts], True, paint([120 + 135 * (1 - q), 190 + 65 * (1 - q), 255]), int(2 * SS), cv2.LINE_AA)
        x, y = at(0, 2.1 + (1 - drop) * 3 + .12 * np.sin(since * 4), 0)
        foot, r = at(0, .06, 0), 36 * SS
        cv2.line(img, (x, y), foot, paint((255, 255, 255), 200), SS, cv2.LINE_AA)
        cv2.fillConvexPoly(img, np.array([(x - int(r * .86), y + r // 2), (x + int(r * .86), y + r // 2), (x, y + int(r * 2.1))], np.int32),
                           paint((255, 255, 255)), cv2.LINE_AA)
        cv2.circle(img, (x, y), r, paint((255, 255, 255)), -1, cv2.LINE_AA)
        cv2.circle(img, (x, y), int(r * .48), paint((47, 134, 238)), -1, cv2.LINE_AA)
    posts(half(True))

    out = cv2.resize(img, (W * 3 // 2, H * 3 // 2), interpolation=cv2.INTER_AREA)
    solid = np.maximum(out[..., 3:].astype(np.float32), 1) / 255
    out[..., :3] = np.clip(out[..., :3] / solid, 0, 255).astype(np.uint8)
    return out
