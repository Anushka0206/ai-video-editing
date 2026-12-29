"""Hindi and Hinglish speech to words with times, by Sarvam (api.sarvam.ai). Used only when SARVAM_API_KEY is in .env;
the sound of the video is then sent to Sarvam. The words come back in Roman letters."""
import io
import json
import os
import time
import urllib.error
import urllib.request
import uuid
import wave

import numpy as np

from .schema import load_env

URL = "https://api.sarvam.ai/speech-to-text"
RATE, MOST, LEAST = 16000, 28.0, 10.0  # the direct request takes at most 30 seconds of sound


def key():
    load_env()
    return os.environ.get("SARVAM_API_KEY", "").strip()


def pieces(speech, total, most=MOST):
    """(start, end) pieces that cover the whole sound, each cut in a pause where there is one."""
    pauses = [(a[1] + b[0]) / 2 for a, b in zip(speech, speech[1:]) if b[0] > a[1]]
    out, at = [], 0.0
    while total - at > most:
        cut = max((p for p in pauses if at + LEAST <= p <= at + most), default=at + most)
        out.append((at, cut))
        at = cut
    return out + [(at, total)]


def wav(samples):
    out = io.BytesIO()
    with wave.open(out, "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(RATE)
        f.writeframes((np.clip(samples, -1, 1) * 32767).astype("<i2").tobytes())
    return out.getvalue()


def request(sound, api_key, terms=()):
    fields = dict(model="saaras:v4", mode="translit", language_code="hi-IN", timestamp_granularity="word")
    if terms:
        fields["keyterms"] = json.dumps([t[:64] for t in terms][:50])
    mark = uuid.uuid4().hex
    body = b"".join(f'--{mark}\r\nContent-Disposition: form-data; name="{n}"\r\n\r\n{v}\r\n'.encode() for n, v in fields.items())
    body += f'--{mark}\r\nContent-Disposition: form-data; name="file"; filename="a.wav"\r\nContent-Type: audio/wav\r\n\r\n'.encode()
    body += sound + f"\r\n--{mark}--\r\n".encode()
    ask = urllib.request.Request(URL, data=body, headers={"api-subscription-key": api_key, "Content-Type": f"multipart/form-data; boundary={mark}"})
    for attempt in range(1, 7):
        try:
            with urllib.request.urlopen(ask, timeout=90) as r:
                return json.loads(r.read())
        except urllib.error.HTTPError:
            raise
        except OSError:  # a dead address or a dropped line: the name is looked up again
            if attempt == 6:
                raise
            time.sleep(3 * attempt)


def words(samples, speech, api_key, terms=()):
    """[dict(text, start, end, confidence)] for the whole sound. speech: (start, end) of the parts with a voice."""
    out = []
    for a, b in pieces(speech, len(samples) / RATE):
        if not any(x < b and y > a for x, y in speech):
            continue  # silence costs money and gives nothing
        got = request(wav(samples[int(a * RATE):int(b * RATE)]), api_key, terms)
        out += [dict(text=str(x["text"]).strip(), start=float(x["start"]) + a, end=float(x["end"]) + a, confidence=1.0)
                for x in got.get("words") or [] if str(x.get("text", "")).strip()]
    return out
