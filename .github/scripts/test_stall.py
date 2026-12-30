"""Cases for launch-stall.py (when
run-tests.sh runs a shard again after an
app launch stalled), run by CI's
Quick checks job with the other
test_*.py. The lines are as xcodebuild
logs them."""
import importlib.util
import pathlib
import unittest

HERE = pathlib.Path(__file__).parent
util = importlib.util
spec = util.spec_from_file_location(
    "launch_stall", HERE / "launch-stall.py")
stall = util.module_from_spec(spec)
spec.loader.exec_module(stall)

UI = "SampleUITests"
UNIT_OK = (
    "Test Case '-[SampleTests.ItemTests "
    "testSorts]' passed (0.01 seconds).\n")
UNIT_BAD = (
    "/x/ItemTests.swift:9: error: "
    "-[SampleTests.ItemTests testSorts] : "
    "XCTAssertEqual failed\n"
    "Test Case '-[SampleTests.ItemTests "
    "testSorts]' failed (0.01 seconds).\n")
UI_OK = (
    "Test Case '-[SampleUITests.ListTests "
    "testAdds]' passed (12.0 seconds).\n")
STALL = (
    "/x/App.swift:28: error: "
    "-[SampleUITests.ListTests testOpens] : "
    "Application 'com.gastly92.sample' "
    "does not have a process ID\n"
    "Test Case '-[SampleUITests.ListTests "
    "testOpens]' failed (150.8 seconds).\n")

# Less Money #13, run 49632986784:
# Xcode reports a launch timeout before
# widget UI tests pass. App/path shortened.
TIMEOUT = (
    "/x/App.swift:28: error: "
    "-[SampleUITests.ListTests testOpens] : "
    "Failed to launch <XCUIApplicationImpl: "
    "0x108646900 com.gastly92.sample at "
    "/x/Debug-iphonesimulator/Sample.app> "
    "via Xcode: Timed out while launching "
    "application via Xcode.\n"
    "Test Case '-[SampleUITests.ListTests "
    "testOpens]' failed "
    "(231.626 seconds).\n")

# Closing the previous test's app hung, as
# a gastly92/one-very-last-story run logged
# it (PR #14).
KILL = (
    "/x/App.swift:32: error: "
    "-[SampleUITests.ListTests testDeletes]"
    " : Failed to terminate "
    "com.gastly92.sample:6329: Failed to "
    "terminate com.gastly92.sample:0\n"
    "Test Case '-[SampleUITests.ListTests "
    "testDeletes]' failed (67.2 seconds).\n")


class Alone(unittest.TestCase):
    """Which tests to run again without
    the rest of the session."""

    HUNG = f"{UI}/ListTests/testOpens"
    END = f"Test Suite '{UI}.xctest' failed"

    def log(self, *parts):
        begun = "".join(
            line.split("' ")[0]
            + "' started.\n"
            for part in parts
            for line in part.splitlines()
            if line.startswith("Test Case"))
        return begun + "".join(parts) \
            + self.END + " at 2026.\n"

    def test_others_passed(self):
        log = self.log(STALL, UI_OK)
        self.assertEqual(
            stall.alone(log, UI),
            [self.HUNG])
        both = self.log(STALL, UI_OK, KILL)
        self.assertEqual(
            stall.alone(both, UI),
            [self.HUNG,
             f"{UI}/ListTests/testDeletes"])

    def test_none_passed(self):
        self.assertEqual(stall.alone(
            self.log(STALL), UI), [])

    def test_not_all_ended(self):
        """A test that never ended, a
        session cut short, or a runner
        that crashed on the way."""
        log = self.log(STALL, UI_OK)
        begun = f"Test Case '-[{UI}.A " \
            "testB]' started.\n"
        for bad in (
                begun + log,
                log.replace(self.END, ""),
                log + "Restarting after "
                "unexpected exit"):
            self.assertEqual(
                stall.alone(bad, UI), [])


