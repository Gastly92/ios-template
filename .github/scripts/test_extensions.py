"""Cases for extension-coverage.py (the
coverage policy for app extensions) and
app-groups.py (extensions use only the
app's App Groups), run by CI's String
catalog job with the other test_*.py.
"""
import importlib.util
import pathlib
import plistlib
import tempfile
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
    module = util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


cover = load("extension-coverage")
groups = load("app-groups")


def file(path, covered, total):
    """A file entry as xccov reports it."""
    return {
        "path": path,
        "name": pathlib.Path(path).name,
        "coveredLines": covered,
        "executableLines": total,
    }


def report(app=(), widget=None):
    """A report with the app target and,
    unless None, a Widget extension."""
    targets = [
        {"name": "App.app", "files": app}
    ]
    if widget is not None:
        targets.append({
            "name": "Widget.appex",
            "files": widget,
        })
    return {"targets": targets}


SHARED = "/r/App/Widget/Feed.swift"
ENTRY = "/r/Widget/Widget.swift"
NAME = "Widget/Widget.swift"


class ExtensionCoverage(unittest.TestCase):
    def check(self, data, names=(),
              extensions=("Widget",)):
        return cover.check(
            data, "App", list(extensions),
            set(names), root="/r",
        )

    def test_same_name_listed_once(self):
        # Two extensions with a Widget.swift:
        # listing one leaves the other gated.
        data = report(
            widget=[file(ENTRY, 0, 4)]
        )
        data["targets"].append({
            "name": "Other.appex",
            "files": [
                file("/r/Other/Widget.swift",
                     0, 3)
            ],
        })
        found, allowed = self.check(
            data, [NAME],
            extensions=("Widget", "Other"),
        )
        self.assertEqual(
            allowed, [f"Widget: {NAME}"]
        )
        self.assertEqual(len(found), 1)
        self.assertIn(
            "Other/Widget.swift", found[0]
        )

    def test_shared_files_count_in_app(self):
        # Untested in the extension, but the
        # app (gated) compiles it too.
        data = report(
            app=[file(SHARED, 9, 9)],
            widget=[file(SHARED, 0, 9)],
        )
        self.assertEqual(
            self.check(data), ([], [])
        )

    def test_own_untested_file_fails(self):
        data = report(
            widget=[file(ENTRY, 0, 4)]
        )
        found, _ = self.check(data)
        self.assertEqual(len(found), 1)
        self.assertIn(NAME, found[0])
        self.assertIn("4 untested", found[0])

    def test_listed_file_passes(self):
        data = report(
            widget=[file(ENTRY, 0, 4)]
        )
        self.assertEqual(
            self.check(data, [NAME]),
            ([], [f"Widget: {NAME}"]),
        )

    def test_covered_own_file_passes(self):
        data = report(
            widget=[file(ENTRY, 4, 4)]
        )
        self.assertEqual(
            self.check(data), ([], [])
        )

    def test_stale_entry_fails(self):
        data = report(
            widget=[file(ENTRY, 4, 4)]
        )
        found, _ = self.check(
            data, [NAME, "Gone.swift"]
        )
        self.assertEqual(len(found), 2)
        for each in found:
            self.assertIn("remove it", each)

    def test_missing_extension_fails(self):
        found, _ = self.check(report())
        self.assertEqual(len(found), 1)
        self.assertIn(
            "coverageTargets", found[0]
        )

    def test_list_reading(self):
        text = (
            "# Why: WidgetKit runs it.\n"
            f"{NAME}  # the @main entry\n"
            "\n"
        )
        self.assertEqual(
            cover.listed(text), {NAME}
        )


KEY = groups.KEY


def ents(*names):
    """Entitlements with these App Groups."""
    return {KEY: list(names)}


class AppGroups(unittest.TestCase):
    def test_shared_group_passes(self):
        found = groups.problems(
            ents("group.a"),
            {"Widget": ents("group.a")},
        )
        self.assertEqual(found, [])

    def test_group_the_app_lacks_fails(self):
        found = groups.problems(
            ents("group.a"),
            {"Widget": ents("group.b")},
        )
        self.assertEqual(len(found), 1)
        self.assertIn("group.b", found[0])

    def test_extension_without_groups(self):
        # Nothing to share, nothing to match.
        found = groups.problems(
            {}, {"Widget": {}}
        )
        self.assertEqual(found, [])

    def test_reads_empty_and_signed(self):
        temp = tempfile.TemporaryDirectory()
        with temp as d:
            empty = pathlib.Path(d) / "empty"
            empty.write_bytes(b"")
            full = pathlib.Path(d) / "full"
            full.write_bytes(
                plistlib.dumps(ents("group.a"))
            )
            self.assertEqual(
                groups.read(empty), {}
            )
            ok = groups.main(
                [str(full), f"W={full}"]
            )
            self.assertEqual(ok, 0)
            bad = groups.main(
                [str(empty), f"W={full}"]
            )
            self.assertEqual(bad, 1)


if __name__ == "__main__":
    unittest.main()
