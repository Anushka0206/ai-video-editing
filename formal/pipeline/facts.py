"""The numbers of a real estate talk: prices, sizes, BHK and distances. A person confirms them before a reel is rendered, and no part of
the app may rewrite them: speech-to-text can mishear a figure, and a wrong figure in a property ad is a legal problem."""
import hashlib
import re

# number words as speech-to-text writes them: English, Hinglish and Devanagari
NUMBERS = set("""one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen twenty thirty
forty fifty sixty seventy eighty ninety hundred thousand half quarter
ek do teen char chaar paanch panch chhe chhah saat aath nau das gyarah barah baarah terah chaudah pandrah solah satrah atharah unnis bees pachees pachis
tees paintees chalis chaalis paintalis pachas pachaas pachpan saath sattar pachattar assi pachasi nabbe sau hazaar hazar dedh dhai adhai sawa saadhe sadhe paune
एक दो तीन चार पांच पाँच छह छः सात आठ नौ दस ग्यारह बारह तेरह चौदह पंद्रह सोलह सत्रह अठारह उन्नीस बीस पच्चीस तीस पैंतीस चालीस पैंतालीस पचास पचपन साठ सत्तर
पचहत्तर अस्सी पचासी नब्बे सौ हज़ार हजार डेढ़ ढाई सवा साढ़े पौने""".split())
UNITS = dict(
    price="lakh lakhs lac laakh crore crores cr karod karor rupiya rupaya rupee rupees rupaye rupay rs inr thousand hazaar hazar emi लाख करोड़ करोड रुपये रुपए रुपया हज़ार हजार",
    size="sqft sq square sqyd sqm yard yards gaj feet foot ft yd mtr acre acres bigha marla meters2 स्क्वायर गज वर्ग फीट फुट एकड़ बीघा",
    bhk="bhk bedroom bedrooms बीएचके बेडरूम",
    distance="km kms kilometer kilometers kilometre kilometres meter meters metre metres minute minutes min mins किलोमीटर किमी मीटर मिनट",
)
UNITS = {kind: set(text.split()) for kind, text in UNITS.items()}


def _plain(word):
    return word.lower().strip(" .,!?;:\"'()।")


def _is_number(token):
    return bool(re.search(r"\d", token)) or token in NUMBERS


def find(words):
    """[{kind, text, first, last, at}] for every number that is said, named by the unit beside it."""
    said = [_plain(w.text) for w in words]
    out, used = [], -1
    for i, token in enumerate(said):
        if i <= used or not _is_number(token):
            continue
        j = i
        while j + 1 < len(said) and _is_number(said[j + 1]):
            j += 1
        kind, last = None, j
        for k in (j + 1, j + 2):  # "45 lakh", "1200 square feet", "do kilometre"
            if k < len(said):
                named = next((n for n, units in UNITS.items() if said[k] in units), None)
                if named and (kind is None or kind == named):
                    kind, last = named, k
        attached = re.sub(r"[\d.,₹]+", "", token)  # "2BHK", "45L", "₹45"
        if kind is None:
            kind = next((n for n, units in UNITS.items() if attached in units), "price" if "₹" in token or attached in ("l", "k") else None)
        if kind is None and i and said[i - 1] in UNITS["price"]:
            kind = "price"
        # a small spoken number with no unit is ordinary speech ("ek dum", "one more"); a figure in digits is always listed
        if kind is None and not re.search(r"\d", " ".join(said[i:j + 1])):
            continue
        out.append(dict(kind=(kind or "number").upper() if kind == "bhk" else kind or "number", text=" ".join(w.text for w in words[i:last + 1]).strip(" .,"),
                        first=i, last=last, at=round(words[i].start, 1)))
        used = last
    return out


def protected(words, i):
    """True for a word that is, or stands in, one of those figures: nothing may rewrite it."""
    return _is_number(_plain(words[i].text)) or any(f["first"] <= i <= f["last"] for f in find(words))


def key(found):
    """Names this exact list: a confirmation counts only for the figures that were shown."""
    return hashlib.sha1("|".join(f"{f['first']}:{f['text']}" for f in found).encode("utf-8")).hexdigest()[:10]
