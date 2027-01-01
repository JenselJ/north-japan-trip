# north-japan-trip — conventions

Winter Japan trip, **30 Jan – 13 Feb 2027**. Group size changes along the way:

| Leg | Dates | People |
|---|---|---|
| Osaka (30 Jan), then Tohoku: Niigata → Sendai → Hanamaki → Aomori | 30 Jan – 7 Feb | 6 |
| Hakodate + first night at Lake Tōya | 7 – 9 Feb | 7 |
| Rest of Lake Tōya + Sapporo | 9 – 14 Feb | 5 |

Size every group booking (tables, counter seats, omakase, tours) to the headcount for that leg.

**How we get between stays:** Osaka → Niigata on 31 Jan is a **flight**, so there's no road
leg and nothing to suggest along the way. From Niigata onward we **drive** (van/cars)
between stays: Niigata → Sendai (2 Feb), Sendai → Hanamaki (4 Feb), Hanamaki → Aomori
(5 Feb), then Hakodate → Lake Tōya (8 Feb) and Tōya → Sapporo (11 Feb) in Hokkaido. Those
drives are where roadside "on the way" finds go.

`locations.geojson` is the single source of truth for places. `index.html` renders it as a
Leaflet map. **Never hardcode a place into the HTML** — the map reads the GeoJSON at runtime,
so adding a place means editing only `locations.geojson`.

## Keeping cost down without losing quality

Asked for by the organiser on 1 Jan 2027. The aim is the same model, the same breadth and
the same care as before, with the savings coming only from work that was being repeated.
Never save cost by searching less, checking less, or switching a sweep to a weaker model.

**Use the scripts in `tools/`, and batch them.** Every tool call re-reads the whole chat, so
one call that handles twenty places costs a fraction of twenty calls. Each script has `--help`.

| Script | Use it for |
|---|---|
| `tools/place.py` | Maps listing facts for many places at once: `?cid=` link, coordinates, rating, hours on a given date, closed flag. `--file` takes `name_ja\|lat\|lon` lines, `--pin` takes pin ids. |
| `tools/drive.py` | Drive times: a route, one place to many (`--from`), or the minutes a stop adds to a drive (`--detour`). Takes `lat,lon` or pin ids. |
| `tools/tabelog.py` | Tabelog ranking for an area and genre, and a shop's score, awards, hours, seats, parking. Evidence in words only, never a link. |
| `tools/pins.py` | `list`, `near`, `show`, `stays`, `validate` and `add` for `locations.geojson`, so nobody reads or hand-edits the 200 KB file. |
| `tools/geocode.py` | Coordinates from Japanese addresses or names, with distance from a stay. |
| `tools/maps_cid.py` | Older CID-only lookup. Still the fallback when `place.py` finds no single listing. |
| `tools/photos.py` | Photo URLs from Maps listings for many places at once (`key=cid`), in the deck's `<city>.photos.json` format. No browser. |

Don't write a throwaway scraper in `/tmp` for a lookup you will need again. Add it to
`tools/` (or extend a script there) and commit it.

`place.py` reads normal weekly hours and Google's closed flag. It cannot see seasonal or
winter road closures, last orders, sold-out early closing or holiday hours. Check those on
the venue's own site for anything recommended strongly, and always for rural or mountain
places in winter.

**Sweeps.** A sweep stays as broad as it needs to be. What changes is the order:

1. Spawn subagents as `sweep-researcher` (defined in `.claude/agents/`), not
   `general-purpose`. It is pinned to Opus 5.5, the model the earlier sweeps ran on, so a
   sweep doesn't silently inherit a more expensive session model. Subagents never use Chrome.
2. **Shortlist first.** Every candidate gets the script-checked facts (listing link, rating,
   hours that day, closed flag, drive time), its evidence, and a tourist-friendliness score
   marked "est.". Show the organiser the shortlist in chat.
3. **Full checks only for what the organiser picks:** parking, whether that leg's headcount
   fits, booking method, the venue's own site for seasonal closures, and the confirmed
   tourist score. Say which facts are confirmed and which are estimates.

