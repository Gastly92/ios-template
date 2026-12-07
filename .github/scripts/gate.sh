#!/usr/bin/env bash
# CI Gate, the check that says whether CI
# passed (the main ruleset requires it).
# Passes when every job it needs passed or
# was skipped (a docs-only PR skips the
# build). A snapshot recording holds the
# merge with a check of its own, the
# Snapshots status (snapshot-status.sh),
# pending rather than failed, so this
# doesn't read labels.
# Needs NEEDS (the gate's `needs` as JSON).
set -euo pipefail

jq -r 'to_entries[]
  | "\(.key): \(.value.result)"' \
  <<< "$NEEDS"
bad=$(jq -r '[to_entries[]
  | select(.value.result
    | IN("success", "skipped") | not)
  | .key] | join(" ")' <<< "$NEEDS")
if [ -n "$bad" ]; then
  echo "::error::Didn't pass: $bad."
  exit 1
fi
