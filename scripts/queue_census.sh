#!/bin/bash
# Resumable OCR queue for the 1931 voivodeship volumes (Tabl. 10-12).
# Pages written before CUT were made by older code and are redone; later ones
# are kept, so after a container restart the same command resumes.
cd "$(dirname "$0")/.."
CUT=--redo-before=2026-12-05T03:10:00
PY=".venv/bin/python -I -W ignore scripts/run_tables.py"
T=data/raw/census1931/thumbs
$PY Woj_białostockie $T/Woj_białostockie/p05{3..9}.jpg $T/Woj_białostockie/p06{0..2}.jpg $CUT
$PY Woj_poznańskie data/raw/census1931/kpbc_poznanskie/extracted/drugi_000{60..76}_0001.djvu $CUT
$PY Woj_poleskie $T/Woj_poleskie/p05{0..9}.jpg $T/Woj_poleskie/p060.jpg $CUT
$PY Woj_wołyńskie $T/Woj_wołyńskie/p05{0..9}.jpg $T/Woj_wołyńskie/p060.jpg $CUT
$PY Woj_kieleckie $T/Woj_kieleckie/p05{0..9}.jpg $T/Woj_kieleckie/p06{0..3}.jpg $CUT
echo QUEUE_DONE
