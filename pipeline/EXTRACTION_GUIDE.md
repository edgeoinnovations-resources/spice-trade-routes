# Spice-route extraction guide (shared by every book)

Goal: a careful, faithful record of every **trade route** a chapter discusses — how spices
(and the goods traded with them) moved from place to place: ports, legs, carriers,
ships/caravans, seasons, transshipment points. This feeds a map, so places need coordinates
and routes need ordered waypoints.

## How to read
- Read **every page** of your assigned chapters in full. Do not skim or sample.
- A "route" = any movement of goods between named places that the text describes or clearly
  implies (a voyage, a caravan road, a relay chain, a fleet's regular run, a ban/diversion
  that re-routes trade). One chapter may have 3–25 routes. Prefer separate routes over
  merging distinct ones; if the book describes the same corridor in two eras with
  different details, make two routes.
- Also record exploration voyages (e.g. da Gama, Magellan) as routes when they opened or
  sought spice trade, with `route_kind: "voyage"`.
- Stay faithful to *this book*. Summaries say what the author argues; do not import
  outside knowledge except to give coordinates and modern place names.
- Quotes must be **verbatim** from the text (fix only obvious OCR letter errors), ≤ 45 words,
  with the printed page. Never invent a quote.
- Page refs use the book's **printed page** number: take it from the page marker
  (`printed p.N` or `label N`), or from the page number printed in the page's own text
  (usually the first or last line). If no printed number can be determined (e-book
  conversions have none), cite the PDF page as `PDF 123`. Use one style consistently
  within a book.
- Some texts are OCR scans with errors; read through them, and fix only obvious letter
  errors in quotes.

## Places
Use the keys in `pipeline/gazetteer_seed.csv` whenever the place matches (e.g. `melaka`,
`calicut`, `aden`). For a new place, invent a lowercase snake_case key and give your
best coordinates (decimal degrees) and the modern location. Regions (e.g. "Malabar",
"Moluccas") are allowed: give a representative point and `coord_confidence: "region"`.
Never edit `gazetteer_seed.csv` or any file other than your own chapter JSONs: many agents
read the shared files at once. New places go only in your chapter file's `places` array.
Keep any helper scripts in your own uniquely named subfolder of the scratchpad (e.g.
`scratchpad/<book_id>_<your stems>/`), never loose in the scratchpad root.

## Route waypoints and legs
`waypoints` is the ordered list of place keys the goods pass through, origin first.
Add chokepoint keys when the route passes through them (the text says so or the
geography requires it), so lines are drawn realistically:
`strait_of_malacca, sunda_strait, bab_el_mandeb, strait_of_hormuz, cape_guardafui,
cape_comorin, cape_of_good_hope, strait_of_gibraltar, strait_of_magellan, palk_strait,
torres_strait, singapore_strait, makassar_strait, lombok_strait, cape_horn`.

Each consecutive pair of waypoints is a leg with a `mode`:
- `sea_coastal` hugging the shore; `sea_open` open-water/monsoon crossing;
- `land` caravan/porter road; `river` river transport (Nile, Tigris, Euphrates, etc.);
- `unknown` if the text does not say.

## Output: one JSON file per chapter
Write `pipeline/extract/<book_id>/<stem>.json`, using exactly the file stem given for that
chapter in your assignment (e.g. `ch03`, `p1i`, `a1`). Chapter order, labels and titles come
from the book's manifest `pipeline/chapters/<book_id>.json`; still fill in the `chapter`
block (number/label/title as the book gives them).
Valid JSON, UTF-8, this shape:

```json
{
  "book_id": "keay_spice_route",
  "chapter": {
    "number": 1,
    "label": "Chapter 1",
    "title": "Before the Fall",
    "pdf_pages": [25, 41],
    "printed_pages": "1-17",
    "summary": "3-5 sentences: what this chapter says about spice routes, places and methods.",
    "period_label": "c. 1500 CE (with flashbacks to antiquity)",
    "period_start": -2000,
    "period_end": 1520
  },
  "places": [
    {
      "key": "banda_islands",
      "name": "Banda Islands",
      "historical_names": ["Bandas"],
      "modern_location": "Maluku, Indonesia",
      "type": "production_region",
      "lat": -4.53, "lon": 129.90,
      "coord_confidence": "exact",
      "role": "What the book says about this place in the trade (1-3 sentences).",
      "spices": ["nutmeg", "mace"],
      "pages": ["p.2", "p.5-6"],
      "quote": {"text": "verbatim", "page": "p.2"}
    }
  ],
  "routes": [
    {
      "key": "ch01_banda_melaka",
      "name": "Banda to Melaka nutmeg relay",
      "route_kind": "trade",
      "waypoints": ["banda_islands", "gresik", "melaka"],
      "legs": [
        {"from": "banda_islands", "to": "gresik", "mode": "sea_coastal", "note": "via the Java Sea"},
        {"from": "gresik", "to": "melaka", "mode": "sea_coastal", "note": ""}
      ],
      "commodities": {"spices": ["nutmeg", "mace"], "other": ["Indian cloth (return cargo)"]},
      "carriers": ["Javanese", "Malay"],
      "vessels": ["junk"],
      "seasonality": "Monsoon timing as described, or empty string",
      "duration": "Journey time if given, else empty string",
      "method": "How goods moved: barter, transshipment, relay, tribute, monopoly, etc.",
      "period_label": "15th-early 16th c.",
      "period_start": 1400, "period_end": 1520,
      "summary": "2-4 sentences in plain language.",
      "evidence": "explicit",
      "pages": ["p.4-6"],
      "quotes": [{"text": "verbatim, <=45 words", "page": "p.5"}]
    }
  ]
}
```

Field rules: `type` ∈ port | emporium | production_region | inland_city | island | region |
cape | strait. `route_kind` ∈ trade | voyage | tribute | military | ban_or_diversion | diffusion (the
spread or transplanting of a spice plant/crop or its knowledge) | navigation (sailing
directions, rutters and seasonal sailing schedules, as in pilot texts) | migration (movement
of peoples that carried crops or trade networks, e.g. Austronesian voyaging).
`evidence` ∈ explicit (text names the route) | implied (text clearly implies it).
Years are integers, BCE negative. Use empty strings or [] rather than omitting keys.
Include every place that appears in any route's waypoints, plus other places significant to
the trade in this chapter (production sites, markets) even if not on a route.
If a chapter discusses no routes at all, still write the file with `routes: []` and a summary.

When finished, validate each file with
`python3 -I -c "import json,sys;json.load(open(sys.argv[1]))" <file>` and report back:
chapters done, route count per chapter, and anything you were unsure of.
