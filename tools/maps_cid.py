#!/usr/bin/env python3
"""Look up Google Maps listing CIDs without opening a browser.

Usage:
    python3 tools/maps_cid.py "<name_ja>" <lat> <lon>

Prints every listing Google returns near those coordinates, nearest first:
distance from the given point, the canonical ?cid= link, the listing's own
coordinates, and its address/name. Pick the row whose name and city match the
venue (watch for chain branches), exactly as the CLAUDE.md CID steps describe.

Why: opening Google Maps in Chrome costs ~200-300 MB and a lot of CPU per tab.
With several chats running at once on an 8 GB Mac, that is what makes it lag.
This uses one small HTTP request instead.
"""
import math
import re
import sys
import urllib.parse
import urllib.request

UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/120 Safari/537.36")
STR = r'"((?:[^"\\]|\\.)*)"'
LATLON = r'\[null,null,(-?[\d.]+),(-?[\d.]+)\]'
# Single-result pages: "0x..:0xCID",[null,null,lat,lon],"address + name"
RESULT_A = re.compile(r'"0x[0-9a-f]+:(0x[0-9a-f]+)",' + LATLON + ',' + STR)
# List results:        "0x..:0xCID","name",null,[null,null,lat,lon]
RESULT_B = re.compile(r'"0x[0-9a-f]+:(0x[0-9a-f]+)",' + STR + r',null,' + LATLON)


def km(lat1, lon1, lat2, lon2):
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def lookup(name, lat, lon):
    pb = (f"!4m12!1m3!1d4000!2d{lon}!3d{lat}!2m3!1f0!2f0!3f0"
          "!3m2!1i1024!2i768!4f13.1")
    url = ("https://www.google.com/search?tbm=map&hl=ja&gl=jp&q="
           + urllib.parse.quote(name) + "&pb=" + pb)
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    body = urllib.request.urlopen(req, timeout=20).read().decode("utf-8", "replace")
    seen, rows = set(), []
    hits = RESULT_A.findall(body) + [(c, la, lo, n) for c, n, la, lo in RESULT_B.findall(body)]
    for cid_hex, la, lo, label in hits:
        cid = int(cid_hex, 16)
        if cid in seen:
            continue
        seen.add(cid)
        la, lo = float(la), float(lo)
        label = label.encode().decode("unicode_escape").encode("latin-1").decode("utf-8", "replace")
        rows.append((km(lat, lon, la, lo), cid, la, lo, label))
    return sorted(rows)


def main():
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    name, lat, lon = sys.argv[1], float(sys.argv[2]), float(sys.argv[3])
    key = name.split()[0].replace("\u3000", "")
    rows = [r for r in lookup(name, lat, lon)
            # Drop Google echoing the area/locality at the exact query point.
            if not (r[0] < 0.001 and key not in r[4])]
    if not rows:
        print("No listing found. Use the full branch name (e.g. 'ぽんしゅ館 新潟驛店', "
              "not 'ぽんしゅ館'), or fall back to the browser steps in CLAUDE.md.")
        return
    for d, cid, la, lo, label in rows:
        tag = "NAME OK " if key in label else "CHECK   "
        print(f"{tag}{d:6.2f} km  https://www.google.com/maps?cid={cid}  "
              f"[{lo}, {la}]  {label}")


if __name__ == "__main__":
    main()
