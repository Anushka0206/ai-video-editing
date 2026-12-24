"""Strong stabilizer for talking-head footage. Needs opencv and numpy (both are in the editor's Python).

The camera's movement is measured only on the lower corners of the picture (table, wall, furniture), so a screen with
moving content or the speaker's hands behind cannot fool it. The path is then smoothed heavily and the picture cropped to fit."""
import json
import subprocess

import cv2
import numpy as np


def frame_size(video, long_side=1920):
    """Width and height as the video is watched (phones save it turned), limited to long_side."""
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-print_format", "json", "-show_entries", "stream=width,height:stream_side_data=rotation", str(video)], capture_output=True, check=True).stdout
    s = json.loads(out)["streams"][0]
    w, h = s["width"], s["height"]
    if any(abs(d.get("rotation", 0)) % 180 == 90 for d in s.get("side_data_list", [])):
        w, h = h, w
    k = min(1.0, long_side / max(w, h))
    return round(w * k / 2) * 2, round(h * k / 2) * 2


def frames(video, width, height, fps):
    """Upright frames. FFmpeg reads them because OpenCV does not turn a phone video the right way up."""
    dec = subprocess.Popen(["ffmpeg", "-v", "error", "-i", str(video), "-an", "-vf", f"fps={fps},scale={width}:{height}", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], stdout=subprocess.PIPE)
    while True:
        raw = dec.stdout.read(width * height * 3)
        if len(raw) < width * height * 3:
            break
        yield np.frombuffer(raw, np.uint8).reshape(height, width, 3)
    dec.wait()


def camera_path(video, fps):
    """-> (n x 4) of the camera's x, y, angle, log scale in every frame, in pixels of the full frame, and the frame size."""
    prev, path, at, size = None, [], np.zeros(4), frame_size(video)
    for frame in frames(video, *size, fps):
        small = cv2.cvtColor(cv2.resize(frame, (540, round(540 * size[1] / size[0])), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2GRAY)
        if prev is not None:
            h, w = small.shape
            mask = np.zeros((h, w), np.uint8)
            mask[int(h * .76):, :int(w * .28)] = mask[int(h * .76):, int(w * .72):] = 255
            for where in (mask, None):  # nothing to hold on to in the corners: the whole picture is used
                points = cv2.goodFeaturesToTrack(prev, 300, .01, 6, mask=where)
                if points is None or len(points) < 12:
                    continue
                moved, found, _ = cv2.calcOpticalFlowPyrLK(prev, small, points, None, winSize=(31, 31), maxLevel=4)
                good = found.ravel() == 1
                if good.sum() < 12:
                    continue
                m, _ = cv2.estimateAffinePartial2D(points[good], moved[good], ransacReprojThreshold=1.0)
                if m is not None:
                    # how far the middle of the picture moved, and how much it turned and grew
                    centre = np.array([w / 2, h / 2])
                    shift = (m[:, :2] @ centre + m[:, 2] - centre) * size[0] / w
                    at = at + [shift[0], shift[1], np.arctan2(m[1, 0], m[0, 0]), np.log(np.hypot(m[0, 0], m[1, 0]))]
                    break
        path.append(at.copy())
        prev = small
    return np.array(path), size


def smooth(path, sigma):
    reach = int(sigma * 3)
    bell = np.exp(-.5 * (np.arange(-reach, reach + 1) / sigma) ** 2)
    bell /= bell.sum()
    return np.stack([np.convolve(np.pad(c, reach, mode="reflect", reflect_type="odd"), bell, mode="valid") for c in path.T], axis=1)


def stabilize(video, out, fps, seconds_smooth=2.0, most_crop=.12):
    """Writes `out` (picture only). -> the share of the picture that was cropped away."""
    path, (width, height) = camera_path(video, fps)
    fix = smooth(path, fps * seconds_smooth) - path
    room = np.array([width * most_crop / 2, height * most_crop / 2, np.radians(2), .03])
    fix = np.clip(fix, -room, room)
    crop = min(most_crop, float(max(np.abs(fix[:, 0]).max() * 2 / width, np.abs(fix[:, 1]).max() * 2 / height)) + 2 * float(np.abs(fix[:, 2]).max()) + .01)
    zoom = 1 / (1 - crop)
    enc = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{width}x{height}", "-r", str(fps), "-i", "-",
                            "-c:v", "libx264", "-preset", "veryfast", "-crf", "14", "-pix_fmt", "yuv420p", str(out)], stdin=subprocess.PIPE)
    for (dx, dy, angle, grow), frame in zip(fix, frames(video, width, height, fps)):
        m = cv2.getRotationMatrix2D((width / 2, height / 2), -np.degrees(angle), zoom * np.exp(grow))
        m[:, 2] += (dx * zoom, dy * zoom)
        enc.stdin.write(cv2.warpAffine(frame, m, (width, height), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE).tobytes())
    enc.stdin.close()
    if enc.wait():
        raise SystemExit("FFmpeg could not write the stabilized picture")
    return crop
