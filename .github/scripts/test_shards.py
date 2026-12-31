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
import importlib.util
import os
import pathlib
import subprocess
import tempfile
import time
import unittest

import test_jobs

HERE = pathlib.Path(__file__).parent
util = importlib.util
spec = util.spec_from_file_location(
    "rest_tests", HERE / "rest-tests.py")
finder = util.module_from_spec(spec)
spec.loader.exec_module(finder)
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
# Once: the UI test runner doesn't start.
if [ ! -e "$CALLS/stalled" ]; then
  case " $* " in
    *" -only-testing:${STALL:-none} "*)
      touch "$CALLS/stalled"
      echo "Sample failed to initialize" \
        "for UI testing"
      echo "** TEST EXECUTE FAILED **"
      exit 65 ;;
  esac
fi
# In the session of suite CUT, one test
# passes and the next never ends, and the
# step's time limit ends the step's shell
# (LIMIT) but neither run-tests.sh nor
# this, which ends when interrupted.
case " $* " in
  *" -only-testing:${CUT:-none} "*)
    end() {
      echo "Test Case '$cut' failed" \
        "(9.0 seconds)."
      echo "  3  -[IDEScheme error:] noise"
      echo "** TEST EXECUTE INTERRUPTED **"
      echo end >> "$CALLS/cut"
      exit 75
    }
    trap end INT
    cut="-[SampleUITests.ListTests testCut]"
    done="${cut/testCut/testDone}"
    echo "Test Case '$done' started."
    echo "    t = 0.1s Tap done"
    echo "Test Case '$done' passed" \
      "(1.0 seconds)."
    echo "Test Case '$cut' started."
    echo "    t = 0.2s Tap Save"
    "$LIMIT"
    for _ in $(seq 100); do
      sleep 0.1
    done
    echo late >> "$CALLS/cut"
    exit 1 ;;
esac
# Once: in the session of suite HUNG, one
# test's launch stalls and the others pass
# (HUNG_LOG adds a line, HUNG_END cuts the
# session short). Run again on its own, it
# passes, or as HUNG_AGAIN says: `fails`,
# or `none` when no test ran.
hung="-[SampleUITests.ListTests testHung]"
case " $* " in
  *"-only-testing:SampleUITests/ListTests/"*)
    case "${HUNG_AGAIN:-}" in
      fails) echo "/x/L.swift:9: error:" \
          "$hung : failed"
        echo "Test Case '$hung' failed" \
          "(1.0 seconds)."
        exit 65 ;;
      none) ;;
      *) echo "Test Case '$hung' passed" \
          "(1.0 seconds)." ;;
    esac
    echo "** TEST EXECUTE SUCCEEDED **"
    exit 0 ;;
  *" -only-testing:${HUNG:-none} "*)
    if [ ! -e "$CALLS/hung" ]; then
      touch "$CALLS/hung"
      echo "Test Case '$hung' started."
      echo "/x/App.swift:9: error: $hung" \
        ": Application 'com.x.sample'" \
        "does not have a process ID"
      echo "Test Case '$hung' failed" \
        "(150.0 seconds)."
      other="-[SampleUITests.ListTests"
      other+=" testOther]"
      echo "Test Case '$other' started."
      echo "${HUNG_LOG:-}"
      if [ -z "${HUNG_END:-}" ]; then
        echo "Test Case '$other' passed" \
          "(1.0 seconds)."
        echo "Test Suite" \
          "'SampleUITests.xctest' failed"
      fi
      echo "** TEST EXECUTE FAILED **"
      exit 65
    fi ;;
esac
# A new screen: the unit tests draw the
# images NEW names, and fail for each,
# the path cut off as in a real log. The
# one LOST names isn't left on disk; one
# starting with / is drawn outside the
# snapshots.
# With MISMATCH, another image differs.
# EXTRA is another file that appears in
# the snapshots. Run again on their own,
# those tests pass if each image is there
# (and AGAIN isn't `fails`), and draw the
# missing ones and fail otherwise.
shots=SampleTests/__Snapshots__
case " $* " in
  *" -only-testing:SampleTests/"*)
    bad=${AGAIN:-}
    for name in $NEW; do
      if [ ! -e "$shots/${name#/}" ]; then
        echo png > "$shots/${name#/}"
        bad=fails
      fi
    done
    if [ -n "$bad" ]; then
      echo "/x/S.swift:9: error: failed"
      echo "** TEST EXECUTE FAILED **"
      exit 65
    fi
    echo "** TEST EXECUTE SUCCEEDED **"
    exit 0 ;;