class Stalled(unittest.TestCase):
    def check(self, log, want):
        self.assertIs(
            stall.stalled(log, UI), want)

    def test_stall_alone(self):
        self.check(UNIT_OK + STALL, True)

    def test_patient_launch(self):
        """The app never reported running,
        after `launchPatiently`'s longer
        wait: the same stall. Words around
        it make it any other failure."""
        words = "failed - App launch " \
            "stalled: never reported running"
        log = STALL.replace(
            "Application 'com.gastly92."
            "sample' does not have a "
            "process ID", words)
        self.assertIn(words, log)
        self.check(UNIT_OK + log, True)
        self.check(UI_OK + log, False)
        self.check(log.replace(
            words, words + " twice"), False)

    def test_stall_repeated_in_log(self):
        # xcodebuild prints a failure again
        # in its summary.
        self.check(STALL + STALL, True)

    def test_unit_failure_and_stall(self):
        self.check(UNIT_BAD + STALL, False)

    def test_less_money_first_launch(self):
        # Main run 49440901009: the overview
        # did not launch; widgets passed.
        # The failed case is echoed later.
        first = STALL.replace(
            "ListTests testOpens",
            "OverviewTests "
            "testSampleAccounts")
        log = (
            UNIT_OK + first + "".join(
                "Test Case '-[SampleUITests."
                f"WidgetTests {test}]"
                "' passed "
                "(17.2 seconds).\n"
                for test in (
                    "testOverviewOpensWidgetSettings",
                    "testRetryKeepsReportingFailure",
                    "testSamplePurchaseShowsInPreview",
                )
            )
        )
        self.check(log + first, True)

    def test_two_distinct_stalls(self):
        later = STALL.replace(
            "testOpens", "testRefreshes")
        self.check(
            STALL + later + UI_OK, True)
        self.check(
            STALL + UI_OK + later, False)

    def test_assertion_quoting_no_pid(self):
        quoted = STALL.replace(
            "Application ",
            "XCTAssertTrue failed - "
            "Application ")
        self.check(quoted, False)

    def test_no_pid_outside_ui(self):
        unit = STALL.replace(
            "SampleUITests", "SampleTests")
        self.check(unit, False)

    def test_stall_after_a_ui_pass(self):
        self.check(UI_OK + STALL, False)

    def test_timeout_before_ui_pass(self):
        self.check(
            UNIT_OK + TIMEOUT + UI_OK
            + TIMEOUT,
            True)

    def test_timeout_after_ui_pass(self):
        self.check(UI_OK + TIMEOUT, False)

    def test_timeout_with_unit_failure(self):
        self.check(UNIT_BAD + TIMEOUT, False)

    def test_timeout_outside_ui(self):
        unit = TIMEOUT.replace(
            "SampleUITests", "SampleTests")
        self.check(unit, False)

    def test_assertion_quoting_timeout(self):
        quoted = TIMEOUT.replace(
            "Failed to launch",
            "XCTAssertTrue failed - "
            "Failed to launch")
        self.check(quoted, False)

    def test_other_launch_error(self):
        other = TIMEOUT.replace(
            "Timed out while launching "
            "application via Xcode.",
            "Debugger could not attach.")
        self.check(other, False)

    def test_failed_without_the_stall(self):
        crash = (
            "Test Case '-[SampleUITests."
            "ListTests testOpens]' failed "
            "(3.0 seconds).\n")
        self.check(UNIT_OK + crash, False)

    def test_kill_after_a_ui_pass(self):
        # The simulator lost the process,
        # whatever ran before.
        self.check(UI_OK + KILL, True)

    def test_kill_and_stall(self):
        self.check(KILL + STALL, True)

    def test_kill_and_stall_after_a_pass(
            self):
        # The no-PID stall still needs no
        # UI test to have passed.
        self.check(
            UI_OK + KILL + STALL, False)

    def test_unit_failure_and_kill(self):
        self.check(UNIT_BAD + KILL, False)

    def test_kill_and_another_ui_failure(
            self):
        other = (
            "/x/ListTests.swift:20: error: "
            "-[SampleUITests.ListTests "
            "testAdds] : "
            "XCTAssertTrue failed\n"
            "Test Case '-[SampleUITests."
            "ListTests testAdds]' failed "
            "(9.0 seconds).\n")
        self.check(
            UI_OK + KILL + other, False)

    def test_assertion_quoting_kill(self):
        # A unit test's own message with the
        # words is that test failing.
        quoted = (
            "/x/ItemTests.swift:9: error: "
            "-[SampleTests.ItemTests "
            "testStops] : XCTAssertTrue "
            "failed - Failed to terminate "
            "helper\n"
            "Test Case '-[SampleTests."
            "ItemTests testStops]' failed "
            "(0.01 seconds).\n")
        self.check(quoted + KILL, False)

    def test_kill_shape_outside_ui(self):
        # The full message, but from a unit
        # test: not the UI runner's close.
        unit = KILL.replace(
            "SampleUITests", "SampleTests")
        self.check(UNIT_OK + unit, False)

    def test_nothing_failed(self):
        self.check(UNIT_OK + UI_OK, False)


if __name__ == "__main__":
    unittest.main()
