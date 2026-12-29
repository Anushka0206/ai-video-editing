"""A real estate feature that is named gets a picture at that moment: one feature a full-screen story scene, several together photo cards."""
import re

from . import scene_director
from .scene_director import norm

# what may be said -> (label on the card, photo search words that find the right thing)
NAMED = {
    "interiors": ("Interiors", "luxury living room interior design"), "interior": ("Interiors", "luxury living room interior design"),
    "amenities": ("Amenities", "residential clubhouse swimming pool"), "walkthrough": ("Walkthrough", "modern house interior hallway"),
    "walkthroughs": ("Walkthrough", "modern house interior hallway"), "tours": ("Virtual tour", "virtual reality headset real estate"),
    "images": ("3D images", "modern apartment building architecture"), "videos": ("Videos", "videographer filming modern house"),
    "floor": ("Floor plan", "architect floor plan blueprint"), "vouchers": ("Brochure", "real estate brochure design"),
    "brochure": ("Brochure", "real estate brochure design"), "construction": ("Construction", "tower crane building construction"),
    "building": ("Building", "modern apartment building exterior"), "apartment": ("Apartment", "modern apartment building exterior"),
    "tower": ("Tower", "residential tower skyscraper"), "lobby": ("Lobby", "luxury apartment lobby"), "gym": ("Gym", "modern residential gym"),
    "pool": ("Swimming pool", "residential swimming pool"), "clubhouse": ("Clubhouse", "luxury clubhouse lounge"), "garden": ("Garden", "landscaped residential garden"),
    "park": ("Park", "landscaped park walkway"), "kitchen": ("Kitchen", "modular kitchen interior"), "bedroom": ("Bedroom", "luxury bedroom interior"),
    "balcony": ("Balcony", "apartment balcony view"), "washroom": ("Washroom", "luxury bathroom interior"), "bathroom": ("Bathroom", "luxury bathroom interior"),
    "parking": ("Parking", "residential parking basement"), "security": ("Security", "security gate cctv residential"), "school": ("School", "school building campus"),
    "hospital": ("Hospital", "hospital building exterior"), "metro": ("Metro", "metro train station"), "airport": ("Airport", "airport terminal"),
    "mall": ("Mall", "shopping mall interior"), "plot": ("Plots", "land plot aerial view"), "plots": ("Plots", "land plot aerial view"),
    "villa": ("Villa", "luxury villa exterior"), "home": ("Dream home", "beautiful modern house exterior"), "buyers": ("Home buyers", "family holding new house keys"),
    "flat": ("Flats", "modern apartment interior"), "office": ("Office", "modern office interior"), "shop": ("Shops", "retail shop street"),
}
CARDS = "photo_cards"
DECOR = {  # a card of its own for what is said: (words that call it, most times in a video, needs a key word)
    "label_box": ({"galti", "galtiyan", "galtiya", "mistake", "mistakes", "nuksan", "loss", "approval", "rera", "registry", "pachtaoge", "ruko"}, 3, True),
    "money_rain": ({"paisa", "paise", "money", "rent", "emi"}, 1, False),
    "question_marks": ({"kaha", "kahan", "kyun", "kaise", "why", "where", "how"}, 1, False),
}
ONLINE = {"digital", "online", "instagram", "marketing", "social"}


# footage for the stretches in which only the speaker is seen: (words that call it, label, search words)
CONTEXT = [({"buyer", "buyers", "invest", "investment"}, "Home buyers", "real estate agent showing apartment to couple"),
           ({"book", "booking", "bookings", "talk"}, "Booking", "business handshake office"),
           ({"future", "dream", "vision", "living", "lifestyle", "experience"}, "Living", "luxury apartment living room"),
           ({"trust", "success", "project"}, "Project", "modern apartment building exterior")]
SPARE = [("Skyline", "city buildings aerial"), ("Tower", "apartment building exterior"), ("Interior", "modern interior apartment"),
         ("Pool", "apartment swimming pool"), ("Kitchen", "modern kitchen interior"), ("Bedroom", "cozy bedroom interior"), ("Family", "happy family at home"), ("Keys", "handing over house keys"), ("Design", "architect working on building plan"), ("Garden", "residential garden walkway")]


