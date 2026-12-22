#!/usr/bin/env python3
"""Which UI test classes the `rest` shard
would run: those in the UI test folder
that are neither LocalizationTests nor
named in ui-tests. run-tests.sh asks after
the unit session: with none, the session
has no test, so it isn't started (it
cost about two minutes to run nothing).

    rest-tests.py <folder> [<class> ...]

Prints each class, one a line; nothing
means the shard is proven empty. Read from
the Swift source, and when in doubt a
class counts, so the session runs:
- a type with a test method (`func
  test...()`, no parameters), in its body
  or an extension;
- a class with a superclass other than
  XCTestCase, as it may inherit tests;
- `?` for what can't be read: a Swift
  Testing `@Test` or `@Suite`, a test
  method outside any type, a source file
  that isn't Swift, or no folder.
"""
import pathlib
import re
import sys

CHECK = "LocalizationTests"
TYPE = re.compile(
    r"^\s*(?:@\w+(?:\([^)]*\))?\s+)*"
    r"(?:(?:final|open|public|internal"
    r"|private|fileprivate)\s+)*"
    r"(class|extension|struct|actor|enum)"
    r"\s+(\w+)\s*(?::\s*([\w.]+))?")
TEST = re.compile(
    r"\bfunc\s+test\w*\s*\(\s*\)")
MACRO = re.compile(r"@(Test|Suite)\b")
OTHER = {".m", ".mm", ".c", ".cpp"}


def classes(folder):
    """Every type that may hold tests."""
    found = set()
    root = pathlib.Path(folder)
    if not root.is_dir():
        return {"?"}
    for path in sorted(root.rglob("*")):
        if path.suffix in OTHER:
            found.add("?")
        if path.suffix != ".swift":
            continue
        current = "?"
        for line in path.read_text(
                encoding="utf-8").splitlines():
            code = line.split("//")[0]
            if MACRO.search(code):
                found.add("?")
            kind = TYPE.match(code)
            if kind:
                sort, current, parent = \
                    kind.groups()
                inherits = sort == "class" \
                    and parent not in (
                        None, "XCTestCase")
                if inherits:
                    found.add(current)
            if TEST.search(code):
                found.add(current)
    return found


def rest(folder, heavy):
    return sorted(
        classes(folder) - {CHECK}
        - set(heavy))


if __name__ == "__main__":
    print(*rest(sys.argv[1], sys.argv[2:]),
          sep="\n", end="")
