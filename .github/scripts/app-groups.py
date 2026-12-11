#!/usr/bin/env python3
"""Fails if an app extension uses an App
Group its app doesn't: the two share data
only through a group both are signed with.
  app-groups.py <app.plist>
    <name>=<extension.plist>...
Each plist is a bundle's signed
entitlements (codesign -d --entitlements -
--xml), empty if it has none.
"""
import plistlib
import sys

KEY = "com.apple.security.application-groups"


def read(path):
    """Entitlements from a file; none if
    it's empty."""
    with open(path, "rb") as file:
        data = file.read()
    if not data:
        return {}
    return plistlib.loads(data)


def problems(app, extensions):
    """What doesn't match: `app` is its
    entitlements, `extensions` maps each
    extension's name to its own."""
    have = set(app.get(KEY, []))
    found = []
    for name in sorted(extensions):
        own = extensions[name].get(KEY, [])
        for group in own:
            if group in have:
                continue
            found.append(
                f"{name} uses App Group"
                f" {group}, which the app"
                " isn't signed with."
            )
    return found


def main(args):
    app = read(args[0])
    extensions = {}
    for arg in args[1:]:
        name, path = arg.split("=", 1)
        extensions[name] = read(path)
    found = problems(app, extensions)
    for problem in found:
        print(f"::error::{problem}")
    if not found:
        print(f"App Groups match in the app"
              f" and {len(extensions)}"
              " extensions.")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
