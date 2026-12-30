"""A building that is built while you watch, drawn in real 3D: columns and slabs go up floor by floor under a working crane,
glass and balconies follow them, then light runs down the finished face. The camera turns slowly round it. White and blue only.
"""
import cv2
import numpy as np

W, H, SS = 460, 1080, 3  # the sprite, and how much larger it is drawn before being scaled down (smooth edges)
FLOOR = 1.0
LIGHT = np.array((-.45, .55, -.7)) / np.linalg.norm((-.45, .55, -.7))


def ease(x):
    x = float(np.clip(x, 0, 1))
    return 1 - (1 - x) ** 3


class Camera:
    def __init__(self, yaw, floors, unit):
        self.c, self.s, self.unit, self.mid = np.cos(yaw), np.sin(yaw), unit, floors * FLOOR / 2

    def at(self, p):
        x, y, z = p
        x, z = x * self.c - z * self.s, x * self.s + z * self.c
        k = 30 / (30 + z)  # gentle perspective
        return (W / 2 + x * k * self.unit) * SS, (H / 2 - (y - self.mid + .3 * z) * k * self.unit + 36) * SS, z


def poly(img, cam, points, colour, alpha=1.0):
    pts = np.array([cam.at(p)[:2] for p in points], np.int32)
    bgra = (int(colour[2]), int(colour[1]), int(colour[0]), int(255 * alpha))
    if alpha >= .999:
        cv2.fillConvexPoly(img, pts, bgra, cv2.LINE_AA)
        return
    x, y, w, h = cv2.boundingRect(pts)
    x0, y0, x1, y1 = max(0, x), max(0, y), min(img.shape[1], x + w), min(img.shape[0], y + h)
    if x1 <= x0 or y1 <= y0:
        return
    part = img[y0:y1, x0:x1]
    mask = np.zeros(part.shape[:2], np.uint8)
    cv2.fillConvexPoly(mask, pts - (x0, y0), 255, cv2.LINE_AA)
    a = (mask.astype(np.float32) / 255 * alpha)[..., None]
    part[:] = (part * (1 - a) + np.array(bgra[:3] + (255,), np.float32) * a).astype(np.uint8)


def line(img, cam, a, b, colour, thick=1.0, alpha=255):
    p, q = cam.at(a)[:2], cam.at(b)[:2]
    cv2.line(img, (int(p[0]), int(p[1])), (int(q[0]), int(q[1])), (colour[2], colour[1], colour[0], alpha), max(1, int(thick * SS)), cv2.LINE_AA)


def shade(colour, normal, cam):
    n = np.array((normal[0] * cam.c - normal[2] * cam.s, normal[1], normal[0] * cam.s + normal[2] * cam.c))
    k = .42 + .68 * max(0.0, float(n @ LIGHT))
    return [min(255, v * k) for v in colour]


def sides(cam, x0, x1, z0, z1):
    """The faces of a box that the camera can see, farthest first: (corner a, corner b, normal)."""
    faces = (((x0, z0), (x1, z0), (0, 0, -1)), ((x1, z0), (x1, z1), (1, 0, 0)), ((x1, z1), (x0, z1), (0, 0, 1)), ((x0, z1), (x0, z0), (-1, 0, 0)))
    seen = [f for f in faces if f[2][0] * cam.s + f[2][2] * cam.c < -.02]
    return sorted(seen, key=lambda f: -cam.at(((f[0][0] + f[1][0]) / 2, 0, (f[0][1] + f[1][1]) / 2))[2])


def box(img, cam, x0, x1, y0, y1, z0, z1, colour, alpha=1.0):
    for (ax, az), (bx, bz), n in sides(cam, x0, x1, z0, z1):
        poly(img, cam, [(ax, y0, az), (bx, y0, bz), (bx, y1, bz), (ax, y1, az)], shade(colour, n, cam), alpha)
    poly(img, cam, [(x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)], shade(colour, (0, 1, 0), cam), alpha)


def glass(img, cam, a, b, y, n, p, floor, floors, sweep):
    """One floor of one face: panes that slide up into place, a balcony rail, and the light running down."""
    (ax, az), (bx, bz) = a, b
    count = max(2, int(round(np.hypot(bx - ax, bz - az) / .85)))
    for i in range(count):
        q = ease(p * 1.6 - .6 * i / count)
        if q <= 0:
            continue
        u0, u1 = (i + .05) / count, (i + .95) / count
        P = lambda u, h: (ax + (bx - ax) * u, y + h, az + (bz - az) * u)
        tone = floor / floors
        low, high = np.array((24, 74, 158)) + tone * np.array((26, 60, 70)), np.array((70, 140, 224)) + tone * np.array((60, 60, 28))
        top = .1 + .84 * q
        warm = (floor * 7 + i * 3 + int(n[0]) * 5) % 9 == 0
        poly(img, cam, [P(u0, .1), P(u1, .1), P(u1, .1 + (top - .1) * .5), P(u0, .1 + (top - .1) * .5)], shade((236, 246, 255) if warm else low, n, cam))
        poly(img, cam, [P(u0, .1 + (top - .1) * .5), P(u1, .1 + (top - .1) * .5), P(u1, top), P(u0, top)],
             shade((250, 252, 255) if warm else high, n, cam))
        glint = max(0.0, 1 - abs((floors - floor) + i * .7 - sweep) / 2.2)
        if glint > 0 and q >= 1:
            poly(img, cam, [P(u0, .1), P(u0 + (u1 - u0) * .55, .1), P(u1, top), P(u0 + (u1 - u0) * .45, top)], (255, 255, 255), .75 * glint)
    if p > .7 and n[2] < 0:  # balconies on the face that looks at us
        out, q = .42 * ease((p - .7) / .3), ease((p - .7) / .3)
        box(img, cam, min(ax, bx) + .25, max(ax, bx) - .25, y - .02, y + .1, az - out, az, (240, 245, 252))
        poly(img, cam, [(ax + .25, y + .1, az - out), (bx - .25, y + .1, az - out), (bx - .25, y + .42, az - out), (ax + .25, y + .42, az - out)],
             (150, 205, 255), .34 * q)
        line(img, cam, (ax + .25, y + .42, az - out), (bx - .25, y + .42, az - out), (255, 255, 255), 1.1)


