"""The ready graphics, 3D pieces and the director's own graphics, for every style that is not Depth.

No colour is written per style: the style gives one accent (its own, or the one the director chose for this video) and
every shade is worked out from it. What differs by style is the character: lettering, corners, cards and how things move.
An item on the page is dict(type="ready", html=... or frames=..., at, to, y, scale); HOST draws it in any style's page.
"""
import colorsys
import re

import cv2
import numpy as np

from . import depth_design, depth_presets

TOP, SAFE = 150, 24  # nothing higher than this, and this far clear of the hair
MODELS = ("tower", "house", "plot", "crane")
EVERY = 8.0  # seconds: at most one of these graphics in this much video


def shades(accent):
    """light, mid, deep, ink, muted and paper, all from one colour. The light one always reads on a dark picture."""
    h, s, v = colorsys.rgb_to_hsv(*(int(accent[i:i + 2], 16) / 255 for i in (1, 3, 5)))
    make = lambda s_, v_: "#" + "".join(f"{round(c * 255):02x}" for c in colorsys.hsv_to_rgb(h, min(1, max(0, s_)), min(1, max(0, v_))))
    return dict(light=make(s * .42, 1), mid=make(s, max(v, .85)), deep=make(min(1, s * 1.08 + .05), max(v, .85) * .68),
                ink=make(min(s, .55), .17), muted=make(min(s, .22), .48), paper=make(min(s, .07), .985), shade=make(min(s, .14), .94))


# how each style letters and moves; "soft" styles rise gently, the others swing in
CALM = ".swing{animation-name:soft}.stage{animation-duration:4s}.glow{filter:none}.flow{filter:none}"
CHARACTER = dict(
    archway=(".big{font-style:italic;font-weight:400;font-stretch:normal}.sans{font-weight:700;letter-spacing:-.02em}"
             ".card{border-radius:110px 110px 22px 22px}.glass{border-radius:110px 110px 22px 22px}.fill{box-shadow:0 14px 30px rgba(0,0,0,.4)}"
             ".b{background:none;color:{light};filter:none;text-shadow:0 3px 18px rgba(0,0,0,.75)}" + CALM),
    earthy=(".big{text-transform:uppercase;font-weight:800;font-stretch:62%;letter-spacing:.012em}"
            ".card{border-radius:6px;border:3px solid {mid}}.glass{border-radius:6px;border:2px solid rgba(255,255,255,.55)}.fill{border-radius:4px !important;box-shadow:0 14px 30px rgba(0,0,0,.4)}"
            ".b{background:none;color:{light};filter:none;text-shadow:0 5px 20px rgba(0,0,0,.7)}" + CALM),
    gold=(".big{font-style:italic;font-weight:400;font-stretch:normal}.card,.glass{border-radius:14px;border:2px solid {light}}"
          ".b{background:linear-gradient(180deg,#fff 10%,{light} 40%,{mid} 68%,{deep} 95%);-webkit-background-clip:text;background-clip:text}" + CALM),
    formal=(".big{text-transform:uppercase;font-weight:800;font-stretch:72%}"
            ".card{border-radius:14px;border-left:8px solid {mid}}.glass{border-radius:14px;border-left:8px solid {light}}.fill{border-radius:10px !important;box-shadow:0 14px 30px rgba(0,0,0,.35)}"
            ".b{background:none;color:{light};filter:none;text-shadow:0 4px 18px rgba(0,0,0,.7)}" + CALM),
    pop=(".big{font-weight:800;font-stretch:82%}.card,.glass{border-radius:44px}.b{background:none;color:{light};filter:none;text-shadow:0 6px 0 rgba(0,0,0,.45)}"),
)
STYLE = dict(archway="archway", earthy="earthy", formal="formal", cine_promo="gold", gold_headline="gold", gold_script="gold", clean_pop="pop", pop_words="pop", big_behind="pop")
FONTS = dict(formal=("KitTall", "KitSans", "KitSans"), archway=("ArchSerif", "ArchSans", "ArchHindi"), earthy=("KitTall", "KitSans", "KitSans"), gold=("KitSerif", "KitSans", "KitSans"), pop=("KitTall", "KitSans", "KitSans"))
EXTRA = "@keyframes soft{from{transform:translateY(40px)}to{transform:none}}"


