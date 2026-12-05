#!/bin/bash
# After a volume's pages are OCR'd: repair pages read by older code, retry
# badly verified pages at other skews, then relabel, assemble and geocode.
# Usage: scripts/finish_volume.sh <tag> <pages dir> <first page> <last page>
# SK_EXTRA (e.g. --redo-before=<time>) is passed to the first pass, as in
# queue_skorowidz_volume.sh.
set -u
cd "$(dirname "$0")/.."
tag=$1; dir=$2; first=$3; last=$4
PY=".venv/bin/python -I -W ignore"
pages=$(for i in $(seq "$first" "$last"); do printf "$dir/p-%03d.jpg " "$i"; done)
$PY scripts/skorowidz_ocr.py "$tag" $pages ${SK_EXTRA:-}   # pages missing, failed or stale
$PY scripts/skorowidz_ocr.py "$tag" $pages --below-retry
$PY scripts/skorowidz_ocr.py "$tag" $pages --skew-retry
$PY scripts/skorowidz_ocr.py "$tag" --relabel | grep -v "labels changed: 0"
case "$tag" in poznanskie|pomorskie) $PY scripts/skorowidz_digits.py "$tag" ;; esac   # parts in small type
$PY scripts/skorowidz_assemble.py "$tag" | grep "locality rows\|found by their sums"
$PY scripts/geocode_localities.py "$tag" | tail -1
echo "FINISH_DONE $tag"
