# Extraction agent queue (phase 2)

Prompt template: same as wave 1/2 prompts (read EXTRACTION_GUIDE + gazetteer; text file
pipeline/text/<book_id>_pages.txt; PDF-page markers; write pipeline/extract/<book_id>/<stem>.json;
verbatim quotes; report route counts + uncertainties). Chapter stems/titles/PDF ranges are in
pipeline/chapters/<book_id>.json.

## Launched
- Wave 1 (2026-12-03): casson_periplus ×4 (ch01+a1 | ch02 | ch03 | ch04+ch05), freedman ×2 (ch00–04 | ch05–08,ch99),
  anderson ×2 (ch00–04 | ch05–10,ch99), pires ×1 (ch06, ch07, a1), chaudhuri ×3 (ch00–04 | ch05–08 | ch09–11)
- Wave 2: pearson_indian_ocean ×4 (ch00–02 | ch03–04 | ch05–06 | ch07–08), pearson_spices_iow ×4 (ch00–03 | ch04–07 | ch08–11 | ch12–16)
- Tibbetts T1 (ch01–03), T2 (ch04–05), T3 (ch06–09), T4 (ch10–12), T5 (ch13), T6 (ch14), T7 (ch15–19), T8 (ch20) launched — all Tibbetts out
- Done: casson ch02 (20 routes; Muza key unified to `muza`), casson ch03 (37 routes), casson ch04 (24), ch05 (13); chaudhuri ch09–11 (71); casson ch01 (47), a1 (22) → CASSON COMPLETE (keys merged); freedman ch00–04 (78); pearson_spices ch04–07 (56), ch08–11 (52); pearson_io ch00–02 (60); freedman ch05–99 (97) → FREEDMAN COMPLETE; pires ch06 (43), ch07 (7), a1 (16) → PIRES COMPLETE; pearson_spices ch00–03 (80); chaudhuri ch05–08 (99); pearson_io ch03 (31), ch04 (78); anderson ch00–04 (183); pearson_io ch07 (102), ch08 (55); pearson_spices ch12–16 (99) → PEARSON SPICES COMPLETE (287); pearson_io ch05 (47), ch06 (66) → PEARSON IO COMPLETE (439); anderson ch05–99 (179) → ANDERSON COMPLETE (362); tibbetts ch13 (19, Red Sea), ch04 (16), ch05 (20); chaudhuri ch00–04 (209) → CHAUDHURI COMPLETE (379); tibbetts ch06–09 (43), ch20 (34); tibbetts ch01–03 (31; manifest Fā'ida numbers fixed to 1–12)
- Beaujard v1: B1-1…B1-12 launched — all Beaujard v1 out
- Beaujard v2: B2-1…B2-5 launched
- Beaujard v2 done: p1i (34), ch01 (47), ch03 (38), ch05 (43), ch06 (15), ch10 (43), ch02 (45), ch04 (40), p2i (46), ch14 (44), ch13 (54), p3i (56), ch20 (53), ch08 (42), ch15 (40), ch07 (48), ch17 (30), ch18 (34), ch09 (50), ch16 (40), ch11 (56), ch21 (41), ch12 (48), ch19 (40), ch99 (54) → BEAUJARD V2 COMPLETE (1081; keys merged; bassein(Burma)→pathein) → ALL 12 BOOKS EXTRACTED
- Beaujard v1 also done: ch09 (59), ch04 (44), ch05 (43), ch12 (54), ch14 (27), ch11 (53), ch13 (41), p2i (65) → BEAUJARD V1 COMPLETE
- bruijn_dutch_asiatic_v3: done by script (parse_bruijn.py + bruijn_to_chapters.py), no agent

## To launch
Beaujard v1 (cite "PDF n"):
Beaujard v2 (cite "PDF n"):

## Notes for the user
- Chaudhuri scan (original PDF, 253 pp.) lacks printed pp. 185–186, 188, 191, 201, 208–209, 214, 218–219, 225, 228+ — most of the bullion section and the end of the conclusion. Also missing: pp.22, 24, 26, 28 (likely plates), 62–63, 131, 135, 139–141, 143, 147–148, 153, 159, 166, 174–175, 178–181.
- Freedman slips (kept as printed, flagged in summaries): Magellan survivors 'back to Lisbon' (actually Sanlúcar/Seville); Portugal's spice mastery 'early fifteenth century' (sixteenth); Tana 'on the Crimean Peninsula' (it was at the Don mouth); 'William of Aden' (William of Adam).
- Legendary routes (Freedman paradise rivers, Antillia etc.) typed trade/voyage with 'legendary' in summary; consider a legendary style.
- Pearson Indian Ocean internal inconsistencies: Fa Hsien Sri Lanka→Srivijaya (p.55) vs Java (pp.57–58); Ibn Battuta at Mogadishu 1331 (p.75) vs 1330 (p.97); Periplus 'mid first century CE' (p.51) vs 'BCE' (p.52).
- Anderson: two deep-time botanical diffusion routes (ch00; −87 Ma, −66 Ma) — check timeline display. Book inconsistency: Mit Rahina cinnamon 271 sacks (text, PDF 41) vs 217 (Table 2).
- Post-1869 Suez routes (Pearson IO ch07–08) are drawn as via_suez_portage; consider allowing the canal for period_start ≥ 1869.
- Anderson inconsistencies: Hormuz Portuguese 'from 1615' (PDF 158) vs 1515 (PDF 166); Batavia 1611 (PDF 164; founded 1619); cloves native to Banda (PDF 241) vs Moluccas (ch6); Drake 'west-to-east'; Tell Halaf placed in Iraq (Syria).
- Builder now keeps each book's own placement when another book put the same key >150 km away (BOOK PLACEMENT in QA); explicit sea legs get a relaxed detour limit.
- Tibbetts: Ibn Majid's Dimani wind 'from the New Year for 100 days' (p.201) vs Tibbetts's mid-Aug–end-Sept (p.133 n.41) — both quoted.
- Router: Arctic closed above 67.5°N except −30…60°E (no NW/NE passage); fixes Anderson vanilla→Tahiti drawn via Bering Strait.
- Tibbetts duplicate keys merged (done). Beaujard v1 keys merged via scripts/merge_keys.py; timna/zafar clashes split (tamna_qataban, zafar_himyar). Freedman ch08 NE-passage leg rerouted via bering_strait.
- Beaujard v2 ch07: Marco Polo's '43 loads of pepper a day' attributed by Beaujard (n.129) to Quanzhou; Polo says Quinsai (Hangzhou). ch18 n.24 places Keneh 'on the Gulf of Suez' (Qena is on the Nile).
