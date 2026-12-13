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

## Settlement identity trial compared with 1939

[Matched communities](identity_pairs.csv) · [Mean absolute share differences](identity_comparison.csv) · [Comparison script](../../scripts/galicia_trial.py)

**CC BY-NC 4.0.** These comparisons adapt kavryn’s transcription of Kubijovyč cited above. The historical estimates stay outside the main atlas, GIS and model inputs. Run `python scripts/galicia_trial.py` after regenerating the identity trial and community crosswalk. The model rebuild refreshes the two comparison CSVs in this research folder.

We compare the 1931 central estimate and [identity allocation trial](../../docs/TOWN_CALIBRATION.md#identity-allocation-trial) with 1939 shares. The candidate pairs use unique normalised names in the same district, matching town or rural classification and modern reference positions within 2 km. Where both records have Wikidata identifiers they must agree. We use only unflagged community rows inside the author's region. A shared modern reference cannot prove unchanged historical boundaries. The 141 pairs cover Brzozowski, Gorlicki, Podhajecki, Sokalski and Stryjski. Only five are towns.

The stricter sample drops marked rows, limits distance to 1 km and requires the 1939 population to be between 80% and 125% of the modelled 1931 population. The exact subset also requires location quality `exact` in the 1921 geocoder. Both subsets contain only rural communities. These filters change sample composition and do not establish population continuity.

| Sample | Communities | Jewish | Polish | Ukrainian |
|---|---:|---:|---:|---:|
| All | 141 | 1.86 → 1.84 | 16.02 → 15.82 | 9.91 → 9.83 |
| Stricter | 87 | 0.90 → 0.88 | 12.07 → 12.23 | 6.97 → 7.08 |
| Stricter with exact location match | 65 | 0.86 → 0.85 | 10.89 → 10.85 | 6.75 → 6.82 |

Each entry shows the original and trial mean absolute difference in percentage points. Each community has equal weight. Polish includes the author's Polish colonists and Ukrainian includes Polish-speaking Ukrainians. Latynnyky remain separate in this table. The CSV also tests adding them to each group separately. These alternatives cannot be summed. Including them in the Polish comparison changes the all-community gap to 8.71 → 8.72 points, a larger effect from category definitions than from the allocation method.

The differences span eight years, changes in population and the author's classification choices. The modern gazetteer also contributes to both sides of the geographic comparison. This evidence does not justify replacing the central scenario.

## Six scenarios across Galicia

[Community pairs](scenario_pairs.csv) · [All scenarios and samples](scenario_comparison.csv) · [Comparison script](../../scripts/galicia_scenarios.py)

![Polish and Ukrainian share differences in the central and minority-maximum scenarios](scenario_gaps.png)

This extension uses the same source and CC BY-NC 4.0 terms as the identity trial comparison. It includes 1,373 candidate pairs in 54 districts, of which 45 are towns. The matching criteria above apply, with town status taken from the historical gazetteer section and type. We require a positive 1921 population and a town or rural municipality entry. The stricter sample has 912 records, including 680 with exact location matches. Modern identifiers and names can be shared across historical sources and do not guarantee identical boundaries.

For each named group the lower share excludes Latynnyky. The upper share includes them for Polish or Ukrainian only, evaluated separately. A model share inside this interval has zero outside gap. Otherwise the gap is its distance to the nearer endpoint. For example, a 40% model estimate against a 1939 interval of 20–32% has a positive gap of eight percentage points. The two upper endpoints cannot be used together as a population breakdown. The Jewish comparison uses a single share.

| Scenario | Polish mean absolute outside gap | Ukrainian | Jewish |
|---|---:|---:|---:|
| Census baseline | 14.44 | 13.60 | 2.04 |
| Polish maximum | 15.81 | 15.22 | 2.24 |
| Central | 9.06 | 9.53 | 1.10 |
| Minority maximum | 5.56 | 6.04 | 1.08 |
| Low Ukrainian split | 9.06 | 9.53 | 1.10 |
| High Ukrainian split | 9.06 | 9.53 | 1.10 |

All units are percentage points with equal weight per matched community. The CSV also reports the absolute gap at each endpoint, mean signed outside gap, mean of district averages and a mean weighted by 1939 population. The central scenario's signed gaps are +8.46 for Polish and −8.99 for Ukrainian. On the stricter sample its mean absolute gaps are 8.51 and 9.03, versus 5.23 and 5.77 for minority maximum. These comparisons describe agreement with one later account. They cannot determine which scenario best represents 1931.

Run `python scripts/galicia_scenarios.py` after updating the source crosswalk or the settlement model. All derived files stay in this noncommercial research directory.

## Coverage and estate sensitivity

[Community audit](coverage.csv) · [Coverage by district](coverage_summary.csv) · [Additional pairs](estate_pairs.csv) · [Scenario results](estate_comparison.csv) · [Script](../../scripts/galicia_coverage.py)

![Galicia comparison including village and estate pairs](expanded_gaps.png)

The original 1,373 pairs cover 2,092,945 people, or 35.94% of the population in the 3,754 community rows. Each unmatched row has one reason, the first failed check. Several checks can fail at once. The matched communities have a higher Ukrainian share in the 1939 source than the unmatched ones (66.56% versus 63.01%) and a lower Polish share (14.55% versus 17.21%). These population-weighted figures count Latynnyky separately.

Of 933 cases with multiple mapped records sharing a name, 721 qualify for a separate aggregation across 44 districts. Each has one village municipality and one estate. Both must agree with the normalised municipal index name, lie within 2 km of the reference location and have no conflicting Wikidata identifier. Their summed 1921 population must match a unique rural index entry for that district, province and name. For example, Hroszówka's village and estate entries contain 446 and 10 people. The index lists 456 on its later boundaries. This improves comparability without proving the 1939 community kept those boundaries.

In `estate_pairs.csv`, `pop21` is the combined count and `pop21_estate` is the estate component. The script sums the two model records before calculating shares. The original sample and added pairs are disjoint. The expanded 2,094 communities cover 3,150,135 people, or 54.09% of the community population. All 721 additions are rural. The 45-town sample still omits major cities including Lwów.

| Sample | Central Polish gap | Central Ukrainian gap | Central Jewish gap |
|---|---:|---:|---:|
| Original pairs | 9.06 | 9.53 | 1.10 |
| Village and estate pairs | 10.14 | 10.94 | 1.13 |
| Expanded | 9.43 | 10.02 | 1.11 |

Values are mean absolute outside gaps in percentage points as defined above. The wider sample shows slightly larger differences. Minority maximum still has smaller mean gaps for Polish (5.72) and Ukrainian (6.29). Results describe the matched communities only. Run `python scripts/galicia_coverage.py` after the six-scenario comparison. These derived outputs retain the same CC BY-NC 4.0 terms.
