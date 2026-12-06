# The 1921 locality gazetteer (*Skorowidz miejscowości*)

GUS published the 1921 census by locality in the *Skorowidz miejscowości
Rzeczypospolitej Polskiej* (16 volumes, 1923–26). It is the only interwar
source that gives religion **and** nationality for every village, estate,
colony and hamlet. It is the backbone of the locality-level map. Pilot
volume: **t. VIII, Polesie** (Podlaska Biblioteka Cyfrowa, edition 3106;
`data/raw/skorowidz1921/pbc_3106_poleskie/`).

## Table layout

One row per locality, grouped by powiat (towns first, "I. Miasta"), then by
gmina ("16. Gm. Turna"). The gmina row gives the gmina totals and is
followed by its localities. 22 columns:

| # | Column | # | Column |
|---|---|---|---|
| 1 | name | 12–14 | Jewish (Mosaic), other non-Christian, not stated |
| 2 | kind (wieś, folwark, kolonja, m-ko, …) | 15 | nationality: Polish |
| 3–4 | inhabited buildings: residential, other | 16 | Belarusian |
| 5 | population | 17 | "ruska" (Ruthenian = Ukrainian) |
| 6–7 | men, women | 18 | "tutejsza" (local) |
| 8–11 | religion: Roman Catholic, Orthodox, Protestant, other Christian | 19–22 | German, Jewish, other, not stated |

`*` after a name marks a place destroyed in the war and uninhabited. A row
of dots means "counted with another locality" (a footnote says which).
Footnote letters in a cell (a, b, c, d) refer to notes and are dropped.

### Galician volumes (t. XIII Lwów, t. XIV Stanisławów, t. XV Tarnopol)

The former Austrian partition had different units and a different table:
no kind column; 19 columns (name, two building columns, population, men,
women, seven religions with **Greek Catholic** in place of Orthodox, six
nationalities: Polish, **Ruthenian** ("rusińska"), German, Jewish, other, not
stated). Each powiat ("1. Pow. Bohorodczany", no numbers) has three sections
with printed totals: **I. Miasta** (towns), **II. Gminy** (rural communes,
each a single village) and **III. Obszary dworskie** (manor estates). An
estate marked `*)` or shown as a row of dots was counted with the commune
of the same name. The sections take the place of gminas in the checks.

`scripts/skorowidz_ocr.py` picks the layout from the volume tag
(`LAYOUTS`, `set_layout`, `VOLUME_LAYOUT`).

### Volumes and layouts

| Tag | Volume | Copy | Table pages | Layout (nationality columns) |
|---|---|---|---|---|
| poleskie | t. VIII Polesie | PBC 3106 | p-013–075 (p-076 on: alphabetical index) | polesie: Polish, Belarusian, Ruthenian, "tutejsza", German, Jewish, other, n/s |
| wolynskie | t. IX Wołyń | MBC 14636 | p-015–081 | wolyn: Polish, Ruthenian, German, Jewish, other, n/s |
| nowogrodzkie | t. VII pt 1 Nowogródek | MBC 14625 | p-015–110 | nowogrodek: Polish, Belarusian, German, Jewish, other, n/s |
| wilenskie | t. VII pt 2 Ziemia Wileńska (Brasław, Duniłowicze, Dzisna, Wilejka) | MBC 14630 | p-011–104 | nowogrodek |
| bialostockie | t. V Białystok | MBC 14619 | p-016–130 | bialystok (Nowogródek columns, other widths) |
| lubelskie | t. IV Lublin | MBC 14618 | p-020–147 | lublin (Wołyń columns) |
| lwowskie, stanislawowskie, tarnopolskie | t. XIII–XV | PBC 3113–3115 | see below | galicia: Greek Catholic; Polish, Ruthenian, German, Jewish, other, n/s |
| krakowskie | t. XII Kraków | MBC 14644 | p-019–057 | krakow (Galician columns) |
| warszawskie, lodzkie, kieleckie | t. I–III | MBC 14615–14617 | p-019–217, p-015–148, p-014–154 | Polish, German, Jewish, other, n/s; no Orthodox/Greek Catholic split needed |
| poznanskie, pomorskie | t. X–XI | MBC 14639, 14643 | p-022–151, p-016–083 | 15 numbers, no kind column |

Not yet processed: Warsaw city (t. I, p-014–016), Cieszyn Silesia (in
t. XII, p-079–081: 17 columns with sub-rows), t. XVI Silesia (not found
online).

### Page geometry on uneven scans

The MBC scans are greyer, often darker, and their column rules faint;
column widths also change from page to page (the printer sized columns to
their numbers: the same column can be 0.65 or 1.2 times its usual width).

* **Rule candidates** (`rule_candidates`): peaks of the share of rows in
  which a vertical stroke 50 px tall passes through each x. A pixel is ink
  if it is 10 grey levels darker than the paper within ±15 px (local
  contrast), and on light paper (median ≥ 215) also if it is darker than
  215. A fixed threshold alone takes dark paper for ink; contrast alone
  misses the faintest rules on light paper. Runs of 3+ peaks a few px
  apart (scan edges, gutter shadows) are dropped.
