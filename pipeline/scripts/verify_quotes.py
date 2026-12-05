"""verify_quotes.py - check an extract file against the book's page text.

usage: python3 pipeline/scripts/verify_quotes.py pipeline/extract/<book_id>/<stem>.json [more files]
       (add --ocr for OCR-derived books: quotes may then differ from the page text by a few
        corrected letters, similarity >= 0.92, and are reported as FUZZY rather than FAIL)

For every quote (routes[].quotes[] and places[].quote) it looks up the cited page in
pipeline/text/<book_id>_pages.txt and requires the quote to appear there (or run over onto the
next page). Text is compared after normalising whitespace, curly quotes, dashes and line-end
hyphenation only. Also checks the file's structure: enums, legs matching waypoints, every waypoint
defined in the file's places or in gazetteer_seed.csv, <=45-word quotes.
Exit code 1 if anything FAILs.
"""
import csv, difflib, json, os, re, sys, unicodedata

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PIPE = os.path.join(ROOT, "pipeline")
TYPES = {"port", "emporium", "production_region", "inland_city", "island", "region", "cape", "strait"}
KINDS = {"trade", "voyage", "tribute", "military", "ban_or_diversion", "diffusion", "navigation", "migration"}
MODES = {"sea_coastal", "sea_open", "land", "river", "unknown"}


def norm(s):
    s = unicodedata.normalize("NFKC", s).replace("­", "")
    s = re.sub(r"[¬\-‐‑]\s*\n\s*(?=[a-z])", "", s)            # line-end hyphenation
    s = s.translate(str.maketrans({"‘": "'", "’": "'", "ʻ": "'", "ʼ": "'", "“": '"', "”": '"',
                                   "–": "-", "—": "-", "‐": "-", "‑": "-", "−": "-"}))
    return re.sub(r"\s+", " ", s).strip()


def load_pages(bid):
    txt = open(os.path.join(PIPE, "text", f"{bid}_pages.txt"), encoding="utf-8").read()
    parts = re.split(r"\n===== (?:PDF|EPUB|scan) page (\d+) \| ([^\n]*?) =====\n", "\n" + txt)
    seq, printed = {}, {}
    for i in range(1, len(parts), 3):
        n, lab, body = int(parts[i]), parts[i + 1], parts[i + 2]
        seq[n] = body
        m = re.match(r"(?:printed|label) (?:p\.)?([0-9ivxlcdm]+)\b", lab)
        if m:
            printed.setdefault(m.group(1), n)
    return seq, printed


def cited(page, seq, printed):
    """sequence numbers of the pages a reference like 'p.12-13', 'PDF 40', 'scan 61' points to"""
    p = page.strip()
    m = re.match(r"(?i)(pdf|scan|epub)\s*(?:p(?:age)?\.?\s*)?(\d+)(?:\s*[-–]\s*(\d+))?", p)
    if m:
        a = int(m.group(2)); b = int(m.group(3) or a)
        return list(range(a, b + 1))
    m = re.match(r"(?i)pp?\.?\s*([0-9ivxlcdm]+)(?:\s*[-–]\s*([0-9ivxlcdm]+))?", p)
    if m and m.group(1) in printed:
        a = printed[m.group(1)]
        b = printed.get(m.group(2), a) if m.group(2) else a
        if m.group(2) and m.group(2).isdigit() and m.group(1).isdigit() and int(m.group(2)) < int(m.group(1)):
            hi = m.group(1)[:len(m.group(1)) - len(m.group(2))] + m.group(2)      # p.123-24
            b = printed.get(hi, a)
        return list(range(a, max(a, b) + 1))
    return None


def best_ratio(q, hay):
    sm = difflib.SequenceMatcher(None, hay, q, autojunk=False)
    blocks = [b for b in sm.get_matching_blocks() if b.size >= 8]
    best = 0.0
    for b in blocks[:40]:
        start = max(0, b.a - b.b - 5)
        win = hay[start:start + len(q) + 10]
        best = max(best, difflib.SequenceMatcher(None, win, q, autojunk=False).ratio())
    return best


