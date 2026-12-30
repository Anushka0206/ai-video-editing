"""Hinglish proofreader: the AI reads the whole transcript and corrects words the speech model misheard.

One word for one word, so every word keeps its time. Only words the speech model was unsure about may change. The AI reads text and does not hear
the audio, so names and brands you use often belong in config/my_words.txt: they are also given to the speech model before it listens.
"""
import json

from . import ai_director, schema
from .hinglish import BATCH, SCRIPT

MY_WORDS = schema.ROOT / "config" / "my_words.txt"
SURE = .85   # words heard with more confidence than this are never changed

SYSTEM = """You proofread an automatic transcript of one Hinglish talk (Hindi mixed with English, written in Roman letters).
The speech model sometimes mishears a word and writes something that makes no sense. You get JSON with "words" (numbered, in speaking order),
"unsure" (the numbers it was unsure about) and "names" (names and terms this speaker often uses).
Return JSON {"fixes": {"12": "word"}} with only the unsure words that are clearly wrong, each replaced by what was most likely said:
a word that sounds alike and fits the sentence. Rules: one word for one word; never translate, rephrase, add or remove words; keep the punctuation;
never change numbers; when you are not sure, leave the word alone. Return {"fixes": {}} when nothing is clearly wrong."""


def my_words():
    """Names and terms from config/my_words.txt, one per line."""
    if not MY_WORDS.exists():
        return []
    return [line.strip() for line in MY_WORDS.read_text(encoding="utf-8-sig").splitlines() if line.strip() and not line.startswith("#")]


def proofread(words, cfg=None, call=ai_director.call_api):
    """words: dicts with "text" and "confidence". Corrected in place (the old word is kept in "heard"); returns how many, or None when the AI could not be used."""
    if cfg is None:
        schema.load_env()
        cfg = schema.load_ai()
    if not cfg.get("enabled"):
        return None
    names, fixed = my_words(), 0
    for start in range(0, len(words), BATCH):
        part = words[start:start + BATCH]
        unsure = [i for i, w in enumerate(part) if (w.get("confidence") if w.get("confidence") is not None else 1) < SURE]
        if not unsure:
            continue
        try:
            answer = json.loads(call(json.dumps(dict(words={str(i): w["text"] for i, w in enumerate(part)}, unsure=unsure, names=names), ensure_ascii=False), cfg, system=SYSTEM))
            fixes = answer.get("fixes", {}).items()
        except Exception as e:  # the captions must still be made
            print(f"        proofreading: the AI could not be used ({e})")
            return None
        for key, new in fixes:
            if not (str(key).isdigit() and int(key) in unsure and isinstance(new, str)):
                continue
            new, w = new.strip(), part[int(key)]
            if not new or len(new.split()) != 1 or SCRIPT.search(new) or new == w["text"] or any(c.isdigit() for c in w["text"] + new):
                continue
            w["heard"], w["text"], fixed = w["text"], new, fixed + 1
    return fixed
