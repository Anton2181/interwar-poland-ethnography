#!/bin/bash
# Tabl. 10 (religion x mother tongue) for the Galician voivodeships
# (2026-12-06): fetch the Tarnopol pages Commons refused before (HTTP 429),
# then OCR the Tabl. 10 pages of Tarnopol and the rest of Lwów (64-66: towns
# and countryside).  Stanisławów (52-55) runs on its own.
# Usage: queue_tabl10_galicia.sh <pid of a run to wait for, or 0>
cd "$(dirname "$0")/.."
LOG=data/interim/census1931/run_tabl10_galicia.log
PY=".venv/bin/python -I -W ignore"
T=data/raw/census1931/thumbs
$PY scripts/fetch_commons_table_pages.py data/raw/census1931/urls.tsv $T Woj_tarnopolskie >> $LOG 2>&1
while [ "$1" != "0" ] && kill -0 "$1" 2>/dev/null; do sleep 30; done
pages=$(awk -F'\t' '$2 == 10 {printf "p%03d.jpg\n", $1}' $T/Woj_tarnopolskie/pages.log | sort -u)
first=$(echo "$pages" | head -1 | tr -dc 0-9)
# the page before the first one classified 10 often opens the table ("Tabl. 10-17" heading)
[ -n "$first" ] && pages="$(printf 'p%03d.jpg' $((10#$first - 1)))
$pages"
files=""; for p in $pages; do [ -f $T/Woj_tarnopolskie/$p ] && files="$files $T/Woj_tarnopolskie/$p"; done
echo "Tarnopol Tabl. 10 pages:$files" >> $LOG
[ -n "$files" ] && $PY scripts/run_tables.py Woj_tarnopolskie $files >> $LOG 2>&1
$PY scripts/run_tables.py Woj_lwowskie $T/Woj_lwowskie/p06{4,5,6}.jpg >> $LOG 2>&1
echo QUEUE_TABL10_GALICIA_DONE >> $LOG
