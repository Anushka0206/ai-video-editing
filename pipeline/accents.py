"""The property reel's accents: a few real pictures, a figure or a list beside the speaker, and a big word behind them.
The director may choose its own; this adds what the talk calls for and the director left out, so every video has some.
The speaker and the property stay the picture: the accents are few and spaced."""
import re

from .rulebook import norm

# what is nearby or around the property, and what to search for it (the camera is not showing these)
PLACES = {"school": "children going to school", "grocery": "supermarket shopping", "kirana": "supermarket shopping", "dmart": "supermarket shopping",
          "mall": "shopping mall interior", "hospital": "hospital building", "metro": "metro train station", "airport": "airport terminal",
          "office": "people going to office", "gym": "gym interior", "pool": "swimming pool", "temple": "indian temple", "park": "green park walkway",
          "highway": "highway road aerial", "college": "college campus", "market": "indian market street"}
LISTED = {"dmart": "DMart", "wtp": "WTP", "hospital": "Hospital", "school": "School", "metro": "Metro", "mall": "Mall", "club": "Club House",
          "parking": "Car Parking", "gym": "Gym", "pool": "Pool", "lift": "Lift", "security": "Security", "park": "Park", "balcony": "Balcony",
          "washroom": "Washroom", "kitchen": "Modular Kitchen"}
