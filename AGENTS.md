# Development in this iOS repo

Read [CLAUDE.md](CLAUDE.md) for shared
project conventions, build and test
rules, and release procedures. Keep
shared guidance there. Use the tools
available in your session for steps
that name Claude-specific tools.

## Starting work

<!-- template -->
A copy still needs setup when the script
`.github/scripts/setup-app.sh` exists
and `git remote get-url origin` does not
contain `/ios-template` (ignore case).
In that case, follow “Setting up a new
repo (for Claude)” in `docs/NEW-APP.md`.
The same steps apply to Codex. Use the
app name chosen by the user.
In the template itself, develop Sample
as the example app.
<!-- /template -->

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

For a Linux environment, install the
pinned actionlint and ShellCheck with
the same setup script Claude uses. Add
the virtualenv to PATH in your shell:

```sh
bash .github/scripts/setup-dev.sh
export PATH="$HOME/.cache/app-venv/bin:$PATH"
```
