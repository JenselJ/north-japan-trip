#!/usr/bin/env python3
"""Read, check and add to locations.geojson without opening the whole 200 KB file.

    python3 tools/pins.py list [--city Sendai] [--category "Food & drink"] [--search text]
    python3 tools/pins.py stays                         every Accommodation pin with its nights
    python3 tools/pins.py near <place> [km]             pins within km (default 5), nearest first
    python3 tools/pins.py show <pin id> [<pin id> ...]  the full entry
    python3 tools/pins.py validate                      every CLAUDE.md rule a script can check
    python3 tools/pins.py add <file.json>               add one place or a list ("-" reads stdin)
    python3 tools/pins.py add <file.json> --dry-run     check only, write nothing

<place> is "lat,lon" or a pin id (a unique part of the id or name also works).

Format for `add`: the 13 properties from CLAUDE.md plus "lat" and "lon", e.g.
  {"id": "sendai-example", "name": "Example", "name_ja": "例", "category": "Food & drink",
   "city": "Sendai", "cost": "¥1,200", "access": "5 min drive from the stay",
   "booking": "Walk in", "stars": 0, "dates": "", "notes": "Why it is on the map.",
   "url": "https://www.google.com/maps?cid=123", "lat": 38.26, "lon": 140.87}
"added" is filled in with today's date if left out. The place is inserted in the right spot
(sorted by city, then category) and the whole file is validated before anything is written.
Then commit and push, as CLAUDE.md says.
"""
import datetime
import json
import re
import sys

from _lib import GEOJSON, km, point

CATEGORIES = ["Food & drink", "Anime", "Onsen & sentō", "Unique / rare", "Festivals & events",
              "Round1", "Accommodation"]
TEXT = ["id", "name", "name_ja", "category", "city", "cost", "access", "booking", "dates",
        "notes", "url", "added"]
KEYS = ["id", "name", "name_ja", "category", "city", "cost", "access", "booking", "stars",
        "dates", "notes", "url", "added"]
CID = "https://www.google.com/maps?cid="
PHONE = re.compile(r"\b0\d{1,4}-\d{1,4}-\d{3,4}\b|\+\d{1,3}[\d -]{8,}")
LINK_RULE_FROM = "2026-12-27"      # entries added before this may still have an empty url
NO_TABELOG_FROM = "2026-12-30"     # entries added before this may still link Tabelog (switch when touched)


def load():
    return json.loads(GEOJSON.read_text(encoding="utf-8"))


def sort_key(f):
    return (f["properties"]["city"], f["properties"]["category"])


def check(feats):
    """Return (errors, warnings) for the whole file."""
    errors, warnings, seen = [], [], set()
    for n, f in enumerate(feats):
        p = f.get("properties", {})
        w = p.get("id") or f"feature #{n}"
        if f.get("type") != "Feature" or f.get("geometry", {}).get("type") != "Point":
            errors.append(f"{w}: must be a GeoJSON Feature with Point geometry")
            continue
        for k in KEYS:
            if k not in p:
                errors.append(f"{w}: missing property '{k}'")
        for k in TEXT:
            if k in p and not isinstance(p[k], str):
                errors.append(f"{w}: '{k}' must be text")
        if p.get("stars") not in (0, 1):
            errors.append(f"{w}: stars must be 0 or 1")
        if p.get("id") in seen:
            errors.append(f"{w}: id is used more than once")
        seen.add(p.get("id"))
        if p.get("id") and not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", p["id"]):
            warnings.append(f"{w}: id is not a plain lowercase slug")
        if p.get("category") not in CATEGORIES:
            errors.append(f"{w}: category '{p.get('category')}' is not one of the fixed seven")
        c = f["geometry"].get("coordinates") or []
        if len(c) != 2 or not all(isinstance(x, (int, float)) for x in c):
            errors.append(f"{w}: coordinates must be [longitude, latitude]")
        elif not (122 <= c[0] <= 154 and 24 <= c[1] <= 46):
            errors.append(f"{w}: coordinates {c} are outside Japan (is it [lat, lon] by mistake?)")
        url = p.get("url", "")
        if url and not re.match(r"https?://", url):
            errors.append(f"{w}: url must start http:// or https://")
        if "tabelog" in url:
            if p.get("added", "") >= NO_TABELOG_FROM:
                errors.append(f"{w}: url links to Tabelog, which is never allowed")
            else:
                warnings.append(f"{w}: older pin still links Tabelog. Switch it to the ?cid= listing when touched.")
        if not url and p.get("added", "") >= LINK_RULE_FROM:
            errors.append(f"{w}: no url (every place added since {LINK_RULE_FROM} needs one)")
        if p.get("added") and not re.fullmatch(r"\d{4}-\d{2}-\d{2}", p["added"]):
            errors.append(f"{w}: added must be YYYY-MM-DD")
        blob = " ".join(str(p.get(k, "")) for k in ("cost", "access", "booking", "dates", "notes"))
        if PHONE.search(blob):
            warnings.append(f"{w}: contains what looks like a phone number. A venue's public line is "
                            "allowed, a person's number never is: check which this is.")
        if re.search(r"(confirmation|booking|reservation)\s*(no|number|code|#)", blob, re.I):
            warnings.append(f"{w}: mentions a confirmation/booking number. Those go in bookings.private.md.")
    if [sort_key(f) for f in feats] != sorted(sort_key(f) for f in feats):
        errors.append("features are not sorted by city, then category")
    return errors, warnings


def row(f, extra=""):
    p = f["properties"]
    lon, lat = f["geometry"]["coordinates"]
    star = "★" if p["stars"] else " "
    when = f"  [{p['dates']}]" if p["dates"] else ""
    return f"{star} {p['id']:42s} {p['city']:14s} {p['category']:18s} {lat:.5f},{lon:.5f}  {p['name']} {p['name_ja']}{when}{extra}"


