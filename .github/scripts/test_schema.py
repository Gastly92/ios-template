import unittest

from schema import metadata

BUNDLE = "org.example.app.schema"
INFO = dict(CFBundleVersion="42",
            CFBundleIdentifier=BUNDLE)
BASE = "com.apple.developer.icloud-"
ENV = BASE + "container-environment"
IDS = BASE + "container-identifiers"
SIGNED = {ENV: "Development",
          IDS: ["iCloud.org.example.app"]}


class Schema(unittest.TestCase):
    def test_release(self):
        self.assertEqual(metadata(
            INFO, SIGNED, BUNDLE, "12-1"
        ), dict(bundle=BUNDLE, version="42",
                asset="schema-12-1.ipa"))

    def test_wrong_environment(self):
        for signed in [
            {**SIGNED, ENV: "Production"},
            {**SIGNED, IDS: []},
        ]:
            with self.assertRaises(
                ValueError):
                metadata(INFO, signed,
                         BUNDLE, "12-1")

    def test_wrong_app(self):
        with self.assertRaises(
                ValueError):
            metadata(INFO, SIGNED,
                     "other.schema", "12-1")
