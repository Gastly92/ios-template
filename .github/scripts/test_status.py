"""Cases for snapshot-status.yml: which job
reports the required Snapshots check, for a
PR from this repo and from a fork, and that
the fork's job can't read or run anything
of the fork's.
"""
import json
import pathlib
import re
import subprocess
import unittest

from test_jobs import evaluate, truthy

HERE = pathlib.Path(__file__).parent
PATH = HERE.parent / "workflows" \
    / "snapshot-status.yml"
FILE = json.loads(subprocess.run(
    ["ruby", "-ryaml", "-rjson", "-e", """
      print JSON.generate(YAML.safe_load(
        File.read(ARGV[0]), aliases: true))
    """, str(PATH)],
    capture_output=True, text=True,
    check=True,
).stdout)
JOBS = FILE["jobs"]
FORK = JOBS["fork"]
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
    """Whether the job runs for a PR whose
    branch is in the repo `head`."""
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


class Status(unittest.TestCase):
    def test_fork(self):
        """Every event of a fork's PR gets
        the check, so the newest run always
        reports; the status job never runs
        (its token can't write)."""
        for action, label in EVENTS:
            event = (THEIRS, action, label)
            with self.subTest(event=event):
                self.assertTrue(
                    runs("fork", *event))
                self.assertFalse(
                    runs("status", *event))

    def test_same_repo(self):
        """As before: the status, on pushes
        and the recording label only."""
        for action, label in EVENTS:
            event = (OURS, action, label)
            with self.subTest(event=event):
                self.assertFalse(
                    runs("fork", *event))
                self.assertEqual(
                    runs("status", *event),
                    label in (None, LABEL))

    def test_name(self):
        """Snapshots when it runs. From the
        matrix, which a skipped job doesn't
        get, so its name stays raw: no
        second Snapshots on a PR from this
        repo."""
        name = FORK["name"]
        self.assertEqual(
            name, "${{ matrix.check }}")
        matrix = FORK["strategy"]["matrix"]
        self.assertEqual(
            matrix, {"check": ["Snapshots"]})
        other = JOBS["status"]["name"]
        self.assertNotEqual(
            other, "Snapshots")

    def test_fork_runs_nothing(self):
        """No checkout, no action, no
        permission, and nothing from the
        event in its script."""
        self.assertEqual(
            FILE["permissions"], {})
        self.assertNotIn("permissions", FORK)
        self.assertNotIn("env", FORK)
        self.assertEqual(
            sorted(FORK),
            ["if", "name", "runs-on",
             "steps", "strategy",
             "timeout-minutes"])
        for step in FORK["steps"]:
            self.assertEqual(
                sorted(step),
                ["name", "run"])
            self.assertNotIn(
                "${{", step["run"])

    def test_trigger(self):
        """Never pull_request_target, which
        would give a fork's PR a token that
        can write."""
        events = FILE.get("true")
        self.assertEqual(
            list(events or FILE["on"]),
            ["pull_request"])
        code = PATH.read_text().replace(
            "# pull_request_target", "")
        self.assertNotIn(
            "pull_request_target", code)


if __name__ == "__main__":
    unittest.main()
