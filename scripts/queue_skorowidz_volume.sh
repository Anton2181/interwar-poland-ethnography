#!/bin/bash
# Resumable OCR of one gazetteer volume: queue_skorowidz_volume.sh <tag> <pages dir> <first> <last> [wait-pid]
# Pages already OCR'd are skipped (SK_EXTRA=--redo-before=<time> redoes older ones).  With wait-pid, starts when that process has ended.
cd "$(dirname "$0")/.."
TAG=$1; D=$2; A=$3; B=$4
[ -n "$5" ] && while kill -0 "$5" 2>/dev/null; do sleep 30; done
f=(); for i in $(seq "$A" "$B"); do f+=("$D/p-$(printf %03d $i).jpg"); done
.venv/bin/python -I -W ignore scripts/skorowidz_ocr.py "$TAG" "${f[@]}" $SK_EXTRA
echo "SK_VOLUME_DONE $TAG"
