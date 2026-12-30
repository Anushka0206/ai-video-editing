"""Ready motion graphics for what real-estate videos say again and again.

Each one is a piece of HTML for the `design` tool, filled with the words and figures of the video at hand. Nothing
written here carries a figure or a capital letter of its own, so depth_design.check() still holds: what is shown was said.
PRESETS[name] = (when to use it, example values, maker)
"""
import html as H
import math

PRESETS = {}

BASE = """<style>
.a{position:absolute;white-space:nowrap;animation:up .5s cubic-bezier(.2,1.35,.4,1)}
.m{left:0;width:1000px;text-align:center}
.big{font-family:DepthBig,DepthHindi;font-weight:800;font-stretch:66%;line-height:1}
.sans{font-family:DepthSans,DepthHindi;font-weight:800;line-height:1.15}
.w{color:#fff;text-shadow:0 6px 22px rgba(0,0,0,.65)}
.b{background:linear-gradient(180deg,#fff 16%,#a9dcff 42%,#3d97f5 70%,#1d57c9 94%);-webkit-background-clip:text;background-clip:text;color:transparent;filter:drop-shadow(0 6px 14px rgba(0,0,0,.6))}
.r{color:#ff5a48;text-shadow:0 6px 22px rgba(0,0,0,.65)}
.card{position:absolute;box-sizing:border-box;border-radius:28px;background:linear-gradient(165deg,#ffffff,#e6eefb);color:#0d1b30;box-shadow:0 26px 50px rgba(0,0,0,.5),inset 0 2px 0 #fff;animation:rise .6s cubic-bezier(.2,1.4,.4,1)}
.glass{position:absolute;box-sizing:border-box;border-radius:28px;background:linear-gradient(165deg,rgba(44,78,130,.78),rgba(10,22,44,.82));border:2px solid rgba(170,210,255,.35);box-shadow:0 24px 50px rgba(0,0,0,.5);animation:rise .6s cubic-bezier(.2,1.4,.4,1)}
.fill{background:linear-gradient(165deg,#8cc8ff,#2f86ee 55%,#1a55c0);box-shadow:0 14px 30px rgba(20,90,200,.55),inset 0 2px 0 rgba(255,255,255,.5)}
svg{position:absolute;left:0;top:0;overflow:visible}
.draw{fill:none;stroke-linecap:round;stroke-linejoin:round;stroke-dasharray:3000;animation:draw 1.6s ease-out}
.glow{filter:drop-shadow(0 0 8px #3d97f5) drop-shadow(0 0 20px rgba(61,151,245,.7))}
.pop{animation:pop .45s cubic-bezier(.2,1.8,.4,1);transform-box:fill-box;transform-origin:center}
.growx{animation:growx .9s cubic-bezier(.2,.9,.2,1);transform-origin:0 50%}
.growy{animation:growy .9s cubic-bezier(.2,.9,.2,1);transform-origin:50% 100%}
.stage,.swing{position:absolute;left:0;top:0;width:1000px;height:540px}
.stage{animation:float 2.6s ease-in-out infinite alternate;transform-origin:50% 55%}
.swing{animation:swing .8s cubic-bezier(.2,1.3,.4,1);transform-origin:50% 100%}
.flow{fill:none;stroke:#fff;stroke-linecap:round;stroke-dasharray:46 420;animation:flow 1.4s linear infinite;filter:drop-shadow(0 0 8px #8cc8ff)}
.ring{fill:none;stroke:#8cc8ff;stroke-width:7;animation:ring 1.6s ease-out infinite;transform-box:fill-box;transform-origin:center;opacity:0}
.bob{animation:bob .9s ease-in-out infinite alternate}
.sway{animation:sway 1.5s ease-in-out infinite alternate}
@keyframes float{from{transform:translateY(9px) scale(.965)}to{transform:translateY(-9px) scale(1)}}
@keyframes swing{from{transform:perspective(900px) rotateX(34deg) scale(.9)}to{transform:perspective(900px) rotateX(0deg) scale(1)}}
@keyframes flow{0%{stroke-dashoffset:466;opacity:0}12%{opacity:.95}88%{opacity:.95}100%{stroke-dashoffset:0;opacity:0}}
@keyframes ring{0%{transform:scale(1);opacity:0}15%{opacity:.85}100%{transform:scale(1.55);opacity:0}}
@keyframes bob{from{transform:translateY(0)}to{transform:translateY(-16px)}}
@keyframes sway{from{transform:rotate(-7deg)}to{transform:rotate(7deg)}}
@keyframes up{from{opacity:0;transform:translateY(46px)}to{opacity:1;transform:none}}
@keyframes rise{from{opacity:0;transform:translateY(70px) scale(.86)}to{opacity:1;transform:none}}
@keyframes pop{from{opacity:0;transform:scale(.2)}to{opacity:1;transform:none}}
@keyframes draw{from{stroke-dashoffset:3000}to{stroke-dashoffset:0}}
@keyframes growx{from{transform:scaleX(0)}to{transform:scaleX(1)}}
@keyframes growy{from{transform:scaleY(0)}to{transform:scaleY(1)}}
@keyframes spin{from{opacity:0;transform:rotate(-140deg)}to{opacity:1;transform:none}}
</style>"""

BLUE_DEFS = '<defs><linearGradient id="bl" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#9bd0ff"/><stop offset="1" stop-color="#1d5fc9"/></linearGradient></defs>'


def preset(name, when, **example):
    def add(make):
        PRESETS[name] = (when, example, make)
        return make
    return add


def e(x):
    return H.escape(str(x))


def fit(text, biggest, width, wide=.56):
    """The type size at which `text` stays inside `width`."""
    return int(min(biggest, width / (wide * max(1, len(str(text))))))


def t(text, x, y, size, d=0.0, kind="big w", width=None, style=""):
    """A line of type. With no x it is centred on the graphic."""
    size = fit(text, size, width or (960 if x is None else 1000 - x), .5 if "big" in kind else .58)
    place = "" if x is None else f"left:{x}px;"
    return f'<div class="a {"m " if x is None else ""}{kind}" style="{place}top:{y}px;font-size:{size}px;--d:{d};{style}">{e(text)}</div>'


def box(x, y, w, h, inner="", d=0.0, kind="card", style=""):
    return f'<div class="{kind}" style="left:{x}px;top:{y}px;width:{w}px;height:{h}px;--d:{d};{style}">{inner}</div>'


def mid(text, size, width, y, d=0.0, kind="sans", style=""):
    """A line centred inside a box."""
    return f'<div class="a {kind}" style="left:0;width:{width}px;text-align:center;top:{y}px;font-size:{fit(text, size, width - 36, .5 if "big" in kind else .58)}px;--d:{d};{style}">{e(text)}</div>'


def svg(body, w=1000, h=540):
    return f'<svg width="{w}" height="{h}" viewBox="0 0 {w} {h}">{BLUE_DEFS}{body}</svg>'


def path(d, delay=0.0, colour="#8cc8ff", width=8, extra="draw glow"):
    line = f'<path class="{extra}" d="{d}" stroke="{colour}" stroke-width="{width}" style="--d:{delay}"/>'
    return line + (f'<path class="flow" d="{d}" stroke-width="{max(3, width * .55):.0f}" style="--d:{delay + 1.3}"/>' if "draw" in extra else "")


