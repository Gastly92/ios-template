#!/usr/bin/env bash
# Would the apps need a change to take this
# pull request in a release? Builds the
# sample app as the last release has it (an
# app's own code is a copy of that) with
# this commit's shared package, and runs
# its tests. It fails when a release would
# need edits in every app: move the change
# into the shared piece instead (AGENTS.md,
# "Releases need no app changes").
# For the next major version, or a changed
# look that is meant (apps then record
# images again), agreed with the
# maintainer first, add a line to
# .github/app-changes.txt:
#   v2.16.0: what apps must do, and why
# It turns a failure into a warning until
# the next release, whose tag is another.
# Only in the template, only in CI (it
# replaces the checkout's files), last in
# the Mac job, whose build it reuses. In a
# PR, only when the package changed.
set -euo pipefail

here=$(cd "$(dirname "$0")" && pwd -P)
if [ "${GITHUB_ACTIONS:-}" != true ]; then
  echo "Only in CI: this replaces the" \
    "checkout's files." >&2
  exit 1
fi
summary=${GITHUB_STEP_SUMMARY:-/dev/stdout}
app=(Sample SampleTests SampleUITests
  Packages project.yml)

if [ "${1:-}" = run ]; then
  # Its sessions' outputs aren't the job's.
  export GITHUB_OUTPUT=/dev/null
  # TEMPORARY: see prove-stall.sh.
  export PROVE_STALL=1
  rm -rf build/stalls
  xcodegen generate
  "$here/run-tests.sh" boot
  "$here/run-tests.sh" build
  if [ "$2" = true ]; then
    "$here/run-tests.sh" test unit
  fi
  "$here/run-tests.sh" test localization
  "$here/run-tests.sh" test rest
  exit
fi

if [ "${GITHUB_EVENT_NAME:-}" \
  = pull_request ]; then
  # The merge commit's first parent is the
  # base.
  git fetch -q --depth=2 origin \
    "$GITHUB_SHA"
  if git diff --quiet \
    "$GITHUB_SHA^1" "$GITHUB_SHA" -- \
    .github/packages \
    .github/scripts/released-app.sh; then
    echo "The shared package didn't change."
    exit 0
  fi
fi

repo=$GITHUB_REPOSITORY
tag=$(gh api "repos/$repo/releases/latest" \
  --jq .tag_name)
git fetch -q --depth=1 origin \
  "refs/tags/$tag"
allowed=.github/app-changes.txt
why=$(sed -n "s/^${tag//./\\.}: *//p" \
  "$allowed" 2> /dev/null || true)
ios=SampleTests/__Snapshots__/iOS.txt
now=$(cat "$ios")
git rm -rfq -- "${app[@]}"
git clean -fdxq -- "${app[@]}"
git checkout -q FETCH_HEAD -- "${app[@]}"

# Images drawn on another iOS never match.
looks=true
if [ "$(cat "$ios")" != "$now" ]; then
  looks=false
  echo "::notice::$tag's images are for" \
    "another iOS, so its unit and" \
    "snapshot tests are skipped."
fi

echo "$tag's app with this commit's" \
  "package:" | tee -a "$summary"
if "$here/released-app.sh" run "$looks"
then
  echo "The apps need only the bump." \
    | tee -a "$summary"
elif [ -n "$why" ]; then
  echo "::warning::Apps on $tag need a" \
    "change with the next release," \
    "as $allowed says: $why"
  echo "Apps need a change: $why" \
    >> "$summary"
else
  echo "::error::$tag's app fails with" \
    "this commit's package, so every app" \
    "would need a change. Move it into" \
    "the package (AGENTS.md, \"Releases" \
    "need no app changes\")."
  exit 1
fi
