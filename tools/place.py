#!/usr/bin/env python3
"""Google Maps listing facts for one place or a whole batch, without a browser.

    python3 tools/place.py "<name_ja>" <lat> <lon>
    python3 tools/place.py --file places.txt        one "name_ja|lat|lon" per line
    python3 tools/place.py --pin <pin id> [<pin id> ...]
    add  --date 2027-02-03   to also print that day's hours on its own line

For each place it prints the listing name, the ?cid= link (the link CLAUDE.md asks for),
the listing's own coordinates and how far they are from the point you gave, rating and
review count, category, address, the weekly opening hours with closed days, Google's
status flag (閉業 = permanently closed, 臨時休業 = temporarily closed) and the website.

Look up many places in ONE call with --file. Each call re-reads the whole chat, so twenty
lookups in one call cost a fraction of twenty calls.

What it cannot see, so check these on the venue's own site when they matter:
  - seasonal closures, winter road closures, "sold out" early closing, last-order times
  - holiday hours (the hours here are the normal weekly pattern)
  - chains and ambiguous names: Google only returns a card here when the name resolves
    to one listing. Use the full branch name ("ぽんしゅ館 新潟驛店"). If nothing comes
    back, try  python3 tools/maps_cid.py  and then the browser steps in CLAUDE.md.
It never prints phone numbers.
"""
import argparse
import datetime
import json
import re
import sys
import time
import urllib.parse

from _lib import find_pins, get, km

DAYS = {"月曜日": "Mon", "火曜日": "Tue", "水曜日": "Wed", "木曜日": "Thu",
        "金曜日": "Fri", "土曜日": "Sat", "日曜日": "Sun"}
ORDER = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
# Public holidays inside or next to the trip (30 Jan - 13 Feb 2027).
HOLIDAYS = {"2027-01-01": "New Year's Day", "2027-01-11": "Coming of Age Day",
            "2027-02-11": "National Foundation Day", "2027-02-23": "Emperor's Birthday"}
CLOSED_WORDS = ("閉業", "臨時休業", "一時休業", "休業中", "冬季休業", "冬期休業")
BOILERPLATE = (96, 241)      # "report this place as closed" menu text, present on every listing


def at(x, *path):
    for i in path:
        if not isinstance(x, list) or len(x) <= i:
            return None
        x = x[i]
    return x


def strings(x, skip=()):
    if isinstance(x, str):
        yield x
    elif isinstance(x, list):
        for i, v in enumerate(x):
            if i not in skip:
                yield from strings(v)


def clock(text):
    text = re.sub(r"(\d+)時(\d+)分", lambda m: f"{int(m.group(1))}:{m.group(2)}", text)
    return text.replace("～", "–").replace("定休日", "CLOSED").replace("24 時間営業", "24 h")


def squash(text):
    return re.sub(r"[\s\u3000・･\-‐ー]+", "", text).lower()


def same_name(query, listing):
    """True when the name asked for and the listing's name clearly refer to the same thing."""
    q, l = squash(query), squash(listing)
    first = squash(query.replace("\u3000", " ").split()[0])
    return bool(q and l) and (q in l or l in q or (len(first) >= 2 and first in l))


def search(name, lat, lon):
    pb = f"!4m12!1m3!1d4000!2d{lon}!3d{lat}!2m3!1f0!2f0!3f0!3m2!1i1024!2i768!4f13.1"
    body = get("https://www.google.com/search?tbm=map&hl=ja&gl=jp&q="
               + urllib.parse.quote(name) + "&pb=" + pb)
    data = json.loads(body[body.index("\n") + 1:] if body.startswith(")]}'") else body)
    return [r[14] for r in (at(data, 0, 1) or []) if at(r, 14, 10)]


