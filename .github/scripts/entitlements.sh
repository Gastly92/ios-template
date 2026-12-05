#!/bin/bash
# Fails if the signed app at $1 lacks an
# entitlement the app asks for, so a
# TestFlight build never ships without one
# (CI builds unsigned and can't tell):
#   entitlements.sh <app> [<value>]
# The app asks for the ones in $ENTITLEMENTS
# (default <name>/<name>.entitlements, the
# name in project.yml): each key, and each
# item of a list (e.g. the iCloud
# containers). Other values aren't compared:
# signing sets some (aps-environment). With
# a value (e.g. Development, for iCloud's
# Development environment), also fails
# unless the app has it.
set -euo pipefail

app="$1"
name=$(sed -n 's/^name: *//p' project.yml)
want="$name/$name.entitlements"
want="${ENTITLEMENTS:-$want}"
list=$(mktemp)
codesign -d --entitlements - --xml "$app" \
  > "$list"
plutil -p "$list"
python3 - "$want" "$list" "${2:-}" <<'PY'
import plistlib
import sys

want_path, have_path, value = sys.argv[1:]
with open(want_path, "rb") as file:
    want = plistlib.load(file)
with open(have_path, "rb") as file:
    have = plistlib.load(file)
app = "The signed app"
missing = []
for key, items in want.items():
    if key not in have:
        missing.append(key)
    elif isinstance(items, list):
        missing += [
            f"{key}: {item}"
            for item in items
            if item not in have[key]
        ]
if value and value not in have.values():
    missing.append(value)
for entry in missing:
    print(f"::error::{app} lacks {entry}")
if missing:
    sys.exit(1)
print(f"{app} has all {len(want)}"
      f" entitlements in {want_path}.")
PY
