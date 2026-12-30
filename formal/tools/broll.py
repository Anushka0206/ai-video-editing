"""B-roll by hand: fetch, list or remove the pictures the editor shows as cards.

  python tools/broll.py "boxing ring"                 find a photo for a thing or a moment
  python tools/broll.py "Sylvester Stallone" --name   find the picture of a named person, place or brand
  python tools/broll.py --list                        what is in assets/broll and its cache
  python tools/broll.py --remove "boxing ring"        forget a fetched picture (the next render looks again)
Your own file always wins: put assets/broll/boxing-ring.jpg there and it is used instead."""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pipeline import broll, schema  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("subject", nargs="?")
    ap.add_argument("--name", action="store_true", help="a specific person, place, film or brand: its encyclopedia picture is tried first")
    ap.add_argument("--query", default="", help="other search words than the subject")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--remove", metavar="SUBJECT")
    a = ap.parse_args()
    schema.load_env()
    if a.list:
        for name, p in broll.own_files().items():
            print(f"yours    {name:<30} {p.name}")
        for p in sorted(broll.CACHE.glob("*")) if broll.CACHE.is_dir() else []:
            if p.suffix in broll.KINDS:
                c = schema.read_json(p.with_suffix(".json")) if p.with_suffix(".json").exists() else {}
                print(f"fetched  {p.stem:<30} {c.get('author', '')} · {c.get('licence', '')}")
        return 0
    if a.remove:
        gone = [p.unlink() or p.name for p in broll.CACHE.glob(broll.slug(a.remove) + ".*")] if broll.CACHE.is_dir() else []
        print("removed: " + ", ".join(gone) if gone else "nothing fetched under that name")
        return 0
    if not a.subject:
        ap.error("give a subject, --list or --remove")
    path, credit, note = broll.find(a.subject, True, a.query, "name" if a.name else "photo")
    print(f"{path}\n{credit}" if path else note)
    return 0 if path else 1


if __name__ == "__main__":
    sys.exit(main())
