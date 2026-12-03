#!/usr/bin/env bash
# Re-runs CI Gate of the PR head's latest
# finished iOS Build run, so it checks the
# `record-snapshots` label again: failing
# while recording (record-snapshots.yml
# calls this as the label goes on), passing
# once it's off (save-snapshots.sh, when no
# image changed). A run still going checks
# the label itself when its gate runs.
# Needs PR and GH_TOKEN (actions: write).
set -euo pipefail

repo=$GITHUB_REPOSITORY
sha=$(gh api "repos/$repo/pulls/$PR" \
  --jq .head.sha)
# Only iOS Build's own runs: a run the
# label started is listed under its
# caller, record-snapshots.yml.
runs="repos/$repo/actions/workflows"
runs+="/ios-build.yml/runs"
run=$(gh api -X GET "$runs" \
  -f head_sha="$sha" -f per_page=1 \
  --jq '.workflow_runs[0]
    | select(.status == "completed")
    | .id')
if [ -z "$run" ]; then
  echo "No finished iOS Build run for" \
    "$sha; its gate checks the label."
  exit 0
fi
job=$(gh api -X GET \
  "repos/$repo/actions/runs/$run/jobs" \
  -f per_page=100 \
  --jq '.jobs[]
    | select(.name == "CI Gate") | .id')
if [ -z "$job" ]; then
  echo "Run $run has no CI Gate."
  exit 0
fi
gh api -X POST \
  "repos/$repo/actions/jobs/$job/rerun"
echo "Re-running CI Gate of run $run."
