"""Cases for app-upload.yml's "Template
version" step: the release a caller pins
app-upload.yml to. Runs the step itself
(Ruby reads it from the workflow) on
callers written here.
"""
import os
import pathlib
import subprocess
import tempfile
import unittest

HERE = pathlib.Path(__file__).parent
WORKFLOW = HERE.parent / "workflows" \
    / "app-upload.yml"
PIN = "Gastly92/ios-template/.github" \
    "/workflows/app-upload.yml"

# The step's script, read as YAML.
STEP = subprocess.run(
    ["ruby", "-ryaml", "-e", """
      file = YAML.safe_load(
        File.read(ARGV[0]), aliases: true)
      steps = file["jobs"]["upload"]["steps"]
      step = steps.find do |s|
        s["name"] == "Template version"
      end
      print step["run"]
    """, str(WORKFLOW)],
    capture_output=True, text=True,
    check=True,
).stdout


def lookup(caller):
    """The step's output for a caller (its
    ref, or None) and its exit code."""
    with tempfile.TemporaryDirectory() as d:
        root = pathlib.Path(d)
        path = ".github/workflows/tf.yml"
        (root / path).parent.mkdir(
            parents=True)
        (root / path).write_text(caller)
        out = root / "out"
        out.write_text("")
        env = dict(
            os.environ,
            GITHUB_WORKFLOW_REF=f"o/r/{path}@x",
            GITHUB_REPOSITORY="o/r",
            GITHUB_OUTPUT=str(out),
            SHA="abc123",
        )
        done = subprocess.run(
            ["bash", "-e", "-c", STEP],
            cwd=root, env=env,
            capture_output=True, text=True,
        )
        text = out.read_text().strip()
        ref = text.removeprefix("ref=")
        return ref or None, done.returncode


def job(uses, name="upload"):
    return f"  {name}:\n    uses: {uses}\n"


HEAD = "on: workflow_dispatch\njobs:\n"


class Lookup(unittest.TestCase):
    def test_pinned(self):
        self.assertEqual(lookup(
            HEAD + job(f"{PIN}@v1.0.0")),
            ("v1.0.0", 0))

    def test_comment_and_quotes(self):
        caller = HEAD + (
            "  upload:\n"
            f"    # was {PIN}@v1\n"
            f'    uses: "{PIN}@v2"\n')
        self.assertEqual(
            lookup(caller), ("v2", 0))

    def test_aliases(self):
        caller = HEAD + (
            "  check:\n"
            "    runs-on: &os macos-26\n"
            "    steps: [{run: 'true'}]\n"
            "  other:\n"
            "    runs-on: *os\n"
            "    steps: [{run: 'true'}]\n"
        ) + job(f"{PIN}@v1.0.0")
        self.assertEqual(
            lookup(caller), ("v1.0.0", 0))

    def test_template_itself(self):
        local = "./.github/workflows" \
            "/app-upload.yml"
        self.assertEqual(lookup(
            HEAD + job(local)),
            ("abc123", 0))

    def test_not_called(self):
        other = "./.github/workflows/x.yml"
        ref, code = lookup(HEAD + job(other))
        self.assertIsNone(ref)
        self.assertNotEqual(code, 0)

    def test_two_versions(self):
        ref, code = lookup(
            HEAD + job(f"{PIN}@v1", "a")
            + job(f"{PIN}@v2", "b"))
        self.assertIsNone(ref)
        self.assertNotEqual(code, 0)


if __name__ == "__main__":
    unittest.main()
