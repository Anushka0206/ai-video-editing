"""B-roll: a real picture of what is being talked about (a person, a place, a thing, a moment), shown as a card while the speaker stays on screen.

A picture comes from, in this order:
  1. assets/broll/<name>.jpg|png|webp   your own files ("sylvester-stallone.jpg", "boxing-ring.png")
  2. assets/broll/cache/                 pictures fetched before
  3. Wikipedia                           for a name: the picture of its article, only when freely licensed
  4. Pexels                              stock photos, when PEXELS_API_KEY is in .env (free key: pexels.com/api)
  5. Wikimedia Commons search            free photos, no key needed
Only the subject or search words are sent out. Switch the web off with "fetch": false in config/broll.json.
Try it by hand: python tools/broll.py "boxing ring"."""
import json
import os
import re
import subprocess
import time
import urllib.parse
import urllib.request

from .rulebook import norm
from .schema import ROOT, read_json, write_json

FOLDER = ROOT / "assets" / "broll"
CACHE = FOLDER / "cache"
CONFIG = ROOT / "config" / "broll.json"
KINDS = (".jpg", ".jpeg", ".png", ".webp")
API = "https://en.wikipedia.org/w/api.php?"
AGENT = {"User-Agent": "ai-video-editor/1.0"}
FREE = re.compile(r"^(cc[ -]?(by|0|zero)|public domain|pd\b|no restrictions|attribution|godl)", re.I)
COMMONS = "https://commons.wikimedia.org/w/api.php?"
PEXELS = "https://api.pexels.com/v1/search?"
MOST, GAP = 8, 2.5  # pictures in one video, seconds between two


def library(endings, said):
    """The first checked stock file (assets/broll/library/index.json) one of whose words is said. Each was looked at once by a person,
    so it shows what it says, which a search result may not."""
    folder = FOLDER / "library"
    if not (folder / "index.json").is_file():
        return None
    single = lambda t: " " + " ".join(w.rstrip("s") if len(w) > 3 else w for w in norm_words(t).split()) + " "  # 'floor plans' is a floor plan
    said = single(said)
    found = [(len(w), folder / name) for name, item in read_json(folder / "index.json").items() for w in item["words"]
             if single(w) in said and name.endswith(endings) and (folder / name).is_file()]
    return max(found, key=lambda f: f[0])[1] if found else None  # the longest phrase that fits is the closest one


def library_shows():
    index = FOLDER / "library" / "index.json"
    return [item["shows"] + " (ask for: " + item["words"][0] + ")" for item in read_json(index).values()] if index.is_file() else []


def config():
    return {"fetch": True, **(read_json(CONFIG) if CONFIG.exists() else {})}


def slug(text):
    return re.sub(r"[^\w]+", "-", text.strip().lower()).strip("-")[:60]


OWNER_ONLY = False  # set for a property ad (scene_video): its rooms and amenities are shown only with the owner's own files
PROPERTY = """bedroom bedrooms kitchen bathroom washroom toilet balcony terrace dining lobby entrance parking garden lawn pool gym clubhouse amenity amenities
interior interiors room rooms exterior elevation facade apartment apartments flat flats villa villas house houses home homes tower building property
project township kamra rasoi ghar buildings towers apartments skyline skyscraper skyscrapers cityscape society societies""".split() + ["living room", "drawing room", "club house", "play area", "floor plan", "sample flat"]


def refused(subject, query=""):
    """True when no picture from outside may stand for this: the property's own rooms and places a web picture gets wrong
    (config/broll.json "never"). The owner's own file is still used."""
    said = f" {norm_words(subject)} {norm_words(query)} "
    return any(f" {norm_words(n)} " in said for n in [*config().get("never", []), *(PROPERTY if OWNER_ONLY else [])])


def norm_words(text):
    return " ".join(re.findall(r"[a-z0-9]+", str(text).lower()))


def own_files():
    """{'sylvester stallone': path} for the files the user put in assets/broll."""
    if not FOLDER.is_dir():
        return {}
    return {p.stem.lower().replace("-", " ").replace("_", " "): p for p in sorted(FOLDER.iterdir()) if p.suffix.lower() in KINDS}


