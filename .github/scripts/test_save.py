"""Cases for save-snapshots.sh's two ways
to save a new screen's images: at once,
from the job that drew them, or (DEFER)
left in a tar that the Save new images
job pushes (`push <tar>`), once Build &
Test has ended green. Runs the script in
a clone of a small repo, with a stand-in
gh that only notes its calls.
"""
import os
import pathlib
import subprocess
import tarfile
import tempfile
import unittest

HERE = pathlib.Path(__file__).parent
SCRIPT = HERE / "save-snapshots.sh"
SHOTS = "SampleTests/__Snapshots__"
NEW = f"{SHOTS}/T/b.png"
# gh: notes its calls. The PR's head is
# TIP, if set; listing the iOS runs fails
# with NO_RUNS.
GH = """#!/bin/sh
echo "$*" >> "$CALLS"
case "$*" in
  *"/pulls/"*) echo "$TIP" ;;
  *"/ios-build.yml/runs"*)
    [ -z "$NO_RUNS" ] || exit 1 ;;
esac
"""
TAR = "build/new-snapshots.tar"


def git(folder, *args):
    done = subprocess.run(
        ["git", "-c", "user.name=t",
         "-c", "user.email=t@x",
         "-c", "protocol.file.allow=always",
         *args],
        cwd=folder, capture_output=True,
        text=True, check=True)
    return done.stdout.strip()


class Repo:
    """A PR branch `topic` on a remote,
    and CI's checkout of its commit."""

    def __init__(self):
        self.root = \
            tempfile.TemporaryDirectory()
        root = pathlib.Path(self.root.name)
        self.origin = root / "origin"
        first = root / "first"
        first.mkdir()
        git(first, "init", "-q", "-b",
            "topic")
        (first / "project.yml").write_text(
            "name: Sample\n")
        (first / ".gitignore").write_text(
            "build/\n")
        old = first / SHOTS / "T" / "a.png"
        old.parent.mkdir(parents=True)
        old.write_text("a")
        git(first, "add", "-A")
        git(first, "commit", "-qm", "First")
        git(root, "clone", "-q", "--bare",
            str(first), str(self.origin))
        self.first = first
        self.tested = self.tip()
        tools = root / "bin"
        tools.mkdir()
        (tools / "gh").write_text(GH)
        (tools / "gh").chmod(0o755)
        self.calls = root / "calls"
        self.calls.touch()
        self.output = root / "output"
        self.output.touch()
        self.root_path = root
        path = os.environ["PATH"]
        self.env = dict(
            os.environ,
            CALLS=str(self.calls),
            PATH=f"{tools}:{path}",
            GITHUB_REPOSITORY="o/app",
            GITHUB_SERVER_URL="https://x",
            GITHUB_RUN_ID="5",
            GITHUB_OUTPUT=str(self.output),
            BRANCH="topic", PR="7",
            PAUSE="0",
            GH_TOKEN="t", TESTED=self.tested)

    def tip(self):
        return git(self.origin, "rev-parse",
                   "topic")

    def checkout(self, name):
        """CI's checkout: one commit."""
        work = self.root_path / name
        git(self.root_path, "clone", "-q",
            "--depth", "1", "--branch",
            "topic",
            f"file://{self.origin}",
            str(work))
        return work

    def draw(self, work, listed=(NEW,)):
        """The unit session: the image,
        and the list of those it passed
        on drawing."""
        new = work / NEW
        new.write_text("b")
        build = work / "build"
        build.mkdir()
        drew = build / "new-images.txt"
        drew.write_text("".join(
            f"{name}\n" for name in listed))

    def moved(self):
        """Another push to the branch."""
        file = self.first / "Other.swift"
        file.write_text("x")
        git(self.first, "add", "-A")
        git(self.first, "commit", "-qm",
            "More")
        git(self.first, "push", "-q",
            str(self.origin), "topic")

    def save(self, work, *args, **env):
        return subprocess.run(
            [str(SCRIPT), *args], cwd=work,
            env=dict(self.env, **env),
            capture_output=True, text=True)

    def close(self):
        self.root.cleanup()


