"""The edit when the AI director cannot run (no key, key limit used up, no internet), for the styles learned from reference reels.

It does not understand the talk, so it reads plain signs in the words (a number, a contrast, a list, a name, a thing that can be
photographed) and gives EVERY part of the talk something to look at: an effect of the style, a diagram or a photo card."""
import re

from . import graphic, looks
from .rulebook import CLAUSE_END, SENTENCE_END, norm
from .scene_director import CARDINAL, DULL, SPEAKER, WEAK, Broll, Emphasis, Graphic, Scene, SceneCut, Zoom, chapter, tracker

# a spoken thing that has an obvious photograph: word -> (what the card says, what is searched)
PHOTOS = dict(
    business=("Business owner", "small business owner at work"), owner=("Business owner", "small business owner at work"),
    software=("Software", "software dashboard on laptop screen"), softwares=("Software", "software dashboard on laptop screen"),
    crm=("CRM dashboard", "sales dashboard laptop"), crms=("CRM dashboard", "sales dashboard laptop"), app=("App", "mobile app on phone screen"),
    market=("The market", "business meeting market"), problem=("Stuck", "stressed person at laptop"), problems=("Stuck", "stressed person at laptop"),
    team=("Team", "team working together office"), client=("Client meeting", "client meeting handshake"), clients=("Client meeting", "client meeting handshake"),
    customer=("Customer", "happy customer shop"), customers=("Customers", "customers in shop"), money=("Money", "cash money in hands"),
    phone=("Phone", "person using smartphone"), video=("Video", "video camera filming"), content=("Content", "content creator filming"),
    meeting=("Meeting", "office meeting"), company=("Company", "company office building"), office=("Office", "modern office desk"),
    deal=("Deal", "business handshake deal"), match=("The match", "boxing match"), boxing=("Boxing", "boxing ring"), round=("Final round", "boxer in ring corner"),
    champion=("Champion", "boxing champion belt"), gym=("Training", "gym training"), student=("Students", "students studying"), school=("School", "school classroom"),
    house=("Home", "modern house"), food=("Food", "restaurant food plate"), travel=("Travel", "traveller with backpack"),
)
EFFECTS = dict(  # in the order they are tried; each at most once in a video
    bold=("depth_words", "giant_word", "selection_box", "paper_cutout", "scribble_circle", "strike_replace", "callout", "font_wave", "echo_stack", "doodle_boil"),
    creator=("giant_word", "scribble_circle", "clipboard_note", "paper_cutout", "pixel_block_text", "chalkboard", "script_accent", "tape_label", "sticker_speaker", "sky_world"),
    cool=("split_screen", "script_accent", "neon_word", "selection_box", "depth_words", "tape_label", "callout", "kinetic_words", "stack_cards", "spotlight_dim", "typewriter"),
    ferocious=("type_stack", "giant_word", "arc_text", "paper_cutout", "ring_text", "extruded_word", "tape_label", "floor_text", "script_accent", "kinetic_words", "side_text"),
)
DETERMINERS = set("a an the your my our his her their its every each ek apna apni aapka aapke aapki".split())
NOUN = re.compile(r"(tion|sion|ment|ness|ity|ship|ance|ence|ures|ems|ers|ware|wares)s?$")
CONTRAST = ("but", "instead", "lekin")
SKIP = set("those something anything instead years year ago only also now then solve solves comes come there way".split())  # never set large or drawn: they carry no picture
JOIN = ("or", "and", "aur")


def clean(word):
    return word.text.strip(" .,;:!?…\"'“”")


def strong(a, b, words):
    """The words of a range that mean something on their own."""
    return [i for i in range(a, b + 1) if norm(words[i].text) not in WEAK | DULL | SKIP and len(norm(words[i].text)) > 2]


def things(a, b, words):
    """The words of a range that name something, so that they can stand in a diagram on their own: 'the market', 'your problems',
    'features', 'CRMs'. A verb or a filler there ('existed', 'ago', 'only') makes a diagram that explains nothing."""
    out = []
    for i in strong(a, b, words):
        w, raw = norm(words[i].text), clean(words[i])
        before = norm(words[i - 1].text) if i else ""
        named = raw[:1].isupper() and i and not SENTENCE_END.search(words[i - 1].text) and not raw.startswith("I'")
        listed = before in JOIN and i > 1 and strong(i - 2, i - 2, words)
        if w in PHOTOS or NOUN.search(w) or before in DETERMINERS or named or listed:
            out.append(i)
    return out


