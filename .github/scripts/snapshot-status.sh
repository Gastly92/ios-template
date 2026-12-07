#!/usr/bin/env bash
# Sets a commit's `Snapshots` status, which
# the main ruleset requires: pending while
# the PR has the `record-snapshots` label
# (a recording is under way, or failed and
# waits to be run again), success once it's
# off. Pending blocks the merge without
# failing a run, so GitHub sends no
# "Run failed" email for it.
# Reads the labels as they are now, not as
# the event saw them. Links the status to
# this run.
# Needs PR, SHA (the commit to mark) and
# GH_TOKEN (statuses: write; a fork's PR
# has a read-only token, so its status
# can't be set).
set -euo pipefail

repo=$GITHUB_REPOSITORY
labels=$(gh api \
  "repos/$repo/issues/$PR/labels" \
  --jq '.[].name')
if grep -qx record-snapshots \
  <<< "$labels"; then
  state=pending
  says="Recording snapshot images"
else
  state=success
  says="No recording under way"
fi
run="$GITHUB_SERVER_URL/$repo/actions"
run+="/runs/$GITHUB_RUN_ID"
if ! gh api -X POST \
  "repos/$repo/statuses/$SHA" \
  -f state="$state" \
  -f context=Snapshots \
  -f description="$says" \
  -f target_url="$run" > /dev/null; then
  echo "::error::Couldn't set the" \
    "Snapshots status of $SHA (above)." \
    "Re-run this job to try again."
  exit 1
fi
echo "Snapshots: $state on $SHA ($says)."