def named_in(words):
    """(word, subject) for every spoken name that has a file of its own, and for names written with capitals ('Sylvester Stallone')."""
    said = [norm(w.text) for w in words]
    out = []
    for name in own_files():
        parts = [norm(x) for x in name.split()]
        whole = [(i, name) for i in range(len(said) - len(parts) + 1) if said[i:i + len(parts)] == parts]
        out += whole or [(i, name) for i, s in enumerate(said) if len(s) >= 4 and s in parts][:1]  # "office desk" is meant when "office" is said
    i = 0
    while i < len(words):
        run = []
        while i + len(run) < len(words):
            t = words[i + len(run)].text
            if not re.match(r"[A-Z][a-z]+", t) or t.lower().startswith(("i'", "the", "and", "but", "so", "yeah")):
                break
            run.append(t.strip(".,!?;:\"'"))
            if t[-1] in ".,!?;:":
                break
        if len(run) >= 2:
            out.append((i, " ".join(run)))
        i += max(1, len(run))
    return out


def choose(wanted, words):
    """wanted: [dict(word, subject, query, kind)] from the AI and the rules. Keeps a few, well apart, each subject once."""
    out, seen, last = [], set(), -GAP
    for w in sorted(wanted, key=lambda w: w["word"]):
        subject = " ".join(str(w["subject"]).split())[:60]
        key, i = slug(subject), w["word"]
        if not key or not 0 <= i < len(words) or any(key in k or k in key for k in seen) or words[i].start - last < GAP:
            continue
        out.append(dict(word=i, subject=subject, query=" ".join(str(w.get("query") or "").split())[:60], kind="photo" if w.get("kind") == "photo" else "name"))
        seen.add(key)
        last = words[i].start
    return out[:MOST]


def get(url, headers=None):
    with urllib.request.urlopen(urllib.request.Request(url, headers={**AGENT, **(headers or {})}), timeout=20) as r:
        return r.read(12_000_000)


def ask(**query):
    pages = json.loads(get(API + urllib.parse.urlencode(dict(action="query", format="json", redirects=1, **query))))["query"]["pages"]
    return next(iter(pages.values()))


def from_web(subject):
    """(picture bytes, file ending, credit) or None."""
    name = ask(titles=subject, prop="pageimages", piprop="name").get("pageimage")
    if not name:
        return None
    page = ask(titles="File:" + name, prop="imageinfo", iiprop="url|extmetadata|mime", iiurlwidth=1280)
    if page.get("imagerepository") != "shared":  # a file held by Wikipedia itself is usually not free (posters, film stills)
        return None
    info = page["imageinfo"][0]
    meta = {k: re.sub(r"<[^>]+>", "", str(v.get("value", ""))).strip() for k, v in info.get("extmetadata", {}).items()}
    licence, url = meta.get("LicenseShortName", ""), info.get("thumburl") or info["url"]
    ending = "." + url.split("?")[0].rsplit(".", 1)[-1].lower()
    if not FREE.match(licence) or ending not in KINDS:
        return None
    author = " ".join(meta.get("Artist", "").split())[:40] or "Wikimedia Commons"
    return get(url), ending, dict(subject=subject, author=author, licence=licence, page=info.get("descriptionurl", ""))


def from_pexels(query):
    """Stock photo. Needs PEXELS_API_KEY; None without it."""
    key = os.environ.get("PEXELS_API_KEY", "").strip()
    if not key:
        return None
    found = json.loads(get(PEXELS + urllib.parse.urlencode(dict(query=query, per_page=5, orientation="landscape")), {"Authorization": key}))["photos"]
    if not found:
        return None
    p = found[0]
    return get(p["src"]["large"]), ".jpg", dict(subject=query, author=str(p.get("photographer", "Pexels"))[:40], licence="Pexels", page=p.get("url", ""))


