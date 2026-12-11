#!/bin/bash
# Signs (sign) or checks (check) an app and
# its extensions' entitlements, for
# app-upload.yml:
#   bundles.sh sign|check <app>
# $ENTITLEMENTS is the app's file (may be
# empty), $EXTENSIONS its extensions'
# files, space-separated, each named after
# its target (Widget/Widget.entitlements
# for PlugIns/Widget.appex). An unsigned
# archive carries no entitlements, so
# `sign` signs each extension ad hoc with
# its file, then the app (inside out:
# the app's signature covers theirs);
# export keeps them. Both check each
# bundle has its file's entitlements
# (entitlements.sh) and that extensions
# use only the app's App Groups
# (app-groups.py).
set -euo pipefail

mode="$1"
app="$2"
here=$(dirname "$0")
app_file="${ENTITLEMENTS:-}"
read -ra files <<<"${EXTENSIONS:-}"

# Signs bundle $1 with file $2 (sign mode),
# then checks it has them.
apply() {
  if [ "$mode" = sign ]; then
    codesign --force --sign - \
      --entitlements "$2" \
      --generate-entitlement-der "$1"
  fi
  ENTITLEMENTS="$2" \
    "$here/entitlements.sh" "$1"
}

# Bundle $1's signed entitlements, into
# file $2 (empty if it has none).
signed() {
  codesign -d --entitlements - --xml \
    "$1" > "$2" 2>/dev/null || : > "$2"
}

pairs=()
# (The ${a[@]+...} form: macOS bash 3.2
# calls an empty array unbound.)
for file in ${files[@]+"${files[@]}"}; do
  name=$(basename "$file" .entitlements)
  appex="$app/PlugIns/$name.appex"
  if [ ! -d "$appex" ]; then
    echo "::error::$file names $name," \
      "but the app has no" \
      "PlugIns/$name.appex."
    exit 1
  fi
  apply "$appex" "$file"
done
if [ -n "$app_file" ]; then
  apply "$app" "$app_file"
fi

# Every extension the app holds, listed or
# not, against the app's App Groups.
work=$(mktemp -d)
signed "$app" "$work/app.plist"
for appex in "$app"/PlugIns/*.appex; do
  [ -d "$appex" ] || continue
  name=$(basename "$appex" .appex)
  signed "$appex" "$work/$name.plist"
  pairs+=("$name=$work/$name.plist")
done
python3 "$here/app-groups.py" \
  "$work/app.plist" ${pairs[@]+"${pairs[@]}"}
