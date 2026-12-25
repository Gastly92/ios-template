"""Cases for wait-recording.sh: a push
while the record-snapshots label is on
cancels its own iOS run (`wait`), and the
recording's end runs it again (`resume`).
Runs the script with a stand-in gh that
notes its calls and answers from the
files in ANSWERS, through the script's
own --jq, as GitHub would.
"""
import json
import os
import pathlib
import subprocess
import tempfile
import unittest

HERE = pathlib.Path(__file__).parent
SCRIPT = HERE / "wait-recording.sh"
HEAD = "abc1234def"
# What gh is asked for, by a word in the
# call. Each has a list of answers in
# ANSWERS/<kind>.json: one a call, the
# last from then on. An answer of
# {"fails": true} fails the call.
GH = r'''#!/usr/bin/env python3
import json, os, pathlib, subprocess, sys
args = sys.argv[1:]
call = " ".join(args)
with open(os.environ["CALLS"], "a") as log:
    log.write(call + "\n")
kinds = (("/labels", "labels"),
         ("/pulls/", "pull"),
         ("/ios-build.yml/runs", "runs"),
         ("/jobs", "jobs"),
         ("/rerun", "rerun"),
         ("/cancel", "cancel"))
kind = next(name for word, name in kinds
            if word in call)
folder = pathlib.Path(os.environ["ANSWERS"])
answers = json.loads(
    (folder / f"{kind}.json").read_text())
count = folder / f"{kind}.count"
seen = int(count.read_text()) \
    if count.exists() else 0
count.write_text(str(seen + 1))
answer = answers[min(seen, len(answers) - 1)]
if answer == {"fails": True}:
    sys.exit(1)
if "--jq" in args:
    query = args[args.index("--jq") + 1]
    done = subprocess.run(
        ["jq", "-r", query],
        input=json.dumps(answer), text=True)
    sys.exit(done.returncode)
print(json.dumps(answer))
'''
FAILS = {"fails": True}
ON = [{"name": "lgtm:dot"},
      {"name": "record-snapshots"}]
OFF = [{"name": "lgtm:dot"}]


def pull(sha=HEAD):
    return {"head": {"sha": sha}}


def a_run(status="completed",
          conclusion="cancelled", number=9,
          pr=7):
    """An iOS run, as the API lists it."""
    return {"id": number, "status": status,
            "conclusion": conclusion,
            "pull_requests": [
                {"number": pr}]}


def listed(*found):
    return {"workflow_runs": list(found)}


def jobs(status="completed",
         conclusion="cancelled",
         step="cancelled"):
    """The run's jobs: Detect changes,
    with the step that waits (None: not
    there)."""
    steps = [{"name": "Run",
              "conclusion": "success"}]
    if step is not None:
        steps.append({
            "name": "Wait for the recording",
            "conclusion": step or None})
    return {"jobs": [
        {"name": "Checks / Quick checks",
         "status": "completed",
         "conclusion": "cancelled",
         "steps": []},
        {"name": "Checks / Detect changes",
         "status": status,
         "conclusion": conclusion,
         "steps": steps}]}


WAITED = dict(
    labels=[OFF], pull=[pull()],
    runs=[listed(a_run())], jobs=[jobs()],
    rerun=[{}], cancel=[{}])


