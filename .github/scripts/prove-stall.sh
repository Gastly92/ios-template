#!/usr/bin/env bash
# TEMPORARY: forces rest's first launch to
# stall with no report: freezes the
# simulator's testmanagerd until the test
# has failed (255 s was too short: XCTest
# took over 60 s to give up), 8 min at most.
set -u
say() { echo "$(date -u +%T) $*"; }
pids=$(pgrep -f \
  'RuntimeRoot/usr/libexec/testmanagerd')
say "will freeze testmanagerd: $pids"
[ -n "$pids" ] || exit 0
for _ in $(seq 1 6000); do
  grep -qF 'Launch com.' build/test.log \
    2>/dev/null && break
  sleep 0.05
done
# shellcheck disable=SC2086
kill -STOP $pids
say "froze testmanagerd"
for _ in $(seq 1 480); do
  grep -qF 'never reported running' \
    build/test.log 2>/dev/null && break
  sleep 1
done
# shellcheck disable=SC2086
kill -CONT $pids
say "released testmanagerd"