def from_pixabay(query):
    """Stock photo. Needs PIXABAY_API_KEY (free); None without it."""
    key = os.environ.get("PIXABAY_API_KEY", "").strip()
    if not key:
        return None
    q = dict(key=key, q=query, image_type="photo", orientation="horizontal", safesearch="true", per_page=5)
    found = json.loads(get("https://pixabay.com/api/?" + urllib.parse.urlencode(q)))["hits"]
    if not found:
        return None
    p = found[0]
    return get(p["largeImageURL"]), ".jpg", dict(subject=query, author=str(p.get("user", "Pixabay"))[:40], licence="Pixabay", page=p.get("pageURL", ""))


def from_openverse(query):
    """Freely licensed photographs from many sites. No key; a few requests a minute and a daily limit."""
    q = dict(q=query, license_type="commercial", category="photograph", page_size=12)
    found = json.loads(get("https://api.openverse.org/v1/images/?" + urllib.parse.urlencode(q)))["results"]
    words = re.findall(r"[a-z]{3,}", query.lower())
    for p in found:
        title = str(p.get("title") or "").lower()
        about = title + " " + " ".join(str(x.get("name", "")) for x in p.get("tags") or []).lower()
        if re.search(r"\b(dog|dogs|puppy|canine|breed|kennel|paws|hound)\b", about) and not {"dog", "dogs", "puppy"} & set(words):
            continue
        wide = (p.get("width") or 0) >= 700 and (p.get("width") or 0) >= .9 * (p.get("height") or 1)
        if not wide or not all(w in about for w in words) or not any(w in title for w in words) or wrong_kind(f"{about} {p.get('creator', '')}", query):
            continue  # a picture that does not say it shows this is worse than no picture
        try:
            data = get(p["url"])
        except OSError:
            continue  # the site that holds it is down: the next one
        ending = ".png" if data[:4] == b"\x89PNG" else ".jpg" if data[:2] == b"\xff\xd8" else None
        if ending:
            licence = ("CC " + p["license"].upper() + " " + str(p.get("license_version") or "")).strip()
            return data, ending, dict(subject=query, author=str(p.get("creator") or "Openverse")[:40], licence=licence, page=p.get("foreign_landing_url", ""))
    return None


def shows(words, about):
    """A two-word subject must be said as a phrase: 'business deal' is not 'Deal Business Park'."""
    if "geograph" in about:  # a survey of places; its pictures are of the place, whatever the name says
        return False
    if len(words) < 2:
        return all(w in about for w in words)
    return bool(re.search(r"(?:\W+\w+){0,2}?\W+".join(re.escape(w) for w in words), about))


def from_commons(query):
    """The first freely licensed photograph that a search on Wikimedia Commons gives."""
    q = dict(action="query", format="json", generator="search", gsrsearch=query + " filetype:bitmap", gsrnamespace=6, gsrlimit=10,
             prop="imageinfo", iiprop="url|extmetadata|mime|size", iiurlwidth=1280)
    answer = json.loads(get(COMMONS + urllib.parse.urlencode(q)))
    if "error" in answer:  # "search is too busy" comes as an answer, not as a failure
        raise OSError(answer["error"].get("info", "search failed"))
    pages = answer.get("query", {}).get("pages", {})
    for page in sorted(pages.values(), key=lambda p: p.get("index", 99)):
        info = page["imageinfo"][0]
        about = " ".join([page.get("title", ""), str(info.get("extmetadata", {}).get("ImageDescription", {}).get("value", ""))]).lower()
        words, title = re.findall(r"[a-z]{3,}", query.lower()), page.get("title", "").lower()
        if re.search(r"\b(dog|dogs|puppy|canine|breed|kennel|paws|hound)\b", about) and not {"dog", "dogs", "puppy"} & set(words):
            continue
        if not shows(words, about + " " + str(info.get("descriptionurl", "")).lower()) or not any(w in title for w in words):
            continue  # a picture that does not say it shows this is worse than no picture
        meta = {k: re.sub(r"<[^>]+>", "", str(v.get("value", ""))).strip() for k, v in info.get("extmetadata", {}).items()}
        url = info.get("thumburl") or info["url"]
        ending = "." + url.split("?")[0].rsplit(".", 1)[-1].lower()
        wide = info.get("width", 0) >= 800 and info.get("width", 0) >= .9 * info.get("height", 1)  # no scans of pages, no slivers
        if info.get("mime") in ("image/jpeg", "image/png") and wide and FREE.match(meta.get("LicenseShortName", "")) and ending in KINDS:
            author = " ".join(meta.get("Artist", "").split())[:40] or "Wikimedia Commons"
            return get(url), ending, dict(subject=query, author=author, licence=meta["LicenseShortName"], page=info.get("descriptionurl", ""))
    return None


