"""The director's own graphics: a piece of HTML, CSS and SVG written for one line of one video.

It is checked before it is drawn. No scripts, nothing fetched from outside, and no figure or name on it that was not said.
The page puts it in its own shadow tree behind the presenter and drives its CSS animations frame by frame (see page.html).
"""
import difflib
import re
from html.parser import HTMLParser

SIZE = (1000, 540)
MOST = 20000  # characters
TAGS = {"div", "span", "b", "i", "em", "small", "strong", "br", "style", "svg", "g", "path", "rect", "circle", "ellipse", "line", "polyline", "polygon",
        "defs", "lineargradient", "radialgradient", "stop", "text", "tspan", "clippath", "mask", "filter", "fegaussianblur", "feoffset",
        "femerge", "femergenode", "fedropshadow"}
FORBIDDEN = re.compile(r"url\(\s*(?!['\"]?#)|@import|@font-face|https?:|javascript:|expression\(|\\[0-9a-f]{2}|content\s*:\s*(?!(''|\"\")\s*[;}!])", re.I)


class Reader(HTMLParser):
    def __init__(self):
        super().__init__()
        self.text, self.bad, self.style = [], "", False

    def handle_starttag(self, tag, attrs):
        if tag not in TAGS:
            self.bad = f"tag <{tag}>"
        for name, value in attrs:
            if name.startswith("on") or name in ("src", "srcset", "action", "formaction") or (name.endswith("href") and not str(value).startswith("#")):
                self.bad = f"attribute {name}"
        self.style = tag == "style"

    def handle_endtag(self, tag):
        self.style = False

    def handle_data(self, data):
        if not self.style:
            self.text.append(data)


def plain(text):
    return re.sub(r"[^\w%]", "", text.lower())


def check(html, said):
    """('', the words written on it) when the design may be drawn, else (why not, []). `said` are the words spoken on its line."""
    if not isinstance(html, str) or not html.strip():
        return "no html", []
    if len(html) > MOST:
        return "too long", []
    found = FORBIDDEN.search(html)
    if found:
        return f"not allowed: {found.group(0)[:30]}", []
    r = Reader()
    r.feed(html)
    r.close()
    if r.bad:
        return f"not allowed: {r.bad}", []
    words = {plain(w) for w in said}
    run = "".join(plain(w) for w in said)  # a figure the speech model split ("1" ".3") still counts as said
    for n, unit in re.findall(r"(\d+)\s*(lakh|crore)", " ".join(said).lower()):
        run += " " + str(int(n) * (100000 if unit == "lakh" else 10000000))  # "3 lakh" may be written 3,00,000
    shown, invented = [], []
    for raw in " ".join(r.text).split():
        t = plain(raw)
        if not t:
            continue
        shown.append(t)
        if any(c.isdigit() for c in t):  # a figure has to be one that was said; 1 and 100 are only units of measure
            if t not in words and t not in run and t not in ("1", "100"):
                invented.append(t)
        elif raw[:1].isupper() and not any(difflib.SequenceMatcher(None, t, w).ratio() >= .5 for w in words):  # a name has to sound like one
            invented.append(t)
    return (f"figures or names that were not said: {', '.join(invented[:4])}", []) if invented else ("", shown)
