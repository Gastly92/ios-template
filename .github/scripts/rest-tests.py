#!/usr/bin/env python3
"""Which UI test classes the `rest` shard
would run: those that are neither
LocalizationTests nor named in ui-tests.
run-tests.sh asks after the unit session:
with none, the session has no test, so it
isn't started (it cost about two minutes
to run nothing).

    rest-tests.py <app> [<class> ...]

Run from the app's root. Prints each
class, one a line; nothing means the shard
is proven empty. Skipping a session that
has tests would hide them, so only a
plain layout counts as read, and anything
else is a class (or `?`) and the session
runs:
- The sources are those project.yml lists
  for <app>UITests (folders and files),
  and the Sources of each local package
  it depends on. A source entry with
  options, another kind of dependency, a
  package without a path or a missing
  path is `?`.
- In a Swift file with anything that may
  be a test method (`func test...` with
  no parameter, on one line or several,
  or with syntax this doesn't read),
  every type the file declares or extends
  counts, whichever holds the method.
- A class with a superclass other than
  XCTestCase counts, as it may inherit
  tests.
- A Swift Testing `@Test` or `@Suite`, a
  test method in a file with no type, or
  a source that isn't Swift is `?`.
"""
import pathlib
import re
import sys

CHECK = "LocalizationTests"
TYPE = re.compile(
    r"\b(class|extension|struct|actor|enum)"
    r"\s+`?([\w.]+)`?")
# `class func`, `class var` and the like.
MEMBER = {"func", "var", "let", "subscript",
          "override", "final", "private",
          "public", "internal", "open",
          "fileprivate", "static"}
TEST = re.compile(r"\bfunc\s+`?test\w*`?")
MACRO = re.compile(r"@(Test|Suite)\b")
COMMENT = re.compile(
    r"/\*.*?\*/|//[^\n]*", re.S)
OTHER = {".m", ".mm", ".c", ".cpp", ".h"}


def may_be_test(text, end):
    """Whether the method whose name ends
    at `end` may take no parameter."""
    rest = text[end:].lstrip()
    if not rest.startswith("("):
        return True
    close = rest.find(")")
    if close < 0:
        return True
    inside = COMMENT.sub("", rest[1:close])
    # A parameter has a colon.
    return ":" not in inside


def swift(text):
    """The types of one Swift file that
    may hold or inherit tests."""
    found = set()
    if MACRO.search(text):
        found.add("?")
    names = set()
    for kind in TYPE.finditer(text):
        sort, name = kind.groups()
        if name in MEMBER:
            continue
        names.add(name)
        # Up to the body: the parents.
        head = text[kind.end():].split(
            "{")[0]
        if sort == "class" and ":" in head:
            parent = re.match(
                r"\s*([\w.]+)",
                head.split(":", 1)[1])
            direct = parent and parent.group(
                1) == "XCTestCase"
            if not direct:
                found.add(name)
    tests = any(
        may_be_test(text, test.end())
        for test in TEST.finditer(text))
    if tests:
        found |= names or {"?"}
    return found


def scan(path):
    """Every type under a folder or in a
    file that may hold tests."""
    path = pathlib.Path(path)
    if path.is_file():
        files = [path]
    elif path.is_dir():
        files = sorted(path.rglob("*"))
    else:
        return {"?"}
    found = set()
    for file in files:
        if file.suffix in OTHER:
            found.add("?")
        if file.suffix != ".swift" \
                or not file.is_file():
            continue
        found |= swift(file.read_text(
            encoding="utf-8"))
    return found


def lines(text):
    """project.yml's lines as (indent,
    text), without comments or blanks."""
    for line in text.splitlines():
        code = re.sub(r"(^|\s)#.*", "", line)
        if code.strip():
            indent = len(code) \
                - len(code.lstrip())
            yield indent, code.strip()


def block(rows, start):
    """The rows nested under row `start`."""
    depth = rows[start][0]
    end = start + 1
    while end < len(rows) \
            and rows[end][0] > depth:
        end += 1
    return rows[start + 1:end]


def child(rows, key):
    """The rows under `key:` among rows of
    one level, or None."""
    if not rows:
        return None
    level = rows[0][0]
    for index, (indent, text) in \
            enumerate(rows):
        if indent == level \
                and text == f"{key}:":
            return block(rows, index)
    return None


def items(rows):
    """A YAML list's items, each as its
    own lines."""
    found = []
    for indent, text in rows:
        if indent == rows[0][0]:
            if not text.startswith("- "):
                return None
            found.append([text[2:].strip()])
        else:
            found[-1].append(text)
    return found


def sources(app, plan):
    """The paths compiled into the UI
    tests and its local packages'
    Sources; None in a list for what
    can't be read."""
    rows = list(lines(plan))
    targets = child(rows, "targets")
    target = child(
        targets, f"{app}UITests")
    listed = items(
        child(target, "sources") or [])
    if not listed:
        return [None]
    paths = []
    for item in listed:
        text = " ".join(item)
        if text.startswith("path:"):
            text = text[5:].strip()
        plain = re.fullmatch(
            r"[\w./-]+", text)
        paths.append(text if plain else None)
    packages = child(rows, "packages") or []
    needs = items(
        child(target, "dependencies") or [])
    for item in needs or []:
        name = item[0]
        if name.startswith("target:"):
            continue
        if not name.startswith("package:"):
            paths.append(None)
            continue
        name = name[8:].strip()
        about = child(packages, name) or []
        where = [
            text[5:].strip()
            for _, text in about
            if text.startswith("path:")]
        paths.append(
            where[0] + "/Sources"
            if where else None)
    return paths


def rest(app, heavy, root="."):
    root = pathlib.Path(root)
    plan = root / "project.yml"
    if not plan.is_file():
        return ["?"]
    found = set()
    for path in sources(
            app, plan.read_text(
                encoding="utf-8")):
        found |= {"?"} if path is None \
            else scan(root / path)
    return sorted(
        found - {CHECK} - set(heavy))


if __name__ == "__main__":
    print(*rest(sys.argv[1], sys.argv[2:]),
          sep="\n", end="")
