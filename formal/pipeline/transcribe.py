"""Speech to words with times, on this computer (faster-whisper). The result is kept next to the video as <video>.words.json, so it can be corrected."""
import os

import numpy as np

from . import hinglish, proofread
from . import sarvam
from .media import probe, run
from .schema import ROOT, Timing, read_json, write_json

MODEL = ROOT.parent / "models" / "whisper-large-v3-turbo"
HINGLISH = ROOT.parent / "models" / "whisper-hinglish-apex"  # optional: trained on Hindi mixed with English, writes Roman letters

# an example in the same language makes the model write full stops, commas and question marks
PUNCTUATED = dict(en="So, what do you do first? You start. Then, you keep going, right? Yes.", hi="तो, सबसे पहले क्या करना है? शुरू करो। फिर, रुकना मत, ठीक है? हाँ।")


def words_file(video):
    return video.with_name(video.stem + ".words.json")


def sound(video):
    """16 kHz mono samples, read with the same FFmpeg as everything else (faster-whisper's own reader breaks with newer PyAV versions)."""
    if not probe(video)["audio"]:
        raise SystemExit(f"{video.name} has no sound, so there are no words to take from it")
    return np.frombuffer(run(["ffmpeg", "-nostdin", "-v", "error", "-i", video, "-map", "0:a:0", "-ac", "1", "-ar", "16000", "-f", "f32le", "-"]), np.float32)


LONGEST = 6.0     # seconds of missed speech read at once
SHORTEST = 1.2    # less missed speech than this is a breath or a noise
UNSURE = -1.0     # average log probability below this: the model is guessing


def louder(video):
    """The same samples with the quiet parts brought up, for a second listen."""
    return np.frombuffer(run(["ffmpeg", "-nostdin", "-v", "error", "-i", video, "-map", "0:a:0", "-af", "highpass=f=80,dynaudnorm=f=250:g=15", "-ac", "1", "-ar", "16000", "-f", "f32le", "-"]), np.float32)


def missed(speech, words):
    """Pieces (start, end) of speech that no word covers. A word counts for one second at most: the model stretches words over what it skipped."""
    covered = sorted((w["start"] - .3, min(w["end"], w["start"] + 1) + .3) for w in words)
    gaps = []
    for start, end in speech:
        for a, b in covered:
            if b <= start or a >= end:
                continue
            if a > start:
                gaps.append((start, a))
            start = b
        if end > start:
            gaps.append((start, end))
    joined = []
    for a, b in gaps:
        if joined and b - joined[-1][0] <= LONGEST and a - joined[-1][1] < 1:
            joined[-1] = (joined[-1][0], b)
        else:
            joined.append((a, b))
    pieces = []
    for a, b in joined:
        count = max(1, int(np.ceil((b - a) / LONGEST)))
        pieces += [(a + i * (b - a) / count, a + (i + 1) * (b - a) / count) for i in range(count)]
    return [(a, b) for a, b in pieces if b - a >= SHORTEST]


def word_list(segments, offset=0.0):
    return [dict(text=w.word.strip(), start=w.start + offset, end=w.end + offset, confidence=round(min(1, w.probability), 3))
            for s in segments for w in s.words or [] if w.word.strip()]


def no_loops(words, most=3):
    """Without the runs of one word over and over that the model writes over noise or silence."""
    out, run_ = [], []
    for w in words + [None]:
        if w and run_ and w["text"].lower() == run_[-1]["text"].lower():
            run_.append(w)
            continue
        if len(run_) <= most:
            out += run_
        run_ = [w]
    return out


def second_listen(model, video, language, words, prompt=None):
    """One long reading can jump over whole sentences (Hindi mixed with English most of all), so speech without words is read again in short pieces."""
    from faster_whisper.vad import VadOptions, get_speech_timestamps
    audio = louder(video)
    speech = [(s["start"] / 16000, s["end"] / 16000) for s in get_speech_timestamps(audio, VadOptions(threshold=.35, min_silence_duration_ms=300, speech_pad_ms=200))]
    for a, b in missed(speech, words):
        segments, _ = model.transcribe(audio[int(a * 16000):int(b * 16000)], language=language, initial_prompt=prompt, word_timestamps=True, vad_filter=False, beam_size=5, condition_on_previous_text=False)
        heard = word_list([s for s in segments if s.avg_logprob >= UNSURE and s.no_speech_prob < .6], a)
        # not the words the first reading already has
        words = words + [w for w in heard if all(abs(w["start"] - o["start"]) > .25 for o in words)]
    return sorted(words, key=lambda w: w["start"])


