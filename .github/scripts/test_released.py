"""Cases for released-app.sh, in a small
repo with a release, a stand-in run-tests.sh
that fails when the released app calls
something the package no longer has, and no
Xcode."""
import os
import pathlib
import shutil
import subprocess
import tempfile
import unittest

HERE = pathlib.Path(__file__).parent
NAME = "released-app.sh"
PACKAGE = ".github/packages/Screens/A.swift"
USES = "SampleUITests/App.swift"
IMAGES = "SampleTests/__Snapshots__"
IOS = f"{IMAGES}/iOS.txt"
ALLOWED = ".github/app-changes.txt"
# Fails to build if the package lacks what
# the app calls, and in the unit tests if
# it says `broken`.
TESTS = f"""#!/bin/bash
echo "$*${{SKIP_TESTS:+ -$SKIP_TESTS}}" \\
  >> "$CALLS"
case "$*" in
  build) grep -qFf {USES} {PACKAGE} ;;
  *unit) ! grep -q broken {PACKAGE} ;;
esac
"""


class Released(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        top = pathlib.Path(tmp.name)
        self.top = top
        self.repo = top / "repo"
        self.calls = top / "calls"
        self.calls.touch()
        self.tool("gh", "echo v2.0.0")
        self.tool("xcodegen", "")
        tests = top / "scripts/run-tests.sh"
        tests.parent.mkdir()
        tests.write_text(TESTS)
        tests.chmod(0o755)
        shutil.copy(
            HERE / NAME, tests.parent)
        self.repo.mkdir()
        self.git("init", "-qb", "main")
        for path, text in {
            "Sample/A.swift": "",
            "Packages/A.swift": "",
            "project.yml": "name: Sample",
            USES: "old()",
            IOS: "27.1",
            f"{IMAGES}/AppStoreTests/a": "",
            f"{IMAGES}/SnapshotTests/a": "",
            PACKAGE: "old()",
        }.items():
            self.write(path, text)
        self.commit("release")
        self.git("tag", "v2.0.0")

    def tool(self, name, body):
        path = self.top / "bin" / name
        path.parent.mkdir(exist_ok=True)
        path.write_text(
            f"#!/bin/bash\n{body}\n")
        path.chmod(0o755)

    def write(self, path, text):
        file = self.repo / path
        file.parent.mkdir(
            parents=True, exist_ok=True)
        file.write_text(text + "\n")

    def git(self, *args):
        return subprocess.run(
            ["git", "-c", "user.name=a",
             "-c", "user.email=a@b.c",
             *args],
            cwd=self.repo, check=True,
            text=True, capture_output=True,
        ).stdout.strip()

    def commit(self, message):
        self.git("add", "-A")
        self.git("commit", "-qm", message)

    def run_it(self, event="pull_request",
               ci="true"):
        """A checkout like CI's (one commit
        deep) of a PR's merge commit."""
        self.git("checkout", "-qb", "pr")
        self.commit("change")
        self.git("checkout", "-q", "main")
        self.git("merge", "-q", "--no-ff",
                 "-m", "merge", "pr")
        sha = self.git("rev-parse", "HEAD")
        self.git(
            "config",
            "uploadpack.allowAnySHA1InWant",
            "true")
        job = self.top / "job"
        subprocess.run(
            ["git", "clone", "-q",
             "--depth=1",
             f"file://{self.repo}", job],
            check=True)
        script = self.top / "scripts" / NAME
        path = os.environ["PATH"]
        done = subprocess.run(
            ["bash", str(script)], cwd=job,
            text=True, capture_output=True,
            env={
                "PATH":
                    f"{self.top}/bin:{path}",
                "CALLS": str(self.calls),
                "GITHUB_ACTIONS": ci,
                "GITHUB_EVENT_NAME": event,
                "GITHUB_REPOSITORY":
                    "Gastly92/ios-template",
                "GITHUB_SHA": sha,
            })
        self.job = job
        return (
            done,
            self.calls.read_text()
            .splitlines())

    def test_bump_is_enough(self):
        self.write(PACKAGE, "old() new()")
        self.write(USES, "new()")
        self.write("Sample/New.swift", "")
        done, calls = self.run_it()
        self.assertEqual(
            done.returncode, 0, done.stderr)
        self.assertEqual(calls, [
            "boot", "build", "test unit",
            "test localization",
            "test rest"])
        self.assertIn(
            "only the bump", done.stdout)
        # The released app's files, only.
        used = (self.job / USES).read_text()
        self.assertEqual(used, "old()\n")
        new = self.job / "Sample/New.swift"
        self.assertFalse(new.exists())

    def test_app_change_fails(self):
        self.write(PACKAGE, "new()")
        self.write(USES, "new()")
        done, calls = self.run_it()
        self.assertEqual(done.returncode, 1)
        self.assertEqual(
            calls, ["boot", "build"])
        self.assertIn(
            "::error::v2.0.0's app",
            done.stdout)

    def test_agreed_change_warns(self):
        self.write(PACKAGE, "new()")
        self.write(
            ALLOWED, "v2.0.0: call new()")
        done, _ = self.run_it()
        self.assertEqual(done.returncode, 0)
        self.assertIn(
            "::warning::", done.stdout)
        self.assertIn(
            "call new()", done.stdout)

    def test_agreed_for_another_tag(self):
        self.write(PACKAGE, "new()")
        self.write(
            ALLOWED, "v2x0.0: call new()")
        done, _ = self.run_it()
        self.assertEqual(done.returncode, 1)

    def test_other_changes_skip(self):
        self.write("Sample/A.swift", "x")
        done, calls = self.run_it()
        self.assertEqual(done.returncode, 0)
        self.assertEqual(calls, [])

    def test_manual_run_checks(self):
        self.write("Sample/A.swift", "x")
        done, calls = self.run_it(
            "workflow_dispatch")
        self.assertEqual(done.returncode, 0)
        self.assertIn("test rest", calls)

    def test_other_ios_skips_images(self):
        """Only the classes with images, and
        it says so."""
        self.write(PACKAGE, "old() new()")
        self.write(IOS, "27.2")
        done, calls = self.run_it()
        self.assertEqual(
            done.returncode, 0, done.stderr)
        self.assertEqual(calls[2:], [
            "test unit -AppStoreTests"
            " SnapshotTests",
            "test localization",
            "test rest"])
        self.assertIn(
            "Not checked: AppStoreTests",
            done.stdout)
        self.assertNotIn(
            "apps need only", done.stdout)

    def test_other_ios_runs_the_rest(self):
        """A failing unit test that compares
        no image still fails."""
        self.write(PACKAGE, "old() broken")
        self.write(IOS, "27.2")
        done, calls = self.run_it()
        self.assertEqual(done.returncode, 1)
        self.assertNotIn("test rest", calls)
        self.assertIn(
            "::error::", done.stdout)

    def test_only_in_ci(self):
        self.write(PACKAGE, "new()")
        done, calls = self.run_it(ci="")
        self.assertEqual(done.returncode, 1)
        self.assertEqual(calls, [])
        kept = (self.job / PACKAGE)
        self.assertEqual(
            kept.read_text(), "new()\n")


if __name__ == "__main__":
    unittest.main()
