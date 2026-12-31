#!/usr/bin/env bash
# Build & Test's last step: draws every
# screen in each language the String
# Catalog has besides English, for the
# `screens` artifact, to look over
# (docs/LANGUAGES.md). Only when someone
# will look: in a run started by hand, and
# in a PR that changes the catalog. An app
# with English alone, or a push that left
# the words as they were, draws nothing.
# Run from the app's root, after the tests
# (run-tests.sh test screens draws over
# the English images and puts them back).
#   EVENT  the run's event
#   BASE   a PR's base commit
set -euo pipefail

here=$(dirname "$0")
app=$(sed -n 's/^name: *//p' project.yml)
catalog="$app/Localizable.xcstrings"
if [ ! -f "$catalog" ]; then
  echo "No String Catalog: nothing to draw."
  exit 0
fi
count=$(python3 - "$catalog" <<'PY'
import json, sys
c = json.load(open(sys.argv[1]))
langs = {l for e in c["strings"].values()
  for l in e.get("localizations", {})}
print(len(langs - {c["sourceLanguage"]}))
PY
)
if [ "$count" -eq 0 ]; then
  echo "English alone: nothing to draw."
  exit 0
fi
case "${EVENT:-}" in
  workflow_dispatch) ;;
  pull_request)
    # The checkout is the merge with BASE,
    # one commit deep.
    git fetch -q --depth=1 origin "$BASE"
    if git diff --quiet "$BASE" HEAD \
      -- "$catalog"; then
      echo "The String Catalog is as on" \
        "the base: not drawn. Run the" \
        "workflow by hand to draw them."
      exit 0
    fi ;;
  *)
    echo "Drawn only in a PR that changes" \
      "the String Catalog and in a run" \
      "started by hand."
    exit 0 ;;
esac
"$here/run-tests.sh" boot || true
"$here/run-tests.sh" test screens
summary="${GITHUB_STEP_SUMMARY:-/dev/stdout}"
echo "Translated screens: the \`screens\`" \
  "artifact, a folder per language." \
  >> "$summary"
