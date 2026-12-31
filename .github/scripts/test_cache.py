"""Cases for build-cache.sh: when main
builds only to refresh its saved build.
Runs the script with a stand-in gh that
answers with CACHES, or fails without.
"""
import datetime
import hashlib
import json
import os
import pathlib
import subprocess
import tempfile
import unittest

HERE = pathlib.Path(__file__).parent
SCRIPT = HERE / "build-cache.sh"
SUM = "0123456789ab"
GH = """#!/bin/sh
echo "$*" >> "$CALLS"
[ -n "$CACHES" ] || exit 1
echo "$CACHES"
"""


def saved(hours, name=SUM, xcode="27.1",
          part=".123456700Z"):
    """A saved build, as GitHub lists it."""
    made = datetime.datetime.now(
        datetime.timezone.utc) \
        - datetime.timedelta(hours=hours)
    return {
        "key": f"build-Xcode-{xcode}-{name}"
               "-" + "c" * 40,
        "created_at": made.strftime(
            "%Y-%m-%dT%H:%M:%S") + part}


def due(caches, name=SUM):
    """What `due` wrote and said, and the
    call it made."""
    with tempfile.TemporaryDirectory() as d:
        root = pathlib.Path(d)
        gh = root / "gh"
        gh.write_text(GH)
        gh.chmod(0o755)
        calls = root / "calls"
        calls.touch()
        output = root / "output"
        path = os.environ["PATH"]
        reply = "" if caches is None \
            else json.dumps(
                {"actions_caches": caches})
        done = subprocess.run(
            [str(SCRIPT), "due", name],
            env=dict(
                os.environ, CACHES=reply,
                CALLS=str(calls),
                GITHUB_OUTPUT=str(output),
                GITHUB_REPOSITORY="me/app",
                PATH=f"{root}:{path}"),
            capture_output=True, text=True,
            check=True)
        return (output.read_text().strip(),
                done.stdout,
                calls.read_text())


class Sum(unittest.TestCase):
    """The same on a Mac, which saves the
    build, and on Linux, which looks for
    it. A Mac sorts by its language: a big
    package got another sum there."""

    def test_files_in_byte_order(self):
        names = ["B/a.swift", "a.swift",
                 "a/b c.swift", "a_b.swift"]
        with tempfile.TemporaryDirectory() \
                as d:
            root = pathlib.Path(d)
            plan = root / "project.yml"
            plan.write_text(
                "MARKETING_VERSION: 1\n"
                "x: 2\n")
            for name in names:
                path = root / "Packages"
                path /= name
                path.parent.mkdir(
                    parents=True,
                    exist_ok=True)
                path.write_text(name)
            text = "x: 2\n" + "".join(
                sorted(names))
            want = hashlib.sha1(
                text.encode()).hexdigest()
            for language in (
                    "C", "en_US.UTF-8"):
                done = subprocess.run(
                    [str(SCRIPT), "sum"],
                    cwd=root, env=dict(
                        os.environ,
                        LANG=language),
                    capture_output=True,
                    text=True, check=True)
                self.assertEqual(
                    done.stdout.strip(),
                    want[:12])


class Due(unittest.TestCase):
    def check(self, warm, why, *args):
        wrote, said, calls = due(*args)
        self.assertEqual(
            wrote, f"warm={warm}")
        self.assertIn(why, said)
        return calls

    def test_a_young_one_stands(self):
        calls = self.check(
            "false", "saved 5 h ago",
            [saved(5.5)])
        # Only main's: a PR can't restore
        # another branch's.
        self.assertIn(
            "ref=refs/heads/main", calls)

    def test_an_old_one_is_refreshed(self):
        self.check("true", "72 h old",
                   [saved(72.5)])
        self.check(
            "false", "saved 71 h ago",
            [saved(71.5)])

    def test_the_newest_counts(self):
        self.check(
            "false", "saved 2 h ago",
            [saved(100), saved(2.5),
             saved(80)])

    def test_dates_without_a_fraction(self):
        self.check("false", "saved 5 h ago",
                   [saved(5.5, part="Z")])

    def test_none_for_these_inputs(self):
        """No saved build at all, or only
        for another project.yml."""
        for caches in (
                [], [saved(1, "f" * 12)]):
            self.check(
                "true", "none is saved",
                caches)

    def test_doubt_refreshes(self):
        self.check("true", "can't be read",
                   None)
        self.check("true", "isn't known",
                   [saved(1)], "")

    def test_unknown_command(self):
        done = subprocess.run(
            [str(SCRIPT)],
            capture_output=True)
        self.assertEqual(done.returncode, 2)


if __name__ == "__main__":
    unittest.main()
