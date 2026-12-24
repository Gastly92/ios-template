#!/usr/bin/env bash
# Marks the commit a build was uploaded
# from, e.g. v0.4.6-build12, so it's clear
# what each TestFlight build contains.
# Run by app-upload.yml after the upload,
# with GH_TOKEN the job's token.
#
# The tag is made with GitHub's API, not
# `git push`: a push is refused when a
# workflow file changed since the last
# tag ("refusing to allow a GitHub App to
# create or update workflow ... without
# workflows permission": program-flies run
# 50918545513, the first upload after a
# Dependabot bump), and the job's token
# can't be given that permission.
#
# The build is uploaded by now, so this
# never fails the job: a red run invites
# "Re-run failed jobs", which would upload
# the same build number again, and App
# Store Connect refuses it twice. When
# the tag can't be made, it warns and the
# summary says which tag to make by hand.
# Writes TAG, and TAGGED (true or false),
# to GITHUB_ENV for the summary.
set -uo pipefail

pattern='s/.*"([^"]+)".*/\1/'
version=$(
  grep -m1 MARKETING_VERSION project.yml \
    | sed -E "$pattern"
)
tag="v$version-build$GITHUB_RUN_NUMBER"
repo=$GITHUB_REPOSITORY
echo "TAG=$tag" >> "$GITHUB_ENV"

tagged=false
if why=$(gh api "repos/$repo/git/refs" \
  -f "ref=refs/tags/$tag" \
  -f "sha=$GITHUB_SHA" 2>&1 > /dev/null)
then
  tagged=true
else
  # There already, on this commit (the
  # job run again after the tag)?
  at=$(gh api \
    "repos/$repo/git/ref/tags/$tag" \
    --jq .object.sha 2> /dev/null) || at=""
  if [ "$at" = "$GITHUB_SHA" ]; then
    tagged=true
  fi
fi
echo "TAGGED=$tagged" >> "$GITHUB_ENV"

if [ "$tagged" = true ]; then
  echo "Tagged $GITHUB_SHA as $tag."
  exit 0
fi
echo "$why"
echo "::warning::The build was uploaded," \
  "but the tag $tag couldn't be made on" \
  "$GITHUB_SHA. Don't run the job again:" \
  "make the tag by hand."
