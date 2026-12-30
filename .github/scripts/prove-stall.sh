#!/usr/bin/env bash
# TEMPORARY: forces rest's first launch to
# stall with no report: freezes the
# simulator's testmanagerd for longer than
# the patient launch waits (60 + 180 s).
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
sleep 255
# shellcheck disable=SC2086
kill -CONT $pids
say "released testmanagerd"
