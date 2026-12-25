# Remaining tools: handoff

Written 24 December 2026 for whoever continues this on another laptop.
The full list of 112 ideas is in `TOOLS_TO_ADD.md`. This file covers the 9 that are not built, plus the checks still open on tools that are built.

## Where things stand

| | Tools |
|---|---|
| Built in this folder | 90 |
| Already in the app before | 20 |
| Not built (this file) | 2 |

Everything is in scene mode (`run.py --mode scenes`). Nothing here is pushed to GitHub.

## What the other laptop needs

- **RAM: 16 GB or more.** This laptop has 5.8 GB and renders fail from low memory.
- **BiRefNet model.** Its download is blocked on this network. On a normal connection run:
  ```powershell
  .\.venv\Scripts\python.exe fetch_model.py birefnet
  ```
  Then render with `--mask-model birefnet`. It is about 30 times slower than the other cut-out models on a CPU.
- Python 3.11, Node 22.19 or newer, FFmpeg on PATH. Setup commands are in `README.md`.
- The `.env` file with the OpenRouter key is not in any zip. Copy it by hand.

## How a tool is added (the four kinds)

All paths are inside this folder.

| Kind | Files to touch | Example to copy |
|---|---|---|
| Scene template | `scene_kit/templates/<name>/manifest.json`, `build.js`, `style.css`; sizes in `lay_out()` in `pipeline/scene_video.py` | `tape_label`, `callout` |
| Diagram kind | `KINDS` and `choose()` in `pipeline/graphic.py`; drawing in `graphic()` in `scene_kit/base.html` | `tiers`, `chat` |
| Transition | `SWAP` in `pipeline/scene_video.py`; drawing in `scene_kit/base.html` (search `s.swap ===`); add the name to the `swap` list of the styles it suits in `scene_kit/styles/*.json` | `tear`, `morph` |
| Speaker effect (drawn on the video frames) | camera keys in `make_camera()`, drawing in `draw()` or `finish()` in `pipeline/scene_video.py` | `styled()` for looks, `carded()` for shapes, `scene_matte.clones()` for cut-outs |

For the director to use a new tool:
- Its `use_for` line in the manifest (or its line in `KINDS`) is what the director reads. Write when to use it, not how it looks.
- Add its name to `EXTRA` and to the `ENRICH` text in `pipeline/scene_director.py`.
- Add one line to `scene_kit/guide.md`.

Rules that tripped me up:
- Font names in CSS must be `KitSans`, `KitSerif`, `KitDisplay` or `KitWave`. A test fails on any other name.
- A template marked `"showpiece": true` is used at most once, and a video gets at most 1 to 3 showpieces depending on its style.
- Captions styled by the editing style can override your colours. Use a selector like `#root .scene.<name> .type .line span` to win.
- Animations that must be exact per frame use `drive(start, length, draw)`, not GSAP `onUpdate`.
- All words must stay between y 220 and y 1440 of the 1080 x 1920 frame.

## How to test one tool quickly

Do not render a whole video. Cut a short piece and force the tool onto it.

1. Write a small plan with the scenes you want (see `samples/try_*.scenes.json` for examples).
2. Render it:
   ```powershell
   .\.venv\Scripts\python.exe run.py --mode scenes --video samples\try_text5.mp4 --timing samples\try_text5.words.json --scenes-file samples\try_text5.scenes.json --look bold_creator
   ```
3. Look at frames of `output\<name>_scenes_N\final.mp4`.

Unit tests for all the new tools are in `tests/test_new_tools.py`:
```powershell
.\.venv\Scripts\python.exe -m pytest tests/test_new_tools.py tests/test_scenes_mode.py tests/test_scene_motion.py tests/test_looks.py -q
```
Older tests in `tests/test_edit_group_*.py` fail because `samples\clip.words.json` is missing. That was so before this work.

## The 2 tools not built

### Need a specific picture

**1. `desk_flatlay`**
- Shows: a desk seen from above with paper, pen, laptop; the sentence written on the paper.
- Use when: money, planning, documents.
- Needs: one top-down desk photo with an empty sheet of paper in the middle. Put it in `assets/broll` as `desk-flatlay.jpg`.
- How: copy `clipboard_note` (a full-screen world), use the photo as the background instead of drawn shapes, and set the caption band to where the paper is.
- Seen in: reference video 29.

**2. `collage_scene`**
- Shows: black and white cut-out people with one coloured object, magazine style.
- Use when: crowds, society, "everyone".
- Needs: 3 or 4 photos of people. Cut-outs are made automatically by `lifted_subject()` in `pipeline/scene_video.py`, so plain photos are enough.
- How: a full-screen template. Place the cut-outs in a row at the bottom in greyscale, the key word large above them. The picture lookup works like the `faces` diagram kind (`graphic.PICTURES`).
- Seen in: reference videos 8, 12, 29.

## Open checks on tools that are built

| Tool | What is open |
|---|---|
| `logos`, `faces`, `thumbs`, `photo_steps`, `story_scene` | Tests pass. Not yet seen on screen; a sample was queued when this was written. |
| Gallery photo card | The picture covered the gold frame. Fixed, not seen again. |
| `tilt` transition, `streak` word entrance | Code and tests pass. Not caught in sample frames. |
| Sound effects, `riser` | Added without errors. Nobody has listened to the result. |
| `outline_fill` | Works but looks thin and small. Needs a redesign. |
| `clipboard_note` | A very long word can run past the paper edge. |
| `sticker_speaker`, `clone_trio` | Work, but edges are MediaPipe quality. Re-test with MODNet or BiRefNet. |
| `dashed_outline`, `tiny_speaker_big_word` | Seen with MODNet on one clip only. |
| `beat_cuts` | On continuous speech it rarely moves anything. Not yet seen moving a cut by eye. |
| Director | Every tool was placed by hand in samples. A fresh run where the director chooses by itself has not been done since these tools were added. |

## Things to know about this folder

- A second work session also edits files here (`run.py`, `pipeline/light.py`, `pipeline/custom.py`). Do not run two sessions on the same files at once.
- A backup from before this work is beside this folder: `updated-app-backup-before-ten-tools.tgz`.
- Test pictures the owner supplied are in `samples/test_photos`. Some are brand logos and watermarked stock images: fine for testing, not for published videos.
