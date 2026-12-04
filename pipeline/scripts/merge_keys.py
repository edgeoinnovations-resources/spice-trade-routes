"""Merge within-book duplicate place keys.  Usage: merge_keys.py <book_id> groups.json
groups.json = [[canonical, dup1, dup2, ...], ...]. If a seed-gazetteer key is in a group it becomes canonical."""
import json, glob, sys, csv, os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
book, gfile = sys.argv[1], sys.argv[2]
seed = {r['key'] for r in csv.DictReader(open(os.path.join(ROOT, 'gazetteer_seed.csv')))}
REN = {}
for g in json.load(open(gfile)):
    s = [k for k in g if k in seed]
    c = s[0] if s else g[0]
    for k in g:
        if k != c: REN[k] = c
def canon(k):
    while k in REN: k = REN[k]
    return k
for f in sorted(glob.glob(os.path.join(ROOT, 'extract', book, '*.json'))):
    d = json.load(open(f)); keep = {}; n = 0
    for p in d['places']:
        k = canon(p['key'])
        if k != p['key']: n += 1
        p.setdefault('historical_names', [])
        if k in keep:
            t = keep[k]
            for h in [p['name']] + p['historical_names']:
                if h and h != t['name'] and h not in t['historical_names']: t['historical_names'].append(h)
            continue
        if k != p['key']:
            if p['name'] not in p['historical_names']: p['historical_names'].append(p['name'])
            p['key'] = k
        keep[k] = p
    d['places'] = list(keep.values())
    for r in d['routes']:
        w = [canon(x) for x in r['waypoints']]
        r['waypoints'] = [x for i, x in enumerate(w) if i == 0 or x != w[i-1]]
        legs = []
        for l in r['legs']:
            l['from'], l['to'] = canon(l['from']), canon(l['to'])
            if l['from'] != l['to']: legs.append(l)
        r['legs'] = legs
    json.dump(d, open(f, 'w'), ensure_ascii=False, indent=1)
    bad = [r['key'] for r in d['routes'] if len(r['waypoints']) < 2]
    if n or bad: print(os.path.basename(f), 'renamed', n, 'routes<2wps', bad)