def crane(img, cam, height, swing, hook, alpha):
    x, z, top = -3.0, 1.2, height + 2.6
    for dx in (0, .42):
        line(img, cam, (x + dx, 0, z), (x + dx, top, z), (255, 255, 255), 3.0, alpha)
    y = 0.0
    while y < top - .6:
        line(img, cam, (x, y, z), (x + .42, y + .6, z), (130, 190, 255), 1.8, alpha)
        line(img, cam, (x + .42, y + .6, z), (x, y + 1.2, z), (130, 190, 255), 1.8, alpha)
        y += 1.2
    tip = (x + 6.4 * np.cos(swing), top, z - 6.4 * np.sin(swing))
    tail = (x - 1.6 * np.cos(swing), top, z + 1.6 * np.sin(swing))
    peak = (x + .2, top + 1.3, z)
    line(img, cam, tail, tip, (255, 255, 255), 3.8, alpha)
    for end in (tip, tail):
        line(img, cam, peak, end, (130, 190, 255), 1.8, alpha)
    line(img, cam, peak, (x + .2, top, z), (255, 255, 255), 1.4, alpha)
    load = (x + (tip[0] - x) * .62, hook, z + (tip[2] - z) * .62)
    line(img, cam, (load[0], top, load[2]), load, (255, 255, 255), 1.6, alpha)
    box(img, cam, load[0] - .9, load[0] + .9, hook - .2, hook, load[2] - .45, load[2] + .45, (90, 170, 255), alpha / 255)


def draw(since, floors=13, long=2.3, turn=.5, width=4.4, depth=3.4, with_crane=True, late=0.0):
    """The building `since` seconds into its line, as a BGRA sprite of W x H."""
    img = np.zeros((H * SS, W * SS, 4), np.uint8)
    t = max(0.0, since - late)
    built = float(np.clip(t / long, 0, 1)) * (floors + 1.5)  # floors finished so far
    unit = min(52.0, (H - 190) / (floors + 3.2))
    cam = Camera(turn + .11 * since - .12, floors, unit)
    x0, x1, z0, z1 = -width / 2, width / 2, -depth / 2, depth / 2
    grow = ease(t / .35)
    box(img, cam, x0 * 1.5 * grow, x1 * 1.5 * grow, -.5, -.18, z0 * 1.5 * grow, z1 * 1.5 * grow, (62, 130, 222))
    box(img, cam, x0 * 1.25 * grow, x1 * 1.25 * grow, -.18, .02, z0 * 1.25 * grow, z1 * 1.25 * grow, (236, 242, 250))
    done = built >= floors
    sweep = (t - long - .1) * 16
    for k in range(floors):
        age = built - k
        if age <= 0:
            break
        y = k * FLOOR
        drop = (1 - ease(age / .7)) * 1.6  # each slab comes down into its place
        for cx in (x0 + .1, x1 - .3):
            for cz in (z0 + .1, z1 - .3):
                box(img, cam, cx, cx + .2, y, y + FLOOR * ease(age / .5), cz, cz + .2, (168, 188, 214))
        inner = .28
        if age > .8:
            for (ax, az), (bx, bz), n in sides(cam, x0 + inner * .2, x1 - inner * .2, z0 + inner * .2, z1 - inner * .2):
                glass(img, cam, (ax, az), (bx, bz), y, n, (age - .8) / 1.2, k, floors, sweep)
        box(img, cam, x0 - .12, x1 + .12, y + FLOOR - .1 + drop, y + FLOOR + .03 + drop, z0 - .12, z1 + .12, (244, 248, 254))
    if done:
        q = ease((t - long) / .4)
        box(img, cam, x0 * .6, x1 * .6, floors, floors + .9 * q, z0 * .6, z1 * .6, (58, 126, 224))
        box(img, cam, x0 * .66, x1 * .66, floors + .9 * q, floors + 1.02 * q, z0 * .66, z1 * .66, (244, 248, 254))
        line(img, cam, (0, floors + q, 0), (0, floors + q + 1.5 * q, 0), (255, 255, 255), 1.6)
    if with_crane:
        alpha = int(255 * (1 - ease((t - long - .15) / .45)))
        if alpha > 0 and t > .1:
            level = min(built, floors)
            crane(img, cam, floors - 1.0, .35 + .5 * np.sin(t * 1.7), min(floors + 1.4, level + 1.1 + .35 * np.sin(t * 7)), alpha)
    out = cv2.resize(img, (W * 3 // 2, H * 3 // 2), interpolation=cv2.INTER_AREA)
    solid = np.maximum(out[..., 3:].astype(np.float32), 1) / 255
    out[..., :3] = np.clip(out[..., :3] / solid, 0, 255).astype(np.uint8)  # edges keep their own colour after scaling
    return out
