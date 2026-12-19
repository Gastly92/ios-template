#!/bin/bash
# Claude Code cloud sessions: install the
# tools shared with Codex.
set -euo pipefail

remote="${CLAUDE_CODE_REMOTE:-}"
[ "$remote" = true ] || exit 0
cd "$CLAUDE_PROJECT_DIR"

# The shared scripts (an app's .ci) and the
# checkers.
bash .github/setup-ci.sh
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
(for any agent)" in docs/NEW-APP.md as soon
as the user asks for anything, before
other work.
MD
fi
