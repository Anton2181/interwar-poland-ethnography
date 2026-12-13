# Scenario parameters: evidence and calibration

Each parameter in `config/scenarios.yaml` moves a share of one 1931
religion × mother-tongue cell to another identity group. This file records
the evidence for each value and what would narrow it. Status per parameter:
**calibrated** (fitted to a source), **bounded** (a source limits the range),
**assumed** (a judgement, waiting for evidence).

Census figures below are from the Kiljański district dataset
(`data/processed/powiat_base_1931.csv`). Its 1921 figures are harmonised to
the 1934 powiat boundaries in proportion to area: they are reliable for
rural powiats and poor for cities whose borders changed (Warsaw's 1921
Jewish count in that table, 21,780, is an artefact of this).

## 1. Polesie: "tutejszy" and the Ukrainian / Belarusian split

### What the three censuses recorded

Polesie voivodeship, 1934 boundaries, thousands:

| Census | Population | Polish | Belarusian | Ukrainian | "Tutejszy" | Jewish / Yiddish |
|---|---:|---:|---:|---:|---:|---:|
| 1921, nationality | 752.3 | 193.0 | 374.7 | 64.4 | 37.1 | 78.5 |
| 1931, mother tongue | 1,132.7 | 164.8 | 75.3 | 54.1 | 708.2 ¹ | 96.6 |

¹ "Other" in the district dataset, which in Polesie is almost entirely
*język tutejszy*. Our OCR of the volume's Tabl. 12 gives the exact figure
per powiat once assembled. The Polesie volume prints 13 language columns in
its own order: Polish, Ukrainian, Belarusian, Russian, Czech, Lithuanian,
German, Yiddish, Hebrew, "tutejszy", other, not given (no "ruski"). The
first reading assumed the usual columns plus "tutejszy" (14), which shifted
every column after Ukrainian and put "tutejszy" under Lithuanian in the
model's split of "Other"; the v2 maps of 5 December showed Polesie 25–50 %
Lithuanian until this was corrected (`LANG_POLESIE` in both assemblers,
13 columns in `run_tables.py`).

In 1931 the Orthodox numbered 875.9 thousand and Roman Catholics 125.5
thousand. Between the two censuses the population grew by half: some
growth, some the 1921 under-count of a war-emptied region. Meanwhile the
Belarusian count fell from 375 to 75 thousand and "tutejszy" rose from 37
to 708 thousand. The people did not change; the categories offered to
them, and the enumerators' practice, did.

Per powiat (1921 nationality, people in thousands; 1931 "other" language as
a share of population):

| Powiat | Belarusian 1921 | Ukrainian 1921 | Tutejszy 1921 | Ukrainian share of East Slavs, 1921 | "Other" language 1931 |
|---|---:|---:|---:|---:|---:|
| Brzeski | 54.7 | 2.8 | 0.3 | 0.05 | 44 % |
| Drohicki | 18.4 | 3.7 | 25.4 | 0.17 | 83 % |
| Iwacewicki | 36.1 | 0.0 | 0.0 | 0.00 | 64 % |
| Kobryński | 17.0 | 10.4 | 2.0 | 0.38 | 55 % |
| Koszyrski | 13.2 | 33.4 | 7.6 | 0.72 | 78 % |
| Piński | 77.0 | 0.4 | 1.3 | 0.00 | 65 % |
| Prużański | 30.1 | 0.1 | 0.0 | 0.00 | 52 % |
| Stoliński | 60.0 | 12.7 | 0.4 | 0.18 | 68 % |
| Łuniniecki | 68.0 | 0.9 | 0.0 | 0.01 | 74 % |

The 1921 split is close to an administrative convention: whole powiats
came out "Belarusian" (Piński, Łuniniecki, Prużański), and "tutejszy" was
recorded in bulk only in Drohicki and Koszyrski, as if by local enumerator
practice.

### 1897

The Russian census of 1897 asked for mother tongue. Rural population of the
uezds (districts) that became interwar Polesie and Podlasie (Demoscope
Weekly, table XIII; `data/raw/external/demoscope1897_agent/`):

