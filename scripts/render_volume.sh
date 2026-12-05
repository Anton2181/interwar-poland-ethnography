#!/bin/bash
# Render a gazetteer PDF to page images at 150 ppi, numbered from p-000 (cover).
# Usage: render_volume.sh <volume dir containing volume.pdf>
set -e
D="$1"
mkdir -p "$D/pages"
nice -n 10 pdftoppm -r 150 -jpeg "$D/volume.pdf" "$D/pages/t"
cd "$D/pages"
for f in t-*.jpg; do n=${f#t-}; n=${n%.jpg}; mv "$f" "p-$(printf %03d $((10#$n - 1))).jpg"; done
echo "$D: $(ls | wc -l) pages"
