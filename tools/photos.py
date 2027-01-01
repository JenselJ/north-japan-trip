#!/usr/bin/env python3
"""Photo URLs from Google Maps listings, for many places at once, without a browser.

    python3 tools/photos.py <key>=<cid or ?cid= link or pin id> [<key>=... ...]
    python3 tools/photos.py --file places.txt        one "<key>=<cid, link or pin id>" per line
    add  --max 12     photos per place (default 12)

Prints JSON: {"<key>": ["https://lh3.googleusercontent.com/...", ...], ...}, in the order
Google shows them on the listing. That is the format of drafts/deck/itinerary/<city>.photos.json,
so the output can be merged straight into it. Then run fetch_photos.py and contact_sheet.py to
look at them and put the best one first: Google's order is not "best first", and the set can
include menus, car parks and reviewers' off-topic shots.

Look up many places in ONE call. Each call re-reads the whole chat.

What it cannot do: scroll to a listing's later photos (it returns the first 20 or so), or tell
a dish from a shop front. If a place comes back with none, or none worth using, collect them
in the browser as drafts/deck/README.md describes.
"""
import argparse
import html
import json
import re
import sys
import time

from _lib import find_pins, get

PHOTO = re.compile(r'https://lh\d\.googleusercontent\.com/[^"\\ ]+')
AVATAR = ("/a/", "/a-/", "/ogw/", "/photo.jpg")      # reviewers' profile pictures


def cid_of(spec):
    m = re.search(r"cid=(\d+)", spec) or re.fullmatch(r"(\d{6,})", spec.strip())
    if m:
        return m.group(1)
    hits = find_pins(spec)
    if len(hits) != 1:
        sys.exit(f"'{spec}' is not a CID or ?cid= link and matches {len(hits)} pins.")
    m = re.search(r"cid=(\d+)", hits[0]["properties"]["url"])
    if not m:
        sys.exit(f"Pin '{hits[0]['properties']['id']}' has no ?cid= link.")
    return m.group(1)


def photos(cid, most):
    page = get(f"https://www.google.com/maps?cid={cid}&hl=ja&gl=jp")
    links = [l for l in re.findall(r"(/maps/preview/place\?[^\"']+)", page) if "pb=" in l]
    if not links:
        return []
    link = html.unescape(links[0]).replace("\\u0026", "&").replace("\\u003d", "=")
    body = get("https://www.google.com" + link)
    out = []
    for u in PHOTO.findall(body):
        base = u.split("=")[0]
        if base not in out and not any(a in base for a in AVATAR):
            out.append(base)
    return out[:most]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("place", nargs="*", help="<key>=<cid, ?cid= link or pin id>")
    ap.add_argument("--file", help='text file with one "<key>=<cid, link or pin id>" per line')
    ap.add_argument("--max", type=int, default=12, help="photos per place (default 12)")
    a = ap.parse_args()
    specs = list(a.place)
    if a.file:
        specs += [l.strip() for l in open(a.file, encoding="utf-8") if l.strip() and not l.startswith("#")]
    if not specs:
        ap.error("give at least one <key>=<cid, link or pin id>")
    out = {}
    for s in specs:
        if "=" not in s:
            sys.exit(f"'{s}' should be <key>=<cid, ?cid= link or pin id>")
        key, spec = s.split("=", 1)
        out[key.strip()] = []
        for attempt in range(3):        # Google sometimes answers with an empty card: ask again
            try:
                out[key.strip()] = photos(cid_of(spec), a.max)
            except Exception as e:  # noqa: BLE001
                print(f"{key}: failed ({e})", file=sys.stderr)
            if out[key.strip()]:
                break
            time.sleep(2)
        print(f"{key.strip():22s} {len(out[key.strip()]):3d} photos", file=sys.stderr)
        time.sleep(0.4)
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