| Uezd (1897) | ≈ 1934 powiat | Rural pop. | Ukrainian | Belarusian | Ukrainian share of the two |
|---|---|---:|---:|---:|---:|
| Brest-Litovsk | Brzeski | 171,864 | 139,857 | 2,766 | 0.98 |
| Kobryn | Kobryński | 174,045 | 145,167 | 1,475 | 0.99 |
| Bielsk | Bielski | 146,251 | 61,657 | 7,818 | 0.89 |
| Kovel | Koszyrski (part) | 193,796 | 163,939 | 468 | 1.00 |
| Pinsk | Piński, Łuniniecki, Stoliński, Drohicki (parts) | 202,395 | 1,168 | 170,096 | 0.01 |
| Pruzhany | Prużański | 131,441 | 9,267 | 103,126 | 0.08 |
| Slonim | Iwacewicki (part) | 210,411 | 181 | 181,668 | 0.00 |
| Rovno | Stoliński (part), Sarneński | 248,428 | 161,074 | 782 | 1.00 |

So the two censuses agree that the Pinsk, Pruzhany and Slonim countryside
was "Belarusian". They disagree completely about Brest, Kobryn and
Bielsk: 1897 called the people there Ukrainian ("Little Russian"), 1921
called them Belarusian (Brzeski: 54.7 thousand Belarusians, 2.8 thousand
Ukrainians).

These figures were read from the site by a web-fetch agent (the site
refuses connections from the processing container); they pass an internal
check (the languages listed sum to within 1 % of each total) and the
Brest figures agree with the page fetched and parsed directly. A sample is
still to be re-checked by hand.

### How the model treats it

The dialects of western Polesie are transitional. Ukrainian dialectology
counts the Brest–Pinsk area as northern (Polesian) Ukrainian. Belarusian
dialectology counts much of it as the West Polesian zone of Belarusian.
Neither census can settle the matter: each recorded its own enumerators'
classification. So:

* `tutejszy_to_eslav` stays a **scenario** choice. In `best`, tutejszy stay
  a group of their own ("Polesians"), because that is what most of them
  answered in 1931; `minority_max` assigns them to Ukrainians or
  Belarusians.
* `eslav_ukr_share` is a **classification choice**, not a measurement.
  Status: **bounded**. `scripts/calibrate_eslav_split.py` writes
  `config/eslav_split.csv`: per powiat, the 1921 share, the 1897 share
  (uezds mapped to powiats with rough weights), low/high = the two, best =
  their mean. The model runs `best` with both the low and the high split,
  and the published Ukrainian and Belarusian ranges include both.

  | Powiat | 1921 | 1897 | best |
  |---|---:|---:|---:|
  | Brzeski | 0.05 | 0.98 | 0.51 |
  | Kobryński | 0.38 | 0.99 | 0.68 |
  | Drohicki | 0.17 | 0.46 | 0.31 |
  | Koszyrski | 0.72 | 1.00 | 0.86 |
  | Stoliński | 0.18 | 0.39 | 0.28 |
  | Bielski | 0.00 | 0.89 | 0.44 |
  | Piński | 0.01 | 0.01 | 0.01 |
  | Łuniniecki | 0.01 | 0.01 | 0.01 |
  | Iwacewicki | 0.00 | 0.03 | 0.01 |
  | Prużański | 0.00 | 0.08 | 0.04 |

  The earlier hand-set values (Piński 0.5, Prużański 0.3, Łuniniecki 0.2)
  had no support in either census and are replaced. Ukrainian national
  maps of the period (Kubijovyč) claimed more, including the Pinsk area
  south of the Pripyat; that claim is not in this range yet.

## 2. Jews declaring Polish (`jew_polish_to_jew`)

Share of Jews by religion who declared Jewish nationality in 1921 and
Yiddish or Hebrew in 1931 (district dataset, 1934 boundaries):

| Voivodeship | 1921: Jewish nationality | 1931: Yiddish or Hebrew |
|---|---:|---:|
| Wołyńskie | 0.92 | 0.99 |
| Poleskie | 0.80 | 0.99 |
| Białostockie | 0.84 | 0.99 |
| Warszawskie | 0.81 | 0.98 |
| Łódzkie | 0.83 | 0.95 |
| Lubelskie | 0.79 | 0.83 |
| Stanisławowskie | 0.66 | 0.78 |
| Lwowskie | 0.60 | 0.68 |
| Tarnopolskie | 0.53 | 0.59 |
| Krakowskie | 0.50 | 0.74 |
| Poland | 0.73 | 0.88 |

So about 380,000 Jews by religion declared Polish mother tongue in 1931,
concentrated in Galicia and in the western cities. Whether they count as
Jews or Poles is a definition, not a fact the census hides. `best` uses the
ethno-religious definition (they are Jews); `polish_max` counts them as
Poles. Status: **bounded** (both ends are census figures).

