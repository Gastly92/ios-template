#!/usr/bin/env bash
# Saves a test shard's app coverage as JSON,
# so the gates (coverage.sh, unpictured.sh)
# run on Linux: only xccov, on a Mac, reads
# an .xcresult. For each app file: its path,
# its functions (name, first line) and each
# executable line with its run count.
# Two xccov calls in all: one a file took
# minutes on a busy runner.
# Usage: export-coverage.sh <xcresult> <json>
set -euo pipefail

result="$1"
out="$2"
app=$(sed -n 's/^name: *//p' project.yml)
dir=$(mktemp -d)
# The app's files and their functions.
xcrun xccov view --report --json "$result" \
  | jq --arg app "$app" '[.targets[]
    | select(.name == $app + ".app")
    | .files[]
    | {path, executableLines,
      functions: [(.functions // [])[]
      | {name, lineNumber}]}]' \
  > "$dir/files.json"
# Every file's lines, keyed by path.
xcrun xccov view --archive --json "$result" \
  > "$dir/lines.json"
jq --slurpfile lines "$dir/lines.json" '{
  files: [.[] | . + {lines: [
    ($lines[0][.path] // [])[]
    | select(.isExecutable)
    | [.line, .executionCount]]}]}' \
  "$dir/files.json" > "$out"

# Each file has as many lines as the
# report counts: else the gates would pass
# lines they never saw.
short=$(jq -r '.files[]
  | select((.lines | length)
    != .executableLines) | .path' "$out")
if [ -n "$short" ]; then
  echo "::error::The archive lacks lines" \
    "the report counts in:" \
    "$(paste -sd " " <<<"$short")"
  exit 1
fi

count=$(jq '.files | length' "$out")
echo "Saved coverage of $count files" \
  "to $out."
