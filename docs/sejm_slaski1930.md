# Upper Silesia by gmina: the Silesian Sejm election of May 1930

The 1910 census and the 1921 plebiscite (`docs/plebiscite1921.md`) both come
before the partition of 1922. After it, many Germans left Polish Upper
Silesia, mostly officials and the educated from the towns. The election to
the Silesian Sejm of 11 May 1930 is the one count after the partition that
is printed gmina by gmina and says something about German allegiance. This
step reads it and adds it to the gmina index as a third source.

## Source

The source is the *Gazeta Urzędowa Województwa Śląskiego* 1930 nr 22,
pp. 3–14, scanned by the Śląska Biblioteka Cyfrowa (edition 25115). It is
recorded in `data/raw/external/sejm_slaski1930/SOURCE.txt`; the PDF itself
is not kept in the repository. It gives the official results for every gmina
and town of the voivodeship, in one section per powiat and one for the city
of Królewska Huta. Each row has:

- registered voters and votes cast;
- votes invalidated by the local commission and by the main commission;
- valid votes;
- the votes for each list, Nr. 1–15.

The numbering is the district's own. There were three districts:

| District | Covers | German lists |
|---|---|---|
| 1 | Bielsko, Cieszyn, Pszczyna, Rybnik | 3 (DSAP), 10 (Wahlgemeinschaft) |
| 2 | Katowice city and powiat, and a few gminas of Pszczyna, Rybnik and Świętochłowice (the "Katowice section") | 3, 11 |
| 3 | Królewska Huta, Świętochłowice, Tarnowskie Góry, Lubliniec | 3, 11 |

The German vote is taken as two lists:

- the Deutsche Sozialistische Arbeitspartei Polens (DSAP, German social
  democrats);
- the Deutsche Wahlgemeinschaft (the German electoral bloc).

`scripts/sejm_slaski1930.py` uses the powiat totals to weight
`silesia_rc_polish_to_de` (`docs/sources_and_parameters.md`, section 4).
This step uses the gmina rows.

## Reading it: `scripts/sejm_slaski1930_gminas.py`

The PDF has the library's OCR text layer, read with `pdftotext -bbox-layout`.

- **Rows.** Each printed row comes out as a name line and one or two lines
  of figures a few points apart. Every figure line goes to the nearest name
  line.
- **Columns.** Figures go to columns by their right edge. The list columns
  come from the numbered header (1 … 15) on each page, and the first six
  columns sit at fixed offsets from list 1. Both are then refined by the
  medians of the page's own figures. Pages 5, 7, 9, 11 and 13 continue a
  table and have no header: they take the page before's columns, shifted by
  whatever fits best (up to 24 pt; page 7 needs +15).
- **Reading again.** On some pages the text layer lost whole columns. A row
  whose lists do not add up to its valid votes is read again from the scan,
  cell by cell, with tesseract on three renderings. A reading is kept only
  when exactly one combination of the readings adds up. Of 88 such rows,
  44 were settled this way.
- **By hand.** The rest were looked at on the scan. The results are in
  `config/sejm_slaski1930_fixes.csv`:
  - 22 rows corrected. Fourteen are whole rows, where the text layer had
    lost or shifted the list figures: Królewska Huta, and thirteen rows,
    most of them in Rybnik powiat. Eight are single figures, such as
    Pniowek and Podlesie, whose valid votes are printed in each other's
    rows.
  - Three rows are marked `checked`, where the gazette's own figures do not
    add up: Łuków; Jadlina, with more votes cast than voters registered;
    Mikołów.
  - One row is dropped: the first of the two printed as Bielszowice, which
    the powiat's *Ogółem* row leaves out.

**Output.** `data/processed/sejm_slaski1930/gminas_may1930.csv` has 396 rows,
with a flag on each row that fails a check.

### Checks

Each row must satisfy three checks:

- the lists add up to the valid votes;
- the votes cast, less those invalidated by the main commission, are the
  valid votes;
- no figure is garbled.

Each section's rows must add up to its printed *Ogółem* row. For the six
powiats used here, after the fixes:

