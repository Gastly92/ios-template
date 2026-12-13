"""Check the exported app before publishing
metadata for the shared install Worker."""
import json
import os
from pathlib import Path
import plistlib
import re


def metadata(info, signed, bundle, run):
    prefix = "com.apple.developer.icloud-"
    key = prefix + "container-environment"
    if signed.get(key) != "Development":
        raise ValueError("Need Development")
    ids = prefix + "container-identifiers"
    if not signed.get(ids):
        raise ValueError("Missing container")
    if not bundle.endswith(".schema") or (
        info["CFBundleIdentifier"] != bundle
    ):
        raise ValueError("Wrong schema app")
    version = info["CFBundleVersion"]
    if not re.fullmatch(
        r"[0-9]+(\.[0-9]+){0,2}", version
    ):
        raise ValueError("Invalid version")
    return dict(bundle=bundle,
                version=version,
                asset=f"schema-{run}.ipa")


if __name__ == "__main__":
    env = os.environ
    root = Path("build")
    app = root / "ipa" / env["APP"]
    signed = root / "signed.plist"
    run = env["GITHUB_RUN_ID"] + "-" + (
        env["GITHUB_RUN_ATTEMPT"])
    data = metadata(
        plistlib.loads(
            (app / "Info.plist").read_bytes()
        ),
        plistlib.loads(signed.read_bytes()),
        env["BUNDLE"], run,
    )
    (root / "schema.json").write_text(
        json.dumps(data))
    print(data["asset"])
