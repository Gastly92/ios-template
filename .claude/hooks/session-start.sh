#!/bin/bash
# Claude Code cloud sessions: install the
# tools shared with Codex.
set -euo pipefail

remote="${CLAUDE_CODE_REMOTE:-}"
[ "$remote" = true ] || exit 0
cd "$CLAUDE_PROJECT_DIR"

# An app runs the template's scripts (CI
# does too): its .github, kept in .ci.
tools=.
if [ ! -f .github/scripts/gate.sh ]; then
  tools=.ci
  url=https://github.com/Gastly92/ios-template
  if [ -d .ci/.git ]; then
    git -C .ci pull -q --ff-only
  else
    git clone -q --depth 1 --sparse \
      --filter=blob:none "$url" .ci
    git -C .ci sparse-checkout set \
      --no-cone /.github/
  fi
fi
bash "$tools/.github/scripts/setup-dev.sh"
venv="$HOME/.cache/app-venv"
echo "export PATH=\"$venv/bin:\$PATH\"" \
  >> "$CLAUDE_ENV_FILE"

# A copy made with "Use this template" and
# not set up yet: tell Claude what to do.
origin=$(git remote get-url origin \
  2>/dev/null || true)
if [ -f .github/scripts/setup-app.sh ] \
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
