"""The name card of the speaker and the price tag. Both show only what the owner typed or the speaker said, never a made-up value."""
import re

from . import facts

AMOUNT = re.compile(r"^(₹|rs\.?)?(\d[\d,]*(?:\.\d+)?)(k|l|lakhs?|cr|crores?)?$")
UNITS = dict(lakh="Lakh", lakhs="Lakh", l="Lakh", crore="Crore", crores="Crore", cr="Crore", thousand="Thousand", million="Million", k="K")
MONEY = {"₹", "rs", "rs.", "rupees", "rupee", "inr"}


def _plain(word):
    return word.lower().strip(" .,!?:;\"'()")


def prices(words, seconds=3.0):
    """A tag for every price that is said: a number with a money word or a unit such as lakh or crore beside it."""
    out, free_from = [], 0.0
    said = [_plain(w.text) for w in words]
    for i, token in enumerate(said):
        found = AMOUNT.match(token)
        if not found or words[i].start < free_from:
            continue
        sign, number, unit = found.groups()
        after = said[i + 1] if i + 1 < len(said) else ""
        if not unit and after in UNITS:
            unit = after
        rupees = bool(sign) or after in MONEY or (i and said[i - 1] in MONEY) or unit in ("l", "lakh", "lakhs", "cr", "crore", "crores")
        if not rupees and not sign:  # "3 thousand families" is not a price
            continue
        lead = " ".join(said[max(0, i - 4):i])
        label = "STARTING AT" if re.search(r"start|from|onwards|shuru", lead) else "PRICE"
        value = ("₹" if rupees else "") + number + (" " + UNITS[unit] if unit else "")
        out.append(dict(kind="price", label=label, value=value, at=round(words[i].start, 3), out=round(words[i].start + seconds, 3)))
        free_from = words[i].start + seconds
    return out


FACT_LABELS = dict(size="SIZE", BHK="CONFIGURATION", distance="DISTANCE")
LOCALITY = ("nagar", "colony", "road", "vihar", "marg", "enclave", "chowk", "sector", "puram", "bagh")


def places(words):
    """[{kind, text, first, last}] for a locality that is named: a capitalised name before Nagar, Colony, Road and the like."""
    out = []
    for i, w in enumerate(words):
        if i and _plain(w.text) in LOCALITY and words[i - 1].text[:1].isupper():
            out.append(dict(kind="place", text=" ".join(x.text for x in words[i - 1:i + 1]).strip(" .,"), first=i - 1, last=i))
    return out


def fact_cards(scenes, words):
    """A card for every size, BHK, distance and locality the speaker says. It takes the caption's own place (already clear of
    the face) and the captions with the same words are hidden, so nothing is written twice. Words are shown as heard."""
    labels, out = dict(FACT_LABELS, place="LOCATION"), []
    wanted = sorted([f for f in facts.find(words) if f["kind"] in FACT_LABELS] + places(words), key=lambda f: f["first"])
    for f in wanted:
        span = set(range(f["first"], f["last"] + 1))
        for s in scenes:
            if s.get("type") != "speaker_title" or s.get("clip") or s.get("fullscreen"):
                continue
            hit = [g for g in s.get("groups", []) if not g.get("hidden") and span & {w["i"] for line in g.get("lines", []) for w in line["words"]}]
            if not hit:
                continue
            for g in hit:
                g["hidden"] = True
            at, end = hit[0]["in"], hit[-1]["out"]
            out.append(dict(kind="price fact", label=labels[f["kind"]], value=f["text"], at=round(at, 3), out=round(end, 3), y=round(hit[0]["band"][0])))
            break
    return out


def name_card(scenes, kit, safe_top=220):
    """The speaker's name and title, once, in the first stretch where the speaker is on screen and no caption stands at the top."""
    name = (kit or {}).get("speaker", "")
    if not name:
        return []
    for s in scenes:
        if s.get("type") != "speaker_title" or s.get("clip") or s.get("fullscreen") or s["end"] - s["start"] < 1.2:
            continue
        if any((g.get("band") or [999])[0] <= safe_top for g in s.get("groups", [])):
            continue
        return [dict(kind="name", label=kit.get("role", ""), value=name, at=round(s["start"] + .15, 3), out=round(min(s["end"], s["start"] + 3.5), 3))]
    return []
