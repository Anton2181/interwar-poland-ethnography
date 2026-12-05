#!/bin/bash
# OCR several gazetteer volumes one after another (one CPU lane):
#   queue_chain.sh <wait-pid|-> <tag>:<pages dir>:<first>:<last> ...
# Starts when wait-pid has ended ("-": at once).  Each volume is resumable
# (pages already OCR'd are skipped, pages that failed are tried again), so a
# chain can be re-run to retry failures.
cd "$(dirname "$0")/.."
W=$1; shift
[ "$W" != "-" ] && while kill -0 "$W" 2>/dev/null; do sleep 30; done
for spec in "$@"; do
  IFS=: read -r TAG D A B <<< "$spec"
  scripts/queue_skorowidz_volume.sh "$TAG" "$D" "$A" "$B" >> "data/interim/skorowidz1921/run_${TAG}.log" 2>&1
  tail -n 1 "data/interim/skorowidz1921/run_${TAG}.log"
done
echo "SK_CHAIN_DONE $*"
