"""The edit when the AI director cannot run (no key, key limit used up, no internet), for the styles learned from reference reels.

It does not understand the talk, so it reads plain signs in the words (a number, a contrast, a list, a name, a thing that can be
photographed) and gives EVERY part of the talk something to look at: an effect of the style, a diagram or a photo card."""
import json
import re
from types import SimpleNamespace

from . import broll, graphic, looks
from .rulebook import CLAUSE_END, SENTENCE_END, norm
from .scene_director import CARDINAL, DULL, SPEAKER, WEAK, Broll, Emphasis, Graphic, Scene, SceneCut, Zoom, chapter, tracker

# a spoken thing that has an obvious photograph: word -> (what the card says, what is searched)
PHOTOS = dict(
    business=("Shop owner", "shop owner behind counter"), owner=("Shop owner", "shop owner behind counter"),
    software=("Software", "hands typing on laptop"), softwares=("Software", "hands typing on laptop"),
    crm=("Sales desk", "office worker laptop desk"), crms=("Sales desk", "office worker laptop desk"), app=("App", "mobile app on phone screen"),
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
SKIP = set("let's that's here's there's what's i'll i'd you'll he'll she'll still those something anything instead years year ago only also now then solve solves comes come there way".split())  # never set large or drawn: they carry no picture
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


# what the words of a line say -> the effect the reference reels answer it with
SIGNS = dict(
    turn=("but", "instead", "however", "lekin", "decided", "because", "therefore"),
    round=("end", "again", "around", "every", "everything", "always", "whole", "complete", "all", "full", "cycle", "poora", "sab"),
    place=("here", "there", "market", "place", "world", "ground", "floor", "yahan", "wahan", "duniya"),
    secret=("truth", "secret", "honestly", "actually", "wish", "wished", "afraid", "alone", "sach"),
    past=("already", "ago", "old", "before", "past", "everyone", "others", "pehle"),
)
SIGNS.update(
    watch=("see", "seen", "look", "watch", "show", "shows", "video", "attention", "dekho", "dekha"),
    public=("news", "said", "says", "announce", "launch", "launched", "definition", "called", "people", "log", "market"),
    choice=("or", "either", "option", "options", "choose", "pick", "offer", "offers", "chance", "ya"),
    team=("we", "team", "together", "us", "owner", "founder", "myself", "hum"),
)
ANSWERS = dict(turn=("paper_cutout", "extruded_word"), round=("ring_text", "orbit"), place=("floor_text", "side_text"), secret=("spotlight_dim", "script_accent"), past=("halftone_speaker", "arc_text"),
               watch=("cinema_screen",), public=("headline_wall",), choice=("playing_cards", "card_orbit"), team=("clone_trio",))
TYPE = {"giant_word", "ring_text", "script_accent", "floor_text", "arc_text", "type_stack", "depth_words", "kinetic_words", "extruded_word", "side_text", "tape_label", "ribbon_text",
        "neon_word", "selection_box", "callout", "typewriter", "tiny_speaker_big_word", "echo_stack", "strike_replace", "font_wave", "font_letters", "type_spread", "scramble_swap", "text_roll",
        "pixel_block_text", "metal_text", "outline_fill", "outline_echo", "liquid_stretch"}  # moving type; the others move the speaker, the room or a drawn world


PLAYFUL = {"doodle_boil"}  # hand-drawn sparks and squiggles: the owner wants them only when the talk itself is fun
FUN = set("fun funny joke jokes joking lol haha hahaha party masti maza mazaa mazedaar hasi hansi comedy silly prank meme memes yay oops".split())
ABOUT = dict(  # tools that only make sense when the line says so; the others can carry any line
    avatar_timeline=set("year years ago then since journey month months started grew before after saal".split()),
    chart_grow=set("grow grew growth up down more less increase increased rise rising followers sales revenue money percent results badh".split()),
    phone_frame=set("video videos reel reels record recording camera phone shoot filming content clip post".split()),
    chalkboard=set("learn lesson teach fact rule formula called means definition school index class study".split()),
    playing_cards=set("or choose choice choices option options pick chance chances bet deal".split()),
)


HIDES_PHOTO = {"paper_cutout", "tiny_speaker_big_word", "split_screen", "phone_frame", "avatar_timeline", "speaker_card", "green_screen", "cinema_strip", "text_window", "freeze_frame"}  # these draw their own ground over a photo
FALLBACK = dict(  # a photo for an important moment when nothing in the words names a thing
    professional=[("Office meeting", "business people meeting office"), ("Laptop work", "person working on laptop"), ("Desk", "desk with computer")],
    tutorial=[("Desk work", "hands typing on laptop"), ("Workspace", "desk with computer"), ("Laptop work", "person working on laptop")],
    story=[("City street", "city street at night"), ("Road", "empty road sunset"), ("Window", "person looking out window")],
    fun=[("Friends", "friends laughing together"), ("Celebration", "people celebrating"), ("City street", "city street at night")],
)


def photos_wanted(total):
    return 2 if total >= 20 else 1 if total >= 4 else 0


def photos_in(plan_scene):
    return any(plan_scene.get(k) for k in ("backdrop", "broll", "photo", "shots"))


def fits_talk(name, a, b, words):
    needs = ABOUT.get(name)
    said = {norm(words[i].text) for i in range(a, b + 1)}
    return not needs or bool(said & needs) or name == "avatar_timeline" and any(re.fullmatch(r"(19|20)\d\d", t) for t in said)


def playful(cut, words):
    """Is this a light, funny or playful talk? From the director's first read when there is one, else from the words."""
    read = json.dumps(cut.analysis or {}, ensure_ascii=False).lower()
    return any(t in read for t in ("funny", "humor", "humour", "playful", "joke", "comedy", "light-hearted", "lighthearted", "prank", "fun ")) or sum(norm(w.text) in FUN and not (i and norm(words[i - 1].text) in ("not", "no")) for i, w in enumerate(words)) >= 2


KINDS_OF_TALK = ("professional", "tutorial", "story", "fun")
AVOID = dict(  # tools that do not belong in this kind of video, whatever the style
    professional={"doodle_boil", "scribble_circle", "sticker_speaker", "pixel_block_text", "clone_trio", "playing_cards", "phone_comments"},
    tutorial={"doodle_boil", "clone_trio", "playing_cards"},
    story={"doodle_boil", "pixel_block_text", "ui_world", "framework"},
    fun=set(),
)
LIKE = dict(
    professional={"giant_word", "depth_words", "paper_cutout", "headline_wall", "cinema_screen", "spotlight_dim", "split_screen", "framework", "chart_grow", "ui_world", "arc_text", "number_flip"},
    tutorial={"chapter_number", "split_screen", "stack_cards", "phone_steps", "framework", "callout", "selection_box", "number_flip"},
    story={"story_scene", "spotlight_dim", "cinema_screen", "freeze_frame", "side_text", "halftone_speaker", "paper_cutout"},
    fun={"doodle_boil", "sticker_speaker", "kinetic_words", "clone_trio", "playing_cards", "pixel_block_text"},
)
WHERE = dict(
    professional="Keep it sharp and credible: the hook opens with one large word; a number, a claim or a comparison becomes a diagram or a chart; a product, company or place gets its photo behind the speaker; the turn of the argument is the cut-out on a page; the verdict stands large behind the head; the ending is calm.",
    tutorial="Make the steps easy to follow: the hook names what will be learned; each numbered point gets its number; a rule being explained goes on the split panel or a list diagram; a tool or app named gets its photo behind the speaker.",
    story="Let the viewer step into it: the hook is one strong word; each place or moment of the story gets a photo behind the speaker or filling the frame; the low point is the spotlight; the lesson at the end stands large.",
    fun="It may play: hand-drawn sparks, stickers, copies and quick words where the joke or the surprise lands, and photos of what is joked about.",
)


def kind_of(analysis, words):
    """professional, tutorial, story or fun: what the director's first read says, else plain signs in the words."""
    said = str((analysis or {}).get("type") or "").lower()
    named = next((k for k in KINDS_OF_TALK if k in said), None)
    if named:
        return named
    text = [norm(w.text) for w in words]
    if playful(SimpleNamespace(analysis=analysis), words):
        return "fun"
    if sum(t in ("step", "steps", "tip", "tips", "tutorial", "mistake", "mistakes", "number", "how") for t in text) >= 2:
        return "tutorial"
    if sum(t in ("when", "was", "knew", "happened", "story", "remember", "day", "told", "felt") for t in text) >= 4:
        return "story"
    return "professional"


LEAST = 10  # the owner's rule: every video, whatever its style, has at least this many animations or visualisations
UNSEEN = TYPE | {SPEAKER, "blur_text", "fullscreen_text", "outro"}  # scenes that only show words


def shown(scene, cut):
    """Is there an animation or a visualisation in this scene: a diagram, a picture, an icon that moves, a drawn world or a change of the speaker?"""
    return scene.template not in UNSEEN or any(scene.first <= x.word <= scene.last for x in [*cut.graphics, *cut.brolls, *(cut.visuals or [])])


def least(words):
    """How many of them this talk must have: ten, more when it is longer than half a minute, and what fits when it is very short."""
    total = words[-1].end - words[0].start
    return max(LEAST, round(total / 3.2)) if total >= 25 else round(total / 2.8)


def spans(name, a, b, words, kit):
    """The big words an effect would show on this part, or None when it cannot carry it."""
    if not fits_talk(name, a, b, words):
        return None
    keys, m = strong(a, b, words), kit[name]
    if m.get("needs") and set(m["needs"]) & {"quote", "picture", "number"} or name in ("photo_wall", "story_scene", "chapter_number"):
        return None  # these need something the words alone do not give
    if not m["seconds"][0] <= seconds(a, b, words) <= m["seconds"][1]:
        return None
    if not m.get("hero"):
        return [(i, i) for i in sorted(sorted(keys, key=lambda i: -len(norm(words[i].text)))[:1])]
    if not keys:
        return None
    if name == "type_stack":
        count = b - a + 1
        if not 4 <= count <= 9:
            return None
        size = -(-count // 3)
        return [(k, min(k + size - 1, b)) for k in range(a, b + 1, size)]
    if m["hero"] == "all":
        if name in ("orbit", "card_orbit", "playing_cards", "ui_world", "stack_cards", "phone_steps"):  # each word becomes a card or a window: only words that name something
            keys = things(a, b, words)
        keys = [i for k, i in enumerate(keys) if norm(words[i].text) not in {norm(words[j].text) for j in keys[:k]}]
        return [(i, i) for i in keys[:3]] if len(keys) >= 2 else None
    if name in ("arc_text", "ring_text", "ribbon_text", "tape_label"):  # a short phrase, not a lone word
        most = dict(arc_text=18, ring_text=26, ribbon_text=24, tape_label=20)[name]
        runs = [(x, y) for x in range(a, b + 1) for y in range(x, min(b, x + 3) + 1)
                if len(" ".join(clean(words[i]) for i in range(x, y + 1))) <= most and set(range(x, y + 1)) & set(keys) and norm(words[y].text) not in WEAK]
        runs = [r for r in runs if not any(CLAUSE_END.search(words[i].text) for i in range(r[0], r[1]))]
        return [max(runs, key=lambda r: (sum(i in keys for i in range(r[0], r[1] + 1)), min(r[1] - r[0], 2), -r[0]))] if runs else None
    best = max(keys, key=lambda i: (words[i].text[:1].isupper() and i > a, len(norm(words[i].text))))
    if name in ("headline_wall", "extruded_word") and len(norm(words[keys[-1]].text)) >= 5:
        best = keys[-1]  # the word the sentence ends on: the caption before it still reads
    if name == "giant_word" and len(norm(words[best].text)) > 10:
        return None  # a long word behind the head becomes small
    return [(best, best)]


def fill(cut, words, kit, banned=(), fetch=False):
    """The last pass for a style whose reels never rest on plain captions (`fill` in its style sheet: how much each effect is used there).
    Long scenes are cut into beats, diagrams the reels do not have are taken out, and every plain line gets the effect that answers its
    words. Without this the edit depends on how brave the AI feels that day. banned: (first word, template or "diagram") that could not be placed."""
    style = looks.get(cut.look)
    weights = {n: w for n, w in (style.get("fill") or {}).items() if n in kit}
    if not weights:
        return cut
    pace, notes, total = style.get("pace") or {}, [], words[-1].end - words[0].start
    plain = (SPEAKER, "blur_text", "floating_cards")
    brolls = list(cut.brolls)
    kind = kind_of(cut.analysis, words)
    inside = lambda s, x: s.first <= x.word <= s.last
    kinds = set((style.get("prefer") or {}).get("graphics") or graphic.KINDS)
    graphics = list(cut.graphics)  # what the director drew always stays
    most = round(total / 30 * pace.get("graphics_per_30s", 4))
    visuals = [] if style.get("icons") is False else cut.visuals
    # long speaker scenes become beats
    filling = style.get("photo_scene") or ("story_scene" if style.get("photos") == "world" else None)  # the scene that gives a photo the whole frame in this style
    filling = filling if filling in kit else None
    longest, scenes = pace.get("scene_seconds", (1.5, 3.5))[1], []
    queue = [s.model_copy(deep=True) for s in cut.scenes]
    for s in queue:
        if s.template in AVOID[kind] and not s.quote:
            s.template = SPEAKER
    fun = playful(cut, words)
    weights = {n: w for n, w in weights.items() if fun or n not in PLAYFUL}  # AVOID tools come only when nothing else can fill a line
    notes.append(f"this is a {kind} video")
    for s in cut.scenes:
        if s.template in AVOID[kind] and s.template not in PLAYFUL and s.template != SPEAKER:
            notes.append(f"words {s.first}-{s.last}: {s.template} does not belong in a {kind} video")
    for s in queue:
        if s.template in PLAYFUL and not fun:
            s.template = SPEAKER
            notes.append(f"words {s.first}-{s.last}: the doodles were taken off, this talk is not a playful one")
        if s.template == "blur_text" and any(inside(s, g) for g in graphics):
            s.template = SPEAKER  # a diagram on a blurred speaker leaves nothing to look at
        if s.template == "fullscreen_text" and style.get("hero_full") == "big":
            s.emphasis = [e.model_copy(update=dict(style="big")) for e in s.emphasis if set(range(e.first, e.last + 1)) - {i for i in range(e.first, e.last + 1) if norm(words[i].text) in WEAK | DULL}]
    while queue:
        s = queue.pop(0)
        long, held = seconds(s.first, s.last, words), [x for x in [*graphics, *brolls] if inside(s, x)]
        cuts = [i for i in range(s.first, s.last) if seconds(s.first, i, words) >= 1.3 and seconds(i + 1, s.last, words) >= 1.3
                and not any(e.first <= i < e.last for e in s.emphasis)]
        world = filling and scenes and any(inside(s, b) for b in brolls)  # a picture that fills the frame needs its whole line
        long_cutout = s.template == "paper_cutout" and long > longest + .5 and cuts  # a designed scene that overstays: the rest of its line gets another treatment
        if s.template not in plain and not long_cutout or s.quote or long <= longest or not cuts or world:
            scenes.append(s)
            continue
        def good(i):
            pause = words[i + 1].start - words[i].end
            return (2 * bool(SENTENCE_END.search(words[i].text)) + bool(CLAUSE_END.search(words[i].text)) + min(1, pause * 3) - .8 * (norm(words[i].text) in WEAK)
                    - abs(seconds(s.first, i, words) - long / 2) / long * 2)
        i = max(cuts, key=good)
        queue[:0] = [s.model_copy(update=dict(last=i, emphasis=[e for e in s.emphasis if e.last <= i])),
                     s.model_copy(update=dict(first=i + 1, template=SPEAKER if long_cutout else s.template, emphasis=[e for e in s.emphasis if e.first > i]))]
        if held:
            notes.append(f"words {s.first}-{s.last}: cut into two beats")
    used = {}
    for s in scenes:
        used[s.template] = used.get(s.template, 0) + 1
    full = lambda k: 0 <= k < len(scenes) and kit[scenes[k].template]["fullscreen"]
    dark = lambda: sum(seconds(s.first, s.last, words) for s in scenes if kit[s.template]["fullscreen"])
    cards = [g for g in graphics if g.kind == "source" and "source" not in kinds]
    if cards:  # 'Aiden, agentic' on a card with a play button: the owner wants a picture there
        graphics = [g for g in graphics if g not in cards]
        said = {norm(w.text) for w in words}
        subject, query = ("Artificial intelligence", "robot hand artificial intelligence") if said & {"ai", "agent", "agents", "agentic", "automation"} else ("Product idea", "person working laptop night")
        for g in cards:
            k = next((k for k, x in enumerate(scenes) if x.first <= g.word <= x.last), None)
            if k and scenes[k].template in plain and not any(inside(scenes[k], x) for x in brolls) and broll.find(subject, fetch, query, "photo")[0]:
                brolls = sorted([*brolls, Broll(word=scenes[k].first, subject=subject, query=query, kind="photo")], key=lambda x: x.word)
                notes.append(f"words {scenes[k].first}-{scenes[k].last}: a picture of {subject} instead of a text card")
    # the owner's rule: EVERY edit has one or two real photos, at the moments that matter, a name spoken there or not
    wanted = photos_wanted(total)
    if len(brolls) < wanted:
        said = [(int(m["word"]), str(m["search"]).strip().capitalize(), str(m["search"]).strip()) for m in ((cut.analysis or {}).get("key_moments") or [])
                if isinstance(m, dict) and m.get("as") == "broll" and str(m.get("search") or "").strip() and str(m.get("word", "")).isdigit() and int(m["word"]) < len(words)]
        said += [(i, *PHOTOS[norm(w.text)]) for i, w in enumerate(words) if norm(w.text) in PHOTOS]
        for need_long, loose in ((1.8, False), (1.2, True), (.6, True)):  # first only the clear places, then anywhere a photo can stand
            # the moments with most to say, for a photo nothing in the words asks for by name
            open_ = sorted((x for x in scenes[0 if loose and need_long < 1 else 1:]), key=lambda x: (-len(strong(x.first, x.last, words)), x.first))
            ideas = said + [(x.first, *FALLBACK[kind][n % len(FALLBACK[kind])]) for n, x in enumerate(open_[:2 * len(FALLBACK[kind])])]
            for i, label, query in ideas:
                if len(brolls) >= wanted:
                    break
                k = next((k for k, x in enumerate(scenes) if x.first <= i <= x.last), None)
                if k is None:
                    continue
                s = scenes[k]
                if (s.quote or (s.first, "photo") in banned or s.template in kit and (kit[s.template]["fullscreen"] or kit[s.template].get("alone")) or s.template in HIDES_PHOTO
                        or seconds(s.first, s.last, words) < need_long or any(inside(s, x) for x in brolls) or any(norm(label) == norm(x.subject) for x in brolls)):
                    continue
                if not loose and (not k or s.template not in plain and s.template not in TYPE or any(inside(s, x) for x in graphics)
                                  or any(inside(scenes[j], x) for j in (k - 1, k + 1) if 0 <= j < len(scenes) for x in brolls)):
                    continue
                if not broll.find(label, fetch, query, "photo")[0]:
                    continue  # only a photo that really exists
                brolls.append(Broll(word=i, subject=label, query=query, kind="photo"))
                notes.append(f"words {s.first}-{s.last}: a photo of {label}, every video has one or two")
        brolls.sort(key=lambda x: x.word)
    if filling:  # these reels give a picture the whole frame; a small photo card beside the speaker is not theirs
        for k, s in enumerate(scenes):
            long = seconds(s.first, s.last, words)
            if (k and s.template in plain and not s.quote and any(inside(s, b) for b in brolls) and not any(inside(s, g) for g in graphics) and not full(k - 1) and not full(k + 1)
                    and kit[filling]["seconds"][0] <= long <= kit[filling]["seconds"][1] and used.get(filling, 0) < 3 and dark() + long <= pace.get("hidden", .46) * total):
                s.template = filling
                used[filling] = used.get(filling, 0) + 1
                notes.append(f"words {s.first}-{s.last}: its picture fills the frame")
    drawn = {}
    for g in graphics:
        drawn[g.kind] = drawn.get(g.kind, 0) + 1
    for k, s in enumerate(scenes):  # motion graphics up to the pace of the style, spread over the talk
        if len(graphics) >= most:
            break
        if (not k or s.template not in plain or s.quote or seconds(s.first, s.last, words) < 1.9 or (s.first, "diagram") in banned or any(inside(s, x) for x in [*graphics, *brolls])
                or any(inside(scenes[j], g) for j in (k - 1, k + 1) if 0 <= j < len(scenes) for g in graphics)):
            continue
        g = diagram(s.first, s.last, words, kinds, drawn, "")
        if g:
            s.template = SPEAKER
            graphics.append(g)
            drawn[g.kind] = drawn.get(g.kind, 0) + 1
            notes.append(f"words {s.first}-{s.last}: a plain line got a {g.kind} graphic")
    graphics.sort(key=lambda g: g.word)
    strongest = max(weights.values())
    again = style.get("again") or ()
    limit = lambda n: (again.get(n, 1) if isinstance(again, dict) else 4 if n in again else 1)
    for k, s in enumerate(scenes):
        if s.template not in plain or s.quote or any(inside(s, x) for x in [*graphics, *brolls]):
            continue
        said = {norm(words[i].text) for i in range(s.first, s.last + 1)}
        fits = {n for sign, texts in SIGNS.items() if said & set(texts) for n in ANSWERS[sign]}
        near = {scenes[j].template for j in (k - 1, k + 1) if 0 <= j < len(scenes)}
        best = None
        typed, moved = sum(v for n, v in used.items() if n in TYPE), sum(v for n, v in used.items() if n in weights and n not in TYPE)
        for n, w in weights.items():
            m = kit[n]
            if n in TYPE and (typed >= max(3, round(total / 7)) or near & TYPE):
                continue  # moving type is one tool of many, and never two in a row
            if (s.first, n) in banned or n in near or used.get(n, 0) >= limit(n) or m["fullscreen"] and (not k or full(k - 1) or full(k + 1) or dark() + seconds(s.first, s.last, words) > pace.get("hidden", .46) * total):
                continue
            got = spans(n, s.first, s.last, words, kit)
            if got is None:
                continue
            score = w / strongest + 1.2 * (n in fits) - .45 * used.get(n, 0) + .5 * (n in LIKE[kind]) - 3 * (n in AVOID[kind]) + 2 * (k == 0 and n == style.get("hook")) + (.7 if n not in TYPE and typed > moved else 0) + .2 * (not used.get(n))
            if best is None or score > best[0]:
                best = score, n, got
        if best:
            _, n, got = best
            s.template, s.emphasis = n, [Emphasis(first=x, last=y, style="big" if "big" in kit[n]["styles"] else kit[n]["styles"][0]) for x, y in got]
            used[n] = used.get(n, 0) + 1
            notes.append(f"words {s.first}-{s.last}: a plain line became {n}")
    # the owner's floor of animations and visualisations: scenes that only show words give way until it is reached
    now = lambda: SceneCut.model_construct(graphics=graphics, brolls=brolls, visuals=visuals)
    for ease in (0, 1, 2):
        while ease and sum(shown(x, now()) for x in scenes) + sum(not shown(x, now()) and not x.quote for x in scenes[1:]) < least(words) + ease - 1:
            best = None  # too few scenes for that many: the longest one is cut in two, and the part without its picture or diagram gets something of its own
            for k, s in enumerate(scenes):
                if s.quote or kit[s.template]["fullscreen"] or s.template not in plain + ("paper_cutout",) and not (not k and s.template == style.get("hook")):  # a long hook gives its second half away
                    continue
                held = [x.word for x in [*graphics, *brolls, *(visuals or [])] if inside(s, x)]
                for i in range(s.first, s.last):
                    one, two = seconds(s.first, i, words), seconds(i + 1, s.last, words)
                    if min(one, two) < 1.2 or any(e.first <= i < e.last for e in s.emphasis) or any((one if w <= i else two) < 1.6 for w in held) or held and min(held) <= i < max(held):
                        continue
                    score = one + two - abs(one - two) * .5 - .8 * (norm(words[i].text) in WEAK) + bool(CLAUSE_END.search(words[i].text) or SENTENCE_END.search(words[i].text))
                    if best is None or score > best[0]:
                        best = score, k, i
            if best is None:
                break
            _, k, i = best
            s = scenes[k]
            two = s.model_copy(update=dict(first=i + 1, template=SPEAKER, emphasis=[e for e in s.emphasis if e.first > i]))
            scenes[k:k + 1] = [s.model_copy(update=dict(last=i, emphasis=[e for e in s.emphasis if e.last <= i])), two]
            notes.append(f"words {s.first}-{s.last}: cut into two beats, for the least number of animations")
        for k in sorted(range(1, len(scenes)), key=lambda k: (scenes[k].template not in plain, scenes[k].template != "fullscreen_text", -seconds(scenes[k].first, scenes[k].last, words))):
            s, long = scenes[k], seconds(scenes[k].first, scenes[k].last, words)
            if sum(shown(x, now()) for x in scenes) >= least(words):
                break
            if s.quote or shown(s, now()):
                continue
            near = {scenes[j].template for j in (k - 1, k + 1) if 0 <= j < len(scenes)}
            options = []
            for n, w in weights.items():
                m = kit[n]
                if (s.first, n) in banned or n in TYPE or n in near or used.get(n, 0) >= limit(n) + ease or m["fullscreen"] and (full(k - 1) and full(k + 1) or ease < 2 and (full(k - 1) or full(k + 1)) or dark() + long > (.5 + .06 * ease) * total):
                    continue
                got = spans(n, s.first, s.last, words, kit)
                if got is not None:
                    options.append((w / strongest - .6 * used.get(n, 0) + .5 * (n in LIKE[kind]) - 3 * (n in AVOID[kind]), n, got))
            g = diagram(s.first, s.last, words, kinds, drawn, "") if long >= 1.7 and (s.first, "diagram") not in banned else None
            if g and (not options or len(graphics) < most):
                s.template = SPEAKER
                graphics = sorted([*graphics, g], key=lambda g: g.word)
                drawn[g.kind] = drawn.get(g.kind, 0) + 1
                notes.append(f"words {s.first}-{s.last}: a {g.kind} graphic, for the least number of animations")
            elif options:
                _, n, got = max(options)
                used[s.template] = used.get(s.template, 0) - 1
                s.template, s.emphasis = n, [Emphasis(first=x, last=y, style="big" if "big" in kit[n]["styles"] else kit[n]["styles"][0]) for x, y in got]
                used[n] = used.get(n, 0) + 1
                notes.append(f"words {s.first}-{s.last}: became {n}, for the least number of animations")
    count = sum(shown(x, now()) for x in scenes)
    notes.append(f"animations and visualisations: {count} (at least {least(words)} wanted)")
    zooms = [z for z in cut.zooms if any(inside(s, z) and not kit[s.template]["fullscreen"] for s in scenes)]
    return cut.model_copy(update=dict(scenes=scenes, graphics=graphics, brolls=brolls, visuals=visuals, zooms=zooms, warnings=cut.warnings + notes))


def reason(error):
    """The provider's own words for why it refused, without links or keys, short enough to show."""
    text = re.split(r"\s*Manage it|\s*https?://", str(error))[0]
    return re.sub(r"sk-[A-Za-z0-9_-]{8,}", "sk-***", " ".join(text.split()))[:200]