def pin(x, y, delay, colour="url(#bl)", size=1.0):
    return (f'<g transform="translate({x} {y}) scale({size})"><g class="pop" style="--d:{delay}"><g class="bob" style="--d:{delay + .45}"><path d="M0 0C0 0-34-38-34-62a34 34 0 0 1 68 0C34-38 0 0 0 0z" fill="{colour}" stroke="#fff" stroke-width="4"/>'
            '<circle cy="-62" r="12" fill="#fff"/></g></g></g>')


def tick(x, y, delay, r=26):
    return (f'<g class="pop" style="--d:{delay}"><circle cx="{x}" cy="{y}" r="{r}" fill="url(#bl)"/>'
            f'<path d="M{x - r * .45} {y}l{r * .32} {r * .34}l{r * .6} {-r * .66}" fill="none" stroke="#fff" stroke-width="{r * .22}" stroke-linecap="round" stroke-linejoin="round"/></g>')


def arc(cx, cy, r, percent, delay, width=46):
    """A ring filled to `percent`."""
    a = math.tau * min(max(percent, 0), 99.9) / 100
    x, y = cx + r * math.sin(a), cy - r * math.cos(a)
    return (f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="rgba(255,255,255,.18)" stroke-width="{width}"/>'
            + path(f"M{cx} {cy - r}A{r} {r} 0 {1 if a > math.pi else 0} 1 {x:.1f} {y:.1f}", delay, "#4aa3ff", width))


def number(text):
    digits = "".join(c for c in str(text) if c.isdigit() or c == ".")
    return float(digits) if digits.strip(".") else 0.0


def build(name, values):
    """The HTML of a ready graphic, or "" when the name is unknown or a value is missing."""
    if name not in PRESETS or not isinstance(values, dict):
        return ""
    try:
        return f'{BASE}<div class="stage"><div class="swing">{PRESETS[name][2](**values)}</div></div>'
    except (TypeError, ValueError, KeyError, IndexError):
        return ""


# ---- price and money

@preset("price_tag", "one price is said", price="₹1.9 lakh", unit="per square foot")
def price_tag(price, unit):
    tag = svg('<g class="pop" style="--d:.1"><path d="M150 120H720L880 260L720 400H150Q110 400 110 360V160Q110 120 150 120Z" fill="url(#bl)" stroke="#fff" stroke-width="5"/><circle cx="780" cy="260" r="24" fill="#fff"/></g>')
    return tag + t(price, 160, 180, 170, .4, width=580) + t(unit, 164, 340, 40, .7, "sans w", 560)


@preset("price_range", "a price from one figure to another", low="₹40,000", high="₹50,000", label="luxury apartment in Andheri")
def price_range(low, high, label):
    return (t(label, None, 40, 50, .1, "sans w") + box(110, 280, 780, 26, "", .3, "a", "border-radius:13px;background:rgba(255,255,255,.22)")
            + box(110, 280, 780, 26, "", .5, "a fill growx", "border-radius:13px;animation:growx 1s ease-out")
            + svg('<circle class="pop" style="--d:.6" cx="110" cy="293" r="30" fill="#fff"/><circle class="pop" style="--d:1.3" cx="890" cy="293" r="30" fill="#fff"/>')
            + t(low, 60, 150, 110, .7, width=420) + t(high, 540, 345, 110, 1.3, "big b", 420))


@preset("price_compare", "two prices or sizes set against each other", a_label="sea-facing", a_value="₹50,000", b_label="sea-touching", b_value="₹1.9 lakh", a_size="35", b_size="100")
def price_compare(a_label, a_value, b_label, b_value, a_size="55", b_size="100"):
    out = ""
    for i, (label, value, size) in enumerate(((a_label, a_value, a_size), (b_label, b_value, b_size))):
        x, h, d = 130 + i * 430, max(70, 300 * number(size) / max(number(a_size), number(b_size), 1)), .2 + i * .6
        out += box(x, 440 - h, 310, h, "", d, "a fill growy", "border-radius:22px 22px 6px 6px;animation:growy .9s cubic-bezier(.2,1.2,.3,1)" + ("" if i else ";filter:saturate(.35) brightness(1.15)"))
        out += t(value, x, 440 - h - 100, 90, d + .5, "big w", 310) + t(label, x, 462, 44, d + .2, "sans w", 310)
    return out


def trend(low, high, label, down):
    ys = [130, 190, 170, 270, 300, 420] if down else [420, 350, 375, 260, 230, 100]
    line = "M" + "L".join(f"{80 + i * 168} {y}" for i, y in enumerate(ys))
    colour = "#ff5a48" if down else "#8cc8ff"
    body = "".join(f'<line x1="80" x2="920" y1="{y}" y2="{y}" stroke="rgba(255,255,255,.14)" stroke-width="2"/>' for y in (140, 230, 320, 410))
    body += f'<path class="pop" style="--d:.9" d="{line}L920 450L80 450Z" fill="{colour}" opacity=".22"/>' + path(line, .2, colour, 12) + f'<circle class="pop" style="--d:1.6" cx="920" cy="{ys[-1]}" r="20" fill="#fff"/>'
    return (svg(body) + t(label, None, 6, 44, .1, "sans w") + t(low, 40, 462 if not down else 58, 62, .5, width=360)
            + t(high, 620 if down else 80, 460 if down else 85, 90, 1.5, "big r" if down else "big b", 360))


@preset("price_rise", "a price or value has gone up", low="₹50,000", high="₹1.9 lakh", label="price per square foot")
def price_rise(low, high, label):
    return trend(low, high, label, False)


@preset("price_fall", "a price or value has gone down", low="₹80,000", high="₹60,000", label="price per square foot")
def price_fall(low, high, label):
    return trend(low, high, label, True)


@preset("emi_card", "a monthly instalment or loan is said", amount="₹85,000", term="every month")
def emi_card(amount, term):
    inner = mid("your instalment", 40, 620, 34, .4, "sans", "color:#5b6b85") + mid(amount, 170, 620, 100, .6, "big", "color:#1a55c0") + mid(term, 46, 620, 290, .9)
    coins = "".join(f'<ellipse class="pop" style="--d:{.7 + i * .12}" cx="880" cy="{440 - i * 34}" rx="80" ry="24" fill="url(#bl)" stroke="#fff" stroke-width="3"/>' for i in range(6))
    return box(110, 80, 620, 390, inner, .1) + svg(coins)


@preset("down_payment", "a share paid up front, or any percentage of a price", percent="20%", label="down payment")
def down_payment(percent, label):
    return svg(arc(270, 270, 185, number(percent), .2)) + t(percent, 130, 205, 130, .7, width=280) + t(label, 510, 220, 80, .9, "sans w", 470)


@preset("interest_rate", "a loan or interest rate", rate="8.5%", label="home loan rate")
def interest_rate(rate, label):
    return (box(230, 60, 540, 420, mid(rate, 190, 540, 100, .5, "big", "color:#1a55c0") + mid(label, 50, 540, 310, .8), .1)
            + svg(path("M250 500Q500 540 750 500", .9, width=10)))


def gauge(percent, label):
    p = min(number(percent), 100) / 100
    a = math.pi * (1 - p)
    x, y = 500 + 300 * math.cos(a), 420 - 300 * math.sin(a)
    body = '<path d="M200 420A300 300 0 0 1 800 420" fill="none" stroke="rgba(255,255,255,.18)" stroke-width="60" stroke-linecap="round"/>'
    body += path(f"M200 420A300 300 0 0 1 {x:.1f} {y:.1f}", .3, "#4aa3ff", 60) + f'<circle class="pop" style="--d:1.4" cx="{x:.1f}" cy="{y:.1f}" r="26" fill="#fff"/>'
    return svg(body) + t(percent, None, 270, 160, .7) + t(label, None, 455, 50, 1.0, "sans w")


