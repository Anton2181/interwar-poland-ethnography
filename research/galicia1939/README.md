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
| All | 141 | 1.86 → 1.84 | 15.97 → 15.77 | 9.86 → 9.78 |
| Stricter | 87 | 0.90 → 0.88 | 12.02 → 12.18 | 6.91 → 7.03 |
| Stricter with exact location match | 65 | 0.85 → 0.85 | 10.85 → 10.81 | 6.70 → 6.77 |

Each entry shows the original and trial mean absolute difference in percentage points. Each community has equal weight. Polish includes the author's Polish colonists and Ukrainian includes Polish-speaking Ukrainians. Latynnyky remain separate in this table. The CSV also tests adding them to each group separately. These alternatives cannot be summed. Including them in the Polish comparison changes the all-community gap to 8.671 → 8.675 points, a larger effect from category definitions than from the allocation method.

The differences span eight years, changes in population and the author's classification choices. The modern gazetteer also contributes to both sides of the geographic comparison. This evidence does not justify replacing the central scenario.

## Six scenarios across Galicia

[Community pairs](scenario_pairs.csv) · [All scenarios and samples](scenario_comparison.csv) · [Comparison script](../../scripts/galicia_scenarios.py)

![Polish and Ukrainian share differences in the central and minority-maximum scenarios](scenario_gaps.png)

This extension uses the same source and CC BY-NC 4.0 terms as the identity trial comparison. It includes 1,376 candidate pairs in 54 districts, of which 45 are towns. The matching criteria above apply, with town status taken from the historical gazetteer section and type. We require a positive 1921 population and a town or rural municipality entry. The stricter sample has 913 records, including 680 with exact location matches. Modern identifiers and names can be shared across historical sources and do not guarantee identical boundaries.

For each named group the lower share excludes Latynnyky. The upper share includes them for Polish or Ukrainian only, evaluated separately. A model share inside this interval has zero outside gap. Otherwise the gap is its distance to the nearer endpoint. For example, a 40% model estimate against a 1939 interval of 20–32% has a positive gap of eight percentage points. The two upper endpoints cannot be used together as a population breakdown. The Jewish comparison uses a single share.

| Scenario | Polish mean absolute outside gap | Ukrainian | Jewish |
|---|---:|---:|---:|
| Census baseline | 14.44 | 13.60 | 2.03 |
| Polish maximum | 15.81 | 15.21 | 2.23 |
| Central | 9.05 | 9.53 | 1.09 |
| Minority maximum | 5.56 | 6.03 | 1.08 |
| Low Ukrainian split | 9.05 | 9.53 | 1.09 |
| High Ukrainian split | 9.05 | 9.53 | 1.09 |

All units are percentage points with equal weight per matched community. The CSV also reports the absolute gap at each endpoint, mean signed outside gap, mean of district averages and a mean weighted by 1939 population. The central scenario's signed gaps are +8.46 for Polish and −8.98 for Ukrainian. On the stricter sample its mean absolute gaps are 8.50 and 9.03, versus 5.23 and 5.76 for minority maximum. These comparisons describe agreement with one later account. They cannot determine which scenario best represents 1931.

Run `python scripts/galicia_scenarios.py` after updating the source crosswalk or the settlement model. All derived files stay in this noncommercial research directory.

## Coverage and estate sensitivity

[Community audit](coverage.csv) · [Coverage by district](coverage_summary.csv) · [Additional pairs](estate_pairs.csv) · [Scenario results](estate_comparison.csv) · [Script](../../scripts/galicia_coverage.py)

![Galicia comparison including village and estate pairs](expanded_gaps.png)

The original 1,376 pairs cover 2,097,205 people, or 36.01% of the population in the 3,754 community rows. Each unmatched row has one reason, the first failed check. Several checks can fail at once. The matched communities have a higher Ukrainian share in the 1939 source than the unmatched ones (66.57% versus 63.00%) and a lower Polish share (14.53% versus 17.22%). These population-weighted figures count Latynnyky separately.

Of 933 cases with multiple mapped records sharing a name, 721 qualify for a separate aggregation across 44 districts. Each has one village municipality and one estate. Both must agree with the normalised municipal index name, lie within 2 km of the reference location and have no conflicting Wikidata identifier. Their summed 1921 population must match a unique rural index entry for that district, province and name. For example, Hroszówka's village and estate entries contain 446 and 10 people. The index lists 456 on its later boundaries. This improves comparability without proving the 1939 community kept those boundaries.

In `estate_pairs.csv`, `pop21` is the combined count and `pop21_estate` is the estate component. The script sums the two model records before calculating shares. The original sample and added pairs are disjoint. The expanded 2,097 communities cover 3,154,395 people, or 54.16% of the community population. All 721 additions are rural. The 45-town sample still omits major cities including Lwów.

