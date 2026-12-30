"""Strong stabilizer for talking-head footage. Needs opencv and numpy (both are in the editor's Python).

The camera's movement is measured only on the background: everything that is not the speaker (found by their face).
A speaker who moves their shoulders and hands must never be taken for a moving camera, because "correcting" that makes the
whole room shake. A camera that already stands still (a tripod) is left alone. The path is smoothed and the picture cropped to fit."""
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


STILL = 1.6  # pixels (of a 1080 wide picture) of fast camera movement below which the camera counts as standing still


def background(small, faces, last):
    """255 where the camera can be measured: not the speaker's head, and not the body and hands below it. -> (mask, the face box used)."""
    h, w = small.shape
    found = faces.detectMultiScale(small, 1.15, 5, minSize=(w // 9, w // 9))
    box = max(found, key=lambda b: b[2] * b[3]) if len(found) else last
    mask = np.full((h, w), 255, np.uint8)
    if box is None:  # nobody found yet: only the top of the picture, where a speaker's hands do not reach
        mask[int(h * .3):] = 0
        return mask, None
    x, y, bw, bh = (int(v) for v in box)
    mask[max(0, y - bh // 2):y + int(bh * 1.4), max(0, x - bw // 2):x + bw + bw // 2] = 0  # head and hair
    mask[y + bh:, max(0, x - int(bw * 1.9)):x + bw + int(bw * 1.9)] = 0  # shoulders, arms, hands
    return mask, box


def shake(path, fps):
    """How much the camera trembles: the fast part of its x and y movement, as pixels of a 1080 wide picture."""
    if len(path) < 5:
        return 0.0
    return float(np.hypot(*(path[:, :2] - smooth(path, fps * .5)[:, :2]).std(0)))


def camera_path(video, fps):
    """-> (n x 4) of the camera's x, y, angle, log scale in every frame, in pixels of the full frame, and the frame size."""
    prev, path, at, size = None, [], np.zeros(4), frame_size(video)
    faces, box, k = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml"), None, 0
    for frame in frames(video, *size, fps):
        small = cv2.cvtColor(cv2.resize(frame, (540, round(540 * size[1] / size[0])), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2GRAY)
        if prev is not None:
            h, w = small.shape
            if k % 5 == 0 or box is None:  # the face is looked for a few times a second; between, the last place holds
                mask, box = background(prev, faces, box)
            k += 1
            for where in (mask,):  # only the background: when it has nothing to hold on to, this frame counts as no movement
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
                    at = at + [shift[0], shift[1], np.arctan2(m[1, 0], m[0, 0]), 0.0]  # the size is not corrected: a measured "zoom" is mostly noise and makes the picture breathe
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
    trembling = shake(path, fps) * 1080 / width
    if trembling < STILL:  # a tripod or a steady hand: every correction would only add movement
        print(f"stabilize: the camera already stands still ({trembling:.1f} px), the picture is left as it is")
        return None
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