def describe(e, lat, lon, key, date):
    name = at(e, 11) or "?"
    cid = int(at(e, 10).split(":")[1], 16)
    la, lo = at(e, 9, 2), at(e, 9, 3)
    out = []
    tag = "NAME OK" if same_name(key, name) else "CHECK NAME"
    dist = km(lat, lon, la, lo)
    far = "  <-- far from your point: wrong branch?" if dist > 1 else ""
    out.append(f"## {name}   [{tag}]   {dist:.2f} km from the point given{far}")
    out.append(f"   https://www.google.com/maps?cid={cid}   lat {la:.6f}, lon {lo:.6f}")
    rating, reviews = at(e, 4, 7), at(e, 4, 8)
    cats = ", ".join(at(e, 13) or [])
    out.append(f"   rating {rating if rating else '-'} ({reviews if reviews else 0} reviews)"
               f"   {cats}   {at(e, 39) or at(e, 18) or ''}")
    week = {}
    notes = []
    for d in at(e, 203, 0) or []:
        day = DAYS.get(d[0], d[0])
        week[day] = ", ".join(clock(x[0]) for x in (d[3] or [])) or "?"
        if len(d) > 6 and d[6]:
            notes.append(f"{day}: {d[6][0]}")
    if week:
        out.append("   hours  " + " | ".join(f"{d} {week[d]}" for d in ORDER if d in week))
    else:
        out.append("   hours  not on the listing: check the venue's own site")
    if date:
        day = ORDER[date.weekday()]
        line = f"   {date:%a %-d %b %Y}: {week.get(day, 'unknown')}"
        hol = HOLIDAYS.get(date.isoformat())
        if hol:
            line += f"   <-- public holiday ({hol}): hours may differ, check the venue"
        out.append(line)
    flags = sorted({w for s in strings(e, BOILERPLATE) for w in CLOSED_WORDS if w in s})
    if flags:
        out.append(f"   *** STATUS: {' '.join(flags)}   (閉業 = permanently closed, 休業 = closed for now)")
    if notes:
        out.append("   note   " + "; ".join(notes))
    site = at(e, 7, 0)
    if site:
        out.append(f"   site   {site}")
    return "\n".join(out)


def lookup(name, lat, lon, date):
    key = name
    try:
        cards = search(name, lat, lon)
    except Exception as err:  # noqa: BLE001
        return f"## {name}: lookup failed ({err}). Try again, or use tools/maps_cid.py."
    if not cards:
        return (f"## {name}: NO SINGLE LISTING. Google did not resolve this name to one place. "
                "Use the full branch name, or try tools/maps_cid.py, then the browser steps.")
    # Some results (areas, routes) come back without coordinates: skip those.
    cards = [e for e in cards if at(e, 9, 2) is not None and at(e, 9, 3) is not None] or cards[:1]
    if at(cards[0], 9, 2) is None:
        return f"## {name}: a result came back with no coordinates. Try tools/maps_cid.py."
    cards.sort(key=lambda e: km(lat, lon, at(e, 9, 2), at(e, 9, 3)))
    return "\n".join(describe(e, lat, lon, key, date) for e in cards[:3])


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("place", nargs="*", help='"<name_ja>" <lat> <lon>')
    ap.add_argument("--file", help='text file with one "name_ja|lat|lon" per line')
    ap.add_argument("--pin", nargs="+", help="pin ids in locations.geojson")
    ap.add_argument("--date", help="YYYY-MM-DD: also print that day's hours")
    a = ap.parse_args()
    date = datetime.date.fromisoformat(a.date) if a.date else None
    jobs = []
    if a.file:
        for line in open(a.file, encoding="utf-8"):
            line = line.strip()
            if line and not line.startswith("#"):
                n, la, lo = [x.strip() for x in line.split("|")[:3]]
                jobs.append((n, float(la), float(lo)))
    for spec in a.pin or []:
        hits = find_pins(spec)
        if len(hits) != 1:
            print(f"## {spec}: matches {len(hits)} pins, skipped")
            continue
        p = hits[0]["properties"]
        lon, lat = hits[0]["geometry"]["coordinates"]
        if not p["name_ja"]:
            print(f"## {p['id']}: no name_ja (private rental?), skipped")
            continue
        jobs.append((p["name_ja"], lat, lon))
    if len(a.place) == 3:
        jobs.append((a.place[0], float(a.place[1]), float(a.place[2])))
    elif a.place:
        sys.exit('Give "<name_ja>" <lat> <lon>, or use --file / --pin. See --help.')
    if not jobs:
        sys.exit(__doc__)
    for i, (n, la, lo) in enumerate(jobs):
        if i:
            time.sleep(0.4)
        print(lookup(n, la, lo, date))


if __name__ == "__main__":
    main()
