#!/usr/bin/env bash
# record-snapshots.yml's release job, once
# a recording ends: sets the commit's
# Snapshots status (snapshot-status.sh),
# success once the label is off
# (save-snapshots.sh removes it), pending
# while it's on. A recording that failed
# before saving the images puts the label
# back first: it may have come off before
# the step failed. Only then: a later step
# or job failing (an upload) leaves them
# saved.
# Needs PR, SHA, RECORDED (whether a job
# it needs failed) and GH_TOKEN.
set -euo pipefail

repo=$GITHUB_REPOSITORY
jobs="repos/$repo/actions/runs"
jobs+="/$GITHUB_RUN_ID/jobs"
# The save step runs in Build & Test or,
# in parallel mode, the main test shard.
# The skipped job may have no steps.
saved=$(gh api -X GET "$jobs" \
  -f per_page=100 --jq '.jobs[]
  | select(.name ==
      "iOS Build / Build & Test"
    or .name == "iOS Build / Test (main)")
  | .steps[]? | select(.name ==
    "Save snapshot images")
  | .conclusion')
if [ "$RECORDED" = failure ] \
  && [ "$saved" != success ]; then
  gh api -X POST \
    "repos/$repo/issues/$PR/labels" \
    -f 'labels[]=record-snapshots' \
    > /dev/null
  echo "::warning::The recording failed," \
    "so record-snapshots stays on," \
    "holding the merge. Remove it to" \
    "release it, or remove and add it to" \
    "record again."
fi
here=$(dirname "$(readlink -f "$0")")
"$here/snapshot-status.sh"