## 3. Greek Catholics declaring Polish (`gc_polish_to_ukr`)

In eastern Galicia, a large number of Greek Catholics were recorded with
Polish mother tongue in 1931. Two readings exist:

* Polish authors: they were Poles of the Greek Catholic rite, often from
  mixed marriages and the urban lower middle class;
* Ukrainian authors: they were Ukrainians recorded as Polish speakers by
  enumerators, or under pressure to answer so.

Even some Polish officials doubted the census figure: a 1938 official
remark doubting the Polishness of many "Greek Catholic Poles" is reported
in the secondary literature (*source to pin down before citing*).
Calibration sources still to be digitised:

* Kubijovyč's 1939 estimates for Galicia ("Etnichni hrupy pivdenno-zakhidnoi
  Ukrainy", 1983; first edition London–Munich 1953), by village; only its
  totals are in hand (below);
* the Greek Catholic diocesan schematisms (number of faithful per parish);
* the 1944–46 population exchange, which recorded people who registered
  for resettlement to Poland or to Soviet Ukraine.

### 1921, village by village (`scripts/calibrate_galicia_1921.py`)

The 1921 gazetteer gives religion and nationality for every Galician
village, but not their cross-table. Within one village the crossover is
bounded: the Poles who cannot be Roman Catholics, Jews not declaring Jewish
nationality or of another religion must be Greek Catholics. Summed over
villages this lower bound is far tighter than from powiat totals, where
crossovers in opposite directions cancel. From the Galician volumes, all read
(5 December; each within 0.6–1.4 % of its printed voivodeship total):

| 1921 | Greek Catholics | declaring Polish, at least | upper bound | Roman Catholics declaring Ruthenian, at least | Jews by religion not declaring Jewish |
|---|---:|---:|---:|---:|---:|
| Lwów voiv. | 1,122,188 | 151,729 (13.5 %) | 435,798 | 1,262 (0.1 % of RC) | 40 % |
| Stanisławów voiv. | 999,327 | 52,388 (5.2 %) | 223,572 | 1,228 (0.6 % of RC) | 37 % |
| Tarnopol voiv. | 844,373 | 132,866 (15.7 %) | 432,412 | 2,498 (0.6 % of RC) | 47 % |
| Eastern Galicia (the three) | 2,965,888 | 336,983 (11.4 %) | 1,091,782 | 4,988 | |
| Kraków voiv. | 52,014 | 2,620 (5.0 %) | 8,171 | 63 | 50 % |

So in 1921 already at least one Greek Catholic in twenty (Stanisławów),
one in seven (Lwów) and one in six (Tarnopol) was recorded as a Pole; by
powiat with 20,000 Greek Catholics or more, from 1 % (Śniatyn) to about
30 % (Przemyślany, Skałat), with Jarosław, Mościska, Tarnopol and Lwów county
around 20–24 %. (In the western, Roman Catholic powiats of the Lwów
voivodeship, Kolbuszowa or Nisko, the share is high but of a few hundred
Greek Catholics.) In the Kraków voivodeship the Greek Catholics are the
Lemkos of Gorlice, Grybów, Nowy Sącz and Jasło: at least 1.4–1.9 % of them
declared Polish in Gorlice and Grybów, 9.9 % in Nowy Sącz, and 48,916 people
in the voivodeship declared Ruthenian. The lower bound is the "least mixing"
reading, not an estimate of the true crossover. Latynnyky (Roman Catholics
declaring Ruthenian) are nearly invisible in 1921 at this bound: wherever a
village has enough Roman Catholics to cover its Poles, the bound says
nothing. These figures bound the 1921 *declarations*; how many of those
people saw themselves as Poles is what `gc_polish_to_ukr` stands for, and
needs the sources listed above.

### 1931, by voivodeship (Tabl. 10)

Tabl. 10 of each voivodeship volume cross-tabulates religion by mother tongue,
for all areas, towns and countryside. For Lwów it is read by OCR. For
Stanisławów and Tarnopol, where the OCR failed on most blocks, the razem rows
were read from the scan, and each row and each column adds up
(`config/tabl10_manual.csv`). Tarnopol's countryside is all areas less
towns. The Greek Catholics with Polish mother tongue:

