"""Cases for the one-Mac test order: runs
Build & Test's own test steps, as
app-ci.yml has them, with run-tests.sh
itself and a stand-in xcodebuild and
xcrun, which note each call and fail the
suites FAIL names. Shows that the unit
session runs first, that the UI sessions
run only after it passes, and that
coverage merges every session.
"""
import os
import pathlib
import subprocess
import tempfile
import unittest

import test_jobs

HERE = pathlib.Path(__file__).parent
SERIAL = test_jobs.JOBS["serial"]["steps"]
MATRIX = test_jobs.JOBS["test"]["steps"]

# Logs its arguments, makes the result
# bundle and fails when a suite in FAIL is
# one it was asked to run.
XCODEBUILD = r"""#!/usr/bin/env bash
echo "$*" >> "$CALLS/xcodebuild"
bundle=""
for arg in "$@"; do
  if [ "$bundle" = next ]; then
    bundle=$arg
  elif [ "$arg" = -resultBundlePath ]; then
    bundle=next
  fi
done
mkdir -p "$bundle"
for suite in $FAIL; do
  case " $* " in
    *" -skip-testing:$suite "*) ;;
    *" -only-testing:$suite "*)
      echo "/x/T.swift:9: error:" \
        "-[$suite.T testIt] : failed"
      echo "Test Case '-[$suite.T" \
        "testIt]' failed (0.1 seconds)."
      echo "** TEST EXECUTE FAILED **"
      exit 65 ;;
  esac
done
echo "Test Case '-[Sample.T testIt]'" \
  "passed (0.1 seconds)."
echo "** TEST EXECUTE SUCCEEDED **"
"""

# One iPhone 17 on one iOS; any other call
# (boot, shutdown, merge) is only noted.
XCRUN = r"""#!/usr/bin/env bash
echo "$*" >> "$CALLS/xcrun"
id=com.apple.CoreSimulator.SimRuntime.iOS-27
case "$*" in
  "simctl list runtimes"*)
    echo "{\"runtimes\": [{\"identifier\":
      \"$id\", \"version\": \"27.0\"}]}" ;;
  "simctl list devices"*)
    echo "{\"devices\": {\"$id\": [{\"name\":
      \"iPhone 17\", \"udid\": \"A1\"}]}}" ;;
esac
"""

STATUS = {"always", "cancelled", "failure"}
EVENT = "pull_request"


class Condition(test_jobs.Expression):
    """A step's `if`, with a job that has
    failed or not."""

    failed = False

    def call(self, name):
        if name in ("success", "failure"):
            while not self.take(")"):
                self.tokens.pop(0)
            return self.failed \
                == (name == "failure")
        return super().call(name)


def passes(step, context, failed):
    """Whether the step runs: as GitHub
    does, only in a job that hasn't failed
    unless its `if` asks about that."""
    source = step.get("if", "true").strip()
    if source.startswith("${{"):
        source = source[3:-2]
    asks = any(name + "(" in source
               for name in STATUS)
    if failed and not asks:
        return False
    condition = Condition(source, context)
    condition.failed = failed
    return test_jobs.truthy(
        condition.value())


class Run:
    """Build & Test from its first test
    step to the merge, in an empty app
    with the build's test plan in place."""

    def __init__(self, fail="", ui_tests="",
                 record=False):
        self.root = \
            tempfile.TemporaryDirectory()
        root = pathlib.Path(self.root.name)
        self.calls = root / "calls"
        self.work = root / "app"
        tools = root / "bin"
        ci = self.work / ".ci"
        products = self.work / "build" \
            / "test" / "Build" / "Products"
        for folder in (self.calls, tools,
                       products, ci):
            folder.mkdir(parents=True)
        plan = self.work / "project.yml"
        plan.write_text("name: Sample\n")
        (products / "a.xctestrun").touch()
        (ci / ".github").symlink_to(
            HERE.parent)
        for name, text in (
                ("xcodebuild", XCODEBUILD),
                ("xcrun", XCRUN)):
            (tools / name).write_text(text)
            (tools / name).chmod(0o755)
        self.summary = root / "summary"
        self.written = root / "output"
        path = os.environ["PATH"]
        self.env = dict(
            os.environ, FAIL=fail,
            CALLS=str(self.calls),
            UI_TESTS=ui_tests,
            RECORD_ALL=str(record).lower(),
            GITHUB_STEP_SUMMARY=str(
                self.summary),
            GITHUB_OUTPUT=str(self.written),
            PATH=f"{tools}:{path}")
        self.context = {
            "inputs": {"record": record,
                       "ui-tests": ui_tests},
            "env": {"MAIN_SHARD": "true",
                    "HAS_APP": "false"},
            "github": {"event_name": EVENT},
            "steps": {"boot": {
                "outcome": "success"}}}
        self.failed = False
        self.ran = []
        names = [step.get("name")
                 for step in SERIAL]
        first = names.index("Test (unit)")
        last = names.index(
            "Merge the shards' results")
        for step in SERIAL[first:last + 1]:
            self.step(step)
        self.rest = SERIAL[last + 1:]

    def step(self, step):
        outcome, outputs = "skipped", {}
        if passes(step, self.context,
                  self.failed):
            self.ran.append(step["name"])
            self.written.write_text("")
            done = subprocess.run(
                ["bash", "-e", "-c",
                 step["run"]],
                cwd=self.work, env=self.env,
                capture_output=True,
                text=True)
            lines = self.written \
                .read_text().split()
            outputs = dict(
                line.split("=", 1)
                for line in lines)
            outcome = "success"
            if done.returncode:
                outcome = "failure"
                self.failed |= not step.get(
                    "continue-on-error")
        if "id" in step:
            steps = self.context["steps"]
            steps[step["id"]] = {
                "outcome": outcome,
                "outputs": outputs}

    def sessions(self):
        """What each xcodebuild session was
        asked to test."""
        log = self.calls / "xcodebuild"
        choice = ("-only", "-skip")
        return [
            [arg for arg in line.split()
             if arg.startswith(choice)]
            for line
            in log.read_text().splitlines()]

    def merged(self):
        """The results coverage merged."""
        log = self.calls / "xcrun"
        return [
            arg for line
            in log.read_text().splitlines()
            if "xcresulttool merge" in line
            for arg in line.split()
            if arg.endswith(".xcresult")
            and arg != "merged.xcresult"]

    def later(self, name):
        """Whether a step after the merge
        would run."""
        step = next(
            step for step in self.rest
            if step.get("name") == name)
        return passes(step, self.context,
                      self.failed)

    def close(self):
        self.root.cleanup()