esac
case " $* " in
  *" -only-testing:SampleTests "*)
    if [ -n "${NEW:-}" ]; then
      test="-[SampleTests.SnapshotTests"
      test+=" testEveryScreen]"
      for name in $NEW; do
        at=SampleTests/__Snapshots__
        mkdir -p "$at"
        case "$name" in
          /*) at=Sample ;;
        esac
        if [ "$name" != "${LOST:-}" ]; then
          echo png > "$at/${name#/}"
        fi
        echo "/x/S.swift:9: error: $test" \
          ": failed - No reference was" \
          "found on disk. Automatically" \
          "recorded snapshot: ..."
      done
      if [ -n "${EXTRA:-}" ]; then
        echo x > "$shots/$EXTRA"
      fi
      if [ -n "${MISMATCH:-}" ]; then
        echo "/x/S.swift:9: error: $test" \
          ": failed - Snapshot does not" \
          "match reference."
      fi
      echo "Test Case '$test' failed" \
        "(0.1 seconds)."
      echo "Test Suite" \
        "'SampleTests.xctest' failed at" \
        "2026-12-23 02:18:08."
      echo "** TEST EXECUTE FAILED **"
      exit 65
    fi ;;
esac
for suite in $FAIL; do
  case " $* " in
    *" -skip-testing:$suite "*) ;;
    *" -only-testing:$suite "*)
      echo "/x/T.swift:9: error:" \
        "-[$suite.T testIt] :" \
        "${WHY:-failed}"
      echo "Test Case '-[$suite.T" \
        "testIt]' failed (0.1 seconds)."
      echo "** TEST EXECUTE FAILED **"
      exit 65 ;;
  esac
done
case " $* " in
  *" -only-testing:${LATE:-none} "*)
    echo "App launch reported late:" \
      "after 150 s"
    echo "Jump to items waited for its" \
      "button: ready"
    echo "Jump to items failed;" \
      "launching it" ;;
esac
echo "Test Case '-[Sample.T testIt]'" \
  "passed (0.1 seconds)."
echo "** TEST EXECUTE SUCCEEDED **"
"""

# One iPhone 17 on one iOS; any other call
# (boot, shutdown, merge) is only noted.
# The simulator's services (SPAWN), in
# the shape a real run printed: `running`
# when the app is among them with a
# process, `idle` with none, `near` when
# only apps whose IDs start the same run,
# `fails` when the list breaks off.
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
  "simctl spawn"*)
    label="UIKitApplication:com.x.sample"
    end="[1][rb-legacy]"
    row() { printf '%s\t0\t%s\n' "$@"; }
    case "${SPAWN:-}" in
      fails) row 9 "$label$end"; exit 1 ;;
      running) row 9 "$label$end" ;;
      idle) row - "$label$end"
        row 0 "$label$end" ;;
      near) row 9 "${label}2$end"
        row 9 "$label.widget$end"
        row 9 "com.x.sample" ;;
    esac
    row 1 com.apple.springboard ;;
  "xcresulttool merge"*)
    [ -z "${NO_JOIN:-}" ] \
      || [ "${!#}" = merged.xcresult ] \
      || exit 1
    # The last is the one it makes.
    for arg in "${@:1:$#-1}"; do
      case "$arg" in
        build/*) [ -d "$arg" ] || exit 1 ;;
      esac
    done
    mkdir -p "${!#}" ;;
esac
"""

# The built app's bundle ID, unless it
# can't be read (NO_ID).
# The Mac's processes, busiest first: a
# long path, and a name with a space.
INDEXER = "/System/Library/Frameworks" \
    "/Metadata.framework/Support" \
    "/mdworker_shared"
HELPER = "/Applications/Xcode_27.1.app" \
    "/Contents/Some Helper"
# With EARLY, the time limit comes here, in
# the rest session, before its tests (with
# `again`, before its second try's).
PS = f"""#!/bin/sh
[ -z "$NO_PS" ] || exit 1
if [ -n "$EARLY" ] \\
  && grep -qx rest build/running \\
  && {{ [ "$EARLY" != again ] \\
    || [ -f build/stalls/rest.log ]; }}
then
  "$LIMIT"
  sleep 2
fi
echo ' %CPU ELAPSED COMM'
echo ' 15.7   11:05 /var/T/provjobd27'
echo '  6.4   00:21 {INDEXER}'
echo '  3.0 1-02:03:04 {HELPER}'
echo '  0.0   00:01 launchd'
"""
# What GitHub does at a step's time limit:
# ends the step's shell, run-tests.sh's
# parent, and nothing under it.
LIMIT = """#!/usr/bin/env bash
runner=$(sed -n 2p build/running)
read -ra stat < "/proc/$runner/stat"
kill -KILL "${stat[3]}"
"""
PLUTIL = """#!/bin/sh
[ -z "$NO_ID" ] || exit 1
echo com.x.sample
"""

PLAN = """name: Sample
targets:
  Sample:
    type: application
  SampleUITests:
    type: bundle.ui-testing
    sources:
      - SampleUITests
    dependencies:
      - target: Sample
"""
SOURCE = """import XCTest

final class Name: XCTestCase {
  func testIt() {
  }
}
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
                 record=False,
                 classes=("ItemsTests",),
                 stall="", new="",
                 mismatch="", event=EVENT,
                 app="true", lost="",
                 extra="", again="",
                 spawn="", no_id="",
                 no_ps="", late="", skip="",
                 **env):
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
        plan.write_text(PLAN)
        (products / "a.xctestrun").touch()
        built = products / "Debug-sim" \
            / "Sample.app"
        built.mkdir(parents=True)
        (built / "Info.plist").touch()
        # The UI tests' source: the check,
        # ui-tests' classes and the rest.
        source = self.work / "SampleUITests"
        source.mkdir()
        names = ["LocalizationTests",
                 *ui_tests.split(), *classes]
        for name in names:
            file = source / f"{name}.swift"
            file.write_text(SOURCE.replace(
                "Name", name))
        (ci / ".github").symlink_to(
            HERE.parent)
        for name, text in (
                ("xcodebuild", XCODEBUILD),
                ("xcrun", XCRUN),
                ("ps", PS),
                ("limit", LIMIT),
                ("plutil", PLUTIL)):
            (tools / name).write_text(text)
            (tools / name).chmod(0o755)
        self.summary = root / "summary"
        self.written = root / "output"
        path = os.environ["PATH"]
        self.env = dict(
            os.environ, FAIL=fail,
            STALL=stall, NEW=new,
            MISMATCH=mismatch,
            LOST=lost,
            EXTRA=extra, AGAIN=again,
            SPAWN=spawn, NO_ID=no_id,
            NO_PS=no_ps, LATE=late,
            SKIP_TESTS=skip,
            CALLS=str(self.calls),
            LIMIT=str(tools / "limit"),
            RECORD_ALL=str(record).lower(),
            GITHUB_STEP_SUMMARY=str(
                self.summary),
            GITHUB_OUTPUT=str(self.written),
            PATH=f"{tools}:{path}", **env)
        self.context = {
            "inputs": {"record": record,
                       "ui-tests": ui_tests},
            "env": {"MAIN_SHARD": "true",
                    "HAS_APP": app},
            "github": {"event_name": event},
            "job": {"status": "success"},
            "steps": {"boot": {
                "outcome": "success"}}}
        # The job's own UI_TESTS, if any.
        job = test_jobs.JOBS["serial"]["env"]
        named = test_jobs.evaluate(
            job.get("UI_TESTS", "''"),
            self.context)
        self.env["UI_TESTS"] = \
            test_jobs.text(named)
        self.failed = False
        self.ran = []
        # Each step's log, by its name.
        self.logs = {}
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
            # The step's own `env`.
            env = dict(self.env)
            extra = step.get("env", {})
            for name, value in extra.items():
                env[name] = test_jobs.text(
                    test_jobs.evaluate(
                        value, self.context))
            # To a file: what outlives the
            # step would hold a pipe open.
            log = self.calls / "log"
            with log.open("w") as out:
                done = subprocess.run(
                    ["bash", "-e", "-c",
                     step["run"]],
                    cwd=self.work, env=env,
                    stdout=out, stderr=
                    subprocess.DEVNULL)
            self.logs[step["name"]] = \
                log.read_text()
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

    def quits(self):
        """The apps ended at the shell."""
        log = self.calls / "xcrun"
        return [
            line for line
            in log.read_text().splitlines()
            if "terminate" in line]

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


# The tests that drew new images, run
# again against them.
AGAIN = ["-only-testing:SampleTests/"
         "SnapshotTests/testEveryScreen"]
UNIT = ["-only-testing:SampleTests"]
CHECK = "SampleUITests/LocalizationTests"
REST = ["-only-testing:SampleUITests",
        f"-skip-testing:{CHECK}"]
SAVE = "Save snapshot images"


class Order(unittest.TestCase):
    CUT = "What was cut short"

    def run_job(self, **options):
        run = Run(**options)
        self.addCleanup(run.close)
        return run

    def test_all_pass(self):
        run = self.run_job()
        self.assertEqual(run.ran, [
            "Test (unit)",
            "Test (localization)",
            "Test (rest)",
            "Shut down the simulator",
            "Merge the shards' results"])
        self.assertEqual(run.sessions(), [
            UNIT,
            [f"-only-testing:{CHECK}"],
            REST])
        self.assertEqual(run.merged(), [
            "build/unit.xcresult",
            "build/rest.xcresult",
            "build/localization.xcresult"])
        self.assertFalse(run.failed)
        self.assertTrue(
            run.later("Coverage gate"))
        self.assertTrue(run.later(SAVE))

    def test_ui_tests_run_in_rest(self):
        """`ui-tests` balances separate
        Macs. On one, its classes run in
        the rest session: no session of
        their own, none skipped."""
        run = self.run_job(ui_tests="A B")
        self.assertEqual(run.ran, [
            "Test (unit)",
            "Test (localization)",
            "Test (rest)",
            "Shut down the simulator",
            "Merge the shards' results"])
        self.assertEqual(run.sessions(), [
            UNIT,
            [f"-only-testing:{CHECK}"],
            REST])
        self.assertEqual(run.merged(), [
            "build/unit.xcresult",
            "build/rest.xcresult",
            "build/localization.xcresult"])
        self.assertFalse(run.failed)

    def test_only_ui_tests_classes(self):
        """An app with every UI test class
        in ui-tests: they are the rest
        session's tests."""
        run = self.run_job(
            ui_tests="FlowTests", classes=())
        self.assertEqual(run.ran, [
            "Test (unit)",
            "Test (localization)",
            "Test (rest)",
            "Shut down the simulator",
            "Merge the shards' results"])
        self.assertEqual(run.sessions(), [
            UNIT,
            [f"-only-testing:{CHECK}"],
            REST])

    def test_no_rest_tests(self):
        """An app whose only UI test class
        is the localization check: no
        empty session, and coverage merges
        the others."""
        run = self.run_job(classes=())
        self.assertEqual(run.ran, [
            "Test (unit)",
            "Test (localization)",
            "Shut down the simulator",
            "Merge the shards' results"])
        self.assertEqual(run.sessions(), [
            UNIT,
            [f"-only-testing:{CHECK}"]])
        self.assertEqual(run.merged(), [
            "build/unit.xcresult",
            "build/localization.xcresult"])
        self.assertFalse(run.failed)
        self.assertIn(
            "Tests (rest): none",
            run.summary.read_text())
        self.assertTrue(
            run.later("Coverage gate"))

    def test_only_the_check(self):
        """No UI test class but
        LocalizationTests."""
        run = self.run_job(classes=())
        self.assertEqual(run.sessions(), [
            UNIT,
            [f"-only-testing:{CHECK}"]])
        self.assertEqual(run.merged(), [
            "build/unit.xcresult",
            "build/localization.xcresult"])

    def test_rest_missing_fails_merge(self):
        """A rest session that has tests
        must leave its result: without
        it the merge fails, so coverage
        never passes on less."""
        run = self.run_job()
        tests = run.context["steps"]["tests"]
        self.assertEqual(
            tests["outputs"],
            {"ui": "true", "rest": "true",
             "recorded": "false"})
        self.assertFalse(run.failed)
        bundle = run.work / "build" \
            / "rest.xcresult"
        bundle.rmdir()
        merge = next(
            step for step in SERIAL
            if step.get("id") == "merge")
        run.step(merge)
        self.assertTrue(run.failed)
        self.assertFalse(
            run.later("Coverage gate"))

    def test_classes_left_out(self):
        """released-app.sh's, in the unit
        session alone."""
        run = self.run_job(skip="A B")
        self.assertEqual(run.sessions(), [
            [*UNIT,
             "-skip-testing:SampleTests/A",
             "-skip-testing:SampleTests/B"],
            [f"-only-testing:{CHECK}"],
            REST])

    def test_unit_failure_skips_ui(self):
        """The deliberate failure: a unit
        test fails, so no UI session
        starts and the images are saved."""
        run = self.run_job(
            fail="SampleTests", ui_tests="A")
        self.assertEqual(run.ran, [
            "Test (unit)",
            self.CUT,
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

    def test_new_images_pass(self):
        """A new screen: the unit session
        draws its images and nothing else
        fails, so every session and the
        gates run, and the images are left
        for the job that pushes them."""
        run = self.run_job(new="b.png c.png")
        self.assertEqual(run.ran, [
            "Test (unit)",
            "Test (localization)",
            "Test (rest)",
            "Shut down the simulator",
            "Merge the shards' results"])
        self.assertFalse(run.failed)
        tests = run.context["steps"]["tests"]
        self.assertEqual(tests, {
            "outcome": "success",
            "outputs": {
                "ui": "true", "rest": "true",
                "recorded": "true"}})
        self.assertIn(
            "New snapshot images: 2",
            run.summary.read_text())
        self.assertTrue(
            run.later("Coverage gate"))
        self.assertEqual(
            self.deferred(run), "true")
        shots = "SampleTests/__Snapshots__"
        listed = run.work / "build" \
            / "new-images.txt"
        self.assertEqual(
            listed.read_text(),
            f"{shots}/b.png\n"
            f"{shots}/c.png\n")

    def test_another_file_balances(self):
        """Two failures, one image lost
        and an unrelated new file in the
        snapshots: the count balances,
        but the test run again finds no
        image, so the failure stands."""
        run = self.run_job(
            new="b.png c.png", lost="c.png",
            extra="other.txt")
        self.assertEqual(
            run.sessions(), [UNIT, AGAIN])
        self.assertTrue(run.failed)
        self.assertEqual(
            self.deferred(run), "false")

    def test_new_images_then_differ(self):
        """Run again, the tests don't
        match the images they just drew
        (a screen that draws differently
        each time)."""
        run = self.run_job(
            new="b.png", again="fails")
        self.assertEqual(
            run.sessions(), [UNIT, AGAIN])
        self.assertTrue(run.failed)

    def test_new_image_not_there(self):
        """Two failures but one image
        left in the snapshots (the other
        removed, drawn elsewhere, or the
        same file twice): no image for
        each failure, so they stand."""
        for options in (
                dict(new="b.png c.png",
                     lost="c.png"),
                dict(new="b.png /c.png"),
                dict(new="b.png b.png")):
            run = self.run_job(**options)
            self.assertEqual(
                run.sessions(), [UNIT])
            self.assertTrue(run.failed)
            self.assertEqual(
                self.deferred(run), "false")

    def deferred(self, run):
        """DEFER, as the save step's `env`
        gives it to save-snapshots.sh."""
        save = next(
            step for step in run.rest
            if step.get("name") == SAVE)
        self.assertTrue(run.later(SAVE))
        run.context["job"]["status"] = (
            "failure" if run.failed
            else "success")
        return test_jobs.text(
            test_jobs.evaluate(
                save["env"]["DEFER"],
                run.context))

    def test_new_image_and_mismatch(self):
        """Another image differs: the
        failure stands, and the images are
        pushed at once, as before."""
        run = self.run_job(
            new="b.png", mismatch="1")
        self.assertEqual(
            run.sessions(), [UNIT])
        self.assertTrue(run.failed)
        self.assertEqual(
            self.deferred(run), "false")

    def test_new_images_outside_a_pr(self):
        """Nothing saves them there (main,
        a manual run): the run fails."""
        for event in ("push",
                      "workflow_dispatch"):
            run = self.run_job(
                new="b.png", event=event)
            self.assertEqual(
                run.sessions(), [UNIT])
            self.assertTrue(run.failed)

    def test_new_images_without_app(self):
        """CI's own push starts a manual
        run that tests everything: failing
        fast costs less."""
        run = self.run_job(
            new="b.png", app="false")
        self.assertEqual(
            run.sessions(), [UNIT])
        self.assertTrue(run.failed)

    def test_new_images_then_ui_fails(self):
        """The job failed after all: no
        deferral, the images are pushed
        from this job and the next run
        tests everything."""
        run = self.run_job(
            new="b.png",
            fail="SampleUITests")
        self.assertTrue(run.failed)
        self.assertEqual(
            self.deferred(run), "false")

    def test_no_new_images_no_deferral(self):
        run = self.run_job()
        self.assertEqual(
            self.deferred(run), "false")

    def test_ui_failure_runs_siblings(self):
        """A failed UI session still lets
        the other UI sessions run."""
        run = self.run_job(
            fail="SampleUITests",
            ui_tests="A")
        self.assertEqual(run.ran, [
            "Test (unit)",
            "Test (localization)",
            "Test (rest)",
            self.CUT,
            "Shut down the simulator"])
        self.assertTrue(run.failed)
        self.assertEqual(run.merged(), [])

    def test_failed_check_runs_rest(self):
        """The other direction, now that
        the localization check is first:
        when it fails, the rest session
        still runs, and the job fails."""
        run = self.run_job(fail=CHECK)
        self.assertEqual(run.ran, [
            "Test (unit)",
            "Test (localization)",
            "Test (rest)",
            self.CUT,
            "Shut down the simulator"])
        self.assertEqual(run.sessions(), [
            UNIT,
            [f"-only-testing:{CHECK}"],
            REST])
        self.assertTrue(run.failed)
        self.assertEqual(run.merged(), [])
        self.assertFalse(
            run.later("Coverage gate"))

    def test_stalled_try_is_kept(self):
        """A shard run once more leaves
        its first try's log and results
        for the artifact, and its second
        try's for coverage."""
        job = self.run_job(stall=CHECK)
        self.assertFalse(job.failed)
        self.assertEqual(
            len(job.sessions()), 4)
        build = job.work / "build"
        kept = build / "stalls"
        log = kept / "localization.log"
        self.assertIn(
            "failed to initialize",
            log.read_text())
        self.assertEqual(
            sorted(path.name for path
                   in kept.iterdir()),
            ["localization.before.txt",
             "localization.log",
             "localization.xcresult"])
        # What the simulator held before
        # the try that stalled.
        before = kept / \
            "localization.before.txt"
        self.assertIn(
            "App com.x.sample running: no",
            before.read_text())
        self.assertIn(
            "com.apple.springboard",
            before.read_text())
        self.assertIn(
            "build/localization.xcresult",
            job.merged())
        self.assertIn(
            "UI test runner restarted",
            job.summary.read_text())
        # The app the first try may have
        # left running is ended.
        self.assertEqual(job.quits(), [
            "simctl terminate A1"
            " com.x.sample"])

    HUNG = "SampleUITests"
    ONE = ["-only-testing:SampleUITests"
           "/ListTests/testHung"]

    def join(self, job):
        """The merges but coverage's."""
        calls = job.calls / "xcrun"
        return [
            line for line
            in calls.read_text().splitlines()
            if "xcresulttool merge" in line
            and "merged.xcresult"
            not in line]

    def test_only_the_stalled_again(self):
        """The rest session's other tests
        passed: only the stalled one runs
        again, and both tries' results
        count."""
        job = self.run_job(
            HUNG=self.HUNG,
            HUNG_LOG="App launch reported"
            " late: after 99 s")
        self.assertFalse(job.failed)
        self.assertEqual(
            job.sessions()[2:],
            [REST, self.ONE])
        self.assertEqual(self.join(job), [
            "xcresulttool merge"
            " build/stalls/rest.xcresult"
            " build/second.xcresult"
            " --output-path"
            " build/test.xcresult"])
        self.assertIn(
            "build/rest.xcresult",
            job.merged())
        log = job.logs["Test (rest)"]
        self.assertIn("running only"
                      " SampleUITests/"
                      "ListTests/testHung"
                      " once more", log)
        # The first try's tests and late
        # launches are still told.
        self.assertIn(
            "testOther]' passed", log)
        self.assertIn(
            "late (rest): 1",
            job.summary.read_text())
        self.assertNotIn("rest-failed", str(
            list((job.work / "build"
                  / "stalls").iterdir())))

    def test_stalled_again_fails(self):
        job = self.run_job(
            HUNG=self.HUNG,
            HUNG_AGAIN="fails")
        self.assertTrue(job.failed)
        self.assertEqual(
            job.sessions()[2:],
            [REST, self.ONE])
        self.assertEqual(self.join(job), [])

    def test_whole_session_again(self):
        """When the stalled test didn't
        run on its own, the results can't
        be joined, or the first try's
        other tests didn't all end."""
        for env, sessions in (
                ({"HUNG_AGAIN": "none"},
                 [REST, self.ONE, REST]),
                ({"NO_JOIN": "1"},
                 [REST, self.ONE, REST]),
                ({"HUNG_END": "1"},
                 [REST, REST])):
            with self.subTest(env):
                job = self.run_job(
                    HUNG=self.HUNG, **env)
                self.assertFalse(job.failed)
                self.assertEqual(
                    job.sessions()[2:],
                    sessions)
                self.assertIn(
                    "build/rest.xcresult",
                    job.merged())

    def test_no_answer_is_kept(self):
        """A session that failed as the
        app stopped answering, or missed
        a jump, keeps its results and
        runs once. Others keep none."""
        for why, kept in (
                ("Failed to get matching"
                 " snapshots: Timed out"
                 " while evaluating UI"
                 " query.", True),
                ("failed - [items] Jump"
                 " failed", True),
                ("XCTAssertTrue failed - No"
                 " jump to items", True),
                ("XCTAssertTrue failed",
                 False)):
            with self.subTest(why):
                job = self.run_job(
                    fail=self.HUNG, WHY=why)
                self.assertTrue(job.failed)
                self.assertEqual(
                    len(job.sessions()), 3)
                saved = job.work / "build" \
                    / "stalls"
                self.assertEqual(
                    [(saved / name).exists()
                     for name in (
                         "rest-failed.log",
                         "rest-failed"
                         ".xcresult")],
                    [kept, kept])

    def test_late_launch_is_said(self):
        """A launch reported late fails
        nothing and runs once, with a
        warning and a summary line."""
        job = self.run_job(late=CHECK)
        self.assertFalse(job.failed)
        self.assertEqual(
            len(job.sessions()), 3)
        said = "App launch reported late"
        log = job.logs[
            "Test (localization)"]
        self.assertIn(
            f"{said}: after 150 s", log)
        # So are jumps that waited, or gave
        # way to a launch.
        self.assertIn(
            "Jump to items waited", log)
        self.assertIn(
            "Jump to items failed", log)
        self.assertIn(
            "::warning::1 app", log)
        self.assertIn(
            f"{said} (localization): 1",
            job.summary.read_text())
        self.assertNotIn(
            said, job.logs["Test (rest)"])
        self.assertNotIn(
            said, self.run_job()
            .summary.read_text())

    def before(self, job):
        return (job.work / "build"
                / "before.txt").read_text()

    def test_app_still_running_is_seen(self):
        """The leading suspect for a
        stalled launch: the app left
        running by the session before."""
        job = self.run_job(spawn="running")
        self.assertFalse(job.failed)
        self.assertIn(
            "App com.x.sample running: yes",
            self.before(job))
        job = self.run_job()
        self.assertIn(
            "App com.x.sample running: no",
            self.before(job))

    def test_unread_simulator_passes(self):
        """Looking never fails a run, and
        a list that broke off settles
        nothing, though it names the
        app."""
        job = self.run_job(spawn="fails")
        self.assertFalse(job.failed)
        self.assertEqual(
            len(job.sessions()), 3)
        self.assertIn(
            "running: unknown",
            self.before(job))

    def test_no_id_is_unknown(self):
        """Without the app's ID, a list
        can't say the app isn't there."""
        job = self.run_job(
            spawn="running", no_id="1")
        self.assertFalse(job.failed)
        self.assertIn(
            "running: unknown",
            self.before(job))

    def test_only_a_process_is_running(self):
        """The app's label with no
        process, and other apps whose IDs
        start the same, aren't the app
        running."""
        for spawn in ("idle", "near"):
            job = self.run_job(spawn=spawn)
            self.assertIn(
                "App com.x.sample"
                " running: no",
                self.before(job), spawn)

    def test_busiest_are_logged(self):
        """Every session, stalled or not,
        logs the Mac's busiest processes,
        folded and by name, so a stall's
        have others to compare with."""
        job = self.run_job()
        self.assertFalse(job.failed)
        for step, shard in (
                ("Test (unit)", "unit"),
                ("Test (localization)",
                 "localization"),
                ("Test (rest)", "rest")):
            log = job.logs[step]
            head = "::group::The Mac's" \
                " busiest processes before" \
                f" the {shard} session\n"
            self.assertIn(head, log)
            folded = log.split(head)[1] \
                .split("::endgroup::")[0]
            self.assertEqual(
                folded.splitlines(), [
                    " %CPU ELAPSED COMM",
                    " 15.7      11:05"
                    " provjobd27",
                    "  6.4      00:21"
                    " mdworker_shared",
                    "  3.0 1-02:03:04"
                    " Some Helper",
                    "  0.0      00:01"
                    " launchd"])
        # The file keeps the whole paths.
        self.assertIn(
            "Support/mdworker_shared",
            self.before(job))

    def test_unread_processes_pass(self):
        """Looking never fails a run."""
        job = self.run_job(no_ps="1")
        self.assertFalse(job.failed)
        self.assertEqual(
            len(job.sessions()), 3)
        self.assertIn(
            "::group::The Mac's busiest",
            job.logs["Test (unit)"])
        self.assertIn(
            "App com.x.sample running: no",
            self.before(job))

    def cut(self, job, shard):
        """What was kept of a session its
        step's time limit cut short, whose
        xcodebuild was ended."""
        self.assertTrue(job.failed)
        self.assertEqual(
            (job.calls / "cut")
            .read_text(), "end\n")
        build = job.work / "build"
        self.assertEqual(
            [path.name for path
             in build.iterdir()
             if path.name in (
                 "running",
                 "xcodebuild.pid")], [])
        kept = build / "stalls"
        self.assertEqual(
            sorted(path.name for path
                   in kept.iterdir()),
            [f"{shard}-cut.before.txt",
             f"{shard}-cut.log",
             f"{shard}-cut.xcresult"])
        self.assertIn(
            f"Cut short ({shard}):"
            " -[SampleUITests.ListTests"
            " testCut] was running;"
            " 1 passed, 0 failed",
            job.summary.read_text())

    def told(self, log):
        """The running test's steps, and
        the results before it."""
        self.assertIn("testDone]' passed",
                      log)
        self.assertIn("::error::The", log)
        steps = log.split(
            "::group::What ")[1]
        self.assertIn("Tap Save", steps)
        self.assertNotIn("noise", log)
        self.assertNotIn("Tap done", steps)

    def test_time_limit_is_told(self):
        """The last session: by the step
        after it."""
        job = self.run_job(CUT=self.HUNG)
        self.cut(job, "rest")
        self.told(job.logs[self.CUT])

    def test_next_session_tells(self):
        """An earlier one: before the next
        begins, on a simulator it has to
        itself."""
        job = self.run_job(CUT=CHECK)
        self.cut(job, "localization")
        self.told(job.logs["Test (rest)"])
        self.assertEqual(
            job.logs[self.CUT], "")
        self.assertEqual(
            job.sessions()[2:], [REST])
        self.assertIn(
            "** TEST EXECUTE SUCCEEDED **",
            job.logs["Test (rest)"])
        self.assertEqual(job.quits(), [
            "simctl terminate A1"
            " com.x.sample"])

    def test_cut_checking_new_images(self):
        """The limit comes as the tests
        that drew new images run again:
        told with that run's log, and the
        first try's apart."""
        job = self.run_job(
            new="a.png", CUT=AGAIN[0]
            .removeprefix("-only-testing:"))
        self.assertTrue(job.failed)
        self.assertEqual(
            job.sessions(), [UNIT, AGAIN])
        log = job.logs[self.CUT]
        self.told(log)
        first, cut = log.split(
            "::endgroup::", 1)
        said = "No reference was found"
        self.assertIn(said, first)
        self.assertNotIn(said, cut)
        kept = job.work / "build" / "stalls"
        self.assertEqual(
            sorted(path.name for path
                   in kept.iterdir()),
            ["unit-cut.before.txt",
             "unit-cut.first.log",
             "unit-cut.log",
             "unit-cut.xcresult"])
        self.assertIn(
            "testCut",
            (kept / "unit-cut.log")
            .read_text())

    def test_cut_starting_a_second_try(self):
        """The limit comes after a stall,
        before the second try's tests: the
        first isn't told as the one cut."""
        job = self.run_job(
            stall="SampleUITests",
            EARLY="again")
        self.assertTrue(job.failed)
        time.sleep(2)
        self.assertEqual(
            job.sessions()[2:], [REST])
        first, cut = job.logs[self.CUT] \
            .split("::endgroup::", 1)
        self.assertIn(
            "failed to initialize", first)
        self.assertIn(
            "before they began", cut)

    def test_cut_before_its_tests(self):
        """The limit comes as the last
        session is starting: it isn't told
        with the log of the one before,
        and its tests never start."""
        job = self.run_job(EARLY="1")
        self.assertTrue(job.failed)
        time.sleep(2)
        self.assertEqual(
            job.sessions(),
            [UNIT, ["-only-testing:"
                    + CHECK]])
        self.assertIn(
            "before they began",
            job.logs[self.CUT])
        self.assertNotIn(
            "passed", job.logs[self.CUT])

    def test_unit_cut_short(self):
        job = self.run_job(
            CUT="SampleTests")
        self.cut(job, "unit")
        self.assertEqual(
            job.sessions(), [UNIT])
        self.told(job.logs[self.CUT])

    def test_cut_before_any_test(self):
        """No log yet, or one with no test
        in it."""
        script = HERE / "cut-short.sh"
        for text, said in (
                (None, "before they began"),
                ("Testing started\n",
                 "with no test running")):
            with self.subTest(text):
                root = \
                    tempfile.TemporaryDirectory()
                self.addCleanup(root.cleanup)
                build = pathlib.Path(
                    root.name) / "build"
                build.mkdir()
                (build / "running") \
                    .write_text("rest\n\ntest\n")
                if text:
                    (build / "test.log") \
                        .write_text(text)
                done = subprocess.run(
                    [script], cwd=root.name,
                    capture_output=True,
                    text=True, check=True)
                self.assertIn(
                    said, done.stdout)

    def test_ended_is_not_cut(self):
        """A session that ran to its end,
        passed or failed, says nothing."""
        for fail in ("", CHECK):
            with self.subTest(fail):
                job = self.run_job(fail=fail)
                self.assertEqual(
                    job.logs.get(
                        self.CUT, ""), "")

    def test_no_stall_keeps_nothing(self):
        job = self.run_job(fail=CHECK)
        self.assertTrue(job.failed)
        self.assertFalse(
            (job.work / "build" / "stalls")
            .exists())
        self.assertEqual(job.quits(), [])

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
        self.assertEqual(
            [step["name"] for step in steps],
            ["Test (localization)",
             "Test (rest)"])
        self.assertIn(
            "steps.tests.outputs.rest",
            steps[1]["if"])
        # A failed localization check
        # still lets the rest run.
        self.assertIn(
            "!cancelled()", steps[1]["if"])
        for step in steps:
            name = step["name"]
            with self.subTest(name):
                self.assertIn(
                    "steps.tests.outputs.ui"
                    " == 'true'", step["if"])

    def test_screens_after_saved_images(
            self):
        """Drawing a translation writes
        over the English images, so in
        both modes it comes after they
        are saved, in the shard that has
        them, and never in a recording."""
        for steps in (SERIAL, MATRIX):
            names = [step.get("name")
                     for step in steps]
            at = names.index(
                "Translated screens")
            saved = names.index(
                "Save snapshot images")
            self.assertGreater(at, saved)
            self.assertEqual(
                names[at + 1],
                "Upload translated screens")
            when = steps[at]["if"]
            for part in (
                    "success()",
                    "env.MAIN_SHARD",
                    "!inputs.record"):
                self.assertIn(part, when)

    def test_stalls_are_uploaded(self):
        """In both modes, whatever the
        job's result, under a name of
        the attempt's own: a re-run with
        no stall uploads nothing, so it
        can't replace an older one."""
        attempt = "${{github.run_attempt}}"
        for steps, name in (
                (SERIAL, "stalls-"),
                (MATRIX, "stalls-"
                 "${{matrix.shard}}-")):
            name += attempt
            step = next(
                step for step in steps
                if step.get("name")
                == "Upload stalled tries")
            self.assertEqual(
                step["if"], "always()")
            self.assertEqual(
                "".join(step["with"]["name"]
                        .split()), name)
            self.assertNotIn(
                "overwrite", step["with"])
            self.assertEqual(
                step["with"]["path"],
                "build/stalls")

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


class Key(unittest.TestCase):
    """The build cache's key: the same
    after a version bump, so a feature
    PR's merge still feeds the next PR."""

    def prefix(self, plan, package="a"):
        step = next(
            step for step in SERIAL
            if step.get("name")
            == "Cache key")
        with tempfile.TemporaryDirectory() \
                as root:
            root = pathlib.Path(root)
            (root / "project.yml") \
                .write_text(plan)
            (root / "Packages").mkdir()
            (root / "Packages" / "P.swift") \
                .write_text(package)
            tool = root / "bin"
            tool.mkdir()
            tool = tool / "xcodebuild"
            tool.write_text(
                "#!/bin/sh\n"
                "echo Xcode 27.0\n")
            tool.chmod(0o755)
            path = os.environ["PATH"]
            (root / ".ci").mkdir()
            (root / ".ci" / ".github") \
                .symlink_to(HERE.parent)
            env = dict(
                os.environ,
                GITHUB_OUTPUT=str(
                    root / "output"),
                PATH=f"{tool.parent}:{path}")
            subprocess.run(
                ["bash", "-e", "-c",
                 step["run"]],
                cwd=root, env=env,
                check=True)
            return (root / "output") \
                .read_text().strip()

    def test_version_is_left_out(self):
        plan = "settings:\n  base:\n" \
            "    MARKETING_VERSION:" \
            ' "0.1.0"\n' \
            "    CURRENT_PROJECT_VERSION:" \
            ' "1"\n    SWIFT_VERSION: 6\n'
        key = self.prefix(plan)
        self.assertRegex(
            key, r"^prefix=build-Xcode-27\.0"
            r"-[0-9a-f]{12}$")
        self.assertEqual(key, self.prefix(
            plan.replace("0.1.0", "0.2.0")
            .replace('"1"', '"7"')))
        self.assertNotEqual(
            key, self.prefix(plan.replace(
                "SWIFT_VERSION: 6",
                "SWIFT_VERSION: 5")))
        self.assertNotEqual(
            key, self.prefix(plan, "b"))


class Rest(unittest.TestCase):
    """rest-tests.py: which classes the
    rest session would run. An empty
    answer skips the session, so every
    doubt must leave a name."""

    def left(self, files, *heavy,
             plan=PLAN):
        with tempfile.TemporaryDirectory() \
                as root:
            root = pathlib.Path(root)
            (root / "project.yml") \
                .write_text(plan)
            for name, text in files.items():
                path = root / name
                path.parent.mkdir(
                    parents=True,
                    exist_ok=True)
                path.write_text(text)
            return finder.rest(
                "Sample", heavy, root)

    def files(self, *names):
        return {
            f"SampleUITests/{name}.swift":
            SOURCE.replace("Name", name)
            for name in names}

    def one(self, text, name="A.swift"):
        return {f"SampleUITests/{name}":
                text}

    def test_classes_left(self):
        """As the template's UI tests are
        laid out (apps run these cases
        without the template's app)."""
        files = self.files(
            "ItemsTests", "SettingsTests",
            "LocalizationTests")
        self.assertEqual(self.left(
            files, "SettingsTests"),
            ["ItemsTests"])
        self.assertEqual(self.left(
            files, "SettingsTests",
            "ItemsTests"), [])

    def test_helpers_are_not_tests(self):
        files = self.one("""
// Not a class: helpers for the tests.
extension XCUIApplication {
  func testID(_ name: String) -> String {
    name
  }
  func start() {}
  class func make() {}
}
struct Robot {}
actor Line {}
""")
        self.assertEqual(
            self.left(files), [])

    def test_every_class_counts(self):
        """Whatever its parents: no guess
        at which may be a test case."""
        for text in ("final class Box {}",
                     "class Box: Codable {}",
                     "class Box<T>: Base {}",
                     "class `Box`: Case {}",
                     "struct A { class Box"
                     ": XCTestCase {} }"):
            files = self.one(text)
            with self.subTest(text):
                self.assertEqual(self.left(
                    files), ["Box"])
                self.assertEqual(self.left(
                    files, "Box"), [])

    def test_test_on_several_lines(self):
        """From review: a test whose
        parentheses span lines, in a
        direct XCTestCase subclass."""
        files = self.files(
            "FlowTests", "LocalizationTests")
        files.update(self.one("""
final class RestTests: XCTestCase {
  func testRegression(
  ) { XCTFail() }
}
""", "RestTests.swift"))
        self.assertEqual(
            self.left(files, "FlowTests"),
            ["RestTests"])

    def test_unusual_test_syntax(self):
        """From review: no method syntax
        is read, so none can hide a
        test."""
        cases = [
            "func /* explanation */"
            " testRegression() {}",
            "func testA /* why */ () {}",
            "func\n  testA() {}",
            "func `testA`() {}",
            "func testA<T>() {}",
            "@MainActor func testA()\n"
            "  async throws {}",
            "func testA(",
            "",
        ]
        for case in cases:
            text = "final class RestTests:" \
                f" XCTestCase {{\n{case}\n}}"
            files = self.files(
                "FlowTests",
                "LocalizationTests")
            files.update(self.one(text))
            with self.subTest(case):
                self.assertEqual(self.left(
                    files, "FlowTests"),
                    ["RestTests"])

    def test_unusual_type_syntax(self):
        heads = {
            "public final class RestTests"
            "\n  : XCTestCase": "RestTests",
            "@MainActor\nclass RestTests:"
            " XCTestCase": "RestTests",
            "class\n  RestTests: Base":
                "RestTests",
            "class /* why */ RestTests"
            ": XCTestCase": "?",
            "class // why\n  RestTests"
            ": XCTestCase": "RestTests",
        }
        for head, name in heads.items():
            text = f"{head} {{\n" \
                "  func testA() {}\n}"
            with self.subTest(head):
                self.assertEqual(
                    self.left(self.one(text)),
                    [name])

    def test_comments(self):
        """A comment is dropped only when
        it surely is one; otherwise its
        words count."""
        gone = "// One class each.\n" \
            "struct A {}"
        self.assertEqual(
            self.left(self.one(gone)), [])
        kept = {
            "/* The class here. */": "here",
            'let a = "// class One"': "One",
            'let a = """\n// class Two\n"""':
                "Two",
            'let a = "x" // class Three':
                "Three",
            "// a class.": None,
        }
        for text, name in kept.items():
            if name is None:
                text += "\n/* */"
            with self.subTest(text):
                self.assertEqual(
                    self.left(self.one(text)),
                    [name or "?"])

    def test_tests_in_an_extension(self):
        """An extension's tests belong to
        its class, counted where it is
        declared."""
        files = self.files("FlowTests")
        files.update(self.one("""
extension FlowTests {
  @MainActor func testMore() throws {
  }
}
""", "More.swift"))
        self.assertEqual(
            self.left(files), ["FlowTests"])
        self.assertEqual(
            self.left(files, "FlowTests"),
            [])

    def test_subclass_may_inherit(self):
        """Naming the base in ui-tests
        leaves its subclass in rest."""
        files = self.one("""
class Base: XCTestCase {
  func testShared() {}
}
""")
        files.update(self.one(
            "final class Sub: Base {\n}",
            "Sub.swift"))
        self.assertEqual(
            self.left(files, "Base"),
            ["Sub"])

    def test_unreadable_counts(self):
        cases = {
            "Suite.swift":
                "@Test func a() {}",
            "Full.swift":
                "@Testing.Test func a() {}",
            "Import.swift": "import Testing",
            "Old.m": "@implementation A",
        }
        for name, text in cases.items():
            with self.subTest(name):
                self.assertEqual(self.left(
                    self.one(text, name)),
                    ["?"])

    def test_misspelled_ui_test(self):
        """A name in ui-tests that matches
        no class leaves the class in
        rest."""
        files = self.files(
            "ItemsTests", "SettingsTests")
        self.assertEqual(self.left(
            files, "SettingTests",
            "ItemsTests"), ["SettingsTests"])

    def test_sources_elsewhere(self):
        """A file or folder the target
        lists outside its own folder, and
        a local package's Sources."""
        plan = PLAN.replace(
            "      - SampleUITests\n",
            "      - SampleUITests\n"
            "      # The screens.\n"
            "      - path:\n"
            "          Sample/Screen.swift\n"
            "      - Shared\n").replace(
            "      - target: Sample\n",
            "      - target: Sample\n"
            "      - package: Screens\n"
            "        product: ScreenTests\n"
        ) + "packages:\n  Screens:\n" \
            "    path: .ci/Screens\n"
        files = self.files(
            "LocalizationTests")
        files["Sample/Screen.swift"] = \
            "enum ScreenID {}"
        files["Shared/Helper.swift"] = \
            "struct Helper {}"
        package = ".ci/Screens/Sources"
        package += "/A.swift"
        files[package] = "struct Check {}"
        self.assertEqual(
            self.left(files, plan=plan), [])
        for path in ("Shared/More.swift",
                     ".ci/Screens/Sources"
                     "/B/More.swift"):
            more = dict(files)
            more[path] = SOURCE.replace(
                "Name", "MoreTests")
            with self.subTest(path):
                self.assertEqual(self.left(
                    more, plan=plan),
                    ["MoreTests"])
        # A listed source that isn't there.
        del files[package]
        self.assertEqual(
            self.left(files, plan=plan),
            ["?"])

    def test_unread_project(self):
        """Anything in project.yml this
        doesn't read is a doubt."""
        files = self.files(
            "LocalizationTests")
        source = "      - SampleUITests\n"
        needs = "      - target: Sample\n"
        plans = {
            "options": PLAN.replace(
                source, "      - path:"
                " SampleUITests\n"
                "        excludes: [A]\n"),
            "flow list": PLAN.replace(
                "    sources:\n" + source,
                "    sources: [SampleUITests"
                "]\n"),
            "no sources": PLAN.replace(
                "    sources:\n" + source,
                ""),
            "framework": PLAN.replace(
                needs, needs
                + "      - framework: A\n"),
            "remote package": PLAN.replace(
                needs, needs
                + "      - package: Far\n"
            ) + "packages:\n  Far:\n"
                "    url: https://x/far\n",
            "no target": "name: Sample\n",
        }
        for name, plan in plans.items():
            with self.subTest(name):
                self.assertEqual(self.left(
                    files, plan=plan), ["?"])
        self.assertEqual(
            self.left(files), [])
        self.assertEqual(finder.rest(
            "Sample", [], "/nowhere"), ["?"])

if __name__ == "__main__":
    unittest.main()
