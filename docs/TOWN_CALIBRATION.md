# How well do settlement estimates reproduce the published town shares?

[Difference map](../outputs/maps/town_calibration.png) · [District comparison](../outputs/validation/town_calibration.csv) · [Experimental point counts](../outputs/validation/town_sensitivity.csv)

The largest discrepancy is in Mielecki. The literal scenario assigns
85.51% of the population of Mielec and Radomyśl Wielki to Polish mother
tongue. The abridged return on page 643 gives 5,142 of 9,413 residents,
or 54.63%. The two index towns sum to 9,457. Even a close population
match can coexist with a large difference in language composition.

## Sample

115 towns in 51 districts meet the comparison criteria. A town must
have a unique match in the municipal index by province, district key,
normalized name and 1921 population. The index must give a positive
1931 count with no exclusion mark. For each district, the sum of these
1931 town counts must be within 2% of the urban population in the paired
[short return](../research/short1931/districts.csv). This screens for
comparable populations but cannot prove identical boundaries.

The average absolute difference in Polish share is 4.74 percentage
points, with a median of 3.08. Each district receives equal weight.
The four qualifying Volhynian districts are Horochowski (+2.16),
Krzemieniecki (+5.27), Lubomelski (+2.14) and Rówieński (+2.59).
The positive signs mean the published share exceeds the mapped estimate.
Łucki and Dubieński lack a qualifying comparison.

## Experiment

Keep each mapped population and the district sum for each language
group fixed. Set the combined Polish share of matched towns to the
published share. Balance the remaining groups between matched towns
and all other points using iterative proportional fitting, then balance
settlements within each set. A seed of one millionth of a person per
cell allows an originally empty cell to receive mass. This changes
the allocation among locations without imputing the missing population.
The point table uses the atlas record number for this build only.

15 districts also have [detailed urban language counts](../outputs/validation/urban_languages.csv).
The new constraint uses only the Polish share. The following comparisons
use other categories, with mean absolute differences in percentage points.

| Mother tongue | Original | Trial | Districts with lower error |
|---|---:|---:|---:|
| German | 1.18 | 0.10 | 13 of 15 |
| Ukrainian and Ruthenian | 0.74 | 0.54 | 9 of 15 |
| Yiddish and Hebrew | 2.25 | 2.61 | 9 of 15 |

In Kobryński, Yiddish and Hebrew together account for 56.04% in the
detailed return. The original prediction is 27.96% and the trial gives
23.40%. The model assigns 14,275 people to Kobryń against 10,006 urban
residents in the return. Fixing the share alone leaves this population
difference intact.

These are internal consistency checks. The upstream district model
already uses census tables, and the sample is geographically selective.
The results cannot independently verify nationality or quantify census
bias. The atlas retains its original scenarios. The trial is separate
because performance varies by group and district.

Run `python scripts/town_calibration.py` after urban validation, followed
by `python scripts/map_town_calibration.py`. Both run in the full rebuild.

## Town population trial

Run `python scripts/town_population.py` after town_calibration.py. The trial keeps each mapped district's baseline language totals fixed. It distributes the published urban population among matched towns in proportion to their 1931 index populations and scales the remaining records proportionately. It fits the published urban Polish count. In 24 of 51 districts it also uses the urban fraction of people reporting Jewish religion in Table 11 to estimate the urban fraction of Yiddish and Hebrew speakers, subject to available totals. These populations overlap imperfectly. The remaining 27 districts use only population and Polish counts as urban constraints. Iterative proportional fitting allocates the remaining counts between urban and other records and then within each set.

The 15 districts with comparison returns all have the proxy. Mean absolute errors in urban shares, in percentage points, are below.

| Languages | Original | Polish share only | Population and Polish | With religious proxy |
|---|---:|---:|---:|---:|
| Yiddish and Hebrew | 2.251 | 2.606 | 2.482 | 0.197 |
| German | 1.177 | 0.098 | 0.095 | 0.091 |
| Ukrainian and Ruthenian | 0.740 | 0.542 | 0.517 | 0.146 |

In Kobryń the original mapped urban population was 14,275 against 10,006 published. Correcting population and Polish gave 24.90% Yiddish and Hebrew. The proxy gave 55.93% against 56.04% published. The same sample informed the design, and the district fit already uses urban inputs. These are internal consistency checks. Individual town estimates remain unverified.

See `outputs/validation/town_population.csv` for comparisons and `town_population_points.csv` for allocations keyed by one-based record number. The separate atlas trial leaves all six scenarios unchanged.
