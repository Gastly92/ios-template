#!/bin/bash
# Claude Code cloud sessions: install the
# tools shared with Codex.
set -euo pipefail

remote="${CLAUDE_CODE_REMOTE:-}"
[ "$remote" = true ] || exit 0
cd "$CLAUDE_PROJECT_DIR"

# An app runs the template's scripts at the
# release its CI is pinned to, as its CI
# does: the template's .github, kept in
# .ci, with .github/scripts linked into it
# (neither is committed).
if [ ! -e .github/scripts ] \
  || [ -L .github/scripts ]; then
  url=https://github.com/Gastly92/ios-template
  tag=$(sed -n -E \
    's#.*/app-ci\.yml@([^ ]+).*#\1#p' \
    .github/workflows/ios-build.yml \
    | head -1)
  if [ ! -d .ci/.git ]; then
    git clone -q --depth 1 --sparse \
      --filter=blob:none "$url" .ci
    git -C .ci sparse-checkout set \
      --no-cone /.github/
  fi
  git -C .ci fetch -q --depth 1 origin \
    tag "$tag"
  git -C .ci -c advice.detachedHead=false \
    checkout -q "$tag"
  ln -sfn ../.ci/.github/scripts \
    .github/scripts
fi
bash .github/scripts/setup-dev.sh
venv="$HOME/.cache/app-venv"
echo "export PATH=\"$venv/bin:\$PATH\"" \
  >> "$CLAUDE_ENV_FILE"

# A copy made with "Use this template" and
# not set up yet: tell Claude what to do.
origin=$(git remote get-url origin \
  2>/dev/null || true)
if [ -f .github/scripts/setup-app.sh ] \
  && [ ! -L .github/scripts ] \
  && ! grep -qi '/ios-template' <<<"$origin"
then
  cat <<'MD'
# This repo needs setting up

It was made from ios-template ("Use this
template") and is still the template's
sample. Follow "Setting up a new repo
(for Claude)" in docs/NEW-APP.md as soon
as the user asks for anything, before
other work.
MD
fi
