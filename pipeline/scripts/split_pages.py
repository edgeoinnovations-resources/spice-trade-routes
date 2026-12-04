"""Split a pdftotext dump into one file with a marker per page giving PDF and printed page.
usage: split_pages.py <txt> <out> <spec>
spec: comma list of start:end:offset (printed = pdf - offset) or start:end:plate
e.g. 25:100:24,101:108:plate,109:220:32"""
import sys
src, out, spec = sys.argv[1], sys.argv[2], sys.argv[3]
rules = []
for r in spec.split(','):
    a, b, o = r.split(':'); rules.append((int(a), int(b), o))
def label(i):
    for a, b, o in rules:
        if a <= i <= b:
            return "illustration plate" if o == 'plate' else f"p.{i-int(o)}"
    return "unnumbered"
pages = open(src, encoding='utf-8').read().split('\f')
with open(out, 'w', encoding='utf-8') as f:
    for i, p in enumerate(pages, 1):
        f.write(f"\n===== PDF page {i} | printed {label(i)} =====\n")
        f.write("\n".join(l.strip() for l in p.splitlines() if l.strip()))