| Section | Against the printed totals |
|---|---|
| Katowice | registered, cast, valid, DSAP and Wahlgemeinschaft exact |
| Świętochłowice | registered, cast, valid, DSAP and Wahlgemeinschaft exact |
| Lubliniec | exact |
| Tarnowskie Góry | valid +3, DSAP −1, Wahlgemeinschaft exact |
| Pszczyna | valid +2, DSAP exact, Wahlgemeinschaft +3 |
| Rybnik (with the town) | valid exact, DSAP +3, Wahlgemeinschaft +30 |

Twenty-nine of the 299 rows of these powiats still fail a check:

- Most are off by 1 to 10 votes, mostly in a Polish list.
- Two are off by more: Brzezinka (500) and Lipiny (600). Their sections'
  valid votes and German lists add up exactly, so the error is in a Polish
  list and their German shares stand.

## Matching the 1931 gminas

Each of the 322 gminas of the six powiats in the 1931 gmina index (part 2,
`docs/gmin1931.md`) is matched in order. On the map they are 320, because
Chorzów and Hajduki Nowe went into the city of Chorzów in 1934.

1. by name, words in any order, diacritics and common abbreviations aside
   (*W.* for *Wielkie*, *Rybn.* for *Rybnickie*). The search covers the
   powiat's own section first, then the Katowice section;
2. by a close spelling (ratio ≥ 0.8, same first letter), within the
   powiat's own section only, so that Kochanowice does not take
   Kochłowice's row;
3. by hand (`config/sejm_slaski1930_gminas.csv`).

| Matched by | Gminas |
|---|---|
| name | 242 |
| close spelling (OCR variants such as *Nakio*, *Rvbn.*; each looked at) | 36 |
| Lubliniec polling district (below) | 28 |
| hand | 15 |
| none (Truszczyce) | 1 |

The hand matches cover four kinds of case:

- **Gminas that voted in two parts:** Rozdzień-Szopienice; Brzęczkowice
  (with Słupna); Łaziska Górne.
