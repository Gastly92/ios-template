#!/usr/bin/env bash
# Saves a test shard's app coverage as JSON,
# so the gates (coverage.sh, unpictured.sh)
# run on Linux: only xccov, on a Mac, reads
# an .xcresult. For each app file: its path,
# its functions (name, first line) and each
# executable line with its run count.
# Usage: export-coverage.sh <xcresult> <json>
set -euo pipefail

result="$1"
out="$2"
app=$(sed -n 's/^name: *//p' project.yml)
report=$(
  xcrun xccov view --report --json "$result"
)
files=$(jq -c --arg app "$app" '.targets[]
  | select(.name == $app + ".app")
  | .files[]
  | {path, functions: [(.functions // [])[]
    | {name, lineNumber}]}' <<<"$report")

while IFS= read -r file; do
  [ -n "$file" ] || continue
  path=$(jq -r .path <<<"$file")
  xcrun xccov view --archive --json \
    --file "$path" "$result" \
    | jq -c --argjson file "$file" '$file
      + {lines: [.[][]
        | select(.isExecutable)
        | [.line, .executionCount]]}'
done <<<"$files" | jq -s '{files: .}' \
  > "$out"

count=$(jq '.files | length' "$out")
echo "Saved coverage of $count files" \
  "to $out."
