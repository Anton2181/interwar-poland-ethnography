# Reconstruction status • 13 December 2026

[Source register and Wilno coverage](SOURCE_REGISTER.md) · [Reference map](../outputs/maps/wilno_reference.png)

## Current outputs

[Settlement estimates](../outputs/maps/localities_1931_estimate.png) and
[district estimates](../outputs/maps/v2_group_shares_best.png) use model v2.
Compare the [literal census](../outputs/maps/v2_group_shares_literal.png)
and [scenario ranges](../outputs/maps/v2_uncertainty.png). Scenario ranges
measure sensitivity to assumptions. They do not quantify every source of error.

## Reading the interactive atlas

Open [the offline atlas](../outputs/maps/settlements.html) locally. Settlement points and District estimates share the Display control. Plurality compares every displayed category including grouped residual categories, regardless of earlier pie selections. A 41% / 35% / 24% split gives the first group the whole marker or polygon. Dark grey marks an exact tie at export precision. Select a location for the shares. Multiple groups shows pies with unchecked groups combined in grey. Symbol size can be equal or population-based.

Under **District estimates**, choose **1931 · Mother tongue** or **1931 · Religion** for [harmonised census counts](../data/processed/powiat_base_1931.csv) in all 261 populated districts. Single-group shares, plurality and pies use the full district population. Other languages includes tutejszy. Unallocated preserves gaps in the source categories, totalling 8,032 people in six districts for language and 22,327 in five for religion. These gaps can overlap. Boundary adjustments produce fractional counts, so the displayed rounded counts can differ slightly from the total.

The **1931 census area** selector switches from harmonised district totals to regional publications. Choose **Full district · regional tables**, **Towns only** or **Countryside only**. Colours and symbols refer to the selected population across the whole 1934 polygon. Grey indicates unavailable figures. Click a district for the ungrouped source counts and notes on provisional links or reconstructed figures.

| Regional source | District totals | Towns | Countryside |
|---|---:|---:|---:|
| [Table 11 · religion](REGIONAL_TABLE11.md) | 100 | 73 | 72 |
| [Table 12 · mother tongue](REGIONAL_TABLE12.md) | 78 | 67 | 67 |

The regional map combines the four Evangelical denominations. Other religions includes other non-Christian, undetermined and unstated responses. Other languages groups Czech, Lithuanian, local declarations, other and unstated responses. Counts use the publication's geography, which may differ from the later district outlines. Compare regional totals with regional subgroups to keep denominators consistent.

Under **1931 · Model scenarios**, the **Model population** selector offers full districts, towns and countryside. All six scenarios support separate estimates for 234 districts. The [scope audit](../research/short1931/pooled.csv) assigns 20 city districts entirely to towns and seven rural districts entirely to the countryside. Warsaw follows its capital-city designation. The other 26 have matching abridged returns. The town map therefore covers 254 districts and the countryside map covers 241. Grey indicates that the selected population is absent. Plurality mode compares the two leading groups in the district panel. In the central scenario the leading group differs between towns and countryside in 73 districts.

The [national area totals](../outputs/validation/area_national.csv) use one row per area and scenario. Summing before whole-person rounding gives 8,731,280 urban and 23,184,499 rural residents, or 31,915,779 in all. The coverage calculation sums district group figures rounded individually, producing a 16-person difference in the central scenario. Each scenario describes the same population.

In **District estimates → 1931 · Model scenarios → Plurality**, select **Compare pluralities across scenarios**. Purple highlights districts where the largest group changes among the five identity estimates. Teal indicates agreement. Grey means the selected population is absent. The map stays fixed when you change the selected scenario. The district table highlights the selection and reports the lead over the second-largest share in percentage points. The census baseline appears separately. The [plurality comparison](../outputs/validation/plurality_changes.csv) records tied groups together with a zero lead. It uses the atlas's whole-person district counts and the six-decimal area estimates.

| Population | Districts with a change | Districts compared |
|---|---:|---:|
| Full district | 33 | 261 |
| Towns | 40 | 254 |
| Countryside | 30 | 241 |

In 30 districts the full-district plurality stays the same while at least one of the separate populations changes leaders. In Bielski (Bielsk Podlaski), Polish leads district-wide throughout. In towns the lead shifts from Polish under Polish maximum to Jewish in the best estimate. In the countryside Belarusian leads by 0.84 percentage points under minority maximum. Scenario agreement measures sensitivity to the chosen assumptions. It cannot establish the historical accuracy of a plurality.

### Comparing settlement pluralities

On **Settlement points**, select **1931 · Model scenarios → Plurality → Compare pluralities across scenarios**. The map adds the counts at each coordinate before ranking groups. With city remainders included, the leader changes among the five estimates at <!--coverage:varying_points-->4,813<!--/--> positions, including <!--coverage:varying_shared-->1,788<!--/--> shared positions. At another <!--coverage:baseline_only-->67<!--/--> positions only the census baseline differs, shown in orange.

At <!--coverage:varying_combined_only-->181<!--/--> shared positions the combined leader changes even though the leader of every individual record stays the same. The relative sizes of the leads can shift enough to change their combined result. At <!--coverage:varying_hidden-->1,168<!--/--> positions the combined leader stays the same while at least one underlying record changes leaders. Use **Records at this point** to compare the underlying entries. The map always shows the combined result. Shared coordinates can reflect approximate geocoding, so a shared marker alone cannot establish that the records describe the same settlement.

The [settlement comparison](../outputs/validation/settlement_plurality.csv) gives the one-based first record, coordinates in EPSG:3035 and group codes for all six scenarios. Vertical bars separate tied leaders. `varying_records` counts individual records with changes among the five identity estimates. `different_leader_records` counts records whose leader differs from the combined point in at least one of the six scenarios.

### Checking records with different historical labels

The [shared location audit](../outputs/validation/shared_origins.csv) finds <!--coverage:district_labels-->3,530<!--/--> positions that combine different 1921 district labels and another <!--coverage:municipal_labels-->3,361<!--/--> with different named municipalities in the same district. In the best estimate, the leading group differs between these sets of records at <!--coverage:origin_best-->1,520<!--/--> positions. Across all six scenarios, <!--coverage:origin_any-->1,991<!--/--> positions show such a difference in at least one scenario. The atlas expands the comparison automatically when the selected scenario has different leaders.

The audit groups records by source volume and normalized district name first. Within a single district it checks municipality names only if every row has a usable label. Town headings and numbered sections such as `II. Gminy` do not identify individual municipalities. Records without 1921 counts are excluded. Each row gives the one-based atlas record numbers, the original population and the estimated leaders for just those records. The group totals describe only records at that coordinate. A discrepancy can arise from transcription, reused names, or approximate coordinates. The audit makes no geographic corrections.

### Separating villages that shared a marker

The [frozen relocation batch](../config/shared_relocations.csv) separates 164 provisional village locations representing 15,866 residents in 1921. Of these, 81 move to a different district. The [remaining leads](../outputs/coverage/shared_candidates.csv) are a search list. They include one-letter differences and failed distance checks. A row in that list never changes the map on its own.

The search starts with villages at positions flagged by the shared location audit. It excludes those flagged positions from the reference points used to locate other villages. Each municipality needs at least four distinct exact or reviewed positions. Search within 20 km of their median coordinate for a unique modern village, allowing a one-letter difference for names of at least six letters. Accepted relocations require an exact normalized name of at least five letters, a unique source village within its municipality and a single candidate claim on the Wikidata ID. The old location must be more than 10 km from the median, and the proposed point less than half that distance from the median. Existing mapped points and other candidate locations must be over 350 m away.

None of the five nearest reference positions at the old coordinate share the village's volume, district and municipality. At the proposed point, at least four of the nearest five must agree on those labels and the proposed 1934 district, with the fifth within 12 km. The 126 locations in modern Poland also have a same-name [register point](PRNG.md) within 500 m. For the other 38, all five positions must agree and the median must lie within 8 km. The model's ethnic estimates play no part in choosing which records move.

In this batch the number of distinct marker positions rose by 164. The modeled population represented on the map fell by about 501 people after recalculating district coverage. In Warszawski, Mikowiec, Józefin and Dzierzanów moved to other districts, removing 270 residents from the located 1921 count there. The indexed district denominator stayed at 181,585, reducing represented 1931 population by about 484. Receiving districts have their own coverage denominators and growth rates. The district model totals stay fixed.

To reproduce the frozen decisions, place `localities_1931_downscaled.csv` and `shared_origins.csv` from commit `2b2fc33` alongside the two original PRNG JavaScript files described in the register guide. Run `python scripts/shared_candidates.py --verify DIRECTORY`. The normal rebuild uses the frozen coordinates and regenerates only the outstanding leads. Distances are in metres in EPSG:3035.

### Explaining district estimates

Open **What changes this estimate?** in a modeled district’s details to inspect the calculation for any group. Best estimate compares with the census baseline. The other scenarios compare with Best estimate. The arrow shows the direction of comparison. In plurality and multiple-group views the panel starts with the group whose count changes most in absolute terms. In single-group view it follows the map selection.

The [scenario contributions](../outputs/validation/scenario_drivers.csv) use the fitted 1931 population in each combination of religion and mother tongue. For each group, multiply the fitted count by the difference in its two assignment weights. Sum those changes to get the change in people. Divide by the population in the selected area and multiply by 100 for percentage points. For example, the model fits 15,845.74 Polish-speaking Greek Catholics in Lwów. Increasing the Ukrainian allocation from 50% to 90% adds 6,338.30 people to the Ukrainian estimate from that cell. Across all cells the Ukrainian share rises by 2.16 percentage points.

Each CSV row represents one cell and one destination group whose weight varies in at least one scenario. The same population can appear in several group rows. Never add fitted counts across groups. The weights include district-specific adjustments. These are modeled reallocations at a fixed population, so the changes cannot measure migration or changes in self-identification.

The [area identity estimates](../outputs/validation/area_identity.csv) apply each scenario’s identity rules to the fitted town and rural religion-by-language cells before rounding. Both areas use the district's scenario weights. Each area counts its own residents once. A full polygon displays the selected population’s shares, without locating individual settlements. The scenarios rely on different kinds of evidence across districts. The panel identifies the available inputs.

