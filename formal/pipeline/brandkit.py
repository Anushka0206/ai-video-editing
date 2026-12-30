"""The owner's brand: a logo for the corner and the details of the closing card. Saved once from the web page, used in every video."""
from .schema import ROOT, read_json, write_json

FILE = ROOT / "config" / "brand_details.json"
LOGO = ROOT / "assets" / "brand" / "logo.png"
FIELDS = dict(name=40, phone=30, website=48, rera=48, instagram=32, speaker=32, role=48, agent_rera=48, rera_site=60)  # field: the most letters it may have


# what an Indian real estate ad is expected to carry
AD_FIELDS = dict(rera="RERA project number", agent_rera="agent RERA number", rera_site="RERA website", instagram="Instagram handle", phone="phone number")


def missing():
    """The ad details the owner has not typed. Nothing is ever filled in for them."""
    saved = details()
    return [label for field, label in AD_FIELDS.items() if not saved[field]]


def details():
    saved = read_json(FILE) if FILE.exists() else {}
    return {k: " ".join(str(saved.get(k) or "").split())[:most] for k, most in FIELDS.items()}


def load():
    """Everything the video needs, or None when the owner has given nothing."""
    out = details()
    out["logo"] = str(LOGO) if LOGO.is_file() else ""
    return out if any(out.values()) else None


def save(values):
    FILE.parent.mkdir(parents=True, exist_ok=True)
    write_json(FILE, {k: " ".join(str(values.get(k) or "").split())[:most] for k, most in FIELDS.items()})


def save_logo(data):
    """Keeps the picture as a PNG with its transparency. False when the bytes are not a picture."""
    import cv2
    import numpy as np
    img = cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_UNCHANGED)
    if img is None:
        return False
    k = min(1.0, 800 / max(img.shape[:2]))
    img = cv2.resize(img, None, fx=k, fy=k, interpolation=cv2.INTER_AREA)
    LOGO.parent.mkdir(parents=True, exist_ok=True)
    LOGO.write_bytes(cv2.imencode(".png", img)[1].tobytes())
    return True


def remove_logo():
    LOGO.unlink(missing_ok=True)
