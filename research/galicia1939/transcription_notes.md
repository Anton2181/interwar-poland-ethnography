# CSV Dataset

## Transcription

The data was transcribed exactly as in the book, except that the abbreviation “к.” was expanded to the full form “коло” in names (additionally, "Заставці кол. Голгочева" was changed to "Заставці коло Голгочева" on page 62). No other manual corrections were made.

## Files

- [galicia-1939_within-ukrainian-ethnic-territory.csv](within.csv) — data for settlements **within the Ukrainian ethnic territory** (per Kubijovyč), pages 3–108.
- [galicia-1939_beyond-ukrainian-ethnic-territory.csv](beyond.csv) — data for settlements **beyond the Ukrainian ethnic territory** where Ukrainians formed a considerable share, pages 108–112.
- [galicia-1939_within-ukrainian-ethnic-territory.validation_report.csv](upstream_checks.csv) — validation report for the first file (see Known Issues below)

## Schema

Below are the CSV columns kept close to the original tables.

### Glossary
- **povit** — county/district (pol. *powiat*).
- **hromada** — town or rural community within a povit.
- **part** — subdivision of a hromada.

### Columns

#### Administrative hierarchy
- **`level`** — what the row describes: `povit`, `hromada` or `part`.
- **`povit_id`** — povit numeric ID (as in the source).
- **`povit_ua`** — povit name (Ukrainian).
- **`povit_pl`** — povit name (Polish).
- **`hromada_id`** — hromada numeric ID within a povit (as in the source).
- **`hromada_type`** — hromada type: `town` or `rural`.
- **`hromada_ua`** — hromada name (Ukrainian).
- **`hromada_pl`** — hromada name (Polish).
- **`part_id`** — label for a hromada part: `2a`/`3b`/`9c` (as in the source).
- **`part_ua`** — part name (Ukrainian).
- **`part_pl`** — part name (Polish).

#### Population
- **`pop_total`** — total population.
- **`pop_ua`** — Ukrainians.
- **`pop_ua_lang_pl`** — Ukrainians using the Polish language.
- **`pop_pl`** — Poles.
- **`pop_pl_kol`** — Polish colonists.
- **`pop_latyn`** — Latynnyky.
- **`pop_jews`** — Jews.
- **`pop_germans_etc`** — Germans and others.

#### Others
- **`marks`** — **semicolon-separated** list of standardized codes reflecting the author’s original symbols.
  Allowed values (code → original symbol → original explanation from the book):
    - `povit_partially_ua` -> `•` → *counties (districts) only partly located within the Ukrainian ethnic territory or containing clusters of Ukrainian population.* (only for `level`=`povit`)
    - `approximate` → `*` → *approximate figures*
    - `estimated` → `**` → *estimated figures*
    - `roman_cath_grouping_approx` → `■` → *approximate grouping of Roman Catholics.*
    - `latynnyky_polonization` → `◇` → *latynnyky, primarily youth, are switching to Polish language-usage.*

  **Format rules:** values are separated by `;` (e.g., `estimated; latynnyky_polonization`).

- **`page`** — page number in the book where the row’s figures appear (integer).

## Known Issues

This dataset is a transcription of the book’s tables; no manual corrections were made. As a result, **all original typos and inconsistencies remain**. We ran automated checks (code in [../validation](https://github.com/kavryn/galicia-1939-kubiyovych/tree/main/validation)) and recorded any detected issues.

* galicia-1939_within-ukrainian-ethnic-territory.csv — **16** validation errors found.
* galicia-1939_beyond-ukrainian-ethnic-territory.csv — **0** validation errors.

All findings for the first file are saved in [galicia-1939_within-ukrainian-ethnic-territory.validation_report.csv](upstream_checks.csv) file.

### What the checks mean

Each row in the validation report has:
- `errorType` — type of the validation error (see below).
- `level` — which table level the row represents (`povit`, `hromada`, or `part`).
- `povit_id`, `hromada_id`, `part_id` — identifiers to locate the row in the main CSV.
- `error_row` — the **row number in the original CSV** where the issue occurs.
- `error_col` — the specific column that failed (e.g., `pop_total`, `pop_ua`, etc.).
- `value` — the value present in the CSV.
- `expected` — the computed value the validator expected.
- `diff` — `value - expected`.
- `page` — the source page in the book.

#### Error types
- **`ROW_TOTAL_MISMATCH`** — The sum of all ethnic-group columns does **not** equal `pop_total` for that row.
- **`POVIT_AGG_MISMATCH`** — For a given **povit**, the sum over all its **hromadas** does **not** match the povit’s value in a particular column indicated by `error_col`.
- **`HROMADA_AGG_MISMATCH`** — For a given **hromada**, the sum over all its **parts** does **not** match the hromada’s value in the column indicated by `error_col`.
