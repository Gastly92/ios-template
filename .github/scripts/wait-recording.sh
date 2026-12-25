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
# Only if the label is still on and the
# commit still the PR's head, read now:
# the event that started the run may be
# minutes old. Needs PR and COMMIT (the
# run's commit).
#
#   wait-recording.sh resume
# When the label comes off and no new
# commit follows (a recording that changed
# nothing, or the label removed by hand):
# runs the waiting run again, which then
# tests (only a first attempt waits).
# Nothing waited: does nothing. Needs PR.
#
# The two can't miss each other. `wait`
# reads the label after its run began;
# `resume` runs once the label is off. So
# a `wait` that cancels read the label
# before it came off, and its run is
# there for `resume`, which follows it to
# the end of its Detect changes before
# deciding. A run that isn't there yet,
# or hasn't got that far, reads the label
# later: off, so it doesn't wait.
# Both need GH_TOKEN (actions: write).
set -euo pipefail

repo=$GITHUB_REPOSITORY
runs="repos/$repo/actions/runs"
web="$GITHUB_SERVER_URL/$repo"
web+="/actions/runs"
summary=${GITHUB_STEP_SUMMARY:-/dev/null}
label=record-snapshots
# The step that waits, as resume finds it.
step="Wait for the recording"
# Seconds between looks (tests: none).
pause=${PAUSE:-5}
# Whether the PR has the label now.
# Called in an `if`, where set -e is off:
# a failed read returns 2 itself, never
# "no label".
labelled() {
  local names
  names=$(gh api \
    "repos/$repo/issues/$PR/labels" \
    --jq '.[].name') || return 2
  grep -qx "$label" <<< "$names"
}
# The PR's head commit now.
tip() {
  gh api "repos/$repo/pulls/$PR" \
    --jq .head.sha
}

if [ "${1:-}" = wait ]; then
  # Anything but "on, and still the
  # head" tests now: the safe side, as a
  # run that doesn't wait needs nobody
  # to start it again.
  on=0
  labelled || on=$?
  if [ "$on" != 0 ]; then
    echo "::notice::The $label label is" \
      "off now (or couldn't be read):" \
      "the tests run."
    exit 0
  fi
  head=$(tip) || head=""
  if [ "$head" != "$COMMIT" ]; then
    echo "::notice::$COMMIT isn't the PR's" \
      "head now (or it couldn't be" \
      "read): the tests run."
    exit 0
  fi
  {
    echo "### Tests wait for the recording"
    echo
    echo "The \`$label\` label" \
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
head=$(tip)
# This PR's newest `iOS` run on its head:
# the caller's file, by its name in every
# app (save-snapshots.sh starts it by that
# name too). By the PR's number, as
# another PR can have the same commit.
list="repos/$repo/actions/workflows"
list+="/ios-build.yml/runs"
found() {
  gh api -X GET "$list" \
    -f head_sha="$head" \
    -f event=pull_request \
    -f per_page=100 --jq "
    [.workflow_runs[] | select(any(
      .pull_requests[]?; .number == $PR))]
    | .[0] | select(.)
    | [.id, .status, .conclusion]
    | map(tostring) | join(\" \")"
}
# Its Detect changes: the job's status and
# conclusion, and how the step that waits
# ended (`none`: not there, or not yet).
detect() {
  gh api -X GET "$runs/$1/jobs" \
    -f per_page=100 --jq "
    [.jobs[] | select(.name
      | endswith(\"Detect changes\"))]
    | .[0] | select(.)
    | [.status, .conclusion,
      ([.steps[]?
        | select(.name == \"$step\")
        | .conclusion][0] // \"none\")]
    | map(tostring) | join(\" \")"
}
left() {
  echo "$1: no tests waited."
  exit 0
}
# Follows the run until its Detect changes
# has ended and, if it waited, the run
# has too: 8 minutes at most (the job has
# 10). A run that isn't listed within a
# minute started after the label came
# off.
id=""
unsure=0
# Set only on seeing the run cancelled in
# the step that waits: without it, no
# run is started.
proof=0
for look in $(seq 96); do
  run=$(found)
  read -r id status conclusion <<< "$run"
  if [ -z "${id:-}" ]; then
    [ "$look" -lt 12 ] \
      || left "No iOS run of #$PR on $head"
    sleep "$pause"
    continue
  fi
  job=$(detect "$id")
  read -r doing ended waited <<< "$job"
  if [ "${doing:-}" != completed ]; then
    # A run that ended with that job
    # unlisted or unfinished (cancelled
    # before it began) never waited:
    # looked at a few times more, then
    # left.
    if [ "$status" = completed ]; then
      [ "$unsure" -lt 6 ] \
        || left "The iOS run on $head ($id)"
      unsure=$((unsure + 1))
    fi
    sleep "$pause"
    continue
  fi
  # A cancelled job whose step shows no
  # end yet: looked at a few times more,
  # in case the step's end is listed
  # after the job's.
  if [ "$ended" = cancelled ] \
    && [ "$unsure" -lt 6 ] \
    && { [ "$waited" = none ] \
      || [ "$waited" = null ]; }; then
    unsure=$((unsure + 1))
    sleep "$pause"
    continue
  fi
  # Cancelled in the step that waits: by
  # itself. Any other end didn't wait (a
  # run that tests, one a person
  # cancelled before the step).
  if [ "$ended" != cancelled ] \
    || [ "$waited" != cancelled ]; then
    left "The iOS run on $head ($id)"
  fi
  proof=1
  [ "$status" != completed ] || break
  sleep "$pause"
done
if [ "$proof" != 1 ] \
  || [ "${status:-}" != completed ]; then
  echo "::error::The iOS run on $head" \
    "($id) wasn't seen to end waiting," \
    "so its tests weren't started: if" \
    "it is cancelled, choose Re-run all" \
    "jobs on it."
  exit 1
fi
[ "$conclusion" = cancelled ] \
  || left "The iOS run on $head ($id)"
# Not for a commit that is no longer the
# head (its push has a run of its own),
# nor with the label back on: that
# recording's end starts the tests.
now=$(tip)
if [ "$now" != "$head" ]; then
  left "#$PR moved past $head"
fi
on=0
labelled || on=$?
if [ "$on" = 2 ]; then
  echo "::error::Couldn't read #$PR's" \
    "labels, so the tests of $head" \
    "weren't started: choose Re-run all" \
    "jobs on its iOS run."
  exit 1
fi
if [ "$on" = 0 ]; then
  left "The $label label is back on"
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
