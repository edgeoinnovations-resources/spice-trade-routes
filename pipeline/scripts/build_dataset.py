"""Build the atlas GeoParquet layers from the per-chapter extraction JSON.

Inputs : pipeline/books.json, pipeline/gazetteer_seed.csv, pipeline/extract/<book_id>/*.json
Outputs: atlas/data/{books,chapters}.parquet            (tables)
         atlas/data/{routes,route_legs,places}.parquet   (GeoParquet, EPSG:4326)
         atlas/data/basemap_*.parquet                    (GeoParquet basemap)
         pipeline/qa_report.txt
"""
from __future__ import annotations

import csv
import glob
import json
import math
import os
import re
import sys

import geopandas as gpd
import pandas as pd
from shapely.geometry import LineString, Point

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import router  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
PIPE = os.path.join(ROOT, "pipeline")
OUT = os.path.join(ROOT, "atlas", "data")
os.makedirs(OUT, exist_ok=True)

COASTAL_TYPES = {"port", "emporium", "island", "cape", "strait", "production_region", "region"}
qa: list[str] = []


def km(a, b):
    return router.GEOD.inv(a[0], a[1], b[0], b[1])[2] / 1000


def chapter_sort(fname):
    stem = os.path.splitext(os.path.basename(fname))[0]
    m = re.match(r"ch(\d+)$", stem)
    if m:
        return (0, int(m.group(1)))
    m = re.match(r"a(\d+)$", stem)
    return (1, int(m.group(1)) if m else 0)


def as_list(v):
    if v is None:
        return []
    if isinstance(v, list):
        return [str(x) for x in v if str(x).strip()]
    return [str(v)] if str(v).strip() else []


def page_str(v):
    return ", ".join(as_list(v))


# ---------------------------------------------------------------- gazetteer
gaz: dict[str, dict] = {}
with open(os.path.join(PIPE, "gazetteer_seed.csv"), encoding="utf-8") as f:
    for r in csv.DictReader(f):
        gaz[r["key"]] = {"name": r["name"], "type": r["type"], "lat": float(r["lat"]),
                         "lon": float(r["lon"]), "modern_location": r["modern_location"],
                         "notes": r["notes"], "source": "seed"}
for k, (name, lat, lon) in router.CHOKEPOINTS.items():
    gaz[k] = {"name": name, "type": "strait" if "strait" in k or "mandeb" in k else "cape",
              "lat": lat, "lon": lon, "modern_location": "", "source": "chokepoint"}

books = json.load(open(os.path.join(PIPE, "books.json"), encoding="utf-8"))
chapter_rows, route_rows, leg_rows, place_rows = [], [], [], []