def sources(kind):
    """A name is looked up as an article first; a thing or a moment is searched as a photograph."""
    stock = (from_pexels, from_pixabay, from_openverse, from_commons)
    return (from_web, *stock) if kind == "name" else stock


def is_code(data):
    """True for a picture with a QR code in it: whoever scans it in the reel goes wherever a stranger pointed it."""
    import cv2
    import numpy as np
    picture = cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_GRAYSCALE)
    return picture is not None and bool(cv2.QRCodeDetector().detect(picture)[0])


OFFICIAL = re.compile(r"white ?house|government|senat|congress|president|minister|governor|embassy|army|navy|air ?force|military|soldier|police|sheriff|election|campaign rally|iaea|united nations|ambassador|delegation|commissioner|department of|missing (child|person)", re.I)


def wrong_kind(about, asked):
    """An official or news archive picture offered for an everyday thing ('business owner' gave a White House meeting)."""
    return bool(OFFICIAL.search(about)) and not OFFICIAL.search(asked)


SCREENS = re.compile(r"screen ?shot|wordpress|infographic|clip ?art|diagram|\blogo\b|poster|document|scan|flyer|\balert\b|notice", re.I)
TOO_WIDE = {"owner", "people", "person", "work", "team", "business", "meeting", "dashboard", "screen", "lifestyle", "living", "experience", "site", "plan", "home"}  # searched alone these give any picture at all


def flat_page(data):
    """A screenshot, a document or a chart rather than a photograph: large flat white areas."""
    import cv2
    import numpy as np
    img = cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_COLOR)
    if img is None:
        return False
    small = cv2.resize(img, (96, 96), interpolation=cv2.INTER_AREA)
    return float((small.min(axis=2) > 232).mean()) > .38


PEOPLE = {"owner", "person", "people", "team", "client", "clients", "customer", "customers", "man", "woman", "founder", "student", "students", "worker", "employee", "editor", "creator"}


def no_face(data, asked):
    """A picture offered for a person in which nobody is seen ('business owner' gave a small aeroplane)."""
    if not PEOPLE & set(re.findall(r"[a-z]+", asked.lower())):
        return False
    import cv2
    import numpy as np
    img = cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_GRAYSCALE)
    if img is None:
        return False
    k = 640 / max(img.shape)
    img = cv2.resize(img, None, fx=k, fy=k, interpolation=cv2.INTER_AREA)
    found = [cv2.CascadeClassifier(cv2.data.haarcascades + name).detectMultiScale(img, 1.1, 5, minSize=(28, 28)) for name in ("haarcascade_frontalface_default.xml", "haarcascade_profileface.xml")]
    return not any(len(x) for x in found)


STOCK = CACHE.parent / "stock"  # a few photos looked over by eye, for the moments nothing in the words names: always there, offline too
CLOSED, SPENT, BUDGET = set(), [0.0], 90.0  # sites that refused us in this run; seconds spent searching and the most a video may spend


TRIES, SKIP = 3, set()  # clips the AI turned down in this run are not fetched again
SHOWN = CACHE.parent / "shown.json"  # the stock clips of the last videos, by the site's own id
BEFORE, NOW = set(), set()


def remember_videos(video):
    """Called once per render: what the last three other videos showed."""
    old = read_json(SHOWN) if SHOWN.exists() else {}
    BEFORE.clear(), NOW.clear()
    BEFORE.update(i for name, ids in list(old.items())[-3:] if name != video for i in ids)


def keep_shown(video):
    old = read_json(SHOWN) if SHOWN.exists() else {}
    old.pop(video, None)
    SHOWN.parent.mkdir(parents=True, exist_ok=True)
    write_json(SHOWN, dict(list({**old, video: sorted(NOW)}.items())[-10:]))