class Save(unittest.TestCase):
    def setUp(self):
        self.repo = Repo()
        self.addCleanup(self.repo.close)

    def deferred(self):
        """The Mac job's part: the tar."""
        repo = self.repo
        mac = repo.checkout("mac")
        repo.draw(mac)
        done = repo.save(mac, DEFER="true")
        self.assertEqual(
            done.returncode, 0, done.stderr)
        self.assertEqual(
            repo.output.read_text(),
            "deferred=true\n")
        self.assertEqual(
            repo.tip(), repo.tested)
        with tarfile.open(mac / TAR) as tar:
            self.assertEqual(
                tar.getnames(), [NEW])
        return mac / TAR

    def test_deferred_then_pushed(self):
        repo = self.repo
        tar = self.deferred()
        linux = repo.checkout("linux")
        done = repo.save(
            linux, "push", str(tar))
        self.assertEqual(
            done.returncode, 0, done.stderr)
        tip = repo.tip()
        self.assertEqual(
            git(repo.origin, "rev-parse",
                f"{tip}^"),
            repo.tested)
        self.assertEqual(
            git(repo.origin, "log", "-1",
                "--format=%s", tip),
            "Record snapshot images")
        self.assertEqual(
            git(repo.origin, "diff",
                "--name-status",
                repo.tested, tip),
            f"A\t{NEW}")
        # No snapshot app: CI is started
        # on the commit by hand.
        self.assertIn(
            "workflow run ios-build.yml",
            repo.calls.read_text())

    def test_deferred_without_images(self):
        repo = self.repo
        mac = repo.checkout("mac")
        done = repo.save(mac, DEFER="true")
        self.assertEqual(done.returncode, 1)
        self.assertIn(
            "but none is", done.stdout)

    def refused(self, mac, why):
        repo = self.repo
        done = repo.save(mac, DEFER="true")
        self.assertEqual(
            done.returncode, 1, done.stdout)
        self.assertIn(why, done.stdout)
        self.assertEqual(
            repo.output.read_text(), "")
        self.assertFalse(
            (mac / TAR).exists())
        self.assertEqual(
            repo.tip(), repo.tested)

    def test_two_drawn_one_saveable(self):
        """Two tests passed on drawing an
        image, but only one file is there
        to save (the other was removed,
        ignored by git or drawn outside
        the snapshots): nothing is
        deferred, so the job fails."""
        repo = self.repo
        gone = f"{SHOTS}/T/c.png"
        mac = repo.checkout("gone")
        repo.draw(mac, (NEW, gone))
        self.refused(mac, gone)

        ignored = f"{SHOTS}/T/d.tmp"
        mac = repo.checkout("ignored")
        repo.draw(mac, (NEW, ignored))
        (mac / ignored).write_text("d")
        rules = mac / ".git" / "info"
        rules.mkdir(exist_ok=True)
        (rules / "exclude").write_text(
            "*.tmp\n")
        self.refused(mac, ignored)

        outside = "Sample/e.png"
        mac = repo.checkout("outside")
        repo.draw(mac, (NEW, outside))
        (mac / "Sample").mkdir()
        (mac / outside).write_text("e")
        self.refused(mac, outside)

    def test_deferred_without_a_list(self):
        repo = self.repo
        mac = repo.checkout("mac")
        repo.draw(mac, ())
        self.refused(mac, "No list")

    def test_deferred_changed_image(self):
        """A changed image is no new
        one: never deferred."""
        repo = self.repo
        mac = repo.checkout("mac")
        repo.draw(mac)
        old = mac / SHOTS / "T" / "a.png"
        old.write_text("changed")
        self.refused(mac, "Changed, not new")

    def test_push_after_branch_moved(self):
        """Its images aren't saved, and
        the job that passed on them isn't
        green."""
        repo = self.repo
        tar = self.deferred()
        repo.moved()
        moved = repo.tip()
        linux = repo.checkout("linux")
        done = repo.save(
            linux, "push", str(tar))
        self.assertEqual(done.returncode, 1)
        self.assertIn(
            "moved past", done.stdout)
        self.assertEqual(repo.tip(), moved)

    def test_saved_at_once(self):
        """Without DEFER (the job failed
        elsewhere, a parallel run): pushed
        from the job that drew them."""
        repo = self.repo
        mac = repo.checkout("mac")
        repo.draw(mac)
        done = repo.save(mac)
        self.assertEqual(
            done.returncode, 0, done.stderr)
        self.assertEqual(
            repo.output.read_text(), "")
        self.assertEqual(
            git(repo.origin, "diff",
                "--name-status",
                repo.tested, repo.tip()),
            f"A\t{NEW}")

    def test_moved_at_once_is_no_error(self):
        """As before: the job is red
        already, a notice is enough."""
        repo = self.repo
        mac = repo.checkout("mac")
        repo.draw(mac)
        repo.moved()
        done = repo.save(mac)
        self.assertEqual(
            done.returncode, 0, done.stderr)
        self.assertIn(
            "moved past", done.stdout)

    def recorded_nothing(self, **env):
        """A recording that changed no
        image, on the head."""
        repo = self.repo
        mac = repo.checkout("mac")
        done = repo.save(
            mac, RECORD_ALL="true",
            TESTS="success",
            TIP=repo.tested, **env)
        self.assertEqual(
            done.returncode, 0, done.stderr)
        calls = repo.calls.read_text()
        self.assertIn(
            "-X DELETE repos/o/app/issues"
            "/7/labels/record-snapshots",
            calls)
        return done, calls

    def test_recorded_nothing_starts_tests(
            self):
        """No new commit follows, so the
        tests that waited for the
        recording start
        (wait-recording.sh), once the
        label is off."""
        done, calls = self.recorded_nothing()
        off = calls.index("-X DELETE")
        runs = calls.index(
            "/ios-build.yml/runs")
        self.assertLess(off, runs)
        self.assertIn(
            "no tests waited", done.stdout)

    def test_tests_not_started_warns(self):
        """The recording still ends: the
        commit can't merge without its
        tests, and the run says how to
        start them."""
        done, _ = self.recorded_nothing(
            NO_RUNS="1")
        self.assertIn(
            "::warning::Couldn't start",
            done.stdout)

    def test_nothing_new(self):
        repo = self.repo
        mac = repo.checkout("mac")
        done = repo.save(mac)
        self.assertEqual(
            done.returncode, 0, done.stderr)
        self.assertIn(
            "No new snapshot images",
            done.stdout)
        self.assertEqual(
            repo.tip(), repo.tested)


if __name__ == "__main__":
    unittest.main()