def restyle(html, style, accent):
    """The same graphic in another style's colours, lettering, shapes and movement."""
    kind, c = STYLE.get(style, "pop"), shades(accent)
    for colours, role in (("9bd0ff 8cc8ff a9dcff bfe0ff d6e8ff c3d3ee", "light"), ("4aa3ff 3d97f5 2f86ee", "mid"), ("1d5fc9 1d57c9 1a55c0 143f7e", "deep"),
                          ("0d1b30", "ink"), ("5b6b85 6b7890", "muted"), ("e6eefb", "shade")):
        for old in colours.split():
            html = html.replace("#" + old, c[role])
    rgb = lambda hexed: ",".join(str(int(hexed[i:i + 2], 16)) for i in (1, 3, 5))
    for old, role in (("140,200,255", "light"), ("170,210,255", "light"), ("74,163,255", "mid"), ("61,151,245", "mid"), ("20,90,200", "deep"),
                      ("44,78,130", "deep"), ("20,44,84", "ink"), ("10,22,44", "ink")):
        html = html.replace(f"rgba({old},", f"rgba({rgb(c[role])},")
    big, sans, hindi = FONTS[kind]
    html = html.replace("DepthBig", big).replace("DepthSans", sans).replace("DepthHindi", hindi)
    css = CHARACTER[kind]
    for role, value in c.items():
        css = css.replace("{" + role + "}", value)
    return html + f"<style>{css}{EXTRA}</style>"


def variables(style, accent):
    """For a graphic the director writes: var(--acc), var(--light) ... var(--big), var(--text)."""
    big, sans, hindi = FONTS[STYLE.get(style, "pop")]
    c = shades(accent)
    return f"<style>:host{{--acc:{c['mid']};--light:{c['light']};--deep:{c['deep']};--ink:{c['ink']};--paper:{c['paper']};--big:{big},{hindi};--text:{sans},{hindi};font-family:{sans},{hindi};color:#fff}}</style>"


def item(raw, said, style, accent, at, to, hair):
    """(item, the words written on it, "") or (None, [], why not). `said` are the words of its line."""
    room = hair - SAFE - TOP
    if room < 250:
        return None, [], "no room above the head"
    scale = round(min(1.0, room / depth_design.SIZE[1]), 3)
    base = dict(type="ready", at=round(at, 3), to=round(min(to, at + 5.0), 3), y=TOP, scale=scale)
    if raw.get("model"):
        if raw["model"] not in MODELS:
            return None, [], f"no such 3D piece: {raw['model']}"
        return dict(base, model=raw["model"], accent=accent), [], ""
    if raw.get("preset"):
        html = depth_presets.build(str(raw["preset"]), raw.get("values"))
        why, written = depth_design.check(html, said)
        html = "" if why else restyle(html, style, accent)
    else:
        why, written = depth_design.check(raw.get("html"), said)
        html = "" if why else variables(style, accent) + raw["html"]
    return (None, [], why) if why else (dict(base, html=html), written, "")


def tint(img, accent):
    """The 3D pieces are drawn in blue: their blues take the style's hue, at the style's strength."""
    h, s, _ = colorsys.rgb_to_hsv(*(int(accent[i:i + 2], 16) / 255 for i in (1, 3, 5)))
    hsv = cv2.cvtColor(img[..., :3], cv2.COLOR_BGR2HSV).astype(np.float32)
    blue = (hsv[..., 0] > 90) & (hsv[..., 0] < 135)
    hsv[..., 0][blue] = h * 180
    hsv[..., 1][blue] = np.clip(hsv[..., 1][blue] * min(1.15, s / .75), 0, 255)
    return np.dstack([cv2.cvtColor(np.clip(hsv, 0, 255).astype(np.uint8), cv2.COLOR_HSV2BGR), img[..., 3]])


def draw_model(name, since, long, accent):
    from . import depth_crane, depth_house, depth_plot, depth_tower
    from .depth_polish import polish
    if name == "tower":  # two buildings go up side by side, as in Depth
        a = depth_tower.draw(since, long=long, floors=13, turn=.55)
        b = depth_tower.draw(since, long=long, floors=12, turn=-.5, with_crane=False, late=.2, width=3.8)
        b = cv2.resize(b, None, fx=.85, fy=.85, interpolation=cv2.INTER_AREA)
        b = np.pad(b, ((a.shape[0] - b.shape[0], 0), (0, 0), (0, 0)))
        return tint(np.hstack([polish(a), polish(b)]), accent)
    img = (depth_house.draw(since) if name == "house"
           else depth_plot.draw(since, long=long) if name == "plot" else depth_crane.draw(since, long=long))
    return tint(polish(img), accent)