VERIFY = None  # picture_check.checker(...) when an AI may look: what it rejects is not used


def _checked(path, subject):
    """A stock picture or clip the AI has looked at. The owner's own files are never questioned."""
    if VERIFY is None or path is None or path in {*own_files().values(), *own_clips().values()}:
        return True
    return VERIFY(path, subject)


def find(subject, fetch=None, query="", kind="name"):
    """(path, credit line, note), the picture looked at by the AI first."""
    path, credit, note = _find(subject, fetch, query, kind)
    if not _checked(path, subject):
        return None, "", f"the picture found for {subject} did not show it, so none is used"
    return path, credit, note


def _find(subject, fetch=None, query="", kind="name"):
    """(path, credit line, note). path is None when there is no usable picture; a network problem never stops the render."""
    key, search = slug(subject), query or subject
    mine = own_files().get(key.replace("-", " "))  # the owner's own picture beats every other one
    if mine:
        return mine, "", None
    if refused(subject, query):
        return None, "", f"no outside picture for {subject}; put {key}.jpg in assets/broll to show your own"
    if kind != "name":
        picture = library(KINDS, f"{subject} . {query}")
        if picture:
            return picture, "", None
        film = library(CLIPS, f"{subject} . {query}")
        if film:  # a still from the checked clip
            shot = CACHE / f"{film.stem}-still.jpg"
            CACHE.mkdir(parents=True, exist_ok=True)
            if not shot.exists():
                subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-ss", "2", "-i", str(film), "-frames:v", "1", str(shot)], check=False)
            if shot.exists():
                return shot, "", None
    for p in STOCK.glob(f"{key}.*") if STOCK.is_dir() and kind != "name" else []:
        if p.suffix in KINDS:
            c = read_json(STOCK / f"{key}.json") if (STOCK / f"{key}.json").exists() else {}
            return p, f"{c['author']} · {c['licence']}" if c.get("author") else "", None
    for p in CACHE.glob(f"{key}.*") if CACHE.is_dir() else []:
        if p.suffix in KINDS:
            if is_code(p.read_bytes()):
                p.unlink()  # fetched before this was checked
                continue
            c = read_json(CACHE / f"{key}.json") if (CACHE / f"{key}.json").exists() else {}
            if kind != "name" and wrong_kind(f"{c.get('author', '')} {c.get('page', '')}", search):
                continue  # fetched before such pictures were refused
            if kind != "name" and (SCREENS.search(str(c.get("page", ""))) or flat_page(p.read_bytes()) or no_face(p.read_bytes(), search)):
                continue
            return p, f"{c['author']} · {c['licence']}" if c else "", None
    clip = CACHE / f"{key}.mp4"
    if kind != "name" and clip.exists():  # a clip of this is here already: a still from it beats a new search
        shot = CACHE / f"{key}.jpg"
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-ss", "2", "-i", str(clip), "-frames:v", "1", str(shot)], check=False)
        if shot.exists():
            return shot, "", None
    if not (config()["fetch"] if fetch is None else fetch):
        return None, "", f"no picture of {subject} in assets/broll (web search is off)"
    found, problem = None, ""
    began = time.monotonic()
    for source in sources(kind):
        if source.__name__ in CLOSED or SPENT[0] + time.monotonic() - began > BUDGET:
            continue
        asks = [subject] if source is from_web else list(dict.fromkeys([search, subject]))  # long search words find nothing: then the short label
        last = subject.split()[-1] if subject.split() else ""
        if kind != "name" and source is not from_web and len(subject.split()) > 1 and len(last) >= 5 and last.lower() not in TOO_WIDE:
            asks.append(last)  # "CRM dashboard" finds nothing: "dashboard" does. Never for a person or a brand, whose picture must be the right one
        for attempt, text in enumerate(asks + asks):
            try:
                found = source(text)
            except (OSError, ValueError, KeyError, IndexError, StopIteration, TypeError) as e:
                problem = f" ({e or type(e).__name__})"
                if getattr(e, "code", None) in (401, 403, 429):  # it will not answer again soon: waiting and asking again only loses time
                    CLOSED.add(source.__name__)
                    break
                if SPENT[0] + time.monotonic() - began > BUDGET:
                    break
                time.sleep(2 + 3 * attempt)  # busy: wait and ask again
            if found and is_code(found[0]):
                found, problem = None, " (only a picture with a QR code)"
                break  # this site would answer the same again: the next one
            if found and kind != "name" and (flat_page(found[0]) or no_face(found[0], text) or SCREENS.search(str(found[2].get("page", ""))) or wrong_kind(f"{found[2].get('author', '')} {found[2].get('page', '')}", text)):
                found = None  # not a photograph
            if found:
                break
        if found:
            break
    SPENT[0] += time.monotonic() - began
    if not found:
        return None, "", f"no free picture found for {subject}{problem}; put {key}.jpg in assets/broll to show your own"
    data, ending, credit = found
    CACHE.mkdir(parents=True, exist_ok=True)
    (CACHE / (key + ending)).write_bytes(data)
    write_json(CACHE / f"{key}.json", credit)
    return CACHE / (key + ending), f"{credit['author']} · {credit['licence']}", None


