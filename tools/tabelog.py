#!/usr/bin/env python3
"""Tabelog rankings and shop facts as text evidence, in one call.

    python3 tools/tabelog.py areas <prefecture>
        area codes for a prefecture, e.g.  areas miyagi  ->  A0401 Sendai ...
    python3 tools/tabelog.py list <prefecture>/<area> [genre] [--top 20] [--detail N]
        shops ranked by Tabelog score. genre is Tabelog's English slug (ramen, yakiniku,
        unagi, cake, sweets, cafe, yakitori, tempura, soba, sushi, izakaya ...) or a code
        like SC0202; leave it out for every genre.
        --detail N also prints the full facts for the top N, so one call does both jobs.
    python3 tools/tabelog.py show <shop path> [<shop path> ...]
        Japanese name, score, 百名店 awards, hours and closed days, price, seats, parking,
        payment, booking. A shop path is what `list` prints, e.g. miyagi/A0401/A040101/4000051

Evidence only. CLAUDE.md: quote the score and awards in words, NEVER hand over or save a
Tabelog link. The link for a place is its Google Maps listing: take the Japanese name and the
"for place.py" line printed by `show` and run tools/place.py on it.

This reads Tabelog's English pages (the Japanese ones refuse scripts), so names in `list` are
romanised; `show` gives the Japanese name. It never prints phone numbers.
"""
import html
import re
import sys
import time

from _lib import get

BASE = "https://tabelog.com/en/"
KEEP = ["Categories", "Reservation availability", "Address", "Transportation", "Business hours",
        "Average price", "Payment methods", "Number of seats", "Private rooms", "Private use",
        "Parking", "Children", "Website", "Opening day", "Remarks"]


def txt(s):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s))).strip()


def page(path):
    try:
        t = get(BASE + path, headers={"Accept-Language": "en"})
    except Exception as err:  # noqa: BLE001
        sys.exit(f"Could not read Tabelog ({err}).")
    title = txt(re.search(r"<title>([^<]*)", t).group(1)) if "<title>" in t else ""
    if "Just a moment" in title or "アクセスが集中" in title:
        sys.exit("Tabelog is refusing scripts right now. Wait a few minutes, then retry.")
    return t


def first(pattern, text, default=""):
    m = re.search(pattern, text, re.S)
    return txt(m.group(1)) if m else default


def areas(pref):
    t = page(f"{pref}/")
    seen = {}
    for code, label in re.findall(rf'href="(?:https://tabelog\.com)?/en/{pref}/(A\d{{4}}(?:/A\d{{6}})?)/(?:rstLst/)?"[^>]*>(.*?)</a>', t, re.S):
        if txt(label):
            seen.setdefault(code, txt(label))
    if not seen:
        sys.exit(f"No areas found for '{pref}'. Use Tabelog's prefecture slug: miyagi, niigata, "
                 "yamagata, fukushima, iwate, aomori, hokkaido, osaka.")
    for code, label in sorted(seen.items()):
        print(f"{pref}/{code:16s} {label}")
    print("Sub-areas (A0401/A040101 ...) narrow a list further: run `areas` output through `list`.")


def listing(area, genre, top):
    rows, n_page, total = [], 1, "?"
    while len(rows) < top and n_page <= 5:
        path = f"{area}/rstLst/{genre + '/' if genre else ''}{str(n_page) + '/' if n_page > 1 else ''}?SrtT=rt"
        t = page(path)
        total = first(r'class="c-page-count.*?／\s*(?:<[^>]+>\s*)*([\d,]+)', t, total)
        blocks = t.split('class="list-rst js-bookmark')[1:]
        if not blocks:
            break
        for b in blocks:
            m = re.search(r'list-rst__rst-name-target[^>]*href="https://tabelog\.com/en/([^"]+?)/?"[^>]*>([^<]+)<', b)
            if not m:
                continue
            budget = [txt(x) for x in re.findall(r'c-rating-v3__val[^>]*>(.*?)</span>', b, re.S)][:2] + ["-", "-"]
            award = sorted(set(re.findall(r'Selected for ([^<"]*"Tabelog 100" \d{4})', html.unescape(b))))
            rows.append({
                "path": m.group(1), "name": txt(m.group(2)),
                "score": first(r'list-rst__rating-val[^>]*>([\d.\-]+)<', b, "-"),
                "reviews": first(r'list-rst__rvw-count-num[^>]*>([\d,]+)<', b, "0"),
                "where": first(r'list-rst__area-genre[^>]*>(.*?)</div>', b),
                "dinner": budget[0].replace("JPY ", "¥"), "lunch": budget[1].replace("JPY ", "¥"),
                "closed": first(r'list-rst__holiday-text[^>]*>(.*?)</span>', b),
                "award": "; ".join(a.replace('"Tabelog 100"', "百名店") for a in award)})
        n_page += 1
        time.sleep(0.5)
    rows = rows[:top]
    print(f"{area} {genre or 'all genres'}: top {len(rows)} of {total} by Tabelog score")
    for i, r in enumerate(rows, 1):
        extra = (f" | closed {r['closed']}" if r["closed"] not in ("", "-") else "") + (f" | AWARD {r['award']}" if r["award"] else "")
        print(f"{i:2d}. {r['score']}  {r['name']}  | {r['where']} | dinner {r['dinner']} lunch {r['lunch']} "
              f"| {r['reviews']} reviews{extra} | {r['path']}")
    return rows


