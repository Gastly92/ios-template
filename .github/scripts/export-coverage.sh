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

# A file missing from the archive would
# pass the gates with lines never seen.
missing=$(jq -r '.files[]
  | select((.lines | length) == 0
    and .executableLines > 0)
  | .path' "$out" | tr '\n' ' ')
if [ -n "$missing" ]; then
  echo "::error::No lines in the archive" \
    "for: $missing"
  exit 1
fi
# The report's counts, for comparison.
jq -r '.files[]
  | select((.lines | length)
    != .executableLines)
  | "::notice::\(.path): \(.lines
    | length) lines in the archive,"
    + " \(.executableLines) in the report"' \
  "$out"

count=$(jq '.files | length' "$out")
echo "Saved coverage of $count files" \
  "to $out."
