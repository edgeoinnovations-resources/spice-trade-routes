"""prep_new_books.py - text preparation for the 12 books added 2026-12-05.

Run from the project folder:  python3 pipeline/scripts/prep_new_books.py
Writes, for every new book, pipeline/text/<book_id>.txt (pages separated by form feeds) and
pipeline/text/<book_id>_pages.txt (one marker line per page):

  PDF books    ===== PDF page N | printed p.X =====      cite printed pages ("p.X")
  EPUB books   ===== EPUB page N | printed p.X =====     cite printed pages ("p.X"); the EPUBs
               carry the print edition's page-break anchors, N is just a running count
  Schurz       ===== scan page N | typescript p.M =====  cite "scan N" (typescript numbering
               restarts in every chapter, so the scan leaf is the only unambiguous reference)

Sources: pdftotext for PDFs with a text layer; pipeline/ocr/tudela_ocr.pdf (ocrmypdf/tesseract)
for Benjamin of Tudela; the EPUB xhtml for Benton and Abulafia; pipeline/schurz_pages/*.txt
(the OCR page files from the zip) for Schurz.
"""
import difflib, glob, html, os, re, subprocess, sys, zipfile
import fitz

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
TEXT = os.path.join(ROOT, "pipeline", "text")


def clean_page(p):
    return "\n".join(re.sub(r"[ \t]+", " ", l).strip() for l in p.splitlines() if l.strip())


def write(bid, pages, kind):
    """pages: list of (label, text). kind: PDF | EPUB | scan"""
    with open(os.path.join(TEXT, f"{bid}.txt"), "w", encoding="utf-8") as f:
        f.write("\f".join(t for _, t in pages))
    with open(os.path.join(TEXT, f"{bid}_pages.txt"), "w", encoding="utf-8") as f:
        for i, (lab, t) in enumerate(pages, 1):
            f.write(f"\n===== {kind} page {i} | {lab} =====\n{t}")
    print(f"{bid}: {len(pages)} pages")


# ---------------------------------------------------------------- PDFs
def pdf_pages(path):
    raw = subprocess.run(["pdftotext", path, "-"], capture_output=True).stdout.decode("utf-8", "replace")
    pages = raw.split("\f")
    if pages and not pages[-1].strip():
        pages = pages[:-1]
    return [clean_page(p) for p in pages]


def by_label(path, pages=None):
    """PDF page labels as printed pages. Where a label occurs twice (a map or plate leaf was
    inserted and the labels slipped), the page with more text keeps the number."""
    doc = fitz.open(path)
    labs = [doc[i].get_label() for i in range(doc.page_count)]
    best = {}
    for i, lab in enumerate(labs):
        if lab and lab.isdigit():
            n = len(pages[i]) if pages and i < len(pages) else 0
            if lab not in best or n > best[lab][1]:
                best[lab] = (i, n)
    out = []
    for i, lab in enumerate(labs):
        if not lab:
            out.append("printed unnumbered")
        elif lab.isdigit() and best[lab][0] != i:
            out.append("printed unnumbered (inserted map/plate)")
        else:
            out.append(f"printed p.{lab}")
    return out


def by_offset(n, first_pdf, offset, last_pdf=None):
    return [f"printed p.{i - offset}" if i >= first_pdf and (last_pdf is None or i <= last_pdf)
            else "printed unnumbered" for i in range(1, n + 1)]