| 1931 | Greek Catholics | Polish mother tongue | in towns | in the countryside | 1921, declaring Polish: at least – at most |
|---|---:|---:|---:|---:|---|
| Lwów voiv. (without Lwów city) | 1,255,592 | 236,851 (18.9 %) | 34.7 % of 88,502 | 17.7 % of 1,167,090 | 13.4 – 37.3 % |
| Stanisławów voiv. | 1,079,019 | 65,097 (6.0 %) | 13.2 % of 99,610 | 5.3 % of 979,409 | 5.2 – 22.4 % |
| Tarnopol voiv. | 871,971 | 157,219 (18.0 %) | 29.3 % of 73,852 | 17.0 % of 798,119 | 15.7 – 51.2 % |

Roman Catholics with Ukrainian or Ruthenian mother tongue are few: 6,413 in
Lwów (0.5 % of them), 3,812 in Stanisławów (1.5 %) and 11,392 in Tarnopol
(1.9 %).

The table supports three conclusions:

- **No more than in 1921.** In each voivodeship, the 1931 share is just
  above the 1921 lower bound. The 1921 bound is the least mixing the village
  figures allow, so the real 1921 share was at least that. Under the
  nationality question of 1921, then, at least as many Greek Catholics were
  recorded as Poles as were recorded with Polish mother tongue in 1931. If
  enumerators wrote Ukrainians down as Poles, they did so in 1921 as well,
  and at least as often. Both censuses were taken by the Polish
  administration, so this does not settle what the declarations meant.
- **Mostly in towns.** In the towns the share is 1.7 (Tarnopol) to 2.5
  (Stanisławów) times the rural one. This fits the Polish reading (an urban lower middle class, mixed
  marriages) and also stronger pressure in towns.
- **The guessed seed was wrong.** Before Tabl. 10, Stanisławów and Tarnopol
  ran on a guessed seed. It doubled the Polish-speaking Greek Catholics in
  Stanisławów and put 69,000–83,000 Ruthenian-speaking Roman Catholics in
  each voivodeship, against the 3,800–11,400 printed (`docs/model_v0.md`).

### Kubijovyč's 1939 estimate (as quoted)

A [settlement-level transcription and independent checks](../research/galicia1939/README.md) are now available. The following records the earlier secondary comparison.

The book itself could not be read from here:

- the national library's copy (irbis-nbuv.gov.ua) is behind a Cloudflare
  challenge;
- academia.edu refuses automated requests;
- the Issuu copy is gone;
- Diasporiana gates automated clients.

Its totals are quoted in *Галичина в етнополітичному вимірі* (IPiEND NAN
Ukrainy, Kyiv 2017, p. 29), citing Kubijovyč 1983, p. 14. For "Ukrainian
Galicia" within the Lwów, Stanisławów and Tarnopol voivodeships, 5,824,100
people on 1 January 1939:

| Group | People | Share |
|---|---:|---:|
| Ukrainians (Ukrainian-speaking) | 3,727,000 | 64.1 % |
| Ukrainians (Polish-speaking) | 16,300 | 0.3 % |
| Poles | 874,700 | 15 % |
| Polish colonists | 73,200 | 1.2 % |
| latynnyky | 514,300 | 8.8 % |
| Jews | 569,400 | 9.8 % |
| others | 49,200 | 0.8 % |

By voivodeship he gives Ukrainians, Poles and Jews as follows:

| Voivodeship | Ukrainians | Poles | Jews |
|---|---:|---:|---:|
| Lwów (his part) | 58 % | 29 % | 13 % |
| Tarnopol | 61 % | 30 % | 8 % |
| Stanisławów | 75 % | 15 % | 9 % |

Weighted, these shares reproduce his totals only if the latynnyky are
counted with the Poles. A description of the book found in a web search, not
checked against the book itself, says it built on the 1910, 1921 and 1931
censuses and on church statistics of 1932–1939.

Against the census and the model, where the voivodeship lies wholly in his
area:

| | Kubijovyč 1939, Ukrainians | Greek Catholics, 1931 census | model, Ukrainians: polish_max – minority_max (best) |
|---|---:|---:|---|
| Stanisławów | 75 % | 72.9 % | 68.5 – 72.8 % (70.8 %) |
| Tarnopol | 61 % | 54.5 % | 44.7 – 54.4 % (50.0 %) |

His Ukrainians exceed the census's Greek Catholics, by 6.5 points in
Tarnopol. So his figure is not a reading of `gc_polish_to_ukr`: even counting
every Greek Catholic as a Ukrainian stays at the Greek Catholic share. He
corrects the religious count itself, presumably by the church statistics.
Growth from 1931 to 1939 cannot make up 6.5 points.

