#!/usr/bin/env python3
"""Turn Japanese addresses or place names into coordinates, several in one call.

    python3 tools/geocode.py "<address or name>" ["<another>" ...] [--near <place>]

<place> is "lat,lon" or a pin id; with --near every result shows its distance from there,
which is the quick test for "right city, right branch?" that CLAUDE.md asks for.

Each query is tried against GSI (Japan's national map agency: best for street addresses
written in Japanese) and OpenStreetMap Nominatim (best for named places). Results are
candidates: confirm with tools/place.py, whose listing coordinates are the cross-check.
Never save coordinates from memory or from a single unconfirmed result.
"""
import json
import sys
import time
import urllib.parse

from _lib import get, km, point


def gsi(q):
    d = json.loads(get("https://msearch.gsi.go.jp/address-search/AddressSearch?q=" + urllib.parse.quote(q)))
    return [("GSI", f["geometry"]["coordinates"][1], f["geometry"]["coordinates"][0],
             f["properties"].get("title", "")) for f in d[:3]]


def nominatim(q):
    url = ("https://nominatim.openstreetmap.org/search?format=json&limit=3&countrycodes=jp"
           "&accept-language=ja&q=" + urllib.parse.quote(q))
    d = json.loads(get(url, headers={"User-Agent": "trip-map-geocoder/1.0"}))
    return [("OSM", float(r["lat"]), float(r["lon"]), r.get("display_name", "")) for r in d]


def main():
    args = sys.argv[1:]
    near = None
    if "--near" in args:
        i = args.index("--near")
        near = point(args[i + 1])
        del args[i:i + 2]
    if not args or args[0] in ("-h", "--help"):
        sys.exit(__doc__)
    for n, q in enumerate(args):
        if n:
            time.sleep(1.1)          # Nominatim asks for at most one request a second
        print(f"## {q}")
        rows = []
        for source in (gsi, nominatim):
            try:
                rows += source(q)
            except Exception as err:  # noqa: BLE001
                print(f"   ({source.__name__} failed: {err})")
        if not rows:
            print("   no result. Try the address without the building name, or the name with its city.")
        for src, lat, lon, label in rows:
            if not (24 <= lat <= 46 and 122 <= lon <= 154):
                continue
            dist = f"  {km(near[1], near[2], lat, lon):7.1f} km from {near[0]}" if near else ""
            vague = "" if any(ch.isdigit() for ch in label) or src == "OSM" else "   <-- area only, not the exact place"
            print(f"   {src}  {lat:.6f},{lon:.6f}{dist}  {label[:90]}{vague}")


if __name__ == "__main__":
    main()
