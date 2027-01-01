"""Shared helpers for the scripts in tools/. Standard library only."""
import json
import math
import re
import subprocess
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GEOJSON = ROOT / "locations.geojson"
UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/120 Safari/537.36")
COORD = re.compile(r"^\s*(-?\d+(?:\.\d+)?)\s*,\s*(-?\d+(?:\.\d+)?)\s*$")


def km(lat1, lon1, lat2, lon2):
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * 6371.0 * math.asin(math.sqrt(a))


def get(url, timeout=25, headers=None):
    h = {"User-Agent": UA}
    h.update(headers or {})
    try:
        req = urllib.request.Request(url, headers=h)
        return urllib.request.urlopen(req, timeout=timeout).read().decode("utf-8", "replace")
    except Exception as first:  # noqa: BLE001
        # This Mac's system Python has an old TLS library that some hosts (OSRM) refuse.
        # curl uses the system's own TLS, so fall back to it before giving up.
        cmd = ["curl", "-sL", "--compressed", "-m", str(timeout)]
        for k, v in h.items():
            cmd += ["-H", f"{k}: {v}"]
        r = subprocess.run(cmd + [url], capture_output=True)
        if r.returncode != 0 or not r.stdout:
            raise RuntimeError(f"could not fetch {url.split('?')[0]}: {first}") from None
        return r.stdout.decode("utf-8", "replace")


def features():
    return json.loads(GEOJSON.read_text(encoding="utf-8"))["features"]


def find_pins(text, feats=None):
    """Pins matching an exact id, else a case-insensitive part of the id, name or name_ja."""
    feats = feats if feats is not None else features()
    exact = [f for f in feats if f["properties"]["id"] == text]
    if exact:
        return exact
    t = text.lower()
    return [f for f in feats if t in f["properties"]["id"].lower()
            or t in f["properties"]["name"].lower() or t in f["properties"]["name_ja"].lower()]


def point(spec, feats=None):
    """Turn '38.29,140.82' or a pin id (or a unique part of one) into (label, lat, lon)."""
    m = COORD.match(spec)
    if m:
        return spec.replace(" ", ""), float(m.group(1)), float(m.group(2))
    hits = find_pins(spec, feats)
    if len(hits) == 1:
        lon, lat = hits[0]["geometry"]["coordinates"]
        return hits[0]["properties"]["id"], lat, lon
    if not hits:
        sys.exit(f"'{spec}' is not 'lat,lon' and matches no pin in locations.geojson.")
    ids = ", ".join(f["properties"]["id"] for f in hits[:12])
    sys.exit(f"'{spec}' matches {len(hits)} pins, be more specific: {ids}")
