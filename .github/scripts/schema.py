"""Validate a runner-local schema app."""
import os
from pathlib import Path
import plistlib
import re


def validate(info, signed, bundle,
             container):
    prefix = "com.apple.developer.icloud-"
    key = prefix + "container-environment"
    if signed.get(key) != "Development":
        raise ValueError("Need Development")
    ids = prefix + "container-identifiers"
    allowed = signed.get(ids)
    if (not isinstance(allowed, list)
            or container not in allowed):
        raise ValueError(
            f"Missing container {container}")
    if not bundle.endswith(".schema") or (
        info["CFBundleIdentifier"] != bundle
    ):
        raise ValueError("Wrong schema app")
    version = info["CFBundleVersion"]
    if not re.fullmatch(
        r"[0-9]+(\.[0-9]+){0,2}", version
    ):
        raise ValueError("Invalid version")


if __name__ == "__main__":
    env = os.environ
    root = Path("build")
    app = root / "ipa" / env["APP"]
    signed = root / "signed.plist"
    validate(
        plistlib.loads(
            (app / "Info.plist").read_bytes()
        ),
        plistlib.loads(signed.read_bytes()),
        env["BUNDLE"], env["CONTAINER"],
    )
