"""Realistic route geometry for historical trade routes.

Sea legs are routed over a 0.05-degree land/water raster (Natural Earth 10m land) with a
least-cost path:
  * sea_coastal  - cost rises with distance from shore, so paths hug the coast
  * sea_open     - near-uniform cost, so paths take the direct open-water crossing
Land / river / unknown legs are drawn as densified great-circle segments.

Paths never cross land on the raster (no Suez Canal / Panama Canal exist in Natural Earth
land, which suits pre-modern routes). Results are cached per leg.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import zipfile

import numpy as np
from pyproj import Geod
from scipy import ndimage
from skimage.graph import MCP_Geometric

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.join(HERE, "..", "basedata")
RES = 0.05  # degrees per cell
NX, NY = int(360 / RES), int(180 / RES)
GEOD = Geod(ellps="WGS84")

# Sea chokepoints / capes used as routing waypoints. Coordinates are in open water.
CHOKEPOINTS = {
    "strait_of_malacca": ("Strait of Malacca", 3.2, 100.6),
    "singapore_strait": ("Singapore Strait", 1.2, 104.0),
    "sunda_strait": ("Sunda Strait", -6.05, 105.75),
    "lombok_strait": ("Lombok Strait", -8.75, 115.75),
    "makassar_strait": ("Makassar Strait", -2.0, 118.3),
    "torres_strait": ("Torres Strait", -10.4, 142.3),
    "bab_el_mandeb": ("Bab el-Mandeb", 12.6, 43.35),
    "strait_of_hormuz": ("Strait of Hormuz", 26.5, 56.6),
    "cape_guardafui": ("Cape Guardafui", 11.9, 51.6),
    "cape_comorin": ("Cape Comorin", 7.7, 77.5),
    "palk_strait": ("Palk Strait", 10.0, 79.7),
    "cape_of_good_hope": ("Cape of Good Hope", -35.2, 19.5),
    "strait_of_gibraltar": ("Strait of Gibraltar", 35.95, -5.6),
    "strait_of_magellan": ("Strait of Magellan", -52.45, -69.0),
    "cape_horn": ("Cape Horn", -56.5, -67.3),
}

_MASK = None  # bool land mask, row 0 = lat 90, col 0 = lon -180

# Narrow straits that vanish at 0.05 deg; carved open as water channels (lon, lat polylines).
CHANNELS = [
    [(29.2, 41.35), (29.08, 41.12), (28.98, 40.98)],          # Bosporus
    [(26.75, 40.5), (26.45, 40.25), (26.2, 40.05)],           # Dardanelles
    [(-68.4, -52.4), (-70.0, -52.7), (-70.9, -53.6), (-72.0, -53.4), (-73.5, -52.6),
     (-74.6, -52.6)],                                         # Strait of Magellan
    [(103.6, 1.25), (104.3, 1.25)],                           # Singapore Strait
    [(36.4, 45.4), (36.6, 45.2)],                             # Kerch Strait
]


def land_mask() -> np.ndarray:
    global _MASK
    if _MASK is not None:
        return _MASK
    cache = os.path.join(BASE, f"land_mask_{RES}.npy")
    if os.path.exists(cache):
        _MASK = _close_arctic(np.load(cache))
        return _MASK
    import geopandas as gpd
    from rasterio import features
    from rasterio.transform import from_origin

    land = gpd.read_file(os.path.join(BASE, "ne_10m_land.zip"))
    tr = from_origin(-180, 90, RES, RES)
    m = features.rasterize(((g, 1) for g in land.geometry), out_shape=(NY, NX),
                           transform=tr, fill=0, dtype="uint8", all_touched=False)
    m = m.astype(bool)
    for line in CHANNELS:
        for (x1, y1), (x2, y2) in zip(line, line[1:]):
            n = int(max(abs(x2 - x1), abs(y2 - y1)) / RES * 3) + 2
            for t in np.linspace(0, 1, n):
                r, c = _to_cell(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, -180)
                m[r - 1:r + 2, c - 1:c + 2] = False
    # keep only ocean-connected water as navigable (lakes and closed lagoons become land)
    lab, _ = ndimage.label(~m, structure=np.ones((3, 3)))
    ocean = lab == lab[_to_cell(-30, 0, -180)]
    _MASK = ~ocean
    np.save(cache, _MASK)
    _MASK = _close_arctic(_MASK)
    return _MASK


ARCTIC_LAT = 67.5          # no pre-modern Northwest or Northeast Passage
ARCTIC_OPEN = (-30, 60)    # ...but the Norwegian/Barents seas (North Cape route) stay open


def _close_arctic(m: np.ndarray) -> np.ndarray:
    m = m.copy()
    rmax = int((90 - ARCTIC_LAT) / RES)
    c0 = int((ARCTIC_OPEN[0] + 180) / RES); c1 = int((ARCTIC_OPEN[1] + 180) / RES)
    m[:rmax, :c0] = True
    m[:rmax, c1:] = True
    return m


def _frame_mask(shift: bool) -> np.ndarray:
    """shift=True gives a 0..360 longitude frame (for Pacific crossings)."""
    m = land_mask()
    return np.roll(m, -NX // 2, axis=1) if shift else m


def _to_cell(lon, lat, lon0):
    c = int(round((lon - lon0) / RES - 0.5))
    r = int(round((90 - lat) / RES - 0.5))
    return r, c


def _to_lonlat(r, c, lon0):
    return lon0 + (c + 0.5) * RES, 90 - (r + 0.5) * RES


def _snap_water(water, r, c, max_rad=240):
    if 0 <= r < water.shape[0] and 0 <= c < water.shape[1] and water[r, c]:
        return r, c
    for rad in range(1, max_rad):
        r0, r1 = max(r - rad, 0), min(r + rad + 1, water.shape[0])
        c0, c1 = max(c - rad, 0), min(c + rad + 1, water.shape[1])
        sub = water[r0:r1, c0:c1]
        if sub.any():
            rr, cc = np.nonzero(sub)
            d = (rr + r0 - r) ** 2 + (cc + c0 - c) ** 2
            i = int(np.argmin(d))
            return int(rr[i] + r0), int(cc[i] + c0)
    return None


def _clear(water, a, b):
    """True if the straight raster line a->b stays on water."""
    n = int(max(abs(b[0] - a[0]), abs(b[1] - a[1]))) + 1
    rs = np.linspace(a[0], b[0], n * 2 + 1).round().astype(int)
    cs = np.linspace(a[1], b[1], n * 2 + 1).round().astype(int)
    return bool(water[rs, cs].all())


def _string_pull(water, pts):
    """Remove grid zig-zags: keep the farthest visible point each step."""
    out = [pts[0]]
    i = 0
    while i < len(pts) - 1:
        j = len(pts) - 1
        # binary-ish search downward for the farthest visible point
        step = max(1, (j - i) // 64)
        while j > i + 1 and not _clear(water, pts[i], pts[j]):
            j -= step if j - step > i + 1 else 1
        out.append(pts[j])
        i = j
    return out


def sea_path(lon1, lat1, lon2, lat2, mode="sea_coastal"):
    """Least-cost water path. Returns list of (lon, lat) or None."""
    shift = abs(lon2 - lon1) > 180
    lon0 = 0.0 if shift else -180.0
    if shift:
        lon1, lon2 = lon1 % 360, lon2 % 360
    land = _frame_mask(shift)
    water_full = ~land
    r1, c1 = _to_cell(lon1, lat1, lon0)
    r2, c2 = _to_cell(lon2, lat2, lon0)

    span = max(abs(r2 - r1), abs(c2 - c1))
    for margin_frac in (0.35, 0.8, 1.6, 4.0):
        margin = int(max(120, span * margin_frac))
        R0, R1 = max(min(r1, r2) - margin, 0), min(max(r1, r2) + margin + 1, NY)
        C0, C1 = max(min(c1, c2) - margin, 0), min(max(c1, c2) + margin + 1, NX)
        water = water_full[R0:R1, C0:C1]
        s = _snap_water(water, r1 - R0, c1 - C0)
        e = _snap_water(water, r2 - R0, c2 - C0)
        if s is None or e is None:
            return None
        dist = ndimage.distance_transform_edt(water) * RES  # degrees from land
        if mode == "sea_coastal":
            cost = 1.0 + 3.0 * np.clip(dist - 0.25, 0, 2.0) / 2.0
        else:
            cost = 1.0 + 0.8 * (dist < 0.15)
        # equal-area-ish correction: E-W cells shrink with latitude
        lats = 90 - (np.arange(R0, R1) + 0.5) * RES
        cost = cost * (0.35 + 0.65 * np.cos(np.radians(lats)))[:, None]
        cost = np.where(water, cost, np.inf)
        mcp = MCP_Geometric(cost, fully_connected=True)
        costs, _ = mcp.find_costs([s], [e])
        if not np.isfinite(costs[e]):
            continue
        path = mcp.traceback(e)
        path = _string_pull(water, path)
        return [_to_lonlat(r + R0, c + C0, lon0) for r, c in path]
    return None


def great_circle(lon1, lat1, lon2, lat2, step_km=60):
    d = GEOD.inv(lon1, lat1, lon2, lat2)[2] / 1000
    n = max(int(d / step_km), 1)
    mids = GEOD.npts(lon1, lat1, lon2, lat2, n - 1) if n > 1 else []
    return [(lon1, lat1), *mids, (lon2, lat2)]


def _cache_path():
    return os.path.join(BASE, "leg_cache.json")


_CACHE = None


def _cache():
    global _CACHE
    if _CACHE is None:
        p = _cache_path()
        _CACHE = json.load(open(p)) if os.path.exists(p) else {}
    return _CACHE


def save_cache():
    if _CACHE is not None:
        json.dump(_CACHE, open(_cache_path(), "w"))


SUEZ_MED = (32.3, 31.3)   # Pelusium / Mediterranean side
SUEZ_RED = (32.55, 29.9)  # Clysma / Gulf of Suez


def _via_suez(a, b, mode):
    best = None
    for p1, p2 in ((SUEZ_MED, SUEZ_RED), (SUEZ_RED, SUEZ_MED)):
        s1 = sea_path(a[0], a[1], p1[0], p1[1], mode)
        s2 = sea_path(p2[0], p2[1], b[0], b[1], mode)
        if not s1 or not s2:
            continue
        c = [a, *s1, p1, *great_circle(*p1, *p2)[1:-1], p2, *s2, b]
        if best is None or path_km(c) < path_km(best):
            best = c
    return best


def path_km(coords):
    return sum(GEOD.inv(x1, y1, x2, y2)[2] for (x1, y1), (x2, y2) in zip(coords, coords[1:])) / 1000


def leg_geometry(a, b, mode, explicit=False):
    """a, b = (lon, lat). Returns (coords, how) where how notes the method used.
    explicit=True means the book itself says this leg went by sea, so a longer
    all-water path (e.g. India -> China via Malacca) is accepted."""
    key = hashlib.md5(json.dumps([round(a[0], 3), round(a[1], 3), round(b[0], 3),
                                  round(b[1], 3), mode]).encode()).hexdigest()
    c = _cache()
    if key in c and not (explicit and c[key]["how"] == "overland_transfer"):
        return c[key]["coords"], c[key]["how"]
    if explicit:
        key += "|x"
        if key in c:
            return c[key]["coords"], c[key]["how"]
    if mode in ("sea_coastal", "sea_open"):
        p = sea_path(a[0], a[1], b[0], b[1], mode)
        gc_km = GEOD.inv(a[0], a[1], b[0], b[1])[2] / 1000
        limit = max(3.5 * gc_km, gc_km + 5000) if explicit else max(2.5 * gc_km, gc_km + 2500)
        if p and len(p) >= 2 and path_km([a, *p, b]) <= limit:
            coords, how = [a, *p, b], mode
        else:
            # The only all-water link is absurd (e.g. Mediterranean -> Indian Ocean round
            # Africa, which no pre-modern cargo took). Try the Suez isthmus portage; failing
            # that, draw the overland transfer.
            comp = _via_suez(a, b, mode)
            if comp and path_km(comp) <= limit:
                coords, how = comp, "via_suez_portage"
            else:
                coords, how = great_circle(*a, *b), "overland_transfer"
    else:
        coords, how = great_circle(*a, *b), "great_circle"
    coords = [(round(x, 4), round(y, 4)) for x, y in coords]
    c[key] = {"coords": coords, "how": how}
    return coords, how


def unwrap(coords):
    """Make longitudes continuous so lines never jump across the antimeridian."""
    out = []
    prev = None
    for x, y in coords:
        if prev is not None:
            while x - prev > 180:
                x -= 360
            while prev - x > 180:
                x += 360
        out.append((x, y))
        prev = x
    return out