# what is said -> what a viewer should see (words, label, search words). The first match wins.
SCENES = [({"construction", "site"}, "Building site", "construction crane building"),
          ({"amenities", "amenity", "lifestyle", "pool", "club"}, "Amenity pool", "villa swimming pool"),
          ({"interiors", "interior", "spaces"}, "Living room", "modern living room"),
          ({"brochure", "brochures", "plan", "plans", "layout"}, "Building plans", None),
          ({"3d", "walkthrough", "virtual", "videos", "films", "tour", "tours"}, "Virtual tour", None),
          ({"buyers", "buyer", "invest", "bookings", "booking"}, "New home", None),
          ({"emotionally", "dream", "future", "living", "home"}, "Family home", "family living room"),
          ({"trust", "success"}, "Handshake", "business handshake deal")]


def concrete(cut, words):
    """The director's vague search words are replaced by a filmable picture of what that line says."""
    brolls = list(cut.brolls or [])
    used, scenes, drawn = set(), list(cut.scenes), -9.0
    for k, s in enumerate(cut.scenes):
        if s.template not in ("story_scene", "top_photo", "photo_cards") and not (s.template == "speaker_title" and any(s.first <= b.word <= s.last for b in brolls)):
            continue
        said = {norm(words[i].text): i for i in range(s.first, s.last + 1)}
        hit = next(((label, query, next(said[w] for w in said if w in keys)) for keys, label, query in SCENES if label not in used and set(said) & keys), None)
        if not hit:
            continue
        label, query, word = hit
        used.add(label)
        brolls = [b for b in brolls if not s.first <= b.word <= s.last]
        if query is None:  # no footage for this: the see-through graphic, or the speaker
            brolls = [b for b in brolls if not s.first <= b.word <= s.last]
            start = words[s.first].start
            graphic = start - drawn >= 6 and not any(x.template == "line_art" for x in scenes[max(0, k - 1):k + 2])
            drawn = start if graphic else drawn
            scenes[k] = s.model_copy(update=dict(template="line_art" if graphic else "speaker_title", emphasis=[]))
            continue
        brolls.append(scene_director.Broll(word=word, subject=label, query=query, kind="photo"))
    return cut.model_copy(update=dict(scenes=scenes, brolls=sorted(brolls, key=lambda b: b.word)))


SHAPED = re.compile(r"\b(house|home|homes|tower|building|project|projects|floor|plan|plans|plot|land|location|possession|keys?|price|money|invest)\b")


DESIGNED = ("word_lockup", "story_scene", "top_photo", "photo_cards", "label_box", "money_rain", "line_art", "question_marks", "number_flip", "chart_grow", "photo_wall")


def graphics_in(cut, words):
    """A few see-through graphics where the words name something that has a shape: spread out, never beside another designed scene."""
    scenes, last = list(cut.scenes), -9.0
    have = sum(s.template == "line_art" for s in scenes)
    for k, s in enumerate(scenes):
        start, end = words[s.first].start, words[s.last].end
        beside = any(0 <= j < len(scenes) and scenes[j].template in ("line_art", "money_rain") for j in (k - 1, k + 1))
        if (have < 3 and k and (s.template not in DESIGNED or (s.template == "story_scene" and scenes[k - 1].template == "story_scene")) and not beside and end - start >= 1.2 and start - last >= 8
                and [s.first, "line_art"] not in (cut.avoid or []) and SHAPED.search(" ".join(norm(words[i].text) for i in range(s.first, s.last + 1)))):
            scenes[k], last, have = s.model_copy(update=dict(template="line_art", emphasis=[])), start, have + 1
    return cut.model_copy(update=dict(scenes=scenes))