CLIPS = (".mp4", ".mov", ".webm")
COVERR = "https://api.coverr.co/videos?"
MOST_CLIP = 80 * 1024 ** 2


def own_clips():
    """{'swimming pool': path} for the video clips the user put in assets/broll."""
    if not FOLDER.is_dir():
        return {}
    return {p.stem.lower().replace("-", " ").replace("_", " "): p for p in sorted(FOLDER.iterdir()) if p.suffix.lower() in CLIPS}


def from_coverr(query, taken=()):
    """(video bytes, credit) or None. Free clips only, an upright one first. Needs COVERR_API_KEY."""
    key = os.environ.get("COVERR_API_KEY", "").strip()
    if not key:
        return None
    q = dict(query=query, page_size=20, urls="true", filter="is_premium:false")
    found = json.loads(get(COVERR + urllib.parse.urlencode(q), {"x-api-key": key}))["hits"]
    words = set(re.findall(r"[a-z]{3,}", query.lower()))
    about = lambda v: " ".join([str(v.get("title", "")), str(v.get("description", "")), *map(str, v.get("tags") or [])]).lower()
    good = [v for v in found if v.get("id") not in taken and not v.get("is_premium") and float(v.get("duration") or 0) >= 2
            and (v.get("urls") or {}).get("mp4") and all(x in about(v) for x in words)
            and (re.findall(r"[a-z]{3,}", query.lower()) or [""])[-1] in str(v.get("title", "")).lower()]  # the main word in the title: tags alone gave a drink can for 'city skyline'  # one shared word is not enough: 'floor plan' gave a tennis court
    if not good:
        return None
    v = sorted(good, key=lambda v: not v.get("is_vertical"))[0]
    with urllib.request.urlopen(urllib.request.Request(v["urls"]["mp4"], headers=AGENT), timeout=60) as r:
        data = r.read(MOST_CLIP + 1)
    if not 1000 < len(data) <= MOST_CLIP:
        return None
    return data, dict(subject=query, author="Coverr", licence="Coverr", page=f"https://coverr.co/videos/{v['id']}", id=v.get("id"))


def from_pixabay_video(query, taken=()):
    """(video bytes, credit) or None. Needs PIXABAY_API_KEY, the same one its photos use."""
    key = os.environ.get("PIXABAY_API_KEY", "").strip()
    if not key:
        return None
    q = dict(key=key, q=query[:100], safesearch="true", per_page=20)
    found = json.loads(get("https://pixabay.com/api/videos/?" + urllib.parse.urlencode(q)))["hits"]
    words = set(re.findall(r"[a-z]{3,}", query.lower()))
    good = [v for v in found if f"px{v.get('id')}" not in taken and float(v.get("duration") or 0) >= 2
            and (v.get("videos") or {}).get("medium", {}).get("url") and all(x in str(v.get("tags", "")).lower() for x in words)]
    if not good:
        return None
    upright = lambda v: v["videos"]["medium"].get("height", 0) > v["videos"]["medium"].get("width", 0)
    v = sorted(good, key=lambda v: not upright(v))[0]
    with urllib.request.urlopen(urllib.request.Request(v["videos"]["medium"]["url"], headers=AGENT), timeout=60) as r:
        data = r.read(MOST_CLIP + 1)
    if not 1000 < len(data) <= MOST_CLIP:
        return None
    return data, dict(subject=query, author=str(v.get("user", "Pixabay"))[:40], licence="Pixabay", page=v.get("pageURL", ""), id=f"px{v.get('id')}")


