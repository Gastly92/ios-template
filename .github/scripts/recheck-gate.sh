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
# caller, record-snapshots.yml.
runs="repos/$repo/actions/workflows"
runs+="/ios-build.yml/runs"
show='"\(.id) \(.status) \(.run_attempt)'
show+=' \(.created_at)"'
# A run that names this PR, else one that
# names none (a fork's) from its head
# repository. Newest first, so the first
# match wins. Also when it was made and
# how many times it ran, read now in case
# GitHub refuses the re-run below.
find_run() {
  mine="" bare="" page=1 seen=0 total=1
  while [ -z "$mine" ] &&
    [ "$seen" -lt "$total" ]; do
    # GitHub lists at most 1,000 runs: past
    # that, this PR's may not be listed.
    if [ "$seen" -ge 1000 ]; then
      echo "::error::Over 1,000 runs at" \
        "$sha, so #$PR's can't be found:" \
        "push a commit to $branch."
      exit 1
    fi
    list=$(gh api -X GET "$runs" \
      -f head_sha="$sha" \
      -f branch="$branch" \
      -f event=pull_request \
      -f per_page=100 -f page="$page")
    total=$(jq .total_count <<< "$list")
    got=$(jq '.workflow_runs | length' \
      <<< "$list")
    # A short page ends the list, even if
    # runs were deleted since it counted.
    if [ "$got" -lt 100 ]; then
      total=$((seen + got))
    fi
    seen=$((seen + got))
    mine=$(jq -r --argjson pr "$PR" \
      "[.workflow_runs[]
        | select(.pull_requests
          | any(.number == \$pr))][0]
        // empty | $show" <<< "$list")
    if [ -z "$bare" ]; then
      bare=$(jq -r --argjson from "$from" \
        "[.workflow_runs[]
          | select(.pull_requests == []
            and .head_repository.id
              == \$from)][0]
          // empty | $show" <<< "$list")
    fi
    page=$((page + 1))
  done
}
# A run naming no PR could be any PR's
# from that head, even a closed one at an
# older commit (its runs stay), so it
# counts only if no other PR ever came
# from there. Every page: a branch can
# have had more than 100 PRs.
only_pr() {
  owner=$(jq -r .head.repo.owner.login \
    <<< "$pr")
  others=0 page=1 got=100
  while [ "$got" -eq 100 ]; do
    list=$(gh api -X GET \
      "repos/$repo/pulls" -f state=all \
      -f head="$owner:$branch" \
      -f per_page=100 -f page="$page")
    got=$(jq length <<< "$list")
    n=$(jq --argjson pr "$PR" \
      '[.[] | select(.number != $pr)]
        | length' <<< "$list")
    others=$((others + n))
    page=$((page + 1))
  done
  if [ "$others" -gt 0 ]; then
    echo "::error::Run ${bare%% *} names" \
      "no PR, and other PRs came from" \
      "$owner:$branch, so it may not be" \
      "#$PR's: CI Gate can't be re-run."
    exit 1
  fi
}
while :; do
  find_run
  line=$mine
  # Checked on every poll, whichever run it
  # picks: a PR can open from that head
  # while this waits.
  if [ -z "$line" ] && [ -n "$bare" ]; then
    only_pr
    line=$bare
  fi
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