def fill(cut, words):
    """No stretch of much more than four seconds without footage."""
    scenes, brolls, spare, seen_at = [], list(cut.brolls or []), list(SPARE), 0.0
    footage = ("story_scene", "top_photo", CARDS)
    for k, s in enumerate(cut.scenes):
        start, end = words[s.first].start, words[s.last].end
        near = False  # footage may be close to footage: the owner wants it wherever it fits
        if (k and s.template == "speaker_title" and not near and end - seen_at > 2 and end - start >= 1.2 and spare
                and not any(a[0] == s.first and a[1] in footage for a in cut.avoid or []) and not (scenes and scenes[-1].template in footage)
                and not any(g.word in range(s.first, s.last + 1) for g in cut.graphics or [])):
            said = {norm(words[i].text): i for i in range(s.first, s.last + 1)}
            hit = next(((said[w], label, query) for keys, label, query in CONTEXT for w in said if w in keys and label not in [b.subject for b in brolls]), None)
            word, label, query = hit or (s.first, *spare.pop(0))
            brolls = [b for b in brolls if not s.first <= b.word <= s.last]
            brolls.append(scene_director.Broll(word=word, subject=label, query=query, kind="photo"))
            s = s.model_copy(update=dict(template="story_scene", emphasis=[]))
        if s.template in footage:
            seen_at = end
        scenes.append(s)
    return cut.model_copy(update=dict(scenes=scenes, brolls=sorted(brolls, key=lambda b: b.word)))


def apply(cut, words, kit):
    if cut.look == "earthy":  # one look: of the diagrams only the clean word lists
        cut = cut.model_copy(update=dict(graphics=[g for g in cut.graphics or [] if g.kind in ("tags", "checklist", "flow", "versus", "stat", "stepper", "bars", "progress")]))  # the diagrams that take the video's own colour
    seen, last, scenes, brolls = set(), "", [], list(cut.brolls or [])
    for s in cut.scenes:
        inside = range(s.first, s.last + 1)
        refused = {a[1] for a in cut.avoid or [] if a[0] == s.first}  # what the review took off this moment stays off
        if refused & {"story_scene", "top_photo", CARDS, "photo"}:
            brolls = [b for b in brolls if b.word not in inside]
            last = s.template
            scenes.append(s)
            continue
        busy = any(g.word in inside for g in cut.graphics or [])
        hits = []
        for i in inside:
            found = NAMED.get(norm(words[i].text))
            if found and found[0] not in seen and found[0] not in [h[1][0] for h in hits]:
                hits.append((i, found))
        online = next((i for i in inside if norm(words[i].text) in ONLINE), None)
        if online is not None and "icon_orbit" in kit and "icon_orbit" not in refused and "icon_orbit" not in [x.template for x in scenes] and not busy:
            scenes.append(s.model_copy(update=dict(template="icon_orbit", emphasis=[scene_director.Emphasis(first=online, last=online, style="big")])))
            brolls = [b for b in brolls if b.word not in inside]
            last = "icon_orbit"
            continue
        card = next(((name, i) for name, (said, most, _) in DECOR.items() if name in kit and name not in refused and [x.template for x in scenes].count(name) < most and last != name
                     for i in inside if norm(words[i].text) in said), None)
        if card and not busy and s.template in (scene_director.SPEAKER, "word_lockup") and words[s.last].end - words[s.first].start >= .8:
            name, i = card
            key = [scene_director.Emphasis(first=i, last=i, style="big")] if DECOR[name][2] else []
            scenes.append(s.model_copy(update=dict(template=name, emphasis=key)))
            last = name
            continue
        long_enough = words[s.last].end - words[s.first].start >= .9
        if hits and not busy and s.template in (scene_director.SPEAKER, "word_lockup", "story_scene", CARDS):
            several = len(hits) > 1 or s.template == "word_lockup" or last == "story_scene" or not long_enough
            name = CARDS if several and CARDS in kit else "story_scene" if "story_scene" in kit else None
            if name == "story_scene" and "top_photo" in kit and len(seen) % 2:  # full footage and a photo above the speaker take turns
                name = "top_photo"
            if name:
                hits = hits[:3] if name == CARDS else hits[:1]
                seen.update(h[1][0] for h in hits)
                brolls = [b for b in brolls if b.word not in inside]
                brolls += [scene_director.Broll(word=i, subject=label, query=query, kind="photo") for i, (label, query) in hits]
                s = s.model_copy(update=dict(template=name, emphasis=[] if name == CARDS else s.emphasis))
        last = s.template
        scenes.append(s)
    out = cut.model_copy(update=dict(scenes=scenes, brolls=sorted(brolls, key=lambda b: b.word)))
    return concrete(fill(graphics_in(out, words) if "line_art" in kit else out, words), words) if out.look == "earthy" and "story_scene" in kit else out
