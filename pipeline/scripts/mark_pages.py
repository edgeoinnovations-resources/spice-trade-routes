"""Write pipeline/text/<book_id>_pages.txt: one marker per PDF page, with the PDF's own page
label when it has one. usage: mark_pages.py <book_id> <pdf> [<raw text with \f page breaks>]"""
import re, sys
import fitz
bid, pdf = sys.argv[1], sys.argv[2]
raw = sys.argv[3] if len(sys.argv) > 3 else f"pipeline/text/{bid}.txt"
pages = open(raw, encoding="utf-8", errors="replace").read().split("\f")
doc = fitz.open(pdf)
with open(f"pipeline/text/{bid}_pages.txt", "w", encoding="utf-8") as f:
    for i, p in enumerate(pages, 1):
        lab = doc[i - 1].get_label() if i <= doc.page_count else ""
        lab = f"label {lab}" if lab else "no label (use the printed page number on the page if visible, else PDF page)"
        f.write(f"\n===== PDF page {i} | {lab} =====\n")
        f.write("\n".join(re.sub(r"[ \t]+", " ", l).strip() for l in p.splitlines() if l.strip()))
print(bid, len(pages))
