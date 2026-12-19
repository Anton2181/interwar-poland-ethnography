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

We compare the 1931 central estimate and [identity allocation trial](../../docs/TOWN_CALIBRATION.md#identity-allocation-trial) with 1939 shares. The candidate pairs use unique normalised names in the same district, matching town or rural classification and modern reference positions within 2 km. Where both records have Wikidata identifiers they must agree. We use only unflagged community rows inside the author's region. A shared modern reference cannot prove unchanged historical boundaries. The 142 pairs cover Brzozowski, Gorlicki, Podhajecki, Sokalski and Stryjski. Only five are towns.

The stricter sample drops marked rows, limits distance to 1 km and requires the 1939 population to be between 80% and 125% of the modelled 1931 population. The exact subset also requires location quality `exact` in the 1921 geocoder. Both subsets contain only rural communities. These filters change sample composition and do not establish population continuity.

| Sample | Communities | Jewish | Polish | Ukrainian |
|---|---:|---:|---:|---:|
| All | 142 | 1.84 → 1.83 | 16.28 → 16.09 | 9.52 → 9.44 |
| Stricter | 88 | 0.91 → 0.91 | 12.08 → 12.25 | 6.93 → 7.06 |
| Stricter with exact location match | 65 | 0.89 → 0.90 | 10.96 → 10.92 | 6.86 → 6.94 |

Each entry shows the original and trial mean absolute difference in percentage points. Each community has equal weight. Polish includes the author's Polish colonists and Ukrainian includes Polish-speaking Ukrainians. Latynnyky remain separate in this table. The CSV also tests adding them to each group separately. These alternatives cannot be summed. Including them in the Polish comparison changes the all-community gap to 8.194 → 8.208 points, a larger effect from category definitions than from the allocation method.

The differences span eight years, changes in population and the author's classification choices. The modern gazetteer also contributes to both sides of the geographic comparison. This evidence does not justify replacing the central scenario.

## Six scenarios across Galicia

[Community pairs](scenario_pairs.csv) · [All scenarios and samples](scenario_comparison.csv) · [Comparison script](../../scripts/galicia_scenarios.py)

![Polish and Ukrainian share differences in the central and minority-maximum scenarios](scenario_gaps.png)

This extension uses the same source and CC BY-NC 4.0 terms as the identity trial comparison. It includes 1,399 candidate pairs in 54 districts, of which 46 are towns. The matching criteria above apply, with town status taken from the historical gazetteer section and type. We require a positive 1921 population and a town or rural municipality entry. The stricter sample has 932 records, including 680 with exact location matches. Modern identifiers and names can be shared across historical sources and do not guarantee identical boundaries.

For each named group the lower share excludes Latynnyky. The upper share includes them for Polish or Ukrainian only, evaluated separately. A model share inside this interval has zero outside gap. Otherwise the gap is its distance to the nearer endpoint. For example, a 40% model estimate against a 1939 interval of 20–32% has a positive gap of eight percentage points. The two upper endpoints cannot be used together as a population breakdown. The Jewish comparison uses a single share.

| Scenario | Polish mean absolute outside gap | Ukrainian | Jewish |
|---|---:|---:|---:|
| Census baseline | 14.50 | 13.63 | 2.02 |
| Polish maximum | 15.86 | 15.23 | 2.21 |
| Central | 9.08 | 9.54 | 1.10 |
| Minority maximum | 5.56 | 6.01 | 1.08 |
| Low Ukrainian split | 9.08 | 9.54 | 1.10 |
| High Ukrainian split | 9.08 | 9.54 | 1.10 |

All units are percentage points with equal weight per matched community. The CSV also reports the absolute gap at each endpoint, mean signed outside gap, mean of district averages and a mean weighted by 1939 population. The central scenario's signed gaps are +8.50 for Polish and −9.00 for Ukrainian. On the stricter sample its mean absolute gaps are 8.61 and 9.09, versus 5.27 and 5.76 for minority maximum. These comparisons describe agreement with one later account. They cannot determine which scenario best represents 1931.

Run `python scripts/galicia_scenarios.py` after updating the source crosswalk or the settlement model. All derived files stay in this noncommercial research directory.

## Coverage and estate sensitivity

[Community audit](coverage.csv) · [Coverage by district](coverage_summary.csv) · [Additional pairs](estate_pairs.csv) · [Scenario results](estate_comparison.csv) · [Script](../../scripts/galicia_coverage.py)

![Galicia comparison including village and estate pairs](expanded_gaps.png)

The original 1,399 pairs cover 2,119,545 people, or 36.39% of the population in the 3,754 community rows. Each unmatched row has one reason, the first failed check. Several checks can fail at once. The Ukrainian share in the 1939 source is 66.56% among matched communities and 62.98% among unmatched ones. The corresponding Polish shares are 14.48% and 17.26%. These population-weighted figures count Latynnyky separately.

Of 978 cases with multiple mapped records sharing a name, 769 qualify for a separate aggregation across 44 districts. Each has one village municipality and one estate. Both must agree with the normalised municipal index name, lie within 2 km of the reference location and have no conflicting Wikidata identifier. Their summed 1921 population must match a unique rural index entry for that district, province and name. For example, Hroszówka's village and estate entries contain 446 and 10 people. The index lists 456 on its later boundaries. This improves comparability without proving the 1939 community kept those boundaries.

In `estate_pairs.csv`, `pop21` is the combined count and `pop21_estate` is the estate component. The script sums the two model records before calculating shares. The original sample and added pairs are disjoint. The expanded 2,168 communities cover 3,230,715 people, or 55.47% of the community population. All 769 additions are rural. The matched town sample still omits major cities including Lwów.

| Sample | Central Polish gap | Central Ukrainian gap | Central Jewish gap |
|---|---:|---:|---:|
| Original pairs | 9.08 | 9.54 | 1.10 |
| Village and estate pairs | 10.04 | 10.93 | 1.20 |
| Expanded | 9.42 | 10.03 | 1.13 |

Values are mean absolute outside gaps in percentage points as defined above. The wider sample shows slightly larger differences. Minority maximum still has smaller mean gaps for Polish (5.71) and Ukrainian (6.28). Results describe the matched communities only. Run `python scripts/galicia_coverage.py` after the six-scenario comparison. These derived outputs retain the same CC BY-NC 4.0 terms.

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

## Which rural communities do the settlement comparisons miss?

The [rural index comparison](rural_index.csv) links communities without requiring a modern point. It uses unique normalized names in the same district, rural status in both sources, positive populations, unfootnoted index entries in part 3 and unambiguous, unflagged community rows within the author's region. The [summary](rural_index_summary.csv) splits the links by inclusion in the single-record or village and estate comparisons. “Index only” means absent from both comparison samples. Some of these places have mapped records.

For example, Kamionka Wołoska has 9,379 residents in 1921 and 10,549 in 1931 on index page 51. Kubijovyč reports 11,330 in 1939 on page 64. The numerical link leaves the location of the historic municipality unresolved. Population change may reflect administrative changes or different source methods. The two intervals span different numbers of years.

[District differences](rural_selection.csv) subtract the compared communities' mean from the index-only mean within each district. Each community has equal weight within its sample and each district with both samples has equal weight below. Shares use the author's 1939 groups, combining Polish colonists with Poles and Polish-speaking Ukrainians with Ukrainians. Latynnyky remain separate. The second row excludes all marked 1939 entries.

| Rural sample | Districts | Index only | Compared | Polish gap (pp) | Ukrainian gap (pp) | Latynnyky gap (pp) | 1931–39 population change gap (pp) |
|---|---:|---:|---:|---:|---:|---:|---:|
| All rural links in paired districts | 53 | 1,145 | 2,021 | +2.66 | -4.68 | -0.22 | +0.11 |
| Unmarked rural links in paired districts | 52 | 817 | 1,469 | +3.97 | -5.97 | -0.31 | +0.09 |

The index-only group has a lower mean Ukrainian share and a higher mean Polish share in both comparisons. This limits how far results for mapped pairs can be generalized. These links cannot establish common boundaries, estimate individual locations or validate 1931 identities. The comparison remains separate from the model under the same CC BY-NC 4.0 terms.

## Does population weighting change the comparison?

[Scenario results](rural_weights.csv) use the same paired rural communities under three weighting rules. The starting weight is the 1931 municipal index population. For district weighting we multiply it by the district's total linked index population divided by the population of its compared communities. The third rule applies the same formula separately within each district for communities of up to 500, 501–1,000, 1,001–2,000 and over 2,000 residents. [Population totals](rural_cells.csv) retain groups without any pairs. Those groups get no weight. The target covers only the rural index links above.

The table reports mean absolute gaps outside the 1939 classification range in percentage points. For the Jewish comparison the range has one endpoint. Signed gaps in the CSV subtract the closest endpoint from the 1931 model share. Effective sample size is the squared sum of weights divided by the sum of squared weights. It describes weight concentration and does not account for spatial dependence.

| Weight | Population represented | Central Polish | Minority maximum Polish | Central Ukrainian | Minority maximum Ukrainian |
|---|---:|---:|---:|---:|---:|
| Paired population | 2,431,399 | 9.25 | 5.68 | 9.89 | 6.28 |
| District population | 3,659,588 | 8.93 | 5.42 | 9.61 | 6.06 |
| District and size | 3,655,024 | 8.97 | 5.42 | 9.67 | 6.08 |

The minority maximum scenario stays closer to the later Polish and Ukrainian shares under all three rules. Reweighting assumes that paired communities represent the others within each group. It cannot remove differences in ethnic composition within groups, correct historical boundary changes or establish the true 1931 shares.