def cmd_list(args, feats):
    opts = dict(zip(args[::2], args[1::2]))
    city, cat, text = opts.get("--city"), opts.get("--category"), opts.get("--search", "").lower()
    n = 0
    for f in feats:
        p = f["properties"]
        if city and p["city"].lower() != city.lower():
            continue
        if cat and p["category"].lower() != cat.lower():
            continue
        if text and text not in json.dumps(p, ensure_ascii=False).lower():
            continue
        print(row(f))
        n += 1
    print(f"{n} of {len(feats)} pins")
    if not (city or cat or text):
        cities = {}
        for f in feats:
            cities[f["properties"]["city"]] = cities.get(f["properties"]["city"], 0) + 1
        print("cities: " + ", ".join(f"{c} {k}" for c, k in sorted(cities.items())))


def cmd_add(args, data):
    dry = "--dry-run" in args
    src = [a for a in args if a != "--dry-run"]
    if len(src) != 1:
        sys.exit("Give one JSON file, or - for stdin.")
    raw = sys.stdin.read() if src[0] == "-" else open(src[0], encoding="utf-8").read()
    new = json.loads(raw)
    new = new if isinstance(new, list) else [new]
    feats = data["features"]
    ids = {f["properties"]["id"] for f in feats}
    problems, added = [], []
    for item in new:
        item = dict(item)
        lat, lon = item.pop("lat", None), item.pop("lon", None)
        item.setdefault("added", datetime.date.today().isoformat())
        w = item.get("id", "?")
        if not isinstance(lat, (int, float)) or not isinstance(lon, (int, float)):
            problems.append(f"{w}: needs numeric 'lat' and 'lon'")
            continue
        if w in ids:
            problems.append(f"{w}: this id already exists. Pick another, or edit the existing pin.")
            continue
        extra = sorted(set(item) - set(KEYS))
        if extra:
            problems.append(f"{w}: unknown properties {extra}")
            continue
        if not item.get("url", "").startswith(CID):
            print(f"note  {w}: url is not a {CID}… listing link. Fine only for the documented "
                  "no-listing fallbacks, and then 'notes' must say why.")
        close = [f for f in feats if km(lat, lon, f["geometry"]["coordinates"][1],
                                        f["geometry"]["coordinates"][0]) < 0.05]
        for f in close:
            print(f"note  {w}: within 50 m of existing pin {f['properties']['id']}. Duplicate?")
        feat = {"type": "Feature", "geometry": {"type": "Point", "coordinates": [lon, lat]},
                "properties": {k: item[k] for k in KEYS if k in item}}
        # After the last pin with the same or an earlier (city, category): keeps the file sorted.
        pos = max([i + 1 for i, f in enumerate(feats) if sort_key(f) <= sort_key(feat)] or [0]) \
            if all(k in item for k in ("city", "category")) else len(feats)
        feats.insert(pos, feat)
        ids.add(w)
        added.append(w)
    before = set(sum(check(json.loads(GEOJSON.read_text(encoding="utf-8"))["features"]), []))
    errors, warnings = check(feats)
    warnings = [x for x in warnings if x not in before]     # only what this change introduces
    pre = [x for x in errors if x in before]
    errors = [x for x in errors if x not in before]
    for x in problems + errors:
        print("ERROR ", x)
    for x in warnings:
        print("warn  ", x)
    if pre:
        print(f"({len(pre)} older problem(s) already in the file: run `pins.py validate` to see them.)")
    if problems or errors:
        sys.exit("Nothing written.")
    if dry:
        print(f"Dry run OK: would add {', '.join(added)}. Nothing written.")
        return
    GEOJSON.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Added {', '.join(added)}. File valid, {len(feats)} pins. Now commit and push.")


def main():
    args = sys.argv[1:]
    if not args or args[0] in ("-h", "--help"):
        sys.exit(__doc__)
    cmd, args = args[0], args[1:]
    data = load()
    feats = data["features"]
    if cmd == "list":
        cmd_list(args, feats)
    elif cmd == "stays":
        for f in feats:
            if f["properties"]["category"] == "Accommodation":
                print(row(f))
    elif cmd == "near":
        if not args:
            sys.exit("near <place> [km]")
        label, lat, lon = point(args[0], feats)
        radius = float(args[1]) if len(args) > 1 else 5.0
        hits = [(km(lat, lon, f["geometry"]["coordinates"][1], f["geometry"]["coordinates"][0]), f)
                for f in feats]
        hits = sorted(((d, f) for d, f in hits if d <= radius and f["properties"]["id"] != label),
                      key=lambda x: x[0])
        for d, f in hits:
            print(row(f, f"  ({d:.1f} km)"))
        print(f"{len(hits)} pins within {radius:g} km of {label} (straight line; use tools/drive.py for drive times)")
    elif cmd == "show":
        for a in args:
            label, _, _ = point(a, feats)
            f = next(f for f in feats if f["properties"]["id"] == label)
            print(json.dumps(f, ensure_ascii=False, indent=1))
    elif cmd == "validate":
        errors, warnings = check(feats)
        for x in errors:
            print("ERROR ", x)
        for x in warnings:
            print("warn  ", x)
        old = sum(1 for f in feats if not f["properties"].get("url"))
        notcid = sum(1 for f in feats if f["properties"].get("url") and not f["properties"]["url"].startswith(CID))
        print(f"{len(feats)} pins, {len(errors)} errors, {len(warnings)} warnings. "
              f"{old} older pins have no url and {notcid} have a non-?cid= url (switch them when touched).")
        sys.exit(1 if errors else 0)
    elif cmd == "add":
        cmd_add(args, data)
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
