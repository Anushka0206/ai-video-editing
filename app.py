"""Web page for the editor: put in a video, watch the steps, download the result.

  python app.py            then open http://127.0.0.1:8000
  python app.py --open     also opens the browser

It runs `run.py --mode scenes` for each upload. It listens on this computer only and needs no extra packages.
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, quote, urlparse

ROOT = Path(__file__).resolve().parent
PAGE = ROOT / "web" / "index.html"
UPLOADS = ROOT / "samples" / "uploads"
OUTPUT = ROOT / "output"
TYPES = {".mp4", ".mov", ".m4v", ".mkv", ".webm"}
MOST_BYTES = 2 * 1024 ** 3
STEP = re.compile(r"^\[\s*(\.\.\.|[\d.]+s)\s*\]\s*([1-7])\s")

job = None  # the running or last edit; one at a time, rendering needs all the memory
lock = threading.Lock()


def key_set():
    if os.environ.get("OPENROUTER_API_KEY", "").strip():
        return True
    env = ROOT / ".env"
    return env.exists() and bool(re.search(r"^OPENROUTER_API_KEY=[ \t]*\S", env.read_text(encoding="utf-8", errors="ignore"), re.M))


def problems():
    """What is missing before an edit can work."""
    out = [f"{name} is not installed or not on PATH" for name in ("ffmpeg", "ffprobe", "node") if not shutil.which(name)]
    if not (ROOT / "node_modules").exists():
        out.append("Graphics tools are not installed: run `npm ci` in the project folder")
    if not key_set():
        out.append("OPENROUTER_API_KEY is empty in .env, so the AI director cannot plan the edit")
    return out


PHOTOS = ROOT / "assets" / "broll"
KEYS = dict(coverr="COVERR_API_KEY", pexels="PEXELS_API_KEY", pixabay="PIXABAY_API_KEY", sarvam="SARVAM_API_KEY")  # free photo sites
PICTURES = (".jpg", ".jpeg", ".png", ".webp")


def has_key(name):
    if os.environ.get(name, "").strip():
        return True
    env = ROOT / ".env"
    return env.exists() and bool(re.search(rf"^{name}=[ \t]*\S", env.read_text(encoding="utf-8-sig", errors="ignore"), re.M))


def save_key(name, value):
    """Writes one line of .env; every other line stays byte for byte as it was."""
    env = ROOT / ".env"
    lines = env.read_bytes().splitlines(keepends=True) if env.exists() else []
    end = b"\r\n" if any(x.endswith(b"\r\n") for x in lines) else b"\n"
    at = next((i for i, x in enumerate(lines) if x.lstrip(b"\xef\xbb\xbf").startswith(name.encode() + b"=")), None)
    new = f"{name}={value}".encode() + end
    if at is None:
        if lines and not lines[-1].endswith(b"\n"):
            lines[-1] += end
        lines.append(new)
    else:
        lines[at] = (b"\xef\xbb\xbf" if lines[at].startswith(b"\xef\xbb\xbf") else b"") + new
    temp = env.with_name(".env.new")
    temp.write_bytes(b"".join(lines))
    os.replace(temp, env)
    os.environ[name] = value


def my_photos():
    return sorted(p.name for p in PHOTOS.iterdir() if p.is_file() and p.suffix.lower() in (*PICTURES, ".mp4", ".mov", ".webm")) if PHOTOS.is_dir() else []


def picture_ending(data):
    if data[4:8] == b"ftyp":
        return ".mov" if data[8:10] == b"qt" else ".mp4"
    if data[:4] == b"\x1aE\xdf\xa3":
        return ".webm"
    if data[:3] == b"\xff\xd8\xff":
        return ".jpg"
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        return ".png"
    return ".webp" if data[:4] == b"RIFF" and data[8:12] == b"WEBP" else None


def save_photo(name, data):
    """The file name is what the director reads, so it is made from the name the owner typed. Nothing is overwritten."""
    ending = picture_ending(data)
    if not ending:
        return None
    stem = re.sub(r"[^\w]+", "-", name.strip().lower()).strip("-")[:60] or "photo"
    PHOTOS.mkdir(parents=True, exist_ok=True)
    taken = {Path(x).stem.lower() for x in my_photos()}
    free = next(s for s in [stem, *(f"{stem}-{n}" for n in range(2, 1000))] if s not in taken)
    (PHOTOS / (free + ending)).write_bytes(data)
    return free + ending


def remove_photo(file):
    """Moved aside, not deleted."""
    if file not in my_photos():
        return False
    aside = PHOTOS / "rejected"
    aside.mkdir(exist_ok=True)
    os.replace(PHOTOS / file, aside / f"{time.strftime('%m%d-%H%M%S')}-{file}")
    return True


def videos():
    """Every finished video, newest first: {id: path}. Only these can be played or downloaded."""
    if not OUTPUT.exists():
        return {}
    found = [*OUTPUT.glob("*/final.mp4"), *OUTPUT.glob("*.mp4")]
    found.sort(key=lambda p: p.stat().st_mtime, reverse=True)
    return {p.relative_to(OUTPUT).as_posix(): p for p in found}


def title(path):
    return f"{path.parent.name}.mp4" if path.name == "final.mp4" else path.name


def follow(j):
    """Reads what the editor prints and keeps the job up to date."""
    buffer = b""
    while True:
        chunk = j["process"].stdout.read1(4096)
        buffer += chunk
        parts = re.split(rb"[\r\n]+", buffer)
        buffer = parts.pop() if chunk else b""
        for raw in parts:
            line = re.sub(r"sk-[A-Za-z0-9_-]{8,}", "sk-***", raw.decode("utf-8", "replace")).rstrip()
            if not line:
                continue
            m = STEP.match(line)
            if m:
                j["step"] = int(m.group(2))
                if m.group(1) != "...":
                    j["done"] = j["step"]
            elif line.startswith("QC:"):
                j["qc"] = line[3:].strip()
            elif line.startswith("WARNING:") and "absl" not in line:  # a library's own chatter is not a warning about the edit
                j["warning"] = line[8:].strip()
            elif line.startswith("CONFIRM:"):
                j["confirm"] = json.loads(line[8:])
            elif line.startswith("video:"):
                j["final"] = Path(line[6:].strip())
            j["log"] = (j["log"] + [line])[-150:]
        if not chunk:
            break
    code = j["process"].wait()
    final = j.get("final")
    if code == 0 and final and final.is_file():  # the first step also prints a "video:" line: an edit that stopped half way must never be shown as finished
        j.update(state="done", video=final.relative_to(OUTPUT).as_posix(), done=7)
    elif j["state"] != "cancelled" and str(j.get("qc", "")).startswith("FAILED") and final and final.is_file():
        # the video was made; only the quality check complained: show it, and say what the check found
        found = "; ".join(l.strip().lstrip("- ") for l in j["log"] if l.startswith("  - "))
        j.update(state="done", video=final.relative_to(OUTPUT).as_posix(), done=7, warning=f"The quality check found: {found or 'a problem'}. Watch the video before you post it.")
    elif code == 3 and j.get("confirm") and j["state"] != "cancelled":
        j["state"] = "confirm"  # the figures wait for the owner; nothing has been rendered
    elif j["state"] != "cancelled":
        error = next((l for l in reversed(j["log"]) if l.strip() and not l.startswith(("[", "video:", "sheet:"))), f"the editor stopped with code {code}")
        if "MemoryError" in error or "bad allocation" in error:
            error = "Not enough free memory. Close Chrome tabs and other programs, then try again."
        j.update(state="failed", error=error)
    j["ended"] = time.time()


def start(video, language, look="", extra=()):
    command = [sys.executable, str(ROOT / ("formal/run.py" if look == "formal" else "run.py")), "--mode", "scenes", "--video", str(video)]
    if language in ("en", "hi"):
        command += ["--language", language]
    if look in ("archway", "depth", "formal") or look in {p.stem for p in (ROOT / "scene_kit" / "styles").glob("*.json")}:
        command += ["--look", look]
    command += list(extra)
    env = {**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONUNBUFFERED": "1"}
    process = subprocess.Popen(command, cwd=ROOT, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    return dict(state="running", asked=(video, language, look), name=video.name, process=process, step=0, done=0, log=[], qc="", started=time.time())


def stop(j):
    """Stops the editor and the render programs it started."""
    if os.name == "nt":
        subprocess.run(["taskkill", "/PID", str(j["process"].pid), "/T", "/F"], capture_output=True)
    else:
        j["process"].terminate()


def status():
    if not job:
        return dict(state="idle")
    seconds = int(job.get("ended", time.time()) - job["started"])
    return {**{k: job.get(k) for k in ("state", "name", "step", "done", "qc", "video", "error", "warning", "confirm")}, "seconds": seconds, "log": job["log"][-60:]}


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def local(self):
        """Only a page on this computer may talk to the server (stops other websites from reaching it through the browser)."""
        port = self.server.server_address[1]
        allowed = {f"127.0.0.1:{port}", f"localhost:{port}"}
        origin = self.headers.get("Origin")
        return self.headers.get("Host") in allowed and (not origin or urlparse(origin).netloc in allowed)

    def send(self, code, body, kind="application/json"):
        data = body if isinstance(body, bytes) else json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if not self.local():
            return self.send(403, dict(error="not allowed"))
        url = urlparse(self.path)
        query = parse_qs(url.query)
        if url.path == "/":
            return self.send(200, PAGE.read_bytes(), "text/html; charset=utf-8")
        if url.path == "/api/status":
            return self.send(200, status())
        if url.path == "/api/health":
            return self.send(200, dict(problems=problems()))
        if url.path == "/api/photos":
            return self.send(200, dict(**{site: has_key(name) for site, name in KEYS.items()}, mine=my_photos()))
        if url.path == "/api/videos":
            return self.send(200, [dict(id=i, name=title(p), size=p.stat().st_size, made=p.stat().st_mtime) for i, p in videos().items()])
        if url.path == "/video":
            path = videos().get(query.get("id", [""])[0])
            return self.video(path, "download" in query) if path else self.send(404, dict(error="no such video"))
        self.send(404, dict(error="not found"))

    def video(self, path, download):
        """Sends a video, in pieces when the player asks for a part of it (needed to seek)."""
        size = path.stat().st_size
        first, last = 0, size - 1
        m = re.match(r"bytes=(\d*)-(\d*)$", self.headers.get("Range", ""))
        if m and any(m.groups()):
            if m.group(1):
                first, last = int(m.group(1)), min(last, int(m.group(2) or last))
            else:
                first = max(0, size - int(m.group(2)))
            if first > last:
                return self.send(416, dict(error="range outside the file"))
        else:
            m = None
        self.send_response(206 if m else 200)
        self.send_header("Content-Type", "video/mp4")
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Length", str(last - first + 1))
        if m:
            self.send_header("Content-Range", f"bytes {first}-{last}/{size}")
        if download:
            self.send_header("Content-Disposition", f"attachment; filename*=UTF-8''{quote(title(path))}")
        self.end_headers()
        try:
            with open(path, "rb") as f:
                f.seek(first)
                left = last - first + 1
                while left:
                    block = f.read(min(left, 1 << 20))
                    if not block:
                        break
                    self.wfile.write(block)
                    left -= len(block)
        except (ConnectionError, TimeoutError):
            pass  # the player moved to another part of the video

    def confirm(self):
        """The owner has checked the figures: the same video goes on, with their corrections."""
        global job
        size = int(self.headers.get("Content-Length") or 0)
        if not job or job["state"] != "confirm" or not 0 < size <= 20000:
            return self.send(409, dict(error="Nothing is waiting to be confirmed"))
        try:
            changed = json.loads(self.rfile.read(size).decode("utf-8"))["changed"]
            UPLOADS.mkdir(parents=True, exist_ok=True)
            fixes = UPLOADS / "confirmed_figures.json"
            fixes.write_text(json.dumps(changed, ensure_ascii=False), encoding="utf-8")
        except (ValueError, KeyError, TypeError):
            return self.send(400, dict(error="The corrections could not be read"))
        job = start(*job["asked"], extra=["--facts-ok", job["confirm"]["key"], "--fix-figures", str(fixes)])
        threading.Thread(target=follow, args=(job,), daemon=True).start()
        self.send(200, status())

    def do_POST(self):
        global job
        # X-App cannot be added by another website without a permission this server never gives
        if not self.local() or self.headers.get("X-App") != "1":
            return self.send(403, dict(error="not allowed"))
        url = urlparse(self.path)
        if url.path == "/api/cancel":
            if job and job["state"] == "running":
                job["state"] = "cancelled"
                stop(job)
            return self.send(200, status())
        query = parse_qs(url.query)
        if url.path == "/api/confirm":
            return self.confirm()
        if url.path in ("/api/photokey", "/api/photo", "/api/photoremove"):
            return self.photos(url.path, query)
        if url.path != "/api/upload":
            return self.send(404, dict(error="not found"))
        given = Path(query.get("name", ["video.mp4"])[0].replace("\\", "/")).name
        ending = Path(given).suffix.lower()
        size = int(self.headers.get("Content-Length") or 0)
        if ending not in TYPES:
            return self.refuse(400, f"Use a video file ({', '.join(sorted(TYPES))})")
        if not 0 < size <= MOST_BYTES:
            return self.refuse(400, "The file is empty or larger than 2 GB")
        if not lock.acquire(blocking=False):
            return self.refuse(409, "Another video is being uploaded or edited")
        try:
            if job and job["state"] == "running":
                return self.refuse(409, "Another video is being edited. Wait for it or cancel it")
            stem = re.sub(r"[^A-Za-z0-9_-]+", "-", Path(given).stem).strip("-")[:30] or "video"
            UPLOADS.mkdir(parents=True, exist_ok=True)
            video = UPLOADS / f"{stem}-{time.strftime('%m%d-%H%M%S')}{ending}"
            left = size
            with open(video, "wb") as f:
                while left:
                    block = self.rfile.read(min(left, 1 << 20))
                    if not block:
                        break
                    f.write(block)
                    left -= len(block)
            if left:
                video.unlink()
                return self.send(400, dict(error="The upload stopped before the end"))
            job = start(video, query.get("language", [""])[0], query.get("style", [""])[0])
            threading.Thread(target=follow, args=(job,), daemon=True).start()
            self.send(200, status())
        finally:
            lock.release()

    def photos(self, path, query):
        size = int(self.headers.get("Content-Length") or 0)
        if path == "/api/photoremove":
            return self.send(200, dict(mine=my_photos())) if remove_photo(query.get("file", [""])[0]) else self.send(404, dict(error="No such photo"))
        if path == "/api/photokey":
            name = KEYS.get(query.get("site", [""])[0])
            if not name or not 0 < size <= 200:
                return self.refuse(400, "Paste the key from the site")
            value = self.rfile.read(size).decode("ascii", errors="ignore").strip()
            if not re.fullmatch(r"[A-Za-z0-9_-]{20,120}", value):
                return self.send(400, dict(error="That does not look like a key: copy the whole key from the site"))
            save_key(name, value)
            return self.send(200, dict(saved=True))  # the key is never sent back
        if not 0 < size <= 100 * 1024 ** 2:
            return self.refuse(400, "A photo or clip must be under 100 MB")
        saved = save_photo(query.get("name", [""])[0], self.rfile.read(size))
        return self.send(200, dict(saved=saved, mine=my_photos())) if saved else self.send(400, dict(error="Use a JPG, PNG or WEBP photo, or an MP4, MOV or WEBM clip"))

    def refuse(self, code, message):
        """An answer before the file is read: the connection is closed so the rest is not taken for a new request."""
        self.close_connection = True
        self.send(code, dict(error=message))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8000)
    ap.add_argument("--open", action="store_true", help="open the page in the browser")
    a = ap.parse_args()
    server = ThreadingHTTPServer(("127.0.0.1", a.port), Handler)
    address = f"http://127.0.0.1:{a.port}"
    print(f"Video editor is running: {address}\nKeep this window open. Ctrl+C stops it.", flush=True)
    for p in problems():
        print("  missing:", p)
    if a.open:
        threading.Timer(.5, webbrowser.open, [address]).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        if job and job["state"] == "running":
            stop(job)


if __name__ == "__main__":
    main()
