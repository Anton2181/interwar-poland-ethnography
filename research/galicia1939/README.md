# Galicia, 1 January 1939

**Noncommercial research only.** Volodymyr Kubijovyč, *Ethnic groups of the
South-Western Ukraine (Halyčyna–Galicia) 1.1.1939*, Wiesbaden, Harrassowitz,
1983, ISBN 3-447-02376-7, pp. 3–112. CSV transcription by
[kavryn](https://github.com/kavryn/galicia-1939-kubiyovych/tree/main/data-csv),
[CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/).
The same restriction applies to these derived tables and map.
The data remain separate from the main model, atlas and GIS package.

[Map](comparison.png) · [Community crosswalk](communities.csv) ·
[District rows](districts.csv) · [Checks](checks.csv) · [Upstream definitions](transcription_notes.md)

The source CSVs were renamed within.csv and beyond.csv without changing
their contents. The latter covers selected communities outside the author's
defined territory. It cannot supply totals for all remaining territory.
The upstream transcription was inspected, not the original scans.

Run `python scripts/galicia1939.py` from the project root. It verifies
both source Git blob hashes and checks category sums and each level
against its children. The 16 discrepancies agree with the upstream report
on row, column, actual and expected value. No numbers were silently fixed.
District, community and part rows overlap. Use only one level at a time.

Within the author's territory, 55 district rows total 5,824,080, while
3,754 community rows total 5,824,015. The seven district categories include
3,727,635 Ukrainians, 16,405 Polish-speaking Ukrainians, 874,270 Poles,
72,250 Polish colonists, 515,135 latynnyky, 569,345 Jews and 49,040 Germans
and others. These are author estimates. The secondary summary previously
used in this project rounds the population to 5,824,100 and differs in
some category counts. Keep the two series distinguishable.

The additional section has 112 communities with 164,500 people.
The crosswalk uses district IDs and unique normalized Polish names within
the corresponding 1934 district in the project's Geomelon/Wikidata index.
The map includes 2,987 candidate matches across both sections, excluding
directly flagged community rows. Unmatched communities and all uncertainty
marks remain in the CSV. The points are modern references, subject to
boundary changes, renamed places and missing namesakes. The map shows
only pop_ua and pop_latyn separately. No reassignment of the latter to
either national group is implied. Compare 1931 and 1939 only after aligning
boundaries, population changes and category definitions.
