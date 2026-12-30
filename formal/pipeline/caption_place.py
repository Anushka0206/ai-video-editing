"""Where a reel caption goes. The director chooses its size by how much the words matter; the spot follows from the free space:
BIG: above the head, else behind the head (only while the letters stay almost fully visible), else the picture is moved down to make
room, else made medium and put on the chest.   MEDIUM and normal: the chest, else low, else above the head."""
TOP = 440          # under the handle and the registration box
BIG_NEEDS, CHEST_NEEDS, LOW_NEEDS = 170, 220, 150
HIDDEN = .35       # the most of a word the head may cover when it stands behind
HAIR = 40         # hair and glasses stand above the face box: that much more room
MOST_DROP = 220    # pixels the picture may be moved down: more would cut off too much of the speaker


def spot(size, face_top, face_bottom, bottom, face_wide=300, can_cut=False):
    """(size, [top, end of the strip], how, drop). how: "" in front, "behind" the speaker, "room" with the picture moved down by drop."""
    above = [TOP, round(face_top - 30)]
    room = above[1] - above[0]
    if size == "big":
        if room >= BIG_NEEDS:
            return "big", above, "", 0
        strip = [TOP, TOP + BIG_NEEDS]
        head_top = face_top - .25 * (face_bottom - face_top)
        covered = max(0, strip[1] - head_top) / BIG_NEEDS * min(1, face_wide * 1.4 / 900)
        if can_cut and covered <= HIDDEN:
            return "big", strip, "behind", 0
        drop = round(BIG_NEEDS - room + HAIR)
        if 0 < drop <= MOST_DROP:
            return "big", strip, "room", drop
        size = "mid"
    if bottom - face_bottom - 20 >= CHEST_NEEDS:
        return size, [round(face_bottom + 20), round(min(bottom, face_bottom + 320))], "", 0
    if bottom - LOW_NEEDS >= face_bottom + 10:
        return size, [bottom - 200, bottom], "", 0
    if room >= BIG_NEEDS:
        return size, above, "", 0
    return size, [bottom - 200, bottom], "", 0


def drop_keys(moves, ramp=.5):
    """Camera keys [time, pixels] for [(start, end, pixels)]: eased down, held, eased back. Moves that nearly touch become one."""
    merged = []
    for a, b, d in sorted(moves):
        if merged and a - merged[-1][1] < 2 * ramp:
            merged[-1][1], merged[-1][2] = max(merged[-1][1], b), max(merged[-1][2], d)
        else:
            merged.append([a, b, d])
    keys = [[0, 0]]
    for a, b, d in merged:
        keys += [[round(max(keys[-1][0], a - ramp), 3), 0], [round(max(keys[-1][0], a), 3), d], [round(b, 3), d], [round(b + ramp, 3), 0]]
    return keys


MARGIN, NARROW = 70, 360  # pixels kept from the edge of the frame; the thinnest column words can still be read in


def beside(face, bottom, words, taken=()):
    """([left, right], [top, end]) of the empty space next to a speaker who stands to one side, or None. face is [x0, y0, x1, y1],
    words are the words of the caption (shown one to a line), taken are the boxes of cards that are up at the same time."""
    x0, y0, x1, y1 = face
    hair = .2 * (x1 - x0)
    left, right = [MARGIN, round(x0 - hair)], [round(x1 + hair), 1080 - MARGIN]
    side = max(left, right, key=lambda c: c[1] - c[0])
    wide = side[1] - side[0]
    band = [round(max(TOP, y0 - 60)), round(min(bottom, y1 + 80))]
    if wide < NARROW or not words or len(words) > 5 or max(map(len, words)) * .62 * 56 > wide or len(words) * 80 > band[1] - band[0]:
        return None
    if any(a < side[1] and c > side[0] and b < band[1] and d > band[0] for a, b, c, d in taken):
        return None
    return side, band


DESIGNED, UPPER = ("rise", "split", "stack"), ("echo", "rise", "split")


def dress(groups, faces_at, can_cut):
    """Every caption of a reel is designed lettering, and one that stands in the upper part goes behind the speaker: the cutout is
    drawn over it, so it never lies on their head or body. faces_at(group) is the face box while it is up, or None."""
    last, stamps = None, 0
    for g in groups:
        r = faces_at(g)
        up = bool(r) and not g.get("column") and g["band"][1] <= r[1]
        if g.get("show") in ("words", "type"):  # plain running text: a designed one instead, never the same twice in a row
            row = UPPER if up else DESIGNED
            g["show"] = next(row[(k + stamps) % len(row)] for k in range(len(row)) if row[(k + stamps) % len(row)] != last)
            stamps += 1
        last = g.get("show")
        if up and can_cut:  # reach into the head a little, so the words are plainly behind it
            g["behind"] = True
            g["band"] = [g["band"][0], round(r[1] + .12 * (r[3] - r[1]))]
    return groups
