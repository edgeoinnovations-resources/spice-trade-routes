"""find_heads.py <raw.txt> <min_pdf_page> <regex>...  -> first PDF page (>= min) whose first 6 lines match each regex"""
import re, sys
pages = open(sys.argv[1], encoding='utf-8', errors='replace').read().split('\f')
start = int(sys.argv[2])
for rx in sys.argv[3:]:
    hit = None
    for i in range(start - 1, len(pages)):
        head = ' '.join(l.strip() for l in pages[i].splitlines() if l.strip())[:400]
        if re.search(rx, head, re.I):
            hit = i + 1; break
    print(f"{hit}\t{rx}")
    if hit: start = hit + 1
