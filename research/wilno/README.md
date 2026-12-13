# Wilno region across two censuses

[1897 language map](language1897.png) · [Counts](language1897.csv) ·
[Districts excluding listed towns](outside_listed_towns.csv) · [1931 short results](wilno1931.csv)

## Russian census, 1897

Selected historical facts from the [Konopatov transcription](https://k-da.dev/russia-1897/)
via [Baushkiner/history_stats](https://github.com/Baushkiner/history_stats/blob/2979eaa7f41efead9182ae866389bea4cfe8b432/data/out/census_1897_kda.json).
Each row links to its district or town. Counts combine sexes. The five
columns retain Lithuanian, Belarusian, Polish, Jewish and Great Russian
as language labels. Other includes all remaining categories, including
Samogitian. These counts describe mother tongue, not modern identity.
The upstream rekeyed compilation has no stated open licence. This folder
reports selected numerical facts for research, without redistributing the
underlying compilation. Original census pages have not been collated.

Boundaries are the seven Vilna governorate features from [RISTAT via
history_stats](https://github.com/Baushkiner/history_stats/blob/2979eaa7f41efead9182ae866389bea4cfe8b432/data/out/boundaries/districts_1897.geojson).
Gijs Kessler and Andrei Markevich, [Russian Empire Historical GIS Maps
(1897)](https://doi.org/10.34894/NQOASN), IISH, CC0.

Run `python scripts/wilno_history.py`. The seven district rows reproduce
the Demoscope governorate total of 1,591,207 and all five reported language
totals exactly. Nine town rows are nested inside districts. Subtracting
only the towns with separate returns leaves the remainder, which may
include small towns. Lithuanian accounted for 3,131 of 154,532 people
in Vilna city (2.03%) and 72,899 of 208,781 elsewhere in its district
(34.92%). These are different geographies from the 1931 districts.
No 1897 shares were transferred to 1931 villages.

## GUS short results, 1931

The 15 Wilno rows are numerical extracts from [Anton2181/politest,
census1931_strata.csv](https://github.com/Anton2181/politest/blob/6ad6481efbe2b80abb8e52b98fb2febf53087cd1/plsim/data/census1931_strata.csv),
reporting the GUS short results, Mazowiecka Biblioteka Cyfrowa edition
14481. The page field refers to that PDF. T and R denote towns and
countryside, C a separate city. Blanks mean the short table lacks a
separate column. Estimates from that repository's simulation are not used.

| Page | Area | Lithuanian in towns | Lithuanian outside towns |
|---|---|---:|---:|
| 334 | Oszmiana | 6 | 1,556 |
| 338 | Święciany | 495 | 42,498 |
| 358 | Wilno-Troki | 7 | 16,928 |

The original OCR agrees on both Święciany figures and the verified
Oszmiana rural figure. Oszmiana's detailed urban row fails other checks.
Wilno-Troki's unverified total is one below the short-results sum.
These figures do not resolve individual villages.

Page 346 reports 1,579 Lithuanian speakers among 195,071 residents in
Wilno city. Polish, Belarusian, Russian and combined Yiddish/Hebrew counts
agree with the harmonised base. The base language columns fall 1,964 short
and have zero in the residual field. V2 now retains its detailed counts,
assigns 1,579 to Lithuanian and leaves 385 in other. The original source
table stays intact. The preliminary religion discrepancy remains unresolved.
Rounded group counts sum to 195,073. The two-person excess is rounding.

## Grouped language fit

For Oszmiana and Wilno-Troki the short results agree exactly with verified
Table 11 on each area's population. The fit uses six groups from pages 334
and 358. Polish, Belarusian, Russian and Lithuanian are separate. The
combined Jewish-language count constrains Yiddish and Hebrew together.
The balance includes all remaining languages and unreported responses.

District boundaries differ slightly between the census returns and the
harmonised base. Scale the Lithuanian total by the district population
ratio and allocate the rest of the base residual in the existing proportions.
Balance grouped town shares to the harmonised town population, then fit
area religion, area grouped language and district detailed language margins
simultaneously. The original Table 12 transcription remains unaltered.

| District | Published town Lithuanian | Earlier town baseline | Revised town baseline | Revised rural baseline |
|---|---:|---:|---:|---:|
| Oszmiański | 6 | 19.6 | 5.9 | 1,550.0 |
| Wileńsko-Trocki | 7 | 103.4 | 7.0 | 16,959.1 |

These are language counts summed from the rounded settlement export.
Identity estimates also depend on assumed reallocation parameters.
The national best Lithuanian identity estimate declined by 883 to 102,864
compared with the city-only correction. Rural shares remain uniform within
each district. No evidence here assigns an individual village a language.

The [grouped-language benchmark](../../outputs/validation/short_results_errors.csv)
collapses the detailed returns of 47 districts to the same six groups.
It compares predictions of the hidden language splits against their original
town counts. Mean error in percentage points (half the sum of absolute
share differences) was 0.329 using the constrained fit and 0.488 using
district proportions within each group. The fit improved 31 of 47 districts.
This is an easier task than withholding all town language margins. It
does not measure identity, village location or transcription accuracy.

## Table 12 reconstruction

[Reconstructed counts](table12_reconstruction.csv) · [Proposed changes](table12_changes.csv) · [Identity sensitivity](table12_sensitivity.csv) · [Page OCR](../../data/interim/census1931/Woj_wileńskie/s021R.json)

In the offline atlas, open **District estimates**, select 1931 model scenarios and search for Oszmiański. Expand **Wilno · Table 12 reconstruction**. The first table shows language counts in census geography. The second compares the central identity estimate with a refit on 1934 boundaries. All eight districts in the regional volume have this panel. The separate city volume remains outside this reconstruction.

The [script](../../scripts/wilno_table12.py) reads all-sex rows from the OCR page directly. The earlier block parser attached Dzisna's town and rural lines to Brasław and treated the Wilno-Troki town line as a sex breakdown. Explicit zero-based row indices and vertical coordinates identify each source line. Brasław and Postawy have a rural population only. Six other districts each have three rows. The 20 rows overlap, so sum only district totals for a regional figure.

Thirteen proposed cell changes reconcile every row to its population and every urban and rural pair to its district total. Printed dashes are zero. The one blank Czech town cell for Wilno-Troki is derived by subtraction. Each population agrees with the extracted Table 11 population, including the unverified Mołodeczno transcription. We also compare Polish, Belarusian, Russian, Lithuanian where listed and combined Yiddish and Hebrew against the abridged returns. Six district totals reproduce all the harmonised language categories directly. Oszmiana and Wilno-Troki reproduce them jointly because the harmonisation moves population between the two.

**Oszmiana.** The detailed OCR reads 80 Hebrew speakers in towns. The grouped count on page 334 gives 4,175 minus 3,369 Yiddish speakers, leaving 806. Adding the rural 471 gives 1,277, consistent with the district population balance and the proportional adjustment in the harmonised base. The OCR sex lines give 375 and 423, totalling only 798. Those sex counts remain unresolved.

**Wilno-Troki.** The OCR town and rural Lithuanian counts of 7 and 16,927 sum to the detailed total of 16,934. The abridged rural return gives 16,928. The trial keeps the detailed figure and records the difference in `lit_delta` (detailed minus abridged). The main model keeps the abridged figure.

These are arithmetic proposals pending inspection of the scans. Related publications can share underlying returns. Sex-specific lines and the original source files are unchanged.

### Effect on identity estimates

The trial keeps the current district language totals for the eight separately reported languages and the combined residual. It partitions the residual according to the reconstructed district categories. It applies the reconstructed urban fractions by language, balances them to existing area populations, fits religion and language margins with the existing seeds and reuses the central identity parameters. Values in the sensitivity file precede rounding.

The largest changes are approximately 235 fewer people assigned Lithuanian in Dziśnieński and 210 fewer in Brasławski. Both previously relied on a regional split of the residual. In Oszmiański the largest absolute group change is below one person because the grouped short return already constrains the fit. Across the eight districts the trial reduces the Lithuanian estimate by about 470. This measures sensitivity to the source choice. It does not establish a new national estimate.

Run `python scripts/wilno_table12.py` to recreate these files. The full rebuild includes the comparison in the atlas and GeoPackage.
