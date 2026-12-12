#!/usr/bin/env python3
"""Whether a shard failed only because an
app launch stalled, so run-tests.sh may run
it once more:

  launch-stall.py <log> <UI test target>

Exits 0 only when every failed test failed
with a launch stall and no test has any
other error. Two stalls count:

- "does not have a process ID": XCTest
  waited for the app, which never started.
  Only while no UI test has passed: once
  the app has launched, a later launch
  failure is the app's.
- "Failed to terminate": closing the
  previous test's app, before a launch,
  hung (about a minute) and failed, often
  naming pid 0. That's the simulator
  losing the process, not the app (a kill
  can't be refused), so it counts even
  after UI tests passed.

Otherwise 1, so the failure stands (a
retry's green run would hide it).
"""
import re
import sys

NOPID = "does not have a process ID"
KILL = "Failed to terminate"
FAILED = re.compile(
    r"Test Case '-\[(\S+ \S+)\]' failed")
ERROR = re.compile(
    r": error: -\[(\S+ \S+)\] : (.*)")


def stalled(log, ui):
    failed = set(FAILED.findall(log))
    errors = ERROR.findall(log)
    nopid = {t for t, why in errors
             if NOPID in why}
    kill = {t for t, why in errors
            if KILL in why}
    other = [t for t, why in errors
             if NOPID not in why
             and KILL not in why]
    passed = re.search(
        rf"Test Case '-\[{re.escape(ui)}\."
        r"\S+ \S+\]' passed", log)
    return (bool(failed)
            and failed == nopid | kill
            and not other
            and not (nopid and passed))


def main():
    path, ui = sys.argv[1:3]
    with open(path, encoding="utf-8",
              errors="replace") as f:
        log = f.read()
    sys.exit(0 if stalled(log, ui) else 1)


if __name__ == "__main__":
    main()
