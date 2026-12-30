#!/usr/bin/env bash
# TEMPORARY: forces a launch stall, to
# prove `launchPatiently`. Freezes the
# simulator's testmanagerd from a session's
# first launch until 100 s later. For the
# shard's first try of localization, the
# package also acts as if no report came
# (/private/tmp/no-report).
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
sleep 100
# shellcheck disable=SC2086
kill -CONT $pids
say "released testmanagerd"