PDFS = [  # book_id, file, labelling
    ("dunn_ibn_battuta", "The Adventures of Ibn Battuta.pdf", ("offset", 16, 15, 372)),
    ("gibb_ibn_battuta_v1", "The Travels of Ibn Battuta, A.D. 1325-1354, Vol. I.pdf", ("label",)),
    ("asher_benjamin_tudela", "pipeline/ocr/tudela_ocr.pdf", ("offset", 11, 10, 175)),
    ("reid_age_of_commerce_v1", "Southeast Asia in the Age of Commerce 1450-1680, Vol. 1 - The Lands below the Winds.pdf", ("label",)),
    ("suryadinata_zheng_he", "Admiral Zheng He & Southeast Asia.pdf", ("label",)),
    ("smits_early_ryukyuan", "Early Ryukyuan History - A New Model.pdf", ("offset", 14, 13, None)),
    ("akamine_ryukyu_kingdom", "The Ryukyu Kingdom - Cornerstone of East Asia.pdf", ("label",)),
    ("villamar_portuguese_merchants", "Portuguese Merchants in the Manila Galleon System, 1565-1600.pdf", ("label",)),
    ("konstam_spanish_galleon", "Spanish Galleon 1530-1690.pdf", ("offset", 3, 2, 50)),
    ("giraldez_age_of_trade", "The Age of Trade - The Manila Galleons and the Dawn of the Global Economy.pdf", ("label",)),   # added later on 2026-12-05
    # added 2026-12-06: archive.org scan with OCR text layer; labels give printed pages 1-242, the
    # Author's Preface (PDF 13-16) has no labels and is numbered xi-xiv by hand
    ("dreyer_zheng_he", "Zheng He - China and the Oceans in the Early Ming Dynasty, 1405-1433.pdf", ("label", {13: "xi", 14: "xii", 15: "xiii", 16: "xiv"})),
]


def do_pdfs(only=None):
    for bid, fn, rule in PDFS:
        if only and bid not in only:
            continue
        path = os.path.join(ROOT, fn)
        pages = pdf_pages(path)
        labs = by_label(path, pages) if rule[0] == "label" else by_offset(len(pages), *rule[1:])
        labs = (labs + ["printed unnumbered"] * len(pages))[:len(pages)]
        if rule[0] == "label" and len(rule) > 1:          # hand-set labels {pdf page: printed}
            for n, lab in rule[1].items():
                labs[n - 1] = f"printed p.{lab}"
        write(bid, list(zip(labs, pages)), "PDF")


# ---------------------------------------------------------------- EPUBs
BLOCK = r"</?(p|div|h[1-6]|li|tr|br|blockquote|section|figure|figcaption|table|ul|ol|aside)\b[^>]*>"


def epub_pages(path, anchor_rx):
    z = zipfile.ZipFile(path)
    opfname = re.search(r'full-path="([^"]+)"', z.read("META-INF/container.xml").decode()).group(1)
    opf = z.read(opfname).decode("utf-8")
    base = os.path.dirname(opfname)
    items = {}
    for tag in re.findall(r"<item\b[^>]*>", opf):
        i, h = re.search(r'\bid="([^"]+)"', tag), re.search(r'\bhref="([^"]+)"', tag)
        if i and h:
            items[i.group(1)] = h.group(1)
    pages, toc = [], []           # pages: [label, text]; toc: (file, first index, last index)
    for ref in re.findall(r'<itemref[^>]*idref="([^"]+)"', opf):
        href = items[ref]
        h = z.read((base + "/" if base else "") + href).decode("utf-8")
        h = re.sub(r"(?s)<head>.*?</head>", "", h)
        h = re.sub(r"(?s)<sup>\s*(<a\b[^>]*>)?\s*\d+\s*(</a>)?\s*</sup>", "", h)      # note callouts
        h = re.sub(r'(?s)<a\b[^>]*noteref[^>]*>\s*\d+\s*</a>', "", h)
        h = re.sub(anchor_rx, lambda m: f"\f[[{m.group(1)}]]", h)
        h = re.sub(BLOCK, "\n", h)
        h = html.unescape(re.sub(r"<[^>]+>", "", h))
        parts = h.split("\f")
        first = len(pages)
        lead = clean_page(parts[0])
        for part in parts[1:]:
            m = re.match(r"\[\[([^\]]+)\]\]", part)
            pages.append([f"printed p.{m.group(1)}", clean_page(part[m.end():])])
        if len(parts) == 1:
            if lead:
                pages.append(["printed unnumbered", lead])
        elif lead:
            pages[first][1] = (lead + "\n" + pages[first][1]).strip()
        if len(pages) > first:
            toc.append((os.path.basename(href), first + 1, len(pages)))
    return pages, toc