for b in books:
    files = sorted(glob.glob(os.path.join(PIPE, "extract", b["book_id"], "*.json")), key=chapter_sort)
    mpath = os.path.join(PIPE, "chapters", f'{b["book_id"]}.json')
    manifest = {m["stem"]: (i, m) for i, m in enumerate(json.load(open(mpath, encoding="utf-8")))} if os.path.exists(mpath) else {}
    if manifest:
        stem_of = lambda f: os.path.splitext(os.path.basename(f))[0]
        for f in files:
            if stem_of(f) not in manifest:
                qa.append(f"FILE NOT IN MANIFEST {f}")
        files = sorted(files, key=lambda f: manifest.get(stem_of(f), (999, None))[0])
    b["chapters_extracted"] = len(files)
    for order, fp in enumerate(files):
        try:
            d = json.load(open(fp, encoding="utf-8"))
        except Exception as e:  # noqa: BLE001
            qa.append(f"BAD JSON {fp}: {e}")
            continue
        ch = dict(d.get("chapter", {}))
        man = manifest.get(os.path.splitext(os.path.basename(fp))[0], (None, None))[1]
        if man:  # manifest is authoritative for label / number / title
            ch["label"] = man["label"]
            ch["number"] = man["number"]
            if man["title"]:
                ch["title"] = man["title"]
        ckey = f'{b["book_id"]}:{os.path.splitext(os.path.basename(fp))[0]}'
        # register places (seed coordinates win; first extraction otherwise)
        local, alias = {}, {}
        for p in d.get("places", []):
            k = p.get("key")
            if not k:
                continue
            try:
                lat, lon = float(p.get("lat")), float(p.get("lon"))
            except (TypeError, ValueError):
                lat = lon = None
            debated = "debated" in gaz.get(k, {}).get("notes", "")
            if k in gaz and lat is not None and p.get("coord_confidence") != "region" \
                    and km((gaz[k]["lon"], gaz[k]["lat"]), (lon, lat)) > (150 if debated else 600):
                # same key, clearly a different place (e.g. Tana/Thane vs Tana on the Don)
                nk = f"{k}__{ckey.replace(':', '_')}"
                qa.append(f"KEY CLASH {k}: {ckey} place at {lat},{lon} kept separate as {nk}")
                alias[k] = nk
                k = nk
            local[k] = p
            if k not in gaz and lat is not None:
                gaz[k] = {"name": p.get("name", k), "type": p.get("type", "port"), "lat": lat,
                          "lon": lon, "modern_location": p.get("modern_location", ""),
                          "source": ckey}
            elif k in gaz and lat is not None:
                dkm = km((gaz[k]["lon"], gaz[k]["lat"]), (lon, lat))
                src = gaz[k].get("source", "")
                other_book = src not in ("seed", "chokepoint") and not src.startswith(b["book_id"] + ":")
                if dkm > 150 and other_book and p.get("coord_confidence") != "region":
                    # another book placed this site elsewhere: keep this author's placement
                    nk = f"{k}__{b['book_id']}"
                    if nk not in gaz:
                        gaz[nk] = {"name": p.get("name", k), "type": p.get("type", "port"), "lat": lat,
                                   "lon": lon, "modern_location": p.get("modern_location", ""),
                                   "source": ckey}
                        qa.append(f"BOOK PLACEMENT {k}: {ckey} places it at {lat},{lon}, "
                                  f"{dkm:.0f} km from {src}; kept as {nk}")
                    alias[k] = nk
                    local.pop(k, None); local[nk] = p
                elif dkm > 150 and p.get("coord_confidence") != "region":
                    qa.append(f"COORD CONFLICT {k}: {ckey} gives {lat},{lon}; using "
                              f"{gaz[k]['lat']},{gaz[k]['lon']} ({gaz[k]['source']}), {dkm:.0f} km")

        on_route = set()
        n_routes = 0
        for ri, r in enumerate(d.get("routes", [])):
            wps = [alias.get(w, w) for w in r.get("waypoints", []) if w]
            missing = [w for w in wps if w not in gaz]
            if missing:
                qa.append(f"MISSING PLACE {ckey} route {r.get('key')}: {missing}")
                wps = [w for w in wps if w in gaz]
            if len(wps) < 2:
                qa.append(f"SKIPPED ROUTE (<2 waypoints) {ckey}: {r.get('key')} {r.get('name')}")
                continue
            leg_modes = {}
            for lg in r.get("legs", []):
                leg_modes[(alias.get(lg.get("from"), lg.get("from")), alias.get(lg.get("to"), lg.get("to")))] = (lg.get("mode", "unknown"), lg.get("note", ""))
            all_coords, modes, route_legs = [], [], []
            rkey = f'{b["book_id"]}:{r.get("key") or f"r{ri}"}'
            for li, (a, c) in enumerate(zip(wps, wps[1:])):
                mode, note = leg_modes.get((a, c), leg_modes.get((c, a), ("unknown", "")))
                pa, pc = gaz[a], gaz[c]
                draw = mode
                if mode in ("unknown", "", None, "mixed"):
                    draw = "sea_coastal" if (pa["type"] in COASTAL_TYPES and pc["type"] in COASTAL_TYPES) else "land"
                coords, how = router.leg_geometry((pa["lon"], pa["lat"]), (pc["lon"], pc["lat"]), draw,
                                                  explicit=mode in ("sea_coastal", "sea_open"))
                if how == "overland_transfer":
                    qa.append(f"NO SENSIBLE SEA PATH {rkey} leg {a}->{c} ({mode}): drawn as overland transfer")
                coords = router.unwrap(coords)
                if all_coords:
                    shift = round((all_coords[-1][0] - coords[0][0]) / 360) * 360
                    coords = [(x + shift, y) for x, y in coords]
                route_legs.append({"book_id": b["book_id"], "chapter_key": ckey, "route_key": rkey,
                                 "leg_index": li, "from_key": a, "to_key": c,
                                 "from_name": pa["name"], "to_name": pc["name"],
                                 "mode": mode or "unknown", "drawn_as": how, "note": note,
                                 "geometry": LineString(coords)})
                all_coords += coords if not all_coords else coords[1:]
                modes.append(mode or "unknown")
                on_route.update([a, c])
            # shift the whole route by k*360 so as much of it as possible lies in [-180, 180]
            best = min((sum(not -180 <= x + k * 360 <= 180 for x, _ in all_coords), abs(k), k) for k in (-1, 0, 1))[2]
            if best:
                sh = best * 360
                all_coords = [(x + sh, y) for x, y in all_coords]
                for lr in route_legs:
                    lr["geometry"] = LineString([(x + sh, y) for x, y in lr["geometry"].coords])
            leg_rows.extend(route_legs)
            quotes = r.get("quotes", []) or []
            com = r.get("commodities", {}) or {}
            route_rows.append({
                "book_id": b["book_id"], "chapter_key": ckey, "chapter_order": order,
                "route_key": rkey, "route_index": n_routes, "name": r.get("name", ""),
                "route_kind": r.get("route_kind", "trade"),
                "waypoint_keys": wps, "waypoint_names": [gaz[w]["name"] for w in wps],
                "leg_modes": modes,
                "spices": as_list(com.get("spices")), "other_goods": as_list(com.get("other")),
                "carriers": as_list(r.get("carriers")), "vessels": as_list(r.get("vessels")),
                "seasonality": r.get("seasonality", ""), "duration": r.get("duration", ""),
                "method": r.get("method", ""), "period_label": r.get("period_label", ""),
                "period_start": r.get("period_start"), "period_end": r.get("period_end"),
                "summary": r.get("summary", ""), "evidence": r.get("evidence", ""),
                "pages": page_str(r.get("pages")),
                "quotes_json": json.dumps(quotes, ensure_ascii=False),
                "geometry": LineString(all_coords),
            })
            n_routes += 1

        for k, p in local.items():
            if k not in gaz:
                qa.append(f"PLACE WITHOUT COORDS {ckey}: {k}")
                continue
            g = gaz[k]
            q = p.get("quote") or {}
            place_rows.append({
                "book_id": b["book_id"], "chapter_key": ckey, "place_key": k,
                "name": p.get("name") or g["name"], "historical_names": as_list(p.get("historical_names")),
                "modern_location": p.get("modern_location") or g["modern_location"],
                "type": p.get("type") or g["type"], "coord_confidence": p.get("coord_confidence", ""),
                "role": p.get("role", ""), "spices": as_list(p.get("spices")),
                "pages": page_str(p.get("pages")),
                "quote_text": q.get("text", "") if isinstance(q, dict) else str(q),
                "quote_page": q.get("page", "") if isinstance(q, dict) else "",
                "on_route": k in on_route,
                "geometry": Point(g["lon"], g["lat"]),
            })
        # waypoints used on routes but not described in places (e.g. chokepoints)
        for k in on_route - set(local):
            g = gaz[k]
            place_rows.append({
                "book_id": b["book_id"], "chapter_key": ckey, "place_key": k, "name": g["name"],
                "historical_names": [], "modern_location": g["modern_location"], "type": g["type"],
                "coord_confidence": "", "role": "", "spices": [], "pages": "", "quote_text": "",
                "quote_page": "", "on_route": True, "geometry": Point(g["lon"], g["lat"]),
            })
        chapter_rows.append({
            "book_id": b["book_id"], "chapter_key": ckey, "chapter_order": order,
            "number": ch.get("number"), "label": ch.get("label", ""), "title": ch.get("title", ""),
            "printed_pages": str(ch.get("printed_pages", "")),
            "summary": ch.get("summary", ""), "period_label": ch.get("period_label", ""),
            "period_start": ch.get("period_start"), "period_end": ch.get("period_end"),
            "route_count": n_routes, "place_count": len(local),
        })

