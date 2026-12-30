"""The moving parts of a reel: video cutaways and drawn graphics, both chosen from the words that are said, so any video gets them."""
import re

from . import broll

# said word -> the stock clip that shows it (the checked library first, then a free one)
CUTAWAYS = [
    (r"construction", "construction site"), (r"interiors?", "interior"), (r"amenit|pool", "swimming pool"), (r"virtual|vr|tours?", "virtual reality"),
    (r"plans?|blueprint|brochure|architect", "architect blueprint"), (r"videos?|cinematic|shoot|film", "video camera"), (r"dream|homes?|house|villa|property|projects?|buyers?|family|families|lifestyle|living", "future home"), (r"money|invest\w*|price|emi|loan", "counting cash"), (r"trust|deal|bookings?|sales?|sign", "handshake"),
    (r"keys?|possession", "house keys"), (r"phone|online|whatsapp|instagram", "smartphone"),
]
# said word -> the icon that stands beside that word. Only words that name a thing: a wrong icon is worse than none
ICONS = [
    (r"bookings?|visits?|appointments?", "calendar"), (r"plans?|layouts?|floor|blueprint", "plan"), (r"videos?|walkthrough|films?", "play"), (r"virtual|vr|3d", "cube"),
    (r"trust|safe|secure|security", "shield"), (r"homes?|house|villa|flat|property", "home"), (r"buyers?|clients?|family|families", "people"),
    (r"money|invest\w*|price|emi|loan", "coin"), (r"emotion\w*|love|dream", "heart"), (r"construction|projects?|tower|building", "tower"), (r"increas\w*|growth|sales", "chart"),
]
SHOWS = ("words", "stack", "stamp", "type", "split", "punch", "echo", "rise")


def _plain(text):
    return re.sub(r"[^\w]", "", text.lower())


def _match(table, word):
    return next((v for pattern, v in table if re.fullmatch(pattern, word)), None)


def _picked(items, words, key):
    """{word number: entry} of what the director asked for, the unusable ones dropped."""
    return {int(c["word"]): str(c[key]).strip() for c in (items if isinstance(items, list) else [])
            if isinstance(c, dict) and str(c.get("word", "")).isdigit() and int(c["word"]) < len(words) and str(c.get(key, "")).strip()}


def cutaways(scenes, words, fetch, picked=None, apart=1.5):
    """Gives some scenes a full-screen clip of what is being said. Never the first or the last one, never two in a row."""
    used, last_end, warnings = set(), -apart, []
    for k, s in enumerate(scenes):
        if k == 0 or k == len(scenes) - 1 or s["type"] != "speaker_title" or s["start"] - last_end < apart or s["end"] - s["start"] < 1.0:
            continue
        asked = _picked(picked, words, "show")
        for i in sorted(range(s["first"], s["last"] + 1), key=lambda i: i not in asked):  # the director's choice first
            subject = asked.get(i) or _match(CUTAWAYS, _plain(words[i].text))
            if not subject or subject in used:
                continue
            path, note = broll.find_clip(subject, fetch, subject, "photo")
            warnings += [note] if note else []
            if path and str(path) not in used:
                s["clip"] = str(path)
                used.update((subject, str(path)))
                last_end = s["end"]
                for g in s["groups"]:
                    g["on_clip"] = True
                break
    return warnings


# the look of the large key word, chosen by the director for each video (open fonts, assets/fonts). One of these plus the small-text font.
FACES = dict(modern=("Poppins-ExtraBold.ttf", "a bold rounded sans: friendly, clear"),
             editorial=("DMSerifDisplay-Italic.ttf", "an italic serif: premium homes, lifestyle"),
             bold=("Anton-Regular.ttf", "tall condensed capitals: offers, urgency, big numbers"),
             classic=("AbrilFatface-Regular.ttf", "a heavy high-contrast serif: luxury, villas"),
             script=("GreatVibes-Regular.ttf", "handwriting: warm, family, dream home"))
FILLER = set("""ko ke ki ka hai hain ho to me mein se ye yeh wo woh aur bhi hi na jo pe par the tha thi kya kuch sa si apna apni aapko aapka aapki hota hoti
jaati jata raha rahi rahe liye saath wala wali agar phir sab a an and or of in on at for with is are be it its this that so we you i""".split())


def face(design, words):
    """The font file for the key words: the director's choice, else one picked by the words so that videos differ."""
    name = str((design if isinstance(design, dict) else {}).get("font", ""))
    if name not in FACES:
        name = list(FACES)[sum(len(w.text) for w in words) % len(FACES)]
    return FACES[name][0]


