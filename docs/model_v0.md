# Model v0: religion-anchored reallocation at powiat level (1931)

Status: **provisional**. This is the first end-to-end version, built to test the
pipeline and to show where the uncertainty sits. Its parameters are explicit
assumptions in `config/scenarios.yaml`; none has been calibrated yet.

## Inputs

* **Boundaries**: 265 powiats in the administrative state of 1 Oct 1934, from
  the Kiljański *Interwar Poland database*
  (github.com/jjkiljanski/interwar_poland_database_website, MIT licence),
  copied to `data/raw/external/kiljanski_interwar_db/`.
  - Fryštát (Zaolzie, annexed 1938) has a polygon but no 1931 data.
* **1931 margins per powiat**: religion and mother tongue totals from the same
  database (`1931-religion`, `1931-ethnicity`).
  - The database built them from the voivodeship volumes (state of 1933-01-01
    and 1934-08-01) and harmonised them to 1934-10-01 in proportion to area.
  - National sums reproduce the published totals. Polish is 21,993,444, Yiddish
    2,489,034, Hebrew 243,539, Belarusian 989,852, German 740,992, Jewish by
    religion 3,113,933, total 31,915,779. Ukrainian is 75 short of 3,221,975.
  - The database merges two things: the Protestant churches into one
    category, and tutejszy, Lithuanian and Czech into "Other". Until our own
    OCR of Tabl. 11/12 replaces it, "Other" is split by voivodeship using
    `other_language_split` (Polesie: tutejszy; Wilno region: mostly
    Lithuanian; Volhynia: Czech).
* **1921 nationality and religion per powiat** are in the base table too, for
  the 1921/1931 comparison (not used by v0). The database moved the 1921
  figures onto the 1934 powiats, apparently in proportion to area: a city
  county created after 1921 gets only its area's share and its surrounding
  powiat the rest (pop21: Białystok city 2,647 against about 76,800 in the
  1921 census, Białystok county 184,107 against 140,078 in 1931; likewise
  Radom, Częstochowa, Sosnowiec, Gniezno, Inowrocław, Gdynia, the Warsaw
  districts). Use the 1921 columns for such a city only summed with its
  surrounding powiat. Silesia and the Wilno land have no 1921 figures (not
  in the 1921 census). The 1921 locality gazetteer gives the cities' true
  1921 figures.

Built by `scripts/build_base_table.py` → `data/processed/powiat_base_1931.csv`
and `data/processed/powiats_1934.gpkg`.

## Method (`scripts/model_v0.py`)

1. **Cross-table estimate.** The 1931 census published religion × mother
   tongue only per voivodeship (Tabl. 10, split into towns and countryside),
   never per powiat. For each powiat, v0 therefore estimates the
   7 × 12 religion × language table from the two margins. It uses iterative
   proportional fitting from a plausibility seed (`SEED` in the script).
   - **v1** replaces the seed with the voivodeship Tabl. 10 cross-tables,
     separately for towns and countryside. These are now being OCR'd. That
     change matters most for the Polish-speaking Greek Catholic and Orthodox
     cells, which carry most of the disputed population.
2. **Identity assignment.** Each religion × language cell is split between
   identity groups by scenario shares. Main rules:
   - Jews by religion are Jews, whatever language they declared. The
     exception is `polish_max`, which treats Polish-speaking Jews as Poles.
   - Greek Catholics declaring Polish, and Orthodox declaring Polish or
     Russian, are partly reassigned to the local East Slavic group. That
     group is Ukrainian or Belarusian by powiat (`eslav_ukr_share`).
   - Roman Catholics declaring Ukrainian or Ruthenian ("latynnyky") and Roman
     Catholics declaring Belarusian are split between Poles and that group.
   - A share of Roman Catholics declaring Polish is reassigned in three
     zones: the Belarusian-Catholic zone (to Belarusians), the Lithuanian
     zone (to Lithuanians) and Prussian Upper Silesia (to Germans).
   - Evangelicals declaring a non-German language in the eastern
     German-colonist voivodeships are partly reassigned to Germans. The EWZ
     1939–41 resettlement counts exceed the census German-speakers there.
   - Tutejszy stay "Polesians" except in `minority_max`. There they go to
     Ukrainians or Belarusians by dialect zone.
3. **Scenarios.**
   - `literal`: mother tongue as published, reproducing the census.
   - `polish_max`, `best`, `minority_max`: the three interpretations.
   - `best_split_low`, `best_split_high` (v1): `best` with the Ukrainian
     share of each Polesie/Podlasie powiat's East Slavs set to the 1921
     figure or to the 1897 figure (`config/eslav_split.csv`, written by
     `scripts/calibrate_eslav_split.py`; `best` uses their mean). The two
     censuses classified the same people differently (Brzeski: 5 % vs 98 %
     Ukrainian), so this is a classification range, not a sampling error.
     See `docs/sources_and_parameters.md`.
   - Each group's range is the min/max over `polish_max`, `best`,
     `minority_max` and the two split variants.

