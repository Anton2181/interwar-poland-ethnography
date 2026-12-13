# Handoff (6 December 2026)

This note is for whoever picks the project up next, a person or a new Claude
session. It covers where things stand, what was being done when work
stopped, and what to do next. The method and results are in the other docs;
this note points to them rather than repeating them.

## The project in brief

The goal is an ethnographic map of the Second Polish Republic around 1931
that treats the censuses as biased sources and reports ranges, not single
numbers.

- **The 1921 and 1931 censuses under-count minorities** in contested areas:
  - 1921 recorded nationality;
  - 1931 recorded mother tongue, with "tutejszy" in Polesie and Polish
    declared by Greek Catholics and Jews.
- **Religion is the anchor.** It is the most reliable census variable.
- **The disputed religion × language cells** are reallocated under three
  documented scenarios: `polish_max`, `best` and `minority_max`
  (`config/scenarios.yaml`).
- **The powiat model** is downscaled to about 64,000 localities from the 1921
  *Skorowidz miejscowości*, each scaled to 1931 by the growth of its own
  gmina.

**Where it is kept.** The GitHub repository is
`Anton2181/interwar-poland-ethnography`, branch `claude/save-progress`. A
push to `main` was refused by the cloud session's permission check, so the
work is on this branch. Merge it into `main` when you are ready.

## What to read first

| File | What it covers |
|---|---|
| `README.md` | every script and config file, data sources, how to run |
| `docs/model_v0.md` | the model (v0, v1, v2), current national totals, Tabl. 10 status, limits |
| `docs/sources_and_parameters.md` | the evidence for each scenario parameter and how far it is settled; the Galicia section has the 1931 Tabl. 10 shares and Kubijovyč's 1939 figures |
| `docs/skorowidz1921.md` | the 1921 locality gazetteer: OCR, checks, geocoding |
| `docs/gmin1931.md` | the 1931 gmina index (gmina populations 1921 and 1931) |
| `docs/plebiscite1921.md`, `docs/sejm_slaski1930.md` | Upper Silesia by gmina: the 1910 census, the 1921 plebiscite and the 1930 Sejm vote |

## Current results

National totals in thousands, from model v2 (`docs/model_v0.md`):

| Group | Census literal | polish_max | best | minority_max |
|---|---:|---:|---:|---:|
| Poles | 21,998 | 22,175 | 20,784 | 19,960 |
| Ukrainians (with Ruthenians) | 4,441 | 4,354 | 4,827 | 5,369 |
| Belarusians | 990 | 900 | 1,312 | 2,163 |
| Polesians (tutejsi) | 707 | 707 | 707 | 0 |
| Jews | 2,734 | 2,734 | 3,129 | 3,129 |
| Germans | 741 | 741 | 881 | 982 |
| Lithuanians | 84 | 84 | 103 | 179 |
| Russians | 139 | 139 | 92 | 55 |

The main maps are in `outputs/maps/`:

- `localities_1931_estimate.png`: one panel per group. Dark means the
  locality is in the group under every scenario; light means the scenarios
  disagree.
- `v2_group_shares_best.png` and `v2_uncertainty.png`: shares and ranges by
  powiat.
- `silesia_german_1910_1921_1930_1931.png`: Polish Upper Silesia by gmina.

## Setting up a new session

- **Python.** Use Python 3.13 in a `.venv`, then
  `pip install -r requirements.txt`. The file is frozen from the working
  environment of 6 December.
- **System tools.**
  - `tesseract` 5, with the language packs pol, ukr, rus, bel, deu and eng;
  - `pdftotext` (poppler).
  - `scripts/tess_capi.py` calls the system libtesseract through ctypes.
- **Downloads.** The downloaded sources (`data/raw/`, about 3.1 GB) are
  not in git. Only each download's `SOURCE.txt` is kept. The fetch scripts
  download them again:
  - `fetch_mbc_volumes.sh` for the 1921 gazetteer volumes;
  - `fetch_commons_table_pages.py` for the 1931 census pages;
  - `fetch_demoscope1897.py` for the 1897 census.
- **What runs without the downloads.** The processed tables
  (`data/processed/`) and the OCR results (`data/interim/`) are in git. The
  model, the downscaling and the maps can be rerun without downloading
  anything:

  ```
  python scripts/model_v0.py --v2
  python scripts/make_maps_v0.py v2
  python scripts/downscale_localities.py
  python scripts/make_locality_map_1931.py
  python scripts/make_silesia_map.py
  ```

## Work in progress: Tabl. 10 for the rest of Poland

Tabl. 10 of each 1931 voivodeship volume cross-tabulates religion by mother
tongue for four sections: all areas, towns, towns over 20,000 and
countryside. Model v2 uses it as the seed for each voivodeship. Where a
section is missing, v2 falls back to a guessed seed.

