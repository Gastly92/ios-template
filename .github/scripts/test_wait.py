"""Cases for wait-recording.sh: a push
while the record-snapshots label is on
cancels its own iOS run (`wait`), and the
recording's end runs it again (`resume`).
Runs the script with a stand-in gh that
notes its calls and answers as its
environment says.
"""
import os
import pathlib
import subprocess
import tempfile
import unittest

HERE = pathlib.Path(__file__).parent
SCRIPT = HERE / "wait-recording.sh"
HEAD = "abc1234def"
# The PR's head is HEAD. The head's newest
# iOS run: the next line of the file RUNS
# each time (the last one from then on),
# as "id status conclusion". STEP: what
# its Detect changes says of the step
# that waits. FAILS: a call that fails
# (cancel, rerun, runs, jobs).
GH = """#!/bin/sh
echo "$*" >> "$CALLS"
fails() {
  if [ "$FAILS" = "$1" ]; then exit 1; fi
}
case "$*" in
  *"/pulls/7"*) echo "$HEAD" ;;
  *"/ios-build.yml/runs"*)
    fails runs
    count=$(grep -c ios-build "$CALLS")
    total=$(grep -c "" "$RUNS")
    if [ "$total" = 0 ]; then exit 0; fi
    if [ "$count" -gt "$total" ]; then
      count=$total
    fi
    sed -n "${count}p" "$RUNS" ;;
  *"/runs/9/jobs"*)
    fails jobs
    echo "$STEP" ;;
  *"/runs/9/rerun"*) fails rerun ;;
  *"/runs/5/cancel"*) fails cancel ;;
esac
"""
CANCELLED = "9 completed cancelled"


def run(mode, runs=(CANCELLED,),
        step="cancelled", fails=""):
    """The script's result, its summary
    and gh's calls."""
    with tempfile.TemporaryDirectory() as d:
        root = pathlib.Path(d)
        tools = root / "bin"
        tools.mkdir()
        (tools / "gh").write_text(GH)
        (tools / "gh").chmod(0o755)
        calls = root / "calls"
        calls.touch()
        listed = root / "runs"
        listed.write_text("".join(
            f"{line}\n" for line in runs))
        summary = root / "summary"
        summary.touch()
        path = os.environ["PATH"]
        done = subprocess.run(
            [str(SCRIPT), mode], cwd=root,
            env=dict(
                os.environ,
                PATH=f"{tools}:{path}",
                CALLS=str(calls),
                RUNS=str(listed),
                STEP=step, FAILS=fails,
                HEAD=HEAD, PR="7",
                PAUSE="0", GH_TOKEN="t",
                GITHUB_REPOSITORY="o/app",
                GITHUB_SERVER_URL="https://x",
                GITHUB_RUN_ID="5",
                GITHUB_STEP_SUMMARY=str(
                    summary)),
            capture_output=True, text=True)
        return (done, summary.read_text(),
                calls.read_text())


RERUN = "-X POST repos/o/app/actions" \
    "/runs/9/rerun"
CANCEL = "-X POST repos/o/app/actions" \
    "/runs/5/cancel"


class Wait(unittest.TestCase):
    def test_cancels_its_own_run(self):
        done, summary, calls = run("wait")
        self.assertIn(CANCEL, calls)
        self.assertIn(
            "Tests wait for the recording",
            summary)
        # Still here once the wait is
        # over: the cancel never came.
        self.assertEqual(done.returncode, 1)
        self.assertIn(
            "::error::This run asked to be"
            " cancelled and wasn't",
            done.stdout)

    def test_cancel_refused_fails(self):
        """Red, never green untested."""
        done, _, calls = run(
            "wait", fails="cancel")
        self.assertNotEqual(
            done.returncode, 0)
        self.assertIn(CANCEL, calls)

    def test_no_mode(self):
        done, _, calls = run("")
        self.assertEqual(done.returncode, 2)
        self.assertEqual(calls, "")


class Resume(unittest.TestCase):
    def test_waiting_run_starts(self):
        done, summary, calls = run("resume")
        self.assertEqual(
            done.returncode, 0, done.stderr)
        self.assertIn(RERUN, calls)
        self.assertIn(
            f"head_sha={HEAD}", calls)
        self.assertIn(
            "event=pull_request", calls)
        self.assertIn(
            "https://x/o/app/actions"
            "/runs/9", summary)
        self.assertIn("abc1234", summary)

    def test_run_still_ending(self):
        """The label came off just after
        the push: looks again."""
        done, _, calls = run("resume", runs=(
            "9 in_progress null",
            "9 in_progress null",
            CANCELLED))
        self.assertEqual(
            done.returncode, 0, done.stderr)
        self.assertEqual(
            calls.count("ios-build"), 3)
        self.assertIn(RERUN, calls)

    def test_nothing_waited(self):
        """A run that tested, is testing,
        or isn't there, is left alone."""
        for runs in (
                ("9 completed success",),
                ("9 completed failure",),
                ("9 in_progress null",),
                ("9 queued null",),
                ()):
            done, summary, calls = run(
                "resume", runs=runs)
            self.assertEqual(
                done.returncode, 0,
                done.stderr)
            self.assertNotIn(
                "rerun", calls, runs)
            self.assertEqual(summary, "")
            self.assertIn(
                "no tests waited",
                done.stdout)

    def test_cancelled_otherwise(self):
        """By a person or a newer push,
        before or without the step that
        waits: not this script's to
        start."""
        for step in ("", "skipped"):
            done, _, calls = run(
                "resume", step=step)
            self.assertEqual(
                done.returncode, 0,
                done.stderr)
            self.assertNotIn("rerun", calls)
            self.assertIn(
                "left as it is", done.stdout)

    def test_a_failed_call_fails(self):
        """Never reads as nothing to
        start."""
        for fails in ("runs", "jobs",
                      "rerun"):
            done, summary, _ = run(
                "resume", fails=fails)
            self.assertNotEqual(
                done.returncode, 0, fails)
            self.assertEqual(summary, "")


if __name__ == "__main__":
    unittest.main()