## v1: Tabl. 10 seeds (in progress)

`python scripts/model_v0.py --tabl10` replaces the plausibility seed, row by
row, with the voivodeship religion × mother-tongue table (Tabl. 10, all
areas), wherever that table has been OCR'd and passed its checks
(`scripts/assemble_tabl10.py`). Outputs go to `model_v1_*`.

Volumes assembled so far:

| volume | Tabl. 10 | check against the district dataset |
|---|---|---|
| Nowogródzkie | complete: all areas, towns, towns > 20k, countryside | Ogółem matches after repair (the printed Ogółem was misread with two compensating digit errors; replaced by towns + countryside) |
| Wileńskie (without Wilno city) | complete: all areas, towns, countryside | Ogółem matches exactly |
| Białostockie | partial (low-resolution thumbnails); being re-run | Ogółem matches |
| Lwowskie (without Lwów city) | complete: all areas, towns, countryside | Ogółem matches |
| Stanisławowskie | countryside by OCR; towns read by hand (`config/tabl10_manual.csv`); all areas = towns + countryside for the main religions | Ogółem matches; Greek Catholics and Jews exact, Roman Catholics +5 |
| Tarnopolskie | all areas and towns read by hand (every row and column adds up); countryside = all areas − towns | Ogółem matches |

In v2 the towns and countryside seeds are used only in powiats whose own
Tabl. 11 / 12 (by towns and countryside) have been read. None have been
read for the three Galician voivodeships yet, so there the model still uses
the all-areas seed, and their towns and countryside seeds wait for those
tables.

How good was the v0 seed? Voivodeship totals of v0's powiat estimates
against the true Tabl. 10 cells (Nowogródzkie):

| religion × mother tongue | Tabl. 10 | v0 (seed only) | v1 (Tabl. 10 seed) |
|---|---:|---:|---:|
| Roman Catholic × Polish | 397,365 | 384,309 | 398,113 |
| Roman Catholic × Belarusian | 23,895 | 36,902 | 22,021 |
| Orthodox × Polish | 147,236 | 156,797 | 146,428 |
| Orthodox × Belarusian | 386,801 | 375,781 | 388,298 |
| Greek Catholic × Belarusian | 1,134 | 43 | 1,196 |

The large disputed cell (Orthodox declaring Polish) was within 7% even with
the guessed seed; Belarusian-speaking Catholics were over-estimated by half.
v1 reproduces the published cells to within a few per cent (the residual is
the IPF spreading them over powiats).

National totals hardly move between v0 and v1, as expected: the seed only
redistributes within the religion and language margins, which are fixed.
The change is in *where* the disputed cells sit, which is what the maps
show.

Known gap: the district dataset's Wilno voivodeship ("ZIEMIA WILEŃSKA")
includes Wilno city, which has its own census volume (not yet obtained), so
the city borrows the countryside seed.

v1 national totals (thousands; best, with range): Poles 20,869
(19,713–22,433), Ukrainians 4,791 (4,066–5,611), Belarusians 1,303
(931–2,140), Jews 3,132. The Belarusian range is wider than in v0 because
the split variants are now part of it.

## v2: urban and rural parts fitted separately (`--v2`)