router.save_cache()


def to_int(v):
    try:
        return int(v)
    except (TypeError, ValueError):
        return None


books_df = pd.DataFrame([{k: b[k] for k in ("book_id", "title", "author", "year", "publisher", "file",
                                             "chapters_extracted")} for b in books])
books_df["route_count"] = books_df.book_id.map(pd.Series([r["book_id"] for r in route_rows]).value_counts()).fillna(0).astype(int)
books_df.to_parquet(os.path.join(OUT, "books.parquet"), index=False)

ch_df = pd.DataFrame(chapter_rows)
for c in ("number", "period_start", "period_end"):
    if c in ch_df:
        ch_df[c] = ch_df[c].map(to_int).astype("Int64")
ch_df.to_parquet(os.path.join(OUT, "chapters.parquet"), index=False)


def write_geo(rows, name, sort):
    if not rows:
        qa.append(f"EMPTY LAYER {name}")
        return
    g = gpd.GeoDataFrame(rows, geometry="geometry", crs="EPSG:4326").sort_values(sort)
    for c in ("period_start", "period_end"):
        if c in g:
            g[c] = g[c].map(to_int).astype("Int64")
    kw = dict(index=False, compression="snappy", write_covering_bbox=True)
    # all-books file (for DuckDB / QGIS analysis)
    g.to_parquet(os.path.join(OUT, f"{name}.parquet"), **kw)
    # one file per book: the map fetches only the book that is opened
    pdir = os.path.join(OUT, name)
    os.makedirs(pdir, exist_ok=True)
    for old in glob.glob(os.path.join(pdir, "*.parquet")):
        os.remove(old)
    for bid, part in g.groupby("book_id"):
        part.to_parquet(os.path.join(pdir, f"{bid}.parquet"), **kw)
    print(f"{name}: {len(g)} rows")


