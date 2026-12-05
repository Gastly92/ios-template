#!/usr/bin/env bash
# Coverage gate: every line of the app runs
# in the tests (unit, snapshot and UI tests
# all count). A file with untested lines
# fails, naming each function and the line
# it starts on.
# Takes each shard's coverage JSON
# (export-coverage.sh): a line counts as
# run if any shard ran it.
set -euo pipefail

app=$(sed -n 's/^name: *//p' project.yml)
# One entry a file: its functions, and each
# executable line with its run count summed
# over the shards.
merged=$(jq -s 'map(.files[])
  | group_by(.path)
  | map({path: .[0].path,
    functions: .[0].functions,
    lines: (map(.lines[]) | group_by(.[0])
      | map([.[0][0], (map(.[1]) | add)]))
  })' "$@")

files=$(jq -r '.[] | [.path,
  ([.lines[] | select(.[1] > 0)] | length),
  (.lines | length)] | @tsv' <<<"$merged")

# Prints each function in file $1 with
# untested lines: a line belongs to the
# last function starting at or before it.
gaps() {
  jq -r --arg path "$1" '.[]
    | select(.path == $path)
    | (.functions | sort_by(.lineNumber))
      as $fns
    | [.lines[] | select(.[1] == 0) | .[0]
      | . as $line
      | ([$fns[]
        | select(.lineNumber <= $line)]
        | last // {name: "(top level)",
          lineNumber: 0})]
    | group_by(.lineNumber, .name)[]
    | "\(.[0].name) (line"
      + " \(.[0].lineNumber)):"
      + " \(length) untested"' \
    <<<"$merged"
}

sum_cov=0
sum_all=0
failed=0
table="| File | Lines | Covered |\n"
table+="|---|---|---|\n"
while IFS=$'\t' read -r path covered total
do
  [ -n "$path" ] || continue
  name="${path#*/"$app"/}"
  sum_cov=$((sum_cov + covered))
  sum_all=$((sum_all + total))
  [ "$covered" -lt "$total" ] || continue
  failed=1
  table+="| $name | $total | $covered |\n"
  untested=$((total - covered))
  echo "::error file=$app/$name::$name" \
    "has $untested untested lines"
  while IFS= read -r gap; do
    [ -n "$gap" ] && echo "  $name: $gap"
  done < <(gaps "$path")
done <<<"$files"

{
  echo "### Coverage"
  echo "- App (gated at 100%):" \
    "$sum_cov/$sum_all lines"
  if [ "$failed" -ne 0 ]; then
    echo
    echo "Files with untested lines:"
    echo
    printf "%b" "$table"
  fi
} >> "${GITHUB_STEP_SUMMARY:-/dev/stdout}"

echo "Coverage: $sum_cov/$sum_all lines"
if [ "$failed" -ne 0 ] \
  || [ "$sum_all" -eq 0 ]; then
  echo "::error::Every line of the app" \
    "must run in tests (see untested lines" \
    "above)."
  exit 1
fi
