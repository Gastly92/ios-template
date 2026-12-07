#!/usr/bin/env bash
# Sets a commit's `Snapshots` status, which
# the main ruleset requires: pending while
# the PR has the `record-snapshots` label
# (a recording is under way, or failed and
# waits to be run again), success once it's
# off. Pending blocks the merge without
# failing a run, so GitHub sends no
# "Run failed" email for it.
# Several runs write it (a push's, the
# label's, a recording's end), in any
# order, each from the labels it read. So
# after each write this reads them again
# and writes again if they changed: the
# last writer always ends on the labels as
# they are, even if an older read lands
# last. Links the status to this run.
# Needs PR, SHA (the commit to mark) and
# GH_TOKEN (statuses: write).
set -euo pipefail

repo=$GITHUB_REPOSITORY
run="$GITHUB_SERVER_URL/$repo/actions"
run+="/runs/$GITHUB_RUN_ID"
# What the labels say now. Called in
# $(...), where set -e is off: a failed
# read returns an error itself, so it can
# never read as "no label" and release a
# recording.
wanted() {
  local labels
  labels=$(gh api \
    "repos/$repo/issues/$PR/labels" \
    --jq '.[].name') || {
    echo "::error::Couldn't read #$PR's" \
      "labels (above). Re-run this job" \
      "to try again." >&2
    return 1
  }
  if grep -qx record-snapshots \
    <<< "$labels"; then
    echo pending
  else
    echo success
  fi
}
post() {
  local says="No recording under way"
  if [ "$1" = pending ]; then
    says="Recording snapshot images"
  fi
  says=${2:-$says}
  if ! gh api -X POST \
    "repos/$repo/statuses/$SHA" \
    -f state="$1" \
    -f context=Snapshots \
    -f description="$says" \
    -f target_url="$run" > /dev/null; then
    echo "::error::Couldn't set the" \
      "Snapshots status of $SHA (above)." \
      "Re-run this job to try again."
    exit 1
  fi
  echo "Snapshots: $1 on $SHA ($says)."
}
state=$(wanted) || exit 1
# Labels changing five times in a row
# while this writes would be a person
# toggling them; each change starts a run
# of its own that writes after it.
for _ in 1 2 3 4 5; do
  post "$state"
  # Unchecked, a success just posted may
  # be stale (the label went on since):
  # held instead, until a re-run checks.
  if ! now=$(wanted); then
    if [ "$state" = success ]; then
      post pending \
        "Couldn't check the label: re-run"
    fi
    exit 1
  fi
  [ "$now" = "$state" ] && exit 0
  echo "The label changed meanwhile."
  state=$now
done
echo "::error::The record-snapshots label" \
  "kept changing; its next run sets" \
  "Snapshots."
exit 1
