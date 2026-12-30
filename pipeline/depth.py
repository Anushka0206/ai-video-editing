"""The Depth style: the presenter stays in front; big words, picture walls and graphics live behind them.

The AI director picks a tool for every part of the talk (scene_kit/depth/guide.md). HyperFrames draws the lettering as two layers on one
double-height page (top half behind the presenter, bottom half in front), and Python cuts the presenter out and puts everything together.
"""
import difflib
import json
import re
import shutil
from concurrent.futures import ThreadPoolExecutor
import subprocess
from pathlib import Path

import cv2
import numpy as np

from . import proofread
from . import ai_director, archway, broll, depth_design, depth_effects, depth_presets, depth_sets, media, motion, music, render, scene_matte, scene_sfx, scene_theme, sound_clean
from .schema import ROOT, read_json, write_json

W, H, FPS = 1080, 1920, 30
KIT = ROOT / "scene_kit" / "depth"
GOLD = "#3f8fc4"  # the fallback accent for maps and drawings: the reference's steel blue
MOVES = ("blur", "pixel", "flash", "slide", "glitch")
# the change a section gets when the director names none: the reference never cuts flat into a new idea
USUAL = dict(hit="glitch", punch="glitch", panels="pixel", wall="slide", ring="slide", map="blur", slam="flash", stack="blur", giant="flash", custom="slide", showcase="pixel", broll="slide", cards="slide", cascade="blur")
LOOKS = ("white", "grey", "sky", "navy", "red", "cyan")  # the reference's lettering, drawn by page.html
TOOLS = ("speaker", "wall", "labels", "stack", "giant", "hit", "layers", "slam", "pin", "panels", "logos", "punch", "map", "custom", "showcase", "broll", "cards", "cascade", "money", "tags", "plan", "split", "build", "house", "plot", "crane", "stamp", "checklist", "spotlight", "design", "effect")
BEHIND = ("effect", "design", "build", "house", "plot", "crane", "stamp", "checklist", "spotlight", "tags", "plan", "split", "money", "cards", "cascade", "broll", "showcase", "wall", "labels", "stack", "giant", "hit", "layers", "slam", "pin", "panels", "logos", "punch", "map", "custom")  # these need the presenter cut out
RING = ((540, 392), (188, 455), (892, 455), (188, 948), (892, 948))  # photo cards: three across the top, one at each shoulder
TILT = (0.0, -3.0, 3.0, -3.0, 3.0)  # a slight, mirrored fan
CARD = (326, 452)
WALL = ((40, 330, 260, 320), (330, 190, 240, 290), (610, 240, 250, 310), (800, 540, 240, 300), (40, 700, 240, 300), (790, 890, 250, 300))
LOGOS = ((170, 420), (910, 380), (130, 800), (940, 760), (540, 300))
MAPS = ROOT / "assets" / "maps" / "countries_ind.json"  # Natural Earth (public domain), the borders as India draws them
CALLED = {"usa": "united states of america", "us": "united states of america", "america": "united states of america", "united states": "united states of america",
          "uk": "united kingdom", "britain": "united kingdom", "uae": "united arab emirates", "globe": "world", "worldwide": "world"}
# the two tall boards that stand in the room behind the presenter, as the reference's listing screens do
BOARDS = (((0, 380), (450, 480), (450, 1400), (0, 1540)), ((630, 480), (1080, 380), (1080, 1540), (630, 1400)))
BOARD = (520, 960)
PANELS = (((20, 560), (430, 630), (430, 1190), (20, 1290)), ((650, 630), (1060, 560), (1060, 1290), (650, 1190)))


def ease(x):
    x = min(1.0, max(0.0, x))
    return 1 - (1 - x) ** 3


# ------------------------------------------------------------------ the plan
def span(value, first, last):
    """[a, b] inside the beat, or None."""
    try:
        a, b = (int(value[0]), int(value[-1])) if isinstance(value, (list, tuple)) else (int(value), int(value))
    except (TypeError, ValueError, IndexError):
        return None
    a, b = max(first, min(a, last)), max(first, min(b, last))
    return [min(a, b), max(a, b)]


