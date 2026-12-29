"""Cases for periphery.sh, with a stand-in
periphery that finds what FINDS says is in
the app and the packages, and leaves out
what it's told to."""
import os
import pathlib
import subprocess
import tempfile
import unittest

HERE = pathlib.Path(__file__).parent
SCRIPT = HERE / "periphery.sh"
TEMPLATE = "Gastly92/ios-template"
APP = "Gastly92/less-money"
# FINDS: `app`, `package` (always found) and
# `helper` (a package's, found only once
# the UI tests that use it are left out).
FAKE = """#!/bin/bash
echo "$*" >> "$CALLS"
all=" $* "
found=0
report() {
  echo "$1:1:1: warning: Unused"
  found=1
}
at=.ci/.github/packages
hide() {
  [[ $all == *" --report-exclude $at/** "* \\
    && $BROKEN != exclude ]]
}
case " $FINDS " in *" app "*)
  report Sample/A.swift ;;
esac
case " $FINDS " in *" package "*)
  hide || report "$at/Screens/B.swift" ;;
esac
case " $FINDS " in *" helper "*)
  if [[ $all == *" --index-exclude "* ]]
  then
    hide || report "$at/Screens/C.swift"
  fi ;;
esac
if [[ $all == *" --strict "* ]]; then
  exit "$found"
fi
"""


class Periphery(unittest.TestCase):
    def run_in(self, repo, finds, broken=""):
        """The script's result and the
        calls it made."""
        with tempfile.TemporaryDirectory() \
                as folder:
            top = pathlib.Path(folder)
            fake = top / "bin" / "periphery"
            fake.parent.mkdir()
            fake.write_text(FAKE)
            fake.chmod(0o755)
            (top / "project.yml").write_text(
                "name: Sample\n")
            path = os.environ["PATH"]
            calls = top / "calls"
            done = subprocess.run(
                ["bash", str(SCRIPT)],
                cwd=top, text=True,
                capture_output=True,
                env={
                    "PATH":
                        f"{fake.parent}:{path}",
                    "CALLS": str(calls),
                    "FINDS": finds,
                    "BROKEN": broken,
                    "GITHUB_REPOSITORY":
                        repo,
                })
            return (
                done,
                calls.read_text()
                .splitlines())

    def test_app_skips_packages(self):
        done, calls = self.run_in(
            APP, "package")
        self.assertEqual(done.returncode, 0)
        self.assertEqual(len(calls), 1)
        self.assertIn("--strict", calls[0])

    def test_app_own_code_fails(self):
        done, _ = self.run_in(
            APP, "app package")
        self.assertEqual(done.returncode, 1)
        self.assertIn(
            "Sample/A.swift", done.stdout)
        self.assertNotIn(
            "packages", done.stdout)

    def test_template_checks_packages(self):
        done, calls = self.run_in(
            TEMPLATE, "package helper")
        self.assertEqual(done.returncode, 1)
        self.assertEqual(len(calls), 1)

    def test_template_passes(self):
        done, calls = self.run_in(
            TEMPLATE, "helper")
        self.assertEqual(done.returncode, 0)
        self.assertEqual(len(calls), 3)

    def test_exclude_stops_working(self):
        done, _ = self.run_in(
            TEMPLATE, "helper", "exclude")
        self.assertEqual(done.returncode, 1)
        self.assertIn(
            "would fail", done.stdout)

    def test_nothing_to_leave_out(self):
        done, _ = self.run_in(TEMPLATE, "")
        self.assertEqual(done.returncode, 1)
        self.assertIn(
            "found nothing", done.stdout)


if __name__ == "__main__":
    unittest.main()