* **Alignment** (`align_template`): a dynamic programme assigns
  candidates to the layout's column boundaries over a grid of overall
  scales: +1 + strength per matched rule; 2.5 × |log| of each span's width
  ratio to the template (refused outside 0.55–1.5 for one column, 0.65–1.35
  for several); 0.5 for each boundary without a rule and each strong rule
  left between matched ones. Missing boundaries are snapped to a weaker
  candidate near their interpolated position, or interpolated. A last
  column cut by the page edge ends at the edge. The older global fit
  (`fit_template`) remains as a fallback.
* **Header bottom** (`header_bottom`): the lowest long horizontal rule in
  the upper 45 % of the page, by grey threshold and by local contrast
  (the lower of the two; on dark paper the contrast one only). A strip of
  the neighbouring page with its own rules no longer passes for the
  header. When the grey threshold finds no rule at all, its fallback guess
  (a quarter of the page height) is not an answer: it used to win the
  comparison and cut off the first ten rows of 16 pages (Lwów 9,
  Tarnopol 3, Stanisławów 2, Lublin 2), e.g. Przeworsk's villages O–S.
* **Short tables** (`table_end`): the band searched for column rules ends
  where rows crossed by at least 0.4 × the layout's rule count of vertical
  strokes end, if that is well above the page bottom. The last page of a
  volume (Lwów p-066, 11 rows in the top quarter) gave 0 rules before; on
  full pages the band and the rules found are unchanged.
* **Rows under the table bottom** (`rows_below_bottom`): the bottom is where
  most column rules end (75th percentile), which is often a row or several
  above the last row; everything under it was read as footnotes. 190
  numbered entries in 9 volumes were dropped this way, from 0 to over 300 px
  below the bottom (Tarnopol p-023: "2. Busk", 6,148 people, so Kamionka
  Strumiłowa's towns summed to 6,518 against 12,666 printed). Going down from
  the bottom, a row is now kept while it is numbered or its population equals
  men + women (≥ 20); the second row that is neither ends the table. Footnotes
  ("1) W tem 7 budynków …", "Gm. Bargłów: a — …") are neither. Pages read
  before this are re-read at their stored skew (`--below-retry`; 63 pages in
  the five finished volumes, none in Polesie or Białystok).
* **Skew fallback**: when no rule set fits at the deskew angle, the other
  skew estimates (`skew_candidates`) are tried before the page is given
  up (Lwów p-038, a pale page: 5 rules at 0.2°, template fit at 0.07°,
  75 of 78 rows verified).
* **Text lines**: segments taller than 1.6 line heights are split. The
  line height is the median of single-line segments (15–50 px), or 31 px
  when fewer than half the segments are single lines (on some pages
  brackets and speckle join most lines); of the two nearest numbers of
  lines, the split with the emptiest cuts and most even heights is used.

* **False left border of the name column** (`fix_left`, `--fix-left`): a
  vertical run of letter strokes (a page of names in W- or Z-, the column of
  full stops after the entry numbers) can be taken for the table's left rule.
  The entry numbers and often the first letter are then cut off ("51.
  Wielgie" read "Fielgie", "53. Wilczewko" "Tilczawko"), names do not
  geocode and gmina headings lose their "Gm.". In Warsaw 49 pages had a name
  column narrower than 0.92 of the volume median (645 px); those whose
  border fell inside the names placed only 5–26 % of their people on the map,
  against 81–87 % elsewhere. The type column's rules are found reliably, so
  the name column is re-anchored on them (rules[1] stays, or is put back at
  rules[2] minus the median type width when that column is off by 15 %, and
  rules[0] = rules[1] minus the median name width) and every label of the
  page is read again; the numbers are kept, and the rules as first found are
  stored as `rules_ocr`. Also 1 page in Pomorze, 2 in Wilno and 2 in
  Nowogródek. Pages already at the scan's edge (a shift under 20 px: Wołyń
  p-025/027, whose scans cut the first letters) are left.

* **Names on dark paper** (`ocr_text(..., pad='paper')`): each name is read
  from a grey crop with a margin added around it, then binarised with Otsu's
  threshold. The margin was white; on dark scans (paper around 190 grey) it
  drew the threshold between the paper and the margin, the paper turned black
  and names read as "KENNNNENNNNNNNNNEME" or nothing (Warsaw p-080: 28 of 30
  names; the scan is clean). A name that does not read as "N. Name" is now
  read again with a margin of the paper's own colour (95th percentile of the
  crop), then with the other scalings; a label with four or more letters and
  no small letter counts as unread. 3,322 labels in the 14 finished volumes
  were tried again and 2,004 changed (Warsaw 1,096, Pomorze 549).

A page whose stored result is an error is tried again on the next run.

## OCR and checks (`scripts/skorowidz_ocr.py`)

1. Page geometry: deskew, deshear, 23 vertical rules. A page with one rule
   too many or too few is repaired against the column widths of a clean
   page (`fit_rules`). On warped pages the long horizontal rules break up
   and the skew estimate can be badly off (Lublin p-055 pinned at the
   −1.5° search limit: 11 of 69 rows verified). `--skew-retry` re-reads every
   stored page that verified under 80 % of its rows at the other skew
   estimates (`table_ocr.skew_candidates`: shorter rule pieces, the row
   profile of the table body) and keeps the reading with the most verified
   rows, if it still covers the table's height and its numbered rows (on
   Lublin p-021, +0.25° verified 53 of 59 rows by dropping entries 3–12 at
   the top, and −1.0° split rows into unnumbered fragments: 77 rows for 64
   localities and 3 gminas); the angles tried are stored in `skew_tried`.
