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
- "Failed to terminate <app>:<pid>:
  Failed to terminate <app>:0", the whole
  message, in a UI test: closing the
  previous test's app, before a launch,
  hung (about a minute) and failed. That's
  the simulator losing the process, not
  the app (a kill can't be refused), so it
  counts even after UI tests passed. An
  assertion that merely quotes the words
  is any other error.

Otherwise 1, so the failure stands (a
retry's green run would hide it).
"""
import re
import sys

NOPID = "does not have a process ID"
KILL = re.compile(
    r"Failed to terminate ([\w.-]+):\d+: "
    r"Failed to terminate \1:0")
FAILED = re.compile(
    r"Test Case '-\[(\S+ \S+)\]' failed")
ERROR = re.compile(
    r": error: -\[(\S+ \S+)\] : (.*)")


def kind(test, why, ui):
    """ "nopid", "kill", or None for any
    other error."""
    if NOPID in why:
        return "nopid"
    if (test.startswith(ui + ".")
            and KILL.fullmatch(why.strip())):
        return "kill"
    return None


def stalled(log, ui):
    failed = set(FAILED.findall(log))
    errors = [(t, kind(t, why, ui))
              for t, why
              in ERROR.findall(log)]
    nopid = {t for t, k in errors
             if k == "nopid"}
    kill = {t for t, k in errors
            if k == "kill"}
    other = [t for t, k in errors if not k]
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
