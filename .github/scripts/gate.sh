#!/usr/bin/env bash
# CI Gate, the one check a PR needs (the
# main ruleset requires it). Passes when
# every job it needs passed or was skipped
# (a docs-only PR skips the build), and the
# PR isn't having its snapshots recorded:
# record-snapshots.yml removes the label
# when done. Its labels now, not the
# push's; a run started by hand
# (save-snapshots.sh) finds its PR by its
# commit.
# Needs NEEDS (the gate's `needs` as JSON),
# GH_TOKEN and, from a PR, PR.
set -euo pipefail

repo=$GITHUB_REPOSITORY
failed=0
jq -r 'to_entries[]
  | "\(.key): \(.value.result)"' \
  <<< "$NEEDS"
bad=$(jq -r '[to_entries[]
  | select(.value.result
    | IN("success", "skipped") | not)
  | .key] | join(" ")' <<< "$NEEDS")
if [ -n "$bad" ]; then
  echo "::error::Didn't pass: $bad."
  failed=1
fi

if [ "$GITHUB_EVENT_NAME" != push ]; then
  if [ -z "${PR:-}" ]; then
    commit="repos/$repo/commits/$GITHUB_SHA"
    PR=$(gh api "$commit/pulls" \
      --jq '[.[] | select(.state ==
        "open")][0].number // empty')
  fi
  if [ -z "$PR" ]; then
    echo "No open PR for this commit."
  else
    labels=$(gh api "repos/$repo/pulls/$PR" \
      --jq '.labels[].name')
    if grep -qx record-snapshots \
      <<< "$labels"; then
      echo "::error::Recording snapshots:" \
        "wait for the record-snapshots run" \
        "to finish."
      failed=1
    fi
  fi
fi
exit "$failed"
