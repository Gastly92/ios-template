#!/usr/bin/env python3
"""Fails when the String Catalog
(<app>/Localizable.xcstrings) has a key
no Swift code uses any more, so leftover
entries (and their translations) don't pile
up, or a key lacks a translation into any
language the catalog has (e.g. Korean).
Without Xcode here nothing marks keys stale
or untranslated, so this checks by hand.
(compiled-strings.py, after CI's build,
checks every key the compiler found is in
the catalog.)

A key is used when some string literal in
<app>/ (or an app extension's folder, named
after its target, which shares the
catalog) reads the same once each
interpolation, like "\\(days) days", and
each format specifier in the key, like
"%lld days", count as one placeholder.
Multi-line literals are joined the way Swift
joins them.
"""
import glob
import json
import os
import re
import sys

SLOT = "\0"
# A format specifier, or %% (a literal %,
# taken first so it never starts one).
SPEC = re.compile(
    r"%%|%(\d+\$)?[-+ #0]*\d*(\.\d+)?"
    r"(lld|llu|ld|lu|d|i|u|f|lf|@)"
)
ESCAPES = {"n": "\n", "t": "\t", "r": "\r",
           "0": "\0", '"': '"', "'": "'",
           "\\": "\\"}


def skip_interpolation(src, i):
    """Index just past the `)` closing an
    interpolation whose `(` is at i - 1."""
    depth = 1
    while depth:
        c = src[i]
        if c == '"':
            _, i = literal(src, i)
            continue
        depth += {"(": 1, ")": -1}.get(c, 0)
        i += 1
    return i


def body(src, i, end):
    """Reads literal text from i up to the
    `end` delimiter; returns (text, index
    past the delimiter)."""
    out = []
    while not src.startswith(end, i):
        c = src[i]
        if c != "\\":
            out.append(c)
            i += 1
            continue
        nxt = src[i + 1]
        if nxt == "(":
            out.append(SLOT)
            i = skip_interpolation(
                src, i + 2)
        elif nxt == "\n":
            # Line continuation: no newline,
            # and the next line's indent is
            # stripped later.
            out.append("\\\n")
            i += 2
        elif nxt == "u":
            close = src.index("}", i)
            code = src[i + 3:close]
            out.append(chr(int(code, 16)))
            i = close + 1
        else:
            out.append(ESCAPES.get(nxt, nxt))
            i += 2
    return "".join(out), i + len(end)


def multiline(text):
    """Swift's rules for a `\"\"\"` literal:
    drop the first newline and the closing
    line, strip the closing line's indent,
    join `\\`-ended lines."""
    lines = text.split("\n")
    indent = lines[-1]
    kept = []
    for line in lines[1:-1]:
        if line.startswith(indent):
            line = line[len(indent):]
        kept.append(line)
    joined = "\n".join(kept)
    return joined.replace("\\\n", "")


def literal(src, i):
    """Reads the literal starting at i (a
    `"`); returns (text, index after it)."""
    if src.startswith('"""', i):
        text, i = body(src, i + 3, '"""')
        return multiline(text), i
    return body(src, i + 1, '"')


def literals(src):
    """Every string literal in Swift source,
    skipping comments."""
    found = []
    i = 0
    while i < len(src):
        if src.startswith("//", i):
            i = src.find("\n", i)
            if i < 0:
                break
        elif src.startswith("/*", i):
            i = src.index("*/", i) + 2
        elif src[i] == '"':
            text, i = literal(src, i)
            found.append(text)
        else:
            i += 1
    return found


def key_text(key):
    """A catalog key as code would write it:
    specifiers become placeholders."""
    return SPEC.sub(
        lambda m: "%" if m.group(0) == "%%"
        else SLOT,
        key,
    )


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def leaves(loc, varied=False):
    """Each text of one language's entry,
    with whether it's one of several forms
    (e.g. plural): its string, or each
    form's."""
    if "stringUnit" in loc:
        return [(loc["stringUnit"], varied)]
    found = []
    for forms in loc.get(
        "variations", {}
    ).values():
        for form in forms.values():
            found += leaves(form, True)
    return found