**Write decisions into files as they are made.** When the organiser decides something (a
stop, a time, a swap, a skip and why), put it in `guides/<city>-itinerary.md` in the same
turn. A new chat then starts from the files. Digging the plan out of old chat transcripts
is slow and costly; if a plan is not in a file, say so and ask.

**Long chats.** When a chat is already long and the organiser moves to an unrelated topic,
say once, in a line, that a fresh chat would be cheaper. Don't repeat it.

**Deck.** Update it when asked, from the itinerary file, in one pass per city or per day
of changes. Look at changed slides with `build.py --audit --shot <slide address> ...`, and
choose photos with `contact_sheet.py`, both of which save a small picture to read instead
of opening a browser tab. Collect a listing's photo URLs with `tools/photos.py`; open the browser only for a place it
  returns nothing usable for.

## What the group likes — use this to pick places

Stated by the group (27 Dec 2026). Apply it to every suggestion, sweep and guide.

**Lean into**
- **Food, above everything.** Name **specific shops**, not just "try X in this region", and
  only ones that are genuinely excellent. Back that up with evidence: Tabelog 百名店 /
  high Tabelog score, long-running "originator" shops, strong local reputation. Say what
  the evidence is.
- **A cheap omakase somewhere on the trip, preferably not raw-fish-centred.** Look for
  omakase/chef's-choice formats built on yakitori, tempura, kushiage/kushikatsu, wagyu/
  yakiniku, teppanyaki, oden, or kappō/kaiseki-lite. Note the price per head.
- **"Best ever" watch-list — always be hunting for these, in every city we pass through**
  (added 30 Dec 2026). Each must be **affordable**: state the price per head, and prefer
  lunch sets or casual counters over special-occasion prices. Flag a standout candidate
  whenever a sweep turns one up, even if it's not the area being researched.
  - **Cheesecake** — the best cheesecake shop we can find (bakery, café or dessert specialist).
  - **Pudding (purin)** — a famous purin shop or café.
  - **Cakes** (added 1 Jan 2027) — standout cake shops and pâtisseries in general
    (shortcake, Mont Blanc, roll cake, tarts and so on), not only cheesecake. Evidence:
    Tabelog Sweets 百名店 or a high sweets score, a long-running local confectioner.
  - **Traditional Japanese sweets (wagashi / amami)** (added 1 Jan 2027) — wagashi
    makers and kanmi-dokoro: mochi, dango, daifuku, manjū, yōkan, dorayaki, regional
    specialities. Prefer old "originator" shops and Tabelog 和菓子 百名店, and say whether
    there's an eat-in or it's takeaway only.
  - **Yakiniku** — genuinely top-tier but affordable (lunch sets, standing/solo-style
    shops, local wagyu at non-luxury prices).
  - **Eel (unagi)** — a standout unagi-ju/hitsumabushi shop; note lunch price.
  - **Omakase that isn't raw-fish-focused** — see the cheap-omakase point above.
- **Anime.** The group loves it, so anime spots are worth real time, not a quick stop.
- **Activities over sightseeing.** Doing something beats looking at something.
- **Round1 and anything sports/activity-based** (Spo-Cha, bowling, batting cages, arcades,
  bouldering, trampoline parks, karting and so on).
- **One really good hike** if the area has one. It's winter, so say whether it's doable
  without snow gear and whether the trail is open.
- **Onsen: tourist-friendly spa complexes** (spa-world / super-sentō style, easy for
  first-timers) over traditional or local-only baths. Check tattoo policy.

**Tourist-friendliness is a score, not a filter** (stated by the organiser, 31 Dec 2026).
Never drop or reject a place for being unfriendly to tourists. Give every suggestion a
**Tourist-friendliness score out of 10** and mention it anyway. The group actively wants
small, tucked-away, family-run places, which often score low. Score it roughly like this:
- **9–10:** English menu, used to foreign visitors, easy ordering (ticket machine/tablet),
  card OK, online booking.
- **6–8:** picture or easy menu, friendly to walk-ins, some reviews from foreign visitors.
- **3–5:** Japanese-only menu, cash only, but a relaxed shop that a translation app can handle.
- **1–2:** regulars-only feel, handwritten Japanese menu, phone booking in Japanese only.