def key_word(ids, words, asked=None):
    """The one word of a caption that is made large and coloured: the director's, else a figure, else the longest word that means something."""
    telling = [i for i in ids if _plain(words[i].text) not in FILLER]
    try:
        if int(asked) in telling:
            return int(asked)
    except (TypeError, ValueError):
        pass
    return max(telling, key=lambda i: (any(c.isdigit() for c in words[i].text), len(words[i].text))) if telling else ids[-1]


TOP_WORDS = 440
CALLS = {"bhk", "lakh", "crore", "price", "book", "booking", "call", "visit", "contact", "talk"}


def captions(scenes, words, design, head_at, safe=(220, 1440), icon_apart=5.0):
    """Every caption of a reel gets a way of appearing, a place, a colour and, where a word names a thing, its icon.
    The director's choice comes first; where it chose nothing the ways take turns by the shape of the words, never the same twice in a row."""
    design = design if isinstance(design, dict) else {}
    chosen = {int(c["word"]): c for c in design.get("captions") or [] if isinstance(c, dict) and str(c.get("word", "")).isdigit()}
    asked = {i: n for i, n in _picked(design.get("icons"), words, "icon").items() if n in {v for _, v in ICONS}}
    turns = dict(big=("rise", "echo", "split", "stamp"), mid=("stack", "stamp", "split", "rise"), small=("words", "type", "punch", "words", "stack"))
    at_turn, last, last_icon = dict(big=0, mid=0, small=0), "", -icon_apart
    often = {}  # how many captions have each of the loud styles
    for s in scenes:
        for k, g in enumerate(s["groups"]):
            if "reel" not in g and not s["fullscreen"]:  # the captions of a designed scene: without this they all look alike, one after another
                g["reel"] = ("small", "mid")[(k + at_turn["mid"] + at_turn["small"]) % 2]
                g["designed"] = True
                g.setdefault("band", list(s.get("band") or [safe[1] - 320, safe[1]]))
            if "reel" not in g:  # a designed full-screen scene writes its own words
                continue
            ids = [w["i"] for line in g["lines"] for w in line["words"]]
            own = next((chosen[i] for i in ids if i in chosen), {})
            if not own.get("size") and (s is scenes[0] and k == 0 or any(_plain(words[i].text) in CALLS for i in ids)):
                g["reel"] = "big"  # the hook and the call to action, when the director gave no size
            size = g["reel"]
            g["key"] = key_word(ids, words, own.get("key"))
            show = own.get("show")
            if show not in SHOWS or show == last or (show in ("echo", "stamp", "type") and often.get(show, 0) >= 2):
                for _ in range(len(turns[size])):
                    show = turns[size][at_turn[size] % len(turns[size])]
                    at_turn[size] += 1
                    if show != last and not (show in ("echo", "stamp", "type") and often.get(show, 0) >= 2) and not (show == "stack" and len(ids) < 2) and not (show == "split" and len(ids) < 2) and not (show == "punch" and len(ids) < 2):
                        break
            if g.get("designed"):
                show = "words"
            g["show"] = last = show
            often[show] = often.get(show, 0) + 1
            g["white"] = own.get("colour") == "white"
            head = head_at(g["in"])
            chest = round(min(head["chin"] + 20, safe[1] - 320))
            place = own.get("place")
            if g.get("designed"):
                pass  # the large words of the template stand around this spot
            elif place == "top" and head["top"] - safe[0] > 260:
                g["band"] = [safe[0], round(head["top"] - 10)]
            elif place == "low":
                g["band"] = [safe[1] - 280, safe[1]]
            elif place == "chest" or show in ("stack", "punch", "type"):
                g["band"] = [chest, chest + (300 if show == "stack" else 260)]
            # the empty space over the head is used: large words go there, running words stay at the chest
            high = (TOP_WORDS, round(head["top"] - 10))  # under the handle and the registration box
            large = size == "big" or size == "mid" and show in ("rise", "split", "stamp", "echo")
            if large and not g.get("designed") and not g.get("on_clip") and place not in ("low", "chest") and head.get("found", True) and high[1] - high[0] >= 170:
                g["band"] = list(high)
            for i in ids:
                name = asked.get(i) or _match(ICONS, _plain(words[i].text))
                if name and words[i].start - last_icon >= icon_apart:
                    g["icon"], last_icon = dict(word=i, name=name), words[i].start
                    break


def transitions(scenes, end):
    """Each cutaway comes in and leaves with a transition."""
    return [dict(kind="cut", at=round(max(0, t - .18), 3), out=round(min(end, t + .2), 3), x=0, y=0, size=0, label="")
            for s in scenes if s.get("clip") for t in (s["start"], s["end"])]
