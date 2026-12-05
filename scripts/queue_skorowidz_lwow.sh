#!/bin/bash
# OCR of t. XIII (Lwowskie, p-016..066) after the Stanisławów/Tarnopol queue
# ($1 = its PID) has finished.  Pages already OCR'd are skipped.
cd "$(dirname "$0")/.."
while kill -0 "$1" 2>/dev/null; do sleep 30; done
R=data/raw/skorowidz1921/pbc_3113/pages
f=(); for i in $(seq 16 66); do f+=("$R/p-$(printf %03d $i).jpg"); done
.venv/bin/python -I -W ignore scripts/skorowidz_ocr.py lwowskie "${f[@]}"
echo "SK_LWOW_DONE"