The guessed seed has proved wrong where it was tested. In Stanisławów and
Tarnopol it doubled the Greek Catholics with Polish mother tongue, so the
reading is worth finishing.

The table gives the cells that pass their checks out of those read. They
are counted from `data/processed/tabl10/*.csv`. A dash means the section is
not read at all.

| Voivodeship | All areas | Towns | Towns > 20k | Countryside |
|---|---|---|---|---|
| Białostockie | 390/507 | 390/507 | 390/507 | 351/468 |
| Kieleckie | 234/468 | – | 195/468 | – |
| Lwowskie (without the city) | 312/507 | 429/507 | 351/507 | 351/507 |
| Nowogródzkie | 390/507 | 468/507 | 507/507 | 468/507 |
| Poleskie | 429/507 | 429/507 | 390/507 | 429/507 |
| Pomorskie | 468/507 | 507/507 | 468/507 | 507/507 |
| Poznańskie | 507/507 | 507/507 | 507/507 | 507/507 |
| Stanisławowskie | 39/234 | 507/507 (by hand) | 39/39 | 195/390 |
| Tarnopolskie | 507/507 (by hand) | 507/507 (by hand) | – | 507/507 (all areas − towns) |
| Wileńskie (without the city) | 507/507 | 390/507 | – | 468/507 |
| Wołyńskie | 208/234 (towns + countryside, partial) | 286/507 | 312/507 | 351/507 |
| Lubelskie, Krakowskie, Warszawskie, Łódzkie, Śląskie | – | – | – | – |

Tarnopol was finished on 6 December. Its towns page (p. 58) was read by
hand, and its countryside is all areas less towns, so pages 59–60, which
Commons kept refusing, were not needed.

### How to read a voivodeship's Tabl. 10

1. **Fetch.** Run
   `fetch_commons_table_pages.py data/raw/census1931/urls.tsv data/raw/census1931/thumbs <slug>`
   in the background. It waits 8 s between pages and backs off from 30 s to
   600 s when Commons answers HTTP 429 (too many requests).
   `scripts/queue_tabl10_galicia.sh` shows a whole queue.
2. **Check the pages.** The page log
   `data/raw/census1931/thumbs/<slug>/pages.log` gives each page's table
   number. `file p0NN.jpg` must say JPEG; delete any HTML error page and
   fetch again.
3. **OCR.** Run `run_tables.py <slug> <pages>`. Add `--table=10` if a page
   heading is unreadable.
4. **Read missing rows by hand.** Where the OCR fails a block, read the
   *razem* rows off the scan into `config/tabl10_manual.csv` (format below).
   Two sections are enough: the assembler derives the third (all areas =
   towns + countryside).
5. **Assemble.** Run `assemble_tabl10.py <slug>`.
6. **Rebuild.** Run `model_v0.py --v2`, `make_maps_v0.py v2`,
   `downscale_localities.py` and `make_locality_map_1931.py`.
7. **Update the docs.**
   - In `docs/model_v0.md`, update the Tabl. 10 status table and the
     national totals.
   - Where the voivodeship bears on a parameter, add it to
     `docs/sources_and_parameters.md`.

**The hand-read rows.** Each row of `config/tabl10_manual.csv` is one
religion's *razem* (both sexes) row of one section:

```
volume,section,religion,page,total,pl,ukr,rus,bel,ru,cz,lit,de,yi,he,other,notgiven,note
```

`assemble_tabl10.py` checks that the total equals the sum of the language
columns, and refuses a row that does not add up. Before entering a section,
also check that each column of the religion rows adds up to the section's
*Ogółem* row. Read every figure off the page itself, at full size: the
1280 px thumbnail can be read in three horizontal strips.

### Next

1. **Tabl. 11 and 12 for the Galician powiats** (Lwów, Stanisławów,
   Tarnopol). Model v2 fits a powiat's towns and countryside apart only
   where these per-powiat tables are read (`docs/model_v0.md`, v2). They
   are read for 47 powiats so far, none of them in Galicia. Until then
   the Galician towns and countryside seeds of Tabl. 10 have no effect. This
   is where the Polish-speaking Greek Catholics are concentrated in towns,
   at 1.7–2.5 times the rural share. Use `assemble_powiat_tables.py`.
   - Started on 6 December. Lwów p. 68 is OCR'd, with 12 of 17 blocks
     verified. Lwów pp. 69–76 are still to OCR. The Tabl. 11/12 pages are
     Lwów pp. 68–76 and Stanisławów pp. 56–59 (p. 57 must be fetched
     again). For Tarnopol, the pages after p. 59 are not fetched yet.
2. **Lubelskie and Krakowskie Tabl. 10.** Their thumbnails are not fetched
   yet; the slugs are in `data/raw/census1931/urls.tsv`.
   - Lublin matters for the Chełm and Podlasie Orthodox: the Ukrainian and
     Belarusian split, and Polish declared by the Orthodox.
   - Kraków matters for the Lemko powiats (Nowy Sącz, Gorlice) and for the
     Jews.
