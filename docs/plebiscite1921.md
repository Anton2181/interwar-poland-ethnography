# Upper Silesia by commune: the 1910 census and the 1921 plebiscite

The 1921 Polish census did not count Upper Silesia, which was German until
1922. The 1931 census gives this region only by powiat. So the locality
estimate first drew every rural gmina of a Silesian powiat with the same
composition. This step gives each gmina its own German share, from two
earlier counts made commune by commune.

## Source

J. Dziewulski (ed.), *Les résultats du plébiscite en Haute-Silésie*
(Warsaw 1921). Its tableau III, *Tableau comparatif du recensement de la
population en 1910, avec les résultats du plébiscite du 20 mars 1921*, runs
over pp. 12–61. The scan is at the Opole Digital Library
(obc.opole.pl/Content/12913, file `11100s.pdf`) and is kept in
`data/raw/external/plebiscite1921/dziewulski_fr/`.

For every commune and manor district of the 21 voting arrondissements, the
table gives:

- **1910 census:** Polish and German speakers, and total people. The figures
  come from the Prussian *Gemeindelexikon*. The rest of the total is
  bilingual or speaks another language, such as Czech/Moravian near
  Racibórz.
- **20 March 1921 plebiscite:** votes for Poland, votes for Germany, and
  total votes, void ones included. The figures come from the Allied
  commission's *Bulletin officiel*.

Names are polonised after K. Prus's 1920 list, with the German name in
brackets.

**Bracketed pairs.** Some entries take two bracketed lines: the commune and
a manor, or a part of the commune, counted apart in 1910 but voting
together. The parser adds both lines up.

**Separate votes.** A few mine colonies (Kopalnia Anna, Charlotengrube)
voted on their own. Their 1910 people are counted under another entry
(*voir …*).

## Reading it: `scripts/plebiscite1921.py`

The PDF has a text layer from the library's FineReader OCR, read with
`pdftotext -bbox-layout`. The parser works as follows:

- **Columns.** It places each figure in one of six right-aligned columns
  by the right edge of the word, shifted per page.
- **Line owners.** A figure line belongs to the entry whose name line is at
  most 6 pt below it, and otherwise to the entry above. This puts the main
  1910 line a few points above the name, and the manor line just below it.
- **Arrondissements.** Headers are counted in sequence, because the OCR
  misreads the numerals: XVIII comes out as XVII. Their printed totals are
  the check on the sums.
- **Unnumbered lines.** An unnumbered line that starts where the names start
  is an entry of its own, such as a colony. One that is indented further is
  the second line of a long name.

**Output.** `data/processed/plebiscite1921/communes.csv` has 1,583 entries.
`arrondissements.csv` has the printed totals next to the sums.

### Checks

Each entry is checked as follows:

- **1910:** Polish + German must not exceed the total, and the rest should
  be small.
- **Votes:** for Poland + for Germany must not exceed the total, and the
  void votes should be few.
- **Vote lines:** an entry should have only one. A second one means it took
  another entry's votes. This is how the Kryry votes were found inside
  Lędziny: the sums happened to fit.

Every entry used for the 1931 gminas (421 in all) that failed a check was
looked at on the scan. The results are in `config/plebiscite1921_fixes.csv`:

- **31 misreadings** were corrected.
  - Dropped digits.
  - A second bracketed line that was not added.
  - A broken "1/9" for 19.
  - Votes that slid to the next entry.
  - Five entry numbers.
- **32 entries are as printed** (marked `checked`). The book's own figures
  do not add up in about one entry in twenty. For example, Kamienica has
  426 + 89 votes for a printed total of 301, and Kalina has 107 + 86 for 462.
  Most of these misprints are in the totals, which are not used.

After the fixes, the sums of the arrondissements that matter agree with
their printed totals as follows:

| Arrondissement | Agreement with printed totals |
|---|---|
| Tarnowskie Góry | within 5 |
| Pszczyna | 1910 total exact |
| Katowice | 1910 total exact; German +451 against a header read "05.763" for 65,763 |
| Rybnik | within 0.4 % |
| Lubliniec | within 1 % |
| Bytom | 1910 figures and votes for either side exact |

Bytom's total votes are short only where two garbled totals of communes
left in Germany were dropped (Karb, Rozbark).

## Matching the 1931 gminas: `scripts/plebiscite_gminas.py`

The 322 gminas of the six powiats come from part 2 of the 1931 gmina index
(`docs/gmin1931.md`). Two of them, Chorzów and Hajduki Nowe, went into the
city of Chorzów in 1934, which leaves 320 on the map. Each is matched within the arrondissements that went
to make its powiat, its own first. Rybnik also took communes of Racibórz
and Toszek-Gliwice; Katowice took communes of Zabrze, among them
Bielszowice, Kończyce, Makoszowy and Pawłów.

| Matched by | Gminas |
|---|---|
| name: spaces and punctuation aside, words in any order, diacritics optional | 265 |
| close spelling: ratio ≥ 0.85, same first letter, qualifiers agree (Dolne ≠ Górne) | 22 |
| hand (`config/plebiscite1921_gminas.csv`) | 31 |
| none | 4 |

The 22 close spellings were each looked at. A gmina also takes the manors
of its commune's name, since by 1931 they were part of it.

The hand matches cover several kinds of case:

