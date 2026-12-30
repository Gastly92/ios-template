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
  xcodegen generate
  "$here/run-tests.sh" boot
  "$here/run-tests.sh" build
  SKIP_TESTS="$2" \
    "$here/run-tests.sh" test unit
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

# Images drawn on another iOS never match,
# so the classes that compare them are left
# out: each has a folder of its images. The
# other unit tests still run, and the
# result says what wasn't checked.
skip=()
partly=""
if [ "$(cat "$ios")" != "$now" ]; then
  for dir in "${ios%/*}"/*/; do
    skip+=("$(basename "$dir")")
  done
  partly="Not checked: ${skip[*]}, as"
  partly+=" $tag's images are for another"
  partly+=" iOS."
  echo "::warning::$partly"
fi

echo "$tag's app with this commit's" \
  "package:" | tee -a "$summary"
if "$here/released-app.sh" run \
  "${skip[*]-}"; then
  if [ -n "$partly" ]; then
    echo "What ran needs only the bump." \
      "$partly" | tee -a "$summary"
  else
    echo "The apps need only the bump." \
      | tee -a "$summary"
  fi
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
