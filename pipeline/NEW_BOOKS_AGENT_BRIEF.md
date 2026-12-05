# Brief for extraction agents — 12 books added 2026-12-05

You are extracting trade routes from assigned chapters of one book for the Spice Routes Atlas,
a map used by an author researching the spice trade and the sea/land routes around it. Your
output is one JSON file per chapter. Work only from the book's text; never from memory.

Project folder: `<project folder>`
(all paths below are relative to it; quote the path in shell commands, it contains spaces).

## Read first
1. `pipeline/EXTRACTION_GUIDE.md` — the rules and the exact JSON shape. Follow it precisely.
2. `pipeline/gazetteer_seed.csv` — trusted place keys and coordinates. Use these keys whenever the
   place matches (never redefine their coordinates differently; you may still list the place in
   your `places` array with the same coordinates and this book's `role`).
3. `pipeline/known_place_keys.tsv` — keys already used by the other books. Reuse a key from here
   when it is clearly the same place (use `grep -i` to look names up; do not read it whole).
4. One existing extract as a model of depth and style, e.g.
   `pipeline/extract/keay_spice_route/ch05.json` (skim the first ~150 lines).

## Your text
`pipeline/text/<book_id>_pages.txt` holds the whole book with a marker line before every page:

- `===== PDF page N | printed p.X =====` (PDF books) or `===== EPUB page N | printed p.X =====`
  (e-books; N is only a running count). **Cite the printed page: `p.X`** (ranges `p.X-Y`).
  Pages marked `printed unnumbered` are plates/maps/front matter: avoid quoting from them.
- Schurz only: `===== scan page N | ... =====`. **Cite `scan N`** (typescript page numbers restart
  in every chapter, so the scan leaf is the reference).

Your chapters and their page-sequence ranges (`pdf: [first N, last N]`) are in
`pipeline/chapters/<book_id>.json`. Find the line numbers with
`grep -n "^===== " "pipeline/text/<book_id>_pages.txt"` (pipe through `sed -n` to your range) and
then read **every page of every assigned chapter in full** with the Read tool, in consecutive
chunks (use `offset`/`limit`; do not skip, sample or rely on grep hits). Chapter end-notes that
sit inside the range may be skimmed for route detail but need not be mined.

## What to record
- Every route the chapter describes or clearly implies: movement of goods, ships, caravans,
  tribute missions, fleets, pilgrim caravans, bans and diversions, sailing directions, the spread
  of crops/spices, and migrations that carried trade. Spice routes matter most, but all trade and
  travel routes in the text are wanted as context. Mark anything the text only implies as
  `"evidence": "implied"`.
- Travel books (Ibn Battuta, Benjamin of Tudela, Zheng He's voyages): record each stage of the
  traveller's own itinerary as `route_kind: "voyage"`, split into sensible stages (one per
  region/segment, with the ordered stops the text gives), and record separately as `trade`
  (or `tribute`, `navigation`, etc.) the caravan roads, sea lanes and markets the text describes.
- Chapters with little or nothing about routes (social history, law, historiography): record
  what is really there and no more. `"routes": []` with a good chapter summary is a correct
  result. Do not pad, and do not import routes from general knowledge.
- `commodities.spices` holds only true spices and aromatics (pepper, cloves, nutmeg, mace,
  cinnamon, cassia, ginger, cardamom, turmeric, saffron, frankincense, myrrh, sandalwood,
  aloeswood, camphor, musk, benzoin, etc.; dyewoods such as sappanwood go in `other`) and only when
  the text names them for that route. Everything else (silk, silver, porcelain, slaves, horses,
  sulphur, shells…) goes in `commodities.other`.
- Give dates as the text gives them; `period_start`/`period_end` are integer years (BCE negative).
- Where the book contains an error or contradicts itself, keep it as printed and say so in the
  route `summary`; also list it in your final report.

## Places and keys
- Reuse seed/known keys; otherwise invent a lowercase snake_case key, with your best coordinates
  and modern location. One place = one key across all of *your* chapters; one key never covers two
  different places. Region-level points get `coord_confidence: "region"`.
- Every waypoint must be defined in that file's `places` array or be a seed/chokepoint key.
  Add chokepoint keys (see the guide) where a sea route passes through them.
- Sea legs are drawn by a router over real coastlines, so waypoints for sea legs must be ports,
  islands, capes or straits at the coast (put an inland capital on a `land`/`river` leg from its
  port). Do not chain two far-apart inland points with a sea mode.
- Route keys: `<stem>_<short_name>`, unique within the file.

## Quotes — strict
- Verbatim from the page text, contiguous (no ellipses, no stitching across a footnote or a page
  header), at most 45 words, with the page where the quote *starts*. One or two per route;
  `places[].quote` is optional (`{"text": "", "page": ""}` is fine).
- Copy from the text file exactly; do not modernise spelling or punctuation. Curly/straight
  quotes, dashes, whitespace and line-end hyphenation are normalised by the checker, nothing else.
- OCR books (Benjamin of Tudela, Schurz, and partly Dunn): you may correct obvious single-letter
  OCR errors inside a quote (e.g. `cily` → `city`), nothing more; run the checker with `--ocr`.
  Prefer passages that are cleanly OCR'd.

## Check before you finish (required)
```
cd "<project folder>"
python3 pipeline/scripts/verify_quotes.py pipeline/extract/<book_id>/<stem>.json [...]      # add --ocr for OCR books
```
It checks JSON structure, enums, waypoints/legs, and every quote against the cited page. Fix every
`FAIL` (re-copy the quote from the text or correct the page; never paraphrase into a quote, never
edit the text files) and re-run until there are 0 FAIL. `FUZZY` lines (OCR books only) are
acceptable if the difference really is an OCR letter fix. `WARN` lines should be rare.

## Rules of the road
- Write only `pipeline/extract/<book_id>/<stem>.json` for your own stems. Do not edit any other
  file in the project (many agents share them). Helper scripts go in your own subfolder of
  `<scratch folder>/<book_id>_<first stem>/`.
- Fill the `chapter` block: `number`, `label`, `title` from the manifest; `pdf_pages` = the
  manifest range; `printed_pages` like `"13-26"` (Schurz: `"scan 15-42"`); summary; period.
- Final report (short): route count per chapter, how many `implied`, checker result per file,
  new place keys you were unsure of, and any errors/inconsistencies you found in the book.
