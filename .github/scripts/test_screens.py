"""Cases for the translated screens:
`run-tests.sh test screens`, which draws
every screen in each language the String
Catalog has besides English, and
screens.sh, which decides when Build &
Test does. Runs the scripts themselves
with a stand-in xcodebuild, which draws
as an app's snapshot tests do when they
record: over the English images, failing
with that notice (or, with OWN, where
SCREEN_PREVIEWS says, passing: an app
that saves its own). Shows that the
pictures are collected a language at a
time, the English images put back, and a
language with no picture fails.
"""
import json
import os
import pathlib
import subprocess
import tempfile
import unittest

import test_shards

HERE = pathlib.Path(__file__).parent
SHOTS = "SampleTests/__Snapshots__"

# Notes the plan's language and draws,
# unless EMPTY names it. OTHER adds a
# failure that isn't the recording's.
XCODEBUILD = r"""#!/usr/bin/env bash
plan=""
for arg in "$@"; do
  [ "$plan" != next ] || plan=$arg
  [ "$arg" != -xctestrun ] || plan=next
done
lang=$(sed -n 's/.*(\(.*\)).*/\1/p' "$plan")
echo "$lang" >> "$CALLS/languages"
echo "$TEST_RUNNER_SNAPSHOT_TESTING_RECORD" \
  >> "$CALLS/record"
case " $EMPTY " in
  *" $lang "*) exit 0 ;;
esac
if [ -n "$OWN" ]; then
  out=$TEST_RUNNER_SCREEN_PREVIEWS
  mkdir -p "$out"
  touch "$out/list-$lang-light.png"
  exit 0
fi
shots=SampleTests/__Snapshots__/SnapshotTests
mkdir -p "$shots"
sleep 1
echo "$lang" > "$shots/list-light.png"
echo "$lang" > "$shots/new-light.png"
test="-[SampleTests.SnapshotTests testAll]"
echo "/x/Looks.swift:9: error: $test :" \
  "failed - Record mode is on."
echo "Test Case '$test' failed (1.0 s)."
case "$OTHER" in
  # Another failure in the same test.
  assert)
    echo "/x/Looks.swift:9: error: $test" \
      ": XCTAssertTrue failed" ;;
  # A test that failed with no notice of
  # its own (it crashed).
  silent)
    echo "Test Case '${test/All/Two}'" \
      "failed (0.1 s)." ;;
  # The runner died after one image.
  exit)
    echo "Early unexpected exit," \
      "operation never finished" ;;
esac
if [ "$OTHER" != unfinished ]; then
  echo "Test Suite 'SampleTests.xctest'" \
    "failed at 2027-01-01."
fi
echo "** TEST EXECUTE FAILED **"
exit 65
"""
# macOS's `sed -i ''`, for GNU sed.
SED = r"""#!/usr/bin/env bash
if [ "$1" = -i ] && [ -z "$2" ]; then
  shift 2
  exec /usr/bin/sed -i "$@"
fi
exec /usr/bin/sed "$@"
"""
GIT = """#!/usr/bin/env bash
echo "$*" >> "$CALLS/git"
case "$1" in
  diff) [ -z "$CHANGED" ] ;;
esac
"""


def unit(text):
    return {"stringUnit": {
        "state": "translated",
        "value": text}}


class App(unittest.TestCase):
    """An app with Japanese and Korean (or
    `langs`), its English images and its
    build."""

    def make(self, langs=("ja", "ko"),
             built=("ja", "ko")):
        self.root = \
            tempfile.TemporaryDirectory()
        self.addCleanup(self.root.cleanup)
        root = pathlib.Path(self.root.name)
        self.calls = root / "calls"
        self.work = root / "app"
        tools = root / "bin"
        products = self.work / "build" \
            / "test" / "Build" / "Products"
        source = self.work / "Sample"
        shots = self.work / SHOTS \
            / "SnapshotTests"
        app = products / "Debug-sim" \
            / "Sample.app"
        for folder in (self.calls, tools,
                       source, shots, app):
            folder.mkdir(parents=True)
        for lang in built:
            (app / f"{lang}.lproj").mkdir()
        (shots / "list-light.png") \
            .write_text("en")
        (self.work / SHOTS / "iOS.txt") \
            .write_text("27.0")
        (self.work / "project.yml") \
            .write_text(test_shards.PLAN)
        (products / "a.xctestrun") \
            .write_text("(en) en_US\n")
        catalog = {
            "sourceLanguage": "en",
            "strings": {"Add": {
                "localizations": {
                    lang: unit(lang)
                    for lang in langs}}}}
        (source / "Localizable.xcstrings") \
            .write_text(json.dumps(catalog))
        for name, text in (
                ("xcodebuild", XCODEBUILD),
                ("xcrun", test_shards.XCRUN),
                ("ps", test_shards.PS),
                ("plutil",
                 test_shards.PLUTIL),
                ("sed", SED), ("git", GIT)):
            (tools / name).write_text(text)
            (tools / name).chmod(0o755)
        self.summary = root / "summary"
        path = os.environ["PATH"]
        self.env = dict(
            os.environ, EMPTY="", OWN="",
            OTHER="", CHANGED="",
            CALLS=str(self.calls), NO_PS="",
            NO_ID="", EARLY="",
            GITHUB_STEP_SUMMARY=str(
                self.summary),
            GITHUB_OUTPUT=str(root / "out"),
            PATH=f"{tools}:{path}")

    def run_script(self, *command, **env):
        return subprocess.run(
            [str(HERE / command[0]),
             *command[1:]],
            cwd=self.work,
            env=dict(self.env, **env),
            capture_output=True, text=True)

    def noted(self, name):
        file = self.calls / name
        if not file.exists():
            return []
        return file.read_text().split()

    def pictures(self, lang):
        folder = self.work / "build" \
            / "screens" / lang
        return {p.name: p.read_text()
                for p in folder.glob("*")}

    def english(self):
        folder = self.work / SHOTS
        return {
            str(p.relative_to(folder)):
            p.read_text()
            for p in folder.rglob("*")
            if p.is_file()}


