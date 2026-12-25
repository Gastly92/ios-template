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
# this starts CI on the new commit itself,
# and sets its Snapshots status (the push
# starts no snapshot-status.yml run).
# Needs BRANCH, PR, GH_TOKEN and TESTED
# (the commit the tests ran on); in a
# recording, RECORD_ALL and TESTS (the test
# step's outcome).
# With DEFER (a job that passed, its unit
# session having only drawn new screens'
# images: run-tests.sh), the images aren't
# pushed here: they are left in
# build/new-snapshots.tar and the step
# output `deferred` is written, for the
# Save new images job, which runs
#   save-snapshots.sh push <that tar>
# once this job has ended green. The
# commit then reuses this run (reuse.py).
# Only when every image the unit session
# passed on (build/new-images.txt, from
# run-tests.sh) is a new file among those
# saved, and none is a changed one:
# otherwise this fails, as a test would
# still lack its image.
set -euo pipefail

mode=${1:-save}

repo=$GITHUB_REPOSITORY
here=$(dirname "$(readlink -f "$0")")
labels="repos/$repo/issues/$PR/labels"
# The PR's head commit.
tip() {
  gh api "repos/$repo/pulls/$PR" \
    --jq .head.sha
}
# Done recording: takes the label off. A
# delete that succeeded removed it;
# otherwise a read must show it's gone (a
# failed read fails the script). If the
# step fails later, the release job puts
# the label back.
unlabel() {
  if gh api -X DELETE \
    "$labels/record-snapshots" \
    > /dev/null 2>&1; then
    return
  fi
  local names
  names=$(gh api "$labels" --jq '.[].name')
  if grep -qx record-snapshots \
    <<< "$names"; then
    echo "::error::Couldn't remove the" \
      "record-snapshots label: remove it" \
      "by hand."
    exit 1
  fi
}
# A recording that changed no image leaves
# no new commit, so the tests of this one,
# if they waited for it
# (wait-recording.sh), start now. Failing
# to start them fails nothing: the commit
# can't merge without them, and its run
# says how to start them.
resume() {
  "$here/wait-recording.sh" resume \
    && return
  echo "::warning::Couldn't start the" \
    "tests that waited for this" \
    "recording: open the PR's iOS run" \
    "and choose Re-run all jobs."
}
# After a push with CI's own token, which
# starts no run: starts CI on the commit,
# then sets its Snapshots status (CI first,
# so a failed status call still leaves a
# run). Re-running this step after either
# fails finds the commit pushed and does
# both again (below).
finish() {
  gh workflow run ios-build.yml \
    --ref "$BRANCH"
  SHA=$1 "$here/snapshot-status.sh"
}
# The branch moved once the label was off,
# so that push started no recording, and
# its run may have passed its Snapshots
# status: puts the label back and sets the
# head's status again, holding the merge.
relabel() {
  gh api -X POST "$labels" \
    -f 'labels[]=record-snapshots' \
    > /dev/null
  SHA=$(tip) "$here/snapshot-status.sh"
  echo "::error::$BRANCH moved while" \
    "recording, so the label is back on." \
    "A recording of the new commit removes" \
    "it; if none is running, remove it and" \
    "add it again."
  exit 1
}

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
saved=$(mktemp -d)
if [ "$mode" = push ]; then
  cp "${2:?the images}" "$saved/new.tar"
  tar -tf "$saved/new.tar"
else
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
  # The unit session passed only because
  # it drew some: without them nothing
  # shows those tests ran.
  if [ "${DEFER:-false}" = true ]; then
    echo "::error::The unit tests drew" \
      "new snapshot images, but none is" \
      "in $dir."
    exit 1
  fi
  # Recorded all, none changed: done with
  # the label all the same (its release job
  # then passes the push's CI Gate).
  if [ "${RECORD_ALL:-false}" = true ]; then
    # A newer push is the one to record:
    # its request (the label) stays.
    # (Assigned first, so a failed read
    # fails the script.)
    head=$(tip)
    if [ "$head" != "$TESTED" ]; then
      echo "::notice::$BRANCH moved past" \
        "$TESTED; the label stays for it."
      exit 0
    fi
    unlabel
    head=$(tip)
    [ "$head" = "$TESTED" ] || relabel
    resume
  fi
  exit 0
