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
    profile="a social profile card: title is the account or person, value the follower count as spoken ('200', '10K'), items up to two other figures ('26 posts', '32 following'). Use when followers, subscribers, an account or a page growing is said",
    alerts="2 to 4 phone notifications dropping in one by one: title is the app or sender ('Stripe', 'Instagram'), items the short messages ('You received $2,000'). Use for payments, orders, messages or enquiries that keep coming in",
    tiers="a ranking board: 2 to 4 rows marked S, A, B, C from best to worst (items are what stands in each row, best first), highlight the index of the row the speaker means. Use when things are ranked or graded",
    price="a price card: value is the price as spoken ('₹0', '$49'), title what it is for, items[0] an old price that gets struck out (optional), bad true when it is money lost. Use for a cost, a saving or a loss",
    tags="3 to 6 short tags popping in as rounded pills (items, 1 to 3 words each), highlight the index of the one that matters most. Use for a list of qualities, topics or services named quickly",
    timer="a round stopwatch that runs to `value` seconds ('8', '30', '90') with title as a short label. Use when seconds, minutes or a deadline are said",
    calendar="a month page where `value` days get circled one by one (1 to 31), title a short label ('2 weeks'). Use for days, weeks, a streak or a waiting time",
    slider="a slider that moves from the left label to the right label (items: the two ends, e.g. 'Beginner', 'Pro'), value 0 to 100 where it stops. Use for a level, a change from one state to another",
    chat="a short message thread: items are 2 to 4 messages, alternating other person / speaker, title the other person's name. Use when the speaker tells what someone wrote or asked and what they answered",
    call="an incoming phone call from `title` ('Client', 'Mom') with accept and decline buttons. Use when someone calls or a call is mentioned",
    people="a row of people icons where `value` out of ten are highlighted ('3'), title a short label. Use for 'one in ten', 'most people', a share of an audience",
    nodes="a network: title is the centre, items 3 or 4 things connected to it by lines that grow out. Use for connections, an audience, parts that belong to one thing",
    hexes="2 or 3 hexagon badges, each with a short label on a thin line (items). Use for three risks, three benefits, three losses named one after another",
    steps="one numbered step of a tutorial: value is the step number ('1'), title the step's name, items 2 to 4 short bullet points that tick in. Use when the speaker says 'step one', 'number two'",
    prompt="a chat input bar in which a command types itself (title is the text typed, e.g. 'Edit my reel'), with a send button. Use for AI tools, prompts, commands, asking an assistant",
    swatches="2 to 4 colour chips with their names (items are colour names: black, white, red, blue, gold ...). Use when colours or a palette are talked about",
    voice="a glowing orb over a moving sound wave, with title as a short label ('Instant replies'). Use for AI voice, an assistant speaking, sound or listening",
    fan="3 or 4 cards fanned out like a hand of cards, each with a short label (items). Use for a portfolio, several options, a set of offers",
    source="a reference card for a video or article: title is its name, value the place it is on ('YouTube', 'Forbes'). Use when the speaker points to a full tutorial, a link or where something was said",
    book="a book standing upright: title is the book's name, items[0] the author. Use when a book is named",
    post="a social post card, slightly tilted: title is who posted it, items[0] the short text of the post, value the likes or views as spoken ('900 views'). Use when a post, tweet or caption is quoted",
    dashboard="2 or 3 small result cards side by side, each a figure with a label (items like '67% reach', '22s watch time'). Use for results, a case study, before and after in numbers",
    done="a round tick that draws itself, with a short label under it (title: 'Problem solved'). Use when something gets solved, finished, fixed or approved",
    marker="a sentence in large letters where a marker stroke runs behind its key words (title is the sentence, items[0] the words of it to mark). Use for the one line the viewer must remember",
    compare="two cards side by side, the old way fading back and the new way lit (items: the weak one, then the strong one; title optional names the strong side, e.g. 'Aiden'). Use for before and after, others and us",
    funnel="3 or 4 bands narrowing from top to bottom, each with a short label (items, widest first). Use for a funnel, many becoming few, leads becoming customers",
    stars="five stars that fill up to `value` (1 to 5), title a short label. Use for a rating, a review, how good something is",
    equation="two things that add up to a third (items: first, second, result). Use when the speaker says that A and B together give C",
    stamp="a statement card that gets stamped: title is the statement, bad true stamps it MYTH, else FACT. Use when a belief is called wrong or true",
    lower="a name card: title is the person's or product's name ('Aiden'), items[0] a few words on what it is ('AI agent'). Use when someone or something is introduced by name",
    button="a call-to-action button that a cursor clicks (title is the button's text: 'Book a call', 'Comment EDIT'). Use when the speaker tells the viewer to click, comment, follow or sign up",
    folders="2 or 3 folders stacked at an angle, each with a label on its tab (items). Use for projects, files, clients' work, things kept in order",
    frames="three moments of this video shown as upright video cards, each with a small label under it (items: 3 labels, e.g. views or titles). Use when the speaker talks about their videos, posts, content or examples of their work",
    logos="2 to 6 brand logos on white tiles (items are the brand names; a logo is shown only when its picture is found). Use when the speaker names brands or clients",
    faces="3 or 4 portraits in a row, black and white, with one in colour (items are the people's names or picture names, highlight the index of the one that stands out). Use for 'one in many', competitors, a team, standing out",
    thumbs="3 video thumbnails fanned out with a play mark (items are what each picture shows). Use when videos, thumbnails or content examples are talked about",
    photo_steps="2 to 4 steps, each a small photo with its label, numbered (items are the step names; the photo is searched by that name). Use for a process told in steps that can be seen",
    stepper="a row of numbered dots joined by a line, like a progress tracker: value is the point the speaker is on now ('1', '2'; '0' when the points are only announced, e.g. 'these three mistakes'), items[0] how many points there are in all ('3'), title a 2 to 4 word name of this point (optional). Use every time a numbered point starts ('number one', 'second', 'step 3') and when the count is announced",
    ring="a ring that fills to a percentage: value is the percent as spoken ('64%'), title a short label. Use for one percentage",
)
MOST, GAP = 8, 1.2
MANY = dict(stepper=8)  # kinds that come back all through a video (a tracker shows every point): how often at most
PICTURES = dict(logos=("name", 2), faces=("name", 3), thumbs=("photo", 2), photo_steps=("photo", 2))  # kinds whose items are pictures: how they are searched, how many are needed