3. **Wołyń "all areas" and the Stanisławów countryside.** The OCR failed
   on most of their cells.
   - Six Wołyń all-areas blocks already come from towns plus countryside
     (total, ev_uni, ochr, orth, undet, jew). Seven religion blocks remain
     missing. Check the component rows before deriving any more.
   - Otherwise, read the *razem* rows by hand.
4. **Kielce towns, Wilno towns over 20k.**

## Open questions and leads

- **Kubijovyč's 1939 estimate exceeds the model.** His figures, as quoted
  by the IPiEND monograph of 2017, give more Ukrainians in Stanisławów and
  Tarnopol than the census counted Greek Catholics. His book (1983) could
  not be opened online (the NBUV and Diasporiana copies are blocked to
  automated access). His correction is therefore one of religion, which the
  model does not make.
  - The way to test it is the Greek Catholic diocesan schematisms of the
    1930s, which count the faithful by parish.
  - Section 3 of `docs/sources_and_parameters.md` has the comparison.
  - The book is in copyright: use its figures with citation, and keep any
    scans out of git.
- **Assumed parameters** (`docs/sources_and_parameters.md`, section 5):
  - `rc_ukr_to_ukr` (Roman Catholics speaking Ukrainian, the *latynnyky*);
  - the Orthodox reallocations;
  - `rc_bel_to_bel`, `rc_polish_to_lit`;
  - `ev_nonde_to_de_east`.

  The table there names the evidence that would settle each, for example
  the EWZ resettlement counts of 1939–41 for the eastern Germans.
- **Other leads not yet followed:**
  - minority-school statistics;
  - Polish-speaking Evangelicals in Cieszyn Silesia;
  - verify the available but inconsistent Oszmiana Table 12 transcription;
  - the build is now automated in `scripts/rebuild.py`.

## Pitfalls met so far

- **Wikimedia Commons** rate-limits page thumbnails with HTTP 429. Keep the
  fetch slow. A failed page is saved as an HTML error page under a `.jpg`
  name, so check it with `file`.
  - The `volume.pdf` files fetched from Commons are HTML error pages, not
    PDFs; use the thumbnails.
  - Retrying the Wikipedia or Commons API straight after a 429 does not
    help.
- **Blocked sites.** Some sites block automated access: Cloudflare, the
  Diasporiana cookie gate, NBUV and academia.edu. Do not try to get round
  them. Look for another copy, or ask the user for one.
- **Downloads.** Downloaded files are untrusted. Keep each in its own
  directory and run Python with `-I` when reading them.
- **The 1931 OCR.** Every block is checked arithmetically (r = m + k, and
  each total is the sum of its columns). Use only the cells that pass, and
  read the others by hand rather than guessing.
- **The 1921 gazetteer.** Gmina rows are sometimes misread as towns, and
  the parts in Poznań and Pomorze are printed in small type. Both are
  handled: see `docs/skorowidz1921.md` and `config/skorowidz1921_fixes.csv`.
- **The Silesian gmina index** uses three sources (1910, 1921, 1930). The
  1930 Lubliniec figures are by polling district, not by gmina.

## 12 December 2026 update

Lwów Tabl. 11 p. 68 is assembled. Five powiats match all 35 district
checks. The unnamed 69,521 block remains unidentified. Kolbuszowa is
the 69,565 block (6,765 urban plus 62,800 rural). The assembler now
assigns exact populations before approximate matches across the volume.

Rebuilding Tabl. 12 improved district checks for Białostockie from
91/108 to 99/99 (11 instead of 12 matches) and Pomorskie from 127/153
to 152/153. Review the remaining discrepancy and unmatched groups.
Before the joint model extension, v2 fitted 47 powiats separately. Only Tucholski and Świecki
changed in the rounded identity table. All v2 powiat map color bins and
rounded national labels are unchanged, so the existing images still apply.

Next recover the Commons source list (data/raw/census1931/urls.tsv is
absent from this checkout) and fetch Lwów pp. 69–76. Reassemble the
whole volume so the final Lesko blocks on p. 68 can join the next page.

### Checks on individual districts

* Morski, Tabl. 12, Pomorskie page 66. Russian totals read 4 overall,
  1 urban and 6 rural. The district dataset gives 7. The all-area
  language counts exceed the population by 697 and the rural German
  count alone exceeds the district German total. Keep these rows
  unverified until the scan can be checked.
* Ostrów Mazowiecka, Tabl. 11, Białostockie p. 58. The ev_uni column
  reads 1 overall and 4 rural, implying −3 urban. The assembler flags
  all three blocks as conflicting. The raw figures remain for review.
  This district was already outside the 47 separate fits.
