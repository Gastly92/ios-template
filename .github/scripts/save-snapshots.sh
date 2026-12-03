#!/usr/bin/env bash
# After a PR's tests: commits the snapshot
# images they recorded (new screens, or all
# of them in a recording: the
# `record-snapshots` label) to the PR
# branch; a recording removes the label.
# With APP_TOKEN (the snapshot app's, see
# docs/SNAPSHOT-APP.md) the push starts CI
# like any push. Without it the push uses
# CI's own token, which starts no run (only
# one held behind "Approve and run"), so
# this starts CI on the new commit itself.
# Needs BRANCH, PR, GH_TOKEN and TESTED
# (the commit the tests ran on); in a
# recording, RECORD_ALL and TESTS (the test
# step's outcome).
set -euo pipefail

# A recording that didn't finish keeps the
# label, so the merge stays held: none or
# only some of the images were drawn.
if [ "${RECORD_ALL:-false}" = true ] \
  && [ "${TESTS:-}" != success ]; then
  echo "::error::Recording didn't finish" \
    "(tests: ${TESTS:-none}), so no image" \
    "is saved and the label stays on." \
    "Remove and add record-snapshots to" \
    "record again."
  exit 1
fi

app=$(sed -n 's/^name: *//p' project.yml)
dir="${app}Tests/__Snapshots__"
# Only the images the tests recorded (new
# or changed). Not the whole folder: the
# tests ran on the PR merged into main,
# which can be older than the branch, and
# copying it all brought back images the
# branch had just deleted.
list=$(mktemp)
{
  git ls-files -z --others \
    --exclude-standard -- "$dir"
  git diff -z --name-only \
    --diff-filter=M -- "$dir"
} > "$list"
if [ ! -s "$list" ]; then
  echo "No new snapshot images."
  # Recorded all, none changed: done with
  # the label all the same (its release job
  # then passes the push's CI Gate).
  if [ "${RECORD_ALL:-false}" = true ]; then
    gh pr edit "$PR" \
      --remove-label record-snapshots \
      || true
  fi
  exit 0
fi
tr '\0' '\n' < "$list"

# Put them on the PR branch itself.
saved=$(mktemp -d)
xargs -0 tar -cf "$saved/new.tar" < "$list"
# (Undo them here first; the folder may not
# be in git yet.)
if [ -n "$(git ls-files -- "$dir")" ]; then
  git checkout -- "$dir"
fi
git clean -fdq -- "$dir"
git fetch -q --depth=1 origin "$BRANCH"
# Only onto the commit they were drawn
# from: a push since has code these images
# don't show. Its own run records what it
# needs (a recording, record-snapshots.yml
# on `synchronize`, while the label's on).
if [ "$(git rev-parse FETCH_HEAD)" \
  != "$TESTED" ]; then
  echo "::notice::$BRANCH moved past" \
    "$TESTED; its images aren't saved."
  exit 0
fi
git checkout -q -B "$BRANCH" FETCH_HEAD
tar -xf "$saved/new.tar"

git config user.name "github-actions[bot]"
git config user.email \
  "41898282+github-actions[bot]@users.noreply.github.com"
git add -A "$dir"
git commit -qm "Record snapshot images"

# A recording is done with the label:
# removed before the push, so that push
# doesn't start another recording. Any
# other run leaves it alone: a recording
# may be under way. The push goes only on
# top of TESTED; one that lost a race with
# a newer push is refused.
if [ "${RECORD_ALL:-false}" = true ]; then
  gh pr edit "$PR" \
    --remove-label record-snapshots \
    || true
fi

if [ -n "${APP_TOKEN:-}" ]; then
  # The empty extraheader drops the
  # checkout's own credentials, so the
  # app's token is the one used.
  repo="github.com/$GITHUB_REPOSITORY.git"
  git -c http.https://github.com/.extraheader= \
    push -q \
    "https://x-access-token:$APP_TOKEN@$repo" \
    "HEAD:$BRANCH"
else
  git push -q origin "HEAD:$BRANCH"
  gh workflow run ios-build.yml \
    --ref "$BRANCH"
fi
echo "Pushed the images; CI runs again."
