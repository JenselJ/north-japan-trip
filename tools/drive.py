#!/usr/bin/env python3
"""Drive times between places, in one call.

A place is either "lat,lon" or a pin id from locations.geojson (a unique part of the id or
name also works, e.g. "kumagai").

    python3 tools/drive.py A B [C ...]          route A -> B -> C: each leg and the total
    python3 tools/drive.py --from A B C D       A to each of B, C, D, nearest first
    python3 tools/drive.py --detour A B X [Y]   minutes each X adds to the A -> B drive
                                                (the "is it on the way?" test)

Times come from the public OSRM server: dry roads, no traffic, no stops. In winter on
mountain or snowy roads allow clearly more, and say so when you quote one.
Anything 700 m or less in a straight line is shown as a walk instead (metres / 75 = minutes),
the same rule the deck uses.
"""
import json
import sys

from _lib import features, get, km, point

OSRM = "https://router.project-osrm.org"
NOTE = "OSRM, dry roads, no traffic. Allow more in snow."


def coords(pts):
    return ";".join(f"{lon},{lat}" for _, lat, lon in pts)


def call(url):
    try:
        d = json.loads(get(url, timeout=40))
    except Exception as err:  # noqa: BLE001
        sys.exit(f"OSRM request failed ({err}). It is a free public server: wait a moment and retry.")
    if d.get("code") != "Ok":
        sys.exit(f"OSRM error: {d.get('code')} {d.get('message', '')}")
    return d


def leg(a, b, minutes, dist_km):
    straight = km(a[1], a[2], b[1], b[2])
    if straight <= 0.7:
        return f"{a[0]} -> {b[0]}: walk {straight * 1000 / 75:.0f} min ({straight * 1000:.0f} m)"
    return f"{a[0]} -> {b[0]}: {minutes:.0f} min, {dist_km:.1f} km"


def main():
    args = sys.argv[1:]
    mode = "route"
    if args and args[0] in ("--from", "--detour"):
        mode, args = args[0][2:], args[1:]
    if len(args) < (3 if mode == "detour" else 2) or args[0] in ("-h", "--help"):
        sys.exit(__doc__)
    feats = features()
    pts = [point(a, feats) for a in args]
    if mode == "route":
        r = call(f"{OSRM}/route/v1/driving/{coords(pts)}?overview=false")["routes"][0]
        for a, b, l in zip(pts, pts[1:], r["legs"]):
            print(leg(a, b, l["duration"] / 60, l["distance"] / 1000))
        if len(pts) > 2:
            print(f"total: {r['duration'] / 60:.0f} min, {r['distance'] / 1000:.1f} km")
    elif mode == "from":
        t = call(f"{OSRM}/table/v1/driving/{coords(pts)}?sources=0&annotations=duration,distance")
        rows = sorted(zip(t["durations"][0][1:], t["distances"][0][1:], pts[1:]), key=lambda x: x[0])
        for dur, dist, p in rows:
            print(leg(pts[0], p, dur / 60, dist / 1000))
    else:
        a, b, xs = pts[0], pts[1], pts[2:]
        t = call(f"{OSRM}/table/v1/driving/{coords(pts)}?annotations=duration")["durations"]
        direct = t[0][1] / 60
        print(f"{a[0]} -> {b[0]} direct: {direct:.0f} min")
        rows = sorted(((t[0][i] + t[i][1]) / 60 - direct, t[0][i] / 60, t[i][1] / 60, p)
                      for i, p in enumerate(xs, start=2))
        for extra, first, second, p in rows:
            print(f"  via {p[0]}: +{extra:.0f} min  ({first:.0f} min to it, {second:.0f} min on to {b[0]})")
    print(f"({NOTE})")


if __name__ == "__main__":
    main()
