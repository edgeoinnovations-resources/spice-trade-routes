"""make_new_manifests.py - books.json entries and chapter manifests for the 12 books added 2026-12-05.
Chapter ranges ("pdf") are page-sequence numbers of pipeline/text/<book_id>_pages.txt markers
(PDF page, EPUB page or scan page). Run once from the project folder; safe to re-run."""
import json, os, re
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PIPE = os.path.join(ROOT, "pipeline")

NEW_BOOKS = [
 {"book_id": "asher_benjamin_tudela", "title": "The Itinerary of Rabbi Benjamin of Tudela, Vol. I: Text, Bibliography, and Translation", "author": "Benjamin of Tudela (trans. and ed. A. Asher)", "year": 1840, "publisher": "A. Asher & Co.", "file": "The Itinerary of Rabbi Benjamin of Tudela, Vol. I.pdf"},
 {"book_id": "schurz_manila_galleon", "title": "The Manila Galleon", "author": "William Lytle Schurz", "year": 1915, "publisher": "University of California (PhD thesis, typescript)", "file": "The Manila Galleon (Schurz, 1915 thesis, OCR pages).zip"},
 {"book_id": "gibb_ibn_battuta_v1", "title": "The Travels of Ibn Battuta, A.D. 1325-1354, Vol. I", "author": "Ibn Battuta (trans. H. A. R. Gibb)", "year": 1958, "publisher": "Cambridge University Press for the Hakluyt Society", "file": "The Travels of Ibn Battuta, A.D. 1325-1354, Vol. I.pdf"},
 {"book_id": "dunn_ibn_battuta", "title": "The Adventures of Ibn Battuta: A Muslim Traveler of the 14th Century", "author": "Ross E. Dunn", "year": 1986, "publisher": "Croom Helm", "file": "The Adventures of Ibn Battuta.pdf"},
 {"book_id": "reid_age_of_commerce_v1", "title": "Southeast Asia in the Age of Commerce, 1450-1680, Vol. 1: The Lands below the Winds", "author": "Anthony Reid", "year": 1988, "publisher": "Yale University Press", "file": "Southeast Asia in the Age of Commerce 1450-1680, Vol. 1 - The Lands below the Winds.pdf"},
 {"book_id": "konstam_spanish_galleon", "title": "Spanish Galleon 1530-1690", "author": "Angus Konstam (illustrated by Tony Bryan)", "year": 2004, "publisher": "Osprey Publishing (New Vanguard 96)", "file": "Spanish Galleon 1530-1690.pdf"},
 {"book_id": "suryadinata_zheng_he", "title": "Admiral Zheng He and Southeast Asia", "author": "Leo Suryadinata (ed.)", "year": 2005, "publisher": "Institute of Southeast Asian Studies / International Zheng He Society", "file": "Admiral Zheng He & Southeast Asia.pdf"},
 {"book_id": "akamine_ryukyu_kingdom", "title": "The Ryukyu Kingdom: Cornerstone of East Asia", "author": "Mamoru Akamine (trans. Lina Terrell, ed. Robert Huey)", "year": 2017, "publisher": "University of Hawai‘i Press", "file": "The Ryukyu Kingdom - Cornerstone of East Asia.pdf"},
 {"book_id": "abulafia_boundless_sea", "title": "The Boundless Sea: A Human History of the Oceans", "author": "David Abulafia", "year": 2019, "publisher": "Allen Lane / Penguin", "file": "The Boundless Sea.epub"},
 {"book_id": "benton_world_at_sea", "title": "A World at Sea: Maritime Practices and Global History", "author": "Lauren Benton & Nathan Perl-Rosenthal (eds)", "year": 2020, "publisher": "University of Pennsylvania Press", "file": "A World at Sea.epub"},
 {"book_id": "villamar_portuguese_merchants", "title": "Portuguese Merchants in the Manila Galleon System, 1565-1600", "author": "Cuauhtémoc Villamar", "year": 2021, "publisher": "Routledge", "file": "Portuguese Merchants in the Manila Galleon System, 1565-1600.pdf"},
 {"book_id": "smits_early_ryukyuan", "title": "Early Ryukyuan History: A New Model", "author": "Gregory Smits", "year": 2024, "publisher": "University of Hawai‘i Press", "file": "Early Ryukyuan History - A New Model.pdf"},
 {"book_id": "giraldez_age_of_trade", "title": "The Age of Trade: The Manila Galleons and the Dawn of the Global Economy", "author": "Arturo Giraldez", "year": 2015, "publisher": "Rowman & Littlefield (Exploring World History)", "file": "The Age of Trade - The Manila Galleons and the Dawn of the Global Economy.pdf"},   # 13th book, added later the same day
 {"book_id": "dreyer_zheng_he", "title": "Zheng He: China and the Oceans in the Early Ming Dynasty, 1405-1433", "author": "Edward L. Dreyer", "year": 2007, "publisher": "Pearson Longman (The Library of World Biography)", "file": "Zheng He - China and the Oceans in the Early Ming Dynasty, 1405-1433.pdf"},   # 14th book, added 2026-12-06
]

