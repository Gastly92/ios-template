import unittest

from schema import validate

BUNDLE = "org.example.app.schema"
INFO = dict(CFBundleVersion="42",
            CFBundleIdentifier=BUNDLE)
BASE = "com.apple.developer.icloud-"
ENV = BASE + "container-environment"
IDS = BASE + "container-identifiers"
ID = "iCloud.org.example.app"
SIGNED = {ENV: "Development",
          IDS: [ID]}


class Schema(unittest.TestCase):
    def test_valid(self):
        validate(INFO, SIGNED, BUNDLE, ID)

    def test_wrong_container(self):
        other = "iCloud.org.example.app2"
        for ids in [[other], other, ID]:
            signed = {**SIGNED, IDS: ids}
            with self.assertRaisesRegex(
                ValueError, "Missing"
            ):
                validate(INFO, signed,
                         BUNDLE, ID)

    def test_multiple_containers(self):
        signed = {**SIGNED, IDS: [
            "iCloud.org.example.other", ID]}
        validate(INFO, signed, BUNDLE, ID)

    def test_invalid_version(self):
        with self.assertRaises(ValueError):
            validate(
                dict(INFO,
                     CFBundleVersion=""),
                SIGNED, BUNDLE, ID)

    def test_wrong_environment(self):
        for signed in [
            {**SIGNED, ENV: "Production"},
            {**SIGNED, IDS: []},
        ]:
            with self.assertRaises(
                ValueError):
                validate(INFO, signed,
                         BUNDLE, ID)

    def test_wrong_app(self):
        with self.assertRaises(
                ValueError):
            validate(INFO, SIGNED,
                     "other.schema", ID)