def do_epubs():
    for bid, fn, rx in [
        ("benton_world_at_sea", "A World at Sea.epub", r'<a\b[^>]*\bid="page_([0-9ivxlc]+)"[^>]*>'),
        ("abulafia_boundless_sea", "The Boundless Sea.epub", r'<span\b[^>]*\bid="pg([0-9ivxlc]+)"[^>]*>'),
    ]:
        pages, toc = epub_pages(os.path.join(ROOT, fn), rx)
        write(bid, [tuple(p) for p in pages], "EPUB")
        with open(os.path.join(TEXT, f"{bid}_spine.tsv"), "w") as f:
            for name, a, b in toc:
                f.write(f"{name}\t{a}\t{b}\t{pages[a-1][0]}\t{pages[b-1][0]}\n")


# ---------------------------------------------------------------- Schurz typescript
NOISE = re.compile(r"^[^A-Za-z0-9]*$|^[^A-Za-z0-9]*[A-Za-z]{1,2}[^A-Za-z0-9]*$")   # no letters, or 1-2 stray letters


def schurz_clean(t):
    out = []
    for l in t.splitlines():
        l = re.sub(r"[ \t]+", " ", l).strip()
        l = re.sub(r"^[•·▪■●*°\-–—_|]+\s*", "", l)            # leading bullets / rules
        l = re.sub(r"\s*[•·▪■●]+\s*$", "", l)                  # trailing bullets
        l = re.sub(r"\s+[•·▪■●]+\s+", " ", l)                  # stray bullets inside a line
        if not l or (NOISE.match(l) and not re.fullmatch(r"\d{1,3}\.?", l)):
            continue
        out.append(l)
    joined = []
    for l in out:                                              # rejoin end-of-line hyphenation
        if joined and re.search(r"[a-z]-$", joined[-1]) and re.match(r"[a-z]", l):
            joined[-1] = joined[-1][:-1] + l
        else:
            joined.append(l)
    return "\n".join(joined)


def do_schurz():
    files = sorted(glob.glob(os.path.join(ROOT, "pipeline", "schurz_pages", "*.txt")))
    pages, log, prev = [], [], None
    for i, f in enumerate(files, 1):
        t = schurz_clean(open(f, encoding="utf-8", errors="replace").read())
        letters = len(re.findall(r"[A-Za-z]", t))
        if letters < 60:
            pages.append(("blank or illegible leaf", ""))
            continue
        m = re.match(r"(\d{1,3})\.?\n", t)
        lab = f"typescript p.{m.group(1)} (OCR reading)" if m else "typescript page number not read"
        if prev is not None:
            a, b = pages[prev - 1][1], t
            if difflib.SequenceMatcher(None, a[:1500], b[:1500]).ratio() > 0.6:
                # the microfilm photographed this leaf twice: keep the fuller reading, blank the other
                if len(b) > len(a):
                    log.append(f"scan {prev} duplicates scan {i}: kept {i}")
                    pages[prev - 1] = (f"duplicate frame of scan {i} (omitted)", "")
                else:
                    log.append(f"scan {i} duplicates scan {prev}: kept {prev}")
                    pages.append((f"duplicate frame of scan {prev} (omitted)", ""))
                    continue
        pages.append((lab, t))
        prev = i
    write("schurz_manila_galleon", pages, "scan")
    with open(os.path.join(TEXT, "schurz_manila_galleon_cleanup.log"), "w") as f:
        f.write("Schurz, The Manila Galleon (1915 thesis typescript) - OCR cleanup log\n"
                "Rules: stripped bullet/punctuation-only lines and 1-2 letter stray lines; stripped leading/"
                "trailing bullets; rejoined end-of-line hyphenation; leaves with <60 letters treated as blank;"
                " duplicate microfilm frames omitted (fuller reading kept).\n\n" + "\n".join(log) + "\n")
    print("schurz duplicates:", len(log))


if __name__ == "__main__":
    if len(sys.argv) > 1:            # e.g. prep_new_books.py giraldez_age_of_trade  (PDF books only)
        do_pdfs(set(sys.argv[1:]))
    else:
        do_pdfs(); do_epubs(); do_schurz()
