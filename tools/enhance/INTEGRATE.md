# video-enhance-tools: how to use and integrate

Improves raw talking-head footage **before** it goes into the video editor: brighter face, a little more colour, sharper, less grain, less camera shake, optional removal of long pauses. Runs on your computer. No AI service, no API key. The voice is never processed.

## Install

- Python 3.12 (tested with this)
- FFmpeg and ffprobe on PATH
- `pip install -r requirements.txt`

The editor project's own Python environment already has these packages.

## Run

```powershell
python enhance.py --video in.mp4 --out out.mp4 --tools light colour sharpen denoise stabilize
```

| Tool | What it does | Default |
|---|---|---|
| light | brightens a dark face without burning a bright background | yes |
| colour | slightly more saturation | yes |
| sharpen | crisper face and edges | yes |
| denoise | less picture grain | yes |
| stabilize | much less camera shake, crops up to 12% of the picture | no |
| cuts | removes long pauses (re-encodes the audio) | no |

- Without `--out` the result is `output/<name>_enhanced.mp4`.
- `--compare` also writes a before/after video (not together with `cuts`).
- The long side of the result is at most 1920 px (`--height`).
- Exit code 0 means the file was written. The input is never changed.

## Add it to the editor project

Put `enhance.py` and `stabilize.py` in `tools/enhance/`. The simplest place to call it is `run.py`, before the speech-to-text step, so the words and timings are taken from the enhanced file.

Add `import subprocess` at the top of `run.py`, and this in `main()` right after the checks on `--mode`, before the `if a.timing:` block:

```python
    if a.mode == "scenes" and not a.timing and not a.scenes_file:
        better = ROOT / "output" / "_enhanced" / f"{a.video.stem}.mp4"   # same name, so the run folder is named as before
        step("0 enhance picture", subprocess.run, [sys.executable, str(ROOT / "tools" / "enhance" / "enhance.py"), "--video", str(a.video), "--out", str(better),
             "--tools", "light", "colour", "sharpen", "denoise", "stabilize"], check=True)
        a.video = better
```

**This snippet has not been run inside the project.** Try it on a short clip first. The words file is then saved next to the enhanced video in `output/_enhanced/`.

Call `enhance.py` as a separate process, as above. Its functions stop with `SystemExit` on errors, which would end the caller if imported.

## Limits

- `stabilize` measures camera movement on the lower left and right corners (table, wall, furniture). If those corners hold something that moves, the result will be worse. It was tried on one handheld clip only.
- `light` finds the face with mediapipe. Without it, the middle of the picture is measured, which is less accurate.
- All numbers were tuned by eye on one or two clips. Check the output before publishing.
