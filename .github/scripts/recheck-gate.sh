#!/usr/bin/env bash
# Re-runs CI Gate of the PR head's latest
# iOS Build run from the PR, so it reads the
# `record-snapshots` label again: failing
# while recording (record-snapshots.yml's
# hold job), passing once it's off (its
# release job). Waits for that run first:
# a gate still running may have read the
# label before it changed, and a run can't
# be re-run until it ends. No run yet: its
# gate will read the label itself.
# If GitHub won't re-run it (too old or
# re-run 50 times), fails, saying to push
# a commit.
# Needs PR and GH_TOKEN (actions: write).
set -euo pipefail

repo=$GITHUB_REPOSITORY
pr=$(gh api "repos/$repo/pulls/$PR")
sha=$(jq -r .head.sha <<< "$pr")
branch=$(jq -r .head.ref <<< "$pr")
from=$(jq -r .head.repo.id <<< "$pr")
# Only iOS Build's own runs for this PR (a
# run started by hand or by CI's token, or
# another PR's run on the same commit,
# isn't this PR's required check), and not
# a recording, which is listed under its
# caller, record-snapshots.yml. A run
# from a fork names no PR, so its head
# repository and branch pick it, unless
# another PR, even a closed one (its runs
# stay), had that head at this commit.
if [ "$from" != "$(jq -r .base.repo.id \
  <<< "$pr")" ]; then
  owner=$(jq -r .head.repo.owner.login \
    <<< "$pr")
  heads=$(gh api -X GET "repos/$repo/pulls" \
    -f head="$owner:$branch" -f state=all \
    -f per_page=100 --jq "[.[]
      | select(.head.sha == \"$sha\")]
      | length")
  if [ "$heads" -gt 1 ]; then
    echo "::error::Several PRs came from" \
      "$owner:$branch at $sha, so their" \
      "runs can't be told apart: CI Gate" \
      "can't be re-run for #$PR."
    exit 1
  fi
fi
runs="repos/$repo/actions/workflows"
runs+="/ios-build.yml/runs"
pick="[.[] | select(.pull_requests
  | any(.number == $PR))][0]
  // [.[] | select(.pull_requests == []
    and .head_repository.id == $from)][0]"
while :; do
  # Also when it was made and how many
  # times it ran, read now in case GitHub
  # refuses the re-run below.
  line=$(gh api -X GET "$runs" \
    -f head_sha="$sha" -f branch="$branch" \
    -f event=pull_request -f per_page=100 \
    --jq ".workflow_runs | $pick // empty"'
      | "\(.id) \(.status)"
      + " \(.run_attempt) \(.created_at)"')
  if [ -z "$line" ]; then
    echo "No iOS Build run for $sha yet;" \
      "its gate will read the label."
    exit 0
  fi
  read -r run status tries made <<< "$line"
  # A run held for approval ("Approve and
  # run") has no jobs to wait for.
  case $status in
    completed | action_required) break ;;
  esac
  echo "Waiting for run $run ($status)."
  sleep 30
done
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
# GitHub re-runs a run only up to 30 days
# after it was first made (a re-run
# doesn't extend that) and 50 times (each
# job re-run counts; attempt 1 is the
# first run, so 51 is the last). Then only
# a push starts a new run, which the PR's
# required check reads.
made=$(date -d "$made" +%s)
age=$(( ($(date +%s) - made) / 86400 ))
if [ "$age" -ge 30 ] || [ "$tries" -gt 50 ]
then
  echo "::error::Run $run is $age days" \
    "old and ran $tries times, so GitHub" \
    "won't re-run it and CI Gate can't" \
    "read the label: push a commit to" \
    "$branch to run CI again."
else
  echo "::error::Couldn't re-run CI Gate" \
    "of run $run (above). Re-run this job" \
    "to try again."
fi
exit 1