write_geo(route_rows, "routes", ["book_id", "chapter_order", "route_index"])
write_geo(leg_rows, "route_legs", ["book_id", "chapter_key", "route_key", "leg_index"])
write_geo(place_rows, "places", ["book_id", "chapter_key", "place_key"])

# basemap layers (built once)
for src, name, simp in (("ne_50m_land.zip", "basemap_land", 0.02),
                        ("ne_50m_rivers_lake_centerlines.zip", "basemap_rivers", 0.02),
                        ("ne_50m_lakes.zip", "basemap_lakes", 0.02)):
    out = os.path.join(OUT, f"{name}.parquet")
    if not os.path.exists(out):
        g = gpd.read_file(os.path.join(PIPE, "basedata", src))
        keep = [c for c in ("name", "scalerank") if c in g.columns]
        g = g[keep + ["geometry"]]
        g["geometry"] = g.geometry.simplify(simp, preserve_topology=True)
        g.to_parquet(out, index=False, compression="snappy")

with open(os.path.join(PIPE, "qa_report.txt"), "w", encoding="utf-8") as f:
    f.write("\n".join(qa) + "\n")
print(f"QA issues: {len(qa)}  (see pipeline/qa_report.txt)")
print(books_df[["book_id", "chapters_extracted", "route_count"]].to_string(index=False))
