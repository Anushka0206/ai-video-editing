"""The AI looks at every stock picture and clip before it goes into a video. A search only reads a site's words about a picture:
"office commute" came back as a wrist watch."""
import base64  # noqa: F401  (call_api reads the file itself)
import json
import re
import tempfile
from pathlib import Path

import cv2

from . import ai_director
from .broll import CACHE, CLIPS

SYSTEM = """You check a stock picture before it goes into a property advertisement. You get one picture and the words it was searched for.
It fits only when a viewer would at once say the picture shows that thing. A detail that is merely related (a wrist watch for "office commute"),
a drawing, a surreal or computer-made scene, or one with someone else's text, logo or brand does not fit. When unsure, it does not fit.
Return JSON only: {"shows": "<what is in the picture, a few words>", "fits": true or false}"""


def _still(path):
    """A small JPEG of the picture, or of a moment of the clip."""
    if Path(path).suffix.lower() in CLIPS:
        cap = cv2.VideoCapture(str(path))
        cap.set(cv2.CAP_PROP_POS_MSEC, 1500)
        ok, image = cap.read()
        cap.release()
        image = image if ok else None
    else:
        image = cv2.imread(str(path))
    if image is None:
        return None
    k = min(1.0, 512 / max(image.shape[:2]))
    out = Path(tempfile.gettempdir()) / f"check-{Path(path).stem[:40]}.jpg"
    cv2.imwrite(str(out), cv2.resize(image, None, fx=k, fy=k, interpolation=cv2.INTER_AREA))
    return out


def checker(cfg, call=None, notes=None):
    """fits(path, subject) -> bool. Each answer is remembered, so a picture is paid for once. No answer counts as no."""
    call = call or ai_director.call_api
    seen_file = CACHE / "checked.json"
    cfg = dict(cfg, max_tokens=2000, attempts=1)

    def fits(path, subject):
        key = f"{Path(path).name}|{subject.strip().lower()}"
        seen = json.loads(seen_file.read_text(encoding="utf-8")) if seen_file.exists() else {}
        if key not in seen:
            still = _still(path)
            try:
                reply = call(f"Searched for: {subject}", cfg, images=[still], system=SYSTEM) if still else ""
                answer = json.loads(re.sub(r"^```(?:json)?\s*|\s*```$", "", reply.strip()))
                seen[key] = dict(fits=answer["fits"] is True, shows=str(answer.get("shows", ""))[:80])
            except (RuntimeError, ValueError, KeyError, TypeError, OSError) as e:
                if notes is not None:
                    notes.append(f"the picture for {subject} could not be checked, so it is not used ({str(e)[:80]})")
                return False
            CACHE.mkdir(parents=True, exist_ok=True)
            seen_file.write_text(json.dumps(seen, ensure_ascii=False, indent=1), encoding="utf-8")
        if not seen[key]["fits"] and notes is not None:
            notes.append(f"picture for {subject} left out: it shows {seen[key]['shows'] or 'something else'}")
        return seen[key]["fits"]

    return fits
