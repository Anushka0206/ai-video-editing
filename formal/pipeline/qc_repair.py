"""When the final check finds something on the face or past the margin, only those moments are made plain and rendered once more, from the
same plan: no new AI call. The words said there are all still shown, small and low."""
import re

FIXABLE = re.compile(r"scene (\d+) at .*(on the face|side margin)")


def windows(failures, plan):
    """[(start, end)] of the scenes to make plain; empty when any failure is of a kind this cannot mend."""
    found = [FIXABLE.search(f) for f in failures]
    if not failures or not all(found):
        return []
    return [(plan["scenes"][int(m.group(1)) - 1]["start"], plan["scenes"][int(m.group(1)) - 1]["end"]) for m in found]


def _meets(start, end, spans):
    return any(min(end, b) - max(start, a) > .05 for a, b in spans)


def plain_cut(cut, words, spans, speaker):
    """The same cut with those scenes showing the speaker and no large design."""
    scenes = [s.model_copy(update=dict(template=speaker, quote=None)) if _meets(words[s.first].start, words[s.last].end, spans) else s for s in cut.scenes]
    return cut.model_copy(update=dict(scenes=scenes))


def quieten(plan, spans, bottom):
    """In those moments: captions small and low, and no cards, labels or icons."""
    for name in ("props", "tags"):
        plan[name] = [p for p in plan.get(name) or [] if p.get("kind") in ("shade", "inset") or not _meets(p["at"], p["out"], spans)]
    for s in plan["scenes"]:
        if not _meets(s["start"], s["end"], spans):
            continue
        s.pop("chips", None)
        for g in s.get("groups", []):
            g.pop("icon", None)
            g.pop("behind", None)
            g.pop("column", None)
            g.pop("hidden", None)  # its card is gone, so the caption says it again
            if "reel" in g:
                g.update(reel="small", show="words", band=[bottom - 180, bottom])
    return plan
