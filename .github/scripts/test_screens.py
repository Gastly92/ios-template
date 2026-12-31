"""Cases for `run-tests.sh test screens`,
which draws every screen in each language
the String Catalog has besides English:
runs the script itself with a stand-in
xcodebuild, which saves a picture where
SCREEN_PREVIEWS says for each language
but those in EMPTY. Shows that a language
whose tests pass without a picture fails
the run, even when another's fill the
artifact.
"""
import json
import os
import pathlib
import subprocess
import tempfile
import unittest

import test_shards

HERE = pathlib.Path(__file__).parent

# Notes the plan's language, and saves a
# picture unless EMPTY names it.
XCODEBUILD = r"""#!/usr/bin/env bash
plan=""
for arg in "$@"; do
  [ "$plan" != next ] || plan=$arg
  [ "$arg" != -xctestrun ] || plan=next
done
lang=$(sed -n 's/.*(\(.*\)).*/\1/p' "$plan")
echo "$lang" >> "$CALLS/languages"
case " $EMPTY " in
  *" $lang "*) exit 0 ;;
esac
out=$TEST_RUNNER_SCREEN_PREVIEWS
mkdir -p "$out"
touch "$out/list-$lang-light.png"
"""
# macOS's `sed -i ''`, for GNU sed.
SED = r"""#!/usr/bin/env bash
if [ "$1" = -i ] && [ -z "$2" ]; then
  shift 2
  exec /usr/bin/sed -i "$@"
fi
exec /usr/bin/sed "$@"
"""


def unit(text):
    return {"stringUnit": {
        "state": "translated",
        "value": text}}


class Screens(unittest.TestCase):
    def run_screens(self, empty=""):
        self.root = \
            tempfile.TemporaryDirectory()
        self.addCleanup(self.root.cleanup)
        root = pathlib.Path(self.root.name)
        calls = root / "calls"
        self.work = root / "app"
        tools = root / "bin"
        products = self.work / "build" \
            / "test" / "Build" / "Products"
        source = self.work / "Sample"
        for folder in (calls, tools,
                       products, source):
            folder.mkdir(parents=True)
        (self.work / "project.yml") \
            .write_text(test_shards.PLAN)
        (products / "a.xctestrun") \
            .write_text("(en) en_US\n")
        catalog = {
            "sourceLanguage": "en",
            "strings": {"Add": {
                "localizations": {
                    "ja": unit("追加"),
                    "ko": unit("추가")}}}}
        (source / "Localizable.xcstrings") \
            .write_text(json.dumps(catalog))
        for name, text in (
                ("xcodebuild", XCODEBUILD),
                ("xcrun", test_shards.XCRUN),
                ("ps", test_shards.PS),
                ("plutil",
                 test_shards.PLUTIL),
                ("sed", SED)):
            (tools / name).write_text(text)
            (tools / name).chmod(0o755)
        self.summary = root / "summary"
        path = os.environ["PATH"]
        env = dict(
            os.environ, EMPTY=empty,
            CALLS=str(calls), NO_PS="",
            NO_ID="", EARLY="",
            GITHUB_STEP_SUMMARY=str(
                self.summary),
            GITHUB_OUTPUT=str(root / "out"),
            PATH=f"{tools}:{path}")
        done = subprocess.run(
            [str(HERE / "run-tests.sh"),
             "test", "screens"],
            cwd=self.work, env=env,
            capture_output=True, text=True)
        self.languages = (
            calls / "languages"
        ).read_text().split()
        return done

    def pictures(self, lang):
        folder = self.work / "build" \
            / "screens" / lang
        return sorted(
            p.name for p in folder.glob("*"))

    def test_each_language_is_drawn(self):
        done = self.run_screens()
        self.assertEqual(
            done.returncode, 0,
            done.stdout + done.stderr)
        self.assertEqual(
            self.languages, ["ja", "ko"])
        for lang in ("ja", "ko"):
            self.assertEqual(
                self.pictures(lang),
                [f"list-{lang}-light.png"])
        plan = self.work / "build" / "test" \
            / "Build" / "Products" \
            / "a.xctestrun"
        self.assertEqual(
            plan.read_text(), "(en) en_US\n")

    def test_a_language_without_pictures(
            self):
        """Its tests passed (the app fell
        back to English and compared, or
        saves no pictures): the run fails,
        though the other language drew."""
        done = self.run_screens(empty="ja")
        self.assertEqual(done.returncode, 1)
        self.assertIn(
            "No ja screens were drawn",
            done.stdout)
        self.assertEqual(
            self.languages, ["ja", "ko"])
        self.assertEqual(
            self.pictures("ko"),
            ["list-ko-light.png"])
        self.assertIn(
            "No screens in ja",
            self.summary.read_text())

    def test_old_pictures_do_not_count(self):
        """A picture left from an earlier
        try isn't this run's."""
        done = self.run_screens(empty="ko")
        self.assertEqual(done.returncode, 1)
        self.assertEqual(
            self.pictures("ko"), [])


if __name__ == "__main__":
    unittest.main()
