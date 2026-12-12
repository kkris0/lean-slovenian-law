#!/bin/sh
# Kernel-check a single generated Lean shard.
# Usage: sh tools/check-shard.sh Gen/sample-01.lean
set -e
cd "$(dirname "$0")/.."
f="${1:?shard file}"
lake env lean "$f"
