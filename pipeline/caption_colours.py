"""Caption colours chosen from what is really behind them: dark lettering on a light wall or white clothes, light lettering on a
dark picture, and an accent that stands apart from the colour of the room. No yellow or orange blocks."""
import cv2
import numpy as np

W, H = 1080, 1920
# name: (colour on a light background, colour on a dark one, hues 0-180 of backgrounds it would get lost in)
ACCENTS = dict(emerald=("#06714f", "#5ff2bd", (35, 95)), royal=("#1f46c7", "#8fc4ff", (96, 135)),
               coral=("#c4303f", "#ff9a93", (0, 14)), violet=("#6a2bbf", "#d3b3ff", (136, 165)))


def measure(frame, band):
    """(brightness 0-255, main hue or None) of the frame where the captions stand."""
    h, w = frame.shape[:2]
    k = max(W / w, H / h)
    full = cv2.resize(frame, (round(w * k), round(h * k)))
    x, y = (full.shape[1] - W) // 2, (full.shape[0] - H) // 2
    part = full[y + int(band[0]):y + int(band[1]), x + 120:x + W - 120]
    hsv = cv2.cvtColor(part, cv2.COLOR_BGR2HSV)
    bright = float(np.percentile(cv2.cvtColor(part, cv2.COLOR_BGR2GRAY), 60))
    coloured = hsv[..., 0][(hsv[..., 1] > 70) & (hsv[..., 2] > 60)]
    hue = int(np.bincount(coloured, minlength=180).argmax()) if coloured.size > hsv[..., 0].size * .08 else None
    return bright, hue


def palette(bright, hue, turn, colour="", letters=""):
    """What one caption is painted with. The director's colour and lettering are used; what it left out is measured from the picture.
    turn: counts the captions, so the measured accent changes along the video."""
    light = letters == "dark" if letters in ("dark", "light") else bright > 135
    fits = [a for a in ACCENTS.values() if hue is None or not a[2][0] <= hue <= a[2][1]]
    deep, pale, _ = ACCENTS[colour] if colour in ACCENTS else fits[(turn // 3) % len(fits)]  # measured: one accent for a few captions, then the next
    return dict(light=light, ink="#101b33" if light else "#ffffff", accent=deep if light else pale,
                chip=deep if light else pale, on_chip="#ffffff" if light else "#0d1424")


def paint(plan, video):
    """Sets g["pal"] on every two-line caption of the plan, from the frame shown while it is on screen."""
    cap = cv2.VideoCapture(str(video))
    turn = 0
    for s in plan["scenes"]:
        if s["type"] == "word_lockup" and s.get("hero"):  # the huge word takes its colour from what is behind the head
            h = s["hero"][0]
            cap.set(cv2.CAP_PROP_POS_MSEC, 1000 * (float(h["at"]) + .2))
            ok, frame = cap.read()
            s["pal"] = palette(*(measure(frame, [h["top"], h["top"] + h["px"]]) if ok else (60.0, None)), turn, s.get("caption_colour", ""))
        for g in s["groups"]:
            if not g.get("word") and (not g.get("duo") or "v" not in g):
                continue
            cap.set(cv2.CAP_PROP_POS_MSEC, 1000 * (float(g.get("in", s["start"])) + .25))
            ok, frame = cap.read()
            g["pal"] = palette(*(measure(frame, s["band"]) if ok else (60.0, None)), turn, s.get("caption_colour", ""), s.get("caption_letters", ""))
            turn += 1
    cap.release()
    return plan
