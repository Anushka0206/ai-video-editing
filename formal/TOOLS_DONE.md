# Tools added to this app (24 December 2026)

All of these are in this folder and are offered to the AI director. "Seen" means checked on a rendered sample; the samples are in `output/samples`.

## Scene templates (38 new)

| Group | Tools | Seen |
|---|---|---|
| Words | `arc_text`, `ring_text`, `ribbon_text`, `floor_text`, `side_text`, `tape_label`, `script_accent`, `scribble_circle`, `strike_replace`, `selection_box`, `callout` | yes |
| Big words | `neon_word`, `echo_stack`, `depth_words`, `extruded_word`, `liquid_stretch`, `metal_text`, `outline_echo`, `text_window` | yes |
| Big words | `outline_fill` | yes, but looks thin |
| Speaker | `sticker_speaker`, `clone_trio`, `face_hud`, `spotlight_dim`, `duotone_wash`, `halftone_speaker` | yes |
| Speaker in a shape | `speaker_card`, `phone_frame`, `avatar_timeline`, `split_screen`, `freeze_frame`, `cinema_strip` | yes |
| Full-screen worlds | `chalkboard`, `clipboard_note`, `cinema_screen`, `sky_world`, `playing_cards` | yes |
| Full-screen photo | `story_scene` | not yet |

## Diagram kinds (30 new)

| Group | Kinds | Seen |
|---|---|---|
| Social and apps | `profile`, `alerts`, `chat`, `call`, `post`, `prompt`, `button`, `source` | yes |
| Numbers | `ring`, `timer`, `calendar`, `slider`, `price`, `dashboard`, `people` | yes |
| Lists and structure | `tiers`, `tags`, `steps`, `nodes`, `hexes`, `fan`, `folders`, `swatches` | yes |
| Other | `voice`, `book`, `frames` | yes |
| Made of pictures | `logos`, `faces`, `thumbs`, `photo_steps` | not yet |

## Transitions between speaker scenes (8 new)

`pop`, `pixel`, `strips`, `liquid`, `tear`, `morph`, `peel` are seen. `tilt` is not caught on a frame yet.
The older ones stay: punch, defocus, flash, through, whip, glitch, and the covers and reveals of full-screen scenes.

## Photo cards (B-roll)

Five ways of entering, taking turns: rise with a tilt, fly in from the left, zoom with a white border (the three older ones), gold gallery frame, and depth card (both new). All five are seen.

## Other

| Tool | What it does | Seen |
|---|---|---|
| End card | "Follow for more" pill in the last 2 seconds. Text and handle: `end_card` in `scene_kit/brand.json` | yes |
| Sound effects | Whoosh, hit, pop and riser on cuts, cards and big words. Switch off with `"sfx": false` in `scene_kit/brand.json` | added, not listened to |
| `marker` caption style | Highlighter behind strong words; used by the `notebook_study` style | not yet |
| `streak` word entrance | Words fly in smeared | not caught on a frame |
| Hook rule | Tells the director what the first two seconds need | rule only |
| Quality check | No longer fails a video because of a style's border or progress bar | yes |

## Added from REMAINING_TOOLS (24 December 2026, second laptop)

| Tool | Kind | Seen |
|---|---|---|
| `dashed_outline` | speaker effect | yes, with MODNet |
| `face_collage` | speaker effect | yes |
| `tiny_speaker_big_word` | speaker effect | yes, with MODNet |
| `pixel_block_text` | scene template (Press Start 2P, SIL OFL) | yes |
| `card_orbit` | full-screen world | yes |
| `one_word_centre` | new style `minimal_focus`, caption `cap-minimal` | yes |
| `beat_cuts` | `pipeline/beats.py`; switch: `beat_cuts` in `scene_kit/brand.json` | runs; moves a cut only when a beat falls within 0.15 s inside a pause |

All were placed by hand in test renders. The director has not chosen any of them by itself yet.

## Not built

Two tools, both waiting for pictures: see `REMAINING_TOOLS.md`.
