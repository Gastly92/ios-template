#!/usr/bin/env python3
"""After CI's build: fails when a string the
compiler found to translate isn't in the
String Catalog
(<app>/Localizable.xcstrings), so it
would show in English in every other
language, or when the built app lacks a
language the catalog has.

Xcode adds new strings to the catalog in
its editor; without Xcode here, keys are
added by hand, and a key typed slightly off
(e.g. %@ where the compiler made %lld)
silently isn't used. The compiler's own
list (.stringsdata files, from
SWIFT_EMIT_LOC_STRINGS) is the exact one.
check-strings.py checks the catalog itself
(unused keys, missing translations).

Usage: compiled-strings.py <derived data>
"""
import json
import pathlib
import re
import sys


def app_name():
    """The app's name in project.yml."""
    with open("project.yml") as file:
        for line in file:
            if line.startswith("name:"):
                return line[5:].strip()
    raise SystemExit("project.yml: no name")


NAME = app_name()
CATALOG = f"{NAME}/Localizable.xcstrings"
TARGET = f"{NAME}.build"
APP = f"{NAME}.app"
# A format specifier, or %% (a literal %,
# taken first so it never starts one).
SPEC = re.compile(
    r"%%|%(\d+\$)?[-+ #0]*\d*(\.\d+)?"
    r"(lld|llu|ld|lu|d|i|u|f|lf|@)"
)


def wordy(key):
    """Whether a key has words to translate
    (not just placeholders, like "%lld")."""
    text = SPEC.sub("", key)
    return any(c.isalpha() for c in text)


def in_app(path):
    """Whether a file is the app target's:
    under <project>.build/<configuration>/
    <app>.build. The project's own folder
    has the app's name too, and holds the
    test targets'."""
    parts = path.parts
    return any(
        part == TARGET
        and parts[i - 2].endswith(".build")
        for i, part in enumerate(parts)
        if i >= 2
    )


def compiled(root):
    """Every key the compiler emitted for
    the app target (not the tests)."""
    files = [
        f
        for f in root.rglob("*.stringsdata")
        if in_app(f)
    ]
    if not files:
        sys.exit(f"No .stringsdata files for"
                 f" {TARGET} under {root}")
    keys = {}
    for path in files:
        try:
            text = path.read_text()
            data = json.loads(text)
            tables = data["tables"]
        except (ValueError, KeyError) as err:
            print(text[:500])
            sys.exit(
                f"Can't read {path}: {err}"
            )
        for entry in tables.get(
            "Localizable", []
        ):
            source = pathlib.Path(
                data.get("source", path.name)
            ).name
            keys.setdefault(
                entry["key"], set()
            ).add(source)
    return keys


def main():
    root = pathlib.Path(sys.argv[1])
    catalog = json.loads(
        pathlib.Path(CATALOG).read_text()
    )
    known = catalog["strings"]
    keys = compiled(root)
    missing = sorted(
        k for k in keys
        if k not in known and wordy(k)
    )
    for key in missing:
        where = ", ".join(sorted(keys[key]))
        print(f"Not in {CATALOG}: {key!r}"
              f" ({where})")
    langs = {
        lang
        for entry in known.values()
        for lang in entry.get(
            "localizations", {}
        )
    } - {catalog["sourceLanguage"]}
    apps = [
        a for a in root.rglob(APP)
        if "Products" in a.parts
    ]
    absent = sorted(
        lang for lang in langs
        for app in apps
        if not (app / f"{lang}.lproj")
        .is_dir()
    )
    for lang in absent:
        print(f"{APP} has no {lang}.lproj")
    if not apps:
        print(f"No built {APP} under {root}")
    if missing:
        print("Add each missing key with"
              " its translations, as the"
              " compiler wrote it.")
    if missing or absent or not apps:
        return 1
    names = ", ".join(sorted(langs))
    print(f"All {len(keys)} compiled strings"
          " are in the catalog; the app has"
          f" {names or 'no other language'}"
          " besides English.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
