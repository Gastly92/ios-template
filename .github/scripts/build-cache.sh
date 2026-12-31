#!/usr/bin/env bash
# main's saved build, which PR runs start
# from (app-ci.yml's `Cache key`).
#   build-cache.sh sum
#     the part of the key that names what
#     was built: project.yml without its
#     version lines (a feature PR bumps
#     them) and the packages. Run in the
#     app's folder, on a Mac or Linux.
#   build-cache.sh due <sum>
#     on a tested merge: writes `warm`,
#     whether main builds a new one. Not
#     while one with this sum is younger
#     than DAYS: a PR rebuilds what changed
#     since, and each refresh takes a Mac.
#     Any doubt means yes.
# `due` needs GH_TOKEN (actions: read).
set -euo pipefail

DAYS=3

sum() {
  local version
  version="(MARKETING|CURRENT_PROJECT)"
  version+="_VERSION:"
  # LC_ALL: the same order everywhere (a
  # Mac's own, by language, isn't Linux's).
  {
    grep -vE "$version" project.yml
    find Packages -type f \
      | LC_ALL=C sort | tr '\n' '\0' \
      | xargs -0 cat
  } | shasum | cut -c1-12
}

# Hours since main last saved a build with
# this sum; nothing when there is none. The
# key also names the Xcode, which only a
# Mac knows: a new one waits up to DAYS.
age() {
  local url="repos/$GITHUB_REPOSITORY"
  url+="/actions/caches?key=build-"
  url+="&ref=refs/heads/main"
  url+="&sort=created_at&direction=desc"
  url+="&per_page=100"
  gh api "$url" | jq -r --arg sum "$1" '
    [.actions_caches[]
      | select(.key
        | contains("-" + $sum + "-"))
      | .created_at
      | sub("\\.[0-9]+Z$"; "Z")
      | fromdateiso8601]
    | if . == [] then empty
      else (now - max) / 3600 | floor
      end'
}

due() {
  local hours warm=true why
  if [ -z "$1" ]; then
    why="its key isn't known"
  elif ! hours=$(age "$1"); then
    why="the saved builds can't be read"
  elif [ -z "$hours" ]; then
    why="none is saved for $1"
  elif ((hours < DAYS * 24)); then
    warm=false
    why="$1 was saved $hours h ago"
  else
    why="$1 is $hours h old"
  fi
  echo "Refresh main's saved build:" \
    "$warm ($why)."
  echo "warm=$warm" >> "$GITHUB_OUTPUT"
}

case "${1:-}" in
  sum) sum ;;
  due) due "${2:-}" ;;
  *)
    echo "usage: $0 sum | due <sum>" >&2
    exit 2
    ;;
esac