def specs(text):
    """Each argument a text's placeholders
    read, by position, and as what type.
    One without a position (%@) takes the
    next; a translation may reorder them
    with positions (%2$@ before %1$lld)."""
    found = {}
    after = 0
    for match in SPEC.finditer(text):
        kind = match.group(3)
        if not kind:
            continue
        if match.group(1):
            at = int(match.group(1)[:-1])
        else:
            after += 1
            at = after
        # Read as two types: never matches.
        if found.setdefault(at, kind) \
                != kind:
            found[at] = None
    return found


def matches(value, key, varied):
    """Whether a translation reads the
    key's arguments: the same ones, as the
    same types. One form of several (e.g.
    plural "one") may leave some out."""
    want = specs(key)
    have = specs(value)
    if any(want.get(at) != kind or not kind
           for at, kind in have.items()):
        return False
    same = have.keys() == want.keys()
    return varied or same


def problems(key, lang, units):
    """What's wrong with one language's
    texts for `key`, if anything."""
    if not units:
        return [f"No {lang} translation:"
                f" {key!r}"]
    found = []
    for unit, varied in units:
        value = unit.get("value", "")
        if unit.get("state") \
                != "translated":
            found.append(
                f"{lang} not marked"
                f" translated: {key!r}")
        elif not matches(value, key, varied):
            found.append(
                f"{lang} placeholders"
                f" differ: {key!r} ->"
                f" {value!r}")
    return found


def untranslated(keys, source):
    """Problems with each key's
    translations: missing, not marked
    translated, or placeholders that don't
    match the key's. Keys without words
    (e.g. "%lld"), and keys marked not to
    translate (a brand name), need none."""
    langs = sorted({
        lang
        for entry in keys.values()
        for lang in entry.get(
            "localizations", {}
        )
    } - {source})
    found = []
    for key, entry in keys.items():
        words = SPEC.sub("", key)
        if not any(map(str.isalpha, words)):
            continue
        if entry.get(
            "shouldTranslate"
        ) is False:
            continue
        locs = entry.get("localizations")
        for lang in langs:
            units = leaves(
                (locs or {}).get(lang, {})
            )
            found += problems(
                key, lang, units
            )
    return langs, found


def app_name():
    """The app's name in project.yml."""
    lines = read("project.yml").split("\n")
    for line in lines:
        if line.startswith("name:"):
            return line[5:].strip()
    raise SystemExit("project.yml: no name")


KIND = "type: app-extension"


def extensions(text):
    """The app-extension targets in
    project.yml's text (each in a folder of
    its own name)."""
    found = []
    name = None
    for line in text.split("\n"):
        if re.fullmatch(r"  (\w+):", line):
            name = line.strip()[:-1]
        elif line.strip() == KIND and \
                line.startswith("    t"):
            found.append(name)
    return found


def main():
    app = app_name()
    strings = f"{app}/Localizable.xcstrings"
    if not os.path.exists(strings):
        print(f"No {strings}.")
        return 0
    used = set()
    folders = [app] + extensions(
        read("project.yml")
    )
    swift = [
        path for folder in folders
        for path in glob.glob(
            f"{folder}/**/*.swift",
            recursive=True,
        )
    ]
    for path in swift:
        used.update(literals(read(path)))
    catalog = json.loads(read(strings))
    keys = catalog["strings"]
    unused = sorted(
        k for k in keys
        if key_text(k) not in used
    )
    for key in unused:
        print(f"Unused key in {strings}:"
              f" {key!r}")
    if unused:
        print("Delete these keys, or fix the"
              " code that should use them.")
    langs, missing = untranslated(
        keys, catalog["sourceLanguage"]
    )
    for problem in missing:
        print(problem)
    if missing:
        print("Translate these in"
              f" {strings}.")
    if unused or missing:
        return 1
    names = ", ".join(langs) or "nothing"
    print(f"All {len(keys)} catalog keys"
          " are used and translated into"
          f" {names}.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
