# Spice Routes Atlas

Trade routes described in 24 books on the spice trade, mapped book by book and chapter by chapter.
The website is in `atlas/` (static, no build step) and is published to GitHub Pages on every push to `main`.

- `atlas/`: the map (MapLibre + hyparquet) and its GeoParquet data. Run locally with `python3 atlas/serve.py`.
- `pipeline/extract/`: one JSON file per chapter with its places and routes. This is the source of truth.
- `pipeline/scripts/build_dataset.py`: rebuilds `atlas/data/` from the extracts.
- `HANDOFF.md`: how the project was built and its working rules.

The book PDFs and their extracted text are not in this repository.