def ch(stem, label, number, title, a, b, note=""):
    return {"stem": stem, "label": label, "number": number, "title": title, "pdf": [a, b], "note": note}

def numbered(rows, offset, last, intro=None, tail=None):
    """rows: (printed start page, title) for chapters 1..n; PDF = printed + offset"""
    out = []
    if intro:
        out.append(ch("ch00", intro[0], None, intro[1], intro[2] + offset, rows[0][0] + offset - 1))
    for i, (p, t) in enumerate(rows):
        end = (rows[i + 1][0] + offset - 1) if i + 1 < len(rows) else last
        out.append(ch(f"ch{i+1:02d}", f"Chapter {i+1}", i + 1, t, p + offset, end))
    if tail:
        out[-1]["pdf"][1] = tail[2] + offset - 1
        out.append(ch("ch99", tail[0], None, tail[1], tail[2] + offset, last))
    return out

M = {}
M["dunn_ibn_battuta"] = numbered([(13, "Tangier"), (27, "The Maghrib"), (41, "The Mamluks"), (65, "Mecca"),
    (81, "Persia and Iraq"), (106, "The Arabian Sea"), (137, "Anatolia"), (159, "The Steppe"), (183, "Delhi"),
    (213, "Malabar and the Maldives"), (241, "China"), (266, "Home"), (290, "Mali"), (310, "The Rihla")],
    15, 335, intro=("Introduction", "Introduction", 1))
M["gibb_ibn_battuta_v1"] = [
    ch("ch00", "Introduction", None, "Ibn Juzayy's Introduction, in which the Origin and Compilation of the Book is Set Forth", 25, 31, "Gibb's own Foreword (PDF 15-23, unnumbered roman pages) precedes this"),
    ch("ch01", "Chapter I", 1, "North-West Africa and Egypt", 32, 94),
    ch("ch02", "Chapter II", 2, "Syria", 95, 181),
    ch("ch03", "Chapter III", 3, "From Damascus to Mecca", 182, 213),
    ch("ch04", "Chapter IV", 4, "Mecca", 214, 276),
    ch("ch05", "Chapter V", 5, "From Mecca to Kufa", 277, 292)]
M["asher_benjamin_tudela"] = [
    ch("ch01", "Europe", 1, "Europe: Saragossa to Constantinople and the Greek Islands", 39, 67, "Sections follow the continental heads of Asher's contents; the Asian part is subdivided for the atlas. Includes the Hebrew Preface (p.29-30). Boundary pages are shared with the next section."),
    ch("ch02", "Asia I", 2, "Asia: Cilicia, Syria, Palestine and Damascus", 67, 98),
    ch("ch03", "Asia II", 3, "Asia: Mesopotamia, Baghdad, Arabia and Persia", 98, 146),
    ch("ch04", "Asia III", 4, "Asia: The Island of Kish, India, Ceylon, China and Aden", 146, 155),
    ch("ch05", "Africa", 5, "Africa: Nubia, Egypt and Sinai", 155, 169),
    ch("ch06", "Europe (return)", 6, "Europe: Sicily, Italy, Germany and France", 169, 175)]
M["reid_age_of_commerce_v1"] = [
    ch("ch01", "Chapter I", 1, "Introduction: The Lands below the Winds", 19, 28),
    ch("ch02", "Chapter II", 2, "Physical Well-Being", 29, 79),
    ch("ch03", "Chapter III", 3, "Material Culture", 80, 137),
    ch("ch04", "Chapter IV", 4, "Social Organization", 138, 190),
    ch("ch05", "Chapter V", 5, "Festivals and Amusements", 191, 255)]
