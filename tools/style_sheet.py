"""Writes REFERENCE_STYLES.md from the style files and the study of the reference reels. Run: python tools/style_sheet.py"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
F = ROOT / "scene_kit" / "styles"
G = json.loads((ROOT / "scene_kit" / "reference" / "style_groups.json").read_text(encoding="utf-8"))
CAP = {"plain": "small, in the accent colour, low on the chest", "twoweight": "small white lead-in, key phrase large in the accent colour", "boxwhite": "small white pills with black text",
       "serif": "white, with slanted serif for the soft words", "creator": "small white words on a soft dark pill, the key word big in the accent colour", "cool": "small white words, the phrase that matters in slanted blue serif with a soft glow", "tall": "tall condensed capitals", None: "clean white, key word in slanted serif of the accent colour"}
styles = [json.loads(p.read_text(encoding="utf-8")) for p in sorted(F.glob("*.json"))]
out = ["# Reference styles", "",
       "Made by `python tools/style_sheet.py` from `scene_kit/styles/*.json` and `scene_kit/reference/style_groups.json`. Do not edit by hand.", "",
       "## How the styles were found", "",
       f"All {sum(len(g['videos']) for g in G['groups'].values())} reference reels were looked at frame by frame and measured. Each reel was described on 10 points: "
       + ", ".join(G["attributes"]) + ". Reels that are the same on more than half of the points form one group, and each group became one editing style.", "",
       "| Style | Reels | How alike | Cuts in 10 s | Reels in the group |", "|---|---|---|---|---|"]
for d in styles:
    g = G["groups"][d["name"]]
    out.append(f"| {d['title']}{' (loose)' if d.get('loose') else ''} | {len(g['videos'])} | {g['mean_match']:.0%} | {g['cuts_per_10s']} | {' '.join(v['video'] for v in g['videos'])} |")
one = G["groups"].get("one_off")
if one and len(styles) > 1:
    out += ["", f"**In no group:** {' '.join(v['video'] for v in one['videos'])}. These match no other reel on more than half of the points, so no style was built from them.", ""]
out += ["A = the first zip (18 reels), B = the second zip (29 reels), numbered in file order. Pictures of every group are in `reference_styles/`.", "",
        "## What every style has in common", "",
        "- Every style has both effects and motion graphics.",
        "- Effects are not counted. An effect is used wherever a line of the talk matches its 'when', and nowhere else.",
        "- No frame, border or recording marks over the whole video.",
        "- A steady picture: small slow zooms, at most one every 6 seconds.",
        "- A transition at every change of scene, taken in turn from the style's own list.",
        "- Tools that appear in no reference reel (magazine cover, chalkboard, clipboard, sofa wall, walls of repeated type and others) are in no style.", ""]
for d in styles:
    g, pace, b = G["groups"][d["name"]], d["pace"], d.get("brand", {})
    out += [f"## {d['title']} (`{d['name']}`)", "",
            f"**Learned from:** {' '.join(d['learned_from']['videos'])} ({g['mean_match']:.0%} alike)"
            + (". The owner chose these reels as one style; among themselves they are about half alike." if d.get("loose") else "")
            + (f" Also: {d['learned_from']['also']}." if d["learned_from"].get("also") else ""), "",
            f"**Use for:** {d['use_for']}", "",
            f"**Look:** {d['look']}", "",
            f"- **Colours:** {', '.join(d['themes'])}",
            f"- **Captions:** {CAP.get(b.get('cap'), b.get('cap'))}",
            f"- **Rhythm:** scenes of {pace['scene_seconds'][0]} to {pace['scene_seconds'][1]} seconds; about {pace['designed_per_30s']} designed scenes and {pace['graphics_per_30s']} diagrams or icons in 30 seconds"
            + (f", {pace['photos_per_30s']} photo cards" if pace.get("photos_per_30s") else "") + f"; the speaker is hidden for at most {pace['hidden']:.0%} of the talk",
            f"- **Transitions:** {', '.join(d['swap'])} (speaker to speaker); {', '.join(d['cover'])} (into a full screen); {', '.join(d['reveal'])} (back to the speaker)",
            f"- **Zooms:** {d['zooms']}; **sounds:** {d['sfx']}",
            "", "### Effects", "", "No fixed number. Each one comes where the talk matches, at most once in a video.", "",
            "| Effect | When this style uses it |", "|---|---|"]
    out += [f"| `{n}` | {d['when'][n]} |" for n in d["only"]]
    out += ["", "### Motion graphics", "", f"About {pace['graphics_per_30s']} in 30 seconds, each on the word it explains: " + ", ".join(d["prefer"]["graphics"]) + ", and animated icons"
            + (", and photo cards of the things that are named" if pace.get("photos_per_30s") else "") + ".", "",
            f"**Always available:** plain speaker scene with captions, a full-screen line, a blurred question, a picture scene, small cards.", "",
            f"**Never:** {'; '.join(d['never'])}.", "", f"**Direction to the AI:** {d['direction']}", ""]
for review in sorted((ROOT / "scene_kit" / "reference").glob("tool_review*.json")):
    r = json.loads(review.read_text(encoding="utf-8"))
    out += [f"## Every tool, reviewed for `{r['style']}`", "", "| Tool | In the style | Seen in | Why |", "|---|---|---|---|"]
    out += [f"| `{n}` | yes | {v['seen_in']} | {v['when']} |" for n, v in r["used"].items()]
    out += [f"| `{n}` | always | all | {v} |" for n, v in r["always"].items()]
    out += [f"| diagram `{n}` | yes | | {v} |" for n, v in (r.get("diagrams") or {}).items()]
    out += [f"| `{n}` | no | | {v} |" for n, v in r["left_out"].items()]
    out += [""]
(ROOT / "REFERENCE_STYLES.md").write_text("\n".join(out), encoding="utf-8")
print(len(styles), "styles written to REFERENCE_STYLES.md")