class Screens(App):
    def draw(self, **env):
        return self.run_script(
            "run-tests.sh", "test",
            "screens", **env)

    def test_each_language_is_drawn(self):
        """By recording, with nothing of
        the app's: each language's images
        are its own, and the English ones
        are back as they were."""
        self.make()
        before = self.english()
        done = self.draw()
        self.assertEqual(
            done.returncode, 0,
            done.stdout + done.stderr)
        self.assertEqual(
            self.noted("languages"),
            ["ja", "ko"])
        self.assertEqual(
            self.noted("record"),
            ["all", "all"])
        for lang in ("ja", "ko"):
            self.assertEqual(
                self.pictures(lang),
                {"list-light.png":
                 f"{lang}\n",
                 "new-light.png":
                 f"{lang}\n"})
        self.assertEqual(
            self.english(), before)
        plan = self.work / "build" / "test" \
            / "Build" / "Products" \
            / "a.xctestrun"
        self.assertEqual(
            plan.read_text(), "(en) en_US\n")

    def test_an_app_that_saves_its_own(self):
        """Where SCREEN_PREVIEWS says, with
        its tests passing: those are
        kept."""
        self.make()
        before = self.english()
        done = self.draw(OWN="1")
        self.assertEqual(
            done.returncode, 0,
            done.stdout + done.stderr)
        self.assertEqual(
            list(self.pictures("ko")),
            ["list-ko-light.png"])
        self.assertEqual(
            self.english(), before)

    def test_a_language_without_pictures(
            self):
        """Its tests passed and drew
        nothing: the run fails, though
        the other language drew."""
        self.make()
        done = self.draw(EMPTY="ja")
        self.assertEqual(done.returncode, 1)
        self.assertIn(
            "No ja screens were drawn",
            done.stdout)
        self.assertEqual(
            self.noted("languages"),
            ["ja", "ko"])
        self.assertIn(
            "list-light.png",
            self.pictures("ko"))
        self.assertIn(
            "No screens in ja",
            self.summary.read_text())

    def test_a_language_the_app_lacks(self):
        """The app would show English
        under its name: not drawn, and the
        run fails."""
        self.make(built=("ko",))
        done = self.draw()
        self.assertEqual(done.returncode, 1)
        self.assertIn(
            "no ja.lproj", done.stdout)
        self.assertEqual(
            self.noted("languages"), ["ko"])
        self.assertEqual(
            self.pictures("ja"), {})

    def test_another_failure_stands(self):
        """As for any recording: an image
        drawn doesn't excuse a failure
        that isn't the recording's, a
        test that failed without its
        notice, a runner that died or a
        bundle that never finished. The
        English images are back."""
        for other in ("assert", "silent",
                      "exit", "unfinished"):
            with self.subTest(other):
                self.make()
                before = self.english()
                done = self.draw(OTHER=other)
                self.assertEqual(
                    done.returncode, 65,
                    done.stdout)
                self.assertEqual(
                    self.english(), before)

    def test_english_alone_fails(self):
        self.make(langs=())
        done = self.draw()
        self.assertEqual(done.returncode, 1)
        self.assertIn(
            "No language but English",
            done.stdout)


class When(App):
    """screens.sh: only when someone will
    look."""

    def step(self, event, **env):
        done = self.run_script(
            "screens.sh", EVENT=event,
            BASE="abc123", **env)
        self.assertEqual(
            done.returncode, 0,
            done.stdout + done.stderr)
        return done.stdout

    def test_a_run_started_by_hand(self):
        self.make()
        self.step("workflow_dispatch")
        self.assertEqual(
            self.noted("languages"),
            ["ja", "ko"])
        self.assertIn(
            "screens",
            self.summary.read_text())

    def test_a_pr_changing_the_words(self):
        self.make()
        self.step("pull_request",
                  CHANGED="1")
        self.assertEqual(
            self.noted("languages"),
            ["ja", "ko"])
        self.assertIn(
            "abc123",
            (self.calls / "git").read_text())

    def test_a_pr_leaving_the_words(self):
        self.make()
        out = self.step("pull_request")
        self.assertIn("not drawn", out)
        self.assertEqual(
            self.noted("languages"), [])

    def test_a_push_to_main(self):
        self.make()
        self.step("push")
        self.assertEqual(
            self.noted("languages"), [])

    def test_english_alone(self):
        self.make(langs=())
        out = self.step("workflow_dispatch")
        self.assertIn("English alone", out)
        self.assertEqual(
            self.noted("languages"), [])

    def test_a_failed_drawing_fails(self):
        self.make()
        done = self.run_script(
            "screens.sh",
            EVENT="workflow_dispatch",
            EMPTY="ja")
        self.assertEqual(done.returncode, 1)


if __name__ == "__main__":
    unittest.main()