def parts(words):
    """The talk in pieces of about 2 to 4 seconds, cut where a sentence or a clause ends."""
    out, start = [], 0
    for i, w in enumerate(words):
        length = w.end - words[start].start
        pause = i + 1 < len(words) and words[i + 1].start - w.end > .25
        if i == len(words) - 1 or (length >= 1.3 and SENTENCE_END.search(w.text)) or (length >= 2.0 and (pause or CLAUSE_END.search(w.text))) or length >= 3.4:
            out.append((start, i))
            start = i + 1
    if len(out) > 1 and words[out[-1][1]].end - words[out[-1][0]].start < 1.2:
        out[-2:] = [(out[-2][0], out[-1][1])]
    return out


def seconds(a, b, words):
    return (words[b + 1].start if b + 1 < len(words) else words[b].end) - words[a].start


def figure(a, b, words):
    """(word, number) of a share said in this part: '80 or 90 %', 'fifty percent'. None when there is none."""
    said = [norm(words[i].text) for i in range(a, b + 1)]
    if not any("%" in words[i].text or t == "percent" for i, t in zip(range(a, b + 1), said)):
        return None
    for i, t in reversed(list(zip(range(a, b + 1), said))):
        n = CARDINAL.get(t) or (int(t.rstrip("%")) if t.rstrip("%").isdigit() else None)
        if n and 1 <= n <= 100:
            return i, n


def diagram(a, b, words, allowed, used, last):
    """The diagram that fits the plain signs of this part, or None."""
    keys = things(a, b, words)
    said = [norm(words[i].text) for i in range(a, b + 1)]
    names = [clean(words[i]) for i in keys][-3:]
    free = lambda kind: kind in allowed and kind != last and used.get(kind, 0) < 2
    share = figure(a, b, words)
    if share:
        for kind in ("ring", "stat"):
            if free(kind):
                return Graphic(word=a, kind=kind, value=str(share[1]), title=" · ".join(clean(words[i]) for i in keys if i > share[0])[:40])
    turn = next((k for k, t in zip(range(a, b + 1), said) if t in CONTRAST), None)
    if turn is not None:
        left, right = [i for i in keys if i < turn][-2:], [i for i in keys if i > turn][:2]
        if left and right and free("versus"):
            return Graphic(word=a, kind="versus", items=[" ".join(clean(words[i]) for i in left), " ".join(clean(words[i]) for i in right)])
    if len(keys) < 2:
        return None
    listed = any(t in JOIN for t in said) or sum(bool(CLAUSE_END.search(words[i].text)) for i in range(a, b)) >= 2
    order = ("checklist", "tags", "folders", "flow") if listed else ("flow", "tags", "cards", "alerts", "folders", "checklist", "fan", "post")
    for kind in order:
        need = dict(tags=3, fan=3).get(kind, 2)
        if free(kind) and len(names) >= need:
            return Graphic(word=a, kind=kind, items=names, title=names[-1] if kind == "post" else "")


