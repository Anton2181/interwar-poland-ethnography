# Polish place names and incorporated settlements

[Crosswalk](../config/prng_coordinates.csv) · [Held-out locations, largest differences first](../outputs/validation/prng_offsets.csv)

The 1 January 2026 Polish geographic names register (PRNG, GUGiK) provides
modern point locations. The project selects coordinates from
[Atlas Nazw Miejscowości](https://github.com/rkarwacki/atlasnazw/tree/6619fdea2d3314d309a1cca5a926ac1add31c4fe),
which derives cities and villages from [Polish geonames v0.4.0](https://github.com/mbroton/polish-geonames)
and the remaining categories directly from GUGiK. These data are available
under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
The crosswalk adds historical row identifiers, geographic checks and spelling
corrections. Its record key gives the file stem and zero-based array position
in this snapshot. No modern population enters the reconstruction.

## Interpretation

382 provisional matches use a unique normalized historical name of at least
five letters within a municipality and a single register candidate within
25 km of its median anchor position. At least four distinct anchors are
required. The candidate must be within 12 km of that median, more than
350 m from known points, and within 7 km of its three nearest anchors.
All three must agree on historical municipality and 1934 district.
A register record claimed by multiple candidates is excluded.

Of 444 matches recovered when withholding a sample of existing exact
locations, 405 fall within one kilometre. Median separation is 180 m.
Seven discrepancies exceed 25 km, led by Annówka in Łódź county.
Check both gazetteers for homonyms before accepting either position.
The comparison covers only successful matches and the existing locations
can themselves be wrong. It cannot establish a 91% probability of accuracy
for previously unresolved places.

Agreement varies considerably by the modern register category.
In the atlas, select a PRNG point to see its modern type and 1921 page and row.

| Modern location | Within 1 km | Recovered | Median distance |
|---|---:|---:|---:|
| Village | 381 | 413 | 161 m |
| Part of a village | 16 | 20 | 505 m |
| Part of a city | 8 | 9 | 500 m |
| Hamlet | 0 | 2 | 8,498 m |

The last two categories have too few comparisons to estimate reliability.
The weaker agreement for village parts deserves particular attention
when interpreting small-scale maps.

Four manually reviewed Będzin county entries use modern city parts.
Kromołów matches both the municipality and the town on page 15.
Glinice belongs to the Łagisza cluster on page 16. Laski and Krasowa
share the Gołonóg prefix and appear together on page 18.
The coordinates approximate those historical localities. The comparison
above does not test these four decisions. Dębniki remains unresolved
because the nearby namesake lies well away from Łagisza.

Nine further manual matches in Warszawa county cover 2,361 residents.
Pages 199 and 201 give Łapigrosz, Łomianki Górne and Ruskowy Bród.
Page 203 pairs Kosewo with Kosewo Cegielnia (modern Cegielnia-Kosewo)
and lists Brody separately. Page 205 gives Kąck and Wielgolas Duchnowski.
Pages 206–207 give Borków and Radość. The latter uses the resort name
because its parenthetical name Zbójna Góra has two candidates. All nine
are inside the historical district. These matches use the original OCR
labels and surrounding municipalities. The modern location is approximate.

## Irena and Solec

Irena in Puławy county lies between Dęblin and Kleszczówka on page 100. The settlement's 4,063 residents are separate from the Dęblin village return. The register identifies Irena as a city part at 51.56079° N, 21.85701° E. All 22 municipal returns sum to 11,256 people, matching the municipal index, part 1 page 41. The OCR dwelling count is inconsistent with the index.

Solec nad Wisłą follows three Przedmieście entries in the Solec municipality in Iłża county on page 37. The six records sum to 4,235 residents and 649 dwellings. The unnamed municipal index row between Skarżysko Kościelne and Styków on page 35 gives 4,235 residents and 648 dwellings. The place name and position use the register. The index transcription remains unchanged.

## Będzin county and Świder

The [manual review list](../config/prng_review.csv) pins census rows to register identifiers. The additional 22 records cover 7,719 residents. Seven Gołonóg colonies on Kielce page 18 use modern city parts near Gołonóg. They include Babia Ława, Działki, Dziewiąty, Piekło, Podlesie, Trzydziesty and Tworzeń. Starawieś has several possible modern namesakes and remains unresolved. Ciszówka, Leśniów and Pohulanka also use city parts. Eleven villages or colonies use the register in Zawierciański. The Warsaw county return before Świdry Wielkie on page 200 uses Świder, a modern part of Otwock.

The separate [gazetteer review](../config/reviewed_gazetteer.csv) adds Łutowiec and corrects eight earlier fuzzy matches in Niegowa. The Tomiszowice estate shares the village position. All nine returns use the normalized village name in Zawierciański.

## Matching the municipal index

108 additional places have the same 1921 population in the gazetteer
and the 1931 municipal index, covering 28,044 residents. The match
requires the same province and section. Either the normalized name
agrees or both building counts agree at five or more and the name
similarity reaches 60%. The index candidate and register position must
be unique after screening. At least three of the nearest five anchors
must agree on both counties and the volume. The fifth must lie within
14 km and the nearest must be over 300 m away.

The exception is Dobrzyń nad Drwęcą, on the historical boundary.
Gazetteer page 167 row 21 and index part 1 page 29 agree on the town
name, 4,085 residents and 360 buildings. The modern register includes
separate Dobrzyń and Golub city parts. We use Dobrzyń inside Rypiński.
Zabłocie in Żywiec county matches on name and 3,654 people. The building
counts differ (4,554 in the transcription and 455 in the index).

The [held-out comparison](../outputs/validation/prng_index_offsets.csv)
recovered 743 known points. Of these, 681 were within 1 km, including
554 of 602 rural municipalities, 36 of 38 towns and 91 of 103 estates.
Four disagreements exceed 25 km. The crosswalk distinguishes 47 town or
municipality matches from 61 estate proxies. The latter locate a modern
place of the same name. The exact manor site remains unknown.

## Correction to the spatial join

Three extra rows from overlapping district polygons shifted the alignment
of a second projection with the register index. The earlier screening used
incorrect distances for some candidates. The revised code excludes records
with multiple district intersections and reads each position directly
from its own projected geometry. The [withdrawal log](../outputs/validation/prng_withdrawn.csv)
lists nine matches returned to the queue and nine provisional moves
reverted to the original locations. Its identifiers are for audit only.
The corrected run retains 85 earlier matches and 85 earlier relocations.

## Reproduction

Run from the project root with the usual Python environment. The script
checks both SHA-256 hashes and parses the arrays as JSON without executing
the downloaded scripts. The main rebuild uses the saved crosswalk offline.

```sh
dir=$(mktemp -d)
base=https://raw.githubusercontent.com/rkarwacki/atlasnazw/6619fdea2d3314d309a1cca5a926ac1add31c4fe
for file in places-poland.js places-poland-parts.js
do
    curl -fsSL "$base/$file" -o "$dir/$file"
done
python scripts/prng_places.py "$dir"
python scripts/rebuild.py
```

## Distant namesakes

The [relocation review](../config/prng_relocations.csv) records a separate
pass over already mapped places. The comparison above retains the original
coordinates so the changes cannot improve their own benchmark.

A candidate first had to lie over 15 km from the median location of the
municipality's anchors. After withholding those outliers, the same name
and neighbour checks produced 441 proposals. We required at least eight
remaining anchors, a new position within 7 km of their median, an old
position over 15 km from it, and a move over 15 km. A same-name Wikidata
point from Geomelon also had to fall within 500 m of the register point.
These are screening thresholds. The two modern sources may share data
and neither establishes where the village centre stood in 1921.

The 126 accepted moves represent 10,262 residents in 1921. Of these places,
80 cross a 1934 district boundary. For example, Augustynów in Grzybki
moves from Kolski to Turecki. The two modern sources differ by 106 m
there. The former classification was an exact name match. Across all
126 moves, 18 were exact matches, 24 were classified as good and 84 as
fuzzy. The median shift is 26.6 km.

Filter on `accepted` before using this table. The other 315 proposals
remain unapplied. The fields `x_actual` and `y_actual` give the earlier
EPSG:3035 position. The fields `lat` and `lon` give the proposed PRNG
position in WGS84. The supporting Wikidata identifier is stored in
`support_qid`. Source population, page and row remain unchanged.

## Additional village and colony locations from OCR

[Crosswalk](../config/register_ocr.csv) · [Held-out point comparisons](../outputs/validation/register_ocr_offsets.csv)

This pass places 237 village and 62 colony records with 19,988 residents
in the 1921 census. Of the 299 positions, 138 are now registered as parts
of villages and 20 as parts of cities. Blizna, for example, has 964 people
on page 36, row 17 of the Łódź volume. Its modern position is part of a city.
Search for `PRNG OCR` in the atlas or select that quality in the GIS package.
The location panel shows the source text and nearby evidence. Searching
for the OCR spelling Dziamniki also finds modern Dziarniki.

The search uses the 2026 register snapshot above and the same spatial
checks as the [Wikidata OCR pass](PROJECT.md#village-names-recovered-from-ocr).
Only previously unplaced records are eligible. Of the villages, 199 have
an exact normalised name or OCR match and 38 have one edit. We require
an exact match and agreement from at least four of five neighbouring
points for colonies because these can share names with parent villages.
The spatial checks reject a register candidate within 350 m of an
already placed point. The crosswalk retains both historical text fields
and modern register identifiers. Village, colony and hamlet labels in
the two sources describe different dates.

### Comparison with previously located places

Withhold every fifth source index among eligible exact matches. Of 3,937
villages and 701 colonies in the resulting sample, 943 villages and
58 colonies pass the search. Earlier coordinates are comparison points
and can be wrong. The sample is restricted to places that already had
exact matches. It cannot measure accuracy for unresolved places directly.

| Modern register type | Added | Recovered in check | Within 1 km | Median offset |
|---|---:|---:|---:|---:|
| Village | 96 | 929 | 834 | 228 m |
| Part of village | 138 | 38 | 28 | 496 m |
| Part of city | 20 | 23 | 19 | 494 m |
| Hamlet | 38 | 9 | 2 | 1,385 m |
| Settlement (osada) | 7 | 1 | 1 | 522 m |
| City | 0 | 1 | 1 | 140 m |

Only two of nine comparable hamlet locations fall within one kilometre
of the previous coordinates. The atlas marks them with a separate warning.
The largest offset in the whole check exceeds 42 km. All additions are
provisional and should be checked against contemporary maps for local use.

Run `python scripts/register_ocr.py DIRECTORY` with both source files
described above to regenerate the two tables. Run it after the Wikidata
OCR pass. The standard rebuild uses the frozen register matches.

### GIS links

In the GIS package, `settlements.prng_record` gives the register key for
all 928 placements based on PRNG. Match it to the `record` column in
`register_ocr`, `prng_coordinates` or the accepted rows of `prng_relocations`.
The key includes the snapshot filename and array position. The separate
numeric `settlements.record` field identifies the row in this atlas build.
Paste a register key such as `places-poland-parts:26954` into the settlement search to find the corresponding atlas record.

## Checking district corrections against the register

The [register checks](../config/relocation_register.csv) cover 23 corrections to points previously placed outside the indexed district. These are separate from the earlier distant namesake review. The normalized name, 1921 population and dwelling count agree with an unmarked municipal index entry. The old point was more than 3 km outside the indexed polygon. A unique matching Wikidata place in that district lies over 5 km from the old point and more than 350 m from any mapped location in the previous build. At least four of the five nearest distinct exact matches share the historical volume and district, and all five are within 12 km.

For each of these 23 places a same-name register point in the indexed district is within 500 m of the Wikidata point. The register supports the modern location. It cannot confirm historical estate boundaries. Okoniny is a rural municipality. The other 22 records use the same-name village as an estate proxy.

The table preserves the pre-correction distances. Join it to the [reviewed gazetteer](../config/reviewed_gazetteer.csv) by volume, page, row and Wikidata ID. The register coordinates `x` and `y` use EPSG:3035. The `distance` column gives metres from the register point to the adopted Wikidata coordinate. The register identifier `record_pr` follows the snapshot convention above. The old point’s distance from the indexed polygon is `boundary_km`, and the displacement to the adopted point is `shift_km`.

## Rural municipal locations

The [municipal crosswalk](../config/municipal_prng.csv) provides 650 additional
points for provisional municipal populations totalling 748,171 people.
To regenerate it, run `python scripts/municipal_prng.py DIRECTORY` with
both pinned JavaScript files in DIRECTORY. The standard rebuild reads the
checked-in crosswalk.

The screen selects populated rural rows lacking a unique Wikidata match
after applying the regional seat lists. It requires a normalized name of at
least five characters, unique among these and all other populated rural rows
in the province and district. A single modern register entry must match
within the same 1934 district and province. Named parts count as competing
matches, but only standalone villages and cities qualify as candidates.
These points indicate namesakes. The administrative seat could be elsewhere.

The [distance check](../outputs/validation/municipal_prng.csv) applies the
same screen to 5,615 existing unique Wikidata matches, without using their
coordinates to select the register point. The median separation is 409 m.
Ten pairs differ by more than 5 km, including Łętownia in Myślenicki and
Konopnica in Lubelski. The file sorts the largest discrepancies first.
Both sources can select the same wrong namesake. Agreement measures
consistency between modern sources and cannot establish historical accuracy.
The comparison preserves the original identifiers for review.

### Reviewing distances over 5 km

The [reviewed offsets](../config/municipal_offsets.csv) move ten municipal
markers representing 26,594 residents in the provisional 1931 index. Each
PRNG point lies within 1 km of a mapped 1921 namesake classified as an exact
match in the same district. Its original Wikidata candidate lies more than
5 km from that namesake. Eight cases also have a single same-name record
matching the index's 1921 population.

For Konopnica and Nieborów the index covers several settlements. All exact
same-name records in each district share one location. Excluding those names,
four of the five nearest distinct exact locations in each district have the
expected 1921 municipality at the register point. At the Wikidata point the
counts are zero for Konopnica and two for Nieborów.

The register regeneration script checks these ten approved rows against the
current settlement export. The normal rebuild uses the reviewed links.
The municipal map gives the previous identifier and distance in the location
note. The settlement map and population model are unchanged. Agreement with
a mapped namesake does not verify the historical seat.
