# Interwar Poland ethnographic map: reconstruction from biased censuses

[Compare a settlement with its municipality](docs/PROJECT.md#comparing-a-settlement-with-its-municipality)

[Trace a settlement to its census row](docs/PROJECT.md#tracing-settlement-counts)

[Which census counts enter the model](docs/PROJECT.md#which-census-counts-enter-the-model)

[Find 1931 municipal entries without markers](docs/gmin1931.md#municipal-entries-without-markers)

[Building counts and population estimates](docs/gmin1931.md#building-counts-across-the-municipal-index) · [Provincial error map](outputs/maps/index_growth.png)

[Search unplaced 1921 returns by district](docs/gmin1931.md#unplaced-1921-returns) · [Download crosswalk](outputs/coverage/unlocated_returns.csv)

[Vilna language evidence](research/wilno/README.md) · [Kubijovyč’s Galicia estimates (noncommercial)](research/galicia1939/README.md)

[Source register and Central Lithuania](docs/SOURCE_REGISTER.md) · [Wilno reference map](outputs/maps/wilno_reference.png)
[Testing rural population growth](docs/gmin1931.md#predicting-rural-growth-with-withheld-census-counts) · [Prediction error map](outputs/maps/growth_holdout.png)
[Experimental rural growth layer](docs/gmin1931.md#rural-growth-trial-in-the-atlas)
[Growth stability by district](outputs/maps/growth_stability.png) · [Eight-grid comparison](docs/gmin1931.md#sensitivity-to-the-test-grid)

[Project status, coverage reports and rebuild instructions](docs/PROJECT.md)
[Download the GIS package](outputs/interwar_poland.gpkg) · [Layer guide](docs/PROJECT.md#gis-package)

[Explore 1921 census records, 1931 estimates and district coverage offline](outputs/maps/settlements.html) · Download the HTML and open it in a current browser.
Choose **Population data** to switch between years. Use **Equal size** and
**Multiple groups** together to compare local shares across settlements.
Use **Plurality** on either the settlement or district map for a single
colour per leading group. **Municipal populations · 1931** shows the
[provisional census returns](docs/gmin1931.md#municipal-populations-map)
separately. Search by municipality, district or Wikidata identifier.
Use **Municipal view** to [compare disputed locations](docs/gmin1931.md#comparing-pairs-in-the-offline-atlas) and open the linked settlement records.


Goal: a detailed ethnographic map of the Second Polish Republic around 1931,
with explicit uncertainty. The official censuses (1921 nationality, 1931 mother
tongue) are known to under-count minorities in contested areas. This project:
- anchors on religion, the most reliable census variable;
- reallocates the disputed religion × language cells under documented
  scenarios;
- reports ranges, not single numbers.

## Layout

| path | contents |
|---|---|
| `docs/HANDOFF.md` | **start here**: state of the work, the step in progress, next steps, pitfalls |
| `requirements.txt` | Python packages (frozen from the working environment) |
| `config/scenarios.yaml` | every modelling assumption, per scenario |
| `scripts/build_base_table.py` | powiat base table (1931 + 1921 margins) and boundaries |
| `scripts/model_v0.py` | IPF cross-table estimate + identity reallocation |
| `scripts/make_maps_v0.py` | static small-multiple maps |
| `scripts/table_ocr.py`, `page_pipeline.py`, `validate_blocks.py`, `run_tables.py` | OCR of the 1931 census tables (Tabl. 10–12) with arithmetic verification (r = m + k, totals = sum of columns) |
| `scripts/assemble_tabl10.py`, `config/tabl10_manual.csv` | voivodeship religion × mother-tongue cross-tables (Tabl. 10) with section, sum, parent-bound and external-anchor checks; blocks the OCR could not read are taken from the hand-read razem rows (Stanisławów towns, Tarnopol all areas), each checked to add up |
| `scripts/queue_tabl10_galicia.sh` | fetch the Tarnopol Tabl. 10 pages from Commons (rate-limited) and OCR them with the rest of Lwów's |
| `scripts/assemble_powiat_tables.py` | per-powiat Tabl. 11 (religion) and 12 (mother tongue), all areas / towns / countryside, matched to the district dataset |
| `scripts/skorowidz_ocr.py`, `skorowidz_assemble.py` | 1921 locality gazetteer (*Skorowidz miejscowości*): row OCR verified by pop = men + women = Σ religion = Σ nationality; gmina totals check; `--skew-retry` re-reads badly verified pages at other skew estimates; `--below-retry` re-reads pages whose last rows fell under the detected table bottom |
| `scripts/finish_volume.sh` | after a volume is OCR'd: repair pages read by older code (`--below-retry`), `--skew-retry`, relabel, digit heights (Poznań, Pomorze), assemble, geocode |
| `scripts/skorowidz_digits.py` | type size of each row's figures (Poznań, Pomorze: communes in large type, their parts in small type), cached per page for the assembler |
| `config/skorowidz1921_fixes.csv` | scan-checked corrections for large places (garbled names, rows read one off, totals read as towns, misread powiat and gmina names), applied by the assembler |
| `scripts/downscale_localities.py` | the powiat model downscaled to the 1921 localities: per-locality religion x language fit to its 1921 margins (seeded by the powiat's 1931 cells), the model's identity rules per scenario, then fitted to the powiat's 1931 group totals; the Wilno land and Upper Silesia (no 1921 census) as their 1931 gminas |
| `scripts/skorowidz_gmin1931.py` | 1931 gmina populations (*Skorowidz gmin* 1931, from the PDF text layer; all three parts), checked against the printed powiat and voivodeship totals → `data/processed/gmin1931/` (`docs/gmin1931.md`) |
| `scripts/gmina_growth.py` | each 1921 locality's 1932 gmina in the gmina index (by its gmina's or its own name, within its powiat), and that gmina's growth 1921–1931, for the downscaling; a gmina whose 1921 people differ from the gazetteer's (redrawn by 1932) is not used |
| `scripts/geocode_gmina_seats.py` | seats of the 1931 gminas of a region located with GeoNames (plus a hand-checked table for the rest) → `config/gmina_seats_<region>.csv` |
| `scripts/plebiscite1921.py`, `config/plebiscite1921_fixes.csv` | Upper Silesia by commune: 1910 census languages and 1921 plebiscite votes (Dziewulski 1921, tableau III), from the PDF text layer, with arithmetic and line checks and scan-checked corrections → `data/processed/plebiscite1921/communes.csv` (`docs/plebiscite1921.md`) |
| `scripts/plebiscite_gminas.py`, `config/plebiscite1921_gminas.csv` | the plebiscite communes matched to the 322 gminas of 1931 (name, close spelling, by hand) → `data/processed/plebiscite1921/gminas.csv`; the downscaling shares each Silesian powiat's Polish and German people over its gminas by these figures and the 1930 vote |
| `scripts/sejm_slaski1930.py` | Silesian Sejm election of May 1930 by powiat (German lists 35 % of the vote in the former Prussian part), checked against the printed totals; the per-powiat weights of `silesia_rc_polish_to_de` (`docs/sources_and_parameters.md`, section 4) |
| `scripts/sejm_slaski1930_gminas.py`, `config/sejm_slaski1930_fixes.csv`, `config/sejm_slaski1930_gminas.csv` | the same election by gmina, from the PDF text layer: columns by right edge, rows that do not add up read again from the scan (tesseract; kept when exactly one reading adds up), the rest checked by hand; matched to the 1931 gminas (Lubliniec by polling district) → `data/processed/sejm_slaski1930/` (`docs/sejm_slaski1930.md`); the third source of the Silesian gmina index |
| `scripts/make_silesia_map.py` | Polish Upper Silesia by gmina: German share in 1910, in the 1921 and 1930 votes and in the 1931 estimate → `outputs/maps/silesia_german_1910_1921_1930_1931.png` |
| `scripts/make_locality_map_1931.py` | map of the corrected 1931 estimate by locality: one panel per group, dark = in the group under every scenario, light = what the scenarios disagree on → `outputs/maps/localities_1931_estimate.png` |
| `scripts/geocode_localities.py` | 1921 localities → GeoNames points (Polish/Cyrillic phonetic keys, powiat and gmina constraints) |
| `scripts/queue_census.sh`, `queue_census2.sh`, `queue_skorowidz.sh` | resumable OCR queues (`--redo-before=<time>` redoes only pages written by older code) |
| `scripts/tess_capi.py`, `check_tess_capi.py` | in-process tesseract (system libtesseract via ctypes), ~25x faster than one process per cell; the check compares it with the command line on real cells |
| `scripts/queue_chain.sh`, `queue_skorowidz_volume.sh` | gazetteer OCR lanes: volumes one after another; pages that failed are retried on the next run |
| `scripts/make_progress_map.py` | progress map: share of gazetteer table pages OCR'd per volume, and dot density of declared nationality for the volumes mapped so far |
| `scripts/make_dotmap_1921.py`, `calibrate_galicia_1921.py` | dot maps per volume (nationality, religion); village-level religion × nationality crossover bounds in Galicia |
| `scripts/fetch_mbc_volumes.sh`, `render_volume.sh` | Mazowiecka BC downloads (verified TLS with the missing intermediate, `config/certs/`) and page rendering |
| `scripts/fetch_demoscope1897.py`, `parse_demoscope1897.py` | 1897 Russian census, mother tongue per uezd (Demoscope Weekly) |
| `scripts/calibrate_eslav_split.py` | Ukrainian/Belarusian classification bounds per powiat from 1921 and 1897 → `config/eslav_split.csv` |
| `scripts/fetch_commons_table_pages.py`, `split_spreads.py` | page acquisition (Wikimedia Commons thumbnails; two-page spread PDFs) |
| `data/raw/` | sources as downloaded (untouched) |
| `data/interim/census1931/<volume>/*.json` | OCR output per page, with per-block verification status |
| `data/processed/` | base table, model outputs |
| `outputs/maps/` | figures |
| `docs/model_v0.md` | method, results and limitations of the current model |
| `docs/sources_and_parameters.md` | evidence for each scenario parameter, status (calibrated / bounded / assumed) |

## Run

```
python3 -m venv .venv && . .venv/bin/activate && pip install -r requirements.txt
python scripts/build_base_table.py
python scripts/calibrate_eslav_split.py
python scripts/model_v0.py            # v0; --tabl10 for v1, --v2 for v2
python scripts/make_maps_v0.py v1     # maps for a model version
```

## Data sources

* Kiljański, *Interwar Poland database*: powiat boundaries (1934) and
  harmonised 1921/1931 census margins, MIT.
* GUS, *Skorowidz miejscowości Rzeczypospolitej Polskiej* (1923–26), 1921 census
  by locality: Polesie, Galicia (Lwów, Stanisławów, Tarnopol) from Podlaska BC
  (editions 3106, 3113–3115); the other volumes from Mazowiecka BC (editions
  14615–14644, scans by the Centralna Biblioteka Statystyczna). Each download
  has a `SOURCE.txt`. Silesia (t. XVI) was not found online.
* J. Dziewulski (ed.), *Les résultats du plébiscite en Haute-Silésie* (1921),
  tableau III: Upper Silesia by commune, the 1910 Prussian census by mother
  tongue and the 1921 plebiscite votes; Opole Digital Library (edition 12913).
* *Gazeta Urzędowa Województwa Śląskiego* 1930 nr 22: results of the
  Silesian Sejm election of May 1930 by powiat and gmina (Śląska Biblioteka
  Cyfrowa, edition 25115).
* GeoNames country dumps (BY, UA, PL, LT), CC BY 4.0, for geocoding localities.
* Demoscope Weekly, *First General Census of the Russian Empire 1897*,
  mother tongue by uezd (table XIII), for the 1897 language baseline.
* GUS, *Drugi Powszechny Spis Ludności z dn. 9 XII 1931 r.* (Statystyka Polski,
  seria C), voivodeship volumes, from three places:
  - Kujawsko-Pomorska BC: Pomorskie, Poznańskie;
  - Podlaska BC: Wileńskie, Nowogródzkie, Białostockie, m. Wilno;
  - Wikimedia Commons: all volumes, via page thumbnails.
