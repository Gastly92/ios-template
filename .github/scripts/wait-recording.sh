#!/usr/bin/env bash
# One Mac for a push while the
# `record-snapshots` label is on, not two
# (docs/CI-IMPROVEMENTS.md, item 10). Such
# a push starts a recording
# (record-snapshots.yml), which draws
# every image again on that commit, and
# used to start the `iOS` suite beside
# it: usually on images about to change.
#
#   wait-recording.sh wait
# In `iOS`, Detect changes: the suite
# waits. It cancels its own run, so the
# commit's CI Gate reads cancelled, never
# passed: untested, it can't merge,
# whatever the Snapshots status says. A
# recording that changes images pushes
# them, and that commit's run tests them.
#
#   wait-recording.sh resume
# When the label comes off and no new
# commit follows (a recording that changed
# nothing, or the label removed by hand):
# runs the waiting run again, which then
# tests (only a first attempt waits).
# Nothing waited: does nothing.
# Needs GH_TOKEN (actions: write); resume
# also PR.
set -euo pipefail

repo=$GITHUB_REPOSITORY
runs="repos/$repo/actions/runs"
web="$GITHUB_SERVER_URL/$repo"
web+="/actions/runs"
summary=${GITHUB_STEP_SUMMARY:-/dev/null}
# The step that waits, as resume finds it.
step="Wait for the recording"
# Seconds between looks (tests: none).
pause=${PAUSE:-5}

if [ "${1:-}" = wait ]; then
  {
    echo "### Tests wait for the recording"
    echo
    echo "The \`record-snapshots\` label" \
      "is on: this push is being recorded." \
      "This run cancels itself: if the" \
      "images change, the commit that" \
      "saves them is tested; if not, this" \
      "run starts again when the recording" \
      "ends. Re-run all jobs to test now."
  } >> "$summary"
  echo "::notice::The tests wait for the" \
    "recording: this run cancels itself."
  # A failure here fails the run: red,
  # never green untested.
  gh api -X POST \
    "$runs/$GITHUB_RUN_ID/cancel" > /dev/null
  # The cancel ends this step.
  for _ in $(seq 60); do
    sleep "$pause"
  done
  echo "::error::This run asked to be" \
    "cancelled and wasn't. Re-run all" \
    "jobs to run the tests."
  exit 1
fi

if [ "${1:-}" != resume ]; then
  echo "usage: $0 wait|resume" >&2
  exit 2
fi

# A failed call fails the script (each
# read is assigned on its own line).
head=$(gh api "repos/$repo/pulls/$PR" \
  --jq .head.sha)
# The head's newest `iOS` run on the PR:
# the caller's file, by its name in every
# app (save-snapshots.sh starts it by that
# name too).
list="repos/$repo/actions/workflows"
list+="/ios-build.yml/runs"
found() {
  gh api -X GET "$list" \
    -f head_sha="$head" \
    -f event=pull_request \
    -f per_page=1 --jq '.workflow_runs[0]
    | select(.)
    | [.id, .status, .conclusion]
    | map(tostring) | join(" ")'
}
# A run still ending (the label came off
# just after the push) is looked at again.
for _ in $(seq 24); do
  run=$(found)
  read -r id status conclusion <<< "$run"
  [ "${status:-}" != completed ] || break
  [ -n "${id:-}" ] || break
  sleep "$pause"
done
if [ -z "${id:-}" ]; then
  echo "No iOS run on $head: no tests" \
    "waited."
  exit 0
fi
if [ "$status" != completed ] \
  || [ "$conclusion" != cancelled ]; then
  echo "The iOS run on $head ($id) is" \
    "$status ($conclusion): no tests" \
    "waited."
  exit 0
fi
# Cancelled by itself, not by a person or
# a newer push: its Detect changes got to
# the step that waits.
waited=$(gh api -X GET "$runs/$id/jobs" \
  -f per_page=100 --jq "[.jobs[]
  | select(.name
    | endswith(\"Detect changes\"))
  | .steps[]? | select(.name == \"$step\")
  | .conclusion] | join(\" \")")
if [ -z "$waited" ] \
  || [ "$waited" = skipped ]; then
  echo "The iOS run on $head ($id) was" \
    "cancelled, but not to wait for a" \
    "recording: left as it is."
  exit 0
fi
gh api -X POST "$runs/$id/rerun" \
  > /dev/null
echo "Started the tests of $head, which" \
  "waited for the recording: $web/$id"
{
  echo "### Tests started"
  echo
  echo "The tests of \`${head:0:7}\`" \
    "waited for a recording that left no" \
    "new commit: [their run]($web/$id)" \
    "runs now."
} >> "$summary"