def find_clip(subject, fetch=None, query="", kind="name"):
    """(path, note), the clip looked at by the AI first."""
    for _ in range(TRIES):
        path, note = _find_clip(subject, fetch, query, kind)
        sidecar = CACHE / f"{path.stem}.clip.json" if path is not None and path.parent == CACHE else None
        ident = read_json(sidecar).get("id") if sidecar and sidecar.exists() else None
        if ident not in BEFORE and _checked(path, subject) or path is None:
            NOW.update([ident] if ident else [])
            return path, note
        if path.parent != CACHE:  # a clip from the checked library: there is no next one to fetch
            break
        credit = CACHE / f"{path.stem}.clip.json"
        if credit.exists():
            SKIP.add(read_json(credit).get("id"))
            credit.unlink()
        path.unlink(missing_ok=True)
    return None, f"no clip found for {subject} showed it, so none is used"


def _find_clip(subject, fetch=None, query="", kind="name"):
    """(path, note). A video for this subject: the owner's own clip, one fetched before, or a free one from Coverr or Pixabay. A problem never stops the render."""
    key, search = slug(subject), query or subject
    said = set(re.findall(r"[a-z]+", f"{subject} {query}".lower()))
    mine = own_clips()
    hit = mine.get(key.replace("-", " ")) or next((p for name, p in mine.items() if set(name.split()) <= said), None)
    if hit:
        return hit, None
    if kind == "name" or refused(subject, query):  # a person, a brand or the property itself: a stock clip would show the wrong one
        return None, None
    checked = library(CLIPS, f"{subject} . {query}")
    if checked:
        return checked, None
    for p in CACHE.glob(f"{key}.*") if CACHE.is_dir() else []:
        if p.suffix in CLIPS:
            return p, None
    if not (config()["fetch"] if fetch is None else fetch):
        return None, None
    taken = {read_json(p).get("id") for p in CACHE.glob("*.clip.json")} if CACHE.is_dir() else set()
    taken |= SKIP
    found, note = None, None
    for site, source in (("Coverr", from_coverr), ("Pixabay", from_pixabay_video)):
        if site in CLOSED:
            continue
        try:
            found = source(search, taken) or (source(subject, taken) if subject != search else None)
        except (OSError, ValueError, KeyError, TypeError) as e:
            if getattr(e, "code", None) in (401, 403, 429):
                CLOSED.add(site)
            note = f"{site} did not answer for {subject} ({getattr(e, 'code', None) or type(e).__name__})"
        if found:
            break
    if not found:
        return None, note
    data, credit = found
    CACHE.mkdir(parents=True, exist_ok=True)
    (CACHE / f"{key}.mp4").write_bytes(data)
    write_json(CACHE / f"{key}.clip.json", credit)
    return CACHE / f"{key}.mp4", None


def place(head, H, least=420):
    """Where the card goes so the face stays free: above the hair when there is room, else under the chin. None when neither fits."""
    hh = head["chin"] - head["top"]
    hair = head["top"] - .45 * hh
    if hair - 170 >= least:
        return dict(x=190, y=150, w=700, h=round(min(540, hair - 170)), band=None)
    y = round(head["chin"] + 50)
    bottom = min(1440, round(.75 * H))  # the Reels safe line; the captions keep their own strip under the card
    y = round(head["chin"] + 30)
    h = min(520, bottom - 224 - y)  # the words keep their own strip under the card
    if h < 240:
        return None
    return dict(x=170, y=y, w=740, h=h, band=[y + h + 14, bottom])