District 1921 values sum only mapped records with reconciled counts in the chosen source, assigned to 1934 districts. Published categories vary by volume. Counts for a group reported separately in only some volumes can be partial in combined views. Single-group maps omit districts with missing values for that group. The [town language trial](TOWN_CALIBRATION.md#town-population-trial) and [identity allocation trial](TOWN_CALIBRATION.md#identity-allocation-trial) are available on points only.

## From census counts to a district colour

1. The model starts with a regional religion by mother tongue table from GUS Table 10. For each district, iterative proportional fitting alternates between scaling rows to match religion totals and columns to match language totals. Separate urban and rural inputs are used where available. This estimates the overlap between the two characteristics. Several different tables could satisfy the same published totals.
2. [Scenario parameters](../config/scenarios.yaml) assign fractions of each cell to groups. For example, among 1,000 Greek Catholics reporting Polish, the central scenario assigns 500 to Ukrainian and 500 to Polish. The minority maximum assigns 900 to Ukrainian. The language baseline assigns all 1,000 to Polish. [Geographic assumptions](../config/eslav_split.csv) also affect how East Slavic counts split between Ukrainian and Belarusian.
3. For settlements, the district table supplies a starting pattern. The model fits it to the available 1921 religion and nationality counts, applies the scenario rules and estimates population change using municipal growth where matched or group growth otherwise. It balances the settlement estimates against the covered share of district totals where coverage permits. Sparse coverage uses regional growth factors. See the [downscaling code](../scripts/downscale_localities.py).
4. The atlas adds records sharing coordinates before ranking groups. Changing the scenario can flip a close plurality. Comparing shares and scenarios shows how strongly that result depends on the assumptions.

The **District estimates** panel includes [detailed 1931 mother-tongue counts](REGIONAL_TABLE12.md) for 78 districts. Select a district under 1931 model scenarios and expand Table 12. Proposed corrections and trial estimates appear separately.

## Coverage

[Polish geographic names register](PRNG.md) adds 382 provisional matches, 39 manually reviewed places and 108 index matches including 61 estate proxies. A separate [relocation review](PRNG.md#distant-namesakes) moved 126 existing points.

The [additional register search](PRNG.md#additional-village-and-colony-locations-from-ocr) places another 237 villages and 62 colonies. Of these, 158 are now listed as parts of larger places.

The [1921 audit](../outputs/coverage/gazetteer.csv) starts with 78,113
non-component records whose male and female counts sum to the population
and whose religion or nationality totals pass the downscaling checks.
Six additional rows pass the index checks described below.
Of these, <!--coverage:located-->66,341<!--/--> have accepted coordinates before spatial assignment and replacements.
The [review queue](../outputs/coverage/geocoding_queue.csv) lists <!--coverage:pending-->11,803<!--/-->
remaining records representing <!--coverage:unplaced-->1,206,938<!--/--> people, largest first. The page and
row identify the source within each volume. A distant candidate needs
independent evidence. The source audit below lists records that failed the checks.

The [1931 comparison](../outputs/coverage/districts.csv) uses the exported
rounded counts. The <!--coverage:settlements-->65,910<!--/--> settlement records, <!--coverage:seats-->364<!--/--> gmina seats, <!--coverage:cities-->4<!--/-->
whole-city points and <!--coverage:balances-->15<!--/--> city remainders together represent <!--coverage:mapped-->30,259,081<!--/--> people across <!--coverage:districts-->261<!--/--> powiats.
The model estimates <!--coverage:total-->31,915,795<!--/--> nationally. The difference includes deliberate
coverage adjustments and rounding. It cannot be equated to the 1921 queue.
Small negative differences are possible because each exported group is rounded.

The [seat allocation audit](../outputs/coverage/seat_allocations.csv)
covers 364 municipal points. The GIS table `seat_allocations` keeps the
provisional section, model area, individual short-results page when
available, expected population and the sum of rounded group estimates.

## Work remaining

1. Recover missing scans and complete the source tables listed in
   [HANDOFF](HANDOFF.md). Start with Lwów pp. 69–76. Check district
   anchors and preserve unverified readings for inspection.
2. Resolve high-population rows in the queue, starting with named places
   and checking unnamed entries against page scans. Track the largest gaps in the
   [district coverage table](../outputs/coverage/districts.csv).
3. Evaluate the urban and rural model against withheld district margins.
   Compare errors with the pooled fit before changing scenario parameters.
4. Rebuild the estimates and maps, check every district difference and
   distinguish aggregate proxies from individual settlements throughout.

## Rebuild from processed source tables

Run `python scripts/rebuild.py` from the repository root with project requirements installed. It runs the following steps and the test suite.

```sh
python scripts/model_v0.py --v2
python scripts/audit_census_sources.py
python scripts/downscale_localities.py
python scripts/audit_settlements.py
python scripts/check_town_rows.py
python scripts/check_seat_allocations.py
python scripts/match_settlement_index.py
python scripts/audit_district_matches.py
python scripts/nearby_names.py
python scripts/relocation_review.py
python scripts/validate_urban.py
python scripts/urban_holdout.py
python scripts/language_holdout.py
python scripts/map_urban_holdout.py
python scripts/town_calibration.py
python scripts/town_population.py
python scripts/map_town_calibration.py
python scripts/check_short_results.py
python scripts/short_national.py
python scripts/check_partial_returns.py
python scripts/check_provisional.py
python scripts/compare_historiography.py
python scripts/map_validation.py
python scripts/map_area_estimates.py
python scripts/make_maps_v0.py v2
python scripts/make_locality_map_1931.py
python scripts/make_silesia_map.py
python scripts/wilno.py
python scripts/wilno_table12.py
python scripts/regional_table12.py
python scripts/map_wilno.py
python scripts/build_atlas.py
python scripts/build_geopackage.py
python scripts/coverage_guide.py
python -m unittest discover -s tests
```

If the external regions file is absent, district maps derive voivodeship
outlines by dissolving the archived 1934 district geometry.

## Town and countryside estimates

[Evidence map](../outputs/maps/area_methods.png) · [District checks](../outputs/validation/district_margins.csv)

[Urban and rural estimates](../outputs/validation/area_estimates.csv) cover 234 districts. The [language comparison map](../outputs/maps/area_language_gap.png) shows the estimated Polish mother-tongue share in towns minus the countryside share. Each district has two rows with population, religion and language margins. These overlap the district counts. The GIS table is `area_estimates`.

The GIS district layer and the checks report use eight `area_method` values.

- **observed** covers 47 districts with both religion and language margins
  for towns and countryside. The model still estimates their cross-tabulation.
- **joint** covers 22 additional districts. The model applies Table 11 town
  shares to each religion, stacks town and rural Table 10 starting values,
  then fits both areas together to the district language totals. Each
  language can have different urban and rural shares within a religion.
- **short** covers Oszmiański and Wileńsko-Trocki. Table 11 supplies
  area religion totals and the short results supply grouped language
  counts. See the [Wilno reconciliation](../research/wilno/README.md#grouped-language-fit).
- **language** covers six districts with verified Table 12 town and
  countryside language counts and incomplete Table 11 religion data.
  The model fits district religion totals across those language counts
  using the geometric mean of pooled and area-specific starting values.
- **abridged** uses [matched short returns](../research/short1931/README.md) in 145 districts.
- **partial** uses only balanced categories from five [partially matched districts](../research/short1931/README.md#partial-returns).
- **provisional** covers seven [reconstructions under review](../research/short1931/README.md#provisional-splits). These carry more uncertainty than the matched returns.
- **pooled** covers the remaining 27 districts. The [scope audit](../research/short1931/pooled.csv) identifies 20 city units and seven rural-only districts.

At the initial 24-district joint fit, compared with pooling, the national best estimate
rose by 4,556 for Poles and fell by 3,354 for Germans. The largest
individual shift was a decrease of 1,460 for Germans in Kostopolski.
These are model sensitivities. Wołyń and Galicia lack complete benchmark
districts, so local improvements there have yet to be verified.

### Withholding urban religion counts

[District errors](../outputs/validation/urban_religion_errors.csv) ·
[Religion counts](../outputs/validation/urban_religions.csv)

In 47 districts with both tables, the benchmark hides area religion
counts and retains area language counts and district religion totals.
Mean urban share error was 2.80 percentage points for pooled starting
values, 2.65 for area-specific values and 2.59 for the blend. The blend
beat pooling in 24 districts. Population-weighted errors were 2.85,
2.65 and 2.64 points respectively. These comparisons informed the choice
of blend. Regional totals include the tested districts, and the six new
districts have no complete independent reference for this outcome.

The six new fits cover Grodzieński, Suwalski, Szczuczyński (Białostockie),
Wołkowyski, Grudziądzki and Kępiński. Their Table 12 rows also break
down the district dataset's residual language category. Grodzieński
records 6,246 Lithuanian speakers and Suwalski 6,782. Relative to the
71-district revision, the national best Lithuanian identity estimate rose
by 11,370 to 102,979 before the additional district totals below.

### District language detail

The `table12_total` field in the GIS package and margin audit flags 72
districts with verified or arithmetically derived language totals. Of
these, 19 have no complete language split by area. Their district totals
match all eight separately reported languages, the residual category and
the overall population in the district dataset. The model uses their
local breakdown of the residual category into tutejszy, Lithuanian,
Czech and remaining languages. Four also have Table 11 area margins,
and 15 retain a pooled fit. This revision reduced the national Lithuanian
identity estimate by 811 to 102,168. The model distinguishes reported
language from reconstructed identity.

## Predicting urban Polish shares across provinces

[Methods and results](URBAN_HOLDOUT.md) · [Map](../outputs/maps/urban_polish_holdout.png) · [District predictions](../outputs/validation/urban_polish_holdout.csv)

Across 217 districts, Huber regression trained on other provinces gives a mean absolute error of 2.51 percentage points. Least squares gives 2.71. Choose **Urban language errors → Polish → Huber regression** for the experimental map. The simpler Roman Catholic adjustment gives 3.56 points and has a lower median error. The experiment leaves all six identity scenarios unchanged.

## Urban errors for five additional language groups

The atlas layer **Urban language errors** compares predicted and published town shares. [Methods and results](LANGUAGE_HOLDOUT.md) cover 337 comparisons in 215 districts. The [district file](../outputs/validation/language_holdout.csv) includes the estimated weights and signed errors.

## Urban language benchmark

[Map](../outputs/maps/urban_validation.png) · [District errors](../outputs/validation/urban_errors.csv) · [Language counts](../outputs/validation/urban_languages.csv)

Run `python scripts/validate_urban.py` followed by `python scripts/map_validation.py`.
The benchmark hides district urban and rural language counts. It supplies
the district language totals and the religion counts of each area, fitting
both areas together by iterative proportional fitting. Regional Table 10
includes contributions from these districts, so this is a reconstruction
check with shared aggregate data. Production v2 uses observed area margins
where available. The test measures neither individual identity nor the
accuracy of settlement locations.

Mean urban error in percentage points across 47 districts (726,936 urban
residents), measured as half the sum of absolute language-share errors:

| Starting assumption | Equal district weights | Urban population weights |
|---|---:|---:|
| Same language shares throughout district | 14.51 | 14.34 |
| Generic religion and language relationships | 5.02 | 4.56 |
| Regional Table 10, all areas | 3.75 | 3.60 |
| Regional Table 10, separate town and rural | 3.17 | 3.00 |
| Geometric mean of pooled and separate starting cells | 3.29 | 3.16 |

Separate estimates beat pooled in 30 districts. The mean advantage falls
from 0.58 to 0.12 points without the sole Wilno-region district. In Polesie
the mean error rises from 15.20 to 17.17 points. Poznańskie provides 25
of 47 districts and Galicia has none. The joint method uses the separate starting
values only where the district language breakdown by area is unavailable. The blend was explored after reviewing the first
results and needs a fresh sample before any regional adoption.

## Reviewed town locations

[Coordinate corrections](../config/settlement_coordinates.csv) use GeoNames
(CC BY 4.0, cities500 via geonamescache 3.0.2). The configuration records
the modern place ID and the 1921 page and row. The downscaler applies it
after reading the source and retains the original population. Tests compare
the towns with the 1931 index and the 1934 district containing each point.

Six of the original seven towns match the index's retrospective 1921 population exactly.
Szadek and Radomyśl Wielki have unreadable source names and are inferred
from the district, town section and matching population. Złoczew has a
recognizable OCR name and district but 4,904 residents versus 4,913 in
the index. These identifications should be checked against the scans.
The seven rows account for 25,477 people in 1921. After refitting, the
mapped 1931 estimate increased by about 27,714. This includes changes
to estimates for other localities within those districts.

Grabów (Ostrzeszów, page 84 row 69) matches the town in the municipal
index, part 2 page 28, with 1,730 people in 1921 and 1,682 in 1931.
The GeoNames point for Grabów nad Prosną (3098470) lies 224 metres
outside Kępiński in the generalized polygons. The export keeps the
point and assigns the indexed district. The model estimates 1,640
residents in 1931. Refitting the former Ostrzeszów district increased
mapped counts by about 1,773 across Kępiński, Ostrowski and Wieluński.

## Municipalities with several 1921 returns

The [reviewed combinations](../config/combined_matches.csv) link 51 village and estate pairs, ten town and estate pairs and two towns with absorbed settlements to the municipal index. Each group reproduces both the 1921 population and dwelling count printed for the later unit. The [coordinate review](../config/reviewed_gazetteer.csv) adds 90 previously unlocated records with 50,089 residents in 1921. Of these, 45 use village locations, 43 use village points as estate proxies and two use city centres as proxies. The original component populations and census classifications stay separate.

The same review corrected the existing village point for Piwowszczyzna. Its earlier fuzzy match lay 30.5 km away in a different province. The village and estate now share a point in the Sokal district.

The town and estate review required matching normalized names in the same 1921 district as well as both numerical totals. Nine pairs already shared a location. The Sieniawa estate point was at Siennów, 25.9 km from the town. Its new position is a proxy. The model processes towns first so the Kozowa estate joins Kozowa town. Korzowa in Podhajecki had been placed at Kozowa in Brzeżański, 35 km away. The corrected location matches the district and normalized name, and the index confirms 875 people and 162 dwellings. Each of Kozowa, Kozówka and Korzowa now has its own growth rate.

For example, Stanisławów (28,204), Knihinin (16,554) and Knihinin-Kolonja (6,633) sum to 51,391 residents and 4,475 dwellings. The index gives 60,256 residents in 1931. The model can use 60,256 / 51,391 as the common growth factor when all three returns are present in the expected district, their populations agree and no extra record claims the same unit. The usual weighted coverage check and district balancing still apply. The ratio gives no evidence about which neighbourhood grew fastest.

The [remaining candidates](../outputs/coverage/combined_index.csv) include numerical coincidences. The search checks unlocated rows in four Galician volumes against a village and estate or a rural municipality and one or two towns in the same historical district. At least one normalized label must be within two edits of the index name. The first pending population refers to the first component alone. Review the other names, district boundaries and geographic evidence before accepting any match.

## Places identified from municipal and settlement names

Seven further returns cover 14,115 residents in 1921. [Irena and Solec](PRNG.md#irena-and-solec) use the Polish register. In the Łuniniec town list Horodno appears between Dawidgródek and Kożangródek as “Ilorod no”. The Belarusian village in the later Stolin district fits this sequence. The Ukrainian namesake already has a separate return in Volhynia.

The Gaje Niżne returns total 2,372 people, and Stara Ropa with Buczów ad Stara Ropa totals 2,570. Both populations agree with the municipal index, part 3, pages 38 and 55. The dwelling counts differ by four and one respectively. The [review log](../config/reviewed_gazetteer.csv) distinguishes each village from its estate proxy. The stricter combined growth ledger excludes both pairs.

## Rural locations and index matches

The qualified-name review located 22 records covering 13,778 residents.
The 1931 municipal index corroborates the historical name and 1921 population.
For repeated names, the geographic qualifier distinguishes the two Śliwnica
villages near Dubiecko and Krasiczyn, the two Konin villages near Lwówek and
Pniewy, and the Porzecze pair near Janów and Lubień Wielki. Topolnica
Rustykalna and Smorze Miasteczko use approximate modern village points.
The [review log](../config/reviewed_gazetteer.csv) gives individual sources.

Zblewo and Bojanowo Stare add 2,650 recorded residents in 1921 and about
2,951 to the mapped 1931 estimate after refitting. Both match the rural
index by normalized name and population. Their GeoNames points fall
inside the corresponding 1934 districts.

The [index matches](../outputs/coverage/index_matches.csv) identify <!--coverage:index-->163<!--/-->
remaining records (<!--coverage:index_pop-->48,078<!--/--> people in 1921) with a unique match on both
sides by normalized name, population, section and voivodeship among
eligible index rows and unresolved municipal records. These are leads
for locating settlements. They are excluded from the map pending review.
Run `python scripts/match_settlement_index.py --places` with optional
`geonamescache==3.0.2` to check modern names and aliases within each
indexed district. The cities500 extract omits many smaller localities.

### Checking approximate coordinates against nearby names

The [nearby names review](../outputs/coverage/nearby_names.csv) checks mapped 1921 records labeled `good` or `fuzzy` against exact matches and reviewed gazetteer or PRNG locations within 150 metres. It skips records with a matching normalized name anywhere in that radius. For the remaining records it reports the nearest reference if the census volumes differ or the reference was manually reviewed. Record numbers refer to the current settlement export. The radius is a screening choice. Estate locations, changed names and neighbouring towns can legitimately coincide, and an exact name can itself be misplaced. The review changes no coordinates automatically.

The first review moved Koźmin, Jastkowice, Chochoniów, Łękno and Kobylniki to their indexed districts, affecting 9,841 people in the 1921 source. Koźmin had been placed at Kiączyn in Kalisz district. Part 2, page 33 of the municipal index lists Koźmin in Krotoszyn district with the same 524 dwellings and 4,999 residents. The footnote excludes this row from the growth calculation. Łękno and Kobylniki use village locations as estate proxies.

Eight additional records with 6,829 residents gained coordinates through population and dwelling checks. They include the municipalities Dobrowody, Lembarg, Lackie Małe, Małe Łeźno and Pączewo and the estates Klęka, Mchy and Nekla. The estates use village coordinates. See the [reviewed gazetteer](../config/reviewed_gazetteer.csv) for the source rows and modern place identifiers.

### Finding namesakes in the wrong district

The [district relocation review](../outputs/coverage/relocation_review.csv) checks municipal rows already on the map, including exact name matches. It links the original census row to a single unmarked municipal index entry with the same province, section, dwelling count and 1921 population. It excludes duplicate count pairs within the screened rows or the index. The table retains cases where the index district key differs from the mapped one. Transfers, spelling variants, coincidental count matches and boundary differences can explain discrepancies.

Where a unique modern place matches the normalized index name in the proposed district, `shift_km` gives the distance from the current point. `gap_m` gives the distance from the proposed point to any mapped position. The nearest and fifth distances refer to distinct exact-match positions, and `agree` counts how many of those five positions share the original census volume and district. Missing modern references leave these measures blank. Rebuilding the table never moves records.

The boundary check measures the shortest distance from the existing point to the indexed district polygon. It flags distances up to 3 km as `near_boundary` and greater distances as `check_location`. A small distance can reflect the coarse 1934 boundary or a change in jurisdiction. A large distance alone cannot identify the correct settlement. The [register comparison](PRNG.md#checking-district-corrections-against-the-register) supports a second set of corrections covering one municipality and 22 estate proxies with 4,663 residents in 1921.

The first review corrected 37 rural municipalities representing 19,420 residents in 1921. Each had matching normalized names in all three sources, a shift over 5 km, no mapped position within 350 m of the proposed point, and five agreeing exact positions within 12 km. The [reviewed gazetteer](../config/reviewed_gazetteer.csv) records the previous district and index page. For example, Halicz in Podhajce district had been mapped to its namesake in Stanisławów district, over 33 km away. These corrections affect the allocation within districts while leaving the national model totals fixed.

### Reviewing blank-name matches

The old geocoder converted missing names to the string `nan`. This sent unrelated records to places such as Nanova. The corrected pipeline skips blank names in both matching passes and returns 27 unsupported fuzzy matches to review. The first town in Lisko district on page 33 could be recovered as Lisko (modern Lesko), moving 3,806 residents in the 1921 source to the correct district.

Eight additional Galician records were located from OCR labels, district geography and Wikidata. Narajów Miasto uses an approximate shared place location. See [reviewed coordinates](../config/reviewed_gazetteer.csv) for row references and evidence. The 1921 population awaiting coordinates fell by 15,782. The refitted 1931 population represented in the atlas rose by about 17,502.

### Recovering damaged names

The optional `--places` search also compares unresolved municipalities
with unique population counts within the same province and section.
It prints leads for manual review. Equal populations alone can match
unrelated places in different districts.

Five reviewed matches account for 6,193 residents in 1921. The source
rows immediately above Rzepiennik Strzyżewski, Nowa Wieś Szlachecka
and Lipnica Murowana supply the missing parts of those names. Żerków
survives in the raw label attached to its row number. Korzenna has an
extra OCR suffix. All five agree with the retrospective index counts and
have GeoNames points inside the indexed districts. Refitting increased
the mapped estimate by 6,953 across 14 districts.

### Wikidata coordinates

The [district gazetteer](../data/processed/wikidata_places.csv) contains
57,824 rows from the CC0 Wikidata extracts in Geomelon 1.0.0 for Poland,
Ukraine, Belarus and Lithuania. The [importer](../scripts/wikidata_places.py)
checks archive hashes and uses Polish translations where available.
Run `python scripts/wikidata_places.py ARCHIVE_FOLDER data/processed/wikidata_places.csv`
with the four archives named as documented in the script.

The [crosswalk](../config/wikidata_coordinates.csv) adds 255 records
representing 85,680 people in 1921 and corrects two existing locations.
The first 254 additions match by normalized name, province, population and
section in the municipal index and have a unique modern name match in the
indexed historical district. These matches are provisional. The extract
omits some settlements. The 117 estate records use modern village proxies
and cannot establish the exact historical estate sites.

Klecza Dolna matches 1,014 residents and 163 buildings. Two earlier fuzzy
matches put Tłuczań Dolna and Górna at Klecza points. The Tłuczań rows
sum to the index's 1,135 residents and 214 buildings. Both now share
the modern Tłuczań point, marked as a merged village proxy. The atlas
links each new record to its Wikidata item. The GIS field `qid` identifies
the modern place, which can represent multiple census records.

### Village names recovered from OCR

The [village crosswalk](../config/ocr_villages.csv) adds 316 provisional locations
for 34,088 residents in 1921. Of these, 242 match a normalised name exactly
and 74 require one edit. The historical name field and raw OCR label are
preserved in the crosswalk. The atlas uses the modern gazetteer label for
display and shows the OCR evidence in the individual record panel. Search
for `OCR village` to see these records. For example, “Wiczyu” on page 48,
row 17 in the Polesie volume matches Wiczyn.

Only village rows with a named municipality are eligible. The reference
centre is the median position of at least four distinct exact, good or reviewed
points in that municipality. The search compares both census text fields
with Wikidata village names within 20 km, requiring a unique candidate
within one letter of either normalised field. Historical fields must have
at least five letters. An edited match requires at least six modern letters.
Records competing for the same Wikidata identifier and names already
mapped as villages in that municipality are excluded.

The point must lie within 11 km of the centre and over 350 m from previously
located records. Its third nearest reference point must be within 7 km.
At least three of the nearest five must agree on historical municipality
and 1934 district, rising to four for edited names. These checks use nearby
points as evidence of membership. They do not reconstruct municipal boundaries.

The [offset checks](../outputs/validation/ocr_village_offsets.csv) hide 3,937
existing exact locations selected by every fifth source index, then repeat
the search twice on those same records.

| Text available | Recovered | Median distance to earlier point | Over 2 km |
|---|---:|---:|---:|
| Original name and OCR | 1,201 | 509 m | 50 |
| First normalised letter removed, OCR hidden | 688 | 528 m | 28 |

These are distances between two proposed positions. Either may be wrong,
especially for namesakes. The largest displacement exceeds 34 km. The
offset files preserve both positions for review. The two samples overlap.

Run `python scripts/ocr_villages.py` to regenerate the crosswalk and checks
from the baseline without these additions. The regular rebuild reads the
frozen crosswalk and verifies source names, populations and row identifiers.

### Clipped village labels

The [review log](../config/reviewed_gazetteer.csv) adds 17 villages and one estate covering 4,047 residents in 1921. The Słomin estate with 164 residents moves from a fuzzy match in Płoński to a proxy at the village in Płock district. Chruściechów also uses the village as an estate proxy. In the Leśmierz list the line ending “Tymienica (Mu-” and the following “chówka)” supply both parts of the name.

The [candidate list](../outputs/coverage/clipped_labels.csv) uses the majority district among at least three distinct nearby reference positions in the source municipality. After normalizing the OCR text, the search discards up to two leading letters and requires at least five remaining letters. The suffix must identify a unique modern village in that district after removing zero to two initial letters. The longest matching suffix takes precedence. Complete modern names and competing claims on the same identifier are excluded. Candidates remain outside the model until individual review.

The [holdout summary](../outputs/validation/clipped_summary.csv) and [individual offsets](../outputs/validation/clipped_offsets.csv) use every fifth row of the settlement export that qualifies as an exact village. The search hides those rows together and removes one or two initial letters in separate runs. Eligible labels have at least five letters left. The geographic screen requires two of five nearby anchors in the same historical municipality, a fifth anchor within 8 km, a municipal median within 14 km and no training point within 350 m. The runs overlap. Their offsets measure agreement with earlier coordinates. Neither the simulation nor the manual review verifies historical boundaries.

### Checking village names against gazetteer order

The [additional village crosswalk](../config/ordered_villages.csv) locates 34 provisional villages with 4,642 residents in 1921. Of these, 21 have matching normalized names, seven differ by one edit and six differ by two. For example, the Krzemieniec district entry Rześniówka on page 46, row 42 has 1,062 residents. The proposed Rzeszniówka fits between Rakowiec Wielki and Szymkowce in the source village list. The [remaining leads](../outputs/coverage/ordered_villages.csv) include rejected candidates.

The search uses municipalities with four or more distinct reference points. It checks villages within 20 km of the median position and rejects equal edit distances to competing names. Proposed locations must be within 11 km of the median, farther than 350 m from mapped points and have five reference positions within 12 km. Existing same-name villages in that municipality and multiple claims on a modern place are excluded. Reference positions include earlier provisional relocations. They can propagate errors.

The order check requires the proposed normalized name to sort strictly between the preceding and following village names, both with exact or good source matches. A missing neighbor fails this check. For exact names of five letters or more, three of five nearby positions must agree on municipality and district with order support, or four without. One edit requires six letters and four agreeing positions with order support, or five without. Two edits require ten letters, order support and four agreeing positions.

The [distance check](../outputs/validation/ordered_village_offsets.csv) hides a sample of exact village records and reruns the search with the original normalized names or with initial letters removed. It reports accepted matches only. Rows overlap across experiments. The earlier point can itself be misplaced, so these offsets cannot establish historical accuracy.

| Initial letters removed | Matches | Median distance | Over 2 km |
|---|---:|---:|---:|
| 0 | <!--coverage:order0-->1,119 | 494 m | 42<!--/--> |
| 1 | <!--coverage:order1-->585 | 486 m | 19<!--/--> |
| 2 | <!--coverage:order2-->121 | 427 m | 4<!--/--> |

To verify the frozen batch, place `geocoding_queue.csv` and `localities_1931_downscaled.csv` from commit `cce92ba` in one directory and run `python scripts/ordered_villages.py --verify DIRECTORY`. The normal rebuild preserves the frozen decisions and refreshes the distance check and remaining leads.

### Village locations inferred from neighbours

The [neighbour crosswalk](../config/neighbour_coordinates.csv) supplies
224 provisional village locations for 22,168 people recorded in 1921.
These include 16 in the Wilno volume, outside the three districts where
municipal seats replace the village geography. They do not fill the
1921 enumeration gap in Central Lithuania.

Run `python scripts/neighbour_places.py` before rebuilding to regenerate
the crosswalk and the [held-out comparison](../outputs/validation/neighbour_offsets.csv).
The script excludes its own additions when selecting anchors. It uses
village names with at least five normalized characters, unique in the
eligible historical municipality. Only one modern place can match within
25 km of the municipality's median anchor location. That place must be a
village within 12 km of the median and more than 350 m from any already
accepted point. The three nearest distinct anchor points must be within
7 km, share the historical municipality and fall in the candidate's 1934
district. Anchor quality is exact, good or reviewed. No two additions
share a Wikidata ID.

The comparison withholds every fifth eligible row by source index among
exact matches. Of the 526 returned matches, 426 fall within 1 km of the
earlier coordinates. Median separation is 330 m and 15 exceed 5 km.
Both sources can misplace namesakes. The comparison measures coordinate
agreement, not historical site accuracy. Coordinates in the comparison
are EPSG:3035 metres, with the original match labelled x_actual and y_actual.
The atlas and GIS mark these additions as `neighbour match`. Search for
that phrase in settlement mode to inspect the full list, or enter a Wikidata ID.

### Galician municipalities checked against the 1931 index

Fourteen additional rural municipalities account for 24,171 residents in the 1921 returns. The [review log](../config/reviewed_gazetteer.csv) preserves the damaged labels, the corresponding 1931 index entries with identical 1921 populations, and modern place identifiers within the indexed districts. For example, the blank name on Kołomyja page 21, row 13 retains the label “17.lspas”. Part 3, page 63 lists Ispas with the same 2,889 residents. The map uses the location of modern Spas. These points represent whole municipalities.

### Recovering damaged names with dwelling counts

The [dwelling review table](../outputs/coverage/dwelling_leads.csv) links unresolved municipality rows to possible 1931 index entries with identical population and residential building counts for 1921. Each pair must share a province and section. A collision means the same counts appear more than once in either the remaining queue or the eligible index entries. Even a unique pair can be coincidental. Check the original label, historical district and neighbouring mapped places before using a location. Rebuild the table with `python scripts/match_settlement_index.py`.

[Eight reviewed records](../config/reviewed_gazetteer.csv) cover 8,876 residents in 1921. They include Oleszyce Stare, Hwozd, Młynne, Szembruk, Jelechowice, Tatarów, Uhrynów Dolny and Puzdrowo. Coordinates identify modern settlements and can differ from historical centres, particularly for Uhrynów Dolny where the marker uses modern Uhrynów.

The [sequence audit](../outputs/coverage/dwelling_sequence.csv) compares the preceding and following entries for each dwelling pair, including collisions. It orders the 1921 transcription by page and row within district and section, and the 1931 index by page, column and vertical position within district and section. Each side requires matching positive counts of both residents and dwellings. Missing lines and changes in order can interrupt valid sequences. A matching neighbour alone can also coincide by chance.

Eight further municipalities with geographic and sequence support account for 4,367 residents in 1921. Both sides match for Jasionówce and Kolno. Radomyśl nad Sanem and Gościejewo Leśne each have a name on an adjacent line without numbers. The [review log](../config/reviewed_gazetteer.csv) records the neighbouring counts used for each identification. Gruta village and the already mapped Gruta estate have separate index entries and remain distinct.

The [collision audit](../outputs/coverage/dwelling_collisions.csv) retains all competing links when the same population and dwelling counts occur repeatedly. `sides` counts matching neighbours. A link is `isolated` when it has at least one matching neighbour and no competing link with neighbourhood evidence for either the gazetteer row or the index entry. The district check counts distinct mapped positions with exact name matches from the same historical district and volume. A majority requires at least five positions and more than half in the proposed district. This check can miss legitimate transfers between districts. The original index unit and the corrected district key are both retained.

Of 90 ambiguous gazetteer rows, 47 have an isolated link. Of those, 44 have district majority support and nine also pass the local geographic checks. These are leads for review. For instance, Chełsty has nearby place support but only 11 of 81 historical Brodnica positions lie in the proposed Działdowski district. Historical estates require separate verification of their locations.

The [geographic review](../outputs/coverage/dwelling_geography.csv) checks every non-colliding pair. It looks up the normalised index name within the relevant province and district, then checks the 1934 polygon. A candidate marked `review location` has one matching modern settlement, lies over 350 metres from existing map records and has five distinct exact-match locations within 12 km. At least three of those locations must share its 1921 district and volume. Multiple namesakes occupy separate rows. A failed name search can reflect spelling changes or a missing modern gazetteer entry. These results guide manual review and never add points automatically.

Eleven additional rural municipalities passed geographic and label review, covering 4,119 residents in 1921. The recorded name for Leszczyny was blank. Its OCR label, 43 dwellings and 306 residents match the municipal index. All five nearby reference points belong to its 1921 district. See the [review log](../config/reviewed_gazetteer.csv) for the other ten records.

The [building crosswalk](../config/building_coordinates.csv) adds 81 records
representing 51,205 people in 1921. Of these, 68 are labelled
`building match` and 13 are `estate proxy`. The latter locate a village
associated with the estate. They do not establish the estate's precise site.
The [script](../scripts/building_places.py) uses the 1921 population and
building count printed in the later municipal index. It requires the pair
to be unique among eligible municipal candidates and within the unfootnoted
index for that province. It also checks the section, the most common 1934
district among located records from the original county, and a normalized
OCR name similarity of at least 60 on a 100-point scale. The modern name
must be unique in the district and its point over 300 metres from previously
accepted records. This is a provisional geocoding rule.

Run `python scripts/building_places.py` after regenerating the neighbour
crosswalk. The [coordinate comparison](../outputs/validation/building_offsets.csv)
withholds exact locations at every fifth source index. Of 577 matches, 446
lie within 1 km of the earlier coordinate. Median separation is 379 metres.
Nine differ by more than 5 km. The earlier positions can be wrong too.
The test records generally have clearer names than the damaged rows.

### Shifted labels and population sequences

The [town screen](../outputs/coverage/town_row_review.csv) compares
adjacent labels and counts in the uncorrected 1921 transcription against
the municipal index. A candidate needs a unique normalized index name in
the province within the selected sections, an index population of at least
500, and that count one row away on the same page. This flags six town
cases. Repeated labels and component rows also trigger this test. Only
the Janów pair receives a new alignment from the town screen.

In Lublin p-054, labels 11 and 12 are Janów and Kraśnik. The two
internally balanced numeric rows are 12 and 13, followed by the rural
section. Janów's 6,426 agrees with the retrospective count on page 40
of municipal index part 1. Kraśnik's 8,289 differs from 8,903 by 614.
The model retains 8,289 and keeps both alignments provisional. The
Brzozówka station of the same name remains separate. Search for
`shifted label` in the atlas. The original source tables are unchanged.

The [other municipal screen](../outputs/coverage/other_row_review.csv)
flagged a sequence in Oświęcim p-045. The populations of rows 23–30
match Babice through Jawiszowice in the same order in the later Bialski
index (part 3, p. 14). The first four counts are 1,716, 319, 3,505 and
2,920. The next four are 1,661, 1,159, 353 and 1,833. Dwory (1,661)
remains unlocated because the available reference is outside the target
district. The [crosswalk](../config/sequence_coordinates.csv) covers the
other seven records plus Rudawa and Rudno on Chrzanów p-026, rows 20
and 21, checked against part 3, p. 18. All nine use modern Wikidata
coordinates and carry the `index sequence` flag. The index comparison
supports the identification, but does not verify the exact historical site.

Kamienica Dolna and Kamienica Górna have reversed 1921 population
counts across the two sources. Their dwelling evidence does not justify
swapping the rows, so the original gazetteer assignments remain.

### Reviewed Volhynian names and repeated counts

The [crosswalk](../config/reviewed_gazetteer.csv) adds 16 Volhynian
records for 21,854 people in 1921. Each has a Ukrainian search alias
from the pinned Geomelon Ukraine 1.0.0 archive (Wikidata, CC0).
Try Тучин or Залісці in the atlas. The latter returns two places whose
historical qualifiers distinguish the Wiśniowiec and Szumsk areas.
Glińsk Czeski and Glińsk Włościański share one modern village point.
Hoszcza village uses the modern town as a proxy. The original source
labels and reasons for each proposed identification are in the crosswalk.

The next review located seven more records for 4,262 residents and corrected the 158-person Zboryszów Nowy return. The modern Ukrainian aliases come from the same archive. In Łuck district, Hubin is listed beside Hubin Czeski. The names Hać and Śmerdyn recur on the immediately preceding estate lines. Hać lies near the Czaruków group despite the historical Torczyn label, so its municipal boundary remains uncertain.

In Brany, four village rows on page 27 lost their first letter or had it misread. The remaining letters match Haliczany, Pułhany, Sielec and Żurawniki in Horochowski. The fragment “boryszów Nowy” precedes two “boryszów Stary” entries. Searching on Nowy alone had placed the village at a different point. These are provisional name matches. The 4,872-person “Wegier” entry is the difference between the Brany total
of 13,035 and the other transcribed counts. That calculation alone cannot
identify a settlement or show that the entire balance belongs to one place.
The population remains in the district denominator without a point.

The [repeated rows](../config/repeated_rows.csv) list seven adjacent
pairs with identical populations, sex counts and every transcribed
religion and nationality cell. The build checks these fields before
excluding one copy per pair (5,839 people). Five copies had been in
the location queue. Two appeared on the map, including the Kretków
estate proxy. The retained Nowa Wieś row now uses the point in
Grudziądz county supported by part 2, page 74 of the municipal index.

### Tracing settlement counts

The [settlement source ledger](../outputs/coverage/settlement_sources.csv)
links every mapped 1921 settlement record to its transcription. Join
`record` to the same release of the settlement export using one-based row
numbers. The stable source key consists of volume, page and row. Look up
`page` and `row` in `data/processed/skorowidz1921/<vol>_geocoded.csv`.
The row is a transcription identifier. It can differ from the printed
locality number. The GeoPackage settlements layer includes `source_page`,
`source_row` and `source_method` alongside `vol`. Municipal seats, city
centres and city remainders have no individual gazetteer row.

The atlas shows the source key when an individual record is selected.
In **Settlement points**, search for `bialostockie/p-032/31` to locate
a specific row or `derived_gmina_total` to find counts calculated by subtraction.
For example, Trzcianne (Białostockie p-032, row 31) is one of 56 mapped
records whose counts were calculated by subtraction. Together these
records represent 15,920 people in 1921. The method `derived_gmina_total`
subtracts the other rows from a municipal total when one entry is unread.
A balancing total alone cannot rule out a transcription error elsewhere.
The atlas also flags 306 source rows marked `unverified`. A usable margin
can pass the model checks even if the full transcription is uncertain.

Kąkolewo gives 1,127 residents by subtraction versus 1,119 in the
municipal index (part 2, page 35). The atlas shows both figures.

The [subtraction review](../outputs/coverage/subtraction_review.csv)
covers all 174 rows marked `derived_gmina_total`. Of these, 56 are mapped,
20 await coordinates and 98 fall outside both sets. For 37 mapped rows
covering 10,153 residents, at least one other row in the same source
group has no population count. Check the page and row references in
`missing_key` before using a residual as a village count. Some blank rows
may be continuations or headings. A group uses volume, district and
municipality label, so a heading like *II. Gminy* can cover many places.
The group sums include eligible population rows (even with no usable
breakdown) and omit missing values. Building counts can be incomplete.

For example, the Brany group in Horochów matches the municipal index
(part 1, page 53) at 13,035 residents and 2,125 buildings. But 4,872
residents and 839 buildings were assigned by subtraction to the clipped
label *Wegier* on page 27, row 5. Row 24 on that page lacks counts.
The agreement supports the group total while the split remains
uncertain. Row 5 remains in the queue without a marker.

### Which census counts enter the model

The [input ledger](../outputs/coverage/settlement_margins.csv) records the
decision for each breakdown of the 1921 population. In the atlas, search
for `bialostockie/p-018/22`. Its religion counts total 1,548 for 1,558
residents. The model scales those counts to 1,558 and leaves out the
nationality counts, which total only 1,057.

The local fit starts with the district's 1931 language and religion
distribution. It repeatedly adjusts rows and columns to match the usable
1921 settlement counts. A missing constraint leaves the corresponding
distribution dependent on district patterns and the other breakdown.

* **Balanced** means the counts sum to the population.
* **Rescaled** means the discrepancy passes the usual 1% tolerance.
  The fit preserves the proportions. Rows admitted through the special
  municipal index check require exact agreement.
* **Unused** means the breakdown does not constrain the fit. Nationality
  also requires at least one stated response.

The population check includes unstated nationalities. When the fit uses
nationality it allocates those responses in proportion to stated ones
(1,112 people across 102 settlements). The atlas requires exact agreement
to display a raw breakdown even when the fit can use rescaled counts.

Of <!--coverage:settlements-->65,910<!--/--> mapped settlements, <!--coverage:both_balanced-->65,596<!--/--> balance on both breakdowns. Another
seven use both with some rescaling. The remaining 307 cover 133,341
residents, with 277 using religion alone and 30 using nationality alone.
The GeoPackage fields are `religion_fit`, `nationality_fit` and
`unstated_redistributed`. These checks measure internal consistency.
They cannot establish how residents identified in 1931.

### Comparing a settlement with its municipality

In **Municipal populations · 1931**, select **Linked 1921 settlements**.
Choose a marker and select **View linked settlement** to see its census
breakdowns and model results. Use **View linked municipality** to return
to the published population for the whole unit. Try Zawoje in Sanok.
The municipal index lists 275 people in 1931, while the village had 271
in 1921. These layers overlap and should never be summed.

The [crosswalk](../outputs/coverage/settlement_municipal.csv) contains
5,352 links, including 4,480 rural municipalities and 872 manor districts.
The [matching script](../scripts/settlement_municipal.py) requires a
unique combination on each side among eligible records. The normalized
name must have at least four characters. District, unit type, 1921
population and positive residential building count must agree.
Gazetteer rows must be marked verified and cannot be calculated by
subtraction. Municipal rows must have positive 1931 counts and no
footnote. Markers must be within 2.5 km, a review threshold. The script
excludes municipal positions taken directly from a settlement record.

The two layers may still use the same modern register or Wikidata point.
A short distance alone cannot confirm a historical location. The
crosswalk adds navigation and source comparisons without changing the
model's population weights.

### Reviewing differences in 1931 population

In **Municipal populations · 1931**, select **1931 difference · 100+ people**.
The atlas shows 88 linked returns. Orange marks the 40 settlements whose
central estimate exceeds the provisional municipal count. Blue marks
the 48 below it. Larger dots indicate a larger absolute difference.
The threshold of 100 residents is a browsing aid. Settlement and
municipal boundaries can differ.

Select **No local growth rate** to see all 30 linked settlements
without a local rate in the fit, including six from the first view.
For example, Zaląsowa has an estimated 2,630.5 people versus
2,485 in the index. The model uses district growth by group where a
local rate is unavailable. District totals and the decision about
which returns can be matched still influence this comparison.

The [competing matches](../config/growth_collisions.csv) explain why
59 exact census links initially lacked growth rates. Multiple records
claimed each municipal entry. Together their weighted population exceeded
160% of the index figure. The model weights each row by the ratio of
eligible to located population in its original district for this check.

Choose **Recovered local growth rates** for the 29 cases where a verified
unit name, population and residential building count identify the entire
1921 municipal return. The other claims were partial or approximate
name matches. Only the exact row receives the rate. For example, the
index lists Krościenko Wyżne with 2,464 residents and 498 residential
buildings. Krościenko Niżne has its own 2,490 residents. It no longer
prevents the Wyżne growth rate from entering the fit.

The 29 decisions cover 12,104 residents in 19 districts in 1921.
Compared with commit `f789126`, the absolute difference from the index
fell for 24 of those rows and rose for five. Summed absolute differences
fell from 1,244.7 to 574.4 people. For Wyżne the estimate rose from
2,765.6 to 2,796.6, further from the index total of 2,652. The remaining
30 cases include repeated names, possible duplicate village rows and
cross-district claims. They remain open for source review.

For the other 5,322 links, the model's municipal name and growth rate
agree with the index at the precision of the settlement export. The
model uses full precision during fitting. It applies growth relative
to the district's other matched units, limits extreme ratios and
rescales the result to preserve the district allocation. The municipal
total can therefore differ from the final estimate even when it supplied
the growth rate. In Bialski (Biała Krakowska), Brzeszcze and Brzezinka
are both 15.72% above their respective index totals. This common
difference illustrates why the comparisons cannot measure independent
prediction accuracy.

The CSV and GeoPackage table `settlement_municipal` include `estimate31`
(the sum of ten exported central estimates), `gap31` (estimate less
municipal count) and `gap_pct` (difference as a percentage of the
municipal count). The field `growth_input` records `none` for a missing
rate and `consistent` for the same name and ratio rounded to one decimal.
Any remaining rate is flagged as `other`.

### From municipal returns to settlement points

Three rural entries previously listed only in district coverage now
have provisional village markers. Search in **Settlement points** with
the source keys below. Population and building counts agree with the
municipal index for each village and the preceding entry. The following
entry also agrees for Zawoje. The five nearest distinct exact matches
all come from the source district, with the fifth within 5.2 km.

| Source key | Village | 1921 residents | Residential buildings | Modern reference |
|---|---|---:|---:|---|
| `poznanskie/p-144/21` | Kosowo near Nakło | 306 | 21 | Wikidata Q6433400 |
| `lwowskie/p-057/30` | Zawoje | 271 | 47 | PRNG places-poland:41780 |
| `poznanskie/p-101/65` | Szymonki | 92 | 19 | PRNG places-poland:35471 |

The municipal and settlement layers use the same modern locations.
Agreement between those two markers supplies no independent evidence.
The [location checks](../tests/test_municipal_recoveries.py) use other
settlements as references. The other six unplaced returns with municipal
markers have at most four nearby exact matches in the source district.
Border changes may explain some of these differences.

### Recovering blank labels in Galicia

The [estate comparison](../outputs/coverage/estate_neighbours.csv) checks
the rows immediately before and after a possible match in both books.
A village and a single same-name estate in the same 1921 district must
sum to the neighbouring index entry in both residents and residential
buildings. Names are normalized before comparison. This tests the order
of entries without adding the estate population to the candidate.

Two blank Lwowskie labels now have provisional positions. Each has a
unique population and building match, a unique modern namesake in the
index district and five nearby settlements in the expected district.

| 1921 page and row | Inferred name | People | Buildings | Evidence in index part 3 |
|---|---|---:|---:|---|
| p-057/55 | Cebłów | 902 | 148 | Page 57 follows it with Chłopiatyn. Rows p-057/56 and p-059/23 total 434 people and 81 buildings. |
| p-017/19 | Wołczatycze | 653 | 109 | Page 35 precedes it with Wodniki. Rows p-017/18 and p-018/7 total 863 people and 158 buildings. |

The other neighbour in each case agrees on population but
has a discrepancy in the building count. The original blank labels and
counts remain unchanged in the transcription.

### Municipal totals and component rows

In Czarnków the 3,001 residents assigned to Romanowo Górne by subtraction
match six rural entries together in the municipal index (part 2, page 19).
Five numbered rows on Poznań page 30 had been classified as components
of other places. Three have separate balanced counts that agree exactly
with the index in both population and residential buildings.

| Gazetteer row | Municipality | 1921 residents in index | Buildings in index | Treatment |
|---|---|---:|---:|---|
| 64 | Miłkówka | 87 | 13 | Unread, retained in district total |
| 65 | Nowina | 305 | 38 | Transcription gives 310, retained in district total |
| 71 | Romanowo Dolne | 910 | 143 | Restored |
| 72 | Romanowo Górne | 736 | 125 | Pooled residual, retained in district total |
| 79 | Sokołowo | 465 | 74 | Restored |
| 80 | Stajkowo | 498 | 58 | Restored |

The three restored records account for 1,873 residents. Keeping the remaining
1,128 in the denominator preserves the rural total of 24,172. The individual
religion and nationality counts for those 1,128 people remain uncertain.
The municipal layer retains the published populations separately.

### Checking possible component errors

The [component review](../outputs/coverage/component_index.csv) compares
rows originally attached to a parent with the provisional municipal index.
[The screen](../scripts/component_index.py) finds 66 rows matching a unique
unmarked entry by province, unit type, normalized name, positive population
and residential building count. The ledger preserves source and index
page references. A settlement record number means a row is already mapped.

For each historical district and section, `gap` is the printed population
less the transcription sum. When the subtotal is unique and verified,
there are no calculated residuals and the combined candidate population
fits the gap, `within_gap` is true. This is a screening condition. Other
omissions or OCR errors could explain the same gap. The three restored
Czarnków records have their own reconciliation because the pooled residual
already filled the gap.

Among the other 63 candidates, 44 have numbered labels, fit the printed
subtotal and lack a main entry with the same population and building count.
Of these, 27 have a verified transcription, an exact gazetteer name match
and a municipal marker within 2.5 km. The population by sex, religion and
nationality must also balance. Magdaleniec fails that last check. Both
religion and nationality total 114 against 245 residents.

The [26 restored entries](../config/restored_components.csv) represent
8,100 people in 1921. Seven are from the Pomorze volume and 19 from Poznań.
Their mapped districts agree with the municipal index. Four have another
entry with the same population but a different name and building count.
The distance column measures straight-line separation in EPSG:3035.
Shared underlying sources can contribute to agreement.

Choose **Municipal populations · 1931 → Restored 1921 returns** to see
these 26 units and the three Czarnków cases. Select **Open restored
settlement** to inspect the model values or **View municipal evidence**
to return to the original comparison. The full municipal map includes
unresolved reviews. **District coverage** lists entries without markers.

The [excluded totals](../outputs/coverage/excluded_totals.csv) remain
traceable to the original page and row.

The Warsaw volume's Ojrzeń group includes a calculated 5,000-person
residual assigned to Halinin (p-032, row 21). The transcription gives
5,000 men, zero women and no building counts. The other 39 entries total
3,680, exactly the 1921 figure for Ojrzeń in municipal index part 1,
page 26. The source transcription retains the residual. The model excludes
it from both the settlement allocation and the district denominator.
This leaves the population of Halinin itself unknown. Halinin Nowy and
Halinin Stary retain separate records.

On Kielce page 15, Grodziec rows 14 and 16 agree on 8,192 residents, 502 dwellings, both sex counts and four religion counts. The index confirms both totals (part 1, page 34). Row 14 has complete nationality and religion margins. The model keeps its point under Grodziec instead of Choroń and excludes the second copy, which the geocoder had placed in Olkuski.

Row 18 immediately precedes the Koziegłowy list. It records no dwellings and 2,830 residents, matching the municipal population in part 1, page 39. The five usable component rows include all 343 Jewish residents by religion and total 2,700 people. The model excludes the probable heading and retains the remaining 130 people in the Będzin denominator. Source scans are needed to resolve the damaged lines.

In Lutomiersk, Łódź p-056 ends with a footnote fragment carrying 4,690
people and 546 buildings. Including it brings that page's municipal
counts to exactly 5,267 residents and 614 buildings, matching the index
(part 1, p. 32). Page 057 continues with settlement number eight. Its
rows account for 4,679 people. The differences of 7 men and 4 women also
match the differences of 11 Roman Catholics and 11 Poles. The model
retains those 11 in the county denominator without assigning coordinates.

Białystok p-046 row 64 is a probable municipal heading. It comes after
Berszty settlement 62 and immediately before the Brzostowica Mała list.
The row gives zero buildings and 4,020 people. Brzostowica Mała has
4,021 in the index (part 1, p. 44) and 4,067 in the raw settlement rows,
which include a 140-person row with both sex counts zero. We exclude
the probable heading to avoid double counting. The scan still needs
checking. This decision affects estimated coverage in Grodno county.

Lublin p-086 row 17 is excluded as `municipal_total`. Its 9,415 residents
and 1,117 buildings match the Piotrowice municipality in part 1, page 41.
Numbered settlements follow under the same damaged municipal heading.
The source row remains in the raw gazetteer. Removing the header changes
the coverage denominator without introducing another mapped settlement.


The [reviewed groups](../config/settlement_components.csv) list the
parent page, row, population and number of following records. For 40
groups, the components sum to the parent in every population, sex,
religion and nationality column. The rebuild checks these equalities
and excludes the component rows from both the fit and its denominator.
The original gazetteer files retain all rows.

Two further identifications use the municipal index. Brusy (part 2,
page 71) has 2,260 people, including the 2,248 in the village row.
Drogomyśl (part 2, page 91) has 1,283 people and 152 buildings.
The following two rows sum to the parent's Polish nationality count
but their OCR populations fall nine short. The second row also has
zero sex counts. The model uses the indexed parent and leaves both
child transcriptions unchanged. Nearby Chybie matches the same index
page on 1,376 people and 142 buildings. The municipal points represent
their full historical units. Separate locations for their component
villages remain unresolved.

## 1921 source audit

The [volume counts](../outputs/coverage/source_checks.csv) cover 96,239
records. Components (7,486) are excluded to avoid counting the parent
twice. Another 1,188 have zero or negative population. The
[transcription review list](../outputs/coverage/ocr_review.csv) contains
7,436 missing populations, 1,620 inconsistent sex totals and 351 rows
without a usable religion or nationality breakdown. These are source
records and may include OCR fragments. Their population fields are
unreliable and should not be summed as an estimate of missing residents.

[Six municipalities](../outputs/coverage/index_supported.csv) with unreliable
sex counts have a printed population matching the 1931 index's 1921 count.
Each has an exact GeoNames match in the indexed district, an unambiguous
index match by name, area type, district, region and population, and at
least one breakdown summing exactly to that population. Only exact
breakdowns enter these fits. The original sex counts remain unchanged.
These records add 7,671 people in 1921. District calibration redistributes
estimates among points, so the net gain in the rounded 1931 export is
about 256 people.

## Town calibration experiment

[Results and methods](TOWN_CALIBRATION.md) · [Map of town language differences](../outputs/maps/town_calibration.png)

The experiment compares 115 towns across 51 districts. It preserves mapped
populations and district language totals. Group errors move in different
directions, so these experimental counts remain outside the main atlas.

## Scenario aggregation

The [v2 national table](../data/processed/model_v2_national.csv) sums
the rounded district estimates within each scenario, then takes the
lowest and highest national counts across the three identity scenarios
and the two split variants. The literal baseline is listed separately.
District rounding explains the difference between 31,915,795 in the
exported best totals and 31,915,779 before rounding.

The settlement map includes the literal baseline among six comparisons.
For the combined Russian, Czech and other panel, counts are summed within
each scenario at each point before taking the local minimum and maximum.
Panel headings instead compare totals across the entire mapped area.
Local extremes can occur in different scenarios, so adding the local
minima or maxima can give a wider range than the heading.

## Offline atlas

**Population data** switches the settlement layer between 1931 model
scenarios, the town trial and two 1921 census breakdowns. All views use the
same coordinates. Choosing a different year preserves the map extent.
Use the [gazetteer guide](skorowidz1921.md) for the categories printed
in each volume.

| 1921 breakdown | Eligible mapped records | Distinct points | Residents |
|---|---:|---:|---:|
| Declared nationality | <!--coverage:nationality-->65,632 | 43,315 | 22,730,452<!--/--> |
| Religion | <!--coverage:religion-->65,857 | 43,423 | 22,781,464<!--/--> |

Each breakdown independently requires nonnegative transcribed counts
summing exactly to the recorded population. The underlying gazetteer
includes OCR corrections and some reconstructed cells. The arithmetic
check cannot establish accuracy. Counts are limited to historical rows
in the mapped export. City and municipal aggregates created for 1931
are excluded. No missing population is spread over surviving points.

A dash in a table marks a category without a separate count. Single-group
views omit points where any eligible record lacks that category. In the
pie view, read small shares with the original volume definitions in mind.
Some groups appear under Other in particular volumes. The scenarios
and district layers apply to 1931 only. A change between 1921 and 1931
can reflect different questions, geographic coverage and modeling choices.

For example, find **Тучин** and compare the Jewish categories at Tuczyn.
The 1921 return has 2,157 people by nationality and 2,159 by religion
among 2,943 residents. The two counts overlap.

Download [settlements.html](../outputs/maps/settlements.html) and open it
in a current browser supporting gzip DecompressionStream. Search accepts
unaccented names. Choose a group and scenario to recolor the map by share.
Single-group settlement points and district estimates use five equal share bands.

On **Settlement points**, choose **Dot size → Equal size** to give every
location the same radius at the current zoom. Choose **Dot colour →
Multiple groups · pie charts** to see several groups together. Both
settings work independently. All ten groups start selected. Uncheck
groups to combine their shares in grey. Each slice uses the full
population at that location under the selected scenario. Zoom in to
read small slices or select a point for the counts and percentages.
The group choices survive layer switches within the current session.

Run `python tests/atlas_modes.py` with Playwright and Chromium installed
to check these controls against the generated file.


Choose **View district** from an individual record to see the whole
district, including people without a mapped point. Search the district
layers by district or region. The panel reports the available census
margins and whether Table 12 supplies detailed language totals.

**District coverage** compares the best estimate represented by points
with the district best estimate. The breaks at 70%, 85%, 95% and 99%
highlight gaps near full coverage. The default includes municipal seats, city centres and city remainders. Coverage does not measure positional accuracy or confidence
in the estimated identities. White areas lack a district estimate.

The atlas uses EPSG:3035 with no external tile service. District geometry
is simplified by 60 metres for display. Use the GIS package for analysis.

In all, <!--coverage:records-->66,293<!--/--> records occupy <!--coverage:points-->43,823<!--/--> distinct coordinate pairs. Shared points
show summed counts by default. Select an individual record from the
point menu or the search results to inspect it separately. By default, marker size
represents population with a cap for legibility. The numbers distinguish
rows in this export and may change after a rebuild. The queue retains unresolved records with missing names. Coincident coordinates can reflect
geocoding limitations. The atlas cannot resolve those locations further.

### Dzisna settlements transferred to Brasławski

The [Brasław audit](../outputs/coverage/braslaw_review.csv) compares 1921 returns against the 15 rural municipalities in the later index (part 1, pages 46–47). Seven municipalities appear under Dzisna in the gazetteer. The audit uses the northern Leonpol near the Dvina and treats the OCR label PFrzebrodzie as Przebrodzie. Druja town has a separate 1921 entry. It uses Druja as its reference seat.

The search considers villages and small towns with a unique normalized name of at least four letters in the later district. It removes competing source claims except for the consecutive Koziany town and village. Within 16 km of each seat, it counts how many of the five closest distinct candidate places share the historical municipality and lie within 7 km. The preliminary screen accepts seats, three neighbours within a 12 km seat radius or four within 15 km. The neighbours are other proposed name matches and may share errors.

The `adopted` column identifies the 62 reviewed decisions covering 10,442 residents. These include 19 previously unresolved returns for 2,404 people. The remainder had earlier points more than 10 km away. A blank previous district means no accepted old point or no unique containing polygon. The original source district remains Dzisna. On the map the returns belong to Brasławski.

The [municipal population audit](../outputs/coverage/braslaw_municipalities.csv) separates people on mapped 1921 returns inside the district, people mapped elsewhere and people in the geocoding queue. It groups by the recorded municipality, combining the Druja town entry with Druja. The signed residual subtracts those three amounts from the later index's 1921 population. It can reflect boundary changes, damaged records and omitted or duplicated entries. It cannot be treated as an additional population to map. The review column counts flagged rows without summing their unreliable populations. The table excludes other origins such as Czeress that also contribute points to Brasławski.

The Miory return for Maciuki was withheld because an earlier Czeress return already uses that reference. The review required at least four nearby matches except for Ikaźń and Koziany. Ikaźń has a sequence of estate, colony and town labels. Only the town is added. Koziany village uses a proxy at the town and the two populations remain separate. The [review log](../config/reviewed_gazetteer.csv) gives each reason. In the original Brasław district, 70 of 71 screened places with exact earlier matches lie within 1 km of those coordinates. Their median offset is 99 m. These comparisons measure agreement between sources and cannot establish the accuracy of transfers across the boundary.

## District coverage

The **Coverage measure** selector separates population represented at settlement level from population assigned to a broader area. All percentages use the central district population as denominator. The national figures below weight districts by that population.

| Measure | National share | Interpretation |
|---|---:|---|
| All mapped points | <!--coverage:coverage-->94.81%<!--/--> | Includes municipal seats, city centres and city remainders |
| Settlement records | <!--coverage:local_pct-->85.33%<!--/--> | Excludes those three aggregate categories |
| Settlements excluding proxies | <!--coverage:nonproxy_pct-->85.15%<!--/--> | Also excludes records explicitly labelled as estate, merged village or shared place proxies |

**People without a mapped point** shows the positive difference between the central district estimate and all mapped points. A darker district has more people unrepresented. The breaks are 1,000, 5,000, 10,000 and 20,000 people. Rounding excesses display as zero. This measure estimates missing population in 1931. The geocoding queue counts individual returns from 1921.

The district CSV and GeoPackage include the four components in `settlement_pop`, `seat_pop`, `centre_pop` and `city_remainder`. The `proxy_pop` column is a subset of settlement population. Shared coordinates and uncertain matches can remain even after removing labelled proxies.

The [district denominator audit](../outputs/coverage/denominators.csv)
records cases where the gazetteer reconstruction fell below 80% of
the population inferred from regional growth or below 90% of the indexed
1921 district population. The latter threshold flags large shortfalls
when the regional estimate alone would leave the reconstruction in use.
If the index fails validation, only the first trigger applies regional
growth. The second keeps the gazetteer denominator. Rapid growth around
Warsaw made the regional estimate particularly unreliable.

For these cases, the model uses the 1932 municipal index when the district
and region match uniquely, both years pass index checks, the municipality
count agrees, and the 1921 district total equals the sum of its municipalities
and covers the located population. The 1931 sum must be within 1% of the
harmonised population. This tolerance is a modelling choice. Similar totals
do not establish identical 1932 and 1934 boundaries.

In Zawierciański the additional matches raised the reconstructed 1921
population from about 89,455 to 93,722. This crossed the regional threshold
of about 90,574. Dropping the checked index at that point would have
reported 95.31% coverage despite locating only 89,324 of the 111,418
residents in the index. The second check retains the indexed denominator.
The 10% shortfall is a modelling choice. The [threshold comparison](../outputs/coverage/thresholds.csv)
varies the minimum gazetteer share of the checked index from zero (regional
check alone) through 80%, 85%, 90%, 95% and 100%. It reports the percentage
of 1921 residents located, before the 1931 fit, only for districts affected
by at least one setting. Municipal seats and city substitutes are excluded.
The 85% and 90% settings both change Brasławski, Wilejski and Zawierciański
in this review. A 95% threshold would change 22 districts. Different
boundaries can also affect the ratios, so the results measure sensitivity
to the threshold, not the accuracy of the predicted population.

The following table describes the initial introduction of the regional check.

| District | Earlier mapped share | Revised share |
|---|---:|---:|
| Warszawski | 55.28% | 87.02% |
| Poznań city | 78.69% | 98.06% |
| Łódzki | 73.88% | 92.61% |
| Zawierciański | 55.87% | 56.78% |

Oszmiański also passed this preliminary check, but its final estimates
come from gmina seats. Only the four districts above changed in the
export. The mapped best estimate rose by about 182,707 people to 92.82%
of the national estimate. The number of points stayed constant. A stricter
0.5% threshold would retain all four districts. Gdynia and Grudziądz
differ by over 6% and still use regional growth.

## City remainders

The [1931 short returns](../research/short1931/districts.csv) identify
city-only districts. Where a city's modeled population exceeds its
mapped points by more than their combined rounding allowance (0.05 per
exported group cell), a single outlined marker represents the balance.
The position is an arbitrary interior point of the 1934 polygon. Turn
off **Include city remainders** to hide these markers and search results.
The all-points coverage measure includes them even when the markers are hidden. The [coverage table](../outputs/coverage/districts.csv)
reports their population in `city_remainder` and the percentage covered by
all other points in `before_remainder_pct`.

For each group in each scenario, the model subtracts the estimated
localities from the city total. If localities exceed the total, their
counts for that group are proportionally reduced to the city limit.
Largest remainders preserve tenths. The 15 balances contribute <!--coverage:balance_pop-->73,088<!--/-->
people in the central estimate. Coverage rises from <!--coverage:before-->94.58%<!--/--> to <!--coverage:coverage-->94.81%<!--/-->
with no new evidence about neighbourhoods.

Gdynia illustrates the limit. The short return on page 537 gives
33,217 residents, while the municipal index (part 2, Table 1, page 9)
gives 30,210. The model retains the short return as its base. Its
rounded group totals sum to 33,216. The three historical points cover
8.43%, leaving 30,414 people represented only at city level. The
discrepancy between publications remains unresolved.

## Będzin district split

The 1921 Będzin search area now includes Zawierciański and Sosnowiec
alongside Będziński. The previous name-based search missed the northern
part of the historical district. The [reviewed corrections](../config/district_coordinates.csv)
retain the previous GeoNames IDs and names. Each replacement matches
the normalized printed name and lies inside the Zawierciański polygon.
Coordinates are from GeoNames cities500 (CC BY 4.0 via geonamescache 3.0.2).
These are settlement reference points, subject to historical name and
boundary uncertainty.

The 15 corrected records account for 17,177 people in 1921. Seven had
no coordinates. Eight had other matches, including four in areas where
gmina aggregates had replaced settlement points. The resulting net gain
is 11 settlement records. Zawierciański now has 107 points and its mapped
share rose from 56.78% to 72.19%. The national mapped share reached 92.90%.
Review the remaining Będzin records with the full GeoNames dump, especially
Myszków Nowy and Myszków Stary, whose separate locations remain uncertain.

## District assignment review

The [district review list](../outputs/coverage/district_review.csv) compares
8,504 mapped records matched to the municipal index by region, section,
normalized name and 1921 population. Of these, 644 district labels differ.
The list includes spelling differences, administrative changes and possible
homonyms. Each record number points to the current atlas export.

The Konstantynów search now covers both Biała Podlaska and Siedlce.
Łosice matches the Siedlce index town with 3,888 residents. Przesmyki
is inferred from the gmina name and a one-letter OCR discrepancy in
the village name. Wadowice's Sułkowice matches 2,037 residents in the
index, while the Myślenice namesake has 3,229. Sucha village and estate
use the same reference point near Białobrzegi. The historical estate's
precise location is uncertain. Wysoka remains under review because two
municipalities in the Rzeszów index carry that name.

### Review priorities

The district review now reports distance in kilometres from each
point to the polygon corresponding to its index district, using EPSG:3035.
A point inside that polygon has distance zero. Of 644 disagreements,
249 are more than 3 km outside and flagged `check_location`. Another
282 are closer, 111 match regional spelling variants, one is a separate
city district and one has no unique reference polygon. The 3 km screen
prioritizes checks. It does not establish a boundary or validate a point.

In Żegocin, Ochodza and Orzeszkowo, village and estate records now share
a GeoNames reference point inside the index district. Each corrected
record matched the indexed name and retrospective 1921 population.
The source populations remain separate. The exact locations of historical
estate buildings are unknown. Nowydwór in Grudziądz still needs review
because its candidate point is already assigned to a differently named
village. No automatic relocation follows from the distance screen.

## GIS package

Open [interwar_poland.gpkg](../outputs/interwar_poland.gpkg) in QGIS.
All spatial layers use ETRS89 / LAEA Europe (EPSG:3035) in metres.
The file contains seven spatial layers and 44 attribute tables.

| Layer | Contents | How to use it |
|---|---|---|
| growth_collisions | Competing claims for 59 growth rates | Join on `index_row`. The `decision` column applies to the growth rate only. |
| settlement_municipal | Rural settlements and manors linked to index markers | Join `record` to settlements and `index_row` to the municipal index. Compare marker positions using `offset_m`. |
| subtraction_review | 174 entries calculated by subtraction | Join mapped entries by `record`. The atlas lists other rows without population counts in the same source group. |
| estate_neighbours | Village and estate sums for adjacent entries | Use `vol`, `page` and `row` to find the candidate. The totals describe its neighbour. |
| area_identity | 2,970 rows | Join on `powiat` and select one `area` and `scenario` before aggregating. |
| regional_table11 | 245 rows | Join on `powiat` and filter by area. See [religion source checks](REGIONAL_TABLE11.md). |
| regional_table12, regional_table12_changes, regional_table12_trial | 192 rows, 30 proposed changes, 100 group estimates | Join on `powiat` and select one area. See [regional source checks](REGIONAL_TABLE12.md). |
| wilno_table12, wilno_table12_changes, wilno_table12_trial | 20 rows, 13 proposed changes, 80 group estimates | Join on `powiat`. Compare [Wilno language counts and sensitivity](../research/wilno/README.md#table-12-reconstruction) separately from the main scenarios. |
| shared_relocations | 164 provisional relocations | Join on `qid` for settlement records marked `shared relocation`. The table retains earlier coordinates and neighborhood checks. |
| register_ocr | 299 provisional locations | Join `settlements.prng_record` to `register_ocr.record` to inspect register evidence. |
| ordered_villages | 34 provisional village locations | Join on `qid` for settlement records marked `ordered village`. Inspect the neighboring labels, name edits and distances. |
| ocr_villages | 316 provisional matches | Join by `qid` on settlement records with quality `OCR village` to inspect names, distances and reference points. |
| language_holdout | 337 comparisons | Join by `powiat` and filter on `language` for urban predictions and errors. |
| urban_polish_holdout | 217 districts | Join by `powiat` for published and predicted urban Polish shares and signed errors. |
| settlements | <!--coverage:records-->66,293<!--/--> point records | Filter on `point_type` to separate settlements, gmina seats, city centres and city remainders. `record` links to the atlas and district review. `records_here` counts coincident points. |
| districts | 261 model areas | Join by `powiat`. Compare `best_pop` with `mapped` and `mapped_pct`. Urban benchmark columns are empty outside the evaluation sample. |
| silesia | 322 municipal seats | Compare 1910 language counts, 1921 votes and 1930 election counts separately. See the [plebiscite](plebiscite1921.md) and [election](sejm_slaski1930.md) notes for definitions. |
| municipal_points | 12,599 provisional municipal returns | Join to municipal_index on index_row. [Approximate locations](gmin1931.md) may overlap. |
| wilno_reference, wilno_1921_review, wilno_municipalities | Wilno reference points, historical leads and municipal seats | Keep these overlapping layers separate from the population estimates. |

Use `group_codes` for field suffixes. For example, `best_ukr` is the
estimated Ukrainian count including Ruthenians. Divide by `best_pop`
for a share in that scenario. The point and district layers represent
overlapping populations. Adding them would count people twice.
The district layer combines four Warsaw polygons under the model key
ŚRÓDMIEJSKO-WARSZAWSKI. Frysztacki has no model estimate and is excluded
from that layer. The original 265 rows remain in `district_base`.

The other tables include national results, the 1897 language data and
East Slavic split assumptions, the municipal index, census tables 10–12,
three review queues and source notes. Original geographic units and
verification flags are retained. The 1897 governorate totals overlap
district records. The 1931 OCR tables include unverified rows, area
subtotals and both sexes alongside male and female counts. Filter these
before aggregation. See [model methods](model_v0.md) for scenario definitions.

## District fit checks

The [margin audit](../outputs/validation/district_margins.csv) records the
largest absolute differences in people between each full-precision fit
and the harmonised census margins, after scaling each margin to the
district population. The language check combines the four categories
reported together in the district source. These numerical checks measure
consistency with model inputs. They cannot establish historical accuracy.

For the 47 districts with both area margins, the model uses religion counts
to set the urban population. If the language split implies a different
urban population, iterative proportional fitting balances the two area
rows against the district language totals. This preserves the area by
language odds ratios and replaces separate rescaling of each row. Each
religion by language fit must then reproduce both margins within 0.001
person. An unsuccessful fit stops the build. The output CSV rounds
individual estimates, so those checks apply before export.

## 1931 regional source inventory

The [inventory](../outputs/coverage/census1931_sources.csv) counts OCR
pages classified as Tables 10–12 and pages containing extracted blocks.
A block can be incomplete or unverified. The seed columns name the
religion rows used by the model after filtering. The district counts
include cities assigned to each model region. Warsaw city has no regional
volume in this inventory. Five regional volumes have no saved OCR here
(Kraków, Lublin, Warsaw province, Łódź and Silesia).

For Kielce, page 58 is the whole region. Its heading reads “Mlasta i
wieś” in OCR and the population of 2,935,697 agrees with the district
sum. Page 60 is towns over 20,000. The original classification put both
in the countryside. Pages 59 and 61 still lack usable town and rural
breakdowns. German and Hebrew counts in the page 58 total row disagree
with the district data, so that row remains excluded.

Kielce now uses the Greek Catholic, Orthodox, Jewish and other Christian
rows. The incomplete Protestant and residual religion rows and the
unusable Roman Catholic breakdown leave too little evidence to infer
the regional distribution of smaller languages. Those components retain
their configured defaults. Only Kielce district estimates changed in
this correction. The largest national best-estimate shift was a decrease
of 1,146 in the Jewish estimate. The censuses do not directly measure
the reconstructed identities.

## Wołyń Table 10 correction

The combined Jewish religion row on page 53 sums to 124,030 urban
residents. Adding 83,762 rural residents gives 207,792, matching the
district religion totals. The male counts disagree in two columns, so
the urban and all-area sex breakdowns remain blank. The rural Roman
Catholic row would exceed the Hebrew language margin and remains excluded.

Relative to the preceding Kielce revision, 67 district and group estimates
changed, all in Wołyń. The national best estimate for Jewish identity fell
by 965 and the Polish estimate rose by 598. These changes reflect the
model's use of the new language breakdown. The district religion totals
verify the combined count only.
