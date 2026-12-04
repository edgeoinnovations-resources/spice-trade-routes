# Spice Routes Atlas

A map of the spice-trade routes discussed in each book in this folder, laid out book by book and chapter by chapter.

## Open it

```
cd atlas
python3 serve.py          # opens http://127.0.0.1:8817
```

You need `serve.py` (not just double-clicking `index.html`) because the browser reads the
GeoParquet files in byte ranges over HTTP. The page works offline: MapLibre, the parquet
reader, fonts and the Natural Earth basemap are all inside `atlas/`.

**Using it:** pick a book card → the chapters open on the left → each chapter shows only its
own routes. Hover a route to highlight it; click it (in the list or on the map) for the full
record: stops, spices, other goods, carriers, ships, monsoon/season, journey time, how the
trade worked, verbatim quotations and page references. Click a place dot for what the book
says about it. Use ‹ › at the top to step through chapters. The URL keeps your place
(e.g. `#book=keay_spice_route&ch=ch05&route=...`), so you can bookmark or share a view.

## The data (cloud-native)

All layers are GeoParquet (EPSG:4326, WKB geometry, snappy, bbox covering column) in `data/`:

| File | One row per | Geometry |
|---|---|---|
| `books.parquet` | book | – |
| `chapters.parquet` | chapter (summary, period, page range, counts) | – |
| `routes.parquet` | route in a chapter (all attributes, quotes as JSON) | LineString |
| `route_legs.parquet` | leg of a route (mode: coastal / open sea / land / river) | LineString |
| `places.parquet` | place discussed in a chapter (role, spices, quote, pages) | Point |

`routes/`, `route_legs/` and `places/` also hold one file per book (`<book_id>.parquet`); the map
fetches only the book you open. To deploy, copy `atlas/` to any static host that supports range
requests (Cloudflare R2/Pages, S3, GitHub Pages).

Query it directly, e.g. with DuckDB:

```sql
INSTALL spatial; LOAD spatial;
SELECT chapter_key, name, spices FROM 'data/routes.parquet'
WHERE list_contains(spices, 'cloves') ORDER BY chapter_key;
```

## How it is built

`pipeline/` holds the reproducible build:
- `text/`: page-marked text of each book (OCR for scanned books)
- `EXTRACTION_GUIDE.md`: the rules every chapter extraction follows
- `extract/<book_id>/chNN.json`: one file per chapter of routes and places, with page references and quotes
- `gazetteer_seed.csv`: shared coordinates for common places, so every book uses the same locations
- `scripts/router.py`: realistic geometry. Sea legs are least-cost paths over a 0.05° land/water grid built from Natural Earth 10m land. Coastal legs hug the shore and open-sea legs cross directly. Pre-modern logic applies: no Suez Canal and no Panama Canal, and a Red Sea–Mediterranean hop is drawn as the overland transfer it was. Land and river legs are great-circle lines.
- `scripts/build_dataset.py`: rebuilds every layer and writes `pipeline/qa_report.txt`

Rebuild after adding or editing extractions: `python3 pipeline/scripts/build_dataset.py`
