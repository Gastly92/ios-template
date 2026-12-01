# Development in this iOS repo

Read [CLAUDE.md](CLAUDE.md) for shared
project conventions, build and test
rules, and release procedures. Keep
shared guidance there. Use the tools
available in your session for steps
that name Claude-specific tools.

## Starting work

If this is a fresh copy of the template,
check for `.github/scripts/setup-app.sh`
and the origin repository. In a copy,
follow [docs/NEW-APP.md](docs/NEW-APP.md)
using the app name chosen by the user.
In the template itself, develop Sample
as the example app.

Use a `codex/<description>` branch for
Codex changes and target `main` with a PR
ready for review by default. Review the
other agent's branch through PR comments.
Check the current branch head before
pushing because CI can commit snapshots
to a PR branch.

## Checks

GitHub Actions runs the iOS build and
tests on macOS. Watch the `CI Gate` check
on the current PR head. Inspect the
failing job logs when a check fails.

Run the tracked-file line check after
staging new files. Use the existing
SwiftLint script before Swift changes
are pushed when Docker is available.

```sh
python3 .github/scripts/check-lines.py
.github/scripts/swiftlint.sh
```

For workflow or shell changes, use the
actionlint and ShellCheck versions in
`.github/checkers/requirements.txt`.