def clean_beat(raw, a, b):
    tool = raw.get("tool") if raw.get("tool") in TOOLS else "speaker"
    beat = dict(first=a, last=b, tool=tool, shots=[], move=raw.get("transition") if raw.get("transition") in MOVES else None)
    if raw.get("look") in LOOKS:
        beat["look"] = raw["look"]
    if tool in ("wall", "labels", "panels", "broll", "cards"):
        queries = [q for q in (archway.clean_query(x) for x in (raw.get("queries") or [])[:6]) if q]
        step = max(1, (b - a + 1) // max(1, len(queries)))
        beat["shots"] = [dict(query=q, first=min(b, a + k * step), last=min(b, a + (k + 1) * step - 1)) for k, q in enumerate(queries)]
        if tool == "labels":
            beat["labels"] = [s for s in (span(x, a, b) for x in (raw.get("labels") or [])[:3]) if s]
    if tool == "showcase":
        boards = []
        for x in [x for x in (raw.get("boards") or []) if isinstance(x, dict)][:2]:
            query, sign = archway.clean_query(x.get("query") or ""), " ".join(str(x.get("sign") or "").split())
            title = span(x.get("title"), a, b) if x.get("title") else None
            if query:
                board = dict(query=query)
                if title:  # moving footage that carries the figure said about it: one side of a comparison
                    board.update(title=title, lines=[s for s in (span(v, a, b) for v in (x.get("lines") or [])[:2]) if s])
                boards.append(board)
            elif sign and len(sign) <= 14 and not re.search(r"\d", sign):  # a sign never carries a figure of its own
                boards.append(dict(sign=sign))
            elif title:  # a card says only what was said
                boards.append(dict(title=title, lines=[s for s in (span(v, a, b) for v in (x.get("lines") or [])[:3]) if s]))
        beat["boards"] = boards
    if tool == "tags":  # price or fact cards: every word on them is one that was spoken
        cards = [x for x in (raw.get("tags") or []) if isinstance(x, dict)][:2]
        cards = [dict(title=span(x.get("title"), a, b), line=span(x.get("line"), a, b) if x.get("line") else None) for x in cards]
        beat["tags"] = [x for x in cards if x["title"]]
    if tool == "design" and raw.get("preset"):  # a ready graphic, filled with this video's words
        raw = dict(raw, html=depth_presets.build(str(raw["preset"]), raw.get("values")))
    if tool == "design":  # the director's own graphic; checked against the words before it is drawn
        beat["html"] = raw.get("html")
    if tool == "effect":  # one of the earlier library effects, on words that were said
        beat["effect"] = raw.get("effect") if raw.get("effect") in depth_effects.EFFECTS else None
    if tool == "checklist":
        beat["items"] = [dict(title=s) for s in (span(x, a, b) for x in (raw.get("items") or [])[:3]) if s]
    if tool == "plan":
        beat["labels"] = [s for s in (span(x, a, b) for x in (raw.get("labels") or [])[:2]) if s]
    if tool == "split":  # one frame, two places: each side is filmed footage and the name said for it
        sides = [x for x in (raw.get("sides") or []) if isinstance(x, dict)][:2]
        sides = [dict(query=archway.clean_query(x.get("query") or ""), title=span(x.get("title"), a, b)) for x in sides]
        beat["sides"] = sides if len(sides) == 2 and all(x["query"] and x["title"] for x in sides) else []
    for key in ("words", "word", "small", "front", "back"):
        if key in raw:
            beat[key] = span(raw[key], a, b)
    if tool == "map":
        beat["place"] = str(raw.get("place") or "")[:40]
    if tool == "cascade":
        beat["under"] = archway.clean_query(raw.get("under") or "")
    if tool == "custom":
        beat["idea"] = " ".join(str(raw.get("idea") or "").split())[:240]
        beat["under"] = archway.clean_query(raw.get("under") or "")
    return beat


def steps(words, s):
    """The words of s as two or three lines, each arriving when it is said. A piece the speech model split off ("-facing") stays with its word."""
    ids = []
    for i in range(s[0], s[1] + 1):
        if ids and words[i].text[:1] in "-,.%":
            ids[-1].append(i)
        else:
            ids.append([i])
    if len(ids) < 3:
        groups = [[g] for g in ids]
    elif len(ids) == 3:
        groups = [ids[:1], ids[1:2], ids[2:]]
    else:
        groups = [ids[:1], ids[1:-1], ids[-1:]]
    return [dict(text=" ".join("".join(words[i].text for i in unit).strip(".,?!;:\"'") for unit in g), at=round(words[g[0][0]].start, 3)) for g in groups]


def spoken_line(words, s):
    """The words of s as one line, a split figure rejoined, money with its sign."""
    line = " ".join(x["text"] for x in steps(words, s))
    line = re.sub(r"\bRs\b\.?\s*", "\u20b9", line)
    if "\u20b9" not in line and re.search(r"\d.*\b(lakhs?|crores?|rupees)\b|\d[\d, -]*\brupees\b", line, re.I):
        line = "\u20b9" + re.sub(r"\s*\brupees\b", "", line, flags=re.I)
    return line


def normalise(raw, count):
    """Beats that cover every word once. The owner wants no limit on how often a tool or a new animation is used."""
    beats, at = [], 0
    for item in sorted((x for x in raw.get("beats") or [] if isinstance(x, dict)), key=lambda x: x.get("first", 0)):
        try:
            a, b = max(at, int(item["first"])), min(count - 1, int(item["last"]))
        except (KeyError, TypeError, ValueError):
            continue
        if b < a:
            continue
        if a > at:
            beats.append(clean_beat({}, at, a - 1))
        beat = clean_beat(item, a, b)
        tool = beat["tool"]
        need = dict(stack="words", slam="words", pin="words", giant="word", hit="word", layers="back", punch="words", map="words", custom="words", showcase="boards", cascade="words", tags="tags", split="sides", checklist="items", stamp="words", design="html", effect="words").get(tool)
        if (need and not beat.get(need)) or (tool == "effect" and not beat.get("effect")):
            beat["tool"], beat["shots"] = "speaker", []
        beats.append(beat)
        at = b + 1
    if at < count:
        beats.append(clean_beat({}, at, count - 1))
    return beats


def rules_plan(words):
    """Without the director: a big word every other sentence and one statement at the end. Plain, but never broken."""
    beats, start = [], 0
    ends = [i for i, w in enumerate(words) if w.text.rstrip().endswith((".", "?", "!"))] or [len(words) - 1]
    ends[-1] = len(words) - 1
    for n, b in enumerate(ends):
        best = max(range(start, b + 1), key=lambda i: len(archway.plain(words[i].text)))
        if n == len(ends) - 1:
            beats.append(dict(first=start, last=b, tool="layers", front=start, back=best))
        else:
            beats.append(dict(first=start, last=b, tool="giant" if n % 2 == 0 else "speaker", word=best))
        start = b + 1
    return dict(beats=beats, accent=GOLD, mood="upbeat")


def ask_director(words, cfg, frames):
    text = " ".join(f"{i}:{w.text}" for i, w in enumerate(words))
    user = f"The talk, {len(words)} words, numbered 0 to {len(words) - 1}:\n{text}\n\nStarting second of each sentence: " + \
        ", ".join(f"word {i} at {w.start:.1f}s" for i, w in enumerate(words) if i == 0 or words[i - 1].text.rstrip().endswith((".", "?", "!")))
    guide = (KIT / "guide.md").read_text(encoding="utf-8")
    user += f"\n\nThis talk is {words[-1].end:.0f} seconds long: there is no limit on tools. Show what is said with footage (`broll`, `showcase`), photos, big lettering, `money` and `pin`; where a line deserves a graphic of its own, write it with `design`."
    try:
        said = ai_director.call_api(user, cfg, system=guide, images=frames)
    except RuntimeError:
        if not frames:
            raise
        said = ai_director.call_api(user, cfg, system=guide)
    raw = json.loads(said[said.find("{"):said.rfind("}") + 1])
    if not raw.get("beats"):
        raise ValueError("the director sent no beats")
    return raw


def check_footage(beats, words, cfg, folder, call=None):
    """The same strict look at what the search found as in Archway."""
    rows = [dict(show="gallery", shots=b["shots"]) for b in beats if b["shots"]]
    under = [(b, dict(query=b["under"], first=b["first"], last=b["last"])) for b in beats if b.get("under")]  # full-screen footage is looked at too
    rows += [dict(show="gallery", shots=[shot]) for _, shot in under]
    result = archway.check_footage(rows, words, cfg, folder, call)
    for (beat, shot), row in zip(under, rows[len(rows) - len(under):]):
        beat["under"] = row["shots"][0]["query"] if row["shots"] else ""
    return result


def contact():
    """Only what the owner wrote into scene_kit/brand.json; a number or a name is never made up."""
    c = read_json(ROOT / "scene_kit" / "brand.json").get("contact") or {}
    return c if c.get("phone") or c.get("handle") else None


def torn(img, by):
    """The picture cut into eight strips that slide apart, further as `by` goes from 0 to 1."""
    out, tall = img.copy(), max(1, img.shape[0] // 8)
    for k, y in enumerate(range(0, img.shape[0], tall)):
        out[y:y + tall] = np.roll(img[y:y + tall], int((1 if k % 2 else -1) * by * img.shape[1] * .18), axis=1)
    return out


def logos():
    """The owner's own logos (assets/logos); nobody else's mark is ever shown."""
    folder = ROOT / "assets" / "logos"
    return sorted(p for p in folder.glob("*") if p.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp")) if folder.is_dir() else []


def outline(place, box=(940, 560)):
    """A country, or the world, as one SVG path fitted into box: (path, width, height), or None when there is no such place."""
    key = str(place).strip().lower()
    key = CALLED.get(key, key)
    if not key or not MAPS.is_file():
        return None
    lands = read_json(MAPS)
    size = lambda r: float(np.ptp(np.array(r), axis=0).prod())
    if key == "world":
        rings = [r for name, group in lands.items() if name != "Antarctica" for r in group if size(r) > 4]
        squeeze = 1.0
    else:
        rings = next((group for name, group in lands.items() if name.lower() == key), None)
        if not rings:
            return None
        main = np.array(max(rings, key=size)).mean(axis=0)
        rings = [r for r in rings if np.abs(np.array(r).mean(axis=0) - main).max() < 25]  # far islands and territories would shrink the country
        squeeze = float(np.cos(np.radians(main[1])))
    pts = [np.array(r, np.float64) * (squeeze, -1) for r in rings]
    low = np.min([p.min(axis=0) for p in pts], axis=0)
    wide = np.max([p.max(axis=0) for p in pts], axis=0) - low
    k = float(min(box[0] / wide[0], box[1] / wide[1]))
    path = "".join("M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in (p - low) * k) + "Z" for p in pts)
    return path, int(wide[0] * k) + 1, int(wide[1] * k) + 1


def lockup(words, s):
    """A phrase as stacked lines: each weighty word large, the little words small between them."""
    lines = []
    for i in range(s[0], s[1] + 1):
        w = archway.plain(words[i].text) or words[i].text
        little = w.lower() in archway.SMALL_WORDS
        if lines and lines[-1]["little"] == little and (little or len(lines[-1]["text"]) + len(w) < 11):
            lines[-1]["text"] += " " + w
        else:
            lines.append(dict(text=w, little=little, at=round(words[i].start, 3)))
    while len(lines) > 3:
        last = lines.pop()
        lines[-1] = dict(text=lines[-1]["text"] + " " + last["text"], little=lines[-1]["little"] and last["little"], at=lines[-1]["at"])
    lines[0]["text"] = lines[0]["text"][:1].upper() + lines[0]["text"][1:]
    return lines


def two_lines(t):
    """A long name on two lines, so it stays large."""
    parts = t.split()
    if len(t) <= 11 or len(parts) < 2:
        return t
    cut = min(range(1, len(parts)), key=lambda k: abs(len(" ".join(parts[:k])) - len(" ".join(parts[k:]))))
    return " ".join(parts[:cut]) + "\n" + " ".join(parts[cut:])


def layout(beats, words, duration, chin, hair):
    """(what happens behind the presenter, the lettering items, pictures that were not found)."""
    shows, items, missing, moves = [], [], [], []
    said, shown = set(), set()  # word numbers already on screen as big lettering; big texts already used
    cap_y = int(min(1340, max(1180, chin + 230)))
    top = int(max(330, hair - 30))
    at = lambda i: round(words[i].start, 3)
    text = lambda s: " ".join(archway.plain(w.text) or w.text for w in words[s[0]:s[1] + 1])

    def big(s, limit=4):
        s = [s[0], min(s[1], s[0] + limit - 1)]
        t = text(s)
        if t.lower() in shown:
            return None, s
        shown.add(t.lower())
        said.update(range(s[0], s[1] + 1))
        return t, s

    for n, beat in enumerate(beats):
        start = 0.0 if n == 0 else at(beat["first"])
        stop = round(duration if n == len(beats) - 1 else at(beats[n + 1]["first"]), 3)
        tool, row = beat["tool"], dict(start=start, stop=stop, tool=beat["tool"], tiles=[])
        before = len(items)
        move = beat["move"] or USUAL.get(tool)
        if move in ("flash", "glitch", "slide") or (move == "pixel" and any(k == "pixel" for _, k in moves)):
            move = "blur"
        if move and n and (not moves or start - moves[-1][0] >= 2):
            moves.append((start, move))
        if tool == "money":  # real notes, filmed falling on black, brought over from the older style
            notes = ROOT / "assets" / "broll" / "cache" / "rupee-notes.mp4"
            path = notes if notes.exists() else archway.find_picture("indian rupee notes falling")
            if path:
                row["tiles"] = [str(path)]
            else:
                row["tool"] = tool = "speaker"
        elif tool in ("tags", "plan", "split", "build", "house", "plot", "crane", "stamp", "checklist", "spotlight"):
            spoken = lambda s: spoken_line(words, s)
            spec, used = {}, []
            if tool == "tags" and hair >= 420:  # the cards stand above the head, so there has to be room for them
                spec["tags"] = [dict(title=spoken(x["title"]), line=spoken(x["line"]) if x["line"] else "") for x in beat["tags"]]
                used = [s for x in beat["tags"] for s in (x["title"], x["line"]) if s]
            elif tool == "plan" and hair >= 450:
                spec["labels"], used = [spoken(s) for s in beat["labels"]], list(beat["labels"])
            elif tool == "split":
                found = [archway.find_picture(x["query"]) for x in beat["sides"]]
                missing += [x["query"] for x, path in zip(beat["sides"], found) if not path]
                if all(found):
                    spec["labels"], spec["paths"] = [spoken(x["title"]) for x in beat["sides"]], [str(p) for p in found]
                    used = [x["title"] for x in beat["sides"]]
            elif tool in ("build", "house", "plot", "crane", "spotlight"):
                spec["labels"] = []
            elif tool == "stamp" and hair >= 420:
                s = [beat["words"][0], min(beat["words"][1], beat["words"][0] + 2)]
                spec["labels"], used = [spoken(s)], [s]
            elif tool == "checklist" and hair >= 520:
                spec["labels"] = [spoken(x["title"]) for x in beat["items"]]
                spec["ats"], used = [at(x["title"][0]) for x in beat["items"]], [x["title"] for x in beat["items"]]
            if spec:
                row["spec"], row["tiles"] = spec, [tool]
                for s in used:
                    said.update(range(s[0], s[1] + 1))  # written on the piece, so not in the caption as well
            else:
                row["tool"] = tool = "speaker"
        elif tool == "logos":
            row["tiles"] = [str(p) for p in logos()][:5]
            if not row["tiles"]:
                row["tool"] = tool = "speaker"
        elif tool == "showcase":
            for board in beat["boards"]:
                path = archway.find_picture(board["query"]) if "query" in board else None
                if "query" in board and not path:
                    missing.append(board["query"])
                if "query" in board and "title" not in board:
                    if path:
                        row["tiles"].append(str(path))
                    continue
                if "sign" in board:
                    row["tiles"].append("board:" + json.dumps(dict(sign=board["sign"]), ensure_ascii=False))
                    continue
                spans = [board["title"], *board["lines"]]
                texts = [" ".join(x["text"] for x in steps(words, s)) for s in spans]  # a figure split in two is rejoined
                for s in spans:
                    said.update(range(s[0], s[1] + 1))  # on a card, so not in the caption as well
                if "₹" not in texts[0] and re.search(r"\d.*\b(lakhs?|crores?|rupees)\b", texts[0], re.I):  # money reads with its sign
                    texts[0] = "₹" + re.sub(r"\s*\brupees\b", "", texts[0], flags=re.I)
                if path:
                    row["tiles"].append("film:" + json.dumps(dict(path=str(path), title=texts[0], lines=texts[1:]), ensure_ascii=False))
                else:  # no footage found: the figure still has its card
                    row["tiles"].append("board:" + json.dumps(dict(title=texts[0], lines=texts[1:]), ensure_ascii=False))
            if not row["tiles"]:
                row["tool"] = tool = "speaker"
        elif tool in ("wall", "labels", "panels", "broll", "cards"):
            for shot in beat["shots"]:
                path = archway.find_picture(shot["query"])
                if path:
                    row["tiles"].append(str(path))
                    row.setdefault("ats", []).append(at(shot["first"]))  # each picture arrives with its words
                elif shot["query"]:
                    missing.append(shot["query"])
            row["tiles"] = list(dict.fromkeys(row["tiles"]))
            if len(row["tiles"]) < (1 if tool == "broll" else 3 if tool == "cards" else 2):
                row["tiles"] = []
                if tool != "labels":
                    row["tool"] = tool = "speaker"
            if tool == "labels":
                placed = []
                for k, s in enumerate(beat.get("labels") or []):
                    s = [s[0], min(s[1], s[0] + 2)]
                    if k == 2:  # the third takes the first one's place
                        placed[0]["to"] = at(s[0])
                    placed.append(dict(type="label", text=text(s), x=(280, 800, 280)[k], y=cap_y - 170, at=at(s[0]), to=min(stop, at(s[0]) + 3.0)))
                    said.update(range(s[0], s[1] + 1))
                items += placed
        elif tool == "giant":
            t, s = big(beat["word"], 2)
            if t:
                items.append(dict(type="giant", layer="back", text=t.upper(), y=top, at=at(s[0]), to=min(stop, at(s[0]) + 2.4)))
        elif tool == "cascade":  # big stepped lines with a blue sweep: behind a presenter seen small, across the chest of one seen close
            t, s = big(beat["words"], 5)
            if t:
                lines = steps(words, s)
                if beat.get("under"):
                    clip = archway.find_picture(beat["under"])
                    if clip:
                        row["footage"] = str(clip)
                    else:
                        missing.append(beat["under"])
                behind = (chin - hair) / 1.45 < 170
                tall = 130 * len(lines) + 30
                # every other one is the reference's large glassy lettering, standing behind the head so the speaker covers part of it
                glass = not row.get("footage")
                if glass:  # two full lines ("Let's / talk numbers"), both up at once enough to be read
                    if len(lines) > 2:
                        lines = [lines[0], dict(text=lines[1]["text"] + " " + lines[2]["text"], at=lines[1]["at"])]
                    if len(lines) == 2 and len(lines[0]["text"]) <= 2:
                        lines = [dict(text=lines[0]["text"] + " " + lines[1]["text"], at=lines[0]["at"])]
                    lines = [dict(l, at=round(min(l["at"], at(s[0]) + .25 * k), 3)) for k, l in enumerate(lines)]
                    tall = 200 * len(lines)
                # over full-screen footage nobody's face is in the way: the lines stand high, clear of the caption below
                y = max(190, hair - 200) if glass else 480 if row.get("footage") else min(max(chin + (20 if behind else 180), 1010), 1430 - tall)
                items.append(dict(type="cascade", layer="back" if behind or glass else "front", glass=glass, lines=lines, at=at(s[0]),
                                  to=min(stop, at(s[0]) + 3.2), y=int(y)))
        elif tool == "stack":
            t, s = big(beat["words"])
            if t:
                items.append(dict(type="stack", layer="back", y=int(max(230, hair - 430)), lines=lockup(words, s), at=at(s[0]), to=stop))
        elif tool == "hit":
            t, s = big(beat["word"], 2)
            if t:
                small = beat.get("small")
                if small and small[1] >= s[0]:
                    small = [small[0], s[0] - 1] if small[0] < s[0] else None
                if small:
                    said.update(range(small[0], small[1] + 1))
                    items.append(dict(type="lead", layer="back", words=[dict(text=words[i].text, at=at(i)) for i in range(max(small[0], small[1] - 3), small[1] + 1)],
                                      y=int(max(230, hair - 300)), at=at(small[0]), to=min(stop, at(s[0]) + 2.2)))
                items.append(dict(type="giant", layer="back", drop=True, text=t.upper(), y=top, at=at(s[0]), to=min(stop, at(s[0]) + 2.2)))
        elif tool == "slam":
            t, s = big(beat["words"], 3)
            if t:
                name = two_lines(t.upper())
                items.append(dict(type="slam", layer="back", text=name, y=int(max(380, hair - (200 if "\n" in name else 90))), at=at(s[0]), to=min(stop, at(s[0]) + 2.2)))
        elif tool == "effect":
            made = depth_effects.item(beat["effect"], spoken_line(words, beat["words"]), at(beat["words"][0]), stop, hair)
            if made:
                items.append(made)
                said.update(range(beat["words"][0], beat["words"][1] + 1))
            else:
                print(f"        the {beat['effect']} effect was left out: no room for it on this shot")
                row["tool"] = tool = "speaker"
        elif tool == "design":
            line = range(beat["first"], beat["last"] + 1)
            why, written = depth_design.check(beat["html"], [words[i].text for i in line])
            room = hair - 110  # it stands above the head, never over the face
            if why or room < 200:
                print(f"        a design was left out: {why or 'no room above the head'}")
                row["tool"] = tool = "speaker"
            else:
                items.append(dict(type="design", layer="back", html=beat["html"], y=90, scale=round(min(1.0, room / depth_design.SIZE[1]), 3),
                                  at=at(beat["first"]), to=stop))
                said.update(i for i in line if (p_ := depth_design.plain(words[i].text)) and any(p_ == t or (t[:1].isdigit() and (p_ in t or p_.startswith(t))) for t in written))  # written on it, so not in the caption too
        elif tool == "pin":
            t, s = big(beat["words"], 3)
            if t:
                items.append(dict(type="pin", layer="back", text=t, y=int(max(250, hair - 350)), at=at(s[0]), to=min(stop, at(s[0]) + 2.6)))
        elif tool == "layers":  # two huge words behind the presenter: the first white, the later one in the accent behind it
            t, s = big(beat["back"], 2)
            if t:
                later, f = beat.get("front"), None
                if later and later[0] > s[1]:
                    f, later = big(later, 2)
                if f:
                    items.append(dict(type="giant", layer="back", deep=True, text=f.upper(), y=int(top - 150), at=at(later[0]), to=stop))
                items.append(dict(type="giant", layer="back", white=bool(f), text=t.upper(), y=int(top + 70 if f else top), at=at(s[0]), to=stop))
        elif tool == "punch":  # a few forceful words, one huge word at a time, the last in the accent
            s = [beat["words"][0], min(beat["words"][1], beat["words"][0] + 3)]
            t, s = big(s, 4)
            if t and any(c.isdigit() for c in t):  # a figure is one thing ("2 %", "3 lakh"): its pieces are never shown alone
                figure = " ".join(words[i].text.strip(".,?!;:\"'") for i in range(s[0], s[1] + 1)).replace(" %", "%")
                items.append(dict(type="giant", layer="back", text=figure, y=int(max(360, hair - 70)), at=at(s[0]), to=min(stop, at(s[1]) + 1.4)))
            elif t:
                for i in range(s[0], s[1] + 1):
                    items.append(dict(type="giant", layer="back", white=i < s[1], text=shout(archway.plain(words[i].text) or words[i].text), y=int(max(360, hair - 70)),
                                      at=at(i), to=at(i + 1) if i < s[1] else min(stop, at(i) + 1.4)))
        elif tool == "map":
            drawn = outline(beat.get("place", ""))
            if drawn:
                d, width, height = drawn
                since = at(beat["words"][0])
                items.append(dict(type="map", layer="back", d=d, w=width, h=height, y=int(max(170, hair - height + 70)), at=since, to=min(stop, since + 3.0)))
            else:
                missing.append("map of " + beat.get("place", ""))
                row["tool"] = tool = "speaker"
        elif tool == "custom":  # an animation written for this line alone
            if beat.get("under") and beat.get("spec"):
                clip = archway.find_picture(beat["under"])
                if clip:
                    row["footage"] = str(clip)
                else:
                    missing.append(beat["under"])
            spec = beat.get("spec")
            if spec:
                since = at(beat["words"][0])
                items.append(dict(type="motion", layer="back", spec=spec, x=40, y=motion.canvas(hair)[0], w=motion.WIDTH, h=spec["height"], at=since, to=min(stop, since + 4.0)))
                written = motion.words_written(spec)
                said.update(i for i in range(beat["first"], beat["last"] + 1) if archway.plain(words[i].text) in written)
            else:
                row["tool"] = tool = "speaker"
        if row["tool"] in BEHIND:
            shows.append(row)
        for item in items[before:]:
            if item["type"] in ("giant", "stack", "slam"):  # each moment has one colour; what backs it up stays white
                look = beat.get("look") or {"stack": "sky", "hit": "red", "punch": "red", "slam": "white"}.get(tool, "cyan")
                item["look"] = "red" if item.get("deep") else "white" if item.get("white") else look

    for n, item in enumerate(x for x in items if x["type"] == "cascade" and not x.get("glass")):
        item["plain"] = n % 2 == 1  # every other stepped line is plain white
    card = contact()
    if card and duration > 6:
        items.append(dict(type="card", name=card.get("name", ""), line=card.get("phone") or card.get("handle"), y=250, at=round(duration - 3.2, 3), to=duration))

    # the small caption: one or two words at a time, only for words that are not already big on screen
    group, lit = [], -9.0  # when a caption last carried the gradient
    def flush():
        nonlocal lit
        if group:
            after = group[-1] + 1
            end = at(after) if after < len(words) else duration
            said_here, starts = [], []
            for i in group:
                text = words[i].text
                if said_here and text[:1] in ".,-":
                    said_here[-1] += text
                else:
                    said_here.append(text)
                    starts.append(at(i))
            strong = lambda x: archway.plain(x).lower() not in archway.SMALL_WORDS and len(archway.plain(x)) > 5
            keys = [any(c.isdigit() for c in x) for x in said_here]
            if not any(keys) and at(group[0]) - lit >= 3.5:
                pick = next((k for k, x in enumerate(said_here) if strong(x)), None)
                if pick is not None:
                    keys[pick] = True
            if any(keys):
                lit = at(group[0])
            items.append(dict(type="cap", words=[dict(text=x, key=k, at=a) for x, k, a in zip(said_here, keys, starts)],
                              y=cap_y, at=at(group[0]), to=round(min(end, words[group[-1]].end + .5), 3)))
            group.clear()
    for i, w in enumerate(words):
        if i in said:
            flush()
            continue
        if group and w.text[:1] not in ".,-" and (len(group) >= 2 or len(" ".join(words[j].text for j in group)) + len(w.text) > 14 or w.start - words[group[-1]].end > .4):
            flush()
        group.append(i)
    flush()
    # white is the base and blue the second colour; red is the third, kept for a few moments so that it hits
    ration_red(items, duration)
    return shows, items, missing, moves


def light_change(raw, words):
    """The second the light turns to evening, or None: at most once in a video."""
    s = span(raw.get("relight"), 0, len(words) - 1) if raw.get("relight") is not None else None
    return round(words[s[0]].start, 3) if s else None


# ------------------------------------------------------------------ the pictures
def fill_bars(frame):
    """Black bars burnt into a shot are filled with a mirror of the picture beside them, so nothing is cropped or moved."""
    lit = np.flatnonzero(frame.max(axis=2)[:, ::4].mean(axis=1) > 10)
    if not len(lit):
        return frame
    h = len(frame)
    top, bottom = int(lit[0]), int(h - 1 - lit[-1])
    if not (h * .02 < top < h * .2 and h * .02 < bottom < h * .2):
        return frame  # bars come in pairs; a dark ceiling or floor alone is left as it is
    top, bottom = top + 3, bottom + 3  # the soft edge goes too
    out = frame.copy()
    out[:top] = out[top:2 * top][::-1]
    out[h - bottom:] = out[h - 2 * bottom:h - bottom][::-1]
    return out


def ration_red(items, duration):
    """About one red moment in 20 seconds, never two within 10; every other coloured word is blue."""
    most, moments = max(1, round(duration / 20)), []
    for item in sorted(items, key=lambda i: i["at"]):
        if item["type"] in ("giant", "pin") and not item.get("white") and item.get("look") not in ("red", "cyan"):
            item["look"] = "cyan"
        if item.get("look") != "red":
            continue
        if moments and item["at"] - moments[-1] < 2:  # the next word of the same moment
            continue
        if len(moments) < most and (not moments or item["at"] - moments[-1] >= 10):
            moments.append(item["at"])
        else:
            item["look"] = "cyan"


def shout(word):
    """A punch word is set small, except a short form such as BHK, which stays in capitals."""
    return word if len(word) > 1 and word.isupper() else word.lower()


def grade(img):
    """The same gentle look on every stock clip, so footage from different makers reads as one video."""
    soft = cv2.addWeighted(img, .86, cv2.cvtColor(cv2.cvtColor(img, cv2.COLOR_BGR2GRAY), cv2.COLOR_GRAY2BGR), .14, 0)
    return cv2.LUT(soft, GRADE)


# a mild contrast curve, a touch cooler, in the steel blue of the lettering
GRADE = np.dstack([np.clip((np.arange(256) - 128) * 1.05 + 128 + lift, 0, 255).astype(np.uint8) for lift in (3, 0, -3)])


class Graded(archway.Source):
    def at(self, t):
        return grade(super().at(t))


GLASS = 7  # the width of the see-through border: as thin as the white one it replaces


def card_image(frame, w, h):
    """A picture in a pane of glass: a white border that glass_shape lets the room show through, with a fine bright rim. No glare."""
    pic = archway.cover(frame, w - 2 * GLASS, h - 2 * GLASS)
    out = np.full((h, w, 3), 255, np.uint8)
    archway.paste(out[...], pic, GLASS, GLASS, archway.rounded(w - 2 * GLASS, h - 2 * GLASS, 20))
    return out


def glass_shape(w, h):
    """Alpha of such a card: the picture solid, the thin border see-through."""
    out = (archway.rounded(w, h, 26).astype(np.float32) * .48).astype(np.uint8)
    part = np.zeros((h, w), np.uint8)
    part[GLASS:h - GLASS, GLASS:w - GLASS] = archway.rounded(w - 2 * GLASS, h - 2 * GLASS, 20)
    out[part > 127] = 255
    return out


def board_font(text, size):
    from PIL import ImageFont
    name = "Mukta-ExtraBold.ttf" if re.search("[\u0900-\u097F]", text) else "Poppins-ExtraBold.ttf"
    return ImageFont.truetype(str(ROOT / "assets" / "fonts" / name), size)


def board_words(spec, side):
    """The lettering of a filmed screen, on its outer half, clear of the presenter's head."""
    from PIL import Image, ImageDraw
    w, h = BOARD
    wide = int(w * .52)
    mid = wide // 2 if side == 0 else w - wide // 2
    im = Image.new("RGBA", (w, h))
    d = ImageDraw.Draw(im)
    rows = [(spec["title"], 120, (255, 255, 255))] + list(zip(spec["lines"], (52, 40), ((124, 196, 255), (255, 255, 255))))
    y = 84
    for text, size, fill in rows:
        text = text if fill == (255, 255, 255) else text.upper()
        font = board_font(text, size)
        while size > 24 and d.textlength(text, font=font) > wide - 24:
            size -= 3
            font = board_font(text, size)
        d.text((mid + 3, y + 6), text, font=font, fill=(6, 18, 44, 255), anchor="mm")
        d.text((mid, y), text, font=font, fill=fill + (255,), anchor="mm")
        y += 82 if size > 60 else 60
    return cv2.cvtColor(np.array(im), cv2.COLOR_RGBA2BGRA)


def film_board(frame, over):
    """The footage with its lettering; the top of it is darkened to carry the words."""
    shade = .35 + .65 * np.clip((np.linspace(0, 1, frame.shape[0]) - .02) / .45, 0, 1)[:, None, None]
    pic = frame[:, :, :3] * shade
    a = over[:, :, 3:] / 255.0
    return (pic * (1 - a) + over[:, :, :3] * a).astype(np.uint8)


def draw_board(spec, side, accent):
    """A sign or a listing card, drawn here. Its words sit on the outer side, clear of the presenter."""
    from PIL import Image, ImageDraw
    w, h = BOARD
    wide = int(w * .68)
    left = 0 if side == 0 else w - wide
    mid = left + wide // 2

    def put(d, y, text, size, fill, room=wide - 50):
        font = board_font(text, size)
        while size > 24 and d.textlength(text, font=font) > room:
            size -= 4
            font = board_font(text, size)
        d.text((mid, y), text, font=font, fill=fill, anchor="mm")

    cap = lambda line: " ".join(x if x.isupper() else x.title() for x in line.split())  # BHK stays BHK

    if "sign" in spec:
        shade = np.linspace(0, 1, h)[:, None, None]
        im = Image.fromarray((np.array([205, 214, 222]) * (1 - shade) + np.array([62, 104, 66]) * shade).repeat(w, 1).astype(np.uint8))
        d = ImageDraw.Draw(im)
        d.rectangle([mid - 12, 560, mid + 12, 880], fill=(245, 245, 245))
        d.polygon([(left + 14, 360), (mid, 200), (left + wide - 14, 360)], fill=(206, 32, 44), outline=(255, 255, 255), width=8)
        d.rounded_rectangle([left + 20, 352, left + wide - 20, 640], 18, fill=(206, 32, 44), outline=(255, 255, 255), width=8)
        parts = spec["sign"].upper().split()
        rows = [" ".join(parts[:len(parts) // 2]), " ".join(parts[len(parts) // 2:])] if len(parts) > 1 else parts
        for k, text in enumerate(rows):
            put(d, 496 + (k - (len(rows) - 1) / 2) * 112, text, 108, (255, 255, 255))
    else:
        im = Image.new("RGB", (w, h), (250, 250, 252))
        d = ImageDraw.Draw(im)
        tone = tuple(int(accent[i:i + 2], 16) for i in (1, 3, 5))
        d.rectangle([0, 0, w, 330], fill=tone)
        d.ellipse([mid - 46, 130, mid + 46, 222], fill=(255, 255, 255))
        d.polygon([(mid - 38, 204), (mid + 38, 204), (mid, 272)], fill=(255, 255, 255))
        d.ellipse([mid - 18, 158, mid + 18, 194], fill=tone)
        put(d, 410, cap(spec["title"]), 62, (22, 26, 34))
        for k, text in enumerate(spec["lines"]):
            y = 530 + 118 * k
            d.rounded_rectangle([left + 26, y - 44, left + wide - 26, y + 44], 22, fill=(255, 196, 38) if k == 0 else (234, 236, 241))
            put(d, y, cap(text), 44, (22, 26, 34), wide - 90)
    return cv2.cvtColor(np.array(im), cv2.COLOR_RGB2BGR)


def card_shape(w, h):
    return archway.rounded(w, h, round(min(w, h) * .09))


def stick(canvas, pic, quad, alpha, shape=None, halo=14, shadow=False):
    """Puts a picture onto the four corners of quad in the BGRA canvas, with a soft white glow round it."""
    h, w = pic.shape[:2]
    m = cv2.getPerspectiveTransform(np.float32([[0, 0], [w, 0], [w, h], [0, h]]), np.float32(quad))
    x0, y0 = np.floor(np.min(quad, axis=0)).astype(int) - 3 * halo
    x1, y1 = np.ceil(np.max(quad, axis=0)).astype(int) + 3 * halo
    x0, y0, x1, y1 = max(0, x0), max(0, y0), min(W, x1), min(H, y1)
    if x1 <= x0 or y1 <= y0:
        return
    m = np.float32([[1, 0, -x0], [0, 1, -y0], [0, 0, 1]]) @ m
    size = (x1 - x0, y1 - y0)
    warped = cv2.warpPerspective(pic, m, size, flags=cv2.INTER_LINEAR)
    mask = cv2.warpPerspective(np.full((h, w), 255, np.uint8) if shape is None else shape, m, size, flags=cv2.INTER_LINEAR)
    glow = np.minimum(255, cv2.GaussianBlur(mask, (0, 0), halo).astype(np.float32) * (.75 if halo <= 14 else 1.5)).astype(np.uint8)
    part = canvas[y0:y1, x0:x1]
    under = (np.full_like(warped, 255), glow)
    if shadow:  # a soft dark shadow below the card lifts it off the wall; a white halo looked like a fault
        solid = np.where(mask > 20, 255, 0).astype(np.uint8)
        drop = cv2.GaussianBlur(cv2.warpAffine(solid, np.float32([[1, 0, 0], [0, 1, 22]]), size), (0, 0), 20)
        drop = cv2.multiply(drop, cv2.bitwise_not(solid), scale=1 / 255)  # none under the card: the glass stays clear
        under = (np.zeros_like(warped), cv2.convertScaleAbs(drop, alpha=.6))
    for colour, a in (under, (warped, mask)):
        k = cv2.multiply(a, float(alpha / 255), dtype=cv2.CV_32F)
        part[..., :3] = cv2.blendLinear(np.ascontiguousarray(part[..., :3]), colour, 1 - k, k)
        part[..., 3] = cv2.max(np.ascontiguousarray(part[..., 3]), cv2.convertScaleAbs(k, alpha=255))


def tilted(cx, cy, w, h, yaw):
    """The four corners of a card turned about its upright axis and seen in perspective."""
    f, c, s = 1500.0, np.cos(yaw), np.sin(yaw)
    out = []
    for x, y in ((-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)):
        k = f / (f + x * s)
        out.append((cx + x * c * k, cy + y * k))
    return np.float32(out)


def badge(path, side=230):
    """A logo whole inside a white disc."""
    img = cv2.imdecode(np.fromfile(str(path), np.uint8), cv2.IMREAD_UNCHANGED)
    if img.ndim == 2:
        img = cv2.cvtColor(img, cv2.COLOR_GRAY2BGR)
    k = side * .68 / max(img.shape[:2])
    img = cv2.resize(img, None, fx=k, fy=k, interpolation=cv2.INTER_AREA)
    out = np.full((side, side, 3), 255, np.uint8)
    y, x = (side - img.shape[0]) // 2, (side - img.shape[1]) // 2
    a = img[..., 3:].astype(np.float32) / 255 if img.shape[2] == 4 else 1.0
    part = out[y:y + img.shape[0], x:x + img.shape[1]]
    part[:] = (part + (img[..., :3].astype(np.float32) - part) * a).astype(np.uint8)
    mask = np.zeros((side, side), np.uint8)
    cv2.circle(mask, (side // 2, side // 2), side // 2 - 2, 255, -1, cv2.LINE_AA)
    return out, mask


def soft_room(img, alpha, k):
    """The room goes out of focus and a little darker, like a wide lens opened; the presenter's own colours never smear into it."""
    small = cv2.resize(img, (W // 4, H // 4), interpolation=cv2.INTER_AREA).astype(np.float32)
    keep = 1 - cv2.dilate(cv2.resize(alpha, (W // 4, H // 4), interpolation=cv2.INTER_AREA), np.ones((5, 5), np.uint8))
    num = cv2.GaussianBlur(small * keep[..., None], (0, 0), 4.5)
    den = cv2.GaussianBlur(keep, (0, 0), 4.5)[..., None]
    wide = cv2.GaussianBlur(small * keep[..., None], (0, 0), 22) / np.maximum(cv2.GaussianBlur(keep, (0, 0), 22), 1e-4)[..., None]
    filled = np.where(den > .05, num / np.maximum(den, 1e-4), wide)  # behind the middle of the presenter there is no room to sample
    yy, xx = np.mgrid[0:H // 4, 0:W // 4].astype(np.float32)
    edge = np.clip(((xx - W / 8) / (W / 6)) ** 2 + ((yy - H / 11) / (H / 9)) ** 2 - .25, 0, 1)[..., None]
    soft = cv2.resize((filled * (.86 - .3 * edge)).astype(np.uint8), (W, H), interpolation=cv2.INTER_LINEAR)
    return cv2.addWeighted(img, 1 - k, soft, k, 0)


def cast_shadow(room, alpha, k):
    """The presenter's shadow on what is behind: the strongest sign that the graphics stand further back."""
    small = cv2.resize(alpha, (W // 4, H // 4), interpolation=cv2.INTER_AREA)
    shifted = cv2.warpAffine(small, np.float32([[1, 0, 9], [0, 1, 11]]), (W // 4, H // 4))
    shade = cv2.resize(cv2.GaussianBlur(shifted, (0, 0), 7), (W, H), interpolation=cv2.INTER_LINEAR)
    return (room * (1 - .52 * k * shade[..., None])).astype(np.uint8)


def focus(t, spans):
    """0..1: how far the room is out of focus at this second."""
    return max((min(1.0, (t - a) / .35, (b - t) / .25) for a, b in spans if a <= t < b), default=0.0)


def evening(img):
    """Warm lamps-on evening, for the background only."""
    out = img.astype(np.float32) * np.float32([.62, .55, .68])
    yy = np.linspace(0, 1, img.shape[0], dtype=np.float32)[:, None, None]
    return np.clip(out + yy * np.float32([0, 14, 34]), 0, 255).astype(np.uint8)


def blur_zoom(img, k):
    """k 0..1: how strong."""
    acc = img.astype(np.float32)
    for n in (1, 2, 3):
        s = 1 + .07 * n * k
        acc += cv2.warpAffine(img, np.float32([[s, 0, (1 - s) * W / 2], [0, s, (1 - s) * H / 2]]), (W, H), borderMode=cv2.BORDER_REPLICATE)
    return (acc / 4).astype(np.uint8)


def whip(img, k, side):
    """A fast sideways pan: the frame shifts and smears, k 0..1."""
    moved = cv2.warpAffine(img, np.float32([[1, 0, side * k * W * .22], [0, 1, 0]]), (W, H), borderMode=cv2.BORDER_REFLECT)
    return cv2.blur(moved, (1 + 2 * int(k * 70), 1))


def glitch(img, k, seed):
    """Colour fringes and a few torn stripes: k 0..1."""
    rng, shift = np.random.default_rng(seed), int(k * 26)
    out = img.copy()
    out[..., 0], out[..., 2] = np.roll(img[..., 0], shift, 1), np.roll(img[..., 2], -shift, 1)
    for _ in range(7):
        y, h = int(rng.integers(0, H - 90)), int(rng.integers(12, 90))
        out[y:y + h] = np.roll(out[y:y + h], int(rng.integers(-90, 91) * k), 1)
    return out


def blocks(img, k, seed):
    """Square blocks break up and settle: k 0..1."""
    size = 60
    coarse = cv2.resize(cv2.resize(img, (W // size, H // size), interpolation=cv2.INTER_AREA), (W, H), interpolation=cv2.INTER_NEAREST)
    pick = np.random.default_rng(seed).random((H // size, W // size)) < k
    mask = cv2.resize(pick.astype(np.uint8), (W, H), interpolation=cv2.INTER_NEAREST).astype(bool)
    out = img.copy()
    out[mask] = coarse[mask]
    return out


class Stage:
    def __init__(self, video, matrix, shows, moves, relight, model, items=(), seen=()):
        self.faces = [(t, tall) for t, _, tall in seen]
        self.side = ThreadPoolExecutor(1)  # one helper for the picture cards
        self.hair = float(np.median([hair for _, hair, _ in seen])) if seen else H * .25
        self.hair = max(0.0, min(H * .6, self.hair))
        self.video, self.matrix, self.shows, self.moves, self.relight = video, matrix, shows, moves, relight
        self.spans = [(i["at"], i["to"]) for i in items if i.get("layer") == "back"] + [(r["start"], r["stop"]) for r in shows if r["tiles"]]
        self.matte = scene_matte.Matte(model) if model else None
        self.sources, self.base, self.i = {}, None, -1
        self.boards, self.accent = {}, GOLD
        self.frames = media.frames(video, FPS, *self.size(video))

    @staticmethod
    def size(video):
        info = media.probe(video)
        return info["width"], info["height"]

    def speaker(self, t):
        want = int(round(t * FPS))
        while self.i < want:
            raw = next(self.frames, None)
            if raw is None:
                break
            self.base, self.i = raw, self.i + 1
        return cv2.warpAffine(fill_bars(self.base), self.matrix, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)

    def source(self, path):
        if path not in self.sources:
            self.sources[path] = Graded(path)
        return self.sources[path]

    def cards(self, row, t):
        """What stands behind the presenter, sprung in as it arrives and thrown out as it goes."""
        layer = self.pieces(row, t)
        if row["tool"] == "money":  # it falls over the whole screen on its own
            return layer
        come = min(1.0, max(0.0, (t - row["start"]) / .4))
        go = min(1.0, max(0.0, (.34 - (row["stop"] - t)) / .34))
        if come >= 1 and go <= 0:
            return layer
        p = 1 + (come - 1) ** 2 * (2.7 * (come - 1) + 1.7)  # a little past, then back
        q = go * go
        k = (.82 + .18 * p) * (1 - .18 * q)
        move = np.float32([[k, 0, W / 2 * (1 - k)], [0, k, self.hair * (1 - k) + 110 * (1 - p) - 150 * q]])
        layer = cv2.warpAffine(layer, move, (W, H), flags=cv2.INTER_LINEAR)
        if q > .05:
            size = 1 + 2 * int(q * 12)
            layer = cv2.blur(layer, (size, size))
            layer[..., 3] = (layer[..., 3] * (1 - q)).astype(np.uint8)
        return layer

    def pieces(self, row, t):
        """The picture wall, the side panels or a set piece, as a BGRA layer."""
        canvas = np.zeros((H, W, 4), np.uint8)
        since, left = t - row["start"], row["stop"] - t
        out = min(1.0, max(0.0, left / .25))
        if row["tool"] in ("tags", "plan", "split", "build", "house", "plot", "crane", "stamp", "checklist", "spotlight"):
            sides = [archway.cover(self.source(p).at(since), *depth_sets.SPLIT) for p in row["spec"].get("paths", [])]
            return depth_sets.draw(row, since, self.hair, self.boards, stick, sides)
        if row["tool"] == "money":  # the black around the notes is taken out, so only they are left, behind the presenter
            notes = archway.cover(self.source(row["tiles"][0]).at(since), W, H)
            solid = np.clip((notes.max(axis=2).astype(np.float32) - 40) * 6, 0, 255) * out
            return np.dstack([notes[:, :, :3], solid.astype(np.uint8)])
        if row["tool"] == "showcase":
            for k, path in enumerate(row["tiles"][:2]):
                p = ease((since - .12 * k) / .5)
                if p <= 0:
                    continue
                if path.startswith("board:"):
                    if (path, k) not in self.boards:
                        self.boards[(path, k)] = draw_board(json.loads(path[6:]), k, self.accent)
                    pic = self.boards[(path, k)]
                elif path.startswith("film:"):
                    spec = json.loads(path[5:])
                    if (path, k) not in self.boards:
                        self.boards[(path, k)] = board_words(spec, k)
                    pic = film_board(archway.cover(self.source(spec["path"]).at(since), *BOARD), self.boards[(path, k)])
                else:
                    pic = archway.cover(self.source(path).at(since), *BOARD)
                pic = card_image(pic, *BOARD)
                quad = np.float32(BOARDS[k]) + [(-1 if k == 0 else 1) * 90 * (1 - p), 260 * (1 - p)]  # they rise into place
                stick(canvas, pic, quad, out * min(1.0, p * 2), glass_shape(*BOARD), shadow=True)
            return canvas
        if row["tool"] == "panels":
            for k, path in enumerate(row["tiles"][:2]):
                p = ease((since - .1 * k) / .45)
                if p <= 0:
                    continue
                quad = np.float32(PANELS[k]) + [(-1 if k == 0 else 1) * 460 * (1 - p), 0]
                stick(canvas, card_image(self.source(path).at(since), 420, 600), quad, out * min(1.0, p * 2), glass_shape(420, 600), shadow=True)
            return canvas
        tiles = row["tiles"]
        if row["tool"] == "cards":  # white-edged photos round the presenter, one by one, floating a little
            ats = row.get("ats") or []
            for k, path in enumerate(tiles[:len(RING)]):
                when = min(ats[k] - row["start"] if k < len(ats) else .3 * k, .45 * k)  # all of them up soon enough to be seen
                self.photo(canvas, path, k, since - when, t, out)
            return canvas
        if row["tool"] == "logos":
            for k, path in enumerate(tiles):
                p = ease((since - .15 * k) / .3)
                if p <= 0:
                    continue
                pic, mask = badge(path)
                x, y = LOGOS[k]
                x += (-1 if x < W / 2 else 1) * 520 * (1 - p)
                r = pic.shape[0] * (1.7 - .7 * p) / 2
                y += 8 * np.sin(t * 1.4 + k)
                if left < .3:
                    pic, mask = torn(pic, 1 - left / .3), torn(mask, 1 - left / .3)
                stick(canvas, pic, tilted(x, y, 2 * r, 2 * r, .25 * np.sin(t * .9 + k)), out * p, mask)
            return canvas
        for k, path in enumerate(tiles[:len(RING)]):  # the picture wall and the benefits share the same arrangement
            self.photo(canvas, path, k, since - .14 * k, t, out)
        return canvas

    def photo(self, canvas, path, k, age, t, out):
        """Card k of a set, `age` seconds after it appeared: it rises a little, settles, then floats."""
        p = ease(age / .35)
        if p <= 0:
            return
        w, h = CARD
        x, y = RING[k]
        size = .82 + .18 * p + .035 * np.sin(np.pi * p)
        y += 40 * (1 - p) + 6 * np.sin(t * 1.1 + 1.9 * k)
        turn = np.radians(TILT[k])
        rot = np.float32([[np.cos(turn), -np.sin(turn)], [np.sin(turn), np.cos(turn)]])
        corners = np.float32([(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)]) * size
        pic = card_image(self.source(path).at(age), w, h)
        stick(canvas, pic, np.float32(corners @ rot.T + (x, y)), out * min(1.0, p * 2), glass_shape(w, h), shadow=True)

    def reframe(self, img, t):
        """A change of moment is the speaker moving to a new place in the picture, never an effect over them: closer and to
        one side, then back, gliding. The top of the hair stays where it was, so the words above it still clear the head."""
        places = [(1.0, 0), (1.12, 55), (1.0, 0), (1.12, -55)]
        n = sum(when <= t for when, _ in self.moves)
        if not n:
            return img
        when, kind = self.moves[n - 1]
        k = 1.0 if kind in ("slide", "blur") else ease((t - when) / .3)  # under a blur the change is a cut
        (z0, x0), (z1, x1) = places[(n - 1) % 4], places[n % 4]
        z, x = z0 + (z1 - z0) * k, x0 + (x1 - x0) * k
        if z <= 1.0005:
            return img
        x = max(-(z - 1) * W / 2, min((z - 1) * W / 2, x))
        m = np.float32([[z, 0, W / 2 * (1 - z) + x], [0, z, self.hair * (1 - z)]])
        return cv2.warpAffine(img, m, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)

    def frame(self, t, over=None):
        img = self.reframe(self.speaker(t), t)
        back, front = (over[:H], over[H:]) if over is not None else (None, None)
        row = next((r for r in self.shows if r["start"] <= t < r["stop"]), None)
        if row and row["tool"] == "broll" and row["tiles"]:  # the footage takes the whole screen, creeping closer; the voice and captions go on
            each = (row["stop"] - row["start"]) / len(row["tiles"])
            k = min(len(row["tiles"]) - 1, int((t - row["start"]) / each))
            since = t - row["start"] - k * each
            pic = archway.cover(self.source(row["tiles"][k]).at(since), W, H, push=1.0 + .06 * since / max(each, .1))
            img, row, back = pic.copy(), None, None  # captions and lettering in front stay
        if row and row.get("footage"):  # footage fills the screen, a little darkened, and the drawing is drawn over it
            since = t - row["start"]
            pic = archway.cover(self.source(row["footage"]).at(since), W, H, push=1.0 + .06 * since / max(row["stop"] - row["start"], .1))
            img = (pic * .72).astype(np.uint8)
            if back is not None:
                archway.blend(img, back)
            row, back = None, None
        dusk = self.relight is not None and 0 <= t - self.relight < 1.3
        behind = back is not None and back[..., 3].max() > 8
        k = focus(t, self.spans)
        if k and self.faces:  # a wide shot shows off the room: it stays sharp, which also hides a rough cut-out
            k *= min(1.0, max(0.0, (min(self.faces, key=lambda x: abs(x[0] - t))[1] - 120) / 60))
        if self.matte and (row or dusk or behind):
            pictures = self.side.submit(self.cards, row, t) if row and row["tiles"] else None
            alpha = np.clip((cv2.erode(self.matte(img), np.ones((5, 5), np.uint8)) - .08) / .84, 0, 1).astype(np.float32)
            room = img.copy()
            if dusk:
                room = evening(room)
            if row and row["tool"] == "spotlight":  # the lights drop on the room, the presenter stays lit
                k_ = min(1.0, (t - row["start"]) / .25, max(0.0, (row["stop"] - t) / .25))
                room = (room * (1 - .68 * k_)).astype(np.uint8)
            if row and row["tool"] in ("panels", "showcase"):
                room = scene_matte.grey(room, min(1.0, (t - row["start"]) / .25, max(0.0, (row["stop"] - t) / .25)))
            if k > 0:
                room = soft_room(room, alpha, k)
            if row and row["tiles"]:
                archway.blend(room, pictures.result())
            if behind:
                archway.blend(room, back)
            if k > 0:
                room = cast_shadow(room, alpha, k)
            img = cv2.blendLinear(room, img, 1 - alpha, alpha)
        elif self.matte:
            self.matte.reset()
        if front is not None:
            archway.blend(img, front)
        if dusk and t - self.relight < .14:  # a quick white flash into the evening
            img = cv2.addWeighted(img, (t - self.relight) / .14, np.full_like(img, 255), 1 - (t - self.relight) / .14, 0)
        if self.matte and t < .45:
            a = self.matte(img)[..., None] * (1 - ease((t - .1) / .35))
            img = (img + (255 - img.astype(np.float32)) * a).astype(np.uint8)
        broken = .7 if self.relight is not None and 1.1 <= t - self.relight < 1.3 else 0
        whole = None
        for when, kind in self.moves:
            d = abs(t - when)
            if kind == "pixel" and d < .16:
                broken = 1 - d / .16
            elif kind in ("slide", "blur") and d < .08:  # a blink of blur over the change of place, no longer
                whole = kind, .7 * (1 - d / .08), 1 if t < when else -1
        if broken and self.matte:  # the room breaks into blocks; the presenter never does
            a = self.matte(img)[..., None]
            img = (blocks(img, broken, int(t * FPS)) * (1 - a) + img * a).astype(np.uint8)
        if whole:
            kind, k, side = whole
            img = whip(img, k, side) if kind == "slide" else blur_zoom(img, k)
        return img


# ------------------------------------------------------------------ making the video
def project(folder, items, duration, accent):
    if folder.exists():
        shutil.rmtree(folder)
    (folder / "assets" / "fonts").mkdir(parents=True)
    shutil.copytree(ROOT / "assets" / "vendor", folder / "assets" / "vendor")
    for f in ("Anybody.ttf", "InterTight.ttf", "InstrumentSerif-Italic.ttf", "Mukta-ExtraBold.ttf"):
        shutil.copy(ROOT / "assets" / "fonts" / f, folder / "assets" / "fonts")
    pins = sorted((ROOT / "assets" / "motion3d" / "pin").glob("*.png"))  # a rendered 3D pin that turns over a place name
    if pins and any(x["type"] == "pin" for x in items):
        shutil.copytree(pins[0].parent, folder / "assets" / "pin3d")
        items = [dict(x, frames=[f"assets/pin3d/{p.name}" for p in pins]) if x["type"] == "pin" else x for x in items]
    html = (KIT / "page.html").read_text(encoding="utf-8")
    data = json.dumps(dict(items=items, duration=round(duration, 3), accent=accent), ensure_ascii=False).replace("</", "<\\/")
    html = html.replace("{{MOTION}}", (motion.KIT / "motion.js").read_text(encoding="utf-8"))
    (folder / "index.html").write_text(html.replace("{{KIT}}", depth_effects.scripts()).replace("{{DURATION}}", f"{duration:.3f}").replace("{{DATA}}", data), encoding="utf-8")
    return folder


# ------------------------------------------------------------------ the head, moment by moment
def heads(faces, matrix):
    """[(second, top of the hair, face height)] on the finished frame. A walking presenter is not where the video's middle value says."""
    out = []
    for f in faces.frames:
        if f.boxes:
            _, y0, _, y1 = max(f.boxes, key=lambda b: (b[2] - b[0]) * (b[3] - b[1]))
            tall = (y1 - y0) * faces.height * matrix[1][1]
            out.append((f.t, float(y0 * faces.height * matrix[1][1] + matrix[1][2] - .45 * tall), float(tall)))
    return out


def fit_heads(items, seen):
    """Lines that must be read sit above the head as it is while they show (and shrink when there is not room); one huge word may stay half behind it."""
    for item in items:
        tops = [hair for t, hair, _ in seen if item["at"] - .2 <= t <= item["to"]]
        if not tops or item["type"] not in ("stack", "pin", "giant"):
            continue
        hair = float(np.percentile(tops, 20))
        if item["type"] == "giant":
            item["y"] = int(max(260, min(item["y"], hair - (260 if item.get("deep") else 40))))
            continue
        if item["type"] == "pin":
            tall = 440
        else:
            big_line, small_line = (170, 90) if len(item["lines"]) > 2 else (196, 94)
            tall = sum(small_line if x.get("little") else big_line for x in item["lines"])
        face = float(np.median([tall_ for t, _, tall_ in seen if item["at"] - .2 <= t <= item["to"]]))
        if item["type"] == "stack" and face < 170:  # a wide shot: the words stand large across the body, partly behind the presenter
            longest = max(len(x["text"]) for x in item["lines"])
            item["zoom"] = round(max(1.0, min(1.7, 900 / (longest * 105))), 3)
            item["y"] = int(min(hair + face * 1.2, 1400 - tall * item["zoom"]))
            continue
        room = max(200.0, hair + 30 - 110)
        item["zoom"] = round(min(1.0, room / tall), 3)
        item["y"] = int(max(110, min(item["y"], hair + 30 - tall * item["zoom"])))
    for item in items:  # the small words that lead into a huge one sit above it, never across it
        huge = next((g for g in items if item["type"] == "lead" and g["type"] == "giant" and g["at"] < item["to"] and item["at"] < g["to"]), None)
        if huge:
            item["y"] = int(max(110, huge["y"] - 350))


def set_backing(items, stage):
    """A dark backing for captions and a deeper shadow for big words wherever the picture behind them is pale."""
    for item in sorted(items, key=lambda i: i["at"]):
        if "y" not in item:  # a library effect carries its own shade
            continue
        t = min(item["at"] + .2, item["to"])
        room = cv2.cvtColor(stage.speaker(t), cv2.COLOR_BGR2GRAY)
        y = int(item["y"])
        band = room[max(0, y - 80):min(H, y + 80), 140:W - 140]
        pale = float(np.percentile(band, 70)) > 160
        item["backing" if item["type"] == "cap" else "glare"] = pale


def encode(stage, layer, voice, final, duration):
    cmd = ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", str(voice or stage.video),
           "-map", "0:v", "-map", "1:a:0?", "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
           "-t", f"{duration:.3f}", "-movflags", "+faststart", str(final)]
    enc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    over, last = media.frames(layer, FPS, W, 2 * H, "bgra"), None
    for i in range(int(round(duration * FPS))):
        raw = next(over, None)
        if raw is not None:
            last = raw
        enc.stdin.write(stage.frame(i / FPS, last).tobytes())
    enc.stdin.close()
    if enc.wait():
        raise RuntimeError("FFmpeg could not write the video")


def sounds(shows, items, moves, duration):
    scenes = [dict(start=0, end=when + .2, swap=sorted(scene_sfx.WHOOSH)[0]) for when, _ in moves if when > .3]
    scenes += [dict(start=0, end=it["at"], graphic=dict(at=it["at"])) for it in items if it["type"] in ("giant", "stack", "slam", "pin", "label", "card", "map", "motion", "cascade")]
    return dict(duration=duration, scenes=scenes)


def refs_inside(beat, a, b):
    """Every word the beat's tool names lies in a..b."""
    named = [beat[k] for k in ("words", "word", "small", "front", "back") if beat.get(k)] + list(beat.get("labels") or [])
    named += [s for x in (beat.get("tags") or []) + (beat.get("sides") or []) + (beat.get("items") or []) for s in (x.get("title"), x.get("line")) if s]
    return all(a <= s[0] and s[1] <= b for s in named)


def carve(beats, a, b, tool, **kw):
    """Puts a new beat over words a..b. What is left of a beat on either side keeps its tool only if the tool's own words stay with it."""
    new, out, put = clean_beat(dict(tool=tool, **kw), a, b), [], False
    for beat in beats:
        if beat["last"] < a or beat["first"] > b:
            out.append(beat)
            continue
        if beat["first"] < a:
            out.append(dict(beat, last=a - 1) if refs_inside(beat, beat["first"], a - 1) else clean_beat({}, beat["first"], a - 1))
        if not put:
            out.append(new)
            put = True
        if beat["last"] > b:
            out.append(dict(beat, first=b + 1, move=None) if refs_inside(beat, b + 1, beat["last"]) and not beat["shots"] else clean_beat({}, b + 1, beat["last"]))
    return out


def covered(beats, words, duration, chin, hair):
    """The seconds during which something is drawn or shown (captions do not count)."""
    shows, items, _, _ = layout(beats, words, duration, chin, hair)
    spans = [(i["at"], i["to"]) for i in items if i["type"] != "cap"] + [(r["start"], r["stop"]) for r in shows if r["tiles"]]
    waiting = [b for b in beats if b["tool"] == "custom" and not b.get("spec")]  # drawings still to be written
    return spans + [(words[b["words"][0]].start, words[b["words"][0]].start + 4.0) for b in waiting]


def more_drawings(beats, raw, words, duration, chin, hair, most, can):
    """Stretches with nothing on screen get a new drawing of what is said there, while the video's number of drawings lasts."""
    have = sum(b["tool"] == "custom" for b in beats)
    for a, b in motion.chunks(words, motion.gaps(covered(beats, words, duration, chin, hair), duration)):
        end = min(b, a + 11)
        if have < most and (can or f"{a}-{end}" in (raw.get("drawings") or {})):
            beats = carve(beats, a, b, "custom", words=[a, end], idea="")
            have += 1
    return beats


def without_drawings(beats):
    """A line planned as a drawn animation is filmed instead when a search was given for it, and otherwise set in big lettering."""
    for b in beats:
        if b["tool"] != "custom":
            continue
        if b.get("under"):
            b.update(tool="broll", shots=[dict(query=b["under"], first=b["first"], last=b["last"])])
        elif b.get("words"):
            b.update(tool="stack", words=[b["words"][0], min(b["words"][1], b["words"][0] + 3)])
        else:
            b["tool"] = "speaker"
    return beats


def fill_gaps(beats, words, duration, chin, hair):
    """What is still empty gets the line's weightiest words as lettering, which costs nothing."""
    used = {motion.plain(words[i].text) for x in beats for k in ("words", "word", "front", "back") if x["tool"] != "speaker" and x.get(k) and x["tool"] != "custom"
            for i in range(x[k][0], x[k][1] + 1)} | {"which", "that", "this", "there", "these", "those"}
    for n, (a, b) in enumerate(motion.chunks(words, motion.gaps(covered(beats, words, duration, chin, hair), duration))):
        i, j = motion.weighty(words, a, b, archway.SMALL_WORDS, 1 if n % 2 else 3, used)
        used.update(motion.plain(words[k].text) for k in range(i, (i if n % 2 else j) + 1))
        tried = carve(beats, a, b, "giant", word=i) if n % 2 else carve(beats, a, b, "stack", words=[i, j])
        beats = tried
    return beats


def spell_names(words):
    """The owner's own names (config/my_words.txt) are written their way, even when the transcript is one or two letters off."""
    names = [n for n in proofread.my_words() if len(n) >= 6 and " " not in n]
    # a price talk in lakhs or rupees: the speech model writes some of those figures with a dollar sign
    rupees = any(w.text.strip(".,?!").lower().rstrip("s") in ("lakh", "crore", "rupee", "rs") for w in words)
    if rupees:
        words = [w.model_copy(update=dict(text=w.text.replace("$", "\u20b9"))) if "$" in w.text else w for w in words]
    out = []
    for w in words:
        core = w.text.strip(".,?!;:\"'")
        name = next((n for n in names if core != n and difflib.SequenceMatcher(None, core.lower(), n.lower()).ratio() >= .84), None)
        out.append(w.model_copy(update=dict(text=w.text.replace(core, name))) if name else w)
    return out


def plan_video(video, raw, words, faces, shots, check=None, cfg=None, folder=None):
    words = spell_names(words)
    if any(re.search(r"\b(lakhs?|crores?|rupees|Rs)\b", w.text) for w in words):  # a talk in rupees: the speech model's "$" is a mishearing
        words = [w.model_copy(update={"text": w.text.replace("$", "₹")}) if "$" in w.text else w for w in words]
    most = 0  # no drawn panels in this style: the owner finds them basic, so footage and lettering carry those lines
    beats = without_drawings(normalise(raw, len(words)))
    if check:
        check(beats)
    accent = archway.theme(raw.get("accent") or GOLD, None, scene_theme.look(faces, shots))["acc"]
    matrix, hair, chin = archway.framing(faces)
    beats = more_drawings(beats, raw, words, faces.duration, chin, hair, most, motion.can_write(cfg, folder))
    wanted = []
    for n, b in enumerate(beats):
        if b["tool"] == "custom":
            stop = words[beats[n + 1]["first"]].start if n + 1 < len(beats) else faces.duration
            wanted.append((b, b["words"][0], b["words"][1], b["idea"], min(4.0, max(1.5, stop - words[b["words"][0]].start))))
    new = motion.fill(wanted, raw, words, cfg, folder, accent, Stage(video, matrix, [], [], None, None).speaker, hair, most=most) if wanted else (0, [], 0.0)
    for b in beats:
        if b["tool"] == "custom" and not b.get("spec"):
            b["tool"] = "speaker"  # no drawing: the lettering below may take its place
    beats = fill_gaps(beats, words, faces.duration, chin, hair)
    shows, items, missing, moves = layout(beats, words, faces.duration, chin, hair)
    seen = heads(faces, matrix)
    fit_heads(items, seen)
    set_backing(items, Stage(video, matrix, [], [], None, None))
    dusk = light_change(raw, words)
    for item in items:
        if item["type"] == "giant" and dusk is not None and -.3 <= item["at"] - dusk < 1.3:
            item["neon"], item["look"] = True, "cyan"
    return dict(beats=beats, accent=accent, matrix=matrix, shows=shows, items=items, missing=missing, moves=moves, relight=light_change(raw, words), new=new, heads=seen)


def stage_for(video, p):
    model = scene_matte.available()
    if not model:
        raise SystemExit("the Depth style needs a cutout model, and none is installed")
    stage = Stage(video, p["matrix"], p["shows"], p["moves"], p["relight"], model, p["items"], p.get("heads", ()))
    stage.accent = p["accent"]  # listing cards take the video's colour
    return stage


def run(a, rules, step, analyse_cached, load_ai, load_env, Timing):
    """Called by run.py --mode scenes --look depth."""
    timing = Timing.model_validate(read_json(a.timing))
    faces, shots = step("2 analyse (faces, shots)", analyse_cached, a.video, rules, a.max_seconds)
    words = [w for w in timing.words if w.start < faces.duration]
    if not words:
        raise SystemExit("the timing file has no words inside the video")
    duration = faces.duration
    n = 1
    while (out := ROOT / "output" / f"{a.video.stem}_depth_{n}").joinpath("final.mp4").exists():
        n += 1
    out.mkdir(parents=True, exist_ok=True)

    warnings, source, raw, cfg = [], "rules", None, None
    if not a.no_ai:
        load_env()
        cfg = load_ai()
    if a.scenes_file:
        raw, source = read_json(a.scenes_file), "file"
    elif cfg and cfg["enabled"]:
        try:
            from . import scene_look
            frames = scene_look.frames_sheets(a.video, words, duration, out / "frames.jpg") if cfg.get("see_frames") else []
            raw, source = step("3 AI director", ask_director, words, cfg, frames), "ai"
        except (RuntimeError, ValueError, KeyError, OSError) as e:
            warnings.append(str(e)[:300])
    if raw is None:
        raw = rules_plan(words)
    if warnings:
        print("WARNING: The AI director did not run, so this video was edited by simple rules and is weaker than usual. Reason: " + warnings[0])
    write_json(out / "depth_plan.json", raw)

    def check(beats):
        try:
            looked, replaced, dropped = check_footage(beats, words, cfg, out)
            print(f"        footage checked: {looked} looked at, {replaced} searched again, {dropped} dropped")
        except (RuntimeError, ValueError, OSError) as e:
            warnings.append(f"footage not checked: {str(e)[:200]}")
            print(f"        note: the footage could not be checked ({str(e)[:200]})")

    p = step("4 scene plan", plan_video, a.video, raw, words, faces, shots, check if cfg and cfg["enabled"] and cfg.get("check_photos") else None, cfg, out)
    write_json(out / "depth_plan.json", raw)  # now with the new drawings, so the same plan can be rendered again without paying twice
    made, dropped, cost = p.get("new", (0, [], 0.0))
    if made or dropped:
        print(f"        new animations: {made} made, {len(dropped)} dropped, cost ${cost:.3f}")
    for why in dropped:
        warnings.append(f"no new animation for {why}")
        print(f"        note: no new animation for {why}")
    print(f"        editing style: depth\n        scenes chosen by: {source} | {len(p['beats'])} beats | accent {p['accent']}")
    print(f"        tools used: {', '.join(sorted({b['tool'] for b in p['beats']}))}{', light change' if p['relight'] is not None else ''}")
    for q in p["missing"]:
        print(f"        note: no free footage found for '{q}'")
    write_json(out / "depth_layout.json", {k: p[k] for k in ("accent", "shows", "items", "moves", "relight")})

    layer = out / "graphics.webm"
    step("5 graphics (HyperFrames)", render.render, project(out / "project", p["items"], duration, p["accent"]), layer,
         {**rules, "render": {**rules["render"], "quality": "high"}}, 1)

    def export():
        voice = None
        if media.probe(a.video).get("audio"):
            try:
                voice = sound_clean.enhance(a.video, out)
            except (RuntimeError, OSError) as e:
                print(f"        sound: could not be cleaned, the original is used ({e})")
        if voice:
            mood = raw.get("mood") if raw.get("mood") in music.MOODS else "upbeat"
            try:
                track = music.pick(mood)
                voice = music.mix(voice, track, out / "voice_music.wav", duration)
                credit = music.credit(track)
                if credit:
                    (out / "credits.txt").write_text(credit, encoding="utf-8")
                    print(f"        music: {mood} ({track.name}); put this in the post: {credit}")
            except (RuntimeError, OSError) as e:
                print(f"        music: could not be added ({e})")
            try:
                voice = scene_sfx.mix(voice, sounds(p["shows"], p["items"], p["moves"], duration), out / "voice_sfx.wav", "soft")
            except (RuntimeError, OSError) as e:
                print(f"        sound effects: could not be added ({e})")
        encode(stage_for(a.video, p), layer, voice, out / "final.mp4", duration)

    step("6 pictures, lettering and export", export)
    failures = step("7 QC", archway.check, out / "final.mp4", duration, p["beats"], len(words))
    write_json(out / "qc.json", dict(passed=not failures, failures=failures, warnings=warnings + [f"no footage: {q}" for q in p["missing"]]))
    print("\nQC:", "PASSED, now watch the video once yourself" if not failures else "FAILED")
    for f in failures:
        print("  -", f)
    print("video:", out / "final.mp4")
    return 0 if not failures else 2


def stills(video, raw, words, faces, shots, times, out, check=None, cfg=None):
    """One sheet of composed frames at these seconds (None: a moment from everything drawn), to judge a plan without making the video."""
    from . import scene_look
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    p = plan_video(video, raw, words, faces, shots, check, cfg, out)
    page = project(out / "project", p["items"], faces.duration, p["accent"]) / "index.html"
    page.write_text(page.read_text(encoding="utf-8").replace("</body>", scene_look.SEEK + "</body>"), encoding="utf-8")
    stage, tiles = stage_for(video, p), []
    if times is None:
        drawn = [i["at"] + min(1.1, (i["to"] - i["at"]) * .8) for i in p["items"] if i["type"] != "cap"] + [r["start"] + 1.2 for r in p["shows"] if r["tiles"]]
        times = sorted({round(min(faces.duration - .2, x), 1) for x in drawn})[:18]
    for t in times:
        png = (out / "_still.png").resolve()
        subprocess.run([str(scene_look.chrome()), "--headless", "--hide-scrollbars", "--allow-file-access-from-files", "--default-background-color=00000000",
                        f"--window-size={W},{2 * H}", "--virtual-time-budget=4000", f"--screenshot={png}", f"{page.resolve().as_uri()}?t={t:.3f}"], capture_output=True, timeout=120)
        over = cv2.imread(str(png), cv2.IMREAD_UNCHANGED)
        png.unlink()
        stage.matte.reset()
        tile = cv2.resize(stage.frame(t, over), (270, 480), interpolation=cv2.INTER_AREA)
        cv2.putText(tile, f"{t:g}", (6, 472), 0, .5, (0, 255, 255), 2, cv2.LINE_AA)
        tiles.append(tile)
    while len(tiles) % 6:
        tiles.append(np.zeros_like(tiles[0]))
    sheet = np.vstack([np.hstack(tiles[i:i + 6]) for i in range(0, len(tiles), 6)])
    cv2.imencode(".jpg", sheet, [1, 88])[1].tofile(str(out / "stills.jpg"))
    return p