@preset("rental_yield", "rental yield or return, as a percentage", percent="3%", label="rental yield")
def rental_yield(percent, label):
    return gauge(percent, label)


@preset("rent_vs_buy", "renting against buying", rent="₹60,000", buy="₹1.2 lakh", left="rent", right="buy")
def rent_vs_buy(rent, buy, left="rent", right="buy"):
    out = ""
    for i, (head, value) in enumerate(((left, rent), (right, buy))):
        inner = mid(head, 70, 420, 36, .4 + i * .5, "big", "color:#1a55c0;text-transform:uppercase") + mid(value, 100, 420, 170, .6 + i * .5, "big", "color:#0d1b30") + mid("a month", 36, 420, 290, .8 + i * .5, "sans", "color:#5b6b85")
        out += box(50 + i * 480, 90, 420, 370, inner, .1 + i * .5)
    return out + box(455, 230, 90, 90, mid("vs", 44, 90, 16, 1.2, "sans", "color:#fff"), 1.1, "card fill", "border-radius:45px")


@preset("money_growth", "money put in became more", start="₹1 crore", end="₹2 crore", label="in five years")
def money_growth(start, end, label):
    coins = "".join(f'<ellipse class="pop" style="--d:{.2 + c * .5 + i * .07}" cx="{230 + c * 540}" cy="{400 - i * 27}" rx="92" ry="25" fill="url(#bl)" stroke="#fff" stroke-width="3"/>'
                    for c, n in ((0, 3), (1, 9)) for i in range(n))
    return svg(coins + path("M350 300Q500 250 640 170M640 170l-50 2M640 170l-22 44", 1.0)) + t(start, 100, 435, 70, .6, width=320) + t(end, 620, 30, 100, 1.4, "big b", 360) + t(label, 370, 440, 44, 1.6, "sans w", 300)


@preset("cost_breakdown", "several charges or costs are listed", title="what you really pay", items=[["base price", "₹2 crore"], ["stamp duty", "₹12 lakh"], ["registration", "₹30,000"]])
def cost_breakdown(title, items):
    out = t(title, None, 10, 50, .1, "sans w")
    for i, (name, value) in enumerate(items[:4]):
        inner = t(name, 34, 24, 40, .4 + i * .35, "sans", 440, "color:#0d1b30") + t(value, 500, 8, 70, .55 + i * .35, "big", 270, "color:#1a55c0;width:250px;text-align:right")
        out += box(110, 100 + i * 108, 780, 92, inner, .2 + i * .35)
    return out


@preset("record_sale", "a record or highest-ever price", price="₹3,00,000", label="record sale at Worli")
def record_sale(price, label):
    rays = "".join(f'<path class="pop" style="--d:{.2 + i * .03}" d="M500 270L{500 + 520 * math.cos(i * math.tau / 18):.0f} {270 + 520 * math.sin(i * math.tau / 18):.0f}L{500 + 520 * math.cos(i * math.tau / 18 + .13):.0f} {270 + 520 * math.sin(i * math.tau / 18 + .13):.0f}Z" fill="rgba(74,163,255,.16)"/>' for i in range(18))
    return svg(rays) + t(price, None, 130, 230, .5, "big b") + t(label, None, 390, 56, .9, "sans w")


# ---- place and reach

@preset("distance_route", "how far one place is from another", start="Worli", end="airport", distance="12 km")
def distance_route(start, end, distance):
    road = "M150 390C330 390 300 180 500 200S690 330 850 150"
    return (svg(path(road, .1, "rgba(255,255,255,.3)", 22, "draw") + path(road, .3, "#4aa3ff", 10) + pin(150, 390, .2) + pin(850, 150, 1.4))
            + t(start, 70, 420, 60, .5, width=380) + t(end, 700, 175, 60, 1.5, width=280) + t(distance, 340, 30, 130, 1.0, "big b", 400))


@preset("connectivity", "several places are close by, each with a time or distance", centre="your home", places=[["metro", "5 min"], ["airport", "20 min"], ["school", "2 km"], ["mall", "10 min"]])
def connectivity(centre, places):
    spots = ((200, 110), (800, 110), (200, 420), (800, 420))
    lines = "".join(path(f"M500 270L{x} {y}", .3 + i * .3, width=6) for i, (x, y) in enumerate(spots[:len(places[:4])]))
    out = svg(lines + pin(500, 280, .1, size=1.3))
    for i, ((name, far), (x, y)) in enumerate(zip(places[:4], spots)):
        out += box(x - 160, y - 65, 320, 130, mid(far, 66, 320, 8, .7 + i * .3, "big", "color:#1a55c0") + mid(name, 34, 320, 80, .8 + i * .3), .6 + i * .3)
    return out + t(centre, None, 300, 46, .5, "sans w")


@preset("metro_line", "a metro, rail or road line and its stops", title="new metro line", stops=["Colaba", "Worli", "Bandra", "airport"], here="Worli")
def metro_line(title, stops, here=""):
    stops, out, body = stops[:5], "", ""
    step = 800 / max(1, len(stops) - 1)
    body += path("M100 280H900", .2, "#4aa3ff", 20)
    for i, name in enumerate(stops):
        x, d, on = 100 + i * step, .4 + i * .3, str(name).lower() == str(here).lower()
        body += f'<circle class="pop" style="--d:{d}" cx="{x}" cy="280" r="{34 if on else 24}" fill="{"#4aa3ff" if on else "#fff"}" stroke="#fff" stroke-width="8"/>'
        if on:
            body += pin(x, 235, d + .4)
        out += t(name, int(x - step / 2) if i else 30, 340 if i % 2 == 0 else 400, 44, d + .1, "sans b" if on else "sans w", int(step) if len(stops) > 3 else 240, f"width:{int(min(step, 240))}px;text-align:center")
    return t(title, None, 30, 60, .1, "sans w") + svg(body) + out


@preset("travel_time", "the time it takes to reach somewhere", time="15 min", place="to the airport")
def travel_time(time, place):
    face = '<circle class="pop" style="--d:.1" cx="250" cy="270" r="190" fill="rgba(20,44,84,.85)" stroke="url(#bl)" stroke-width="22"/>'
    face += "".join(f'<line x1="{250 + 150 * math.sin(i * math.tau / 12):.0f}" y1="{270 - 150 * math.cos(i * math.tau / 12):.0f}" x2="{250 + 168 * math.sin(i * math.tau / 12):.0f}" y2="{270 - 168 * math.cos(i * math.tau / 12):.0f}" stroke="#fff" stroke-width="6"/>' for i in range(12))
    face += '<g class="pop" style="--d:.5">' + "</g>" + path("M250 270V140M250 270L340 310", .6, "#fff", 14)
    return svg(face) + t(time, 500, 160, 170, .8, "big b", 470) + t(place, 506, 350, 54, 1.1, "sans w", 470)


ICONS = ["M-30 20V-10L0-34L30-10V20H10V2H-10V20Z", "M-32 -6L0-24L32-6L0 12ZM-20 4V22Q0 34 20 22V4", "M-28-14H28L20 28H-20ZM-14-14Q-14-34 0-34T14-14",
         "M-6-30H6V-6H30V6H6V30H-6V6H-30V-6H-6Z", "M0-34L24 2H10L28 26H-28L-10 2H-24ZM-5 26H5V36H-5Z", "M-32 8Q-16-8 0 8T32 8M-32 24Q-16 8 0 24T32 24M-10-4V-28H14V-4",
         "M-34-12H-24V12H-34ZM-22-24H-12V24H-22ZM-12-5H12V5H-12ZM12-24H22V24H12ZM24-12H34V12H24Z"]


