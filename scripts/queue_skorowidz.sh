#!/bin/bash
# Resumable OCR queue for the 1921 Skorowidz (Polesie volume): worker $1 of $2
# takes every $2-th page.  Pages written before CUT are redone (older code).
cd "$(dirname "$0")/.."
W=${1:-0}; N=${2:-1}
CUT=--redo-before=2026-12-05T12:20:00
P=data/raw/skorowidz1921/pbc_3106_poleskie/pages
files=()
for i in $(seq 13 94); do
  [ $(( (i - 13) % N )) -eq "$W" ] && files+=("$P/p-$(printf %03d "$i").jpg")
done
.venv/bin/python -I -W ignore scripts/skorowidz_ocr.py poleskie "${files[@]}" $CUT
echo "SK_DONE worker $W"
