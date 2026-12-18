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

The average absolute difference in Polish share is 4.72 percentage
points, with a median of 2.99. Each district receives equal weight.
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
The improvement count compares absolute errors at the exported precision
of six decimal places. Ties at that precision do not count as improvements.

| Mother tongue | Original | Trial | Districts with lower error |
|---|---:|---:|---:|
| German | 1.13 | 0.10 | 11 of 15 |
| Ukrainian and Ruthenian | 0.74 | 0.54 | 9 of 15 |
| Yiddish and Hebrew | 2.25 | 2.61 | 7 of 15 |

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
| Yiddish and Hebrew | 2.251 | 2.605 | 2.482 | 0.197 |
| German | 1.135 | 0.098 | 0.096 | 0.092 |
| Ukrainian and Ruthenian | 0.740 | 0.542 | 0.517 | 0.146 |

In Kobryń the original mapped urban population was 14,275 against 10,006 published. Correcting population and Polish gave 24.90% Yiddish and Hebrew. The proxy gave 55.93% against 56.04% published. The same sample informed the design, and the district fit already uses urban inputs. These are internal consistency checks. Individual town estimates remain unverified.

See `outputs/validation/town_population.csv` for comparisons and `town_population_points.csv` for allocations keyed by one-based record number. The separate atlas trial leaves all six scenarios unchanged.

## Identity allocation trial

Select **Settlement points → 1931 · Identity allocation trial** to compare an alternative allocation with the central scenario. The Δ column shows trial minus original counts for the selected record or combined location. The [district audit](../outputs/validation/identity_trial.csv) and [record estimates](../outputs/validation/identity_trial_points.csv) cover 115 matched towns and 16,593 other records in the same 51 districts as the language trial. Join on the one-based atlas record number. Treating every unmatched record as rural may misclassify small towns or suburbs.

The [trial](../scripts/identity_trial.py) starts with the urban and rural central identity estimates. Iterative proportional fitting first adjusts this two-row table to the mapped population of each area and the mapped district totals of each group. It then fits each area's settlement rows to those group totals while preserving each record's original central population. A seed of one millionth of a person per cell allows adjustments to zero cells. The atlas rounds to tenths after fitting.

The gap equals half the sum of the absolute differences in group shares, expressed in percentage points. We average these gaps with equal weight per district. The target comes from the model itself. Smaller gaps demonstrate consistency with the area estimates and cannot establish local accuracy.

| Area | Mean original gap | Mean trial gap | Districts with smaller gap | Records with changed plurality |
|---|---:|---:|---:|---:|
| Matched towns | 4.46 | 1.28 | 48 of 51 | 5 |
| Remaining records | 0.70 | 0.30 | 39 of 51 | 99 |

Changes include ties at atlas precision. Shared markers can combine several records. In Kobryński, the largest original town gap, the urban gap falls from 24.24 to 5.03 points while the rural gap rises from 1.39 to 1.82. The mapped town population remains 12,342.8 against the district model's 10,006. Correcting this population would require a separate assumption. The six default scenarios remain unchanged.
