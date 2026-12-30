#!/usr/bin/env bash
# TEMPORARY: forces a launch stall, to
# prove `launchPatiently`. Freezes the
# simulator's testmanagerd from a session's
# first launch until 100 s later, so
# XCTest hears late that the app runs.
set -u
say() { echo "$(date -u +%T) $*"; }
for _ in $(seq 1 2400); do
  grep -qF 'Launch com.' build/test.log \
    2>/dev/null && break
  sleep 0.2
done
pids=$(pgrep -f \
  'RuntimeRoot/usr/libexec/testmanagerd')
say "freezing testmanagerd: $pids"
# shellcheck disable=SC2086
kill -STOP $pids
sleep 100
pgrep -fl 'Sample\.app/Sample( |$)' \
  | cut -c1-200
# shellcheck disable=SC2086
kill -CONT $pids
say "released testmanagerd"