M["suryadinata_zheng_he"] = [
    ch("ch00", "Introduction", None, "Introduction (Leo Suryadinata)", 11, 18),
    ch("ch01", "Chapter 1", 1, "The Opening of Relations between China and Malacca, 1403–05 (Wang Gungwu)", 19, 43),
    ch("ch02", "Chapter 2", 2, "The First Three Rulers of Malacca (Wang Gungwu)", 44, 59),
    ch("ch03", "Chapter 3", 3, "Did Zheng He Set Out to Colonize Southeast Asia? (Tan Ta Sen)", 60, 75),
    ch("ch04", "Chapter 4", 4, "Chinese Element in the Islamization of Southeast Asia: A Study of the Story of Njai Gede Pinatih, the Great Lady of Gresik (Tan Yeok Seong)", 76, 89),
    ch("ch05", "Chapter 5", 5, "Zheng He, Semarang and the Islamization of Java: Between History and Legend (Leo Suryadinata)", 90, 111),
    ch("ch06", "Chapter 6", 6, "A Celebration of Diversity: Zheng He and the Origin of the Pre-Colonial Coastal Urban Pattern in Southeast Asia (Johannes Widodo)", 112, 141),
    ch("ch07", "Chapter 7", 7, "Notes Relating to Admiral Cheng Ho’s Expeditions (Hsu Yun-Ts’iao)", 142, 153),
    ch("ch08", "Chapter 8", 8, "Did Admiral Cheng Ho Visit the Philippines? (Hsu Yun-Ts’iao)", 154, 159),
    ch("ch09", "Chapter 9", 9, "Longyamen is Singapore: The Final Proof? (Chung Chee Kit)", 160, 186)]
M["smits_early_ryukyuan"] = numbered([(21, "A New Model of Early Ryukyuan History"), (52, "Well-Traveled Routes"),
    (64, "The Land, First Peoples, and the Shellmound Era"), (89, "Kikaijima and the Start of Japonic Ryukyu"),
    (106, "Spokes and Hubs: Modeling East China Sea Regional Trade"), (117, "Sacred Groves, Fortresses, and More: The Korean Impact"),
    (137, "Agriculture"), (156, "Trading and Raiding Intensify: The Late Gusuku Era"), (180, "The Geopolitical Landscape"),
    (196, "Many More than Three: The Tumultuous Sanzan Era in Okinawa"), (222, "Era of the First Shō “Dynasty”"),
    (246, "The Second Shō Dynasty and the Creation of a Centralized State"), (259, "Early Ryukyu in Regional History")],
    13, 285, intro=("Introduction", "Introduction", 1))
M["akamine_ryukyu_kingdom"] = numbered([(10, "The Gusuku Period"), (20, "Founding of the Ming Dynasty and the Rise of the Ryukyu Kingdom"),
    (32, "Ryukyu in the East Asian Trade Sphere"), (58, "The Ryukyu Kingdom under the Bakuhan System"),
    (79, "Reform and Sinification of the Kingdom"), (100, "The Ryukyu Kingdom’s Tribute Trade"),
    (127, "The Imperial Investiture System and the Ryukyu Kingdom"), (142, "The End of the Kingdom")],
    15, 181, intro=("Introduction", "What Do We Mean by the “Ryukyu Kingdom”?", 1), tail=("Afterword", "Traces of the Ryukyu Kingdom", 163))
M["villamar_portuguese_merchants"] = numbered([(15, "Rivalry and complexity of the Iberian monarchies"), (30, "Southeast Asia in the early modern period"),
    (46, "Birth of the Manila Galleon system"), (63, "The Portuguese legacy in Manila"), (80, "Wealth and power"),
    (95, "An evolving merchant network"), (114, "The art of commerce and representation"),
    (135, "Diego Hernández Victoria, the Merchant of Manila"), (147, "Mexican connections")],
    17, 188, intro=("Introduction", "Introduction", 1), tail=("Epilogue", "Epilogue (with Appendix: Visualisation of the Portuguese merchant network)", 167))
M["konstam_spanish_galleon"] = [
    ch("ch01", "Introduction and Design", 1, "Introduction; Design: The development of the galleon, Shipbuilding, Armament", 5, 18),
    ch("ch02", "Operation", 2, "Operation: The flota system, Shipboard organisation, Life on board, Galleons as warships", 19, 44),
    ch("ch03", "Colour Plate Commentary", 3, "Colour Plate Commentary", 46, 49)]
