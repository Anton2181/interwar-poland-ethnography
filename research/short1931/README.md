# Towns and countryside in 1931

[Map](polish_language.png) · [District links and review queue](districts.csv) · [Source rows](strata.csv)

Across the initial 138 matched districts previously using pooled fits, the median absolute
town–country difference in the share reporting Polish as their mother tongue
was 20.60 percentage points. The direction varies. Towns exceeded the
countryside by 42.43 points in Sokalski and fell 52.66 points below it in
Pińczowski. These differences measure language use as reported to the census.
They cannot directly establish national identity.

## Evidence and limits

The 536 numerical rows come from the [politest transcription](https://github.com/Anton2181/politest/blob/6ad6481efbe2b80abb8e52b98fb2febf53087cd1/plsim/data/census1931_strata.csv)
of GUS abridged 1931 census returns, MBC edition 14481. Page references
use PDF numbering. The read field distinguishes machine reading, visual
reading and residual calculation. Bóbrka is derived by subtraction.
Kopyczyńce town includes a reconstructed Roman Catholic count.
Empty columns indicate unavailable detail. Religion runs from rc to ro,
language from pl to unk. Group definitions vary by page, particularly yi
which may include Hebrew. The map uses only pl and total population.

Run `python scripts/short_national.py` after the district model audit.
First separate city pages (C) that match independent city districts
exactly on population, Polish mother tongue and Roman Catholic population.
The suffix @ followed by the page identifies such a city. For example,
page 221 is Sosnowiec. Pages 181, 183 and 185 remain with Będziński.
The remaining city pages join town rows (T), keeping countryside (R)
apart. Apply the same three checks to each resulting group.

The 260 groups include 217 pairs, 19 independent cities, seven rural-only
districts and 17 awaiting reconciliation. Wilno city matches independently.
The surrounding district still requires the [page-specific analysis](../wilno/README.md).
Grey on the comparison map includes all units without a matched pair.

The [scope audit](pooled.csv) covers a different set of units.
The model uses detailed sources where available, including some of those
17 unmatched groups. Of 27 districts using one fit, 20 are cities including
Warsaw and seven are rural only. Seven other districts have provisional fits. The delta columns show
the source count minus the harmonised base count. Blank means no matching
source row. The [manual review links](review_links.csv) identify
records to inspect. The five partial fits below have separate field checks.
Jędrzejowski and Miechowski show equal and opposite differences in
all three counts. Płocki lacks the city page and falls 32,998 people short.

All 46 paired districts also found in the model's detailed district
tables agree on the urban Polish count. This checks alignment within
the same census.

## Use in v2

145 districts now use these returns in place of a pooled district fit.
Bóbrka is excluded from that group because its returns were derived by subtraction.
Detailed district tables and the existing Table 11 fits take priority.
For each religion and language the model uses the reported town fraction
only when all component rows are present and sum to the district count.
Combined Yiddish and Hebrew returns use a common town fraction. Categories
without matching figures divide the remaining town population in proportion
to district totals. Each area is then fitted separately using the regional
Table 10 seed where available and the default seed elsewhere.

[Validation](validation.csv) applies the rule to 46 districts with detailed
tables. Mean urban total variation in percentage points falls from 13.65
to 0.46 for language and from 13.76 to 0.34 for religion relative to
district proportions. This checks marginal reconstruction only. The
identity allocation and the unobserved joint distribution remain uncertain.

## Partial returns

Five further county groups match the population exactly. The model accepts
only the fields below after checking every area count is present and
the sum equals the corresponding district total. The original source
discrepancies remain open. The strict comparison map excludes these cases.

| District | Fields used besides population | Conflict excluded |
|---|---|---|
| Kopyczyniecki | Greek Catholic, Jewish religion, Polish, Ukrainian, Ruthenian, combined Yiddish and Hebrew | Roman Catholic count 4 above base, town cells smudged |
| Kowelski | Jewish religion, Polish, Ukrainian, combined Yiddish and Hebrew | Roman Catholic count 30 below base |
| Nieszawski | Roman Catholic, Jewish religion, German, combined Yiddish and Hebrew | Polish count 6 below base |
| Puławski | Polish, combined Yiddish and Hebrew | Roman Catholic count 3,355 below base and Jewish religion count 3,355 above |
| Skierniewicki | Polish | Roman Catholic count 20 below base, incomplete other fields |

Language categories without a balanced count share the residual in
district proportions. The first three districts use the same rule for
religion. The other two fit the district religion margin across both
areas together. Their shared default starting table means that splitting
the areas leaves the combined district estimates unchanged. The separate
fits are available in [area estimates](../../outputs/validation/area_estimates.csv).

The [validation table](partial_validation.csv) applies each pattern to
46 districts with detailed returns. With a common default seed, mean
urban language total variation ranges from 1.31 to 7.88 percentage
points, against 13.65 using district shares. Religion errors range from
0.44 to 11.01 against 13.76. Skierniewicki's single language field has
the largest average error in both tests. This simulation measures the
cost of missing categories. It cannot verify the five original pages.

## Provisional splits

The [seven-district audit](provisional_audit.csv) compares fitted urban
populations with the towns listed in the GUS municipal index. Each estimate
is marked `provisional` in the GIS and [area table](../../outputs/validation/area_estimates.csv).
Filter those rows out to retain only the 227 earlier pairs. The original
transcription and the strict three-count match remain unchanged.

For six districts the model takes the urban fraction of the abridged
population and applies it to the harmonised population. It fits two small
tables with rows for towns and countryside. Religion columns are Roman
Catholic, Jewish and remainder. Language columns are Polish, Yiddish and
Hebrew combined, and remainder. Iterative proportional fitting preserves
the source odds ratios and harmonised district totals. Each detailed
category in a group gets its group's town fraction. This assumes similar
urban shares across the changed territory. It cannot locate a boundary
transfer within either stratum.

- Jędrzejowski and Miechowski balance as a pair. The Lublin districts
  Bialski and Radzyński do not. Each retains its own harmonised margins.
- Bóbrecki is reconstructed by subtraction in the source. Its reported
  town counts for Polish, Ukrainian, Ruthenian and combined Yiddish and
  Hebrew sum to 13,062, exceeding 12,978 inhabitants. The broad language
  fit excludes the two conflicting East Slavic fields. The Polish town
  share changes from 52.47% to 53.21%. No exact town return is claimed.
- Nowotarski has the largest discrepancy. The short results report 26,616
  town residents. The model estimates 26,615. The index lists 30,892
  across Nowy Targ, Czarny Dunajec and Zakopane. The latter two have
  village annotations in the index. The difference in classification or
  transcription needs inspection before local use.

Płocki uses a different calculation because the city page is missing.
Subtracting the countryside population of 90,574 from the harmonised
128,144 gives 37,570 town residents. Subtract the 4,572 already listed
on page 66 to obtain 32,998 for the missing city. The municipal index
reports 32,777 for Płock and 4,553 for Wyszogród. The combined difference
is 240 people. Religion and language groups use the same rural subtraction.
The model does not treat the inferred city count as an observed row.

In the other six districts besides Nowotarski, the model and municipal
index town totals differ by at most 240 people. Both sources draw on the
same census. This comparison checks consistency and does not establish
independent accuracy. Run `python scripts/check_provisional.py` after
rebuilding the district model to regenerate the audit.

### Nowotarski and the municipal index

Part 3 of the provisional municipal index independently totals three urban
rows on page 29 in its district table on page 7. Both give 30,892 town
residents. The 100 rural rows add to 100,202, giving 131,094 overall.
The short results on page 651 give 26,616 urban and 102,878 rural,
or 129,494 overall. The urban decline of 4,276 is partly offset by a
rural increase of 2,676. The harmonised base differs from the short
results by another five people, producing a fitted town total of 26,615.

[All eight combinations](nowotarski.csv) of Nowy Targ, Czarny Dunajec and
Zakopane fail to reproduce the short return. Removing Czarny Dunajec
comes closest at 28,109. A change of category for whole municipalities
alone cannot explain the difference. The village annotations do not
establish which residents the later table counted as urban. Retain the
provisional flag pending a more detailed census table.
