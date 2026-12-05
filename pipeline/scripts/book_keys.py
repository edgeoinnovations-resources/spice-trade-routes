"""book_keys.py <book_id> - list place keys already defined in this book's extract files
(key, lat, lon, name, chapters) so that later chapters reuse them."""
import glob, json, os, sys
PIPE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = {}
for f in sorted(glob.glob(os.path.join(PIPE, "extract", sys.argv[1], "*.json"))):
    for p in json.load(open(f, encoding="utf-8"))["places"]:
        P.setdefault(p["key"], [p["lat"], p["lon"], p.get("name", ""), []])[3].append(os.path.basename(f)[:-5])
for k, v in sorted(P.items()):
    print(f"{k}\t{v[0]}\t{v[1]}\t{v[2]}\t{','.join(v[3])}")
