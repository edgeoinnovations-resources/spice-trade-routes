"""check_keys.py <book_id> - within-book place-key audit.
Lists (1) keys whose coordinates differ by more than 25 km between chapters (one key, two places?)
and (2) different keys within 12 km of each other or with the same name (one place, two keys?).
Read-only; fix with merge_keys.py or by editing the chapter files."""
import csv, glob, json, math, os, re, sys
PIPE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
bid = sys.argv[1]
def km(a, b):
    return math.hypot((a[0] - b[0]) * 111, (a[1] - b[1]) * 111 * math.cos(math.radians((a[0] + b[0]) / 2)))
seed = {r["key"]: (float(r["lat"]), float(r["lon"])) for r in csv.DictReader(open(os.path.join(PIPE, "gazetteer_seed.csv"), encoding="utf-8"))}
P = {}
for f in sorted(glob.glob(os.path.join(PIPE, "extract", bid, "*.json"))):
    st = os.path.basename(f)[:-5]
    for p in json.load(open(f, encoding="utf-8"))["places"]:
        P.setdefault(p["key"], []).append((st, p["lat"], p["lon"], p.get("name", ""), p.get("coord_confidence", "")))
print(f"== {bid}: {len(P)} keys")
for k, v in sorted(P.items()):
    ref = seed.get(k, (v[0][1], v[0][2]))
    far = [(s, la, lo) for s, la, lo, _, _ in v if km(ref, (la, lo)) > 25]
    if far:
        print(f"SPREAD {k}: ref {ref} ({'seed' if k in seed else v[0][0]}) vs " + ", ".join(f"{s} {la},{lo} ({km(ref,(la,lo)):.0f} km)" for s, la, lo in far))
keys = sorted(P)
norm = lambda s: re.sub(r"[^a-z]", "", s.lower().split("(")[0])
for i, a in enumerate(keys):
    for b in keys[i + 1:]:
        pa, pb = P[a][0], P[b][0]
        d = km((pa[1], pa[2]), (pb[1], pb[2]))
        if d < 12 or (norm(pa[3]) and norm(pa[3]) == norm(pb[3])):
            if "region" in (pa[4], pb[4]) and d >= 1 and norm(pa[3]) != norm(pb[3]):
                continue
            print(f"NEAR {a} [{pa[3]}] ~ {b} [{pb[3]}]: {d:.0f} km")
