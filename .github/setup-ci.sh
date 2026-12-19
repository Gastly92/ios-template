#!/bin/bash
# Gets a checkout ready to run the shared
# scripts and checkers, in any session
# (Claude's session hook runs it; run it
# once yourself otherwise). In an app, it
# first fetches the template's .github, at
# the release the app's CI is pinned to,
# into .ci, and links .github/scripts to
# it (neither is committed). Then it
# installs the checkers (setup-dev.sh).
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"

# An app: git tracks no .github/scripts
# (the template tracks its own).
tracked=$(git ls-files .github/scripts)
if [ -z "$tracked" ]; then
  url=https://github.com/Gastly92/ios-template
  url=${TEMPLATE_URL:-$url}
  tag=$(sed -n -E \
    's#.*/app-ci\.yml@([^ ]+).*#\1#p' \
    .github/workflows/ios-build.yml \
    | head -1)
  if [ -z "$tag" ]; then
    echo "ios-build.yml pins no template" \
      "release." >&2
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
  # A folder left from before the app
  # used .ci (git removed the tracked
  # scripts, not ignored files such as
  # __pycache__): moved into .ci, kept.
  if [ -d .github/scripts ] \
    && [ ! -L .github/scripts ]; then
    old=".ci/old-scripts-$(date +%s)"
    mv .github/scripts "$old"
    echo "Moved the old .github/scripts" \
      "to $old."
  fi
  ln -sfn ../.ci/.github/scripts \
    .github/scripts
fi
bash .github/scripts/setup-dev.sh

# Status is advisory here. CI still
# rejects invalid setup evidence.
state=.github/setup-state.json
if [ -f "$state" ]; then
  if ! python3 .github/setup_state.py status
  then
    echo "Warning: check $state." >&2
    echo "Setup remains unverified." >&2
  fi
fi
