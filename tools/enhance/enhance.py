"""Make raw talking-head footage look better BEFORE it goes into the editor. Needs only Python and FFmpeg; downloads nothing.

  python enhance.py --video in.mp4                      light + colour + sharpen + noise -> output/in_enhanced.mp4
  python enhance.py --video in.mp4 --tools light cuts   only these
  python enhance.py --video in.mp4 --compare            also writes before (left) and after (right) as one video

The voice is never processed. Without `cuts` the audio is copied exactly.
"""
import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
TOOLS = dict(light="brighten a dark speaker without burning the bright background", colour="a little more colour",
             sharpen="crisper face and edges", denoise="less grain in dim footage", stabilize="much less camera shake (crops the edges)",
             cuts="remove long pauses (jump cuts)",
             bars="remove black bars above and below the picture, only where the video has them")
DEFAULT = ["light", "colour", "sharpen", "denoise"]


def ffmpeg(*args, cwd=None):
    run = subprocess.run(["ffmpeg", "-hide_banner", "-y", *map(str, args)], capture_output=True, cwd=cwd)
    log = run.stderr.decode("utf-8", "replace")
    if run.returncode:
        raise SystemExit("FFmpeg failed:\n" + log[-800:])
    return run.stdout.decode("utf-8", "replace"), log