UNIT = ["-only-testing:SampleTests"]
CHECK = "SampleUITests/LocalizationTests"
REST = ["-only-testing:SampleUITests",
        f"-skip-testing:{CHECK}"]
SAVE = "Save snapshot images"


class Order(unittest.TestCase):
    def run_job(self, **options):
        run = Run(**options)
        self.addCleanup(run.close)
        return run

    def test_all_pass(self):
        run = self.run_job()
        self.assertEqual(run.ran, [
            "Test (unit)", "Test (rest)",
            "Test (localization)",
            "Shut down the simulator",
            "Merge the shards' results"])
        self.assertEqual(run.sessions(), [
            UNIT, REST,
            [f"-only-testing:{CHECK}"]])
        self.assertEqual(run.merged(), [
            "build/unit.xcresult",
            "build/rest.xcresult",
            "build/localization.xcresult"])
        self.assertFalse(run.failed)
        self.assertTrue(
            run.later("Coverage gate"))
        self.assertTrue(run.later(SAVE))

    def test_all_pass_with_ui_shard(self):
        run = self.run_job(ui_tests="A B")
        heavy = ["SampleUITests/A",
                 "SampleUITests/B"]
        self.assertEqual(run.sessions(), [
            UNIT,
            REST + [f"-skip-testing:{name}"
                    for name in heavy],
            [f"-only-testing:{name}"
             for name in heavy],
            [f"-only-testing:{CHECK}"]])
        self.assertEqual(run.merged(), [
            "build/unit.xcresult",
            "build/rest.xcresult",
            "build/ui.xcresult",
            "build/localization.xcresult"])

    def test_unit_failure_skips_ui(self):
        """The deliberate failure: a unit
        test fails, so no UI session
        starts and the images are saved."""
        run = self.run_job(
            fail="SampleTests", ui_tests="A")
        self.assertEqual(run.ran, [
            "Test (unit)",
            "Shut down the simulator"])
        self.assertEqual(
            run.sessions(), [UNIT])
        self.assertTrue(run.failed)
        tests = run.context["steps"]["tests"]
        self.assertEqual(tests, {
            "outcome": "failure",
            "outputs": {}})
        self.assertIn(
            "UI tests skipped",
            run.summary.read_text())
        self.assertEqual(run.merged(), [])
        self.assertFalse(
            run.later("Coverage gate"))
        self.assertTrue(run.later(SAVE))
        self.assertTrue(run.later(
            "Upload snapshot diffs"))

    def test_ui_failure_runs_siblings(self):
        """A failed UI session still lets
        the other UI sessions run."""
        run = self.run_job(
            fail="SampleUITests",
            ui_tests="A")
        self.assertEqual(run.ran, [
            "Test (unit)", "Test (rest)",
            "Test (ui)",
            "Test (localization)",
            "Shut down the simulator"])
        self.assertTrue(run.failed)
        self.assertEqual(run.merged(), [])

    def test_recording(self):
        """A recording draws the images in
        the unit session and has no UI
        tests."""
        run = self.run_job(record=True)
        self.assertEqual(run.ran, [
            "Test (unit)",
            "Shut down the simulator"])
        self.assertEqual(
            run.sessions(), [UNIT])
        self.assertFalse(run.failed)
        self.assertTrue(run.later(SAVE))


class Steps(unittest.TestCase):
    def sessions(self, steps):
        return [
            step for step in steps
            if "run-tests.sh test"
            in " ".join(
                step.get("run", "").split())
            .replace("\\ ", "")]

    def test_unit_is_first_and_named(self):
        """Saving the images reads the unit
        session's outcome."""
        first = self.sessions(SERIAL)[0]
        self.assertEqual(
            first["id"], "tests")
        self.assertIn(
            "test unit", first["run"])
        self.assertNotIn("if", first)

    def test_ui_sessions_need_output(self):
        steps = self.sessions(SERIAL)[1:]
        self.assertEqual(len(steps), 3)
        for step in steps:
            name = step["name"]
            with self.subTest(name):
                self.assertIn(
                    "steps.tests.outputs.ui"
                    " == 'true'", step["if"])

    def test_matrix_keeps_main(self):
        """With `parallel`, each shard has
        its own Mac: main still holds the
        unit tests."""
        step, = self.sessions(MATRIX)
        self.assertIn(
            "matrix.shard", step["run"])
        shards = test_jobs.JOBS["test"][
            "strategy"]["matrix"]["shard"]
        self.assertIn('"main"', shards)
        self.assertNotIn("unit", shards)


if __name__ == "__main__":
    unittest.main()
