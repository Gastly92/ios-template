import unittest

from schema import validate

BUNDLE = "org.example.app.schema"
INFO = dict(CFBundleVersion="42",
            CFBundleIdentifier=BUNDLE)
BASE = "com.apple.developer.icloud-"
ENV = BASE + "container-environment"
IDS = BASE + "container-identifiers"
SIGNED = {ENV: "Development",
          IDS: ["iCloud.org.example.app"]}


class Schema(unittest.TestCase):
    def test_valid(self):
        validate(INFO, SIGNED, BUNDLE)

    def test_invalid_version(self):
        with self.assertRaises(ValueError):
            validate(
                dict(INFO,
                     CFBundleVersion=""),
                SIGNED, BUNDLE)

    def test_wrong_environment(self):
        for signed in [
            {**SIGNED, ENV: "Production"},
            {**SIGNED, IDS: []},
        ]:
            with self.assertRaises(
                ValueError):
                validate(INFO, signed,
                         BUNDLE)

    def test_wrong_app(self):
        with self.assertRaises(
                ValueError):
            validate(INFO, SIGNED,
                     "other.schema")
