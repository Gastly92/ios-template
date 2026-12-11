#!/usr/bin/env python3
"""Coverage for app extensions (e.g. a
widget), run by coverage.sh when
project.yml has any:
  extension-coverage.py <report.json>
    <app> <extension>...
An extension's code can't run in tests (it
runs in its own process), so:
- a file also compiled into the app is
  counted there (the app is gated at 100%);
- any other file must be covered, or be
  listed in .github/untested.txt by its
  path from the repo's root, with why (e.g.
  the widget's @main entry);
- each extension must be in the report
  (the scheme's coverageTargets), so none
  is skipped unseen.
Fails on anything else, and on list
entries that are covered or gone.
"""
import json
import os
import pathlib
import sys

LIST = pathlib.Path(".github/untested.txt")


def listed(text):
    """Paths in untested.txt, from the
    repo's root: one a line, # starting a
    comment."""
    names = set()
    for line in text.splitlines():
        line = line.split("#", 1)[0].strip()
        if line:
            names.add(line)
    return names


def files(report, target):
    """The target's files, or None when
    the report lacks it."""
    for each in report.get("targets", []):
        if each.get("name") == target:
            return each.get("files", [])
    return None


def check(report, app, extensions, names,
          root="."):
    """Problems, and the files let through
    by the list. Report paths are absolute;
    the list's are from `root`, the repo's
    root."""
    problems = []
    allowed = []
    shared = {
        f["path"]
        for f in files(report, f"{app}.app")
        or []
    }
    seen = set()
    for ext in extensions:
        found = files(report, f"{ext}.appex")
        if found is None:
            problems.append(
                f"{ext}.appex isn't in the"
                " coverage report: add it"
                " to the scheme's"
                " coverageTargets in"
                " project.yml."
            )
            continue
        for file in found:
            if file["path"] in shared:
                continue
            name = os.path.relpath(
                file["path"], root
            )
            left = (file["executableLines"]
                    - file["coveredLines"])
            if left <= 0:
                continue
            if name in names:
                seen.add(name)
                allowed.append(
                    f"{ext}: {name}"
                )
                continue
            problems.append(
                f"{ext}: {name} has {left}"
                " untested lines. Compile"
                " it into the app too,"
                " where tests run it, or"
                f" list it in {LIST} with"
                " why."
            )
    for name in sorted(names - seen):
        problems.append(
            f"{LIST} lists {name}, but no"
            " extension has it untested:"
            " remove it."
        )
    return problems, allowed


def main(args):
    report_path, app, *extensions = args
    report = json.loads(
        pathlib.Path(report_path).read_text()
    )
    text = LIST.read_text() \
        if LIST.exists() else ""
    problems, allowed = check(
        report, app, extensions, listed(text)
    )
    for entry in allowed:
        print(f"Untested by design: {entry}")
    for problem in problems:
        print(f"::error::{problem}")
    if not problems:
        print("Extensions: every line is"
              " tested or listed.")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
