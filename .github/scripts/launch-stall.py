#!/usr/bin/env python3
"""Whether a shard failed only because its
first app launch stalled, so run-tests.sh
may run it once more:

  launch-stall.py <log> <UI test target>

Exits 0 only when every failed test failed
with "does not have a process ID" (XCTest
waited for the app, which never started),
no test has any other error, and no UI
test passed: once the app has launched,
a later launch failure is the app's.
Otherwise 1, so the failure stands (a
retry's green run would hide it).
"""
import re
import sys

NOPID = "does not have a process ID"
FAILED = re.compile(
    r"Test Case '-\[(\S+ \S+)\]' failed")
ERROR = re.compile(
    r": error: -\[(\S+ \S+)\] : (.*)")


def stalled(log, ui):
    failed = set(FAILED.findall(log))
    errors = ERROR.findall(log)
    stuck = {t for t, why in errors
             if NOPID in why}
    other = [t for t, why in errors
             if NOPID not in why]
    passed = re.search(
        rf"Test Case '-\[{re.escape(ui)}\."
        r"\S+ \S+\]' passed", log)
    return (bool(failed)
            and failed == stuck
            and not other
            and not passed)


def main():
    path, ui = sys.argv[1:3]
    with open(path, encoding="utf-8",
              errors="replace") as f:
        log = f.read()
    sys.exit(0 if stalled(log, ui) else 1)


if __name__ == "__main__":
    main()
