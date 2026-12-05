#!/bin/bash
# Install the checkers used in CI. In an
# app, run from the template's copy in .ci.
set -euo pipefail
here=$(dirname "$(readlink -f "$0")")
cd "$(git rev-parse --show-toplevel)"

venv="$HOME/.cache/app-venv"
if [ ! -x "$venv/bin/pip" ]; then
  python3 -m venv "$venv"
fi
"$venv/bin/pip" install -q \
  --disable-pip-version-check \
  -r "$here/../checkers/requirements.txt"

# Warm the lint image when Docker exists.
if command -v docker >/dev/null; then
  lint="$here/swiftlint.sh"
  (nohup "$lint" --prepare \
    </dev/null >/dev/null 2>&1 &)
fi
