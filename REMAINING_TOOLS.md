# Remaining tools: handoff

Written 24 December 2026 for whoever continues this on another laptop.
The full list of 112 ideas is in `TOOLS_TO_ADD.md`. This file covers the 9 that are not built, plus the checks still open on tools that are built.

## Where things stand

| | Tools |
|---|---|
| Built in this folder | 83 |
| Already in the app before | 20 |
| Not built (this file) | 9 |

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

## The 9 tools not built

### Need BiRefNet (clean cut-out of the speaker in every frame)

These were left because the current cut-out (MediaPipe) is rough around hands, legs and furniture. A single cut-out photo does not help: the speaker must be cut from every video frame.

**1. `dashed_outline`**
- Shows: a moving dashed line ("marching ants") tracing the speaker.
- Use when: the speaker talks about cut-outs, selection, focus.
- How: like `sticker_speaker`. In `scene_matte.outline()` multiply the ring by a dash pattern that moves with time, for example a diagonal stripe mask `((x + y + t * speed) % 40) < 22`.
- Seen in: reference video 22.

**2. `face_collage`**
- Shows: the speaker's eyes and mouth as separate enlarged rectangles, pasted over the picture like a collage.
- Use when: attention, "look at me", strong feelings.
- How: needs face landmarks, not only a cut-out. `analyse.py` gives a face box per frame; eyes sit at about 38% of the box height, the mouth at about 78%. Crop those regions from the frame in `draw()`, enlarge 1.6 times, paste with a white border at fixed places. With BiRefNet the rest of the speaker can be turned black and white behind the pieces.
- Seen in: reference videos 12, 14, 17, 24.

**3. `tiny_speaker_big_word`**
- Shows: the speaker small and full-body beside one giant word on a clean ground.
- Use when: time markers ("month two"), chapter openings.
- How: cut the speaker out (alpha from `scene_matte.Matte`), scale to about 35%, place bottom right on a paper-coloured ground, and draw the word with a template in the front layer. The code path is close to `carded()` plus `scene_matte.under()`. Bad cut-outs show badly here, which is why it waits for BiRefNet.
- Seen in: reference videos 8, 15.

### Need a specific picture

**4. `desk_flatlay`**
- Shows: a desk seen from above with paper, pen, laptop; the sentence written on the paper.
- Use when: money, planning, documents.
- Needs: one top-down desk photo with an empty sheet of paper in the middle. Put it in `assets/broll` as `desk-flatlay.jpg`.
- How: copy `clipboard_note` (a full-screen world), use the photo as the background instead of drawn shapes, and set the caption band to where the paper is.
- Seen in: reference video 29.

**5. `collage_scene`**
- Shows: black and white cut-out people with one coloured object, magazine style.
- Use when: crowds, society, "everyone".
- Needs: 3 or 4 photos of people. Cut-outs are made automatically by `lifted_subject()` in `pipeline/scene_video.py`, so plain photos are enough.
- How: a full-screen template. Place the cut-outs in a row at the bottom in greyscale, the key word large above them. The picture lookup works like the `faces` diagram kind (`graphic.PICTURES`).
- Seen in: reference videos 8, 12, 29.

### Not done for other reasons

**6. `pixel_block_text`**
- Shows: chunky pixel letters, extruded like blocks.
- Blocker: needs a pixel font. None is in `assets/fonts`. A free one with an open licence (for example Press Start 2P or Silkscreen, both SIL OFL) must be added, with its licence file, and loaded in `write_project()` the way `Anybody.ttf` is.
- Then: copy `extruded_word` and change the font.
- Seen in: reference videos 1, 29.

**7. `one_word_centre`**
- Shows: one small word at a time in the centre, very clean.
- It is a caption style, not a scene. Add a `cap-minimal` block to `scene_kit/skin.css` and group size 1 in `make_groups()` for that style. It was left because every editing style already has its own caption style, and changing one changes that style's look. Decide which style should get it, or make a new style.
- Seen in: reference videos 19, 25.

**8. `card_orbit`**
- Shows: the camera swings around flat cards in 3D.
- How: CSS 3D in the front layer: a `perspective` parent, cards with `rotateY` and `translateZ`, the parent rotated over the scene. The `post` diagram kind already tilts one card in 3D and is a starting point.
- Left because: it needs careful tuning to look good and each try costs a render.
- Seen in: reference videos 7, 27.

**9. `beat_cuts`**
- Does: moves scene changes onto the beats of the music.
- How: find beat times in the chosen track (for example `librosa.beat.beat_track`, a new dependency), then in `build()` snap each scene end to the nearest beat if it is within 0.15 s and does not cut a word.
- Risk: scene ends are tied to word times, so the allowed shift is small.

## Open checks on tools that are built

| Tool | What is open |
|---|---|
| `logos`, `faces`, `thumbs`, `photo_steps`, `story_scene` | Tests pass. Not yet seen on screen; a sample was queued when this was written. |
| Gallery photo card | The picture covered the gold frame. Fixed, not seen again. |
| `tilt` transition, `streak` word entrance | Code and tests pass. Not caught in sample frames. |
| Sound effects, `riser` | Added without errors. Nobody has listened to the result. |
| `outline_fill` | Works but looks thin and small. Needs a redesign. |
| `clipboard_note` | A very long word can run past the paper edge. |
| `sticker_speaker`, `clone_trio` | Work, but edges are MediaPipe quality. Re-test with BiRefNet. |
| Director | Every tool was placed by hand in samples. A fresh run where the director chooses by itself has not been done since these tools were added. |

## Things to know about this folder

- A second work session also edits files here (`run.py`, `pipeline/light.py`, `pipeline/custom.py`). Do not run two sessions on the same files at once.
- A backup from before this work is beside this folder: `updated-app-backup-before-ten-tools.tgz`.
- Test pictures the owner supplied are in `samples/test_photos`. Some are brand logos and watermarked stock images: fine for testing, not for published videos.