v2 seeds each voivodeship's cross-table from its own Tabl. 10, separately
for towns and for the countryside, where those pages have been read and their
rows pass the checks (`load_tabl10_seeds`; a voivodeship whose section is not
read yet, e.g. Kielce towns, falls back to the v1 seed). Where the
per-powiat Tabl. 11 / 12 (religion, mother tongue; all areas, towns,
countryside) have been read and agree with the district dataset, the powiat
is fitted as two parts (47 powiats). Another 22 use a joint fit with
area religion margins and district language totals. Two also use grouped
area language counts from the short results. Six more use area
language margins and district religion totals. Matched short returns add
145 districts, partial returns add five and seven provisional splits bring the total to 234. See the
[method map](../outputs/maps/area_methods.png) and [benchmark](PROJECT.md#urban-language-benchmark).

Current national totals (thousands; 13 December, after the Silesian
recalibration of `silesia_rc_polish_to_de`, `docs/sources_and_parameters.md`
section 4, and the Tabl. 10 seeds of Stanisławów and Tarnopol):

| group | census literal | polish_max | best | minority_max | range |
|---|---:|---:|---:|---:|---|
| Poles | 21,998 | 22,177 | 20,792 | 19,968 | 20.0–22.2 M |
| Ukrainians (incl. Ruthenians) | 4,441 | 4,350 | 4,828 | 5,373 | 4.35–5.37 M |
| Belarusians | 990 | 901 | 1,311 | 2,161 | 0.9–2.2 M |
| Polesians (tutejsi) | 707 | 707 | 707 | 0 | 0–0.7 M |
| Jews | 2,734 | 2,734 | 3,128 | 3,128 | 2.7–3.1 M |
| Germans | 741 | 741 | 874 | 971 | 0.74–0.97 M |
| Lithuanians | 84 | 84 | 103 | 179 | 84–179 k |
| Russians | 139 | 139 | 92 | 56 | 56–139 k |

The changes so far:

- **Against v0.** The Ukrainian range shrinks from 4.1–5.9 to 4.35–5.37
  million, and the Polish one from 19.7–22.5 to 19.9–22.2 million. The best
  estimates hardly move.
- **Lwów Tabl. 10.** The first page alone moved both ends of both ranges by
  about 100,000.
- **Silesian recalibration.** `silesia_rc_polish_to_de` went from 0.05 to
  0.10 in best and from 0.20 to 0.18 at minority_max. This moved about
  51,000 people from Poles to Germans in the best estimate, and 21,000 back
  at minority_max.
- **Stanisławów and Tarnopol Tabl. 10** (6 December). Until then these two
  voivodeships ran on the guessed seed. It put 130,248 (Stanisławów) and
  229,821 (Tarnopol) Greek Catholics in the Polish-mother-tongue cell, where
  the tables print 65,097 and 157,219. It also gave 68,880 and 83,244 Roman
  Catholics Ukrainian or Ruthenian, where the tables print 3,812 and 11,392.
  The guessed seed thus inflated both disputed crossovers, which cancelled
  in the margins. With the tables, the Ukrainian range narrows by about
  0.13 million at each end. In the two voivodeships, Ukrainians now run
  68.5–72.8 % (Stanisławów) and 44.7–54.4 % (Tarnopol), against 64.2–76.6 %
  and 40.3–58.4 % before.

## v0 results (national totals, thousands)

| group | census literal | polish_max | best | minority_max | range |
|---|---:|---:|---:|---:|---|
| Poles | 21,999 | 22,486 | 20,865 | 19,683 | 19.7–22.5 M |
| Ukrainians (incl. Ruthenians) | 4,440 | 4,065 | 4,804 | 5,856 | 4.1–5.9 M |
| Belarusians | 990 | 878 | 1,297 | 1,929 | 0.9–1.9 M |
| Polesians (tutejsi) | 708 | 708 | 708 | 0 | 0–0.7 M |
| Jews | 2,735 | 2,735 | 3,136 | 3,136 | 2.7–3.1 M |
| Germans | 741 | 741 | 841 | 1,018 | 0.74–1.02 M |
| Lithuanians | 72 | 72 | 90 | 165 | 72–165 k |
| Russians | 139 | 139 | 83 | 39 | 39–139 k |

Maps:
* `outputs/maps/v0_group_shares_best.png`: best estimate.
* `outputs/maps/v0_group_shares_literal.png`: census as published.
* `outputs/maps/v0_uncertainty.png`: width of the range.

## Downscaling to localities (`scripts/downscale_localities.py`)

The v2 powiat estimates are carried down to the 1921 localities of the
gazetteer (`docs/skorowidz1921.md`), so that the map can show where in a
powiat each group lived.

1. **Each locality's 1921 table.** Its religion × language table is fitted
   (iterative proportional fitting) to the locality's own 1921 margins:
   population, religion and declared nationality, each used only if its
   columns add up to the population within 1 % (then scaled to it: Łuck's
   religions are 108 over its 21,157 people, and Bielsko's as printed are 36
   short). The seed is the powiat's 1931 v2 cells plus a small floor, so that
   any margin can be met. A row where neither margin adds up is left out;
   if its men and women add up, its people still count in its 1921 powiat
   and are spread over the powiat's located rows. Towns
   lost that way were read off the scans (`config/skorowidz1921_fixes.csv`):
   Bielsko 19,785, Kozienice 6,878, Niwka 5,038, Bielsk 4,759, Ożarów 3,456,
   Izbica 3,085 and Łączna 2,455.
   - **City counties.** A locality's 1934 powiat is the polygon its point
     falls in, and the city counties' polygons are coarse. A town within
     3 km of the city county of its own name goes into it: Gniezno's point
     lies 235 m outside, and its 25,694 people had been fitted to the rural
     powiat's 1931 total. A town inside a city county of another voivodeship
     goes to the nearest powiat of its own: Biała, at the Bielsko-Biała
     point, inside Bielsko. City districts (Kazimierz in Kraków) stay.
2. **Groups per scenario.** The model's identity rules (`model_v0.assign`,
   with each powiat's context) turn every table into group counts for each
   scenario: literal, polish_max, best, minority_max and the low and high
   Ukrainian / Belarusian splits.
3. **Fit to the 1931 powiat totals.** Per 1934 powiat, a two-way fit
   (`rake`) makes the localities sum to coverage × the model's 1931 group
   totals. Row growth is clipped to 0.5–3 and the seeds are smoothed (an East
   Slav block share of 0.5 and a 1 % background), so that a village does not
   change group wholesale.
   - **Growth within the powiat.** By default a locality's 1931 total grows
     by its groups' powiat factors, so every village of a powiat grows at
     about the same pace. Where its 1932 gmina is found in the 1931 gmina
     index (`scripts/gmina_growth.py`, `docs/gmin1931.md`), it grows as that
     gmina did between 1921 and 1931 (both on 1932 boundaries), relative to
     the powiat's other matched gminas (clipped to 0.4–2.5). The matched
     localities keep their joint share; the gminas' own growth sets how it is
     spread among them. A village is matched through the gmina the 1921
     gazetteer names; a town, and in Galicia, Poznań and Pomorze every row,
     by its own name (else by the GeoNames name the geocoder gave it, or as
     a city of its own in the index). A match is used only where the
     gazetteer's 1921 people of the gmina are 50–160 % of the index's 1921
     figure; outside that, the gmina was redrawn by 1932, or the match is
     wrong.
   - 78 % of the localities and 86 % of their 1921 people are matched
     (the large cities, alone in their city counties, count here but gain
     nothing from it). The Wilno, Polesie and Nowogródek volumes match
     least (59, 67 and 70 % of their people), where gminas were most often
     redrawn. About 3.8 % of the people move between localities compared
     with growth at the powiat's pace. Brześć falls from 63,282 to 48,177,
     against 48,431 counted in 1931; Pińsk from 44,222 to 29,613 (31,913
     counted) and Baranowicze from 36,593 to 23,469 (22,893). Fast-growing
     suburbs and resorts rise: Wawer, Chojny, Obłuże, Białowieża.
   - The match is also a check on the 1921 data: a town whose 1921 figure
     fits another town of the index is misnamed or misplaced. It found the
     Pułtusk towns read one row low, Kamienna (Skarżysko-Kamienna) placed at
     a village of the next powiat, and Rudki and Komarno swapped in the
     index (`docs/skorowidz1921.md`, `docs/gmin1931.md`).
   - Within a gmina every village still grows alike, and a town that the
     index lists with its suburbs (Borysław) is not matched.
4. **Coverage** is the located 1921 people over the powiat's 1921
   population, estimated from the gazetteer itself: each located row stands
   for its 1921 powiat's unlocated and unread rows too. The base table's 1921
   figures are areal where powiats were split (Sosnowiec 8,083 for about
   85,000) and are not used for this. Where the gazetteer estimate is under
   80 % of the powiat's 1931 population divided by regional growth,
   the model checks the municipal index for a comparable district total
   (see [coverage decisions](PROJECT.md#district-coverage)). It uses the
   regional calculation when the checks fail. Under 5 %, the
   located points are taken for geocoding spill and left out; 5–50 % uses the
   voivodeship's pooled factors instead of the powiat's own.
5. **Cities without 1921 locality data** are one point each, at the city's
   centre, with the model's own 1931 estimate and no downscaling: Warsaw
   (not in the voivodeship volumes; the model holds the whole city,
   1,171,898, in its Śródmieście unit), Wilno (outside the 1921 census) and
   the Silesian cities (German until 1922). Their `pop21` is empty.
6. **The Wilno land** has incomplete 1921 census coverage. Its three
   surrounding districts use the 44 municipal rows of 1931
   (`docs/gmin1931.md`), one point at each seat
   (`config/gmina_seats_wilno.csv`, GeoNames; one seat, Polany, is
   uncertain). Each point carries its printed 1931 population's share of the
   model's 1931 powiat estimate, towns and rural gminas apart:
   - Święciany: the model's town and countryside cells, fitted apart from
     Tabl. 11/12;
   - Wilno-Troki and Oszmiana: Tabl. 12 is not verified for their towns, so
     the joint fit uses Table 11 religion margins and grouped language counts
     from the short results (pages 334 and 358), with regional urban and
     rural starting values, constrained by district language totals.

   Within a powiat, every rural gmina has the same composition. The 1931
   census has no finer figures, so a Lithuanian-speaking area such as
   Gierwiaty does not show as one. The map spreads each gmina's dots over a
   disc of its printed area around the seat, kept within the powiat. This
   adds about 455,000 people. The few 1921 localities of these powiats
   (parts counted in 1921, and geocoding spill) are replaced.
7. **Upper Silesia** (Katowice, Lubliniec, Pszczyna, Rybnik, Świętochłowice
   and Tarnowskie Góry powiats) was German until 1922, so the 1921 census
   did not count it. It is drawn the same way, from its 320 gminas of 1931
   (part 2 of the gmina index, `docs/gmin1931.md`). The model's town and
   countryside cells use short returns in five powiats. Rural-only
   Świętochłowicki retains a single fit.
   - The municipal index places Siemianowice Śląskie in the rural section.
     The model associates the two separate Katowicki city returns on
     pages 586 and 588 with Mysłowice (22,696) and Siemianowice Śląskie
     (37,790) by their near-matching index populations. The town total
     is 60,486. Rybnik gets 22,962 from page 596 and the two other
     towns share 10,547 in proportion to their index counts. The page
     associations are inferred from the transcription. The municipal
     keys used for historical voting data retain the original sections.
   - **Seats:** `scripts/geocode_gmina_seats.py` places them by GeoNames,
     with the seats it cannot match in
     `config/gmina_seats_silesia_manual.csv`. Five places that are now city
     districts and absent from GeoNames sit at their city's point:
     - Gać, at Orzesze;
     - Zawadka, at Zawada;
     - Popielów, at Rybnik;
     - Zofiówka, at Jastrzębie-Zdrój;
     - Sowice, at Tarnowskie Góry.
     Three more are probable rather than certain: Pusta Kuźnica, Krzyżowiec
     and Cisówka.
   - **Powiats:** a gmina goes to the 1934 powiat of its 1932 unit. The
     1934 boundary file is too coarse to place a seat by polygon:
     Dziećkowice falls just inside Chrzanów. Chorzów and Hajduki Nowe
     joined Chorzów city in 1934, so the city's point carries them.
   - **Size:** the six powiats add about 900,000 people.
   - **The cities:** Katowice and Chorzów stay single points.
   - **Composition:** each gmina starts with its powiat's composition
     (towns and countryside apart). The German minority lived mostly in the
     towns and in a few industrial gminas and old colonies, so the Polish
     and German people are then shared out again, within the towns and
     within the countryside of each powiat. The share follows each gmina's
     German share in the 1910 census by commune, in the 1921 plebiscite and
     in the Silesian Sejm election of May 1930 (`docs/plebiscite1921.md`,
     `docs/sejm_slaski1930.md`); the powiat's German total stays the
     model's. 319 of the 320 gminas have at least one of the three. German
     shares of rural gminas now run from 0.7 % to 77 %, with a median of
     9 % (best scenario).

Outputs: `data/processed/localities_1931_downscaled.csv` (per locality:
1921 population, `<scenario>_<group>`, and `low_` / `high_` over the
scenarios) and `localities_1931_powiats.csv` (coverage, method and the
group factors per powiat). The map is `scripts/make_locality_map_1931.py`.

## Known limitations / next steps

1. **The seed drives the cross-table.** v0 has no information on, for example,
   how many Polish-speakers in a Galician powiat were Greek Catholic. Next:
   seed from Tabl. 10, then fit urban and rural parts separately using the
   Miasta/Wieś rows of Tabl. 11/12.
2. **Parameters are uncalibrated.** Each one needs a documented source on
   both sides. Candidates:
   - Kubijovyč 1939 (Galicia, latynnyky);
   - the 1921 nationality question versus the 1931 language question per
     powiat (already in the base table);
   - the 1897 Russian census language by uezd (Polesie dialect split,
     Belarusian areas);
   - EWZ resettlement counts (Germans);
   - Lithuanian and Belarusian interwar estimates;
   - 1944–46 population-exchange registrations (lower bounds for Ukrainians
     and Poles).
3. **Detail hidden in "Other".** Tutejszy, Lithuanian and Czech per powiat come
   from the OCR'd Tabl. 12.
4. **Lemkos/Rusyns** are counted with Ukrainians (via "ruski"). Whether to show
   them separately is an interpretive choice to make explicitly.
5. **Resolution.** Powiat level only. Gmina- and locality-level detail (the
   "highly detailed" goal) needs the 1921 *Skorowidz miejscowości* and
   gmina-level 1931 data (task #5).