2. Every cell is read with tesseract. A row is accepted at once if it
   satisfies all four identities:
   **population = men + women = Σ religion = Σ nationality.**
3. Failing rows: every cell is re-read from several image variants and two
   engines (tesseract, RapidOCR). Mostly unread cells (small one- and two-
   digit numbers) also get tight crops around the ink. Each candidate value
   gets support from its share of the readings. The best-supported
   combination satisfying all four identities wins. At most one cell per
   identity may be computed from the others, and only if it is close to a
   reading.
4. A zero population is accepted only where a dash was printed. An
   "all-zero" solution of unread cells is rejected (`zero_ok`).
5. Names: a second reading with other scalings and segmentation modes when
   the first is empty or the entry number was read as a letter
   (`name_label`). Footnote marks are stripped from names (`clean_name`).

### Speed

* tesseract runs in-process through the system libtesseract's C API
  (`scripts/tess_capi.py`, used by `table_ocr.safe_ocr`): it gives the same
  text as the command line (byte-identical on 428 real cell images,
  `scripts/check_tess_capi.py`) and is about 25 times faster, since the
  model is not reloaded for every cell. `OCR_INPROCESS=0` switches back.
* RapidOCR's text detector by default enlarges each cell until its short
  side is 736 px, which made it 90 % of the time. A row is now first read
  with a 480 px detector, and only rows that do not verify are read again
  at 736 px (`SKOROWIDZ_FAST_DET`; `CENSUS_FAST_DET` does the same for the
  1931 tables, by block).
* Tested against the 736 px detector alone on 394 rows (6 pages, 4
  volumes): 365 rows verified against 362. Five rows differ: three are
  verified only with the hybrid, and two are verified both ways with
  different values (checked on the scan: each way is right once). On 2
  census pages: 17 of 28 blocks verified against 15, none changed.
* A page now takes 30–60 s alone (about 15 minutes before).

## Assembly (`scripts/skorowidz_assemble.py`)

* Running heads give the powiat. OCR variants of the same name
  ("IBrześć"/"Brześć") are compared fuzzily, so a gmina continuing on the
  next page keeps its localities.
* **Gmina check:** the localities of each gmina must add up to its printed
  total, column by column. This catches what the row identities cannot: a
  "3" read as "8" in population, women, one religion and one nationality
  column keeps the row consistent but breaks the gmina sums.
  - *One-row repair:* if exactly one locality explains the whole difference
    with single-digit OCR confusions (3/8, 5/6, 1/7, …), it is corrected and
    marked in `fix`.
  - *Exact derivation:* if exactly one locality of a complete gmina is
    unread, its numbers are the printed gmina total minus the others
    (`method = derived_gmina_total`).
* **Powiat check:** towns + printed gmina totals = printed powiat total.
* **Gmina rows:** a gmina total row is recognised by "Gm." before the name,
  also as OCR misreads it ("Gim.", "Grm.", "Głm.", "G m.", "GGm.", "rm.",
  "Cm."; `classify_row`). A missed gmina row was counted as a locality,
  doubling its gmina (Wołyń summed to 1.65 million instead of about
  1.44 million); `--relabel` now reclassifies stored pages.
  A gmina row's type column is empty, but OCR sometimes reads a settlement
  type into it, mostly "miasto". 13 gmina rows were then counted as towns
  ("5. Gm. Łuczaj", 6,559 people, Wilno; others in Lublin, Łódź,
  Nowogródek, Polesie and Wołyń). They doubled their gminas, and the next
  gmina's villages were folded into the previous one. A plain "Gm."
  ("Gm.", "Gim.", "Głm.", "GGm.") now makes a gmina row whatever the type
  column says, unless the population is between 1 and 999 ("ES Gm. Aun",
  a folwark of 104, stays a locality).
* **Repeated scans:** the Wilno scan repeats the spread p-042/043 as
  p-044/045 (the numbering runs on from p-045 to p-046, so nothing is
  missing). Postawy gmina was counted with those villages twice. The
  assembler now leaves out a page that shares at least 5 rows of 20+
  people, with the same numbers in every column, and at least 40 % of its
  rows, with an earlier page (`repeated_pages`; all page pairs of every
  volume checked: no other repeats).