def show(path):
    path = re.sub(r"^https?://tabelog\.com/(en/)?", "", path).strip("/")
    t = page(path + "/")
    head = first(r'<h2 class="display-name">(.*?)</h2>', t) or first(r"<title>([^<]*)", t)
    ja = first(r'class="alias"[^>]*>\s*\(?(.*?)\)?\s*</', t) or first(r'\(([^()]*[\u3040-\u30ff\u4e00-\u9fff][^()]*)\)', head)
    name = re.sub(r"\s*\(.*\)\s*$", "", head)
    score = first(r'rdheader-rating__score-val-dtl[^>]*>([\d.]+)<', t, "-")
    reviews = first(r'rdheader-rating__review-target[^>]*>\s*(?:<[^>]+>\s*)*([\d,]+)', t, "?")
    print(f"## {name}  {ja}   Tabelog {score} ({reviews} reviews)   [{path}]")
    rows = re.findall(r"<th[^>]*>(.*?)</th>\s*<td[^>]*>(.*?)</td>", t, re.S)
    done = set()
    for th, td in rows:
        k, v = txt(th), txt(td)
        if k.startswith("Awards"):
            aw = {}
            for kind, year in re.findall(r'Selected for (?:Tabelog )?([^"]*?)\s*"Tabelog 100" (\d{4})', v):
                aw.setdefault(kind, set()).add(year)
            medals = sorted(set(re.findall(r'The Tabelog Award \d{4} (?:Gold|Silver|Bronze)', v)))
            got = [f"{k} 百名店 {', '.join(sorted(y))}" for k, y in sorted(aw.items())] + medals
            print("   awards: " + ("; ".join(got) if got else v[:160]))
            continue
        key = next((x for x in KEEP if k.startswith(x)), None)
        if not key or key in done:
            continue
        done.add(key)
        v = re.sub(r"\s*(Show larger map|Find nearby restaurants|View spending breakdown).*$", "", v)
        v = v.replace("JPY ", "¥")
        print(f"   {key.lower()}: {v[:420]}")
    lat = re.search(r'(?:center|markers|q)=(-?\d{2}\.\d{4,}),(-?\d{3}\.\d{4,})', t) \
        or re.search(r'"latitude":\s*"?(-?\d{2}\.\d+)"?,\s*"longitude":\s*"?(-?\d{3}\.\d+)', t)
    if lat and ja:
        print(f"   for place.py: {ja}|{lat.group(1)}|{lat.group(2)}")
    elif ja:
        print("   for place.py: no coordinates on the page. Geocode the address with tools/geocode.py first.")


def main():
    args = sys.argv[1:]
    if len(args) < 2 or args[0] in ("-h", "--help"):
        sys.exit(__doc__)
    cmd, rest = args[0], args[1:]
    opts = {}
    for flag in ("--top", "--detail"):
        if flag in rest:
            i = rest.index(flag)
            opts[flag] = int(rest[i + 1])
            del rest[i:i + 2]
    if cmd == "areas":
        areas(rest[0].strip("/"))
    elif cmd == "list":
        rows = listing(rest[0].strip("/"), rest[1] if len(rest) > 1 else "", opts.get("--top", 20))
        for r in rows[:opts.get("--detail", 0)]:
            time.sleep(0.5)
            show(r["path"])
    elif cmd == "show":
        for i, p in enumerate(rest):
            if i:
                time.sleep(0.5)
            show(p)
    else:
        sys.exit(__doc__)
    print("(Tabelog is evidence to quote in words. Never link it: the link is the Google Maps listing.)")


if __name__ == "__main__":
    main()
