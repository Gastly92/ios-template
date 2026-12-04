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
# fails, saying to push a commit.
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
if out=$(gh api -X POST \
  "repos/$repo/actions/jobs/$job/rerun" \
  2>&1); then
  echo "Re-running CI Gate of run $run."
  exit 0
fi
echo "$out"
# GitHub re-runs a job only up to 30 days
# after its run was first made (a re-run
# doesn't extend it, so not the latest
# attempt's run_started_at), and a run
# started by hand (or by CI's token)
# doesn't count as the PR's required
# check: only a push starts a run that
# does.
made=$(gh api \
  "repos/$repo/actions/runs/$run" \
  --jq .created_at)
made=$(date -d "$made" +%s)
age=$(( ($(date +%s) - made) / 86400 ))
if [ "$age" -ge 30 ]; then
  echo "::error::Run $run is $age days" \
    "old, too old to re-run, so CI Gate" \
    "can't read the label: push a commit" \
    "to $branch to run CI again."
else
  echo "::error::Couldn't re-run CI Gate" \
    "of run $run (above). Re-run this job" \
    "to try again."
fi
exit 1
