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
# A run started by hand (save-snapshots.sh
# starts one when it pushes images without
# the app's token) has a gate too: it reads
# the labels of its commit's first open
# PR, so one at this commit counts when
# that's this PR, from any branch. A
# branch's pushes and runs started by hand
# share a concurrency group, where a new
# run cancels the one in progress: so only
# a branch's newest run started by hand
# (by run number: two can start in the
# same second), only if it's at this
# commit and no push on that branch is
# newer, as re-running an older gate could
# cancel the newer run. GitHub lists 100
# runs a page, newest first; more than
# that here would be odd, so it fails
# rather than guess.
find_sent() {
  local first list b sent_b push newest
  sent=""
  first=$(gh api \
    "repos/$repo/commits/$sha/pulls" \
    --jq '[.[] | select(.state == "open")]
      [0].number // empty')
  [ "$first" = "$PR" ] || return 0
  list=$(gh api -X GET "$runs" \
    -f head_sha="$sha" \
    -f event=workflow_dispatch \
    -f per_page=100)
  if [ "$(jq .total_count <<< "$list")" \
    -gt 100 ]; then
    echo "::error::Over 100 runs started" \
      "by hand at $sha: push a commit to" \
      "$branch."
    exit 1
  fi
  while IFS= read -r b; do
    [ -n "$b" ] || continue
    sent_b=$(gh api -X GET "$runs" \
      -f branch="$b" \
      -f event=workflow_dispatch \
      -f per_page=100)
    push=$(gh api -X GET "$runs" \
      -f branch="$b" -f event=push \
      -f per_page=100 \
      --jq '[.workflow_runs[].run_number]
        | max // 0')
    newest=$(jq -r --arg sha "$sha" \
      --argjson push "$push" \
      ".workflow_runs
        | max_by(.run_number) // empty
        | select(.head_sha == \$sha
          and .run_number > \$push)
        | $show" <<< "$sent_b")
    if [ -n "$newest" ]; then
      sent+="$newest"$'\n'
    else
      echo "Skipping $b's run(s) at $sha:" \
        "a newer one on $b has its gate."
    fi
  done < <(jq -r '[.workflow_runs[]
    .head_branch] | unique[]' <<< "$list")
}
# Waits for every run whose gate reads this
# PR's labels: a gate still running may
# have read them before they changed, and a
# run can't be re-run until it ends.
while :; do
  # A push since this started has its own
  # runs, whose gates read the labels as
  # they are now. Re-running the old head's
  # gate could cancel them (the same
  # concurrency group), so this stops.
  now=$(gh api "repos/$repo/pulls/$PR" \
    --jq .head.sha)
  if [ "$now" != "$sha" ]; then
    echo "#$PR's head moved to $now; its" \
      "runs' gates read the labels."
    exit 0
  fi
  find_run
  line=$mine
  # Checked on every poll, whichever run it
  # picks: a PR can open from that head
  # while this waits.
  if [ -z "$line" ] && [ -n "$bare" ]; then
    only_pr
    line=$bare
  fi
  find_sent
  targets=$(printf '%s\n%s\n' "$line" \
    "$sent" | sed '/^$/d')
  if [ -z "$targets" ]; then
    echo "No iOS Build run for $sha yet;" \
      "its gate will read the label."
    exit 0
  fi
  # A run held for approval ("Approve and
  # run") has no jobs to wait for.
  busy=$(awk '$2 != "completed" &&
    $2 != "action_required" { print $1 }' \
    <<< "$targets" | paste -sd ' ')
  [ -z "$busy" ] && break
  echo "Waiting for run(s) $busy."
  sleep 30
done
# Re-runs one run's CI Gate; says why not.
rerun_gate() {
  local run=$1 tries=$2 made=$3 job out age
  job=$(gh api -X GET \
    "repos/$repo/actions/runs/$run/jobs" \
    -f per_page=100 \
    --jq '.jobs[]
      | select(.name == "CI Gate") | .id') ||
    return 1
  if [ -z "$job" ]; then
    echo "Run $run has no CI Gate."
    return 0
  fi
  if out=$(gh api -X POST \
    "repos/$repo/actions/jobs/$job/rerun" \
    2>&1); then
    echo "Re-running CI Gate of run $run."
    return 0
  fi
  echo "$out"
  # GitHub re-runs a run only up to 30
  # days after it was first made (a re-run
  # doesn't extend that) and 50 times (each
  # job re-run counts; attempt 1 is the
  # first run, so 51 is the last). Then
  # only a push starts a new run, which the
  # PR's required check reads.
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
      "of run $run (above). Re-run this" \
      "job to try again."
  fi
  return 1
}
failed=0
mapfile -t todo <<< "$targets"
for target in "${todo[@]}"; do
  read -r run _ tries made <<< "$target"
  rerun_gate "$run" "$tries" "$made" ||
    failed=1
done
exit "$failed"
