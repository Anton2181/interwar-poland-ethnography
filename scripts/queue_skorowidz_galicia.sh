#!/bin/bash
# Resumable OCR queue for the Galician volumes of the 1921 Skorowidz
# (t. XIV Stanisławowskie p-015..037, t. XV Tarnopolskie p-014..042).
# Pages already OCR'd are skipped.
cd "$(dirname "$0")/.."
R=data/raw/skorowidz1921
f=(); for i in $(seq 15 37); do f+=("$R/pbc_3114/pages/p-$(printf %03d $i).jpg"); done
.venv/bin/python -I -W ignore scripts/skorowidz_ocr.py stanislawowskie "${f[@]}"
f=(); for i in $(seq 14 42); do f+=("$R/pbc_3115/pages/p-$(printf %03d $i).jpg"); done
.venv/bin/python -I -W ignore scripts/skorowidz_ocr.py tarnopolskie "${f[@]}"
echo "SK_GAL_DONE"