def transcribe(video, language=None):
    """language: hi, en, ... or None to detect it. load() turns Hindi into Hinglish (Roman letters)."""
    os.environ.setdefault("HF_HUB_DISABLE_TELEMETRY", "1")
    try:
        from faster_whisper import WhisperModel
        from faster_whisper.utils import download_model
    except ImportError:
        raise SystemExit("faster-whisper is missing: install requirements.txt again, or give a --timing file")
    if not (MODEL / "model.bin").exists():
        print("\nDownloading the speech model once (1.6 GB) ...", flush=True)
        download_model("large-v3-turbo", output_dir=str(MODEL))
    def open_model(folder):
        return WhisperModel(str(folder), device="cpu", compute_type="int8", cpu_threads=8)

    hinglish_here = (HINGLISH / "model.bin").exists()
    api_key = sarvam.key()
    model = None if language == "hi" and (hinglish_here or api_key) else open_model(MODEL)
    audio = sound(video)
    names = ", ".join(proofread.my_words()) or None  # the speaker's own names and terms (config/my_words.txt)
    language = language or model.detect_language(audio)[0]
    language = "hi" if language == "ur" else language  # spoken Hindi is often taken for Urdu, which would come in another script
    prompt = PUNCTUATED.get(language)
    if language == "hi" and api_key:  # Sarvam reads Hindi and Hinglish; any problem leaves the job to the models on this computer
        try:
            found = sarvam_words(video, audio, api_key)
            if found:
                print("        Sarvam speech model", flush=True)
                return dict(video=video.name, language="hi", words=found)
            print("        Sarvam found no words, so the local model is used", flush=True)
        except (OSError, ValueError, KeyError, TypeError) as e:
            print(f"        Sarvam did not answer ({getattr(e, 'code', None) or type(e).__name__}), so the local model is used", flush=True)
        model = model or (None if hinglish_here else open_model(MODEL))
    if language == "hi" and hinglish_here:
        model = None  # one model in memory at a time
        model, prompt = open_model(HINGLISH), None  # a Devanagari example would push it back to Devanagari
        print("        Hinglish speech model", flush=True)
    segments, info = model.transcribe(audio, language=language, initial_prompt=prompt, hotwords=names, word_timestamps=True, vad_filter=True, beam_size=5, condition_on_previous_text=False)
    limit, words = probe(video)["duration"], []
    for w in no_loops(second_listen(model, video, language, word_list(segments), prompt)):
        start = max(w["start"], words[-1]["end"] if words else 0)
        if start < limit:
            words.append(dict(w, start=round(start, 3), end=round(min(limit, max(w["end"], start + .05)), 3)))
    if not words:
        raise SystemExit(f"no speech was found in {video.name}")
    return dict(video=video.name, language=info.language, words=words)


def sarvam_words(video, audio, api_key):
    from faster_whisper.vad import VadOptions, get_speech_timestamps
    speech = [(s["start"] / 16000, s["end"] / 16000) for s in get_speech_timestamps(audio, VadOptions(min_silence_duration_ms=300))]
    return tidy(sarvam.words(audio, speech, api_key, proofread.my_words()), probe(video)["duration"])


def tidy(found, limit):
    """In order, no overlap, inside the video."""
    words = []
    for w in found:
        start = max(w["start"], words[-1]["end"] if words else 0)
        if start < limit:
            words.append(dict(w, start=round(start, 3), end=round(min(limit, max(w["end"], start + .05)), 3)))
    return words


def load(video, language=None, again=False):
    """The saved words of this video, or new ones when there are none or the video is newer."""
    path = words_file(video)
    if again or not path.exists() or path.stat().st_mtime < video.stat().st_mtime:
        write_json(path, transcribe(video, language))
    saved = read_json(path)
    changed = hinglish.romanize(saved.get("words", []))
    if saved.get("language") == "hi" and not saved.get("proofread"):  # once, so words corrected by hand stay as they are
        fixed = proofread.proofread(saved["words"])
        if fixed is not None:
            print(f"        proofreading: {fixed} misheard words corrected")
            saved["proofread"], changed = True, True
    if changed:
        write_json(path, saved)
    return Timing.model_validate(read_json(path)), path


def mismatch(raw, video):
    """Why a timing file cannot belong to this video, or None. A wrong file puts another video's words on screen."""
    try:
        length = probe(video)["duration"]
    except RuntimeError:
        return None  # an unreadable video is reported by the next step
    name, noted = raw.get("video"), raw.get("duration")
    if name and name != video.name:
        return f"it was made for {name}"
    if noted and abs(noted - length) > 1.5:
        return f"it was made for a video of {noted:.1f} s, this one has {length:.1f} s"
    last = max(w.end for w in Timing.model_validate(raw).words)
    if last > length + 1:
        return f"its last word ends at {last:.1f} s, after the end of the video ({length:.1f} s)"