def write_models(items, folder, prefix="assets/model"):
    """A 3D piece is drawn frame by frame into the page's own folder; the page shows one picture at a time."""
    out = []
    for n, x in enumerate(items):
        if x.get("type") != "ready" or not x.get("model"):
            out.append(x)
            continue
        place = folder / f"{prefix}{n}"
        place.mkdir(parents=True, exist_ok=True)
        long, names = x["to"] - x["at"], []
        shots = [draw_model(x["model"], k / 30, max(3.0, long), x["accent"]) for k in range(int(long * 30) + 1)]
        ys, xs = np.nonzero(np.max([s[..., 3] for s in shots], axis=0) > 12)  # the empty margin goes, so the piece fills its room
        box = (slice(ys.min(), ys.max() + 1), slice(xs.min(), xs.max() + 1)) if len(ys) else (slice(None), slice(None))
        for k, img in enumerate(shots):
            cv2.imencode(".png", img[box])[1].tofile(str(place / f"{k:03d}.png"))
            names.append(f"{prefix}{n}/{k:03d}.png")
        out.append(dict(x, frames=names))
    return out


def guide(style):
    """What the director of any style is told."""
    return f"""

## Ready motion graphics, 3D pieces and your own graphics

Your answer may carry a top-level list `ready`, beside everything else. Each entry puts one graphic above the speaker's head
on a line: {{"first": i, "last": j, "preset": "<name>", "values": {{...}}}}, or {{"first": i, "last": j, "model": "tower|house|plot|crane"}}
(a 3D building being built for a property or flat; a bungalow or villa; a plot of land; a crane for the word construction),
or, when nothing ready says the line well, your own: {{"first": i, "last": j, "html": "<style>..</style><div>..</div>"}}.
They take this style's ({style}) colours, lettering and movement by themselves. In your own HTML use var(--acc), var(--light),
var(--deep), var(--ink), var(--paper), var(--big), var(--text), never a fixed colour; canvas 1000x540; CSS animations only, no
scripts or outside files; keep something moving while it is shown. Every figure and name must be one said on that line.
Use them where they explain the line, never on every mention of a word, at most one every {EVERY:.0f} seconds, and not on a line
that already has a graphic, a card or full-screen footage.

| preset | when | values |
|---|---|---|
{depth_presets.catalogue()}
"""


# drawn into any style's page; a function so both pages use one copy
HOST = """function READY(root, tl, it) {
  const host = document.createElement("div"); root.appendChild(host);
  host.style.cssText = "position:absolute;left:40px;top:" + it.y + "px;width:1000px;height:540px;transform-origin:50% 0;transform:scale(" + it.scale + ");visibility:hidden;white-space:normal;text-align:left;line-height:1.15;z-index:60";
  const inner = document.createElement("div"); host.appendChild(inner); inner.style.cssText = "position:absolute;left:0;top:0;width:1000px;height:540px";
  tl.set(host, { visibility: "visible" }, it.at);
  const n = Math.ceil((it.to - it.at) * 30);
  if (it.frames) {
    const shots = it.frames.map((f) => { const i = document.createElement("img"); i.src = f; i.style.cssText = "position:absolute;left:0;top:0;width:1000px;height:540px;object-fit:contain;opacity:0"; inner.appendChild(i); return i; });
    for (let k = 0; k <= n; k++) { const m = Math.min(k, shots.length - 1); tl.set(shots[m], { opacity: 1 }, it.at + k / 30); if (m && k < shots.length) tl.set(shots[m - 1], { opacity: 0 }, it.at + k / 30); }
  } else {
    inner.attachShadow({ mode: "open" }).innerHTML = it.html + "<style>*,*::before,*::after{animation-play-state:paused!important;animation-delay:calc((var(--d,0) - var(--t,0)) * 1s)!important;animation-fill-mode:both!important;transition:none!important}</style>";
    for (let k = 0; k <= n; k++) tl.set(inner, { "--t": (k / 30).toFixed(3) }, it.at + k / 30);
  }
  tl.to(inner, { opacity: 0, y: -60, scale: .94, duration: .3, ease: "power2.in" }, it.to - .3);
  tl.set(host, { visibility: "hidden" }, it.to);
}"""
