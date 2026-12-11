"""Cases for check-strings.py and
compiled-strings.py, run by CI's String
catalog job:
  python3 -m unittest discover \
    -s .github/scripts -p 'test_*.py'
"""
import importlib.util
import pathlib
import unittest

HERE = pathlib.Path(__file__).parent


def load(name):
    """A script, imported as a module (its
    name has a hyphen)."""
    path = HERE / f"{name}.py"
    util = importlib.util
    spec = util.spec_from_file_location(
        name.replace("-", "_"), path
    )
    module = importlib.util.module_from_spec(
        spec
    )
    spec.loader.exec_module(module)
    return module


strings = load("check-strings")


def unit(value):
    return {"state": "translated",
            "value": value}


class Placeholders(unittest.TestCase):
    def check(self, key, value,
              varied=False):
        units = [(unit(value), varied)]
        return not strings.problems(
            key, "ko", units)

    def test_same_order(self):
        self.assertTrue(self.check(
            "Count %lld by %@", "%lld %@"))

    def test_reordered_by_position(self):
        self.assertTrue(self.check(
            "Count %lld by %@",
            "%2$@ %1$lld"))

    def test_swapped_types(self):
        self.assertFalse(self.check(
            "Count %lld by %@", "%@ %lld"))

    def test_missing_argument(self):
        self.assertFalse(self.check(
            "One %@", "%2$@"))

    def test_plain_text_drops_one(self):
        self.assertFalse(self.check(
            "%lld items", "Ein Element"))

    def test_plural_form_drops_one(self):
        self.assertTrue(self.check(
            "%lld items", "Ein Element",
            varied=True))

    def test_plural_form_other_type(self):
        self.assertFalse(self.check(
            "%lld items", "%@ items",
            varied=True))

    def test_literal_percent(self):
        self.assertTrue(self.check(
            "Progress: %lld%% done",
            "진행률: %lld%% 완료"))

    def test_literal_percent_type(self):
        self.assertFalse(self.check(
            "Progress: %lld%% done",
            "진행률: %@%% 완료"))


class Keys(unittest.TestCase):
    def test_literal_percent_key(self):
        self.assertEqual(
            strings.key_text("%lld%% done"),
            strings.SLOT + "% done")

    def test_skips_no_translate(self):
        keys = {
            "Brand": {
                "shouldTranslate": False},
            "Hello": {"localizations": {
                "ko": {"stringUnit":
                       unit("안녕")}}},
            "Bye": {},
        }
        langs, found = strings.untranslated(
            keys, "en")
        self.assertEqual(langs, ["ko"])
        self.assertEqual(found, [
            "No ko translation: 'Bye'"])


class Extensions(unittest.TestCase):
    def test_finds_extension_targets(self):
        text = "\n".join([
            "name: Sample",
            "options:",
            "  deploymentTarget:",
            "    iOS: \"17.0\"",
            "targets:",
            "  Sample:",
            "    type: application",
            "  SampleWidget:",
            "    type: app-extension",
            "  SampleTests:",
            "    type: bundle.unit-test",
        ])
        self.assertEqual(
            strings.extensions(text),
            ["SampleWidget"])

    def test_none(self):
        self.assertEqual(
            strings.extensions("name: A"),
            [])


if __name__ == "__main__":
    unittest.main()
