#!/bin/sh
# Build the SiLaw library, then kernel-check every generated shard in Gen/.
# Usage: sh tools/build-all.sh [jobs]
set -e
cd "$(dirname "$0")/.."
JOBS="${1:-1}"
lake build SiLaw
FAILED=0
if [ "$JOBS" -gt 1 ]; then
  if ! ls Gen/*.lean | xargs -P "$JOBS" -I{} sh -c 'sh tools/check-shard.sh "$1" && echo "PASS $1" || { echo "FAIL $1"; exit 1; }' _ {}; then
    FAILED=1
  fi
else
  for f in Gen/*.lean; do
    if sh tools/check-shard.sh "$f"; then
      echo "PASS $f"
    else
      echo "FAIL $f"
      FAILED=1
    fi
  done
fi
if [ "$FAILED" -ne 0 ]; then
  echo "BUILD-ALL DONE: FAILURES PRESENT"
  exit 1
fi
echo "BUILD-ALL DONE"
