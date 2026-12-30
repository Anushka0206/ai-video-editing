"""Effects from the app's earlier template library (scene_kit/templates) that suit the Depth style.

Their own animation code is used as it is; this only decides where each one stands, clear of the face, and the Depth
page colours them in this style. Every word on them is one that was spoken.
"""
import re

from .schema import ROOT

W = 1080
# name the director uses -> the template it is
EFFECTS = dict(curve="arc_text", circle="scribble_circle", pop3d="extruded_word", roll="number_flip")


def scripts():
    return "\n".join((ROOT / "scene_kit" / "templates" / name / "build.js").read_text(encoding="utf-8") for name in EFFECTS.values())


def item(effect, text, at, to, hair):
    """The page item for one effect, or None when there is no room for it above the head."""
    name, n = EFFECTS[effect], max(3, len(text))
    base = dict(type="kit", name=name, at=at, to=to, over=False, shade=int(min(900, hair + 100)))
    if effect == "curve":
        if hair < 300:
            return None
        r = 440
        return dict(base, hero=dict(text=text, arc=dict(cx=W // 2, cy=int(hair - 90 + r), r=r, px=int(min(140, 1150 / (n * .55))))))
    if effect == "roll":
        found = re.match(r"^\s*(₹)?\s*([\d,.]+)\s*(.*)$", text)
        if not found or hair < 450:
            return None
        return dict(base, top=int(hair - 450), hero=dict(text=(found[1] or "") + found[2].rstrip(".,"), label=found[3].strip(" .,")))
    if hair < 400:
        return None
    px = int(min(300, 940 / (n * .47)))
    return dict(base, hero=dict(text=text.upper(), px=px, top=int(max(90, hair - 110 - px))))