M["schurz_manila_galleon"] = [ch(f"ch{i+1:02d}", f"Chapter {i+1}", i + 1, t, a, b, "Scan-leaf range; the thesis chapters are unnumbered in the typescript") for i, (t, a, b) in enumerate([
    ("The Beginnings of the Commerce", 15, 42), ("The Islands and the Commerce", 43, 122), ("The Chinese and the Trade", 123, 190),
    ("The Japanese", 191, 216), ("Java and the Trade", 217, 220), ("Farther India and the Trade", 221, 228),
    ("India and the Commerce", 229, 240), ("The Operations at Manila", 241, 376), ("The Galleons", 377, 410),
    ("Officers of the Galleons", 411, 446), ("Acapulco and Mexico", 447, 488), ("Galvez and the Commerce", 489, 522),
    ("The Galleon and Spanish Commerce", 523, 610)])]

def spine(bid):
    return {r[0]: (int(r[1]), int(r[2])) for r in (l.rstrip("\n").split("\t") for l in open(os.path.join(PIPE, "text", f"{bid}_spine.tsv")))}

sp = spine("benton_world_at_sea")
BT = [("07_Introduction", "ch00", "Introduction", None, "Making Maritime History Global (Nathan Perl-Rosenthal and Lauren Benton)"),
 ("09_Chapter01", "ch01", "Chapter 1", 1, "Why Did Anyone Go to Sea? Structures of Maritime Enlistment from Family Traditions to Violent Coercion (Carla Rahn Phillips)"),
 ("10_Chapter02", "ch02", "Chapter 2", 2, "Between the Company and Koxinga: Territorial Waters, Trade, and War over Deerskins (Adam Clulow and Xing Hang)"),
 ("11_Chapter03", "ch03", "Chapter 3", 3, "“The Law Is the Lord of the Sea”: Maritime Law as Global Maritime History (Matthew Taylor Raffety)"),
 ("13_Chapter04", "ch04", "Chapter 4", 4, "Reading Cargoes: Letters and the Problem of Nationality in the Age of Privateering (Nathan Perl-Rosenthal)"),
 ("14_Chapter05", "ch05", "Chapter 5", 5, "Sailors, States, and the Creation of Nautical Knowledge (Margaret Schotte)"),
 ("15_Chapter06", "ch06", "Chapter 6", 6, "Indigenous Maritime Travelers and Knowledge Production (David Igler)"),
 ("17_Chapter07", "ch07", "Chapter 7", 7, "Maritime Marronage in Colonial Borderlands (Jeppe Mulich)"),
 ("18_Chapter08", "ch08", "Chapter 8", 8, "Sovereignty at the Water’s Edge: Japan’s Opening as Coastal Encounter (Catherine Phipps)"),
 ("19_Chapter09", "ch09", "Chapter 9", 9, "Working Women Who Got Wet: A Global Survey of Women in Premodern and Early Modern Fisheries (Lisa Norling)"),
 ("20_Afterword", "ch99", "Afterword", None, "Land-Sea Regimes in World History (Lauren Benton and Nathan Perl-Rosenthal)")]
M["benton_world_at_sea"] = [ch(s, l, n, t, *sp[f + ".xhtml"], "EPUB page-sequence range; printed pages are in the markers") for f, s, l, n, t in BT]

AT = """The Oldest Ocean|Songs of the Navigators|The Waters of Paradise|The Journey to the Land of the God|Cautious Pioneers|Mastering the Monsoon|Brahmins, Buddhists and Businessmen|A Maritime Empire?|‘I am about to cross the Great Ocean’|The Rising and the Setting Sun|‘Now the world is the world’s world’|The Dragon Goes to Sea|Light over the Western Ocean|Lions, Deer and Hunting Dogs|Living on the Edge|Swords and Ploughshares|Tin Traders|North Sea Raiders|‘This iron-studded dragon’|New Island Worlds|White Bears, Whales and Walruses|From Russia with Profit|Stockfish and Spices|The English Challenge|Portugal Rising|Virgin Islands|Guinea Gold and Guinea Slaves|The Great Acceleration|Other Routes to the Indies|To the Antipodes|The Binding of the Oceans|A New Atlantic|The Struggle for the Indian Ocean|The Great Galleons of Manila|The Black Ships of Macau|The Fourth Ocean|The Rise of the Dutch|Whose Seas?|Nations Afloat|The Nordic Indies|Austrialia or Australia?|Knots in the Network|The Wickedest Place on Earth|A Long Way to China|Fur and Fire|From the Lion’s Gate to the Fragrant Harbour|Muscateers and Mogadorians|Continents Divided, Oceans Conjoined|Steaming to Asia, Paddling to America|War and Peace, and More War|The Oceans in a Box""".split("|")
PARTS = [(1, 2, "Part One: The Oldest Ocean: The Pacific, 176,000 BC–AD 1350"), (3, 14, "Part Two: The Middle Ocean: The Indian Ocean and Its Neighbours, 4500 BC–AD 1500"),
         (15, 27, "Part Three: The Young Ocean: The Atlantic, 22,000 BC–AD 1500"), (28, 47, "Part Four: Oceans in Conversation, AD 1492–1900"),
         (48, 51, "Part Five: The Oceans Contained, AD 1850–2000")]
