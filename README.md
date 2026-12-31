# ios-template

A starting point for SwiftUI iPhone apps,
set up for developing entirely from an
iPhone with Claude Code and the GitHub
app, never a desktop or Mac. Everything
that needs a Mac runs in CI on GitHub's
macOS runners: building, tests (strict
lint, 100% coverage, snapshot and
localization tests for every screen) and
TestFlight upload.

An app is a copy: tap **Use this
template**, and Claude renames the sample
to the app. From then on the app owns its
code, tests, docs and settings. Its CI
stays shared: the app's workflows call
this repo's, pinned to a release, and run
this repo's scripts at that release from
an untracked `.ci` folder. In an app,
`.github/scripts` is only an ignored link
into `.ci`, so an app's own scripts go in
tracked paths outside it. A CI or script
fix is made here once and reaches each
app as a Dependabot PR moving its pins.

## iPhone tools

[Find your UDID](tools/worker/README.md)
in Safari for ad hoc registration.
[All tools](tools/README.md) are separate
from app setup and template releases.

## What's here

| Path | What |
|---|---|
| `Sample/`, `SampleTests/`, `SampleUITests/` | The starter app: saved items, settings with a daily reminder, the store error screen, and the helpers for views, notifications, UI tests, snapshots and App Store screenshots |
| `project.yml` | The Xcode project (XcodeGen) |
| `.github/workflows/` | CI (`ios-build.yml`, calling the shared `app-ci.yml` that every app's CI calls, pinned to a release), TestFlight upload (`app-upload.yml`), support pages publishing (`app-pages.yml`), the Snapshots check (`app-status.yml`), translated screens to look over (`app-screens.yml`), each shared the same way |
| `.github/scripts/` | The scripts CI and sessions run, plus the icon and App Store header drawing. Real, tracked files only here: an app runs them from its `.ci` copy, through an ignored `.github/scripts` link, and keeps its own scripts elsewhere |
| `.swiftlint.yml`, `.github/swiftlint/` | SwiftLint rules and version |
| `Packages/TestSupport` | Test-only Swift packages (snapshot testing) |
| `.github/packages/Screens` | Screen jumps and the localization check, for every app's UI tests, and the App Store posters' drawing, for its unit tests (apps get it from their `.ci` copy, like the scripts) |
| `site/` | Support and privacy pages |
| `AGENTS.md` | How the app is built and tested, for every agent and the user (`CLAUDE.md` imports it) |
| `REVIEWING.md` | How agents review pull requests (copy of `Gastly92/agent-city`) |
| `WORKFLOW.md` | How agents author pull requests: notifying, watching and sparing CI (copy of `Gastly92/agent-city`) |
| `PREFERENCES.md` | The maintainer's local time, notification and CI capacity preferences (copy of `Gastly92/agent-city`) |
| `CONTINUITY.md` | How agents record decisions, ideas, remaining work and session handoffs (copy of `Gastly92/agent-city`) |
| `docs/NEW-APP.md` | Starting a new app, GitHub settings and TestFlight setup |
| `docs/CI-REUSE.md` | When a docs-only push reuses a PR's earlier iOS run |
| `docs/CI-IMPROVEMENTS.md` | CI review across the apps: ranked changes to cut Mac minutes and flakes |
| `docs/ICLOUD.md` | Adding iCloud sync, without a Mac |
| `docs/SCHEMA.md` | Check CloudKit signing and test a private iPhone install |
| `docs/WIDGETS.md` | Adding a Home Screen widget, without a Mac |
| `docs/LANGUAGES.md` | Adding a language: the words, the checks and the translated screens to look over |

## Starting a new app

Tap **Use this template** on GitHub, start
a Claude Code session on the new repo, and
say "Help me set this repo up using the
template". Details, TestFlight setup
included: [docs/NEW-APP.md](docs/NEW-APP.md).

An app whose repo already exists (notes, an
earlier idea) can take the template too:
in a session on that repo, say "Set this
repo up from gastly92/ios-template".