The model takes the census's religion as its anchor, so it does not reach
his figures. Reaching them would take a parameter for Greek Catholics whom
the census recorded under another religion. Only his estimate supports one
so far. The Greek Catholic schematisms (faithful per parish, 1930s) would
test it, and his 58 powiat tables would allow a powiat-by-powiat comparison,
if a copy can be had.

Status: **assumed** (0 / 0.5 / 0.9). The cell it applies to is now observed
in all three voivodeships (in Tarnopol for all areas only). Kubijovyč lies
beyond the upper end, for the reason above.

## 4. Upper Silesia: Polish speakers with German identity (`silesia_rc_polish_to_de`)

This section covers the former Prussian part of the Silesian voivodeship:

- the powiats of Katowice, Lubliniec, Pszczyna, Rybnik, Świętochłowice and
  Tarnowskie Góry;
- the cities of Katowice and Chorzów (Królewska Huta);
- 1,129,024 people in 1931.

The 1931 census found 68,735 of them with German as mother tongue (6.1 %).
No other count comes near that figure:

| Count | German | Source |
|---|---|---|
| 1910 Prussian census, mother tongue (communes that went to Poland) | 237,138 of 792,538 (29.9 %) | Dziewulski 1921, tableau III (`docs/plebiscite1921.md`) |
| 1921 plebiscite, votes for Germany (same area) | 201,586 of 457,857 cast for either side (44.0 %) | same; the votes include out-voters born there and living in Germany (182,288 votes for Germany over the whole plebiscite area) |
| May 1930 Silesian Sejm election, German lists | 189,369 of 534,413 valid votes (35.4 %) | *Gazeta Urzędowa Województwa Śląskiego* 1930 nr 22, by powiat (`scripts/sejm_slaski1930.py`) |
| November 1930 Silesian Sejm election, German lists | 18.4 % of valid votes, whole voivodeship (Cieszyn part included) | Wikipedia, *November 1930 Silesian Parliament election* (from *Gazeta Urzędowa* 1931 nr 2) |
| 1931 census, mother tongue | 68,735 (6.1 %) | GUS; Kiljański database |
| Germans at the partition in 1922 | 340–350 thousand, of whom about 150 thousand left by the end of the 1920s | M. Czapliński, *Śląsk*, p. 439, cited by A. Namysło (IPN) |
| Germans around 1931, Polish researchers | 130–210 thousand | F. Serafin, *Stosunki społeczne i demograficzne*, p. 87, cited by Namysło |
| Germans around 1931, German historians | about 250 thousand | Czapliński, p. 439, cited by Namysło |

Korfanty put the people of unsettled national identity (*tutejsi*,
"Ślązacy") at a third of the region (Namysło).

The gap between language and allegiance is real. In May 1930 the German
lists took a third of the votes, five to six times the German mother tongue
of 1931:

- **What the German vote also carried.** It carried Polish-speaking
  Catholics opposed to the voivode Grażyński: a regionalist and protest
  vote. It is not a count of Germans. G. Wnętrzak, *Studia Interkulturowe
  Europy Środkowo-Wschodniej* 10 (2017), 67–85, compares those elections
  with the number of Germans; that article has not been read here.
- **What pressure did.** In November 1930 the vote was held under heavy
  pressure, with 10 % of the ballots invalid. The German lists then fell to
  18 % of the voivodeship.

**Calibration.** The parameter moves Polish-speaking Roman Catholics to
German. There are 1,022,250 of them in the model (v2), so each 0.01 adds
about 10,200 Germans to the census's 68,735.

| Scenario | Value | Germans in the zone | Matches |
|---|---|---|---|
| literal, polish_max | 0 | 68,735 | the 1931 census |
| best | 0.10 | 170,644 (15.1 %) | middle of the Polish researchers' 130–210 thousand |
| minority_max | 0.18 | 252,476 (22.4 %) | the German historians' estimate |

**Not used as the upper bound.** At the May 1930 vote, with every German
voter counted German, the value would be about 0.32 (about 400 thousand).

**By powiat** (`zones.silesia_prussian`). The parameter is weighted by the
share of the voters not of German mother tongue who voted for a German list
in May 1930. It is taken relative to the zone's mean, weighted by the Roman
Catholic Polish speakers, so the zone's total is unchanged.

