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
| Poles | 21,999 | 22,189 | 20,778 | 19,944 |
| Ukrainians (with Ruthenians) | 4,441 | 4,352 | 4,826 | 5,369 |
| Belarusians | 990 | 890 | 1,315 | 2,172 |
| Polesians (tutejsi) | 708 | 708 | 708 | 0 |
| Jews | 2,735 | 2,735 | 3,131 | 3,131 |
| Germans | 741 | 741 | 885 | 986 |
| Lithuanians | 73 | 73 | 92 | 168 |
| Russians | 139 | 139 | 93 | 56 |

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
| Kieleckie | – | – | – | 351/507 |
| Lwowskie (without the city) | 312/507 | 429/507 | 351/507 | 351/507 |
| Nowogródzkie | 390/507 | 468/507 | 507/507 | 468/507 |
| Poleskie | 429/507 | 429/507 | 390/507 | 429/507 |
| Pomorskie | 468/507 | 507/507 | 468/507 | 507/507 |
| Poznańskie | 507/507 | 507/507 | 507/507 | 507/507 |
| Stanisławowskie | 39/234 | 507/507 (by hand) | 39/39 | 195/390 |
| Tarnopolskie | 507/507 (by hand) | – | – | – |
| Wileńskie (without the city) | 507/507 | 390/507 | – | 468/507 |
| Wołyńskie | 0/195 | 273/507 | 312/507 | 351/507 |
| Lubelskie, Krakowskie, Warszawskie, Łódzkie, Śląskie | – | – | – | – |

### The step that was running when work stopped

**Tarnopol towns and countryside.** These are pages 58–60 of the
Commons volume `Woj.tarnopolskie`. Commons answers with HTTP 429 (too many
requests) after a few pages.

- Page 58 had been fetched and classified as Tabl. 10.
- Page 59 was still an HTML error page and was being retried.
- The fetch queue is `scripts/queue_tabl10_galicia.sh`. It fetches, then
  OCRs the Tarnopol pages and Lwów's pages 64–66. Its log is
  `data/interim/census1931/run_tabl10_galicia.log`.

The fetched pages are in `data/raw`, so they are not in git. The next
session has to fetch them again:

1. **Fetch.** Run `scripts/queue_tabl10_galicia.sh 0` in the background. It
   waits 8 s between pages and backs off from 30 s to 600 s on a 429.
2. **Check the pages.** The thumbnails are in
   `data/raw/census1931/thumbs/Woj_tarnopolskie/`. `file p0NN.jpg` must say
   JPEG; delete any HTML error pages and fetch again.
3. **OCR.** If the page heading is unreadable, use
   `run_tables.py Woj_tarnopolskie <pages> --table=10`.
4. **Read missing rows by hand.** Where the OCR fails a block, read the
   *razem* rows off the scan into `config/tabl10_manual.csv` (format below).
5. **Assemble.** Run `assemble_tabl10.py Woj_tarnopolskie`.
6. **Rebuild.** Run `model_v0.py --v2`, `make_maps_v0.py v2`,
   `downscale_localities.py` and `make_locality_map_1931.py`.
7. **Update the docs.**
   - In `docs/sources_and_parameters.md`, section 3, fill the "towns /
     countryside" share for Tarnopol, which reads "not yet read".
   - In `docs/model_v0.md`, update the Tabl. 10 status row and the national
     totals.

**The hand-read rows.** Each row of `config/tabl10_manual.csv` is one
religion's *razem* (both sexes) row of one section:

```
volume,section,religion,page,total,pl,ukr,rus,bel,ru,cz,lit,de,yi,he,other,notgiven,note
```

`assemble_tabl10.py` checks that the total equals the sum of the language
columns and refuses a row that does not add up. The rows for all areas must
also add up to the printed voivodeship total. Read every figure off the
page itself, at full size.

### Next after Tarnopol

1. **Lubelskie and Krakowskie Tabl. 10.** Their thumbnails are not fetched
   yet; the slugs are in `data/raw/census1931/urls.tsv`.
   - Lublin matters for the Chełm and Podlasie Orthodox: the Ukrainian and
     Belarusian split, and Polish declared by the Orthodox.
   - Kraków matters for the Lemko powiats (Nowy Sącz, Gorlice) and for the
     Jews.
2. **Wołyń "all areas" and the Stanisławów countryside.** The OCR failed
   on most of their cells.
   - Wołyń's all-areas section can be rebuilt as towns plus countryside,
     as was done for Stanisławów.
   - Otherwise, read the *razem* rows by hand.
3. **Kielce towns, Wilno towns over 20k.**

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
  - Tabl. 12 for Oszmiana powiat;
  - a single `make`-style run script.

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
