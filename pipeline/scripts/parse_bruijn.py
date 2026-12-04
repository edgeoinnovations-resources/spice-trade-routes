"""Parse the voyage tables of Bruijn, Gaastra & Schöffer, Dutch-Asiatic Shipping vol. III
(homeward-bound voyages 5001-8401) from the pdftotext -layout dump."""
import json, re, sys
pages = open('pipeline/text/bruijn_dutch_asiatic_v3.txt', encoding='utf-8', errors='replace').read().split('\f')
DATE = re.compile(r'(\d{1,2}|-)\s*-\s*(\d{1,2}|\w{3,5}\.?)\s*-\s*(1[5-8]\d\d)|(?:Jan|Febr?|March|April|May|June|July|Aug|Sept|Oct|Nov|Dec|Winter|Summer|Spring|Autumn)\w*\.?\s*(1[5-8]\d\d)')
voyages = []
for pi, page in enumerate(pages, 1):
    lines = page.splitlines()
    hdr = next((i for i, l in enumerate(lines[:6]) if 'Departure' in l and 'Arrival' in l), None)
    if hdr is None:
        continue
    H = lines[hdr]
    c_dep, c_cape, c_arr = H.index('Departure'), H.index('Call at Cape'), H.index('Arrival')
    block = None
    for l in lines[hdr + 1:]:
        m = re.match(r'^[\s,.]*(\d{4}[A-Z]?)\s*\.\s*[\dlI]', l)
        if m:
            if block: voyages.append(block)
            block = {'no': m.group(1), 'pdf': pi, 'lines': []}
            continue
        if block is not None and l.strip():
            block['lines'].append(l)
    if block: voyages.append(block)

def cols(l, a, b):
    # take text whose start lies in [a-3, b-3)
    out = []
    for m in re.finditer(r'\S+(?:\s\S+)*', l):
        if a - 4 <= m.start() < b - 4:
            out.append(m.group(0))
    return ' '.join(out)

recs = []
for v in voyages:
    ls = v['lines']
    if not ls:
        continue
    first = ls[0]
    page_lines = pages[v['pdf'] - 1].splitlines()
    H = next(l for l in page_lines[:6] if 'Departure' in l)
    c_dep, c_cape, c_arr = H.index('Departure'), H.index('Call at Cape'), H.index('Arrival')
    ship = re.split(r'\s{2,}', first.strip())[0]
    dep = ' | '.join(cols(l, c_dep, c_cape) for l in ls[:4])
    cape = ' | '.join(cols(l, c_cape, c_arr) for l in ls[:4])
    arr = ' | '.join(cols(l, c_arr, 999) for l in ls[:4])
    def year(s):
        m = re.search(r'(1[5-8]\d\d)', s); return int(m.group(1)) if m else None
    def place(s):
        toks = [t.strip() for t in s.split('|')]
        toks = [t for t in toks if t and not re.search(r'\d', t) and not re.match(r'^(Jan|Feb|March|April|May|June|July|Aug|Sept|Oct|Nov|Dec|Winter|Summer)', t)]
        return toks[0] if toks else ''
    def fdate(s):
        m = re.search(r'(\d{1,2})\s*-\s*(\d{1,2})\s*-\s*(1[5-8]\d\d)', s.replace('l', '1').replace('O', '0'))
        return f"{m.group(3)}-{int(m.group(2)):02d}-{int(m.group(1)):02d}" if m else None
    tm = re.match(r'\s*\S.*?\s{2,}(\d{2,4})', first)
    recs.append({'no': v['no'], 'pdf': v['pdf'], 'ship': ship, 'dep_year': year(dep), 'dep_place': place(dep),
                 'dep_date': fdate(dep), 'arr_date': fdate(arr),
                 'cape': 'call' if re.search(r'\d', cape) else ('no call' if 'no call' in cape.lower() else 'unknown'),
                 'arr_year': year(arr), 'arr_place': place(arr), 'tons': int(tm.group(1)) if tm else None,
                 'not_used': 'Not used' in first})
json.dump(recs, open('pipeline/basedata/bruijn_voyages.json', 'w'), indent=0)
print(len(recs), 'voyages parsed')
from collections import Counter
print(Counter(r['dep_place'] for r in recs).most_common(40))
print(Counter(r['arr_place'] for r in recs).most_common(25))
print(sum(1 for r in recs if r['dep_year'] is None), 'without dep year')
