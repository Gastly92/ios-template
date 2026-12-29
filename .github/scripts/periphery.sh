#!/bin/bash
# Fails on unused code (functions,
# properties, types) in the app and its
# tests, from the index the test build left
# (build/test). CI's Periphery step.
#
# An app's project also compiles the
# template's packages (.ci/.github), which
# the app can't edit. Something added there
# that an app doesn't call yet isn't the
# app's unused code, and failed every app
# when v2.16.0 added a jump
# (one-very-last-story run 52430485041).
# So an app's check leaves out what's found
# in the packages; they still count as
# using the app's code. The template's own
# check covers them, then makes sure an
# app's check would leave them out.
set -euo pipefail

app=$(sed -n 's/^name: *//p' project.yml)
packages=".ci/.github/packages"
repo=$(tr '[:upper:]' '[:lower:]' \
  <<<"${GITHUB_REPOSITORY:-}")

scan() {
  periphery scan \
    --project "$app.xcodeproj" \
    --schemes "$app" \
    --skip-build \
    --index-store-path \
    build/test/Index.noindex/DataStore \
    --retain-swift-ui-previews \
    --relative-results "$@"
}
as_app() {
  scan --report-exclude "$packages/**" "$@"
}

if [ "$repo" != gastly92/ios-template ]; then
  as_app --format github-actions --strict
  exit
fi

scan --format github-actions --strict

# Without the UI tests, the packages' UI
# test helpers are unused: a plain check
# names them (or this proves nothing), and
# an app's doesn't.
found=$(mktemp)
less=(--format xcode
  --index-exclude "${app}UITests/**")
scan "${less[@]}" >"$found"
if ! grep -qF "$packages/" "$found"; then
  echo "::error::The check of the apps'" \
    "Periphery found nothing in $packages" \
    "to leave out."
  cat "$found"
  exit 1
fi
as_app "${less[@]}" >"$found"
if grep -F "$packages/" "$found"; then
  echo "::error::An app's Periphery check" \
    "would fail on the template's packages."
  exit 1
fi
echo "An app's check leaves out $packages."
