#!/usr/bin/env bash
# Re-runs CI Gate of the PR head's latest
# iOS Build run, so it reads the
# `record-snapshots` label again: failing
# while recording (record-snapshots.yml's
# hold job), passing once it's off (its
# release job). Waits for that run first:
# a gate still running may have read the
# label before it changed, and a run can't
# be re-run until it ends. No run yet: its
# gate will read the label itself.
# If GitHub won't re-run it (too old),
# starts a new run on the branch instead.
# Needs PR and GH_TOKEN (actions: write).
set -euo pipefail

repo=$GITHUB_REPOSITORY
pr=$(gh api "repos/$repo/pulls/$PR")
sha=$(jq -r .head.sha <<< "$pr")
branch=$(jq -r .head.ref <<< "$pr")
# Only iOS Build's own runs: a recording
# is listed under its caller,
# record-snapshots.yml.
runs="repos/$repo/actions/workflows"
runs+="/ios-build.yml/runs"
while :; do
  run=$(gh api -X GET "$runs" \
    -f head_sha="$sha" -f per_page=1 \
    --jq '.workflow_runs[0] // empty
      | "\(.id) \(.status)"')
  if [ -z "$run" ]; then
    echo "No iOS Build run for $sha yet;" \
      "its gate will read the label."
    exit 0
  fi
  [ "${run#* }" = completed ] && break
  echo "Waiting for run ${run% *}" \
    "(${run#* })."
  sleep 30
done
run=${run% *}
job=$(gh api -X GET \
  "repos/$repo/actions/runs/$run/jobs" \
  -f per_page=100 \
  --jq '.jobs[]
    | select(.name == "CI Gate") | .id')
if [ -z "$job" ]; then
  echo "Run $run has no CI Gate."
  exit 0
fi
if gh api -X POST \
  "repos/$repo/actions/jobs/$job/rerun" \
  > /dev/null; then
  echo "Re-running CI Gate of run $run."
  exit 0
fi
# GitHub re-runs a job only up to 30 days
# after its run started: a new run on the
# branch has a gate that reads the label.
gh workflow run ios-build.yml --ref "$branch"
echo "Run $run can't be re-run; started a" \
  "new iOS Build run on $branch."
