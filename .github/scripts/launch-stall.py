#!/usr/bin/env python3
"""Whether a shard failed only because an
app launch stalled, so run-tests.sh may run
it once more:

  launch-stall.py <log> <UI test target>

Exits 0 only when every failed test failed
with a launch stall and no test has any
other error. The recognized stalls are:

- A missing process ID or Xcode's exact
  XCUIApplicationImpl launch timeout:
  XCTest waited for the app to launch.
  So is `launchPatiently`'s own failure
  (the `Screens` package), after a
  missing process ID and a longer wait.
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

Prints the stalled tests, one a line as
xcodebuild names them, when running just
those again is enough: other UI tests
passed, and the log shows every test that
started ended, in a session that ran to
its end. Prints nothing when that isn't
certain: then run the whole shard.
"""
import re
import sys

NOPID = re.compile(
    r"Application '[^'\r\n]+' "
    r"does not have a process ID")
PATIENT = re.compile(
    r"failed - App launch stalled: "
    r"never reported running")
XCODE_TIMEOUT = re.compile(
    r"Failed to launch "
    r"<XCUIApplicationImpl: "
    r"0x[0-9a-fA-F]+ [\w.-]+ at "
    r"[^<>\r\n]+\.app> via Xcode: "
    r"Timed out while launching "
    r"application via Xcode\.")
KILL = re.compile(
    r"Failed to terminate ([\w.-]+):\d+: "
    r"Failed to terminate \1:0")
FAILED = re.compile(
    r"Test Case '-\[(\S+ \S+)\]' failed")
ERROR = re.compile(
    r": error: -\[(\S+ \S+)\] : (.*)")


def kind(test, why, ui):
    """ "launch", "kill", or None for any
    other error."""
    if not test.startswith(ui + "."):
        return None
    why = why.strip()
    if any(stall.fullmatch(why) for stall
           in (NOPID, PATIENT,
               XCODE_TIMEOUT)):
        return "launch"
    if KILL.fullmatch(why):
        return "kill"
    return None


STARTED = re.compile(
    r"Test Case '-\[(\S+ \S+)\]' started")
ENDED = re.compile(
    r"Test Case '-\[(\S+ \S+)\]' "
    r"(passed|failed|skipped)")


def alone(log, ui):
    """The stalled tests, if every other
    test of the session ran."""
    ended = dict(ENDED.findall(log))
    end = f"Test Suite '{ui}.xctest' failed"
    if (end not in log
            or "Restarting after" in log
            or set(STARTED.findall(log))
            != set(ended)
            or "passed" not in
            ended.values()):
        return []
    return [
        re.sub(r"[. ]", "/", test)
        for test, result in ended.items()
        if result == "failed"]


def stalled(log, ui):
    failed = set(FAILED.findall(log))
    passed = re.search(
        rf"Test Case '-\[{re.escape(ui)}\."
        r"\S+ \S+\]' passed", log)
    retryable = set()
    first = {}
    for error in ERROR.finditer(log):
        test, why = error.groups()
        reason = kind(test, why, ui)
        if reason is None:
            return False
        retryable.add(test)
        if reason == "launch":
            # XCTest repeats errors in its
            # summary after later tests.
            first.setdefault(
                test, error.start())
    return (bool(failed)
            and failed == retryable
            and not (passed and any(
                pos > passed.start()
                for pos in first.values())))


def main():
    path, ui = sys.argv[1:3]
    with open(path, encoding="utf-8",
              errors="replace") as f:
        log = f.read()
    if not stalled(log, ui):
        sys.exit(1)
    for test in alone(log, ui):
        print(test)


if __name__ == "__main__":
    main()
