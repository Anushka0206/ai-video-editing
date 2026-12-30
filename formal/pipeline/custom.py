"""What the director designs itself: the look of the whole video, and its own animated elements.

The director only describes (words, shapes, place, motion); the app draws it. No code from the AI is ever run, and whatever it
asks for is kept inside the Reel frame and off the speaker's face.
"""

DESIGN = dict(
    grade=("natural", "crimson_film", "bright_clean", "cool_night", "faded", "mono_warm", "punchy", "vivid", "sepia", "mono", "warm", "golden", "lofi"),
    cap=("outline", "underline", "scraps", "glass", "serif", "boxwhite", "soft", "news", "boxblack", "marker", "gradient", "retro", "pop"),
    bg=("rays", "spotlight", "grid", "halftone", "mesh", "blobs", "split", "blueprint", "stripes", "notebook"))
SHAPES = ("none", "circle", "ring", "box", "pill", "line", "burst", "arrow", "dot")
ENTER = ("pop", "drop", "rise", "slide_left", "slide_right", "spin", "blur", "stretch", "wipe", "type")
LOOP = ("none", "float", "pulse", "shake", "turn", "blink")
COLOURS = ("accent", "ink", "white")
MOST_EFFECTS = 40
LEFT, RIGHT, TOP, BOTTOM = 60, 1020, 240, 1420


def design(raw, themes):
    """Only the choices the app can draw; anything else is dropped and the editing style decides."""
    raw = raw if isinstance(raw, dict) else {}
    out = {k: raw[k] for k, allowed in DESIGN.items() if raw.get(k) in allowed}
    if raw.get("theme") in themes:
        out["theme"] = raw["theme"]
    if isinstance(raw.get("caps"), bool):
        out["caps"] = raw["caps"]
    return out


def _number(value, low, high, default):
    return min(high, max(low, float(value))) if isinstance(value, (int, float)) and not isinstance(value, bool) else default


def height(made):
    """[top, bottom] of a placed element."""
    half = made["px"] * (1.3 if made["text"] else .12 if made["shape"] == "line" else 1) / 2
    return made["y"] - half, made["y"] + half


def effects(raw, count):
    """raw: the director's list. count: number of words. -> clean entries."""
    out = []
    for e in raw if isinstance(raw, list) else []:
        if not isinstance(e, dict) or not isinstance(e.get("word"), int) or not 0 <= e["word"] < count:
            continue
        text = str(e.get("text") or "").strip()[:24]
        shape = e.get("shape") if e.get("shape") in SHAPES else "none"
        if not text and shape == "none":
            continue
        out.append(dict(word=e["word"], text=text, shape=shape, x=_number(e.get("x"), 0, 1, .5), y=_number(e.get("y"), 0, 1, .62),
                        size=_number(e.get("size"), 48, 420, 110), seconds=_number(e.get("seconds"), .5, 4, 1.8), rotate=_number(e.get("rotate"), -30, 30, 0),
                        color=e.get("color") if e.get("color") in COLOURS else "accent",
                        enter=e.get("enter") if e.get("enter") in ENTER else "pop", loop=e.get("loop") if e.get("loop") in LOOP else "none"))
    return out[:MOST_EFFECTS]


def place(e, head, fullscreen, words=None, others=()):
    """Pixel size and centre of one element, inside the frame, off the face while the speaker is shown, off the captions when
    `words` gives their [top, bottom], and off the `others` ([top, bottom] each) shown at the same time. It gets smaller to find room; None when there is none."""
    for part in (1, .75, .55):
        size = e["size"] * part
        if e["text"]:  # a letter is about .62 of the font size wide
            size = max(min(size, 200 * part, int((RIGHT - LEFT) / (.62 * len(e["text"]) + .8))), 48)
            wide, tall = size * (.62 * len(e["text"]) + .8), size * 1.3
        else:
            wide, tall = size, size * (.12 if e["shape"] == "line" else 1)
        half_w, half_h = min(wide, RIGHT - LEFT) / 2, tall / 2
        x = min(RIGHT - half_w, max(LEFT + half_w, e["x"] * 1080))
        y = min(BOTTOM - half_h, max(TOP + half_h, e["y"] * 1920))
        taken = [tuple(o) for o in others] + ([tuple(words)] if words else [])
        if not fullscreen and head.get("found") and x + half_w > head["l"] and x - half_w < head["r"]:
            taken.append((head["top"], head["chin"]))
        clear = lambda c: TOP + half_h <= c <= BOTTOM - half_h and all(c + half_h <= a or c - half_h >= b for a, b in taken)
        if clear(y):
            return dict(px=round(size), x=round(x), y=round(y))
        spots = [c for a, b in taken for c in (a - 20 - half_h, b + 20 + half_h) if clear(c)]
        if spots:
            return dict(px=round(size), x=round(x), y=round(min(spots, key=lambda c: abs(c - y))))
    return None