def run(mode, **answers):
    """The script's result, its summary
    and gh's calls. Each answer is the
    list of what gh says, call by call."""
    given = dict(WAITED, **answers)
    with tempfile.TemporaryDirectory() as d:
        root = pathlib.Path(d)
        tools = root / "bin"
        tools.mkdir()
        (tools / "gh").write_text(GH)
        (tools / "gh").chmod(0o755)
        calls = root / "calls"
        calls.touch()
        folder = root / "answers"
        folder.mkdir()
        for kind, said in given.items():
            file = folder / f"{kind}.json"
            file.write_text(json.dumps(said))
        summary = root / "summary"
        summary.touch()
        path = os.environ["PATH"]
        done = subprocess.run(
            [str(SCRIPT), mode], cwd=root,
            env=dict(
                os.environ,
                PATH=f"{tools}:{path}",
                CALLS=str(calls),
                ANSWERS=str(folder),
                COMMIT=HEAD, PR="7",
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
        done, summary, calls = run(
            "wait", labels=[ON])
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
            "wait", labels=[ON],
            cancel=[FAILS])
        self.assertNotEqual(
            done.returncode, 0)
        self.assertIn(CANCEL, calls)

    def tests_run(self, **answers):
        done, summary, calls = run(
            "wait", **answers)
        self.assertEqual(
            done.returncode, 0, done.stderr)
        self.assertNotIn("cancel", calls)
        self.assertEqual(summary, "")
        self.assertIn(
            "the tests run", done.stdout)

    def test_label_off_before_the_wait(self):
        """The event had the label; it
        came off before this step, so the
        run that would start the tests
        again may be over already."""
        self.tests_run(labels=[OFF])

    def test_no_longer_the_head(self):
        self.tests_run(
            labels=[ON],
            pull=[pull("fff9999")])

    def test_unread_means_test(self):
        """A run that tests needs nobody
        to start it again."""
        self.tests_run(labels=[FAILS])
        self.tests_run(
            labels=[ON], pull=[FAILS])

    def test_no_mode(self):
        done, _, calls = run("")
        self.assertEqual(done.returncode, 2)
        self.assertEqual(calls, "")


class Resume(unittest.TestCase):
    def started(self, **answers):
        done, summary, calls = run(
            "resume", **answers)
        self.assertEqual(
            done.returncode, 0, done.stderr)
        self.assertIn(RERUN, calls)
        return summary, calls

    def left(self, why, **answers):
        done, summary, calls = run(
            "resume", **answers)
        self.assertEqual(
            done.returncode, 0, done.stderr)
        self.assertNotIn(
            "rerun", calls, answers)
        self.assertEqual(summary, "")
        self.assertIn(
            f"{why}: no tests waited.",
            done.stdout)
        return calls

    def test_waiting_run_starts(self):
        summary, calls = self.started()
        self.assertIn(
            f"head_sha={HEAD}", calls)
        self.assertIn(
            "event=pull_request", calls)
        self.assertIn(
            "https://x/o/app/actions"
            "/runs/9", summary)
        self.assertIn("abc1234", summary)

    def test_label_off_while_cancelling(
            self):
        """The label came off just after
        the run read it: followed through
        its step and its end."""
        going = a_run("in_progress", None)
        busy = jobs("in_progress", None, "")
        _, calls = self.started(
            runs=[listed(going),
                  listed(going),
                  listed(going),
                  listed(a_run())],
            jobs=[busy, busy, jobs()])
        self.assertEqual(
            calls.count("ios-build"), 4)

    def test_run_listed_late(self):
        """Not there at first: it began
        before the label came off, or it
        wouldn't have waited."""
        self.started(runs=[
            listed(), listed(),
            listed(a_run())])

    def test_job_ended_before_its_step(
            self):
        """The step's end is listed a
        moment after the job's."""
        self.started(jobs=[
            jobs(step=""), jobs(step=""),
            jobs()])

    def test_never_there(self):
        """A run that starts now reads
        the label itself: off."""
        calls = self.left(
            f"No iOS run of #7 on {HEAD}",
            runs=[listed()])
        self.assertEqual(
            calls.count("ios-build"), 12)

    def test_another_prs_run(self):
        """Two PRs on one commit: the
        other's run, though newest, is
        neither started nor taken for
        this one's."""
        other = a_run(number=4, pr=8)
        self.left(
            f"No iOS run of #7 on {HEAD}",
            runs=[listed(other)])
        _, calls = self.started(
            runs=[listed(other, a_run())])
        self.assertNotIn(
            "runs/4/", calls)

    def test_runs_that_did_not_wait(self):
        """One that tests, tested, or was
        cancelled otherwise (a person,
        before the step that waits)."""
        why = f"The iOS run on {HEAD} (9)"
        for found, detect in (
                (a_run("in_progress", None),
                 jobs(conclusion="success",
                      step="skipped")),
                (a_run(conclusion="success"),
                 jobs(conclusion="success",
                      step="skipped")),
                (a_run("in_progress", None),
                 jobs(conclusion="success",
                      step="success")),
                (a_run(), jobs(step=None)),
                (a_run(), jobs(
                    step="skipped")),
                (a_run(conclusion="failure"),
                 jobs(conclusion="failure",
                      step="failure"))):
            self.left(why,
                      runs=[listed(found)],
                      jobs=[detect])

    def test_moved_or_recording_again(self):
        """Checked just before starting:
        a newer push has a run of its
        own, and a label back on a
        recording whose end starts the
        tests."""
        self.left(
            f"#7 moved past {HEAD}",
            pull=[pull(), pull("fff9999")])
        self.left(
            "The record-snapshots label"
            " is back on", labels=[ON])

    def test_cancelled_before_detect(self):
        """A run cancelled before its
        Detect changes began, or with no
        job listed at all: nobody saw it
        wait, so it isn't started."""
        why = f"The iOS run on {HEAD} (9)"
        for unseen in (
                {"jobs": []},
                jobs("queued", None, None),
                jobs("in_progress", None,
                     "")):
            calls = self.left(
                why, jobs=[unseen])
            self.assertEqual(
                calls.count("/jobs"), 7)

    def test_detect_listed_late(self):
        """The run reads completed a
        moment before its job does."""
        busy = jobs("in_progress", None, "")
        self.started(
            jobs=[busy, busy, jobs()])

    def test_still_not_ended(self):
        """Says so, and how to start the
        tests by hand."""
        done, _, calls = run(
            "resume",
            runs=[listed(a_run(
                "in_progress", None))],
            jobs=[jobs("in_progress",
                       None, "")])
        self.assertEqual(done.returncode, 1)
        self.assertNotIn("rerun", calls)
        self.assertIn(
            "Re-run all jobs", done.stdout)
        # Never listed, then never ended:
        # no proof either way.
        done, _, calls = run(
            "resume",
            runs=[listed(a_run(
                "queued", None))],
            jobs=[{"jobs": []}])
        self.assertEqual(done.returncode, 1)
        self.assertNotIn("rerun", calls)

    def test_a_failed_call_fails(self):
        """Never reads as nothing to
        start."""
        for kind in ("pull", "runs", "jobs",
                     "labels", "rerun"):
            done, summary, _ = run(
                "resume", **{kind: [FAILS]})
            self.assertNotEqual(
                done.returncode, 0, kind)
            self.assertEqual(summary, "")


if __name__ == "__main__":
    unittest.main()