- **Names the OCR or the gazette spelt otherwise:** Hołdunów ("Kołdunów"),
  Goławiec ("Galowice"), Kamień ("Kamień nad Rz."), Siemianowice Śląskie
  ("Siemianowice"), Niewiadom Górny ("Niewiadom"), Bytom Nowy ("Nowy
  Bytom"), Hajduki Wielkie ("W. Hajduki").
- **Gminas printed in the Katowice section:** Paniowy, Paniówki.
- **Gminas joined by 1931:**
  - **Skrbeńsko took Gołkowice**, which has no 1931 gmina of its own. The
    two make 1,078 valid votes in 1930, and 1,928 people in 1910 against
    2,290 in 1931. Skrbeńsko alone had 250 votes and 540 people. The same
    join is now made for 1910 and 1921 (`config/plebiscite1921_gminas.csv`).
  - **Ruptawa took Ruptawiec**, which also voted apart in 1910 and 1921.
- **Żyglinek** has no row of its own and shares Żyglin's.

Two 1930 rows are left over:

- Kucharzówka (77 votes, Rybnik powiat; *Altenstein* in 1910), which is not
  identified;
- the city of Katowice, a powiat of its own.

**Lubliniec** is printed by its 15 polling districts, not by gmina. A gmina
that is not a district's seat takes the district of the nearest seat, and
every gmina of a district gets the district's share. The catchments are only
approximate. Valid votes per 1931 inhabitant run from 0.20 to 1.31 across
the districts, against a median of 0.46 per gmina elsewhere. So in Lubliniec
the 1930 source smooths over the gminas of a district rather than telling
them apart.

**Output.** `data/processed/sejm_slaski1930/gminas_1931.csv` gives each 1931
gmina with:

- its 1930 rows and how they were matched;
- the valid votes and the German votes (DSAP + Wahlgemeinschaft);
- the German share.

## What the 1930 vote adds

In the former Prussian part (the six powiats and the two cities), the
German lists took 35 % of the valid votes. In the same area 30 % had been
German speakers in 1910, and 44 % had voted for Germany in 1921. By gmina, the
1930 vote agrees with the earlier sources well in the industrial core and
hardly at all in the countryside. The table gives correlations of the
log-odds over the gminas matched in all three:

| Powiat | Gminas | 1930 with 1910 | 1930 with 1921 | 1910 with 1921 |
|---|---|---|---|---|
| Katowice | 22 | 0.81 | 0.81 | 0.80 |
| Świętochłowice | 15 | 0.78 | 0.65 | 0.90 |
| Pszczyna | 96 | 0.43 | 0.60 | 0.60 |
| Rybnik | 116 | 0.18 | 0.03 | 0.55 |
| Tarnowskie Góry | 25 | 0.09 | 0.16 | 0.75 |
| Lubliniec | 43 | −0.30 | −0.01 | 0.35 |
| all | 317 | 0.33 | 0.41 | 0.58 |

The differences come from what each source counts:

- **Towns after the emigration.** Lubliniec town was 59 % German-speaking
  in 1910 and voted 88 % for Germany in 1921. In 1930 the German lists took
  31 % of the votes in its polling district.
- **Polish-speaking villages voting German.** The other polling districts
  of Lubliniec were 2–19 % German-speaking in 1910. In 1930 eleven of these
  fourteen gave the German lists 30–50 %. In the mining gminas of Rybnik and Pszczyna the German
  vote was far above the German speakers of 1910: Paniówki 41 % against
  1 %, Świerczyniec 35 % against 1.5 %.
- **Out-voters gone.** Some small Rybnik gminas voted 27–39 % for Germany in
  1921 and under 1 % German in 1930 (Buków, Dzimierz). Their 1921 vote was
  swollen by out-voters, people born there and living in Germany.

The vote shows allegiance at the time, or at least a choice of party. It
cannot tell identity apart from the pull of a German employer or landlord,
or from a protest vote in a year when the Polish camp was split. The index
therefore uses it as one source of three, not alone.

## Use in the estimate

`downscale_localities.plebiscite_index` now takes, for each gmina, the mean
of three log-odds, each with half a person added either way:

1. German speakers in 1910, of all people;
2. votes for Germany in 1921, of the votes for either side;
3. German lists in 1930, of the valid votes.

A gmina takes the mean of those it has. A source is left out for a gmina if
what it counted is under a quarter of what the gmina's 1931 people would
give:

- in 1910 this drops Wełnowiec, and Świerklaniec, whose only match is the
  Neudeck manor;
- in 1930 it drops none.

Four gminas without a 1910/1921 match now get an index from 1930 alone:
Wymyślacz, Borowa Wieś, Jastrzębie Zdrój, Godula. So do Wełnowiec and
Świerklaniec. Every gmina but Truszczyce now has at least one source. The
tilt is unchanged (`docs/plebiscite1921.md`): the powiat's German total is
the model's, and the index only spreads it over the gminas.

The new index correlates with the 1910/1921 one at r = 0.93. In the best
scenario:

- **Rural gminas:** German shares run from 0.7 % (Królówka) to 77 % (Gać
  and Hołdunów, the old German colonies of Pszczyna powiat), with a median
  of 9 %.
- **Towns:** Tarnowskie Góry has 21 %, Pszczyna 17 %, Lubliniec 16 %,
  Mysłowice 15 %, Rybnik 9 %, Mikołów 9 %, Woźniki 4 % and Bieruń Stary 2 %.

`outputs/maps/silesia_german_1910_1921_1930_1931.png`
(`scripts/make_silesia_map.py`) shows the three sources and the 1931
estimate side by side.

## Limits

- **A vote, not a census.** Only adult citizens voted, and they did not vote
  only by identity. The vote is one input of three to where the Germans
  lived. It is not used for how many there were; that comes from
  `silesia_rc_polish_to_de`.
- **Lubliniec by district.** The catchments of the polling districts are
  guessed from the nearest seat.
- **May, not November.** The Sejm elected in May was dissolved. Its
  successor was elected in November 1930, during the government's campaign
  against the opposition, and gave the German lists much less (18.4 %
  voivodeship-wide). Its gmina results were not read. The May
  vote is the freer of the two.
- **Cieszyn Silesia.** Bielsko and Cieszyn powiats are in the same table
  and are parsed, but not used. They were counted by locality in the 1921
  census, so the gazetteer already places their Germans.
