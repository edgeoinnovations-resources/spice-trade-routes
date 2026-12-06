# Handoff: Spice Routes Atlas

You are taking over a finished, working project from another Claude session. This note tells you what the project is for, what is in the folder, how it was built, which books the data comes from, and what is known to be imperfect. Read it before changing anything.

Project folder: `Spice Trade Routes` (on the owner's computer)

## What the owner wants

The owner is studying the spice trade in depth. They have 26 books (12 at first, 13 more added on 5 December 2026, one more on 6 December 2026) and want to see, book by book and chapter by chapter, the trade routes each one discusses: where spice moved, through which ports, and by what methods.

Their requirements, in their own priority order:

1. **Spice routes are the point.** Other trade routes are welcome as context, but routes that carried spices must stand out more than anything else on the map.
2. **Time periods must be prominent.**
3. The left side lists the books as cards. Clicking a book shows its routes one chapter at a time, never the whole book at once.
4. Each route can be isolated by clicking its colour square, with All on / All off buttons. Chapters expand and collapse.
5. Books are listed by publication year, earliest first.
6. The data must be cloud-native GeoParquet, served as a static site from this folder.
7. Routes follow realistic paths (sea legs avoid land, land legs follow caravan and river corridors), not straight lines.
8. Popups show a summary, page references and one or two short verbatim quotes.

The owner writes informally and reads results on the map. Describe changes by what they will see, not by file or function names.

## The books

All data comes from these 26 books (23 PDFs, two EPUBs and one zip of OCR pages), which sit in the project folder under their titles. Nothing was taken from outside sources except coordinates and modern place names.

| Book id | Author | Title | Publisher, year | Routes |
|---|---|---|---|---|
| `pires_suma_oriental_v2` | Tomé Pires, trans. Armando Cortesão | The Suma Oriental of Tomé Pires, Vol. II | Hakluyt Society, 1944 | 66 |
| `tibbetts_arab_navigation` | Aḥmad ibn Mājid, trans. G. R. Tibbetts | Arab Navigation in the Indian Ocean before the Coming of the Portuguese | Royal Asiatic Society, 1971 | 422 |
| `bruijn_dutch_asiatic_v3` | J. R. Bruijn, F. S. Gaastra and I. Schöffer (eds) | Dutch-Asiatic Shipping in the 17th and 18th Centuries, Vol. III: Homeward-Bound Voyages (1597–1795) | Martinus Nijhoff, 1979 | 82 |
| `chaudhuri_trade_civilisation` | K. N. Chaudhuri | Trade and Civilisation in the Indian Ocean: An Economic History from the Rise of Islam to 1750 | Cambridge University Press, 1985 | 379 |
| `casson_periplus` | Lionel Casson (text, translation, commentary) | The Periplus Maris Erythraei | Princeton University Press, 1989 | 163 |
| `pearson_spices_iow` | M. N. Pearson (ed.) | Spices in the Indian Ocean World | Variorum / Ashgate, 1996 | 287 |
| `pearson_indian_ocean` | Michael N. Pearson | The Indian Ocean | Routledge, 2003 | 439 |
| `keay_spice_route` | John Keay | The Spice Route: A History | University of California Press, 2005 | 320 |
| `freedman_out_of_east` | Paul Freedman | Out of the East: Spices and the Medieval Imagination | Yale University Press, 2008 | 175 |
| `beaujard_worlds_v1` | Philippe Beaujard | The Worlds of the Indian Ocean, Vol. 1: From the Fourth Millennium BCE to the Sixth Century CE | Cambridge University Press, 2019 | 882 |
| `beaujard_worlds_v2` | Philippe Beaujard | The Worlds of the Indian Ocean, Vol. 2: From the Seventh Century to the Fifteenth Century CE | Cambridge University Press, 2019 | 1,081 |
| `anderson_history_spices` | Ian Anderson | The History and Natural History of Spices | The History Press, 2023 | 362 |
| `asher_benjamin_tudela` | Benjamin of Tudela, trans. and ed. A. Asher | The Itinerary of Rabbi Benjamin of Tudela, Vol. I | A. Asher & Co., 1840 | 53 |
| `schurz_manila_galleon` | William Lytle Schurz | The Manila Galleon (PhD thesis typescript) | University of California, 1915 | 173 |
| `gibb_ibn_battuta_v1` | Ibn Battuta, trans. H. A. R. Gibb | The Travels of Ibn Battuta, A.D. 1325–1354, Vol. I | Cambridge University Press for the Hakluyt Society, 1958 | 55 |
| `dunn_ibn_battuta` | Ross E. Dunn | The Adventures of Ibn Battuta: A Muslim Traveler of the 14th Century | Croom Helm, 1986 | 234 |
| `reid_age_of_commerce_v1` | Anthony Reid | Southeast Asia in the Age of Commerce, 1450–1680, Vol. 1: The Lands below the Winds | Yale University Press, 1988 | 154 |
| `konstam_spanish_galleon` | Angus Konstam | Spanish Galleon 1530–1690 | Osprey, 2004 | 21 |
| `suryadinata_zheng_he` | Leo Suryadinata (ed.) | Admiral Zheng He and Southeast Asia | ISEAS / International Zheng He Society, 2005 | 109 |
| `akamine_ryukyu_kingdom` | Mamoru Akamine, trans. Lina Terrell | The Ryukyu Kingdom: Cornerstone of East Asia | University of Hawai‘i Press, 2017 | 115 |
| `abulafia_boundless_sea` | David Abulafia | The Boundless Sea: A Human History of the Oceans | Allen Lane, 2019 | 1,080 |
| `benton_world_at_sea` | Lauren Benton and Nathan Perl-Rosenthal (eds) | A World at Sea: Maritime Practices and Global History | University of Pennsylvania Press, 2020 | 67 |
| `villamar_portuguese_merchants` | Cuauhtémoc Villamar | Portuguese Merchants in the Manila Galleon System, 1565–1600 | Routledge, 2021 | 148 |
| `smits_early_ryukyuan` | Gregory Smits | Early Ryukyuan History: A New Model | University of Hawai‘i Press, 2024 | 173 |
| `giraldez_age_of_trade` | Arturo Giraldez | The Age of Trade: The Manila Galleons and the Dawn of the Global Economy | Rowman & Littlefield, 2015 | 281 |
| `dreyer_zheng_he` | Edward L. Dreyer | Zheng He: China and the Oceans in the Early Ming Dynasty, 1405–1433 | Pearson Longman, 2007 | 175 |

Total: 7,496 routes, 20,107 route legs, 13,873 place records, 330 chapters.

The table lists the first 12 books (added by 4 December 2026) and then the 13 added on 5 December 2026 (Giraldez last, added that afternoon), and last Dreyer's Zheng He, added on 6 December 2026; the website sorts all 26 by year. `Full Bibliography.md` in the project folder (published as `BIBLIOGRAPHY_Chicago.md` in the public repository) is the Chicago full-note bibliography of all 26 books. `NEW_BOOKS_2026-12-05.md` in the project folder is the report on the second 12: full citations, which edition or copy was used, page-reference schemes and every judgment call. Read it before touching those books. In short:

- There are two Zheng He books: Suryadinata's edited collection (2005, `suryadinata_zheng_he`) and Dreyer's biography (2007, `dreyer_zheng_he`). Dreyer is an Internet Archive scan with an OCR text layer, cites printed pages, and is checked with `--ocr`; its report is the second addendum in `NEW_BOOKS_2026-12-05.md`.
- Two of the new books are EPUBs (Abulafia, Benton); both cite printed pages taken from the e-book's page-break marks. The Abulafia PDF is in `_superseded/` and is not used.
- Schurz is the 1915 thesis typescript as OCR page files in a zip; it cites scan leaves (`scan 139`) because its page numbers restart in every chapter. Benjamin of Tudela was OCR'd from a scan (`pipeline/ocr/tudela_ocr.pdf`).
- `pipeline/scripts/prep_new_books.py` rebuilds the text files for the new 12, `make_new_manifests.py` their book and chapter lists, `verify_quotes.py` checks any extract file's structure and quotes against the page text (add `--ocr` for Tudela, Schurz, Gibb, Dunn and Dreyer), and `check_keys.py <book_id>` audits place codes within a book.
- The site is also published at https://edgeoinnovations-resources.github.io/spice-trade-routes/ from the public repository `edgeoinnovations-resources/spice-trade-routes` (GitHub Pages deploys the `atlas` folder on every push to `main`). The repository holds the site, scripts and extracts but no book files or book text. Publish only when the owner asks.

The years are those of the editions in the folder. Pires wrote around 1512–15; Beaujard's French original appeared in 2012. The owner was told this and has not asked for a change.

## What is in the folder

- **The 26 book files.** Renamed to their titles at the owner's request. Do not rename or move them; `pipeline/books.json` refers to them by file name.
- **`atlas/`** is the website.
  - `index.html`, `style.css`, `app.js`: the whole app, no build step.
  - `serve.py`: local server. Run `python3 atlas/serve.py` and open `http://127.0.0.1:8817`. Port 8765 is used by another app on this machine.
  - `data/`: the GeoParquet output. `routes`, `route_legs` and `places` each exist as one all-books file and as one file per book in a subfolder; the app loads the per-book files. `books.parquet` and `chapters.parquet` are plain tables. The `basemap_*` files are Natural Earth land, lakes and rivers.
  - `vendor/` and `fonts/`: MapLibre GL, hyparquet and map fonts, all local so the site works offline.
- **`pipeline/`** is everything that produces the data.
  - `books.json`: the book list and metadata.
  - `chapters/<book_id>.json`: each book's chapter list, with file stems, titles and PDF page ranges.
  - `text/`: text extracted from each PDF, with a marker line at the start of every page. Chaudhuri was OCR'd.
  - `EXTRACTION_GUIDE.md`: the rules every extraction followed and the JSON format. Read this before touching the extracts.
  - `extract/<book_id>/<stem>.json`: one file per chapter with its places and routes. **This is the source of truth.** Everything in `atlas/data` is rebuilt from it.
  - `gazetteer_seed.csv`: 175 shared places with trusted coordinates.
  - `scripts/build_dataset.py`: rebuilds all of `atlas/data` from the extracts and writes `qa_report.txt`.
  - `scripts/router.py`: draws sea legs around land.
  - `scripts/merge_keys.py`: merges duplicate place codes within one book.
  - `scripts/parse_bruijn.py` and `bruijn_to_chapters.py`: build the Bruijn book from its voyage tables.
  - `agent_queue.md`: the extraction log, with route counts per chapter and a "Notes for the user" list of errata.
  - `qa_report.txt`: the builder's report from the last run.
  - `webbuild/shot.mjs`: takes a screenshot of the running site. `node shot.mjs <url> <out.png> [js to run in the page]`.

## How the data was made

1. Text was extracted from each PDF and split into chapters.
2. Each chapter was read in full by an extraction agent following `EXTRACTION_GUIDE.md`. The agent recorded every route the chapter describes: ordered waypoints, the mode of each leg (coastal sailing, open-sea crossing, overland, river, unknown), spices and other goods, carriers, vessels, season, journey time, period, a summary, page references and verbatim quotes. Routes that the text only implies are marked `implied`.
3. Each agent checked its quotes by script against the page text, so quotes are word for word. Page references are printed page numbers, except in the two Beaujard volumes, whose file has none; those cite "PDF n".
4. Bruijn is different. It is a set of voyage tables, not prose, so a script parsed 3,386 homeward voyages and grouped them into seven period chapters. Its counts are approximate.
5. `build_dataset.py` merges the places, draws the legs and writes the GeoParquet.

To rebuild after editing an extract: `python3 pipeline/scripts/build_dataset.py`. It takes two to three minutes with the leg cache warm and much longer if many new sea legs must be routed. Then read `pipeline/qa_report.txt`.

### Rules the builder follows

- **Place coordinates.** Seed gazetteer coordinates win. Otherwise the first chapter that defines a place sets it for that book.
- **Books disagree on purpose.** If another book puts the same place code more than 150 km away, the current book keeps its own author's location under a private code (`key__bookid`). The report lists these as BOOK PLACEMENT. Do not "fix" them by forcing one location.
- **Sea routing.** Legs run over a 0.05° land mask with straits opened. A sea leg that would need an absurd detour is drawn as a straight overland transfer and reported as NO SENSIBLE SEA PATH.
- **Arctic.** The sea is closed above 67.5°N except between 30°W and 60°E, so no route wanders through the Northwest or Northeast Passage.
- **Suez.** There is a portage across the isthmus. Post-1869 steamship routes use it too, because canal routing was never added.

## What the website does

- **Book cards**, sorted by publication year. Clicking one lists its chapters; clicking a chapter draws that chapter's routes.
- **Route list.** Each route has a colour square (click to isolate it, click more to add or remove), an era badge with its dates, and its spices as small coloured pills. Clicking the route opens a detail panel with summary, goods, carriers, season, quotes and source.
- **Spice panel, top-left of the map.** Routes that name a spice are thick, glow, and take the colour of their spice family. Other trade is thin and grey. A switch offers *Spice only*, *Highlight spice* (the default) and *All equal*. Clicking a family lights up only its routes.
- **Spice families and colours:** pepper red, cloves purple, nutmeg and mace orange, cinnamon and cassia brown, ginger/cardamom/turmeric gold, frankincense/myrrh/resins green, sandalwood/aloeswood/camphor blue, musk/nard/perfumes pink, other and unnamed spices slate. A route with several spices takes the colour of the first one listed. The matching rules are the `SPICE_FAMS` list at the top of `atlas/app.js`.
- **Timeline, bottom of the map.** It spans the current chapter's dates. Two handles narrow the period, named era bands jump to an era, a play button sweeps through time, and a histogram shows how many routes are active in each period, spice routes in dark red. The eras are the `ERAS` list at the top of `atlas/app.js`.
- **Line styles** show how goods moved: solid for coastal sailing, dashed for open sea, dotted for overland, fine dots for river.

A chapter whose routes name no spices (all of Bruijn) falls back to one colour per route, and the spice panel says so.

## Known gaps and imperfections

- **Ten legs are straight lines** because no sea path exists: Caspian crossings (the Caspian is landlocked), the Arctic stretch of the Northeast Passage, and a few hops of a few kilometres. These are expected.
- **Dense chapters.** Many Beaujard chapters hold 40–56 routes. The isolate, spice and timeline controls are how the owner reads them.
- **Scan gaps.** The Chaudhuri PDF is missing many pages, including most of the bullion section and the end of the conclusion. Tibbetts lacks pp. 365–366. The Pires volume is Vol. II only, so Books 1–5 are absent.
- **Errors in the books** were kept as printed and flagged in route summaries. The full list is under "Notes for the user" in `pipeline/agent_queue.md`.
- **Representative points.** Where a book names only a region, the route uses a region point marked `region` or `approximate`.
- **Timeline limits.** The whole time window cannot be dragged sideways, only its handles. Anderson has two plant-dispersal routes dated tens of millions of years ago; the timeline clamps them to 3500 BCE.

## Ideas offered to the owner but not built

- Route post-1869 voyages through the Suez Canal.
- A separate line style for legendary routes (Freedman's earthly paradise and Antillia).
- Animated flow along spice routes, pulsing rings on spice-growing places, and grouping the route list by era.

Do not build these unless the owner asks.

## Working rules

- Treat `pipeline/extract/` as the source of truth and `atlas/data/` as disposable output. Never hand-edit the Parquet files.
- Stay faithful to each book. Do not add routes or facts from general knowledge, and do not alter quotes.
- If you add or change places in a book, check that one place has one code within that book (`merge_keys.py`) and that one code does not cover two different places.
- After any change to the app, take a screenshot with `shot.mjs` and look at it before telling the owner it works.
- The local server may or may not be running. If the page does not load, start it with `python3 atlas/serve.py`.
- This folder is not a git repository, so there is no undo. Copy a file before a large edit.
