"""Cases for tag-build.sh, which tags the
commit a build was uploaded from, and for
app-upload.yml's steps around it. Runs
the script with a stand-in gh that notes
its calls and answers as GH says.
"""
import json
import os
import pathlib
import subprocess
import tempfile
import unittest

HERE = pathlib.Path(__file__).parent
SCRIPT = HERE / "tag-build.sh"
WORKFLOW = HERE.parent / "workflows" \
    / "app-upload.yml"
SHA = "abc123"
TAG = "v0.4.6-build12"
# The upload job's steps, by name.
READ = """
  file = YAML.safe_load(
    File.read(ARGV[0]), aliases: true)
  print JSON.generate(
    file["jobs"]["upload"]["steps"])
"""
STEPS = {
    step.get("name"): step
    for step in json.loads(subprocess.run(
        ["ruby", "-ryaml", "-rjson",
         "-e", READ, str(WORKFLOW)],
        capture_output=True, text=True,
        check=True,
    ).stdout)}
# GH: `refused` (no tag made), `there`
# (the tag exists, on THERE), or made.
GH = """#!/bin/sh
echo "$*" >> "$CALLS"
case "$*" in
  *"-f ref="*)
    if [ -n "$GH" ]; then
      echo "refusing to allow a GitHub" \\
        "App" >&2
      exit 1
    fi ;;
  *"/git/ref/tags/"*)
    if [ "$GH" != there ]; then exit 1; fi
    echo "$THERE" ;;
esac
"""
PLAN = """settings:
  base:
    MARKETING_VERSION: "0.4.6"
"""


def run(gh="", there=SHA):
    """The script's result, what it left
    for the summary, and gh's calls."""
    with tempfile.TemporaryDirectory() as d:
        root = pathlib.Path(d)
        tools = root / "bin"
        tools.mkdir()
        (tools / "gh").write_text(GH)
        (tools / "gh").chmod(0o755)
        (root / "project.yml").write_text(
            PLAN)
        calls = root / "calls"
        calls.touch()
        env = root / "env"
        env.touch()
        path = os.environ["PATH"]
        done = subprocess.run(
            [str(SCRIPT)], cwd=root,
            env=dict(
                os.environ, GH=gh,
                THERE=there,
                CALLS=str(calls),
                PATH=f"{tools}:{path}",
                GITHUB_ENV=str(env),
                GITHUB_REPOSITORY="o/app",
                GITHUB_RUN_NUMBER="12",
                GITHUB_SHA=SHA,
                GH_TOKEN="t"),
            capture_output=True, text=True)
        left = dict(
            line.split("=", 1) for line
            in env.read_text().split())
        return done, left, calls.read_text()


class Tag(unittest.TestCase):
    def test_made_with_the_api(self):
        done, left, calls = run()
        self.assertEqual(
            done.returncode, 0, done.stderr)
        self.assertEqual(
            left, {"TAG": TAG,
                   "TAGGED": "true"})
        self.assertEqual(
            calls.strip(),
            "api repos/o/app/git/refs"
            f" -f ref=refs/tags/{TAG}"
            f" -f sha={SHA}")
        self.assertNotIn(
            "::warning::", done.stdout)

    def test_refused_passes_untagged(self):
        """The build is uploaded: a red
        job would invite a second upload
        of the same build number."""
        done, left, _ = run(gh="refused")
        self.assertEqual(
            done.returncode, 0, done.stderr)
        self.assertEqual(
            left, {"TAG": TAG,
                   "TAGGED": "false"})
        self.assertIn(
            "::warning::", done.stdout)
        self.assertIn(TAG, done.stdout)
        self.assertIn(
            "refusing to allow",
            done.stdout)

    def test_already_there(self):
        """The job run again after the
        tag was made."""
        _, left, _ = run(gh="there")
        self.assertEqual(
            left["TAGGED"], "true")

    def test_there_on_another_commit(self):
        done, left, _ = run(
            gh="there", there="other")
        self.assertEqual(done.returncode, 0)
        self.assertEqual(
            left["TAGGED"], "false")
        self.assertIn(
            "::warning::", done.stdout)


class Steps(unittest.TestCase):
    def test_no_push(self):
        """A pushed tag is refused when a
        workflow file changed since the
        last one."""
        step = STEPS["Tag the build"]
        self.assertNotIn(
            "git ", step["run"])
        self.assertNotIn(
            "git push", SCRIPT.read_text()
            .replace("`git push`", ""))
        self.assertIn(
            "tag-build.sh", step["run"])
        self.assertEqual(
            step["env"]["GH_TOKEN"],
            "${{ github.token }}")
        self.assertEqual(
            step["if"], "inputs.upload")

    def test_summary(self):
        script = STEPS["Summary"]["run"]
        for tagged, want in (
                ("true", f"Tagged {TAG}."),
                ("false", "**Not tagged")):
            with tempfile.NamedTemporaryFile(
                    "r") as out:
                env = dict(
                    os.environ, TAG=TAG,
                    TAGGED=tagged,
                    GITHUB_SHA=SHA,
                    GITHUB_RUN_NUMBER="12",
                    GITHUB_STEP_SUMMARY=out
                    .name)
                subprocess.run(
                    ["bash", "-e", "-c",
                     script],
                    check=True, env=env)
                text = out.read()
            self.assertIn(want, text)
            self.assertIn(
                "Uploaded build 12", text)
            if tagged == "false":
                self.assertIn(TAG, text)
                self.assertIn(SHA, text)


if __name__ == "__main__":
    unittest.main()