@preset("amenities_grid", "amenities or nearby things are listed", title="what you get", items=["pool", "gym", "garden", "clubhouse", "school", "hospital"])
def amenities_grid(title, items):
    icon = dict(school=1, college=1, mall=2, shopping=2, hospital=3, clinic=3, garden=4, park=4, pool=5, sea=5, gym=6, fitness=6)
    out = t(title, None, 0, 52, .1, "sans w")
    for i, name in enumerate(items[:6]):
        x, y, d = 80 + (i % 3) * 290, 90 + (i // 3) * 222, .25 + i * .2
        glyph = svg(f'<g transform="translate(130 72)"><circle r="54" fill="url(#bl)"/><path d="{ICONS[icon.get(str(name).lower().split()[-1], 0)]}" fill="#fff" stroke="#fff" stroke-width="5" stroke-linejoin="round"/></g>', 260, 200)
        out += box(x, y, 260, 200, glyph + mid(name, 38, 260, 142, d + .2), d)
    return out


@preset("top_localities", "places ranked or listed with their prices", title="price per square foot", items=[["Worli", "₹1.3 lakh"], ["Bandra", "₹90,000"], ["Andheri", "₹45,000"]])
def top_localities(title, items):
    out = t(title, None, 0, 50, .1, "sans w")
    top = max(number(v) * (100000 if "lakh" in str(v) else 10000000 if "crore" in str(v) else 1) for _, v in items) or 1
    for i, (name, value) in enumerate(items[:4]):
        share = number(value) * (100000 if "lakh" in str(value) else 10000000 if "crore" in str(value) else 1) / top
        y, d = 100 + i * 112, .25 + i * .35
        out += t(name, 40, y + 16, 48, d, "sans w", 220)
        out += box(280, y + 6, max(60, int(440 * share)), 74, "", d + .1, "a fill growx", "border-radius:12px;animation:growx .9s cubic-bezier(.2,.9,.2,1)")
        out += t(value, 295 + max(60, int(440 * share)), y + 8, 68, d + .6, "big w", 250)
    return out


@preset("sea_view", "a view is praised: sea, park, skyline", label="sea view")
def sea_view(label):
    scene = ('<clipPath id="win"><rect x="180" y="40" width="640" height="370" rx="26"/></clipPath><g class="pop" style="--d:.1"><g clip-path="url(#win)"><rect x="180" y="40" width="640" height="370" fill="#bfe0ff"/>'
             '<circle cx="660" cy="140" r="52" fill="#fff"/><rect x="180" y="240" width="640" height="170" fill="url(#bl)"/>'
             + "".join(f'<path class="draw" d="M180 {270 + i * 40}q40-22 80 0t80 0t80 0t80 0t80 0t80 0t80 0t80 0" stroke="rgba(255,255,255,.7)" stroke-width="6" style="--d:{.4 + i * .2}"/>' for i in range(4))
             + '</g><rect x="180" y="40" width="640" height="370" rx="26" fill="none" stroke="#fff" stroke-width="14"/><path d="M500 40V410" stroke="#fff" stroke-width="10"/></g>')
    return svg(scene) + t(label, None, 430, 90, .9)


# ---- the home itself

@preset("floor_plan", "a flat's layout or its rooms", label="2 BHK", rooms=["living room", "kitchen", "bedroom", "balcony"])
def floor_plan(label, rooms):
    walls = "M150 120H850V500H150ZM500 120V500M150 330H500M500 290H850"
    spots = ((150, 185, 350), (150, 385, 350), (500, 175, 350), (500, 365, 350))
    out = svg('<rect class="pop" style="--d:.1" x="150" y="120" width="700" height="380" fill="rgba(74,163,255,.2)"/>' + path(walls, .2, "#fff", 12, "draw"))
    for i, (name, (x, y, w)) in enumerate(zip(rooms[:4], spots)):
        out += t(name, x, y, 46, .9 + i * .25, "sans w", w, f"width:{w}px;text-align:center")
    return out + t(label, None, 0, 90, .3, "big b")


@preset("carpet_area", "carpet area against built-up or super built-up", inner="650 sq ft", outer="1,000 sq ft", inner_label="carpet area", outer_label="super built-up")
def carpet_area(inner, outer, inner_label, outer_label):
    body = '<rect class="pop" style="--d:.2" x="120" y="30" width="760" height="480" rx="20" fill="rgba(255,255,255,.14)" stroke="#fff" stroke-width="5" stroke-dasharray="18 12"/>'
    body += '<rect class="pop" style="--d:1.0" x="220" y="160" width="560" height="310" rx="14" fill="url(#bl)" stroke="#fff" stroke-width="6"/>'
    return (svg(body) + t(outer, None, 40, 60, .5) + t(outer_label, None, 110, 34, .6, "sans w")
            + t(inner, None, 220, 130, 1.3) + t(inner_label, None, 370, 46, 1.5, "sans w"))


@preset("area_size", "the size of one home or plot", area="2,400 sq ft", label="of living space")
def area_size(area, label):
    body = '<path class="pop" style="--d:.1" d="M500 120L860 270L500 420L140 270Z" fill="url(#bl)" stroke="#fff" stroke-width="6"/><path class="pop" style="--d:.1" d="M140 270V300L500 450L860 300V270L500 420Z" fill="#143f7e"/>'
    body += path("M130 235L465 95M535 95L870 235", .7, "#fff", 6, "draw") + path("M130 215v40M465 75v40M535 75v40M870 215v40", .9, "#fff", 6, "draw")
    return svg(body) + t(area, None, 205, 120, .6) + t(label, None, 455, 50, 1.0, "sans w")


@preset("floor_picker", "which floor the home is on", floor="21", label="floor, above the city")
def floor_picker(floor, label):
    body = "".join(f'<rect class="pop" style="--d:{.1 + (11 - i) * .06}" x="{170 if i != 3 else 140}" y="{40 + i * 40}" width="{230 if i != 3 else 290}" height="32" rx="6" fill="{"url(#bl)" if i == 3 else "rgba(255,255,255,.34)"}"/>' for i in range(12))
    body += path("M440 176H540", 1.0, "#fff", 8, "draw")
    return svg(body) + t(floor, 570, 80, 260, 1.1, "big b", 400) + t(label, 576, 350, 46, 1.4, "sans w", 410)


@preset("ready_keys", "keys, handover, ready to move", label="ready to move in")
def ready_keys(label):
    key = ('<g class="pop" style="--d:.2"><g transform="rotate(-18 500 210)"><circle cx="340" cy="210" r="110" fill="none" stroke="url(#bl)" stroke-width="56"/>'
           '<path d="M445 210H760M660 210V290M740 210V275" stroke="url(#bl)" stroke-width="48" stroke-linecap="round" fill="none"/></g></g>')
    return svg(key + tick(800, 90, .9, 52)) + t(label, None, 430, 90, .7)


# ---- time and progress

def timeline(title, steps):
    steps = steps[:4]
    gap = 760 / max(1, len(steps) - 1)
    out, body = t(title, None, 30, 56, .1, "sans w"), path("M120 270H880", .2, "#4aa3ff", 14)
    for i, (when, what) in enumerate(steps):
        x, d = 120 + i * gap, .4 + i * .4
        body += tick(x, 270, d, 34)
        out += t(when, int(x - 110), 140, 70, d + .1, "big w", 220, "width:220px;text-align:center") + t(what, int(x - 110), 330, 36, d + .2, "sans w", 220, "width:220px;text-align:center")
    return out + svg(body)


@preset("possession_timeline", "dates of launch, construction and possession", title="when you get your home", steps=[["2024", "launch"], ["2026", "structure"], ["2028", "possession"]])
def possession_timeline(title, steps):
    return timeline(title, steps)


@preset("buying_steps", "steps to buy, one after another", title="how you buy it", steps=["book", "agreement", "loan", "keys"])
def buying_steps(title, steps):
    out = t(title, None, 30, 56, .1, "sans w")
    for i, name in enumerate(steps[:4]):
        x, d = 40 + i * 240, .3 + i * .45
        out += box(x, 420 - (i + 1) * 70, 210, (i + 1) * 70 + 20, "", d, "a fill growy", "border-radius:16px 16px 6px 6px;animation:growy .7s cubic-bezier(.2,1.3,.4,1)")
        out += t(name, x, 420 - (i + 1) * 70 - 62, 42, d + .3, "sans w", 210, "width:210px;text-align:center")
    return out


@preset("construction_progress", "how much of a project is built", percent="70%", label="work complete")
def construction_progress(percent, label):
    done = round(min(number(percent), 100) / 10)
    body = "".join(f'<g class="pop" style="--d:{.1 + i * .1}"><rect x="140" y="{470 - i * 46}" width="280" height="40" rx="6" fill="{"url(#bl)" if i < done else "rgba(255,255,255,.14)"}" stroke="#fff" stroke-width="{2 if i < done else 1}"/>'
                   + "".join(f'<rect x="{165 + k * 64}" y="{478 - i * 46}" width="40" height="24" fill="#fff" opacity="{.75 if i < done else .12}"/>' for k in range(4)) + "</g>" for i in range(10))
    body += path("M110 510V20H330M110 70L200 20M300 20V90", .3, "#fff", 8, "draw")
    return svg(body) + t(percent, 500, 140, 220, .9, "big b", 450) + t(label, 508, 370, 56, 1.2, "sans w", 450)


@preset("calendar_date", "a launch, offer or handover date", month="March", year="2027", label="possession")
def calendar_date(month, year, label):
    head = box(0, 0, 460, 110, mid(month, 62, 460, 20, .5, "sans", "color:#fff;text-transform:uppercase"), 0, "a fill", "border-radius:28px 28px 0 0")
    return box(270, 30, 460, 390, head + mid(year, 190, 460, 160, .8, "big", "color:#0d1b30"), .1) + t(label, None, 440, 64, 1.1, "sans b")


# ---- demand and trust

@preset("units_left", "few homes are left", count="12", label="homes left")
def units_left(count, label):
    n = min(int(number(count)), 40)
    cells = "".join(f'<rect class="pop" style="--d:{.15 + i * .025}" x="{80 + (i % 8) * 52}" y="{110 + (i // 8) * 66}" width="42" height="54" rx="8" fill="{"url(#bl)" if i < n else "rgba(255,255,255,.2)"}"/>' for i in range(40))
    return svg(cells) + t(count, 560, 80, 260, .8, "big b", 400) + t(label, 566, 350, 64, 1.1, "sans w", 420)


@preset("sold_meter", "how much is already sold, or demand", percent="80%", label="already sold")
def sold_meter(percent, label):
    return gauge(percent, label)


@preset("demand_vs_supply", "demand is higher than supply, or the reverse", demand="demand", supply="supply", demand_size="90", supply_size="30")
def demand_vs_supply(demand, supply, demand_size="90", supply_size="30"):
    out = ""
    for i, (name, size) in enumerate(((demand, demand_size), (supply, supply_size))):
        w = int(120 + 700 * min(number(size), 100) / 100)
        out += t(name, 80, 60 + i * 220, 70, .2 + i * .5, "sans w" if i else "sans b")
        out += box(80, 160 + i * 220, w, 92, "", .4 + i * .5, "a fill growx", "border-radius:18px;animation:growx 1s ease-out" + (";filter:saturate(.3) brightness(1.2)" if i else ""))
    return out


def shield(label, sub):
    body = '<g class="pop" style="--d:.1"><path d="M250 50L420 110V270C420 380 340 450 250 490C160 450 80 380 80 270V110Z" fill="url(#bl)" stroke="#fff" stroke-width="10"/></g>'
    return svg(body + path("M175 268l55 56l105-118", .7, "#fff", 34, "draw")) + t(label, 480, 160, 140, .8, "big w", 500) + t(sub, 486, 330, 52, 1.1, "sans b", 500)


@preset("rera_approved", "RERA, a registration or an approval", label="RERA", sub="registered project")
def rera_approved(label, sub):
    return shield(label, sub)


@preset("clear_title", "papers are clean, verified, legal", label="clear title", sub="legally checked")
def clear_title(label, sub):
    return shield(label, sub)


@preset("documents", "papers to check before buying", title="check these first", items=["title deed", "approved plan", "occupancy certificate"])
def documents(title, items):
    out = t(title, None, 0, 54, .1, "sans w")
    for i, name in enumerate(items[:3]):
        x, d = 60 + i * 310, .3 + i * .45
        lines = "".join(f'<rect x="36" y="{56 + k * 34}" width="{188 - (k % 3) * 34}" height="14" rx="7" fill="#c3d3ee"/>' for k in range(6))
        out += box(x, 100, 260, 340, svg(lines + tick(210, 282, d + .5, 34), 260, 340), d)
        out += t(name, x - 20, 465, 38, d + .2, "sans w", 300, "width:300px;text-align:center")
    return out


@preset("warning", "a risk, a trap, something to beware of", label="hidden charges", sub="read the fine print")
def warning(label, sub):
    body = '<g class="pop" style="--d:.1"><path d="M500 30L690 340H310Z" fill="#e8432f" stroke="#fff" stroke-width="14" stroke-linejoin="round"/><path d="M500 130V240" stroke="#fff" stroke-width="34" stroke-linecap="round"/><circle cx="500" cy="293" r="21" fill="#fff"/></g>'
    return svg(body) + t(label, None, 365, 100, .6) + t(sub, None, 480, 44, .9, "sans r")


@preset("myth_fact", "a wrong belief and what is true", myth="prices only go up", fact="location decides", myth_head="myth", fact_head="fact")
def myth_fact(myth, fact, myth_head="myth", fact_head="fact"):
    a = box(60, 50, 880, 190, t(myth_head, 40, 24, 44, .4, "sans r", 300) + mid(myth, 76, 880, 92, .6, "sans", "color:#6b7890;text-decoration:line-through #e8432f 8px"), .2)
    b = box(60, 290, 880, 210, t(fact_head, 40, 26, 44, 1.4, "sans", 300, "color:#1a55c0") + mid(fact, 88, 880, 96, 1.6, "sans", "color:#0d1b30"), 1.2)
    return a + b


@preset("pros_cons", "the good and the bad of a choice", good=["sea view", "rare supply"], bad=["high price", "salt damage"])
def pros_cons(good, bad):
    out = ""
    for i, (items, head, colour) in enumerate(((good, "good", "#1a55c0"), (bad, "not so good", "#d63a28"))):
        inner = mid(head, 54, 430, 26, .3 + i * .4, "sans", f"color:{colour}")
        inner += "".join(mid(x, 44, 430, 124 + k * 90, .7 + i * .4 + k * .25, "sans") for k, x in enumerate(items[:3]))
        out += box(50 + i * 470, 60, 430, 420, inner, .1 + i * .4, style=f"border-top:14px solid {colour}")
    return out


@preset("before_after", "how it was and how it is now", before="mill land", after="luxury towers", before_head="then", after_head="now")
def before_after(before, after, before_head="then", after_head="now"):
    out = box(40, 140, 390, 260, mid(before_head, 40, 390, 36, .4, "sans", "color:#5b6b85") + mid(before, 66, 390, 118, .6, "sans"), .1)
    out += box(570, 140, 390, 260, mid(after_head, 40, 390, 36, 1.3, "sans", "color:#d6e8ff") + mid(after, 66, 390, 118, 1.5, "sans", "color:#fff"), 1.1, "card fill")
    return out + svg(path("M450 270H548M548 270l-34-30M548 270l-34 30", .8, "#fff", 14, "draw"))


@preset("big_number", "any one figure that matters", figure="150 km", label="of coastline")
def big_number(figure, label):
    return t(figure, None, 90, 320, .2, "big b") + svg(path("M300 430H700", .7, width=10)) + t(label, None, 455, 56, .9, "sans w")


@preset("call_now", "the closing line: call, message, visit", label="book a site visit", sub="message us today")
def call_now(label, sub):
    body = '<g class="pop" style="--d:.1"><circle cx="500" cy="150" r="120" fill="url(#bl)" stroke="#fff" stroke-width="8"/><path d="M455 95q-22 8-16 40q18 80 96 98q30 4 36-22l-38-24l-20 18q-34-16-50-52l20-18z" fill="#fff"/></g>'
    rings = "".join(f'<circle class="pop" style="--d:{.4 + i * .25}" cx="500" cy="150" r="{145 + i * 34}" fill="none" stroke="rgba(140,200,255,{.5 - i * .16})" stroke-width="6"/>' for i in range(3))
    return svg(rings + body) + t(label, None, 340, 90, .7) + t(sub, None, 455, 48, 1.0, "sans b")


def catalogue():
    """One line a graphic, for the director."""
    return "\n".join(f"| {name} | {when} | {', '.join(example)} |" for name, (when, example, _) in PRESETS.items())


# ---- more of the home and the project

def disc(x, y, r, delay, inner=""):
    rings = "".join(f'<circle class="ring" cx="{x}" cy="{y}" r="{r}" style="--d:{delay + .5 + i * .8}"/>' for i in range(2))
    return f'{rings}<g class="pop" style="--d:{delay}"><circle cx="{x}" cy="{y}" r="{r}" fill="url(#bl)" stroke="#fff" stroke-width="7"/>{inner}</g>'


def icon_card(glyph, label, sub):
    """One large symbol, the fact under it."""
    return svg(disc(500, 170, 150, .1, f'<g transform="translate(500 170)"><g class="sway">{glyph}</g></g>')) + t(label, None, 345, 92, .6) + t(sub, None, 455, 46, .9, "sans b")


def stats(items):
    out = ""
    for i, (figure, name) in enumerate(items[:3]):
        x, d = 50 + i * 310, .2 + i * .4
        out += box(x, 110, 280, 320, mid(figure, 150, 280, 60, d + .2, "big", "color:#1a55c0") + mid(name, 44, 280, 236, d + .4), d)
    return out


@preset("project_numbers", "the size of a project: towers, floors, homes, acres", items=[["4", "towers"], ["40", "floors"], ["600", "homes"]])
def project_numbers(items):
    return stats(items)


@preset("home_specs", "bedrooms, bathrooms, parking of one home", items=[["3", "bedrooms"], ["2", "bathrooms"], ["2", "parking"]])
def home_specs(items):
    return stats(items)


@preset("parking", "car parking", count="2", label="covered parking")
def parking(count, label):
    car = '<g class="pop" style="--d:.3"><path d="M120 340V280L165 200Q175 185 195 185H375Q395 185 405 200L450 280V340Z" fill="url(#bl)" stroke="#fff" stroke-width="7" stroke-linejoin="round"/><path d="M190 215H380L405 270H165Z" fill="#fff" opacity=".85"/><circle cx="185" cy="350" r="38" fill="#0d1b30" stroke="#fff" stroke-width="9"/><circle cx="385" cy="350" r="38" fill="#0d1b30" stroke="#fff" stroke-width="9"/></g>'
    return svg(car) + t(count, 540, 90, 260, .7, "big b", 420) + t(label, 546, 360, 56, 1.0, "sans w", 430)


@preset("security", "security, cameras, gated community", label="gated security", sub="round the clock")
def security(label, sub):
    return icon_card('<rect x="-80" y="-48" width="120" height="70" rx="14" fill="#fff"/><path d="M40 -30L90 -58V32L40 4Z" fill="#fff"/><path d="M-20 22V70H-70" stroke="#fff" stroke-width="16" fill="none"/><circle cx="-20" cy="-13" r="18" fill="#1a55c0"/>', label, sub)


@preset("green_living", "greenery, open space, clean air", label="open green space", sub="room to breathe")
def green_living(label, sub):
    return icon_card('<path d="M-78 62C-90 -40 0 -92 84 -78C90 20 30 92 -78 62Z" fill="#fff"/><path d="M-84 84Q-30 6 46 -44" stroke="#1a55c0" stroke-width="12" fill="none" stroke-linecap="round"/>', label, sub)


@preset("sunlight", "natural light, air, ventilation", label="full of light", sub="cross ventilation")
def sunlight(label, sub):
    rays = "".join(f'<path d="M{62 * math.cos(i * math.tau / 10):.0f} {62 * math.sin(i * math.tau / 10):.0f}L{100 * math.cos(i * math.tau / 10):.0f} {100 * math.sin(i * math.tau / 10):.0f}" stroke="#fff" stroke-width="15" stroke-linecap="round"/>' for i in range(10))
    return icon_card(f'<circle r="44" fill="#fff"/>{rays}', label, sub)


@preset("ceiling_height", "how high the ceilings are", height="11 ft", label="ceiling height")
def ceiling_height(height, label):
    room = '<g class="pop" style="--d:.1"><path d="M90 60H470V480H90Z" fill="rgba(74,163,255,.22)" stroke="#fff" stroke-width="9"/><path d="M130 480V360H260V480M320 250H420V350H320Z" fill="none" stroke="#fff" stroke-width="7"/></g>'
    return svg(room + path("M540 62V478M515 92L540 62L565 92M515 448L540 478L565 448", .6, "#fff", 10, "draw")) + t(height, 610, 130, 200, .9, "big b", 370) + t(label, 616, 370, 52, 1.2, "sans w", 370)


@preset("vastu", "vastu, or the direction a home faces", direction="east", label="facing, as per vastu")
def vastu(direction, label):
    ticks = "".join(f'<line x1="{270 + 160 * math.sin(i * math.tau / 24):.0f}" y1="{270 - 160 * math.cos(i * math.tau / 24):.0f}" x2="{270 + 180 * math.sin(i * math.tau / 24):.0f}" y2="{270 - 180 * math.cos(i * math.tau / 24):.0f}" stroke="#fff" stroke-width="5"/>' for i in range(24))
    turn = dict(north=0, east=90, south=180, west=270).get(str(direction).lower().split("-")[0], 0)
    needle = f'<g transform="rotate({turn} 270 270)"><g class="pop" style="--d:.7"><path d="M270 110L305 270H235Z" fill="#ff5a48"/><path d="M270 430L235 270H305Z" fill="#fff"/></g></g><circle cx="270" cy="270" r="20" fill="#0d1b30" stroke="#fff" stroke-width="6"/>'
    return svg(disc(270, 270, 210, .1) + ticks + needle) + t(direction, 540, 150, 170, .9, "big b", 440, "text-transform:uppercase") + t(label, 546, 350, 52, 1.2, "sans w", 440)


@preset("master_plan", "the zones of a township or layout", title="the master plan", items=["homes", "gardens", "club", "shops"])
def master_plan(title, items):
    zones = ((90, 100, 420, 240), (530, 100, 380, 150), (530, 270, 380, 230), (90, 360, 420, 140))
    out = t(title, None, 10, 56, .1, "sans w")
    for i, (name, (x, y, w, h)) in enumerate(zip(items[:4], zones)):
        out += box(x, y, w, h, mid(name, 60, w, h // 2 - 38, .5 + i * .3, "sans", "color:#fff"), .2 + i * .3, "card fill" if i % 2 == 0 else "glass")
    return out


@preset("builder_trust", "a developer's experience or projects delivered", figure="25", label="years of building")
def builder_trust(figure, label):
    medal = '<path class="pop" style="--d:.2" d="M180 320L130 500L215 460L265 525L300 350ZM340 320L390 500L305 460L255 525L220 350Z" fill="#1d5fc9"/>'
    return svg(medal + disc(260, 220, 170, .1, '<circle cx="260" cy="220" r="135" fill="none" stroke="#fff" stroke-width="4" stroke-dasharray="10 10"/>')) + t(figure, 110, 150, 140, .6, "big w", 300, "width:300px;text-align:center") + t(label, 500, 200, 70, .9, "sans w", 480)


@preset("rating", "a rating or score", score="4.8", label="buyer rating")
def rating(score, label):
    stars, n = "", number(score)
    for i in range(5):
        x = 200 + i * 150
        star = "L".join(f"{x + (64 if k % 2 == 0 else 28) * math.sin(k * math.pi / 5):.0f} {330 - (64 if k % 2 == 0 else 28) * math.cos(k * math.pi / 5):.0f}" for k in range(10))
        stars += f'<path class="pop" style="--d:{.4 + i * .18}" d="M{star}Z" fill="{"url(#bl)" if i < round(n) else "rgba(255,255,255,.22)"}" stroke="#fff" stroke-width="5"/>'
    return svg(stars) + t(score, None, 40, 200, .2, "big b") + t(label, None, 430, 56, 1.3, "sans w")


@preset("quote", "what a buyer or expert said", words="we found our forever home", who="a buyer")
def quote(words, who):
    mark = svg('<path class="pop" style="--d:.1" d="M110 190q0-90 90-110v35q-45 12-45 55h45v80h-90zM230 190q0-90 90-110v35q-45 12-45 55h45v80h-90z" fill="url(#bl)"/>')
    parts = str(words).split()
    half = (len(parts) + 1) // 2
    lines = [" ".join(parts[:half]), " ".join(parts[half:])]
    size = fit(max(lines, key=len), 76, 880)
    return box(60, 60, 880, 420, "", .1, "glass") + mark + "".join(t(x, None, 230 + i * 90, size, .5 + i * .3, "sans w") for i, x in enumerate(lines)) + t(who, None, 442, 36, 1.2, "sans b")


# ---- offers and payment

@preset("payment_plan", "how the payment is split over time", title="payment plan", stages=[["10%", "on booking"], ["80%", "while building"], ["10%", "on keys"]])
def payment_plan(title, stages):
    out, x = t(title, None, 30, 60, .1, "sans w"), 70
    total = sum(number(s) for s, _ in stages[:4]) or 1
    for i, (share, when) in enumerate(stages[:4]):
        w, d = max(150, int(860 * number(share) / total) - 12) if len(stages) < 3 else int(150 + (860 - 150 * len(stages[:4])) * number(share) / total) - 12, .3 + i * .5
        out += box(x, 210, w, 110, mid(share, 66, w, 20, d + .3, "big", "color:#fff"), d, "a fill growx", "border-radius:16px;animation:growx .8s ease-out")
        out += t(when, x, 345 + (i % 2) * 60, 38, d + .4, "sans w", w, f"width:{w}px;text-align:center")
        x += w + 12
    return out


@preset("offer", "a discount, scheme or limited offer", offer="no stamp duty", sub="only this month")
def offer(offer, sub):
    ribbon = '<g class="pop" style="--d:.1"><path d="M40 130H960L900 265L960 400H40L100 265Z" fill="url(#bl)" stroke="#fff" stroke-width="7"/></g>'
    return svg(ribbon) + t(offer, None, 190, 150, .5, width=760) + t(sub, None, 440, 52, 1.0, "sans r")


@preset("free_gift", "something comes free with the home", label="free modular kitchen", sub="with every booking")
def free_gift(label, sub):
    gift = ('<rect x="-75" y="-20" width="150" height="90" fill="#fff"/><rect x="-90" y="-55" width="180" height="40" rx="6" fill="#fff"/><path d="M0 -55V70" stroke="#1a55c0" stroke-width="24"/>'
            '<path d="M0 -60C-60 -120 -90 -60 0 -55C90 -60 60 -120 0 -60Z" fill="none" stroke="#fff" stroke-width="13"/>')
    return icon_card(gift, label, sub)


@preset("bank_loan", "banks have approved the project, loans are available", label="bank loan approved", sub="from leading banks")
def bank_loan(label, sub):
    return icon_card('<path d="M-90 -35L0 -90L90 -35Z" fill="#fff"/><path d="M-62 -18V45M-20 -18V45M22 -18V45M64 -18V45" stroke="#fff" stroke-width="20"/><rect x="-92" y="55" width="184" height="24" fill="#fff"/>', label, sub)


@preset("tax_saving", "tax saved or a benefit", amount="₹2 lakh", label="tax benefit every year")
def tax_saving(amount, label):
    pig = '<g class="pop" style="--d:.2"><ellipse cx="260" cy="290" rx="170" ry="125" fill="url(#bl)" stroke="#fff" stroke-width="7"/><circle cx="415" cy="275" r="55" fill="url(#bl)" stroke="#fff" stroke-width="7"/><path d="M170 395v60M340 395v60M200 180l-25-55 80 35" stroke="#fff" stroke-width="22" stroke-linecap="round" fill="none"/><circle cx="345" cy="250" r="12" fill="#fff"/></g>'
    return svg(pig + '<circle class="pop" style="--d:.9" cx="255" cy="90" r="46" fill="#fff" stroke="#3d97f5" stroke-width="12"/>') + t(amount, 520, 150, 170, .9, "big b", 450) + t(label, 526, 340, 52, 1.2, "sans w", 450)


@preset("maintenance", "monthly upkeep or society charges", amount="₹8,000", label="maintenance every month")
def maintenance(amount, label):
    wrench = '<g class="pop" style="--d:.2"><path d="M150 420L290 280Q260 200 325 145Q360 118 405 125L350 180L365 235L420 250L475 195Q485 250 455 285Q400 345 325 315L185 455Q165 475 148 455Q132 438 150 420Z" fill="url(#bl)" stroke="#fff" stroke-width="7" stroke-linejoin="round"/></g>'
    return svg(wrench) + t(amount, 540, 140, 180, .7, "big b", 430) + t(label, 546, 340, 50, 1.0, "sans w", 430)


@preset("hurry", "prices rise soon, an offer ends, time is short", time="30 days", label="before prices go up")
def hurry(time, label):
    glass = '<g class="pop" style="--d:.1"><path d="M160 70H400M160 470H400" stroke="#fff" stroke-width="30" stroke-linecap="round"/><path d="M185 90Q185 200 260 270Q185 340 185 450H375Q375 340 300 270Q375 200 375 90Z" fill="rgba(74,163,255,.25)" stroke="#fff" stroke-width="10"/></g>'
    sand = '<path class="pop" style="--d:.5" d="M225 160H335Q320 215 280 250Q240 215 225 160ZM200 448Q215 380 280 360Q345 380 360 448Z" fill="#ff5a48"/>'
    return svg(glass + sand) + t(time, 500, 130, 190, .8, "big b", 480) + t(label, 506, 345, 56, 1.1, "sans w", 470)


@preset("new_launch", "a new project or phase is launched", label="new launch", sub="bookings open")
def new_launch(label, sub):
    burst = "".join(f'<path class="pop" style="--d:{.2 + i * .03}" d="M{500 + 250 * math.cos(i * math.tau / 24):.0f} {200 + 130 * math.sin(i * math.tau / 24):.0f}L{500 + (420 if i % 2 else 360) * math.cos(i * math.tau / 24):.0f} {200 + (200 if i % 2 else 175) * math.sin(i * math.tau / 24):.0f}" stroke="#8cc8ff" stroke-width="12" stroke-linecap="round"/>' for i in range(24))
    return svg(burst) + t(label, None, 115, 170, .4, "big b", 560) + t(sub, None, 455, 56, 1.0, "sans w")


# ---- market and place

@preset("share_of_100", "so many out of every hundred", count="10", label="can be built on", head="of every 100")
def share_of_100(count, label, head="of every 100"):
    n = min(100, int(number(count)))
    cells = "".join(f'<rect class="pop" style="--d:{.1 + (i % 20) * .02 + (i // 20) * .08 + (.6 if i < n else 0)}" x="{80 + (i % 20) * 42}" y="{85 + (i // 20) * 46}" width="34" height="36" rx="7" fill="{"url(#bl)" if i < n else "rgba(255,255,255,.22)"}"/>' for i in range(100))
    return t(head, None, 8, 48, .1, "sans w") + svg(cells) + t(count, 90, 320, 180, 1.3, "big b", 300) + t(label, 90 + int(.5 * 180 * len(str(count))) + 40, 385, 56, 1.5, "sans w", 560)


@preset("locality_pin", "a locality is introduced", place="Worli", line="the heart of the city")
def locality_pin(place, line):
    ground = "".join(f'<path d="M{150 + i * 100} 250L{-60 + i * 160} 440" stroke="rgba(140,200,255,.3)" stroke-width="3"/>' for i in range(8))
    ground += "".join(f'<path d="M{150 - k * 52} {250 + k * 47}H{850 + k * 52}" stroke="rgba(140,200,255,.3)" stroke-width="3"/>' for k in range(5))
    rings = "".join(f'<ellipse class="pop" style="--d:{.7 + i * .2}" cx="500" cy="330" rx="{80 + i * 70}" ry="{26 + i * 22}" fill="none" stroke="rgba(140,200,255,{.8 - i * .22})" stroke-width="7"/>' for i in range(3))
    return svg(ground + rings + pin(500, 330, .2, size=2.6)) + t(place, None, 400, 110, 1.0) + t(line, None, 505, 34, 1.3, "sans b")


@preset("new_infrastructure", "a new road, bridge, airport or metro lifts an area", label="coastal road", sub="changes the whole area")
def new_infrastructure(label, sub):
    bridge = path("M40 300H960", .2, "#fff", 22, "draw") + path("M60 300Q280 40 500 300Q720 40 940 300", .5, "#4aa3ff", 14)
    bridge += "".join(path(f"M{x} 300V{int(300 - 130 * math.sin(math.pi * ((x - 60) % 440) / 440))}", .9, "#8cc8ff", 6, "draw") for x in range(115, 940, 55))
    bridge += path("M60 300V380M500 300V380M940 300V380", .4, "#fff", 26, "draw")
    return svg(bridge) + t(label, None, 395, 100, 1.1) + t(sub, None, 500, 34, 1.4, "sans b")


@preset("city_growth", "a city or area is growing", label="the city is moving north", sub="and prices follow")
def city_growth(label, sub):
    towers = "".join(f'<g class="pop" style="--d:{.1 + i * .14}"><rect x="{110 + i * 98}" y="{330 - 34 * i - (i % 3) * 12}" width="76" height="{34 * i + 40 + (i % 3) * 12}" rx="6" fill="url(#bl)" stroke="#fff" stroke-width="3"/>'
                     + "".join(f'<rect x="{124 + i * 98}" y="{345 - 34 * i - (i % 3) * 12 + k * 30}" width="48" height="10" fill="#fff" opacity=".7"/>' for k in range(i + 1)) + "</g>" for i in range(8))
    return svg(towers + path("M130 260L850 20M850 20l-60 -2M850 20l-28 52", 1.2, "#fff", 10, "draw")) + t(label, None, 395, 72, .9) + t(sub, None, 480, 42, 1.3, "sans b")


@preset("global_buyers", "NRIs or buyers from abroad", label="NRI buyers", sub="from across the world")
def global_buyers(label, sub):
    globe = ('<circle r="92" fill="none" stroke="#fff" stroke-width="10"/><ellipse rx="42" ry="92" fill="none" stroke="#fff" stroke-width="7"/><path d="M-92 0H92M-80 -46H80M-80 46H80" stroke="#fff" stroke-width="7"/>')
    return icon_card(globe, label, sub)


@preset("who_its_for", "who should buy: families, investors", title="made for", items=["families", "investors", "first home"])
def who_its_for(title, items):
    out = t(title, None, 20, 60, .1, "sans w")
    for i, name in enumerate(items[:3]):
        x, d = 60 + i * 310, .3 + i * .4
        people = svg(disc(130, 92, 56, d + .2, '<circle cx="130" cy="78" r="18" fill="#fff"/><path d="M98 122q4-28 32-28t32 28z" fill="#fff"/>'), 260, 180)
        out += box(x, 130, 260, 310, people + mid(name, 46, 260, 205, d + .4), d)
    return out


@preset("reasons", "a few reasons or highlights, one after another", title="why here", items=["sea on your doorstep", "rare supply", "value keeps rising"])
def reasons(title, items):
    out = t(title, None, 10, 64, .1, "sans w")
    for i, name in enumerate(items[:4]):
        d = .3 + i * .4
        out += box(130, 110 + i * 104, 740, 88, svg(tick(56, 44, d + .3, 26), 120, 88) + t(name, 108, 20, 42, d + .2, "sans", 610, "color:#0d1b30"), d)
    return out


@preset("question_hook", "the video opens on a question", question="should you buy now", sub="watch till the end")
def question_hook(question, sub):
    marks = "".join(f'<text class="pop" style="--d:{.2 + i * .2}" x="{x}" y="{y}" font-family="DepthBig" font-weight="800" font-size="{s}" fill="url(#bl)">?</text>' for i, (x, y, s) in enumerate(((60, 200, 190), (850, 170, 150), (470, 190, 240))))
    return svg(marks) + t(question, None, 260, 120, .7) + t(sub, None, 420, 48, 1.1, "sans b")


@preset("follow_end", "the very end: follow, comment, message", label="follow for more", handle="@yourpage")
def follow_end(label, handle):
    heart = '<path d="M0 62C-110 -10 -62 -92 0 -40C62 -92 110 -10 0 62Z" fill="#fff"/>'
    return icon_card(heart, label, handle)
