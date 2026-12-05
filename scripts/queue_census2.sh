#!/bin/bash
# Second pass over finished volumes after the two-row block fix (2026-12-05):
# pages written before CUT are redone.  Waits for queue_census.sh to finish.
cd "$(dirname "$0")/.."
until grep -q QUEUE_DONE data/interim/census1931/run_queue.log; do sleep 60; done
CUT=--redo-before=2026-12-05T12:55:00
PY=".venv/bin/python -I -W ignore scripts/run_tables.py"
W=data/raw/census1931/pbc_biaman
$PY Woj_wileńskie $W/2110_wilenskie/pages/s02{0,1}{L,R}.png $CUT
$PY Woj_nowogródzkie $W/2109_nowogrodzkie/pages/s024R.png $W/2109_nowogrodzkie/pages/s02{5,6,7}{L,R}.png $CUT
$PY Woj_pomorskie data/raw/census1931/kpbc_pomorskie/extracted/drugi_woj.pom000{58..67}_0001.djvu $CUT
$PY Woj_białostockie data/raw/census1931/thumbs/Woj_białostockie/p05{3..9}.jpg data/raw/census1931/thumbs/Woj_białostockie/p06{0..2}.jpg $CUT
echo QUEUE2_DONE
