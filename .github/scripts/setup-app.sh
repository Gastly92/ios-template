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
audit=.github/repository-setup.yml
dest=.github/workflows/repository-setup.yml
if [ -e .github/setup-state.json ] ||
  [ -e "$dest" ] || [ ! -f "$audit" ] ||
  [ ! -f .github/repository.py ]; then
  echo "Check setup files before import." >&2
  exit 1
fi
slug=$(sed -E 's#^.*[/:]([^/]+/[^/]+)$#\1#' \
  <<<"${origin%.git}")
shift
import=false
if [ "${1:-}" = --import ]; then
  import=true
  shift
  # HEAD is the unchanged import commit.
  git rev-parse --verify HEAD^ >/dev/null
fi
for arg in "$@"; do
  case "$arg" in
    --pr*) echo "Preflight first"; exit 1 ;;
  esac
done
# Stop before mutating the checkout so a
# failed preflight can be rerun in place.
python3 .github/bootstrap.py "$slug" "$@"
lower=$(tr '[:upper:]' '[:lower:]' \
  <<<"$name")

# CI comes from the template's latest
# published release (not a tag alone, nor
# a pre-release). Found, and its .github
# fetched into .ci, before anything here
# changes: without one, this stops and can
# be run again later.
api=https://api.github.com/repos
api=${TEMPLATE_API:-$api/Gastly92/ios-template}
url=https://github.com/Gastly92/ios-template
url=${TEMPLATE_URL:-$url}
tag=$(curl -fsSL "$api/releases/latest" \
  2>/dev/null | jq -r '.tag_name // empty') \
  || tag=""
if [ -z "$tag" ]; then
  echo "The template has no published" \
    "release yet; nothing changed." >&2
  exit 1
fi
if [ ! -d .ci/.git ]; then
  git -c advice.detachedHead=false \
    clone -q --depth 1 --sparse \
    --filter=blob:none --branch "$tag" \
    "$url" .ci
  git -C .ci sparse-checkout set \
    --no-cone /.github/
fi
git -C .ci fetch -q --depth 1 origin \
  tag "$tag"
git -C .ci -c advice.detachedHead=false \
  checkout -q "$tag"
# project.yml lists shared packages from
# .ci (the release's .github). A package
# added to the template after that
# release isn't there yet, and the
# project would point at nothing: stop
# before anything changes.
sed -n -E 's#^ +path: (\.ci/[^ ]+)$#\1#p' \
  project.yml | while read -r pkg; do
  if [ ! -f "$pkg/Package.swift" ]; then
    echo "project.yml needs $pkg, which" \
      "the template's latest release," \
      "$tag, doesn't have yet; nothing" \
      "changed. Run this again after the" \
      "next template release." >&2
    exit 1
  fi
done

# Only the template needs these. The
# sample's snapshot images go too: CI
# records the app's own.
git rm -rq README.md tools/README.md \
  tools/worker \
  .github/workflows/tools.yml \
  .github/scripts/setup-app.sh \
  SampleTests/__Snapshots__
git rm -q --ignore-unmatch \
  .github/app-changes.txt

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
git ls-files -z -- . ':!.github/scripts' \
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
sed -i "s#gastly92/ios-template#$slug#g" \
  site/*.html
sed -i "s#OWNER/REPO#$slug#g" \
  docs/NEW-APP.md docs/SNAPSHOT-APP.md

# An icon to start with: the name's first
# letter on the sample's colors (redraw
# with app-icon.sh any time).
if command -v convert >/dev/null; then
  .github/scripts/app-icon.sh \
    "${name:0:1}" '#00B4F0' '#8B2CF5'
fi

# The app's workflows call the template's
# app-*.yml and actions/ci, pinned to that
# release, and run its .github/scripts at
# that release, from .ci. So the shared
# copies go, and .github/scripts links to
# .ci for sessions (setup-ci.sh keeps
# both). Dependabot bumps the pins when
# the template releases.
# A caller of a shared workflow changed
# since that release (merged here, not
# released yet) takes the release's own
# copy of that caller instead, which
# matches the workflow it pins.
# A caller that release lacks (its shared
# workflow is newer) is left out.
wf=.github/workflows
for file in "$wf"/*.yml; do
  calls=$(sed -n -E "s#$(
    )^ *uses: \./$wf/(app-[a-z]+\.yml)\$#$(
    )\1#p" "$file")
  for used in $calls; do
    if ! cmp -s "$wf/$used" ".ci/$wf/$used"
    then
      if [ -f ".ci/$file" ]; then
        cp ".ci/$file" "$file"
        echo "${file##*/}: $used changed" \
          "since $tag, so the $tag copy" \
          "is used."
      else
        git rm -q "$file"
        echo "${file##*/}: $tag has no" \
          "$used yet, so it is left out." \
          "Copy it from the template" \
          "after the next release."
      fi
      break
    fi
  done
