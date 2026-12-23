"""Diagrams the AI composes for one line of the talk: it chooses the kind and writes the content, the page draws and animates it."""
KINDS = dict(
    search="a search bar that types the query (title), with result rows (items, optional)",
    flow="2 to 4 connected steps or actors (items are short labels), lighting up in order",
    bars="a bar chart: items are labels, values their heights 0 to 100, highlight the index of the bar that matters",
    dots="a grid of 50 dots where `value` percent light up (title says what they are)",
    stat="one huge number (value, as spoken, e.g. '27', '10x', '0.17%') with a small label (title)",
    cards="1 to 3 review or message cards (items are the short texts, title optional), dropping in one by one",
    checklist="2 to 4 short lines in a panel, each ticked (or crossed when bad is true) in turn",
    progress="a count filling up: `value` segments (2 to 30) light one by one under a big counter, title is the unit, e.g. ROUND with value 15",
    versus="two things side by side (items: the weak one, then the strong one)",
)
MOST, GAP = 8, 1.2


def choose(wanted, words):
    """Valid, spaced apart, never the same kind twice in a row and at most twice in a video. wanted: dicts."""
    out, used, last_t, last_kind = [], {}, -GAP, ""
    for g in sorted(wanted, key=lambda g: g["word"]):
        kind, i = g.get("kind"), g["word"]
        items = [" ".join(str(x).split())[:34] for x in g.get("items") or [] if str(x).strip()][:4]
        need = dict(flow=2, bars=2, checklist=2, versus=2, cards=1).get(kind, 0)
        if kind not in KINDS or not 0 <= i < len(words) or words[i].start - last_t < GAP or kind == last_kind or used.get(kind, 0) >= 2:
            continue
        if len(items) < need or (kind in ("stat", "dots", "progress") and not str(g.get("value") or "").strip()) or (kind == "search" and not str(g.get("title") or "").strip()) or (kind == "stat" and str(g.get("value")).strip() in ("0", "1")):
            continue
        out.append({**g, "items": items, "title": " ".join(str(g.get("title") or "").split())[:44], "value": str(g.get("value") or "").strip()[:8]})
        used[kind] = used.get(kind, 0) + 1
        last_t, last_kind = words[i].start, kind
    return out[:MOST]


def place(head, H):
    """Above the hair when there is room, else under the chin (then the captions move below). None when neither fits."""
    hh = head["chin"] - head["top"]
    hair = head["top"] - .4 * hh
    if hair - 130 >= 320:
        return dict(x=80, y=130, w=920, h=round(min(520, hair - 130)), band=None)
    y = round(head["chin"] + 40)
    bottom = min(1440, round(.75 * H))  # the Reels safe line
    y = round(head["chin"] + 30)
    h = min(460, bottom - 224 - y)
    if h < 200:
        return None
    return dict(x=80, y=y, w=920, h=h, band=[y + h + 8, bottom])
