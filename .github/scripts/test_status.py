"""Cases for the Snapshots check: which job
reports it, for a PR from this repo and
from a fork (app-status.yml, shared with
apps), and that the caller
(snapshot-status.yml) only passes what the
shared workflow names, reading and running
nothing of a fork's.
"""
import json
import pathlib
import re
import subprocess
import unittest

from test_jobs import evaluate, truthy

HERE = pathlib.Path(__file__).parent
FLOWS = HERE.parent / "workflows"
CALLER = FLOWS / "snapshot-status.yml"


RUBY = """
  print JSON.generate(YAML.safe_load(
    File.read(ARGV[0]), aliases: true))
"""


def load(path):
    return json.loads(subprocess.run(
        ["ruby", "-ryaml", "-rjson", "-e",
         RUBY, str(path)],
        capture_output=True, text=True,
        check=True,
    ).stdout)


FILE = load(CALLER)
SHARED = load(FLOWS / "app-status.yml")
JOBS = SHARED["jobs"]
FORK = JOBS["fork"]
PASS = FILE["jobs"]["pass"]
CALL = FILE["jobs"]["status"]
LABEL = "record-snapshots"
OURS = "owner/app"
THEIRS = "other/app"
# Every event the workflow runs on: the
# action, and the label it's about.
EVENTS = (
    ("opened", None),
    ("reopened", None),
    ("synchronize", None),
    ("labeled", LABEL),
    ("unlabeled", LABEL),
    ("labeled", "lgtm:claude"),
    ("unlabeled", "lgtm:claude"),
)


def runs(job, head, action, label):
    """Whether the shared job runs for a PR
    whose branch is in the repo `head`."""
    pull = {"head": {
        "repo": {"full_name": head}}}
    context = {"github": {
        "repository": "owner/app",
        "event": {
            "action": action,
            "label": {"name": label},
            "pull_request": pull,
        },
    }}
    # A name may break before a dot.
    source = re.sub(
        r"\s+\.", ".", JOBS[job]["if"])
    return truthy(evaluate(source, context))


def checks(head, action, label):
    """What the shared workflow tells the
    caller to pass: the fork job's output,
    empty when it's skipped."""
    if not runs("fork", head, action, label):
        return ""
    run = FORK["steps"][0]["run"]
    found = re.fullmatch(
        r"echo 'checks=(.*)'\s+"
        r'>> "\$GITHUB_OUTPUT"', run)
    return found.group(1)


def passes(head, action, label):
    """The checks the caller's job passes:
    its matrix, if it runs."""
    needs = {"status": {"outputs": {
        "checks": checks(
            head, action, label),
    }}}
    context = {"needs": needs}
    if not truthy(evaluate(
            PASS["if"], context)):
        return []
    return json.loads(
        needs["status"]["outputs"]["checks"])


class Status(unittest.TestCase):
    def test_fork(self):
        """Every event of a fork's PR gets
        the check, so the newest run always
        reports; the status job never runs
        (its token can't write)."""
        for action, label in EVENTS:
            event = (THEIRS, action, label)
            with self.subTest(event=event):
                self.assertEqual(
                    passes(*event),
                    ["Snapshots"])
                self.assertFalse(
                    runs("status", *event))

    def test_same_repo(self):
        """As before: the status, on pushes
        and the recording label only, and
        no check beside it."""
        for action, label in EVENTS:
            event = (OURS, action, label)
            with self.subTest(event=event):
                self.assertEqual(
                    passes(*event), [])
                self.assertEqual(
                    runs("status", *event),
                    label in (None, LABEL))

    def test_name(self):
        """The caller's job takes its name
        and matrix from the shared workflow.
        From the matrix, which a skipped job
        doesn't get, so its name stays raw:
        no second Snapshots on a PR from
        this repo."""
        self.assertEqual(
            PASS["name"],
            "${{ matrix.check }}")
        matrix = PASS["strategy"]["matrix"]
        self.assertEqual(
            "".join(matrix["check"].split()),
            "${{fromJSON("
            "needs.status.outputs.checks)}}")
        self.assertEqual(
            PASS["needs"], ["status"])
        for job in JOBS.values():
            self.assertNotEqual(
                job["name"], "Snapshots")
        self.assertNotEqual(
            CALL["name"], "Snapshots")

    def test_output(self):
        """The caller reads the fork job's
        output."""
        # YAML reads a bare `on` as true.
        events = SHARED.get("true")
        out = (events or SHARED["on"])[
            "workflow_call"]
        value = out["outputs"]["checks"]
        self.assertEqual(
            value["value"].strip(),
            "${{ jobs.fork.outputs.checks"
            " }}")
        self.assertEqual(
            FORK["outputs"]["checks"]
            .strip(),
            "${{ steps.checks.outputs.checks"
            " }}")
        self.assertEqual(
            FORK["steps"][0]["id"], "checks")

    def test_call(self):
        """The caller runs the shared
        workflow, which setup-app.sh pins
        to a release in an app."""
        self.assertEqual(
            CALL["uses"],
            "./.github/workflows"
            "/app-status.yml")
        self.assertEqual(
            sorted(FILE["jobs"]),
            ["pass", "status"])

    def test_fork_runs_nothing(self):
        """No checkout, no action, no
        permission, and nothing from the
        event in either job's script."""
        for flow in (FILE, SHARED):
            self.assertEqual(
                flow["permissions"], {})
        for job in (FORK, PASS):
            self.assertNotIn(
                "permissions", job)
            self.assertNotIn("env", job)
            for step in job["steps"]:
                self.assertNotIn(
                    "uses", step)
                self.assertNotIn(
                    "env", step)
                self.assertNotIn(
                    "${{", step["run"])
        self.assertEqual(
            sorted(PASS),
            ["if", "name", "needs",
             "runs-on", "steps", "strategy",
             "timeout-minutes"])
        self.assertEqual(
            sorted(FORK),
            ["if", "name", "outputs",
             "runs-on", "steps",
             "timeout-minutes"])

    def test_no_app_code(self):
        """The status job checks out only
        the template's .github, never the
        PR's files."""
        steps = JOBS["status"]["steps"]
        outs = [step for step in steps
                if "checkout" in
                step.get("uses", "")]
        self.assertEqual(len(outs), 1)
        self.assertEqual(
            outs[0]["with"]["repository"],
            "Gastly92/ios-template")
        self.assertEqual(
            outs[0]["with"]["sparse-checkout"],
            "/.github/")

    def test_trigger(self):
        """Never pull_request_target, which
        would give a fork's PR a token that
        can write."""
        events = FILE.get("true")
        self.assertEqual(
            list(events or FILE["on"]),
            ["pull_request"])
        code = CALLER.read_text().replace(
            "# pull_request_target", "")
        self.assertNotIn(
            "pull_request_target", code)


if __name__ == "__main__":
    unittest.main()
