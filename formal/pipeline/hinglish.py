"""Hindi words written in Devanagari -> Hinglish (Roman letters), one word for one word, so every word keeps its time on the video.

The AI model writes the natural spelling ("kya", "nahi", and English words back in English: "कंप्लीट" -> "complete"). Without it, a plain
letter-by-letter table is used, so the captions are never left in Devanagari.
"""
import json
import re

from . import ai_director, facts, schema

SCRIPT = re.compile("[ऀ-ॿ]")
BATCH = 120

SYSTEM = """You write spoken Hindi / Hinglish words in Roman letters, the way people in India type them in chat and on Instagram.
You get a JSON object of numbered words, in speaking order, from one talk. Return JSON {"words": {"0": "...", "1": "..."}} with exactly the same numbers.
Rules: one word in, one word out; never merge, split, add, drop or translate words.
A Hindi word stays Hindi, in Roman letters (क्या -> kya, नहीं -> nahi, बता -> bata, राशि -> raashi).
An English word that was written in Devanagari gets its English spelling (कंप्लीट -> complete, साइकल -> cycle).
Keep the punctuation; write । as a full stop."""

VOWELS = dict(zip("अआइईउऊऋएऐओऔऍऑ", "a aa i ee u oo ri e ai o au e o".split()))
SIGNS = dict(zip("ािीुूृेैोौॅॉ", "a i i u oo ri e ai o au e o".split()))
CONSONANTS = dict(zip("कखगघङचछजझञटठडढणतथदधनपफबभमयरलवशषसहळ",
                      "k kh g gh n ch chh j jh n t th d dh n t th d dh n p ph b bh m y r l v sh sh s h l".split()))
MARKS = {"ं": "n", "ँ": "n", "ः": "h", "।": ".", "॥": ".", "्": "", "़": ""}


def spell(word):
    """The plain table: a consonant has an "a" after it, except at the end of the word or before a vowel sign."""
    text = word.replace("़", "")
    out = []
    for i, c in enumerate(text):
        if c in CONSONANTS:
            out.append(CONSONANTS[c])
            after = text[i + 1:i + 2]
            if after in CONSONANTS or after in VOWELS or after in ("ं", "ँ", "ः"):
                out.append("a")
        else:
            out.append(VOWELS.get(c) or SIGNS.get(c) or MARKS.get(c, c))
    return SCRIPT.sub("", "".join(out))


def ask(batch, cfg, call):
    """{position in batch: Roman word} for the words the model answered properly; {} when it cannot be reached."""
    try:
        answer = json.loads(call(json.dumps({str(i): w for i, w in enumerate(batch)}, ensure_ascii=False), cfg, system=SYSTEM))
        words = answer.get("words", answer)
        return {int(k): v.strip() for k, v in words.items()
                if k.isdigit() and isinstance(v, str) and v.strip() and not SCRIPT.search(v) and len(v.split()) == 1}
    except Exception as e:  # the captions must still be made
        print(f"        Hinglish spelling: the AI could not be used ({e}); spelled letter by letter")
        return {}


def romanize(words, cfg=None, call=ai_director.call_api):
    """words: dicts with "text". The ones in Devanagari are rewritten in place; returns how many there were."""
    hindi = [w for w in words if SCRIPT.search(w["text"])]
    if not hindi:
        return 0
    if cfg is None:
        schema.load_env()
        cfg = schema.load_ai()
    for start in range(0, len(words), BATCH):
        part = words[start:start + BATCH]
        if not any(SCRIPT.search(w["text"]) for w in part):
            continue
        answers = ask([w["text"] for w in part], cfg, call) if cfg.get("enabled") else {}
        for i, w in enumerate(part):
            if SCRIPT.search(w["text"]):
                said = w["text"].strip(" .,!?।")
                figure = said in facts.NUMBERS or re.search(r"\d", w["text"])  # a figure is spelled letter by letter, never by the AI
                w["text"] = (None if figure else answers.get(i)) or spell(w["text"]) or w["text"]
    return len(hindi)
