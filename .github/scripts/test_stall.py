"""Cases for launch-stall.py (when
run-tests.sh runs a shard again after its
first app launch stalled), run by CI's
String catalog job with the other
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


class Stalled(unittest.TestCase):
    def check(self, log, want):
        self.assertIs(
            stall.stalled(log, UI), want)

    def test_stall_alone(self):
        self.check(UNIT_OK + STALL, True)

    def test_stall_repeated_in_log(self):
        # xcodebuild prints a failure again
        # in its summary.
        self.check(STALL + STALL, True)

    def test_unit_failure_and_stall(self):
        self.check(UNIT_BAD + STALL, False)

    def test_stall_after_a_ui_pass(self):
        self.check(UI_OK + STALL, False)

    def test_failed_without_the_stall(self):
        crash = (
            "Test Case '-[SampleUITests."
            "ListTests testOpens]' failed "
            "(3.0 seconds).\n")
        self.check(UNIT_OK + crash, False)

    def test_nothing_failed(self):
        self.check(UNIT_OK + UI_OK, False)


if __name__ == "__main__":
    unittest.main()