def number(value):
    """The first number in a value as spoken ('64%', '10K'); 0 when there is none."""
    import re
    m = re.search(r"\d+(?:\.\d+)?", str(value or "").replace(",", ""))
    return float(m.group()) if m else 0.0


def choose(wanted, words):
    """Valid, spaced apart, never the same kind twice in a row and at most twice in a video. wanted: dicts."""
    out, used, last_t, last_kind = [], {}, -GAP, ""
    for g in sorted(wanted, key=lambda g: g["word"]):
        kind, i = g.get("kind"), g["word"]
        items = [" ".join(str(x).split())[:34] for x in g.get("items") or [] if str(x).strip()][:6 if g.get("kind") in ("tags", "logos") else 4]
        need = dict(flow=2, bars=2, checklist=2, versus=2, compare=2, funnel=3, equation=3, cards=1, alerts=2, tiers=2, tags=3, slider=2, chat=2, nodes=3, hexes=2, steps=2, swatches=2, fan=3, post=1, dashboard=2, folders=2, frames=3, logos=2, faces=3, thumbs=2, photo_steps=2).get(kind, 0)
        if kind not in KINDS or not 0 <= i < len(words) or words[i].start - last_t < GAP or (kind == last_kind and kind not in MANY) or used.get(kind, 0) >= MANY.get(kind, 2):
            continue
        if kind == "price" and not number(g.get("value")) and "0" not in str(g.get("value")):
            continue
        if kind in ("timer", "calendar", "people") and not 1 <= number(g.get("value")) <= dict(timer=999, calendar=31, people=10)[kind] or kind == "call" and not str(g.get("title") or "").strip():
            continue
        if kind in ("nodes", "steps", "prompt", "source", "book", "post", "button", "lower", "done", "marker", "stamp") and not str(g.get("title") or "").strip() or kind == "steps" and not 1 <= number(g.get("value")) <= 20:
            continue
        if kind == "stepper" and not (2 <= (number((g.get("items") or ["3"])[0]) or 3) <= 6 and 0 <= number(g.get("value")) <= (number((g.get("items") or ["3"])[0]) or 3)):
            continue
        if kind == "ring" and not 1 <= number(g.get("value")) <= 100 or kind == "profile" and not (number(g.get("value")) > 0 and str(g.get("title") or "").strip()):
            continue
        if kind == "stars" and not 1 <= number(g.get("value")) <= 5:
            continue
        if kind == "marker" and not (items and items[0].lower() in " ".join(str(g.get("title") or "").split())[:44].lower()):
            continue
        if len(items) < need or (kind in ("stat", "dots", "progress") and not str(g.get("value") or "").strip()) or (kind == "search" and not str(g.get("title") or "").strip()) or (kind == "stat" and str(g.get("value")).strip() in ("0", "1")):
            continue
        out.append({**g, "items": items, "title": " ".join(str(g.get("title") or "").split())[:44], "value": str(g.get("value") or "").strip()[:8]})
        used[kind] = used.get(kind, 0) + 1
        last_t, last_kind = words[i].start, kind
    kept, rest = [], 0
    for g in out:  # the trackers do not use up the places of the other diagrams
        if g["kind"] in MANY or rest < MOST:
            kept.append(g)
            rest += g["kind"] not in MANY
    return kept


def place(head, H, least=320):
    """Above the hair when there is room (at least `least` pixels), else under the chin (then the captions move below). None when neither fits."""
    hh = head["chin"] - head["top"]
    hair = head["top"] - .4 * hh
    if hair - 130 >= least:
        return dict(x=80, y=130, w=920, h=round(min(520, hair - 130)), band=None)
    y = round(head["chin"] + 40)
    bottom = min(1440, round(.75 * H))  # the Reels safe line
    y = round(head["chin"] + 30)
    h = min(460, bottom - 224 - y)
    if h < 200:
        return None
    return dict(x=80, y=y, w=920, h=h, band=[y + h + 8, bottom])