| Sample | Central Polish gap | Central Ukrainian gap | Central Jewish gap |
|---|---:|---:|---:|
| Original pairs | 9.05 | 9.53 | 1.09 |
| Village and estate pairs | 10.14 | 10.94 | 1.14 |
| Expanded | 9.42 | 10.02 | 1.11 |

Values are mean absolute outside gaps in percentage points as defined above. The wider sample shows slightly larger differences. Minority maximum still has smaller mean gaps for Polish (5.72) and Ukrainian (6.28). Results describe the matched communities only. Run `python scripts/galicia_coverage.py` after the six-scenario comparison. These derived outputs retain the same CC BY-NC 4.0 terms.

## Whole-town comparisons including Lwów

[Town lists and scenario shares](town_sets.csv) · [Differences by sample](town_comparison.csv) · [Script](../../scripts/galicia_towns.py)

This separate comparison aggregates all towns in each district before comparing the 1931 urban model with the 1939 community estimates. It overlaps the settlement samples above. Do not add these residents to the matched settlement counts. The same CC BY-NC 4.0 terms apply.

For each district we compare the complete list of towns in the author's main section with the 1931 municipal index, part 3. We require matching normalised town names, no directly flagged community rows, complete unfootnoted index populations and an index sum within 2% of the urban model population. Four districts use reviewed spelling or label variants for Chodorów, Borysław, Sasów and Mikałajów. Borysław carries the suffix “wieś” in the index town section. The exact-name sample excludes all four. The lists must agree before using any town from a district.

Of 101 towns, 58 in 27 districts pass, covering 916,990 residents in the later source. Different lists exclude 31 towns and the population check excludes 12. A complete name match cannot verify unchanged town boundaries. Each district contributes one observation. The comparison uses 1939 population weights within each town set and the model's total urban counts for 1931. It cannot distinguish individual towns in multi-town districts.

### Lwów

The capital of the province forms its own city district. The harmonised 1931 population and abridged census page 693 agree at 312,231. The municipal index lists 316,177. The 1939 community on page 47 is marked estimated and has 320,300 residents. The 1931 model uses the full city district, including areas outside the 1921 city point. The index checks scale only.

| Share | 1931 central model | 1939 author estimate |
|---|---:|---:|
| Polish | 53.10% | 50.95% |
| Ukrainian including Polish-speaking Ukrainians | 13.83% | 15.95% |
| Jewish | 32.17% | 31.91% |

The author records no Latynnyky in this city row. The three categories shown omit other groups.

### Sensitivity to town selection

The central Ukrainian share lies below the author's range in all 27 districts. The Polish share exceeds the upper endpoint in 26. The table gives mean absolute gaps from the classification range in percentage points, with equal weight per district.

| Sample | Districts | Towns | Polish | Ukrainian | Jewish |
|---|---:|---:|---:|---:|---:|
| All eligible sets | 27 | 58 | 3.77 | 3.98 | 0.33 |
| Excluding Lwów | 26 | 57 | 3.84 | 4.05 | 0.33 |
| Exact names | 23 | 47 | 3.88 | 4.05 | 0.35 |
| Exact names excluding Lwów | 22 | 46 | 3.96 | 4.13 | 0.36 |

The pattern persists after both exclusions. Differences in classification and the eight-year interval prevent interpreting these gaps as measured 1931 errors. Run `python scripts/galicia_towns.py` after updating the community crosswalk, municipal index or area model.

### Which assumptions change the town estimates?

Across the 27 eligible districts, moving from `best` to `minority_max` raises the mean urban Ukrainian share by **3.23 percentage points**. The rule for Polish-speaking Greek Catholics accounts for **3.09 points** of that increase. The model assigns 50% of this fitted group to Ukrainian identity in the central scenario and 90% in the upper scenario. Each district receives equal weight.

For example, the model puts about 15,846 of Lwów’s 312,231 residents in this language and religion combination. Changing its weight alone adds 100 × 15,846 × 0.40 / 312,231 = **2.03 percentage points** to the city’s Ukrainian share. All changing rules together add 2.16 points.

[Cell contributions](town_drivers.csv) list every nonempty fitted cell whose Ukrainian weight changes. Multiply the fitted count by the weight difference and divide by urban population to recover the change as a fraction. The script multiplies by 100 and verifies the sum against both published scenarios in each district. The 1939 source determines which town sets enter the comparison. It supplies no model weights. These results identify a sensitive assumption, and the historical comparison alone cannot establish the correct weight for 1931.

Run `python scripts/galicia_drivers.py` after rebuilding the town sets.
