#!/bin/bash
# Runs SwiftLint in Docker, with the version
# pinned in .github/swiftlint/Dockerfile.
# CI's SwiftLint check runs this too, so a
# clean run here means a clean run there.
# Starts the Docker daemon if it isn't
# running (as in Claude Code cloud
# sessions). `--prepare` only starts Docker
# and downloads the image. For CI's cache
# of the image: `--key` prints the cache
# key for the pinned version (`key=...`),
# and `--save <file>` writes the image
# there and prints `saved=true`, or
# nothing when it was never pulled.
set -euo pipefail

root="$(git rev-parse --show-toplevel)"
# Beside this script: in an app, the
# template's copy in .ci.
here=$(dirname "$(readlink -f "$0")")
pin="$here/../swiftlint/Dockerfile"
image="$(sed -n 's/^FROM //p' "$pin")"

if [ "${1:-}" = "--key" ]; then
  echo "key=swiftlint-${image//[^a-z0-9.]/-}"
  exit 0
fi

if ! docker info >/dev/null 2>&1; then
  (dockerd >/tmp/dockerd.log 2>&1 &)
  for _ in $(seq 1 30); do
    docker info >/dev/null 2>&1 && break
    sleep 1
  done
fi

if [ "${1:-}" = "--prepare" ]; then
  docker pull -q "$image" >/dev/null
  exit 0
fi

if [ "${1:-}" = "--save" ]; then
  if docker image inspect "$image" \
    >/dev/null 2>&1; then
    docker save -o "$2" "$image"
    echo "saved=true"
  fi
  exit 0
fi

echo "Linting with $image"
# Plain file:line output: GitHub shows only
# 10 annotations per step.
docker run --rm -v "$root:/work" -w /work \
  --entrypoint swiftlint "$image" \
  lint --strict --quiet --reporter xcode
