#!/usr/bin/env bash
# Turns a copy made with "Use this template"
# into a new app, in place:
#   .github/scripts/setup-app.sh <Name>
# Name is the app's Swift name (e.g.
# QuestLog): its scheme, source folders and
# bundle ID (com.gastly92.questlog). It
# renames the sample to it, points the
# support pages at this repo, draws an icon
# from the name's first letter, and removes
# what only the template needs (this script
# too). Commit the result on a branch and
# open a PR (see docs/NEW-APP.md).
set -euo pipefail

name="${1:?app name, e.g. QuestLog}"
if ! [[ "$name" =~ ^[A-Z][A-Za-z0-9]*$ ]]
then
  echo "Name must be like QuestLog." >&2
  exit 1
fi
cd "$(git rev-parse --show-toplevel)"
origin=$(git remote get-url origin)
if grep -qi '/ios-template' <<<"$origin"
then
  echo "This is the template itself." >&2
  exit 1
fi
lower=$(tr '[:upper:]' '[:lower:]' \
  <<<"$name")

# Only the template needs these. The
# sample's snapshot images go too: CI
# records the app's own.
git rm -rq README.md \
  .github/scripts/setup-app.sh \
  SampleTests/__Snapshots__

# Folders and files named after the sample.
for dir in Sample SampleTests SampleUITests
do
  git mv "$dir" "${dir/Sample/$name}"
done
named=$(git ls-files "$name" \
  | grep Sample || true)
for file in $named; do
  git mv "$file" "${file//Sample/$name}"
done

# Every text file: Sample becomes the app's
# name, in code, docs and bundle IDs.
git ls-files -z \
  | xargs -0 grep -lIE 'Sample|\.sample' \
  | while IFS= read -r file; do
    sed -i -e "s/Sample/$name/g" \
      -e "s/\.sample/.$lower/g" "$file"
  done

# Strip instructions for the template.
start='/^<!-- template -->$/'
end='/^<!-- \/template -->$/'
for doc in CLAUDE.md AGENTS.md; do
  if [ -f "$doc" ]; then
    sed -i "$start,${end}d" "$doc"
  fi
done

cat > README.md <<MD
# $name

An iPhone app. See AGENTS.md.
MD

# The pages link to this repo's issues.
slug=$(sed -E 's#^.*[/:]([^/]+/[^/]+)$#\1#' \
  <<<"${origin%.git}")
sed -i "s#gastly92/ios-template#$slug#g" \
  site/*.html

# An icon to start with: the name's first
# letter on the sample's colors (redraw
# with app-icon.sh any time).
if command -v convert >/dev/null; then
  .github/scripts/app-icon.sh \
    "${name:0:1}" '#00B4F0' '#8B2CF5'
fi

# CI comes from the template: the app's
# workflows call its app-*.yml and
# actions/ci, pinned to its latest release,
# and run its .github/scripts at that
# release, checked out into .ci. So the
# shared copies go, and .github/scripts
# links to .ci for sessions (the session
# hook keeps both). Dependabot bumps the
# pins when the template releases.
url=${TEMPLATE_URL:-https://github.com/Gastly92/ios-template}
tag=$(git ls-remote --tags --refs "$url" \
  'v*' | sed 's#.*refs/tags/##' \
  | grep -E '^v[0-9]+\.[0-9]+\.[0-9]+$' \
  | sort -V | tail -1)
if [ -z "$tag" ]; then
  echo "The template has no release." >&2
  exit 1
fi
git rm -rq .github/workflows/app-*.yml \
  .github/actions .github/scripts \
  .github/checkers .github/swiftlint \
  .github/actionlint.yaml
shared=Gastly92/ios-template/.github
sed -i -E "s#uses: \./\.github/($(
  )(workflows/app-[a-z]+\.yml|$(
  )actions/ci))\$#$(
  )uses: $shared/\1@$tag#" \
  .github/workflows/*.yml
cat >> .gitignore <<'IGNORE'
# Links to the template's scripts in .ci.
/.github/scripts
IGNORE
# Dependabot bumps those pins (SwiftLint,
# the checkers) in the template only, and
# checks daily for a template release.
awk '/^  - package-ecosystem: / {
    skip = ($3 == "docker" || $3 == "pip")
    if (!skip) printf "%s", held
    held = ""
  }
  /^  #/ { held = held $0 "\n"; next }
  skip && /^    / { next }
  /^  - package-ecosystem: / && skip { next }
  { printf "%s", held; held = ""; print }
  END { printf "%s", held }' \
  .github/dependabot.yml > dependabot.tmp
sed '/ecosystem: github-actions/,/interval/{
  s/interval: weekly/interval: daily/
}' dependabot.tmp > .github/dependabot.yml
rm dependabot.tmp
if [ ! -d .ci/.git ]; then
  git clone -q --depth 1 --sparse \
    --filter=blob:none --branch "$tag" \
    "$url" .ci 2>/dev/null
  git -C .ci sparse-checkout set \
    --no-cone /.github/
fi
ln -sfn ../.ci/.github/scripts \
  .github/scripts

git add -A
echo "Set up $name. Review, commit and push."