done
git rm -rq .github/workflows/app-*.yml \
  .github/actions .github/scripts \
  .github/packages \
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
ln -sfn ../.ci/.github/scripts \
  .github/scripts

# Keep the audit local to new apps. A pin
# bump alone must not change the checks
# required of existing apps.
git mv "$audit" "$dest"
# Only newly generated callers opt in.
# CI Gate still checks every existing job.
ios="$wf/ios-build.yml"
grep -q '^  gate:$' "$ios"
grep -q 'scripts/gate.sh$' "$ios"
sed -i '/^  gate:$/,$ {
  /- uses: actions\/checkout@/a\
      with:\
        fetch-depth: 0\
        persist-credentials: false
}' "$ios"
cat >> "$ios" <<'YAML'

    - name: Setup progress on main
      if: >-
        github.event_name == 'pull_request'
        || github.event_name ==
        'workflow_dispatch'
      env:
        BASE: origin/main
        AUTHOR: >-
          ${{ github.event.pull_request
          .user.login }}
        SOURCE: >-
          ${{ github.event.pull_request
          .head.repo.full_name }}
      shell: bash
      run: |
        file=.github/setup_state.py
        state=.github/setup-state.json
        check=$(mktemp)
        if git cat-file -e "$BASE:$file"
        then
          git show "$BASE:$file" > "$check"
        else
          # First import into a notes repo.
          test -z "$(git log -1 \
            --format=%H "$BASE" -- "$state")"
          cp "$file" "$check"
        fi
        python3 -I "$check" gate
YAML
python3 .github/setup_state.py init

commit=$(git -C .ci rev-parse HEAD)
if $import; then
  # Keep the app's notes verbatim, even
  # when they mention Sample. Combine
  # instructions at shared entry points.
  while IFS= read -r -d '' path; do
    case "$path" in
      AGENTS.md|CLAUDE.md|README.md)
        printf '\n' >> "$path"
        git show "HEAD^:$path" >> "$path"
        ;;
      docs/NEW-APP.md|docs/SNAPSHOT-APP.md)
        echo "Preserved $path in docs/prior"
        mkdir -p docs/prior
        prior="docs/prior/${path##*/}"
        git show "HEAD^:$path" > "$prior"
        ;;
      *)
        git restore --source=HEAD^ -- "$path"
        ;;
    esac
  done < <(git ls-tree -rz --name-only \
    HEAD^ | grep -zE '\.md$')
fi
cat >> README.md <<MD

## Setup checkpoints
Template CI pin: $tag
$commit

See docs/NEW-APP.md step 3 for preflight,
current-head verification and the Pages
check after merge. Green CI alone cannot
establish repository readiness.
If merge switches are hidden, only the
owner may post the exact confirmation
from the setup run after checking them.

## iPhone testing
After merge and Pages verification,
offer the TestFlight handoff in that
guide before suggesting feature work.
Report repository and device readiness
separately. Only the user can defer or
confirm the installed build.

Resume with:
python3 .github/setup_state.py status

Merge progress in a state-only PR.
CI Gate reads main before feature work.
MD
git add -A

# The template's lines fit a name of up to
# 13 letters; a longer one can push some
# past 45 characters. CI's Line length check
# would fail on them, so name them now.
lines=.ci/.github/scripts/check-lines.py
if ! python3 "$lines"; then
  echo "Rewrap the lines above (words" \
    "unchanged), run python3 $lines" \
    "again until it passes, and git add" \
    "the rewrapped files before" \
    "committing: they're staged as they" \
    "were before the rewrap." >&2
fi
echo "Renamed to $name. Setup incomplete."
echo "CI pin: $tag $commit"
echo "See docs/NEW-APP.md step 3."
echo "After CI: python3" \
  ".github/bootstrap.py $slug --pr NUMBER"
echo "Verify Pages after merge."
echo "Repository readiness: pending."
echo "Device testing: pending."
echo "Resume with python3" \
  ".github/setup_state.py status"
echo "After Pages, offer TestFlight" \
  "before feature work (steps 4–8)."
echo "Guide bundle ID, App Store Connect," \
  "API credentials, GitHub secrets," \
  "first upload, internal testing and" \
  "iPhone installation."
echo "Get authorization before actions." \
  "Only the user can defer."