sp = spine("abulafia_boundless_sea")
ab = [ch("ch00", "Preface", None, "Preface", *sp["preface.xhtml"], "EPUB page-sequence range; printed pages are in the markers")]
for i, t in enumerate(AT, 1):
    part = next(p for a, b, p in PARTS if a <= i <= b)
    ab.append(ch(f"ch{i:02d}", f"Chapter {i}", i, t, *sp[f"chapter{i:03d}.xhtml"], part))
ab.append(ch("ch99", "Conclusion", None, "Conclusion", *sp["conclusion.xhtml"]))
M["abulafia_boundless_sea"] = ab

M["giraldez_age_of_trade"] = [
    ch("ch00", "Introduction", None, "Introduction", 14, 19),
    ch("ch01", "Chapter 1", 1, "The Philippines before the Spaniards", 20, 41),
    ch("ch02", "Chapter 2", 2, "The Origins of Spanish Settlement in the Philippines", 42, 73),
    ch("ch03", "Chapter 3", 3, "Spanish Settlement in the Philippines", 74, 101),
    ch("ch04", "Chapter 4", 4, "The Seventeenth Century", 102, 131),
    ch("ch05", "Chapter 5", 5, "The Galleons", 132, 157),
    ch("ch06", "Chapter 6", 6, "The Economy of the Line", 158, 181),
    ch("ch07", "Chapter 7", 7, "The Eighteenth Century and the Galleon Line", 182, 205),
]

M["dreyer_zheng_he"] = [     # added 2026-12-06; the book numbers its chapters I-VIII
    ch("ch00", "Author's Preface", None, "Author's Preface", 13, 16),
    ch("ch01", "Chapter I", 1, "The Enigma of Zheng He", 19, 27),
    ch("ch02", "Chapter II", 2, "Zheng He's Early Life and His Patron, Emperor Yongle", 29, 44),
    ch("ch03", "Chapter III", 3, "China and the Asian Maritime World in the Time of Zheng He", 45, 65),
    ch("ch04", "Chapter IV", 4, "Sailing to India: Zheng He's First, Second, and Third Voyages", 67, 91),
    ch("ch05", "Chapter V", 5, "Sailing to Africa: Zheng He's Fourth, Fifth, and Sixth Voyages", 93, 115),
    ch("ch06", "Chapter VI", 6, "The Ships and Men of Zheng He's Fleets", 117, 152),
    ch("ch07", "Chapter VII", 7, "Zheng He's Career after 1424 and His Final Voyage", 153, 181),
    ch("ch08", "Chapter VIII", 8, "The Legacy of Zheng He", 183, 204),
    ch("ch99", "Appendix", None, "Translations of Primary Sources", 205, 217),
]

for bid, rows in M.items():
    json.dump(rows, open(os.path.join(PIPE, "chapters", f"{bid}.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    os.makedirs(os.path.join(PIPE, "extract", bid), exist_ok=True)
bp = os.path.join(PIPE, "books.json")
books = json.load(open(bp, encoding="utf-8"))
have = {b["book_id"] for b in books}
books += [b for b in NEW_BOOKS if b["book_id"] not in have]
with open(bp, "w", encoding="utf-8") as f:
    f.write("[\n" + ",\n".join("  " + json.dumps(b, ensure_ascii=False) for b in books) + "\n]\n")
for b in NEW_BOOKS:
    assert os.path.exists(os.path.join(ROOT, b["file"])), b["file"]

# report: first words of each chapter's first page, to check the ranges by eye
for bid, rows in M.items():
    txt = open(os.path.join(PIPE, "text", f"{bid}_pages.txt"), encoding="utf-8").read()
    parts = re.split(r"\n===== (?:PDF|EPUB|scan) page (\d+) \| ([^\n]*?) =====\n", "\n" + txt)
    pg = {int(parts[i]): (parts[i + 1], parts[i + 2]) for i in range(1, len(parts), 3)}
    for r in rows:
        a, b = r["pdf"]
        print(f'{bid[:10]} {r["stem"]} {a}-{b} [{pg[a][0]} .. {pg[b][0]}] {" ".join(pg[a][1].split())[:60]!r}')