- **Renamed:** Jastrzębie for Jastrząb, Brzeziny Śląskie for Brzezina,
  Zofjówka for Sophienthal.
- **Merged:** Rozdzień-Szopienice; Siemianowice Śląskie (Siemianowice and
  Huta Laura); Nowa Wieś with the Wirek manor (Antonienhütte); Janów with
  the Giszowice manor (Giszowiec and Nikiszowiec); Ruptawa with Ruptawiec.
- **Skrbeńsko with Gołkowice.** Gołkowice has no 1931 gmina. Skrbeńsko
  alone had 540 people in 1910 against 2,290 in 1931. With the Gołkowice
  commune and manor it comes to 1,928, and the 1930 votes fit the same way
  (`docs/sejm_slaski1930.md`).
- **Mine colonies:** Charlotengrube goes with Rydułtowy, and Kopalnia Anna
  with Pszów.
- **Manors that became gminas:** Wełnowiec, Murcki, Świerklaniec.
- **Two uncertain:**
  - Goczałkowice Zdrój is taken as Goczałkowice Dolne.
  - Bytom Nowy (Friedenshütte) is not listed apart. It shares
    Świętochłowice's entry, whose second line, a large manor of 7,473
    people, may be it.

**No match:**

- Wymyślacz
- Borowa Wieś
- Jastrzębie Zdrój
- Godula

**Result.** `data/processed/plebiscite1921/gminas.csv` has the entries
matched to each 1931 gmina, their summed figures, and how each was matched.
Matched gminas hold 913,537 of the 923,765 people of 1931.

## Use in the estimate

`downscale_localities.plebiscite_index`, `tilt`

**The index.** For each gmina, it is the mean of two log-odds:

- of German in the 1910 census (German speakers over all people);
- of the votes for Germany (over the votes for either side).

Each is taken with half a person added either way.

The two measure different things:

- **The census measures language.** It undercounts German loyalty among
  Polish speakers.
- **The vote measures allegiance.** It is swollen by out-voters: people
  born there and living in Germany, 182,288 votes for Germany in all
  (Dziewulski, ch. II).

Across the gminas the two correlate at r = 0.6: 0.3 in Lubliniec and
0.87 in Świętochłowice. The mean keeps either's peculiarities from deciding
alone.

**Thinly matched gminas.** A gmina whose matched 1910 people are under a
quarter of its 1931 people gets no 1910/1921 component. This affects two
gminas: Wełnowiec (Katowice powiat) and Świerklaniec (Tarnowskie Góry),
whose only match is the Neudeck manor.

**The 1930 vote.** Since December 2026 the index has a third component: the
German lists' share of the valid votes in the Silesian Sejm election of May
1930, the one count of this kind after the partition. The index is now the
mean of three log-odds, and a gmina takes the mean of those it has. The
thinly matched gminas and the four without a 1910/1921 match get it from
1930 alone. See `docs/sejm_slaski1930.md`.

**The tilt.** Within a powiat, the towns and the countryside are handled
apart:

1. Each part's Polish and German people, as the model has them, stay
   together.
2. They are shared out as German = (Polish + German) × logistic(index + b).
3. One b serves the whole part, found so that the part's German total is
   kept.

Each gmina's total and its other groups (Jews and others) stay as they
were. A gmina without an index takes the part's mean.

So the model still decides how many Germans a powiat had in 1931, in each
scenario. The earlier counts decide only where in the powiat they lived.

**Result.** In the best scenario, the 118,800 Germans of the six powiats
(`silesia_rc_polish_to_de` = 0.10, `docs/sources_and_parameters.md`
section 4) are spread over the gminas by the three-source index. Rural
gminas range from 0.7 % German (Królówka) to 77 % in the old German
colonies of Pszczyna powiat, Hołdunów (Anhalt) and Gać. The median is 9 %.
Among the towns:

| Town | German share |
|---|---|
| Tarnowskie Góry | 21 % |
| Pszczyna | 17 % |
| Lubliniec | 16 % |
| Mysłowice | 15 % |
| Mikołów | 9 % |
| Woźniki | 4 % |
| Bieruń Stary | 2 % |

`outputs/maps/silesia_german_1910_1921_1930_1931.png`
(`scripts/make_silesia_map.py`) shows the 1910 share, the 1921 and 1930
votes and the 1931 estimate side by side.

## Limits

- **Two decades of change.** Two of the index's three sources describe
  1910–1921. After the partition in 1922, many Germans left Polish Upper
  Silesia, mostly officials and the educated from the towns and industrial
  gminas. Migrants also came in. The 1930 vote is the only source from
  after the partition, and it is a vote, not a census
  (`docs/sejm_slaski1930.md`).
- **Size is not checked.** A gmina whose 1931 territory differs from its
  1910 communes in ways the index cannot see keeps an index from the wrong
  people. Only the size test above guards against this.
- **The cities are one point each.** Katowice and Chorzów have no inner
  variation.
- **Cieszyn Silesia is not covered.** It was Austrian until 1920 and held no
  plebiscite, so these sources do not reach it.
- **Not used for the totals.** The plebiscite does not change the powiat
  totals. Those come from `silesia_rc_polish_to_de`, calibrated against
  historians' estimates and the 1930 Silesian Sejm vote
  (`docs/sources_and_parameters.md`, section 4).
