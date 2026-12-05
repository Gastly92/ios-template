#!/usr/bin/env bash
# record-snapshots.yml's release job: re-runs
# the push's CI Gate once the recording ends
# (recheck-gate.sh), so it passes once the
# label is off (save-snapshots.sh removes
# it) and fails while it's on. A recording
# that failed before saving the images puts
# the label back first: it may have come off
# before the step failed. Only then: a later
# step or job failing (an upload, Coverage)
# leaves them saved.
# Needs PR, RECORDED (the record job's
# result) and GH_TOKEN.
set -euo pipefail

repo=$GITHUB_REPOSITORY
jobs="repos/$repo/actions/runs"
jobs+="/$GITHUB_RUN_ID/jobs"
saved=$(gh api -X GET "$jobs" \
  -f per_page=100 --jq '.jobs[]
  | select(.name ==
    "iOS Build / Test (main)")
  | .steps[] | select(.name ==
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
"$here/recheck-gate.sh"