Say briefly what the score is based on, e.g. "4/10: Japanese-only menu, cash only, owners
known to be warm with visitors". This only changes the tourist-friendly test. Still check
and state parking and whether the place fits that leg's headcount.

**Go easy on**
- **Drinking.** Fine, not a focus; a couple of people drink a little. A brewery or sake stop
  is OK occasionally but shouldn't headline a day.
- **Shrines and temples: maximum 2 for the whole trip.** Don't suggest more without
  flagging which existing one it would replace.

**Avoid**
- **Skiing and snow activities.** None at all (no ski resorts, snow parks, snowshoeing,
  sledding).

## What must never be committed

**This repo is public and world-readable, deliberately so.** Anyone can read every file and
every past commit, so treat all content here as published.

Never commit:

- **Booking or reservation confirmation numbers** — hotel, ryokan, flight PNRs, rail passes,
  tour bookings, car hire.
- **Personal phone numbers** — anyone's, traveller or contact.

Fine to commit: hotel and venue names, street addresses, opening hours, prices, and the
dates we plan to be somewhere. Those are all public information already.

If real reservation details genuinely need to live in the repo, they go in
**`bookings.private.md`**, which is gitignored and must stay that way. Never `git add -f` it,
and never move its contents into a tracked file.

Note that git history is permanent: a confirmation number committed and then deleted in a
later commit is still readable in the repo's history. If something sensitive does get
committed, say so rather than quietly deleting it — it needs the history rewritten and the
booking treated as compromised.

## File roles

| File | Role |
|---|---|
| `locations.geojson` | The data. Every place lives here. |
| `index.html` | Leaflet map, Leaflet via CDN, no build step. Reads `locations.geojson`. |
| `.gitignore` | Keeps `bookings.private.md` untracked. |
| `README.md` | Human-facing overview + live map URL. |
| `tools/*.py` | Lookup scripts (listings, drive times, Tabelog, pins, geocoding). See "Keeping cost down". |
| `.claude/agents/sweep-researcher.md` | The research subagent every sweep uses. |
| `guides/*.md` | Per-area written lists (e.g. `guides/niigata.md`): what we found, why, and a link for every item. Pins in a guide must match `locations.geojson`. |
| `drafts/deck/` | The trip presentation deck. **Local only, not in git** (see "The trip deck" below). |

## The trip deck (slides / presentation)

There is **one deck for the whole trip**: `drafts/deck/index.html`, shown on a TV from the
organiser's Mac. The organiser approved its design on 1 Jan 2027.