def probe(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-print_format", "json", "-show_streams", "-show_format", str(path)], capture_output=True, check=True).stdout
    data = json.loads(out)
    return float(data["format"]["duration"]), any(s["codec_type"] == "audio" for s in data["streams"])


def face_brightness(video):
    """Average brightness (0-255) of the face, looked for once a second. None when no face finder is installed (pip install mediapipe) or no face is seen."""
    try:
        import mediapipe as mp
        import numpy as np
    except ImportError:
        return None
    width = 540
    size = json.loads(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-print_format", "json", "-show_entries", "stream=width,height:stream_side_data=rotation", str(video)], capture_output=True, check=True).stdout)["streams"][0]
    turned = any(abs(d.get("rotation", 0)) % 180 == 90 for d in size.get("side_data_list", []))
    w, h = (size["height"], size["width"]) if turned else (size["width"], size["height"])
    height = round(h * width / w / 2) * 2
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(video), "-an", "-vf", f"fps=1,scale={width}:{height}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
    found = []
    with mp.solutions.face_detection.FaceDetection(model_selection=1, min_detection_confidence=.5) as finder:
        for i in range(len(raw) // (width * height * 3)):
            frame = np.frombuffer(raw, np.uint8, width * height * 3, i * width * height * 3).reshape(height, width, 3)
            for face in (finder.process(frame).detections or [])[:1]:
                box = face.location_data.relative_bounding_box
                part = frame[max(0, int(box.ymin * height)):int((box.ymin + box.height) * height), max(0, int(box.xmin * width)):int((box.xmin + box.width) * width)]
                if part.size:
                    found.append(float((part @ [.2126, .7152, .0722]).mean()))
    return sorted(found)[len(found) // 2] if found else None


def subject_brightness(video):
    """Average brightness (0-255) of the middle of the picture, where a talking head is."""
    out, _ = ffmpeg("-i", video, "-an", "-vf", "fps=1,scale=540:-2,crop=iw*0.5:ih*0.45:iw*0.25:ih*0.3,signalstats,metadata=print:key=lavfi.signalstats.YAVG:file=-", "-f", "null", "-")
    values = sorted(float(v) for v in re.findall(r"YAVG=([\d.]+)", out))
    return values[len(values) // 2] if values else 128.0


def keep_parts(video, duration, pause, margin):
    """[(start, end)] of the video without its long pauses. 'Quiet' is judged against this recording's own level."""
    align = "aresample=async=1:first_pts=0"  # audio that starts late is padded, so times match the picture
    _, log = ffmpeg("-i", video, "-vn", "-af", f"{align},volumedetect", "-f", "null", "-")
    mean = float(re.search(r"mean_volume: (-?[\d.]+) dB", log)[1])
    _, log = ffmpeg("-i", video, "-vn", "-af", f"{align},silencedetect=n={mean - 8:.1f}dB:d={pause}", "-f", "null", "-")
    starts = [float(x) for x in re.findall(r"silence_start: (-?[\d.]+)", log)]
    ends = [float(x) for x in re.findall(r"silence_end: (-?[\d.]+)", log)] + [duration]
    parts, at = [], 0.0
    for a, z in zip(starts, ends):
        a, z = max(0.0, a + margin), min(duration, z - margin)
        if z > a:
            if a - at > .2:
                parts.append((at, a))
            at = z
    if duration - at > .2:
        parts.append((at, duration))
    return parts or [(0.0, duration)]


def bar_spans(video, rate=30):
    """[(start, end, share)] where black bars of the same height lie above and below the picture; share is one bar's part of the height."""
    w, h = 90, 320
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(video), "-an", "-vf", f"fps={rate},scale={w}:{h}:flags=neighbor,format=gray", "-f", "rawvideo", "-"], capture_output=True, check=True).stdout
    spans = []
    for i in range(len(raw) // (w * h)):
        frame = raw[i * w * h:(i + 1) * w * h]
        dark = [max(frame[y * w:(y + 1) * w]) < 32 for y in range(h)]
        top = next((y for y, d in enumerate(dark) if not d), 0)
        bottom = next((y for y, d in enumerate(reversed(dark)) if not d), 0)
        if not (h * .02 <= top <= h * .2 and h * .02 <= bottom <= h * .2 and abs(top - bottom) <= h * .015):
            continue  # a dark ceiling or floor is not a pair of bars
        share, t = (max(top, bottom) + 1) / h, i / rate
        if spans and t - spans[-1][1] <= 1.5 / rate and abs(spans[-1][2] - share) < .01:
            spans[-1][1] = (i + 1) / rate
        else:
            spans.append([t, (i + 1) / rate, share])
    return [tuple(s) for s in spans if s[1] - s[0] >= .5]


def without_bars(chain, spans):
    """The filter chain, with the picture enlarged over its bars during those times."""
    if not spans:
        return chain
    graph, last = [f"split={len(spans) + 1}[m0]" + "".join(f"[s{i}]" for i in range(len(spans)))], "m0"
    for i, (a, z, share) in enumerate(spans):
        keep = 1 - 2 * share
        graph.append(f"[s{i}]crop=iw*{keep:.4f}:ih*{keep:.4f},scale=ceil(iw/{keep:.4f}/2)*2:ceil(ih/{keep:.4f}/2)*2[b{i}]")
    for i, (a, z, share) in enumerate(spans):
        graph.append(f"[{last}][b{i}]overlay=(W-w)/2:(H-h)/2:enable='gte(t,{a - .001:.3f})*lt(t,{z - .001:.3f})'[m{i + 1}]")
        last = f"m{i + 1}"
    return ";".join(graph) + f";[{last}]{chain}"


def picture_filters(video, tools, height):
    chain = []
    chain.append(f"scale='if(gt(iw,ih),-2,min(iw,{height * 9 // 16}))':'if(gt(iw,ih),min(ih,{height * 9 // 16}),-2)'")
    if "denoise" in tools:
        chain.append("hqdn3d=1.5:1.5:6:6")
    if "light" in tools:
        face = face_brightness(video)
        dark, what = (face, "face") if face is not None else (subject_brightness(video), "middle of the picture")
        lift = max(0.0, min(0.12, (135 - dark) / 255 * .8))
        print(f"light: {what} is {dark:.0f}/255, " + (f"lifting the shadows and mid-tones by {lift:.2f}" if lift > .01 else "bright enough, left alone"))
        if lift > .01:
            chain.append(f"curves=all='0/0 0.25/{.25 + lift:.3f} 0.5/{.5 + lift * .8:.3f} 0.8/{.8 + lift * .2:.3f} 1/1'")
    if "colour" in tools:
        chain.append("eq=saturation=1.08")
    if "sharpen" in tools:
        chain.append("cas=0.45")
    return ",".join(chain + ["format=yuv420p"])


def enhance(video, out, tools, height=1920, pause=0.6, margin=0.15):
    duration, audio = probe(video)
    out.parent.mkdir(parents=True, exist_ok=True)
    work = out.parent / "_work"
    work.mkdir(exist_ok=True)
    chain = picture_filters(video, tools, height)
    spans = bar_spans(video) if "bars" in tools and "stabilize" not in tools else []
    if spans:
        chain = without_bars(chain, spans)
        print(f"bars: removed from {sum(z - a for a, z, _ in spans):.1f} s of the video")
    steady = video.resolve()  # where the picture comes from; the sound always comes from the original
    if "stabilize" in tools:
        try:
            from stabilize import stabilize
        except ImportError:
            raise SystemExit("stabilize needs opencv and numpy: run with the editor's Python (see README.md)")
        rate = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=avg_frame_rate", "-of", "csv=p=0", str(video)], capture_output=True, check=True).stdout.decode().strip().strip(",")
        top, bottom = map(float, rate.split("/"))
        steady = work / "steady.mp4"
        crop = stabilize(video, steady, round(top / bottom, 3))
        if crop is None:
            steady = video.resolve()
        else:
            print(f"stabilize: cropped {crop:.0%} of the picture")
    parts = keep_parts(video, duration, pause, margin) if "cuts" in tools and audio else [(0.0, duration)]
    encode = ["-c:v", "libx264", "-preset", "medium", "-crf", "18", "-movflags", "+faststart"]
    if parts == [(0.0, duration)]:
        ffmpeg("-i", steady.resolve(), "-i", video.resolve(), "-map", "0:v:0", "-map", "1:a:0?", "-vf", chain, "-c:a", "copy", *encode, out.resolve(), cwd=work)
    else:
        n = len(parts)
        graph = [f"[0:v]{chain},split={n}" + "".join(f"[v{i}]" for i in range(n)), f"[1:a]aresample=async=1:first_pts=0,asplit={n}" + "".join(f"[a{i}]" for i in range(n))]
        for i, (a, z) in enumerate(parts):
            graph += [f"[v{i}]trim={a:.3f}:{z:.3f},setpts=PTS-STARTPTS[x{i}]", f"[a{i}]atrim={a:.3f}:{z:.3f},asetpts=PTS-STARTPTS[y{i}]"]
        graph.append("".join(f"[x{i}][y{i}]" for i in range(n)) + f"concat=n={n}:v=1:a=1[v][a]")
        ffmpeg("-i", steady.resolve(), "-i", video.resolve(), "-filter_complex", ";".join(graph), "-map", "[v]", "-map", "[a]", "-c:a", "aac", "-b:a", "192k", *encode, out.resolve(), cwd=work)
    if "cuts" in tools:
        print(f"cuts: {duration:.1f} s -> {sum(z - a for a, z in parts):.1f} s ({len(parts)} pieces)")
    for f in work.iterdir():
        f.unlink()
    work.rmdir()
    return out


def compare(before, after, out):
    ffmpeg("-i", before, "-i", after, "-filter_complex", "[0:v]scale=-2:1280[l];[1:v]scale=-2:1280[r];[l][r]hstack[v]", "-map", "[v]", "-map", "1:a:0?",
           "-c:v", "libx264", "-preset", "fast", "-crf", "20", "-c:a", "copy", "-shortest", out)
    return out


def main():
    ap = argparse.ArgumentParser(description="Make raw footage look better before editing.", epilog="tools: " + "; ".join(f"{k} = {v}" for k, v in TOOLS.items()))
    ap.add_argument("--video", required=True, type=Path)
    ap.add_argument("--out", type=Path)
    ap.add_argument("--tools", nargs="+", choices=list(TOOLS), default=DEFAULT)
    ap.add_argument("--height", type=int, default=1920, help="largest long side of the result")
    ap.add_argument("--compare", action="store_true", help="also write before/after side by side (not with cuts)")
    a = ap.parse_args()
    if not a.video.is_file():
        raise SystemExit(f"file not found: {a.video}")
    out = a.out or HERE / "output" / f"{a.video.stem}_enhanced.mp4"
    if out.resolve() == a.video.resolve():
        raise SystemExit("the output must be a different file from the input")
    enhance(a.video, out, a.tools, a.height)
    print("video:", out)
    if a.compare and "cuts" not in a.tools:
        print("compare:", compare(a.video, out, out.with_name(out.stem + "_compare.mp4")))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main()
