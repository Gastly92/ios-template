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
  Only retry if each such test first
  reported the stall before any UI test
  passed. Later passes and repeated
  errors in the summary don't disqualify
  an earlier stall.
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

NOPID = re.compile(
    r"Application '[^'\r\n]+' "
    r"does not have a process ID")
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
    if not test.startswith(ui + "."):
        return None
    if NOPID.fullmatch(why.strip()):
        return "nopid"
    if KILL.fullmatch(why.strip()):
        return "kill"
    return None


def stalled(log, ui):
    failed = set(FAILED.findall(log))
    passed = re.search(
        rf"Test Case '-\[{re.escape(ui)}\."
        r"\S+ \S+\]' passed", log)
    retryable = set()
    nopid = {}
    for error in ERROR.finditer(log):
        test, why = error.groups()
        reason = kind(test, why, ui)
        if reason is None:
            return False
        retryable.add(test)
        if reason == "nopid":
            # XCTest repeats errors in its
            # summary after later tests.
            nopid.setdefault(
                test, error.start())
    return (bool(failed)
            and failed == retryable
            and not (passed and any(
                pos > passed.start()
                for pos in nopid.values())))


def main():
    path, ui = sys.argv[1:3]
    with open(path, encoding="utf-8",
              errors="replace") as f:
        log = f.read()
    sys.exit(0 if stalled(log, ui) else 1)


if __name__ == "__main__":
    main()