def effect(a, b, words, kit, name_of, done):
    """A moving-type or speaker effect of the style that this part can carry, with its big words. None when none is left."""
    keys = strong(a, b, words)
    order = EFFECTS.get(name_of, EFFECTS["bold"])
    if set(order) & set(kit) <= done:  # a long talk: every effect has been used once, so they start again
        done.clear()
    for name in order:
        if name not in kit or name in done or not keys:
            continue
        m, long = kit[name], seconds(a, b, words)
        if not m["seconds"][0] <= long <= m["seconds"][1]:
            continue
        if name == "type_stack":  # the phrase itself, in two or three beats
            count = min(9, b - a + 1)
            if count < 4:
                continue
            size = -(-count // 3)
            spans = [(k, min(k + size - 1, a + count - 1)) for k in range(a, a + count, size)]
        elif m.get("hero") == "all":
            if len(keys) < 2:
                continue
            spans = [(i, i) for i in keys[:3]]
        else:
            pool = [i for i in keys if name != "pixel_block_text" or len(norm(words[i].text)) <= 8]
            if not pool:
                continue
            best = max(pool, key=lambda i: (words[i].text[:1].isupper() and i > a, len(norm(words[i].text))))
            spans = [(best, best)]
        return name, [Emphasis(first=x, last=y, style="big") for x, y in spans]


def dressed(words, kit, look):
    style = looks.get(look)
    allowed = set((style.get("prefer") or {}).get("graphics") or graphic.KINDS)
    scenes, graphics, brolls, used, done, shown = [], [], [], {}, set(), set()
    last_graphic, turn, hidden = "", 0, False
    points = tracker([Scene(template=SPEAKER, first=a, last=b) for a, b in parts(words)], words) if "stepper" in allowed and "chapter_number" not in kit else []
    for n, (a, b) in enumerate(parts(words)):
        keys = strong(a, b, words)
        big = sorted(sorted(keys, key=lambda i: -len(norm(words[i].text)))[:2])
        scene = Scene(template=SPEAKER, first=a, last=b, emphasis=[Emphasis(first=i, last=i, style="big") for i in big], reason="no AI: plain signs in the words")
        photo = next((i for i in range(a, b + 1) if norm(words[i].text) in PHOTOS and PHOTOS[norm(words[i].text)][0] not in shown), None)
        drawing = diagram(a, b, words, allowed, used, last_graphic)
        said = next((i for i in range(a, b + 1) if re.search(r"\d", words[i].text)), None)
        if n and "number_flip" in kit and "number_flip" not in done and said is not None and not hidden:
            scene.template, scene.emphasis, hidden = "number_flip", [Emphasis(first=said, last=said, style="big")], True
            done.add("number_flip")
        elif any(a <= g.word <= b for g in points):  # this style counts its points on a row of dots
            graphics.append(next(g for g in points if a <= g.word <= b))
            last_graphic, hidden = "stepper", False
        elif n and "chapter_number" in kit and chapter(a, b, words) and not figure(a, b, words):
            scene.template, hidden = "chapter_number", False
        else:
            # photo, effect and diagram take turns, so the picture keeps changing; what the words plainly show (a number, a contrast) goes first
            plain = drawing is not None and drawing.kind in ("ring", "stat", "versus")
            want = "diagram" if plain else ("photo", "effect", "diagram")[turn % 3] if n else "photo"
            order = [want] + [k for k in ("effect", "diagram", "photo") if k != want]
            for kind in order:
                if kind == "photo" and photo is not None:
                    label, query = PHOTOS[norm(words[photo].text)]
                    brolls.append(Broll(word=photo, subject=label, query=query, kind="photo"))
                    shown.add(label)
                    if n and "taped_photo" in kit and "taped_photo" not in done and not hidden and kit["taped_photo"]["seconds"][0] <= seconds(a, b, words) <= kit["taped_photo"]["seconds"][1]:
                        scene.template = "taped_photo"  # the photo takes the whole frame
                        done.add("taped_photo")
                    elif drawing:  # drawn instead when no such photo can be had
                        graphics.append(drawing)
                        used[drawing.kind], last_graphic = used.get(drawing.kind, 0) + 1, drawing.kind
                elif kind == "diagram" and drawing:
                    graphics.append(drawing)
                    used[drawing.kind], last_graphic = used.get(drawing.kind, 0) + 1, drawing.kind
                elif kind == "effect" and n:
                    found = effect(a, b, words, {k: m for k, m in kit.items() if not (hidden and m["fullscreen"])}, look, done)
                    if not found:
                        continue
                    scene.template, scene.emphasis = found
                    done.add(found[0])
                else:
                    continue
                turn += 1
                break
            hidden = kit[scene.template]["fullscreen"]
        scenes.append(scene)
    zooms = [Zoom(word=s.emphasis[0].first, move="punch") for s in scenes if s.template == SPEAKER and s.emphasis]
    return SceneCut(look=look, source="rules", scenes=scenes, zooms=zooms, visuals=[], graphics=graphics, brolls=brolls)


def reason(error):
    """The provider's own words for why it refused, without links or keys, short enough to show."""
    text = re.split(r"\s*Manage it|\s*https?://", str(error))[0]
    return re.sub(r"sk-[A-Za-z0-9_-]{8,}", "sk-***", " ".join(text.split()))[:200]