BIG = ("bhk", "nagar", "colony", "dream", "luxury", "premium", "villa", "plot", "kitchen", "bedroom", "balcony", "lakh", "lakhs", "crore", "ready", "gated")
UNITS = {"square": "Sq. Ft.", "sq": "Sq. Ft.", "sqft": "Sq. Ft.", "gaj": "Gaj", "yard": "Sq. Yd.", "lakh": "Lakh", "lakhs": "Lakh", "crore": "Crore"}
SAID = {"hundred": 100, "thousand": 1000}
ONES = {w: i for i, w in enumerate("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split())}
ONES.update({w: 10 * i for i, w in enumerate("twenty thirty forty fifty sixty seventy eighty ninety".split(), 2)})


def figure(words, first, last):
    """(first word of the number, the number as figures, its unit) for a size or a price said in this part; None otherwise."""
    for k in range(first + 1, last + 1):
        unit = UNITS.get(norm(words[k].text))
        if not unit:
            continue
        j = k - 1
        while j >= first and (norm(words[j].text) in ONES or norm(words[j].text) in SAID or re.fullmatch(r"[\d,.]+", norm(words[j].text))):
            j -= 1
        said = [norm(words[i].text) for i in range(j + 1, k)]
        if not said:
            continue
        digits = next((t for t in said if re.fullmatch(r"[\d,.]+", t)), None)
        if digits is None:
            total = 0
            for t in said:
                total = total * SAID[t] if t in SAID else total + ONES[t]
            digits = str(total)
        return j + 1, digits, unit


def add(cut, words, kit):
    """cut with up to 3 pictures, 3 diagrams and 3 big words added on plain speaker scenes, never two accents side by side."""
    from .scene_director import SPEAKER, Broll, Emphasis, Graphic
    scenes, graphics, brolls = list(cut.scenes), list(cut.graphics or []), list(cut.brolls or [])
    inside = lambda s, item: s.first <= item.word <= s.last
    busy = lambda k: 0 <= k < len(scenes) and (scenes[k].template != SPEAKER or any(inside(scenes[k], g) for g in graphics))
    free = lambda k: k and not busy(k) and not busy(k - 1) and not busy(k + 1) and not any(inside(scenes[k], b) for b in brolls)
    room = lambda limit, have: max(0, limit - have)

    left = room(3, sum(s.template == "story_scene" for s in scenes))
    for k, s in enumerate(scenes):
        hit = next((i for i in range(s.first, s.last + 1) if norm(words[i].text) in PLACES), None)
        if left and "story_scene" in kit and hit is not None and free(k):
            name = norm(words[hit].text)
            scenes[k] = s.model_copy(update=dict(template="story_scene"))
            brolls.append(Broll(word=hit, subject=name.title(), query=PLACES[name], kind="photo", reason="a place near the property"))
            left -= 1

    left = room(3, len(graphics))
    for k, s in enumerate(scenes):
        if not left or not free(k):
            continue
        size = figure(words, s.first, s.last)
        near = scenes[k + 1].last if k + 1 < len(scenes) else s.last
        listed = list(dict.fromkeys(LISTED[norm(words[i].text)] for i in range(s.first, s.last + 1) if norm(words[i].text) in LISTED))
        if size:
            graphics.append(Graphic(word=size[0], kind="stat", value=size[1], title=size[2], why="the size or price said"))
        elif len(listed) >= 2 and near >= s.last:
            start = next(i for i in range(s.first, s.last + 1) if norm(words[i].text) in LISTED)
            graphics.append(Graphic(word=start, kind="checklist" if "Car Parking" in listed else "tags", items=listed[:4], why="amenities named together"))
        else:
            continue
        left -= 1

    left = room(3, sum(s.template == "giant_word" for s in scenes))
    used = set()
    for k, s in enumerate(scenes):
        hit = next((i for i in range(s.first, s.last + 1) if norm(words[i].text) in BIG and norm(words[i].text) not in used), None)
        if left and "giant_word" in kit and hit is not None and free(k) and words[s.last].end - words[s.first].start >= 1.1:
            used.add(norm(words[hit].text))
            scenes[k] = s.model_copy(update=dict(template="giant_word", emphasis=[Emphasis(first=hit, last=hit, style="big")]))
            left -= 1
    return cut.model_copy(update=dict(scenes=scenes, graphics=graphics, brolls=brolls))


PLAIN = set("""hai hain hoga hogi honge tha thi raha rahi rahe jata jati jaati jaata karna karne karte kijiye lijiye milega milegi milne wala wali wale vaala vaali vaale
chahiye paas sirf bahut boht kitna kitni kitne apna apni aapka aapki aapko yahan yaha wahan waha kuchh kuch agar phir bhi liye saath sath andar bahar
dekhiye dekhte aaiye aaye gaya gayi huye hota hoti hote sabko sabse jiske jiski mein main hamara humara unke iske uske about these those there which where
their would could should because every other really minton minute minutes""".split())


def key_word(words, s):
    """(first, last) of the word of this part that is worth standing large, or None."""
    part = range(s.first, s.last + 1)
    size = figure(words, s.first, s.last)
    if size:
        return size[0], min(s.last, size[0] + 1) if norm(words[min(s.last, size[0] + 1)].text) in ONES or norm(words[min(s.last, size[0] + 1)].text) in SAID else size[0]
    marked = [e for e in s.emphasis if e.style != "small" and len(norm(words[e.first].text)) > 2]
    if marked:
        return marked[0].first, min(marked[0].last, marked[0].first + 1)
    hit = next((i for i in part if norm(words[i].text) in BIG or norm(words[i].text) in PLACES or norm(words[i].text) in LISTED), None)
    if hit is None:
        rest = [i for i in part if len(norm(words[i].text)) >= 5 and norm(words[i].text) not in PLAIN]
        hit = max(rest, key=lambda i: len(norm(words[i].text)), default=None)
    return None if hit is None else (hit, hit)


def lockups(cut, words):
    """Every second plain speaker part (or sooner, where none stood for a while) gets its key word huge behind the speaker."""
    from .scene_director import SPEAKER, Emphasis
    scenes, quiet, used = list(cut.scenes), 9, set()
    for k, s in enumerate(scenes):
        if s.template == "word_lockup":
            quiet = 0
            continue
        busy = s.template != SPEAKER or any(s.first <= g.word <= s.last for g in cut.graphics or [])
        hit = None if busy or quiet < 1 or words[s.last].end - words[s.first].start < .9 else key_word(words, s)
        if hit and norm(words[hit[0]].text) not in used:
            used.add(norm(words[hit[0]].text))
            scenes[k] = s.model_copy(update=dict(template="word_lockup", emphasis=[Emphasis(first=hit[0], last=hit[1], style="big")]))
            quiet = 0
        else:
            quiet += 1
    return cut.model_copy(update=dict(scenes=scenes))