def check_quote(q, page, seq, printed, ocr, where, out):
    text = q if isinstance(q, str) else ""
    if not text.strip():
        return
    if len(text.split()) > 45:
        out.append(("WARN", where, f"quote is {len(text.split())} words (>45)"))
    pages = cited(page or "", seq, printed)
    if pages is None:
        out.append(("FAIL", where, f"page reference not understood or not in the book: {page!r}"))
        return
    last = max(seq)
    span = [n for n in range(pages[0], min(last, pages[-1] + 1) + 1)]
    hay = norm("\n".join(seq.get(n, "") for n in span))
    pieces = [norm(x) for x in re.split(r"\s*(?:\.\.\.|…|\[\.\.\.\]|\[…\])\s*", text) if x.strip()]
    if all(pc in hay for pc in pieces):
        return
    r = min(best_ratio(pc, hay) for pc in pieces)
    if ocr and r >= 0.92:
        out.append(("FUZZY", where, f"{r:.2f} on {page}: {text[:60]}"))
        return
    whole = None
    for n in seq:                                                   # is it elsewhere in the book?
        if all(pc in norm(seq[n] + "\n" + seq.get(n + 1, "")) for pc in pieces):
            whole = n; break
    hint = f" (found at page-seq {whole})" if whole else ""
    out.append(("FAIL", where, f"not on {page} (best {r:.2f}){hint}: {text[:70]}"))


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    ocr = "--ocr" in sys.argv
    seed = {r["key"] for r in csv.DictReader(open(os.path.join(PIPE, "gazetteer_seed.csv"), encoding="utf-8"))}
    seed |= set(re.findall(r'^\s*"([a-z_]+)":\s*\(', open(os.path.join(PIPE, "scripts", "router.py"),
                                                          encoding="utf-8").read(), re.M))   # chokepoints
    bad = 0
    cache = {}
    for path in args:
        out = []
        try:
            d = json.load(open(path, encoding="utf-8"))
        except Exception as e:
            print(f"{path}: FAIL invalid JSON: {e}"); bad += 1; continue
        bid = d.get("book_id")
        if bid not in cache:
            cache[bid] = load_pages(bid)
        seq, printed = cache[bid]
        for k in ("number", "label", "title", "pdf_pages", "printed_pages", "summary", "period_label",
                  "period_start", "period_end"):
            if k not in d.get("chapter", {}):
                out.append(("FAIL", "chapter", f"missing key {k}"))
        keys = set()
        for p in d.get("places", []):
            k = p.get("key", "?")
            if k in keys:
                out.append(("FAIL", f"place {k}", "duplicate key"))
            keys.add(k)
            if p.get("type") not in TYPES:
                out.append(("FAIL", f"place {k}", f"bad type {p.get('type')!r}"))
            if not isinstance(p.get("lat"), (int, float)) or not isinstance(p.get("lon"), (int, float)) \
                    or not (-90 <= p["lat"] <= 90 and -180 <= p["lon"] <= 180):
                out.append(("FAIL", f"place {k}", "bad coordinates"))
            q = p.get("quote") or {}
            if isinstance(q, dict):
                check_quote(q.get("text", ""), q.get("page", ""), seq, printed, ocr, f"place {k}", out)
        rkeys = set()
        for r in d.get("routes", []):
            k = r.get("key", "?")
            if k in rkeys:
                out.append(("FAIL", f"route {k}", "duplicate route key"))
            rkeys.add(k)
            wp = r.get("waypoints", [])
            if len(wp) < 2:
                out.append(("FAIL", f"route {k}", "fewer than 2 waypoints"))
            for w in wp:
                if w not in keys and w not in seed:
                    out.append(("FAIL", f"route {k}", f"waypoint {w!r} not in places or gazetteer"))
            legs = r.get("legs", [])
            if [(l.get("from"), l.get("to")) for l in legs] != list(zip(wp, wp[1:])):
                out.append(("FAIL", f"route {k}", "legs do not match consecutive waypoints"))
            for l in legs:
                if l.get("mode") not in MODES:
                    out.append(("FAIL", f"route {k}", f"bad leg mode {l.get('mode')!r}"))
            if r.get("route_kind") not in KINDS:
                out.append(("FAIL", f"route {k}", f"bad route_kind {r.get('route_kind')!r}"))
            if r.get("evidence") not in ("explicit", "implied"):
                out.append(("FAIL", f"route {k}", f"bad evidence {r.get('evidence')!r}"))
            for f in ("period_start", "period_end"):
                if not isinstance(r.get(f), int):
                    out.append(("FAIL", f"route {k}", f"{f} must be an integer year"))
            c = r.get("commodities")
            if not isinstance(c, dict) or not isinstance(c.get("spices"), list) or not isinstance(c.get("other"), list):
                out.append(("FAIL", f"route {k}", "commodities must be {spices: [], other: []}"))
            if not r.get("pages"):
                out.append(("WARN", f"route {k}", "no page references"))
            if not r.get("quotes"):
                out.append(("WARN", f"route {k}", "no quotes"))
            for q in r.get("quotes", []):
                check_quote(q.get("text", ""), q.get("page", ""), seq, printed, ocr, f"route {k}", out)
        nf = sum(1 for o in out if o[0] == "FAIL")
        bad += nf
        nq = sum(len(r.get("quotes", [])) for r in d.get("routes", []))
        print(f"{path}: {len(d.get('routes', []))} routes, {len(d.get('places', []))} places, {nq} route quotes, "
              f"{nf} FAIL, {sum(1 for o in out if o[0] == 'FUZZY')} FUZZY, {sum(1 for o in out if o[0] == 'WARN')} WARN")
        for lvl, where, msg in out:
            print(f"  {lvl} {where}: {msg}")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
