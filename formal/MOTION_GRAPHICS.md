# Scene mode: motion graphics upgrade

Made from five reference edits (yellow accent, paper scenes, poster words behind the speaker, black-and-white snaps).

## New scene templates (scene_kit/templates)

| Template | What it does | Needs a cutout |
|---|---|---|
| giant_word | One poster word behind the speaker, picture snaps to black and white, outline flash | yes |
| chapter_number | Giant 01 / 02 / 3 behind the head on "first", "reason two", "3 reasons", "pehli baat" | yes |
| kinetic_words | Tall words jump in around the head one after another (why / how / what) with ghost trails | no (goes behind the speaker when there is one) |
| paper_cutout | Speaker cut out on paper with an accent glow, moved left, words beside the face with a highlighter | yes |
| floating_cards | Accent app cards pop up around the head on each emphasised word | no |
| phone_steps | Paper scene: an outlined phone fills up part by part on each emphasised word | no |
| stack_cards | Paper scene: numbered cards land one under the other, one per listed item | no |

Also: an opening shutter of accent bars, four ways for hero words to arrive (blur, rise, slam, letters) that take turns,
three covers to a full-screen scene (circle, wipe, bars) and three reveals back to the speaker (slide_up, iris, shutter).

## See it without rendering

    python tools/preview_scenes.py --demo
    python -m http.server --directory output/preview/project_scenes_both 8765

Open http://localhost:8765 . A drawn stand-in takes the speaker's place. `--scenes output/<run>/scenes.json` previews a real cut.

## Cutout (graphics behind the speaker)

Scene mode uses the first model that is installed, in the order of `scene_order` in config/segment.json: modnet, mediapipe, birefnet.
Without any of them the three "needs a cutout" templates are not offered and everything else still works.

    python fetch_model.py modnet
    python run.py --mode scenes --video samples/my.mp4 --mask-model birefnet     # cleanest edge, much slower

Two transparent layers are rendered when a scene needs it: graphics_scenes.webm (front) and graphics_scenes_back.webm (under the speaker).

## Poster font

`display` in scene_kit/brand.json is the font of the poster words. It is Inter Tight squeezed to half width (`squeeze: 0.5`).
For the real look put a condensed font such as Anton in assets/fonts and set `"display": "Anton-Regular.ttf", "squeeze": 1`.

## Without AI

`--no-ai` no longer rotates templates: it reads the words (numbered points, question words, commands, lists, screen words).
With an AI key, scene_kit/guide.md tells the director when to use each template.