| Unit | German share of valid votes | Weight |
|---|---|---|
| Pszczyna | 27 % | 0.80 |
| Rybnik | 28 % | 0.83 |
| Świętochłowice | 34 % | 0.97 |
| Katowice powiat | 36 % | 1.02 |
| Katowice city | 42 % | 1.06 |
| Lubliniec | 38 % | 1.16 |
| Tarnowskie Góry | 42 % | 1.17 |
| Królewska Huta | 54 % | 1.52 |

Two caveats:

- **Królewska Huta.** Its vote is the city's alone. The 1931 unit Chorzów
  may include the gminas that joined it in 1934.
- **Rybnik and Pszczyna.** The vote of the few gminas assigned to another
  electoral district is counted with their powiat as printed.

**Where in the powiat.** Within a powiat, the downscaling places these
Germans by an index of the 1910 census, the 1921 plebiscite and the gmina
rows of the May 1930 results (`docs/plebiscite1921.md`,
`docs/sejm_slaski1930.md`).

**Not yet used:**

- the minority-school enrolments of 1924–1926, reported as 12.6–13.8 % of
  the voivodeship's children in a 2019 article that was not readable here;
- the Polish-speaking Evangelicals (23,243 in the zone), whom the model
  keeps Polish.

Status: **calibrated** against the historians' range (0 / 0.10 / 0.18),
weighted by the 1930 vote.

## 5. Other parameters

| Parameter | Status | Evidence to use |
|---|---|---|
| `rc_ukr_to_ukr` (latynnyky) | assumed | Kubijovyč 1939 counts *latynnyky* separately; 1921 nationality vs religion in eastern Galicia |
| `orth_polish_to_eslav`, `orth_russian_to_eslav` | assumed | 1921 nationality of the Orthodox per powiat (Tabl. 10 seeds give the 1931 cells); 1897 language |
| `rc_bel_to_bel`, `rc_polish_to_bel` | assumed | 1921 Belarusian nationality among Roman Catholics (Nowogródek, Wilno), the 1897 language of the Catholic peasantry (Belarusian in most of Vilna governorate: 891,903 of 1,591,207 in 1897) |
| `rc_polish_to_lit` | assumed | the 1923 Lithuanian claims for the Wilno region, the 1897 language (Lithuanian 279,720 in Vilna governorate) |
| `ev_nonde_to_de_east` | assumed | EWZ (Einwandererzentralstelle) resettlement counts 1939–41 for Volhynia, Galicia and the Chełm/Lublin area |

## Sources used here

* Kiljański, *Interwar Poland database*, github.com/jjkiljanski/interwar_poland_database_website (MIT).
* Demoscope Weekly, *The First General Census of the Russian Empire of 1897:
  population by mother tongue and districts*, demoscope.ru/weekly/ssp/rus_lan_97_uezd_eng.php.
* Wikipedia: *Brestsky uezd*, *Kobrinsky Uyezd* (1897 shares; to be replaced
  by the Demoscope tables), *Polesie Voivodeship*, *Tutejszy*, *Demographic
  history of Poland*, *Tarnopol Voivodeship*.
* *Gazeta Urzędowa Województwa Śląskiego* 1930 nr 22, *Zestawienie wyników
  głosowania do Sejmu Śląskiego według powiatów i miast* (Śląska Biblioteka
  Cyfrowa, edition 25115).
* J. Dziewulski (ed.), *Les résultats du plébiscite en Haute-Silésie* (1921),
  Opole Digital Library, edition 12913.
* A. Namysło, chapter on the Silesian voivodeship, IPN Poznań,
  poznan.ipn.gov.pl/download/1/747050/wojewodztwoslaskie.pdf (pp. 649–650),
  citing M. Czapliński, *Śląsk*, and F. Serafin, *Stosunki społeczne i
  demograficzne* [in:] *Województwo śląskie*.
* Wikipedia: *May 1930 Silesian Parliament election*, *November 1930
  Silesian Parliament election*.
* Kotyhorenko V. O. et al., *Галичина в етнополітичному вимірі* (IPiEND NAN
  Ukrainy, Kyiv 2017), p. 29, quoting V. Kubijovyč, *Етнічні групи
  південнозахідної України (Галичини) на 1.1.1939* (Wiesbaden 1983), p. 14;
  ipiend.gov.ua/wp-content/uploads/2018/07/galychyna_218.pdf.
* GUS, *Drugi Powszechny Spis Ludności z dn. 9 XII 1931 r.*, volumes for the
  Lwów, Stanisławów and Tarnopol voivodeships, Tabl. 10 (page images from
  Wikimedia Commons).