Any request to update, extend or make "the deck", "the slides" or "the presentation"
(for example once a new city's plan is written) means **add to this deck in its existing
design**. Never start a new deck or a per-city file, and never restyle it unasked.

- **Read `drafts/deck/README.md` first** and follow it. It has the steps for adding a
  city, the data format, and the content, photo and design rules.
- Content goes in `drafts/deck/itinerary/<city>.json` only. Nothing about a place is
  written into the deck's HTML, CSS or JS.
- Finish every change with `python3 drafts/deck/build.py --audit`. It must report no
  problems and `0 flagged`. Then look at the changed slides before saying it's done:
  add `--shot <slide address> ...` and read the pictures it saves in `/tmp/deck-shots/`.
- The deck presents the plan as written. Don't invent facts to fill a slide: leave the
  field empty and say what's missing.
- `drafts/` is excluded from git on this Mac and holds third-party photos. Never commit
  it, and never `git add -f` anything in it.

## Where we're staying — use it when picking places

Every night of the trip has an `Accommodation` pin in `locations.geojson` (gold-ringed on
the map). Its `dates` field says which nights, e.g. `Nights 4–5 · Tue 2 Feb → Thu 4 Feb`.

- **Judge "nearby" from that night's stay**, not from the city centre or the station.
  When suggesting a place, state its distance or travel time from the stay we're in that
  day, and prefer things near it or on the route to the next stay.
- Morning/evening plans: the stay we wake up in and the one we sleep in may differ on
  travel days. Check both.
- Booking or cancellation changes: update the pin in the same commit. Names, addresses,
  dates, prices and cancellation deadlines are fine to commit. **Confirmation codes, PINs
  and phone numbers never are.**
- Private rentals (Airbnb) get no `name_ja`, so their Google Maps link is a plain pin at
  the verified coordinates. Their `url` is the listing page, since they have no Google
  Maps listing. They're the main exception to the Maps-listing rule below.

## Basemap

The map defaults to **Esri World Street Map**, with plain OSM offered as a `日本語`
alternative in the layer control. This is deliberate: Esri labels Japan bilingually
(romaji under kanji) at *every* zoom level, while OSM and CARTO styles show English only
for major cities and revert to kanji-only around zoom 14 — precisely where you need to
read a street or venue name. Before swapping the basemap, check the replacement at
zoom 16 over Furumachi, not just at region zoom.

## Property schema

Every feature is a GeoJSON `Point`. `geometry.coordinates` is **`[longitude, latitude]`** —
that order, not lat/lon. All 13 properties below are required; use `""` for unknown text
fields rather than omitting the key.

| Property | Type | Notes |
|---|---|---|
| `id` | string | Slug, `city-name`, e.g. `niigata-ponshukan`. Unique across the file. |
| `name` | string | English/romaji name. |
| `name_ja` | string | Japanese name. `""` if genuinely unknown. |
| `category` | string | Exactly one of the seven below. |
| `city` | string | English city name, e.g. `Morioka`. |
| `cost` | string | Free text, e.g. `¥500`, `TBC`. |
| `access` | string | How to get there from the nearest station. |
| `booking` | string | e.g. `Not required — walk in`, `Book 2 weeks ahead`. |
| `stars` | number | `0` or `1`. `1` = must-do; renders a ★ in the popup. |
| `dates` | string | Which trip day(s) this is pencilled in for. `""` if unscheduled. |
| `notes` | string | Anything else worth knowing. |
| `url` | string | Google Maps listing link for the place (`https://www.google.com/maps?cid=…`), as described in "Everything gets a link" below. A Google Maps `url` becomes the popup's "Open in Google Maps" link. Anything else (the fallbacks) renders as "More info" next to an auto-built Maps link. Must start `http://` or `https://`. |
| `added` | string | ISO date `YYYY-MM-DD` the entry was added. |

## Everything gets a link

Standing request from the trip organiser: **every place, suggestion or fact handed over must
come with a link** — in `locations.geojson`, in the `guides/` lists, and in chat answers.

- New features must have a non-empty `url`. Older features added before 2026-12-27 may
  still have `""`; fill them in when you touch them.
- **No Tabelog links, anywhere** (stated by the organiser, 30 Dec 2026) — not in `url`,
  not in guides, not in chat. Tabelog scores and 百名店 awards are still fine to *cite as
  evidence in text*; just don't link to Tabelog.
- **Every link is a Google Maps link to the place's listing, wherever one exists.**
  That means the place card (name, rating, hours, reviews), **not a dropped pin or a search
  that might fall back to one** (stated by the organiser, 30 Dec 2026, "for everything
  in this project going forward"). This covers `locations.geojson` `url`, every place in
  `guides/*.md`, and every place named in a chat answer. It replaces the old order of
  official site, then tourism site, then guide.
- **Canonical format: `https://www.google.com/maps?cid=<decimal CID>`.** It opens that
  one listing and nothing else. Use the `www.google.com` host, not `maps.google.com`,
  which adds a redirect. How to get the CID:
  1. Open `https://www.google.com/maps/search/<name_ja>/@<lat>,<lon>,17z` at the verified
     coordinates. A unique match redirects to `/maps/place/…`. A results list shows
     candidates, so pick the right branch.
  2. In that place URL (or the result link), find `!1s0x<hex>:0x<HEX>`. The CID is the
     **second** hex number in decimal: `python3 -c "print(int('<HEX>',16))"`.
  3. Open the `?cid=` link and confirm the card's name **and** its `!3d<lat>!4d<lon>`
     match the venue and city. Same chain trap as coordinates.
  **Try the no-browser helpers first:** `python3 tools/place.py "<name_ja>" <lat> <lon>`
  (or `--file` for a batch) prints the listing's `?cid=` link, its own coordinates, rating
  and hours. If it finds no single listing, `python3 tools/maps_cid.py "<name_ja>" <lat> <lon>`
  prints nearby listings (nearest first) with their `?cid=` link and coordinates.
  Take a result tagged `NAME OK` whose name and position match the venue; that covers
  steps 1–3. Use the full branch name for chains (`ぽんしゅ館 新潟驛店`). If it finds
  nothing, fall back to the browser steps above.
  A `query_place_id` link (`https://www.google.com/maps/search/?api=1&query=<name>&query_place_id=ChIJ…`)
  or a `maps.app.goo.gl` share link for the exact listing is an acceptable alternative.
- **Only when Google has no listing** do you fall back: Airbnb stays use the listing
  page; an area or event with no single place card (a street illumination, a dining
  district) uses the official site or the tourism site. Say in `notes` why there is no
  Maps link.
- **Evidence stays as text.** Tabelog scores, 百名店 awards, "originator" claims and opening
  hours are cited in words (and you can name the source), but the link you hand over is
  the Maps listing. Never link Tabelog or booking/affiliate pages.
- **Prefer places with a proper Google Maps listing.** A venue Google can't find is harder
  for the group to navigate to and harder to verify, so rank it below an equally good
  one that has a listing.
- Older entries (official sites, tourism pages, Tabelog) predate this rule. Switch them
  to a `?cid=` link when you touch them.

## Categories — fixed list

A category must be **exactly** one of these strings (they key the marker colours in
`index.html`; a typo silently drops the place into "Uncategorised"):

- `Food & drink`
- `Anime`
- `Onsen & sentō`
- `Unique / rare`
- `Festivals & events`
- `Round1`
- `Accommodation` — **only** for places we are actually booked to sleep. Not for
  hotels we're merely considering, and not for onsen ryokan visited for a day bath.

Adding an eighth category means also adding its colour to `CATEGORY_COLOURS` in `index.html`.
Note `sentō` and `Unique / rare` carry non-ASCII and spaced-slash spellings — copy them verbatim.

## Rules for adding a place

1. **Real coordinates only — never guess, never approximate from memory.**
   Geocode the actual address (Nominatim, OSM, an official site) and sanity-check that the
   result falls in the right city before saving. Reverse-check the returned address.
   Chains and multi-branch venues are the trap: "Ponshukan" resolves to a branch in
   Yuzawa as readily as the Niigata Station one. Bound the search to the intended city.
2. **Add with `python3 tools/pins.py add <file.json>`** (format in its `--help`; try
   `--dry-run` first). It refuses an `id` that already exists, inserts the place in sorted
   position and validates the whole file before writing. Never add a feature whose `id` is
   already present.
3. **Keep features sorted by `city`, then `category`**, so diffs stay readable.
4. **Validate before committing** with `python3 tools/pins.py validate`: the file must be valid JSON, ids unique, every `category`
   in the fixed list, every coordinate inside Japan's bounding box
   (lon 122–154, lat 24–46), and every new feature has an `http(s)` `url`, which is a
   `https://www.google.com/maps?cid=` listing link unless it's one of the documented
   no-listing fallbacks. The listing's `!3d/!4d` coordinates also make a good
   cross-check on the geocode.
5. **Commit and push after any edit**, one place per commit where practical:
   ```
   git commit -m "add <name> (<city>)"
   git push
   ```

## Keeping the Mac responsive (several chats run at once)

The organiser's Mac has 8 GB of RAM and often runs several chats in this project at the
same time. Google Maps tabs in Chrome are the main reason it slows down (~200–300 MB and
heavy CPU each), so:

- **Browser last.** Look up CIDs with `tools/maps_cid.py`, and read pages with WebFetch or
  `curl`. Open Chrome only for what really needs a rendered page.
- **At most one tab per chat.** Reuse it with `navigate`, and close it with
  `tabs_close_mcp` as soon as you're done, and always before your final reply.
- **Don't run subagents or workflows in parallel if they would each drive the browser.**
  Batch the lookups through the helper in one agent instead.
- Don't leave `python3 -m http.server` or other background processes running after a
  preview.

## Previewing locally

`index.html` fetches `locations.geojson`, so opening it as a `file://` URL fails on CORS.
Serve it instead:

```
python3 -m http.server 8899   # then open http://localhost:8899/
```

The page already shows an on-map error box explaining this if the fetch fails.