fi
tr '\0' '\n' < "$list"

xargs -0 tar -cf "$saved/new.tar" < "$list"
if [ "${DEFER:-false}" = true ]; then
  drew=build/new-images.txt
  if [ ! -s "$drew" ]; then
    echo "::error::No list of the images" \
      "the unit tests drew ($drew)."
    exit 1
  fi
  fresh=$(git ls-files --others \
    --exclude-standard -- "$dir")
  while IFS= read -r image; do
    if [ ! -f "$image" ] \
      || ! grep -qxF -- "$image" \
        <<< "$fresh"; then
      echo "::error::A test passed on" \
        "drawing $image, which isn't a" \
        "new file to save (missing," \
        "ignored or outside $dir)."
      exit 1
    fi
  done < "$drew"
  changed=$(git diff --name-only \
    --diff-filter=M -- "$dir")
  if [ -n "$changed" ]; then
    echo "::error::Changed, not new:" \
      "$changed"
    exit 1
  fi
  mkdir -p build
  mv "$saved/new.tar" build/new-snapshots.tar
  echo "deferred=true" \
    >> "${GITHUB_OUTPUT:-/dev/null}"
  echo "Left for Save new images, which" \
    "pushes them once this job passed."
  exit 0
fi
fi

# Put them on the PR branch itself.
# (Undo them here first; the folder may not
# be in git yet.)
if [ -n "$(git ls-files -- "$dir")" ]; then
  git checkout -- "$dir"
fi
git clean -fdq -- "$dir"
# With its parent: see the re-run below.
git fetch -q --depth=2 origin "$BRANCH"
# Only onto the commit they were drawn
# from: a push since has code these images
# don't show. Its own run records what it
# needs (a recording, record-snapshots.yml
# on `synchronize`, while the label's on).
head=$(git rev-parse FETCH_HEAD)
if [ "$head" != "$TESTED" ]; then
  # A re-run of this step, whose first try
  # pushed the images on TESTED and then
  # failed: finishes that push.
  parent=$(git rev-parse -q --verify \
    "$head^") || parent=""
  subject=$(git log -1 --format=%s "$head")
  if [ -z "${APP_TOKEN:-}" ] \
    && [ "$parent" = "$TESTED" ] \
    && [ "$subject" \
      = "Record snapshot images" ]; then
    echo "::notice::$head has these" \
      "images already; starting CI and" \
      "setting its status."
    finish "$head"
    exit 0
  fi
  # Not green for it, when the job passed
  # on the strength of these images.
  if [ "$mode" = push ]; then
    echo "::error::$BRANCH moved past" \
      "$TESTED; its images aren't saved." \
      "The newer commit's run draws its" \
      "own."
    exit 1
  fi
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
  unlabel
fi

# Only if the branch is still at TESTED:
# moved either way (a new push, or one
# undone) since the check above, it's
# refused.
lease="--force-with-lease=refs/heads"
lease+="/$BRANCH:$TESTED"
push() {
  if [ -z "${APP_TOKEN:-}" ]; then
    git push -q "$lease" origin \
      "HEAD:$BRANCH"
    return
  fi
  # The empty extraheader drops the
  # checkout's own credentials, so the
  # app's token is the one used.
  local url="github.com/$repo.git"
  url="https://x-access-token:$APP_TOKEN@$url"
  git -c http.https://github.com/.extraheader= \
    push -q "$lease" "$url" "HEAD:$BRANCH"
}
if ! push; then
  if [ "${RECORD_ALL:-false}" = true ]; then
    relabel
  fi
  echo "::error::$BRANCH moved past" \
    "$TESTED; its images aren't saved."
  exit 1
fi
if [ -z "${APP_TOKEN:-}" ]; then
  finish "$(git rev-parse HEAD)"
fi
echo "Pushed the images; CI runs again."