* Gmina rows whose "Gm." OCR mangled beyond recognition ("fiam flawazna",
  "(im, Chomsk", "Gan. Czerwin") are found by their sums
  (`infer_gmina_rows`): a row without a settlement type whose population
  equals the sum of the rows after it, up to the next gmina row, that is at
  least twice the largest of them, and after which the numbering starts
  again at 1. Without the numbering test two real villages matched by chance
  (Krasne Sioło, Rejowiec). A gmina name printed on two lines ("4. Gm.
  Kamienica" / "Żyrowicka", the numbers on the second line) is merged into
  one gmina; before, the second line was counted as a village of 2,955.
  The numbering test now looks at the first row *with an entry number*
  (followed by a full stop or a space: Kielce prints "1 Rakówek") among the
  rows up to the third one with people, not just at the next row with
  people: the first entries of a gmina may be unread (Łódź p-140, "11. Gm.
  Kuźnica" / "Grabowska", 6,409 people counted twice because the first
  populated row was no. 8). The gmina's own label line, when OCR split it
  from its numbers ("fiam flawazna" 12,761 / "3. Ulm. Ierazne", Wołyń p-063),
  is not taken for the first entry. Lists without entry numbers (Wilno
  p-083) are not tested, and the test passes as before when the next row
  with people has no number or 1–2 (Lublin p-035: "jLAljów", then "4." for
  "2."). A mangled heading whose numbers line OCR split from its label line,
  the label line coming next as a gmina row without numbers, is a gmina row
  without any sum (Warsaw p-051 "0 fim IVTanhelin" 6,048 / "Y. tm. KoDYLN",
  p-149 "14 fm Tatar" 5,503 / "10. Gm. Zatory", p-175 "1. Mm Tala" 3,975 /
  "15. Gm. Załe"). A label with a mangled "Gm." (`LOOSE_GM`: "9. qm.
  Połaniec", "3. (im, Chomsk", "3. Gm Środziec", and Warsaw's heavy-face
  headings "0. UM. UZĄSCKOW", "o. UI. MLKOI", "1. Mm Tala") is not held to
  the numbering test (its "1." was read as "4." or "15."), its seat village
  may hold up to 80 % of the gmina (Połaniec), and with 1,000 people or more
  it needs no exact sum when the numbering starts again at 1 or 2 after it
  (its villages partly unread). Run against the previous rule on every
  volume, the new one loses none of the gmina rows found before and adds
  Połaniec, Środziec, Chomsk, seven in Warsaw and three in Lublin. Real entries
  that equal the sum of the rows after them by chance ("70. Rubieżewicze",
  miasteczko, 1,509 = its next 11 rows; "6. Bolimów", 1,160 = the next 16)
  keep their numbered place in the sequence and stay localities.
* Rows whose own cell reads agree (population = men + women) but whose
  stored numbers came from another reading that changed the population by
  more than half (`keep_raw_triples`): such an alternative closed the
  religion and nationality sums with a computed cell, using digits of two
  printed lines run together. Pomorze p-037 "14. Czeczewo", printed 258 =
  136 + 122, was stored as 25,929 = 13,663 + 12,266: the whole excess of the
  volume over the census (961,748 against 935,643). Others: Bielsk 4,759
  stored as 14,759, Gm. Busk 3,549 as 8,549, Krzeszowice 31,507 as 81,507.
  Population, men and women go back to the cells; a religion or nationality
  group too when its cells add up to that population, otherwise it is left
  and no longer adds up, and the downscaling uses the row's population only.
  Smaller disagreements (63 against 68) are left as they are.
* Galician section headings ("I. Miasta:", "II. Gminy:", "III. Obszary
  dworskie") come out of OCR as "Ii Gminy:", "NI. Obszary", "jj Miasta:" or
  ". Miasta:"; the pattern (`SECTION`) now goes by the plural word after up to
  four stray letters. A missed heading's section total was counted as a
  town: Stanisławów summed to 1.70 million (1921 census: about 1.34
  million), Tarnopol to 1.52 (about 1.43).
  OCR also reads "Miasta" as "Miasla" / "Miasła" (Przemyśl: the section
  total of 49,823 was counted as a town).
  A heading ending in "dworskie:" whose "Obszary" OCR lost ("m Qhezaru
  dworSkie:", Pomorze p-068) is read as the estates heading (`DWOR_HEAD`; the
  closing colon is required, so that a village "Pole dworskie" is not): Tczew's
  estates total, 6,010, had been counted as a commune. It is the only such
  label in the 16 volumes.
* A page's running head names the powiat that *starts* on it; when the page
  also prints that powiat's own heading ("18. Pow. Przeworsk"), the switch
  happens at the heading, and the rows above it stay with the previous
  powiat and section (Lwów p-047: 36 manor estates of Przemyśl had been
  counted as Przeworsk towns; Białystok p-104: 29 rows of Suwałki's last
  gmina, which also corrected that gmina's derived row by 1,874 people).
* A city county printed between two powiats ("M-to Lwów", 219,388, after
  Lisko's manor estates and before "13. Pow. Lwów") becomes its own unit,
  and the unnumbered rows after it that sum to no more than it (its five
  districts, two of them misread) are marked `part_of` it
  (`mark_city_districts`, Galician layouts only: in Wołyń the towns ahead
  of a powiat's gminas are separate towns). Lwów had been counted twice
  over, as 395,000. In a city unit every later row is a district, numbered
  or not, if together they add up to the city: Poznań's seven numbered
  districts ("1. Stare Miasto (na prawym brzegu Warty)" ... "7. Sołacz",
  169,422 in all) had been counted on top of the city, 338,844.
* A running head whose powiat name OCR garbled but whose number matches the
  previous page's ("16, Powiat Moszgllno" after "16. Powiat Mogilno",
  Poznań p-069) does not start a new powiat (`HEAD_NO`). It had cut
  Mogilno's communes in two: the first half, ended by its page, looked
  complete, and its one unread row was derived from the section's printed
  total as 18,966 people (a manor farm of 11). Łódź p-051 ("Koónih") had
  done the same to Konin's gmina Tuliszków (a hamlet derived as 6,782), and
  Lublin p-104 and Kielce p-015 had moved a gmina's last rows to the
  powiat's towns. Only the previous page's running head counts: where a
  garbled heading row set the powiat ("Suify" for "5. Pow. Sarny", Polesie
  p-068), the next page's running head still renames it. When two pages
  with the same number disagree on the name, the one the volume's powiat
  list knows wins and the other's rows are renamed, keeping their gmina
  (Nowogródek p-041, "2. Powiat Tida" between pages of Lida).
* Parts of a locality printed under it without an entry number (Poznań,
  Cieszyn, Galicia: "Jaworze Dolne, wieś" under "9. Jaworze") are marked
  `part_of` it and kept out of every sum when the numbers show it: a part
  equal to the parent (listed jointly), or the first two or more parts adding
  up to the parent's population (`mark_parts`). A label ending in a
  settlement type (", wieś", ", osada", ", przys.") or starting with a stray
  "0" counts as a part even if OCR put a number in front of it: "0 Blatnia,
  wieś" had cut Jaworze's six parts off, and Bielsko's gminas summed to
  41,418 against 39,127 printed (now equal). A city county ahead of the first
  powiat heading (Bielsko, "1. M-to Bielsko") becomes its own unit, as Lwów.
* **Poznań and Pomorze (t. X, XI):** every rural commune and estate is a
  numbered row in large type, with its parts ("Białebłota, wieś", "Czajki,
  osada", "Młynek, os. mł.") indented under it in small type. The sum test
  above caught few of them: the parts' figures rarely add up to within
  0.5 % once read, and two communes whose numbers OCR garbled ("pp
  Dąbrówczyn", "7% Dobrcz") were taken for parts of the commune above. The
  sections summed to 106–150 % of their printed totals. The type size
  settles it: `scripts/skorowidz_digits.py` measures the height of the
  digits in each row's number cells (on t. X p-022 22–26 px for communes,
  17–21 px for parts, including the garbled rows), and caches it per page
  (`<tag>/digits/`). The name column is no use for this: on a tilted scan it
  can lie half a line off the row bands, which are cut from the number
  columns. The assembler splits each page's heights into two sizes
  (threshold halfway between the two centres if they differ by 12 % or
  more, otherwise the volume's) and marks every small-type row `part_of`
  the large-type row above it in the same section (`mark_parts_by_size`).
  Where the commune row fails the population checks and all its parts with
  numbers pass them, the parts are counted instead (`part_of` = −1 on the
  commune row). After this, the sections of the 13 Poznań powiats read so
  far and the 7 of Pomorze add up to 0.91–1.05 of their printed totals
  (mostly 0.95–1.01; the rest is in unread rows).
* County cities printed as "6. Miasto Grudziądz" (t. XI) or "1. Miasto
  Bydgoszcz" (t. X) become their own unit as "M-to Lwów" does; Grudziądz
  (33,516) had been counted as an estate of Gniew (estates 6.5× their
  printed total).
* A section total row whose heading OCR lost (t. XI p-033: an empty label
  with 27,270, the Grudziądz "II. Gminy" total) left the communes in the
  towns section (15× its total). In Poznań and Pomorze an unlabelled row of
  1,000 or more people in the towns or communes section is taken as the next
  section's heading if the large-type rows after it, up to the next
  heading, add up to 85–102 % of it (`infer_section_rows`).
* **Column headings read as rows:** where the header rule is found too high,
  the column headings ("Miasta, Gminy, Obszary dworskie, Miejscowości") and
  the row of column numbers (2, 3, 4, 5 …) are read as table rows, and the
  heading words open sections: Wilno p-030 got a towns section in the middle
  of Duniłowicze gmina, and Gostyń's estates in Poznań were split at p-037.
  (Duniłowicze's rows sum to 5,251 against 3,291 printed; that gap is
  probably a misread printed total, 5,291 with 3 for 5, not this.) The assembler sets aside the rows at the top of
  a page up to the column-number row or the last heading word without
  numbers, never past a numbered row with verified numbers (`head_block`;
  14 pages). Footnotes typed as rows ("Gminy: a — przypada …", "Gm. Holoby:
  d-") are set aside too (8 rows in all volumes): they had split Grodzisk's
  communes into two sections.
* **Misread powiat headings:** a powiat heading OCR garbled named that
  powiat's first rows until the next page's running head gave the right
  name: Polesie had powiats "iśamiezi" (11,312 people, p-028: Kamień
  Koszyrski) and "Suify" (29,252, p-068: Sarny), Wołyń "iat" (43,441, p-039:
  Krzemieniec, opening with its towns) and "Wiodzi" (20,557, p-075:
  Włodzimierz), Kielce "Rodzin" (32,244, p-015, between two runs of Będzin
  rows). A run of rows under a powiat name that matches neither a running
  head on another page of the volume nor a powiat of the volume's
  voivodeship in the base table, on one page only, is renamed after the run
  that follows it, if that starts on the same or the next page
  (`misread_powiats`; city units are left alone). A first version without
  the last conditions renamed real powiats whose running heads OCR had
  missed (Rzeszów, 140,068 people, into Sambor; Tarnów in Kraków); with the
  base table's powiats of all voivodeships, "Rodzin" was taken for Grodzień
  and kept; and p-015's own running head reads "Rodzin" too, so a running
  head vouches for a name only from another page. The base table's names
  had only the adjectival form, cut to a stem ('BIALSKI' -> 'BIAL'): Biała
  (Kraków volume, p-019), whose heading and running head read "Biafa", was
  renamed after the next powiat, Bochnia, which then held 183,707 people
  for about 108,000 (found by the overcount check once the town fixes
  located Biała and Kęty). The nominative in the base table's brackets
  ('BIAŁA KRAKOWSKA', 'BIAŁA') now counts as a known name, and the fixes
  table restores "Biała". So do the 1921 powiats the geocoder lists for the
  volume (`POWIATS_1921`), which include those abolished by 1934: once a
  running head no longer vouched for its own page, Bohorodczany and
  Peczeniżyn (Stanisławów volume, about a page each, absent from the 1934
  base table) were renamed Dolina and Rohatyn; caught in the reassembly log
  before the downscaling used them.
* The Kraków volume divides powiats into court districts, each with a total
  row ahead of its two sections (I. Miasta, II. Gminy; no manor-estate
  section). When "1. Okrąg sądowy" and the district's name fall on separate
  lines, the numbers stand on a row reading just "Bochnia" (45,976), which
  counted as a town. `infer_court_rows` takes such a row as the district
  total if it follows an "Okrąg sądowy" row without a population, or if its
  population equals the printed totals of two or more consecutive sections
  after it (one section is not enough: in Stanisławów the village Żywaczów,
  1,690, matched the estate section after it, 1,685). In the Kraków pages
  read so far it finds 16 such rows, after which every row but Kraków city
  (183,706) falls inside a section; in the three eastern volumes it finds
  none.
* **City counties outside Galicia:** a "Miasto X" row of 10,000 or more
  people that does not stand in a powiat's town section is a city county
  printed between two powiats, as in Galicia. Łódź city (451,974, p-073)
  had been filed under the last gmina of Łęczyca (573,922 against about
  122,000).
* **Manual fixes** (`config/skorowidz1921_fixes.csv`, `manual_fixes`): a
  short list of corrections for large places, each checked against the scan
  and cited there: names OCR garbled or read one row off, gmina total rows
  read as towns, misread powiat names, and (action `values`) the numbers of
  a town whose row OCR misread, typed from the scan once its religion and
  nationality columns are seen to add up (Radziejów, 3,164). On Kielce p-014 the name column was
  read one row below the figures, so Będzin's 27,855 people stood under
  "Czeladź", and Sosnowiec's 86,497 under "OK Zawiarnia". The five towns are
  renamed. Gm. Bejsce's total row (5,131) had been read as a town of
  Pińczów, counting its people twice. In Łódź the running heads read
  "Koónih" (two pages of Konin), "Łódł" and "Śleradz". The one-row shift of
  Kielce p-014 may occur elsewhere: it is caught only where it garbles a
  name badly enough not to geocode, and a village under its neighbour's name
  is placed within the same gmina.
  The 1931 gmina index gives a second check on towns: each town's 1921
  figure there (on 1932 boundaries) should be close to the gazetteer's under
  the same name (`scripts/gmina_growth.py`). It found the same shift among
  the towns of Pułtusk (Warsaw p-143): Pułtusk's 13,504 people stood under
  "Nasielsk", Nasielsk's under "Seronk", Serock's under "Wyszków", and
  Wyszków's under "WYNZKUW", so Pułtusk's people were mapped at Nasielsk.
  The gmina below, Gm. Gołębie, was read "UI0. UOŁĘDIE": action `gmina`
  renames a gmina in the powiat of a page (`old=new`), for its villages.
  Kamienna (Kielce p-054, 8,163) is renamed Skarżysko-Kamienna, its name in
  the gmina index and in GeoNames: under its 1921 name it had been placed at
  Kamień, a village of Opoczno powiat.
  Places whose figures fail both checks are left out of the locality
  estimate, so the large ones were read off the scans (action `values`):
  Bielsko 19,785, Kozienice 6,878, Niwka 5,038, Bielsk 4,759, Ożarów 3,456,
  Izbica 3,085, Łączna 2,455 (OCR 24,590), Symonów 2,368 (OCR 42,000) and
  Łużki 1,362 (OCR 13,269).
* **Nationalities printed one line low.** On some pages the nationality
  block is set one line below the rest of the row (Niwka, Izbica, Łużki), so
  each row is read with its upper neighbour's nationalities. Such a row is
  still used through its religion, which adds up. Counted as a row whose
  nationalities fail while the next row's add up to its population, this
  affects 61 rows with about 16,000 people: 39 rows on 17 pages of the
  Lublin volume, 13 in the Wilno volume, 5 in Kielce, and single rows
  elsewhere. They are not shifted back yet.
* Only each volume's table pages are assembled (`TABLE_PAGES`): the
  alphabetical index at the end of a volume OCRs as phantom rows (Polesie
  p-076–094 added about 75,000 people).

Outputs: `data/processed/skorowidz1921/<tag>_localities.csv` (one row per
locality, all 20 numeric columns, verification method) and
`<tag>_gminas.csv` (printed vs summed totals and differences).

## Geocoding (`scripts/geocode_localities.py`)

GeoNames populated places (BY, UA, PL, LT dumps, CC BY 4.0) inside the 1934
powiats that the 1921 powiat overlaps (+12 km), matched by a phonetic key
shared by Polish spelling, Cyrillic and Latin transliterations of
Belarusian, Russian and Ukrainian:

* sz/ш/sh → s, cz/ч/ch → c, ch/х/kh → h, w/в → v, y/ы/и/і → i, g/г → h,
  o → a (Belarusian akanye: Domaczów ~ Damachava);
* endings -ów/-ava/-ovo/-ev/-iv merged;
* modifiers (Wielkie / Bol'shie / Vyalikiya, Małe / Malyye, Nowy / Novyy,
  Górny / Verkhniy …) reduced to one token, so "Motykały Wielkie" matches
  "Bol'shie Motykaly";
* if nothing matches, the name without its modifier ("core name") is tried;
  the point is then the main village's.

Town markers are stripped before matching ("M-to Lwów", "Bochnia, m-to",
"Lubaczów. m to.", "Komarno, in-to", "Borysław, wieś"). Before that fix,
Lwów city (219,388) and many Galician towns did not match or matched a
village (Krosno → Mała Krasna, Sambor → Staryi Sambir). A town takes the
most populous of the near-equal candidates, and towns are left out of the
gmina re-ranking below, since a powiat's town section is not one place
(Lida had been flagged `far`). Located population rose from 76.7 to 89.8 %
in Lwów, 84.2 to 91.1 % in Kraków and 86.8 to 94.0 % in Kielce.

1921 powiats are mapped to the 1934 powiats they overlap: by an explicit
table for the eastern and Galician volumes, otherwise by the longest stem
shared by the seat and the 1934 adjective (Kalisz ~ KALISKI). Where the
stems differ (Rawa ~ RAWSKI, Końskie ~ KONECKI, Iłża ~ IŁŻECKI, Koło ~
KOLSKI) or the seat has two words (Mińsk Mazowiecki), or the powiat was
abolished (Słupca, 1932: Konin, Koło, Września; in Poznań Grodzisk, Koźmin,
Odolanów, Ostrzeszów, Pleszew, Strzelno, Witkowo and Śmigiel), or the rural
powiat shares its stem with a city unit (Bydgoszcz), `STEM_EXCEPTIONS` gives the
answer; before, such powiats were matched against the whole voivodeship,
which placed only 51 % of Rawa's and 63 % of Mińsk's people. Powiats missing
from the explicit tables were added: Turka (Stanisławów voivodeship in
1921), Strzyżów (abolished 1932), Spisz (joined to Nowy Targ 1925) and
Białowieża (the 1921 forest powiat).

Ambiguous matches are re-ranked by distance to the median position of the
gmina's confident matches; a match over 40 km from it is flagged `far` and
not mapped.

## Status (in progress)

All volumes above are queued in four CPU lanes (`scripts/queue_chain.sh`,
logs `data/interim/skorowidz1921/lane<n>.log` and `run_<tag>.log`; pages
made before the current page-geometry code, 2026-12-05 13:35 UTC, are
redone). On 5 December at about 19:30 UTC the Kraków, Wilno, Lublin and
Warsaw volumes were stopped half-way, so that their remaining pages are read
with the header, short-table and table-bottom fixes; `scripts/finish_volume.sh`
reads those pages, repairs the pages read before (`--below-retry`), retries
badly verified pages at other skews, and assembles and geocodes the volume
(logs `finish_<tag>.log`). The notes below are from the Polesie pilot.


* Pages p-013–p-019 processed (Brześć powiat): 269 of 269 rows with numbers
  pass the four identities; gmina totals agree in population for most
  gminas, and the remaining differences point at unread rows (now handled)
  or gminas continuing on unprocessed pages.
* 93 % of the population of those pages is geocoded.
* Map: `scripts/make_dotmap_1921.py` → `outputs/maps/skorowidz1921_poleskie_nat.png`
  (one panel per nationality, 1 dot = 50 people) and `_rel.png` (religion).
* Progress map of all volumes: `scripts/make_progress_map.py` →
  `outputs/maps/progress_1921_gazetteer.png` (share of table pages OCR'd per
  volume; dot density of declared nationality for the volumes assembled and
  geocoded, 1 dot = 100 people; unverified rows only if their nationality
  columns add up to their population). It also prints an overcount check:
  located people in each 1934 powiat against the powiat's 1921 population;
  since not everyone is located the ratio should stay at or under 1.
  After the fixes above no powiat exceeds 110 % (Białystok city does, but
  only because the base table's 1921 figure for it, 2,647, is wrong).
  Usable totals: Polesie 0.88, Wołyń 1.33 (1921: about 1.44; the rest in
  unread or unverified rows), Nowogródek 0.81, Białystok 1.29, Stanisławów
  1.34, Tarnopol 1.42 million.
* The Galician volumes are complete (5 December). All rows summed, after
  the fixes of that evening: Lwów 2.734 million against 2.718 printed (2.499
  in the powiats' section totals plus Lwów city, 219,388), Stanisławów 1.358
  against 1.349, Tarnopol 1.437 against 1.429 (+0.6 to +0.7 %), Kraków 2.021
  against 1.992 (+1.4 %; the rest mostly in Żywiec and Nowy Targ, whose
  gmina sections exceed their printed totals by 10–35 %, probably parts not
  recognised as parts), Cieszyn 0.149 million. The excess is unverified
  rows whose population is misread and parts not marked as such.
* Volume totals counting only rows that satisfy population = men + women
  (verified, or unverified with that identity holding; a few rows read e.g.
  42,000 for 2,510): Wołyń 1.414 million (1921: 1.438), Polesie 0.882
  (0.879), Nowogródek 0.813 (about 0.80), Białystok 1.301 (1.305), Lwów 2.721
  (2.718), Stanisławów 1.356 (1.349), Tarnopol 1.432 (1.429), Kraków 2.007
  (1.993), Wilno 0.453 (0.474 printed in the volume): from −4.3 % to +1.6 %.
  (Wołyń, Polesie and Nowogródek after the gmina rows read as towns were
  removed: before, Wołyń counted Gm. Czaruków's 18,416 people twice, and
  Nowogródek and Polesie 7,590 and 4,793.) The census figures for Wołyń, Polesie,
  Nowogródek and Białystok are the voivodeship totals as commonly cited, at
  1921 boundaries; the Galician ones are the volumes' own printed totals.
* The overcount check now lists separately the powiats without a 1921 figure
  in the base table (Silesia: Bielsko, Cieszyn, and a few Cieszyn villages
  placed in Pszczyna and Rybnik; Oszmiana, outside the 1921 census, 3,254
  people of Wilno land placed there). Of the two powiats still flagged, both
  are artefacts of the areal base: Białystok city (2,647) and Równe, whose
  1921 population is shared with Kostopol (split off in 1925) by area, so
  Równe, with its city, gets too little. Pińsk (1.10) is the same case: the
  1921 Pińsk and Łuniniec powiats were redrawn (Stolin was formed from
  parts of them) and the base spreads Pińsk city's 23,468 people by area;
  the volume's own 1921 Pińsk powiat has 138,808 in consistent rows.
* The Kielce page of the 1931 census that Wikimedia refused (Tabl. 11
  p. 63) was fetched later; it is not needed: the base table's 1931
  religion figures for its powiats (Końskie 179,174, Kozienice 143,107,
  Olkusz 151,729, Opatów 186,547, Opoczno 130,524) are those printed there.
* Wilno (the four powiats of the 1921 census: Brasław, Duniłowicze, Dzisna,
  Wilejka; finished 5 December, after the fixes for gmina rows read as
  towns and the repeated pages): consistent rows 453,370. The volume's own
  printed gmina totals add up to 453,515, plus 20,260 in its six towns:
  473,775, so 95.7 % is in rows that pass the identity. The base table gives
  the same area (1934 powiats Brasław, Dzisna, Postawy, Wilejka, Mołodeczno)
  about 493,000 for 1921, spread by area from the 1921 powiats; the gap of
  about 19,000 between that and the volume is not explained yet (powiat
  boundaries changed in the 1920s: Druja, Miory and other Dzisna gminas went
  to Brasław, and Mołodeczno was formed partly from Oszmiana, which was
  outside the 1921 census).
* Kielce (finished 5 December): 9,581 locality rows, 134 of 307
  gminas match their printed totals in every population column; consistent
  rows 2,506,051 against 2,535,898 in the 1921 census as commonly cited
  (98.8 %; 2,511,182 before Gm. Bejsce's total row, read as a town, was
  taken out). Some gminas are folded into their neighbours by missed gmina
  headings (Suchedniów 32,919 against 11,535 printed, Osiek 18,458 against
  8,394), which leaves the totals as they are.
* Łódź (finished 5 December): 9,016 locality rows, 105 of 239 gminas match
  their printed totals; consistent rows 2,266,955 against 2,252,769 in the
  base table (+0.6 %). Per powiat the volume agrees with the base table
  where boundaries did not change (Łęczyca 121,948 against 122,422, Brzeziny
  123,616 against 125,529, Piotrków 196,752 against 197,285), once Łódź city
  is its own unit.
* Poznań p-105 is a scan of the volume's cover, bound in between book pages
  83 and 84 (p-104 and p-106, Powiat Środa, follow on without a gap). Its
  OCR error ("1 column rules") is expected; the progress map leaves the page
  out of the volume's count (`NOT_TABLE`).

## Known limits

* Some row identities can be met by a wrong combination of readings; the
  gmina check catches most of these, not all. The typical case: a small
  number (often with a footnote letter, e.g. "2ᶜ") is read as blank, and
  the one computed cell of that identity absorbs it (3 + 2 read as 5 + 0;
  751 + 5 read as 756 + 0). Measured with the gmina check, in gminas whose
  localities add up exactly to the printed population (5 December): people
  moved between nationalities by such misreadings are about 0.25 % of the
  people in Polesie, 0.3 % in Białystok, 0.15 % in Stanisławów (there one
  way, Ruthenian to Polish: about 1,000 people in 677,000), 0.1 % in Wołyń,
  under 0.05 % in Nowogródek and Tarnopol. 5–20 % of verified rows have a
  cell read as blank next to the computed one, but most of those blanks are
  faint dashes; the gmina sums show the net effect is small. The larger
  error is rows missing altogether: in gminas with every row read, the
  localities fall short of the printed totals by 0.2 % (Białystok) to 10 %
  (Wołyń), from rows lost in line segmentation or filed under a
  neighbouring gmina.
* A check of the number of digits from the ink width of each cell
  (`SKOROWIDZ_DIGIT_CHECK=1`, tabular figures about 17 px apart) was meant
  to catch these, but on faint scans (Polesie) the estimate undercounts and
  rejected right rows; it is off. Marking such cells unknown instead
  (`SKOROWIDZ_INK_UNKNOWN=1`) let wrong rows through (Turki, Nowogródek
  p-016: 550/429 for 250/129); also off.
* Hamlets that disappeared after 1939 are often missing from GeoNames;
  they are listed with `quality = none` and their people are not mapped
  (the share is printed on each map panel).
* Dot positions within a locality are illustrative.
