# AGENTS.md

Shared instructions for every agent in
this repo; `CLAUDE.md` imports them for
Claude. Notes that name Claude Code's
tools mean: use your own equivalent.

For any pull request work, follow
[REVIEWING.md](REVIEWING.md):
@REVIEWING.md
When authoring a pull request, follow
[WORKFLOW.md](WORKFLOW.md):
@WORKFLOW.md
For local time and notifications, follow
[PREFERENCES.md](PREFERENCES.md):
@PREFERENCES.md
For decisions and session handoffs, follow
[CONTINUITY.md](CONTINUITY.md):
@CONTINUITY.md
All four are identical copies of the
masters in `Gastly92/agent-city`. Change
them there first, then copy every master
to every repo.

<!-- template -->
This repo is ios-template: the starting
point for SwiftUI iPhone apps. A new app
is a copy ("Use this template") that
`.github/scripts/setup-app.sh` renames;
after that the app owns its code, but its
CI comes from here: its `ios-build.yml`
and `record-snapshots.yml` call
`app-ci.yml` (and its `testflight.yml`
calls `app-upload.yml`, its
`pages.yml` `app-pages.yml`, and its
`snapshot-status.yml` `app-status.yml`),
pinned to a
release of this repo (`@v1.2.0`), and run
this repo's `.github/scripts` at that
release (CI and the session hook keep its
`.github` in the app's `.ci`). README.md
explains the layout.

If this repo isn't gastly92/ios-template
itself but a fresh copy, set it up first:
follow "Setting up a new repo (for
any agent)" in docs/NEW-APP.md (the steps
are the same for any agent), with the app
name the user chose. Claude's session
start hook says when that's needed.
Otherwise it's needed when
`.github/scripts/setup-app.sh` exists and
`git remote get-url origin` doesn't
contain `/ios-template` (ignoring case).

In the template itself, keep `Sample`
general enough to build any app on, and
using every piece below, so this repo's
CI tests them all. A CI or script change
is made here once; a PR here runs its own
version. Apps get it only in a release:
Dependabot then opens a PR in each app
moving its pins, which runs the app's own
CI on it, and the user merges it once
green. Suggest a release after a batch of
merges (one release means one bump PR an
app). The user publishes it: an agent's
token can't (GitHub answers 403). Give
them the version and the notes, saying
what each app gets, and the page to make
it on, with the tag and title filled in
(`target=main`, notes pasted in):

```
https://github.com/Gastly92/ios-template/releases/new?tag=v1.2.0&title=v1.2.0&target=main
```

Releases are immutable (a repo setting):
once published, the tag and files can't
change, so a pin always means the same
code.

Apps check for a release daily, which
for Dependabot means weekdays only, at a
time GitHub picks for each app: a
release after an app's Friday check, or
at the weekend, waits until Monday. For
the bump PRs now, the user opens each
app's `/network/updates` page, then
Recent update jobs for
`github-actions`, and clicks Check for
updates there (an agent can't start a
Dependabot run).

### Releases need no app changes
The maintainer's rule: an app takes a
release by merging Dependabot's bump and
nothing else. No line to edit in each app,
no "What apps need to do" list. Each app
has its own copy of `Sample`'s code and
the callers, which a release can't reach;
it reaches only the shared workflows, the
scripts and the `Screens` package. So:

- Put a fix where apps already get it: in
  the package or a script, behind the
  calls apps make today. If the fix here
  needs an edit under `Sample*/`,
  `project.yml` or a caller workflow, so
  would every app: move it.
- Don't add a function apps must switch
  to. Make the one they call do it. Never
  rename or remove one they call.
- Example: apps launch with their own
  `app.launch()`, right after
  `ScreenJumping.forget()`. So that call
  makes `launch()` wait for a late report
  (`launchPatiently`, #98), not a new
  launch for six apps to adopt.
- `Build & Test`'s `Last release's app`
  step checks it (`released-app.sh`): when
  a PR changes the package, it builds and
  tests the last release's sample app,
  which stands for the apps, with the new
  package. While this repo's snapshots
  are on a newer iOS than the release's,
  it leaves out the classes that compare
  images, and says so instead of "only
  the bump": check looks yourself then.
  It sees neither what only an
  app has, nor a script or workflow made
  stricter: check those against the apps
  yourself.
- A change that apps really must make
  (only an app's file can do it, or an old
  call has to go) waits for the next major
  version, e.g. v3.0.0, the one kind of
  release that may need edits in apps (the
  maintainer, Dec 30). Collect such changes
  in the plan's "For the next major
  version" and ship them together, so apps
  change once. Never in a patch or minor.
- A look changed on purpose (apps record
  images again) can go in a minor, if the
  maintainer agrees before it's built.
- For either, add the line
  `released-app.sh` describes to
  `.github/app-changes.txt`.

Why, and what is still copied:
docs/CI-IMPROVEMENTS.md, "Ship it once".

Versions: patch for fixes, minor for new
settings or defaults that work with
existing callers, major when apps must
change too (see above). Explain any
changed default and how to opt out in
the release notes.
Settings are the shared workflows'
inputs, which the callers pass:
`app-ci.yml`'s `parallel`, `ui-tests`
(a third shard, with `parallel` only)
and `compiled-strings`, set
the same in `ios-build.yml` and
`record-snapshots.yml`; and
`app-upload.yml`'s `entitlements`,
`extensions`, `build-settings` and
`upload`. The
template exercises the default one-Mac
flow, where `ui-tests` changes nothing.
Never move or delete a release's tag.
Other fixes made in an app that every app
needs are ported here by hand
(and to other apps when asked).
`setup-app.sh` removes this section.
<!-- /template -->
Sample: a SwiftUI iPhone app, set up
for developing entirely from an iPhone
with Claude Code and the GitHub app,
never a desktop or Mac. Everything that
needs a Mac (building, testing, signing,
uploading) runs in CI.

## Repository setup
At session start, if the app has
.github/setup-state.json, run
`python3 .github/setup_state.py status`.
Check main and any open setup-progress
PR. Resume the next missing step before
suggesting features. If this app has
the progress gate but no state, stop
and investigate. Keep changes to the
state in their own PR. Commit each
confirmed milestone there before ending
a session. See "Saving progress" in
docs/NEW-APP.md. Wait for the maintainer
to merge the decision before features.

For a template copy or an import into
an existing repo, follow docs/NEW-APP.md
step 3. Use setup-app.sh with --import
immediately after an import commit.
Stop before push on a failed preflight.
Use .github/bootstrap.py for preview,
approved apply, current-head --pr checks
and --published after merge. Give the
tag, SHA, run and both page links. Check
the snapshot app separately from both
secrets. Gastly92 already covers future
repos. Check both merge settings, Pages
and main protection. Give direct links
in chat. Never change settings without
explicit permission.
Report the latest Repository setup run
and each outstanding item. Missing,
skipped, failed or unverified means
**setup incomplete**, even with green
CI. After both required checks appear,
verify protection and rerun setup.
For hidden merge switches, guide the
personal owner to check General and
post the exact setup summary comment.
Never post it for them. Check the PR,
SHA, fields and owner comment ID before
accepting manual evidence. A new head
needs fresh confirmation.

### Maintainer review required
The PR supplies its own CI workflow.
Require explicit maintainer review of
every edit to CI Gate, setup checks,
their callers and pins, setup scripts
and policy, or setup-state evidence.
Flag the affected files in the handoff.
Never enable auto-merge on these PRs.
Before merge, the maintainer must
confirm the policy diff. Compare the
saved run IDs and SHAs to GitHub. Code
review by another agent is separate.
See docs/NEW-APP.md, "Feature gate".

With no local gh login, use the trusted
main publication job and connector steps
in docs/NEW-APP.md. Never replace the
original head audit with a merge run.
Check extra rules and the merge box
separately from template checks.

### Device testing checkpoint
For copies and imports, after merge and
Pages verification, offer TestFlight
guidance in chat before suggesting any
feature work. The user tests on iPhone
only. Walk through bundle ID registration,
App Store Connect app creation, API
credentials, GitHub secrets, first upload,
internal testing and installation. See
docs/NEW-APP.md steps 4–8. Never register
IDs, configure credentials or upload
without explicit authorization. Keep
secret values out of chat and logs.

In the final handoff, report repository
readiness and device testing readiness
separately. Keep device testing pending
until the user confirms installation
and launch of the build or explicitly
defers. Deferral leaves testing unavailable.
Silence and green CI are not consent.

## This app
- What it is: (fill in)
- Bundle ID `com.gastly92.sample`.

## Pull requests
- Each agent uses its own default branch
  prefix (Claude: `claude/`, Codex:
  `codex/`) and targets `main`. Push only
  to your own branch.
- CI can commit snapshots to a PR branch,
  so fetch the branch head before pushing.

## Building
- This container is Linux: nothing
  Swift/Xcode builds locally. CI is the
  compiler.
- `.github/workflows/ios-build.yml` runs
  on every PR and push to `main` (macOS
  runners: GitHub's `xcode-27` image, as
  App Store Connect refuses builds from
  an older SDK from April 2027; for the
  next Xcode, change every `runs-on` in
  `app-ci.yml`, `app-upload.yml` and
  `app-schema.yml`,
  list
  the label in
  `.github/actionlint.yaml` if actionlint
  doesn't know it, and re-record the
  snapshots). It generates the project and
  builds the tests once. By default,
  `Build & Test` runs Release, boots one
  simulator, runs each shard in turn and
  merges the results locally for coverage.
  A retry repeats the whole job.
  To use separate Macs, set
  `parallel: true` under `with` in both
  `ios-build.yml` and `record-snapshots.yml`.
  Release and the test build run in
  parallel, each shard gets its own Mac
  and Coverage merges their artifacts.
  `run-tests.sh` runs `main` and
  `localization` (`LocalizationTests`
  alone), and with `parallel` also `ui`,
  for the classes in `ui-tests`, if any:
  it only balances the Macs.
  On one Mac, `main` is two sessions:
  `unit` (the unit test target: unit,
  snapshot and App Store tests) first,
  and after the localization check
  `rest` (every UI test but the
  localization check, `ui-tests`'
  classes included, as a session of
  their own cost a runner start and a
  cold launch; skipped only when
  `LocalizationTests` is the UI tests'
  only class: `rest-tests.py`, where
  any doubt means it runs). When `unit`
  fails, no UI session runs (`rest`,
  `localization`: the run has failed, and
  they are most of its time); the summary
  says "UI tests skipped", and the
  snapshot images are saved as usual. Fix
  the unit tests first: the UI tests'
  result comes with the next push.
  A push to `main` with the same files as
  a passing PR skips tests, Release and
  coverage if those checks ran in the PR,
  also when the PR's branch lacks what
  merged just before it, if its last run
  started after that (it tested both).
  It takes a Mac only to refresh its
  saved build, which PRs start from, and
  to check for a newer iOS: when none is
  saved for these packages and
  `project.yml`, or it's three days old
  (`build-cache.sh`). A docs-only
  PR skips those jobs, and so does
  `main` after it, cache build included,
  when main's previous commit's run
  passed them, or reused a run that did,
  on the same template
  (`docs/CI-REUSE.md`).
  A push that changes only docs in a code
  PR skips the macOS jobs too, when an
  earlier run of the PR passed them on
  the same build inputs (`reuse.py`).
  Each PR run saves what it tests in a
  `ci-evidence` artifact: the base
  commit, the template's `.github`, the
  CI settings and a hash of every file
  of the merge commit but docs. A later
  run reuses a green run of the same
  workflow and PR only if that evidence
  is the same and the run's own
  `Build & Test` passed (with
  `parallel`: the build, each shard,
  Release and Coverage). A green run
  that skipped them is no proof: the
  search goes on to the run that tested.
  Docs, here and for a docs-only PR, are
  only root `*.md`, `docs/` and `site/`;
  a `.md` in the app, tests, a package
  or `.github` is a build input, like
  workflows, `project.yml`, packages,
  fixtures and snapshots. Anything
  missing, pending or different runs
  the suite, as do a recording, a manual
  run and Re-run all jobs (which forces
  it, on `main` too). So does a newer
  run that failed the suite on the same
  inputs, whatever passed before it; a
  cancelled run tested nothing and is
  passed over.
  Evidence lasts 14 days. The quick
  checks, `CI Gate` and `Snapshots`
  still report on the new commit, and
  `Detect changes` says in the summary
  which run was reused, with a link, or
  why none was. After the merge, `main`
  follows a reused run back to the one
  that tested and checks it against
  main's base and files. The CI summary
  shows how long building and each shard
  took. Docs-only
  PRs (root `*.md`, `docs/`, `site/`)
  skip the macOS jobs. The checks that
  need no Mac are one Linux job, `Quick
  checks`, a step each (`Line length`,
  `Test the scripts`, `String catalog`,
  `ShellCheck`, `actionlint`, `Runner
  labels`, and for code `SwiftLint` and
  `Screen list`). Each step runs whatever
  the others found, so one run names
  every failure. The Mac jobs wait for
  it and start only when it passes: a
  push that fails a check gets no build
  or test result, so run the local
  checks before pushing. `Detect changes`
  fetches the template's `.github` once
  and saves it as the run's `ci-template`
  artifact, which every other job
  unpacks into `.ci`. `CI Gate` is the
  single pass/fail check for a PR; the
  repo's
  `main` ruleset requires it and
  `Snapshots` (a recording's hold, see
  below; `docs/NEW-APP.md`), so keep
  both names.
  `ios-build.yml` runs the shared jobs by
  calling `app-ci.yml` (as job `Checks`,
  e.g. `Checks / Build & Test`)
  and
  keeps `CI Gate` itself (`gate.sh`),
  which needs every job: an app adds its
  own jobs there and lists them in the
  gate's `needs`.
- Tests: `SampleTests/` (unit tests
  for logic in `Sample/Models/`) and
  `SampleUITests/` (XCTest UI tests
  that launch the app and check the
  screen).
  Both run in the scheme's test action.
- Screens: every full screen is a view in
  `Sample/Views/Screens/` (one per
  file; pieces of screens go in
  `Views/Components/`). Each screen and
  screen state has a case in `ScreenID`
  (`Sample/Support/`, also compiled
  into the UI tests) and is shown by
  `Sample/Views/ScreenHost.swift`,
  which UI tests open directly with
  `-showScreen <id>`. CI's `Screen list`
  check fails if a screen in
  `Views/Screens/` isn't in `ScreenHost`.
  `Build & Test`'s `Screen list gate`
  (`unpictured.sh`) fails on view code no
  ScreenID draws (from the localization
  shard's coverage), so every state gets a
  snapshot. Lines that are never drawn
  (what a tap does, a sheet's contents) go
  in `.github/unpictured.txt` with why.
- Accessibility: use system colors and
  text styles (or `@ScaledMetric` for big
  custom sizes) so text scales and both
  light and dark mode work; the
  `fixed_font_size` lint rule flags fixed
  sizes. Large text snapshots show every
  screen scaled. Check on the phone too
  before a release.
- All user-facing text must be
  translatable:
  - In views, pass literals to `Text`,
    `Label`, `Button`, etc. Helper
    parameters that reach `Text` are
    `LocalizedStringKey`, not `String`.
    Never join text with `+` (one literal,
    or a `"""` literal with `\` line
    breaks).
  - Text built in `Models/` or `Support/`
    uses `String(localized:)`, as whole
    sentences (no gluing words together).
    A SwiftLint rule flags plain sentences
    there.
  - Words that change with a number ("1
    day" / "2 days") get plural forms in
    `Sample/Localizable.xcstrings`;
    edit its JSON by hand (no Xcode
    here).
  - CI's `String catalog` check
    (`check-strings.py`) fails on catalog
    keys no Swift string uses any more
    (delete them with the code), and on
    keys missing a translation into any
    language the catalog has. With the
    `compiled-strings` setting, the build
    also fails on a string the compiler
    found that the catalog lacks
    (`compiled-strings.py`).
  - `LocalizationTests` runs every
    `ScreenID` in a pseudo-language that
    brackets translatable text, and fails
    on unbracketed text
    (`LocalizationCheck`; tell it which
    system text to let through).
  - Another language is only its words
    in the catalog: these checks read
    the languages from it, and `Build &
    Test` draws every screen in each one
    to look over (the `screens`
    artifact), in a PR that changes the
    catalog and in a run started by hand
    (`screens.sh`: the app's own snapshot
    tests, launched in the language and
    recording, so an app needs no code or
    workflow for it). Step by step, with
    what the catalog doesn't cover:
    `docs/LANGUAGES.md`.
- SwiftLint runs in CI with `--strict`
  (warnings fail). Config:
  `.swiftlint.yml`. Every opt-in rule is
  on; the few turned off each say why
  there. When two rules disagree, keep the
  one that makes code shorter. No
  `swiftlint:disable` comments in code:
  fix the cause (a flagged line usually
  has a cleaner form), or turn the rule
  off in `.swiftlint.yml` with a reason.
  Run `.github/scripts/swiftlint.sh`
  before pushing Swift changes: CI's
  `SwiftLint` check runs the same script,
  in Docker with the version pinned in
  `.github/swiftlint/Dockerfile` (the
  session start hook prepares it). CI
  keeps the image in the repo's Actions
  cache, keyed on that pin, and pulls
  from ghcr.io only on a miss.
- Lines max 45 chars, so a diff line fits
  a phone in portrait without wrapping.
  This covers docs, YAML and scripts too:
  CI's `Line length` check runs
  `check-lines.py` (it skips URLs, single
  unbreakable words, Markdown tables and
  code blocks, and `uses:` lines). It
  reads only files git tracks, so `git
  add` new files before running it.
  Indent with 2 spaces. To fit:
  - Prefer short, clear names; a long line
    often means a name could be shorter.
  - Pull deeply nested view code into a
    small helper view or property, but
    only where nesting is what pushes lines
    over.
  - Use the helpers: `.testID(_:)`,
    `.fullWidth(_:)`, `.wrapsText()`
    (`Views/Components/ViewHelpers.swift`);
    in UI tests `App.show`,
    `App.start`,
    `app.text/button/bar(_:)`,
    `app.menuItem(_:on:ifTapped:)`
    (long-press; see below),
    `element.appears()`.
  - Long text uses a `"""` literal with
    `\` line breaks (one key, still one
    sentence).
  - Otherwise wrap: one argument per line
    is fine.
- Wrapped Swift lines go in one level (2
  spaces), never aligned by hand:
  SwiftLint's `indentation_width` rule
  checks it.
- Compiler warnings are errors, and every
  target builds in Swift 6 language mode,
  so data races are compile errors. The
  `unchecked_concurrency` lint rule bans
  the ways around that check
  (`@unchecked Sendable`,
  `nonisolated(unsafe)`,
  `@preconcurrency`). A handler for
  notifications Apple posts from
  background threads (Core Data,
  CloudKit) is `@Sendable` and hops to
  the main actor itself (`Task {
  @MainActor in … }`): a main-actor
  handler compiles but crashes when the
  post comes from another thread.
- Coverage gate (`coverage.sh`): every line
  of the app must run in tests (unit,
  snapshot and UI tests all count); the
  log names each untested function. Keep
  decisions out of views: put them in
  `Models/` or `Support/` and unit test
  them. Pass in outside pieces (store,
  clock, notifications) so tests can fake
  them. For an Apple class tests can't
  fake (e.g. `CKContainer`), declare a
  protocol with only the methods used,
  conform the class in an empty extension
  (`extension CKContainer: Cloud {}`), and
  pass fakes in tests. An Apple object
  tests can't make (e.g. a CloudKit
  event): read its fields by key-value
  coding, so a test can post an
  `NSObject` with the same `@objc`
  properties. Every button and branch in
  a view needs a UI test or snapshot that
  reaches it; code nothing can reach gets
  deleted. A view using Swift's automatic
  initializer shows its private property
  defaults as untested; give it an
  explicit `init`.
- UI tests launch the app with
  `App.start`, which passes `-uiTesting`;
  the app then turns off UIKit animations,
  so a long-press never lands on a screen
  still sliding in (it turns into a tap).
  No retries or longer waits in UI tests,
  with one exception: CI's free runners (3
  cores, no GPU) stall now and then, and a
  long-press held during a stall reaches
  the app as a tap. `menuItem` presses
  again only on that sign (menu missing
  and the tap's own screen open, given by
  `ifTapped`, e.g. `app.pushed(title)`),
  after closing it, up to twice, and logs
  "Long-press read as a tap" in the CI log
  each time. Any other miss fails. 100%
  coverage stays; retries are allowed only
  like this one: tied to a detected stall
  sign, never blind.
  Likewise `run-tests.sh` runs a shard
  once more only when the UI test runner
  failed to start and no UI test ran,
  the app never launched before any UI
  test passed ("does not have a process
  ID" or the exact Xcode app-launch
  timeout), or closing the last test's
  app hung ("Failed to terminate", pid 0),
  and nothing else failed
  (`launch-stall.py`), or the simulator
  dropped out
  before any test ran; it adds a warning
  and a summary line, keeps the first
  try's log and results in a `stalls`
  artifact, with what the simulator
  held before it (each session logs
  "Before the ... session: app running:
  ...; load: ..." and, folded, the Mac's
  busiest processes), and ends the app
  that try
  may have left running. After a launch
  or close stall in `rest` (or `ui`),
  only the stalled tests run again when
  the log shows every other UI test ran,
  and both tries' results are joined for
  coverage; when that can't be done, the
  whole session runs. A session that
  fails as the app stopped answering
  ("Timed out while evaluating UI
  query") or a screen jump failed never
  runs again: its results are kept in
  the same artifact. A session its step's
  time limit cuts short is told by
  `cut-short.sh` (the step `What was cut
  short`, or the next session): each
  test's result, the one that was running
  and its steps, a summary line, and the
  log and results in that artifact. It
  also ends the `run-tests.sh` and
  `xcodebuild` left running, which held
  the simulator. One UI test taps first on
  purpose, so the stall path runs every
  time.
  Before that, `app.launch()` itself is
  patient: `ScreenJumping` (the `Screens`
  package) replaces XCTest's `launch()`
  with one that waits
  (`launchPatiently`), so apps need no
  edit. When XCTest gives up on
  hearing that the app runs ("does not
  have a process ID", after 60 s), it
  waits up to 3 minutes more, as the
  report only comes late, and the test
  goes on, with a warning and a summary
  line ("App launch reported late").
  With no report at all the test fails
  ("App launch stalled") and ends there,
  and the shard runs once more, under
  the same rule as any launch stall:
  before any UI test passed, and nothing
  else failed. App Store posters
  are drawn with Core Graphics (`Poster`,
  in the `Screens` package), with no
  retry: SwiftUI's `ImageRenderer` now
  and then stalled on the GPU-less
  runners and drew them all black.
- Don't end a UI test, or a step of
  one, with `app.terminate()`: the next
  `App.start` closes the app anyway, and
  an explicit terminate now and then hung
  on CI for a minute, then failed the
  run ("Failed to terminate", pid 0).
  The terminate inside `App.start` can
  hang the same way; `run-tests.sh` then
  runs that test once more.
- What slows CI (measured in an app made
  from this template, gastly92/novarena
  PR #33): on the 3-core runners the iOS
  simulator keeps the load at 300-600 for
  the whole test run (widgets,
  wallpapers, accounts, Health,
  shortcuts), so each app launch takes
  10-15 s. Moving that work around
  (building in each shard, booting during
  the build), pausing iOS services, or
  caching a booted simulator didn't help.
  Launching less did, so UI tests show
  screens within one launch: with
  `-screenJumps`, `ScreenHost`'s
  `screenJumps` shows a hidden toggle
  opening a button for each screen, which
  resets the data and settings for it
  (`AppLaunch.reset`, as a launch on it
  would) and builds it afresh. A test
  opens a screen with `App.show(screen)`:
  the first launches, the rest jump within
  that app, launching again (logged) only
  if a jump fails, e.g. a menu left open.
  A jump waits up to 5 s for its button to
  be ready, which just after a launch it
  may not be; the log says so.
  A test of the jump itself uses
  `app.jump(to:)` (`JumpTests`), which
  fails instead: a new launch also shows
  the screen afresh, so with `App.show`
  the test would pass without a jump.
  `LocalizationCheck` checks every screen
  in one launch the same way; only the
  store error, which needs a store that
  failed at launch, gets its own. When a
  screen depends on something new (a
  setting, a file), reset it in
  `AppLaunch.reset` too. One test keeps a
  real launch (`App.start(seeded:)`), the
  app's normal path.
  A jump builds the screen's views
  afresh, but runs the host's own `body`
  again only when something it reads
  changes, and on a jump to the screen
  already shown nothing may. A host
  whose `body` makes what the screen
  shows (a session, a fight) or hands
  it stored objects the reset deletes
  keeps a `@State` count of jumps, adds
  one in the `reset` closure and reads
  it in `body` (`.id(jumps)` on the
  page), or the old screen comes back
  as it was. `Sample`'s host makes
  nothing there, so it needs none. A
  test that changes a screen, jumps to
  the same one and checks it shows as
  new catches it, with `app.jump(to:)`.
- The jumps (`screenJumps`, for the app),
  `ScreenJumping` and
  `LocalizationCheck` (for UI tests) and
  `Poster` (for unit tests) live
  in the `Screens` package in
  `.github/packages/Screens`. Like the
  scripts, apps get it with the template's
  `.github` at the release they pin (in
  `.ci`; `project.yml` lists it from
  there), so a release bump brings its
  fixes; edit it here, never in `.ci`.
  `setup-app.sh` stops, changing nothing,
  if the latest release lacks a package
  `project.yml` lists (a template newer
  than its release).
  The app keeps what's its own: its
  `ScreenID` (marked `Sendable` and
  `Jumpable`), what a
  jump resets and the localization
  check's allow-lists.
- In `@MainActor` tests, wait with
  `await fulfillment(of:)`, never
  `wait(for:)`: it blocks the main actor,
  so work that needs it never runs. Keep
  a `ModelContainer` alive as long as any
  context from it: a context whose
  container was freed crashes.
- Read many elements in one accessibility
  snapshot (`app.snapshot()`), not
  element by element: hundreds of separate
  queries a screen timed out when a runner
  stalled.
- Snapshot tests take a picture of every
  `ScreenID` with `Looks.check` in light,
  dark and large text (on a screen three
  phones tall, so long screens show in
  full), on a fixed day (`\.now`; views
  read "today" from it, not `Date()`).
  Images live in
  `SampleTests/__Snapshots__/`. CI
  records missing ones and commits them
  to the PR branch (pull before pushing
  again), pushing with the snapshot app's
  token so CI runs on the new commit
  (`docs/SNAPSHOT-APP.md`). On one Mac
  with the snapshot app, a new screen
  costs one Mac run, not two: when
  missing images are the unit session's
  only failures, the tests that drew
  them run once more and must match
  them; it then passes ("Drew N new
  snapshot images"), the UI tests and
  gates run, and if `Build & Test`
  passes, the `Save new images` job
  pushes them. That push starts the next
  run, which cancels this one (its
  `CI Gate` never reports) and reuses
  its suite: only the quick checks run
  on the images' commit, and `Detect
  changes` links the run that drew
  them. Any other failure, a mismatch
  included, fails as before, and the
  images are then pushed at once and
  the next run tests everything. Look
  at a new image in the commit: it was
  only compared with itself. Without the
  app's secrets (e.g. Dependabot PRs) it
  pushes with CI's own token and starts
  the run itself; GitHub then also holds a
  run behind "Approve and run". Inspect
  held workflows, actor, diff and SHA.
  Never auto-approve. The owner decides
  whether a trusted run needs approval.
  Recheck the latest CI Gate, Snapshots
  and merge box on that head.
  Deleting images re-records them too.
  After an intended visual change, add
  the `record-snapshots` label to the PR
  to record all of them again; a failed
  comparison uploads `snapshot-diffs`.
  The label starts
  `record-snapshots.yml`, which runs
  `app-ci.yml` with `record` and `hold`
  (the build, the quick checks and the
  unit test target alone: the app's unit
  and snapshot tests; no UI tests,
  Release build or Coverage). The `iOS`
  workflow skips labels: a PR shows
  only a workflow's newest run, so a
  label's run hid the push's
  `CI Gate`. Other labels (`lgtm:*`) just
  skip the jobs there. Don't delete
  images in the push the label follows:
  both runs would commit them. Recording
  all fails each snapshot test by design;
  `run-tests.sh` passes the run only when
  nothing else failed. A recording saves
  images only onto the commit it tested;
  a push while the label is on records
  that commit afresh, and its tests wait
  for that recording, so it takes one
  Mac, not two: its `iOS` run cancels
  itself in `Detect changes`
  (`wait-recording.sh`), so its `CI Gate`
  reads cancelled and the commit can't
  merge untested. If the images change,
  the commit that saves them is tested.
  If they don't, or the label comes off
  by hand, the waiting run starts again
  and tests. Only a first attempt waits:
  Re-run all jobs tests at once. So for
  an intended visual change, add the
  label first, then push: the tests run
  once, on the new images. The label
  comes off
  when a recording finishes (images
  changed or not) and stays on if it
  fails, so the merge stays held. The
  hold is the PR commit's `Snapshots`
  status (`snapshot-status.sh`): pending
  while the label is on, success once
  it's off. `snapshot-status.yml` sets it
  on every push and on the label's
  events, by calling `app-status.yml`
  (as job `Status`), which decides what
  to report, so a fix to it reaches
  apps in a release (on `pull_request`:
  GitHub blocks `pull_request_target` on
  public repos by default. A fork's PR
  gets a read-only token, which can't
  set the status: there `app-status.yml`
  names the checks to pass (`checks`:
  `Snapshots`) and the caller's `pass`
  job passes under each name, as only a
  caller's own job has a bare name (a
  shared one shows as `Status / ...`).
  The ruleset takes that check as it
  takes the status. Neither job has a
  checkout, an action or a permission,
  so nothing of the fork's is read or
  run. A fork's PR
  merges without a ruleset bypass; a
  first-time contributor's runs wait for
  the owner's "Approve and run" first.
  Recording from a fork isn't supported,
  as CI can't push there: draw the
  images in a branch of this repo),
  and the `Release the
  merge` job when a recording ends.
  Pending, not failed, so no run fails
  and GitHub sends no "Run failed" email;
  `CI Gate` doesn't read labels. A push
  with CI's own token starts no run, so
  `save-snapshots.sh` starts CI and sets
  that commit's status itself. Each
  writer reads the labels again after
  writing, so an older read landing last
  can't release a recording. Removing
  the label by hand cancels a recording
  and releases the merge. Job names
  hold no `${{ }}`: GitHub leaves a
  skipped job's name raw, and appends
  matrix values itself. The `pass` job
  uses that on purpose: its name comes
  from its matrix, which a skipped job
  doesn't get, so on a PR from this repo
  it leaves no second `Snapshots` beside
  the status (a name without the matrix
  showed as a skipped `Snapshots`).
  `precision: 0.9999` lets only 0.01% of
  pixels differ (~130 on a phone image):
  runners now and then draw up to ~36 a
  shade off, so 1 and 0.99999 were
  flaky. Don't loosen it further: at
  0.99 a changed date format passed.
  Re-record after Xcode, iOS or snapshot
  library updates. Nothing animated on a
  snapshot screen: a `ProgressView`
  spinner draws a different frame each
  run, so use a still image there.
  CI tests on iPhone 17 with the iOS the
  images were drawn on, saved in
  `__Snapshots__/iOS.txt` (`run-tests.sh`
  logs which), so every run matches even
  while GitHub rolls out a new runner
  image. `record-snapshots` draws on the
  newest iOS and saves it; so does the
  first run without the file (a new app).
  A newer iOS on the runner only warns on
  the PR: move to it by adding
  `record-snapshots`. If the saved iOS is
  gone, the snapshot tests fail and say
  to record again (iOS draws system
  controls, e.g. the date picker's
  format). On `main`, a newer iOS opens a
  PR moving to it, assigned to the owner
  (`docs/IOS-UPDATES.md`). Tests run in
  US English and UTC whatever the
  simulator's settings (`project.yml`
  scheme, `App.start`).
- Test-only Swift packages are declared in
  `Packages/TestSupport/Package.swift`
  (pinned with `exact:`), which tests
  `import TestSupport` to get. Dependabot
  opens weekly PRs for them, and for the
  GitHub Actions, SwiftLint and the
  workflow checkers' versions:
  check CI and summarize what changed
  (release notes); the user merges. If
  snapshots change, re-record them before
  merging.
- CI's `actionlint` and `ShellCheck`
  checks run
  actionlint on `.github/workflows/` and
  ShellCheck on every `*.sh`. The session
  start hook installs both (versions in
  `.github/checkers/requirements.txt`,
  which Dependabot bumps), so run them
  before pushing workflow or script
  changes. Without that hook, run
  `bash .github/setup-ci.sh` and
  add `~/.cache/app-venv/bin` to `PATH`.
  Runner labels actionlint
  doesn't know yet go in
  `.github/actionlint.yaml`;
  `runner-labels.sh` fails once it knows
  one, so the entry gets dropped.
- Periphery (CI step after the build)
  fails on unused code. Delete it rather
  than ignore it; no `periphery:ignore`
  comments. For a real false positive,
  restructure the code or ask the user.
  In an app, `periphery.sh` leaves out
  the template's packages (`.ci`), so a
  helper added there fails no app that
  doesn't call it yet; here, where they
  can be edited, it checks them too, and
  that an app's check leaves them out.
- Saved data (SwiftData) must never be
  lost. The models are in
  `Models/Schema.swift` (`SchemaV1`, used
  through aliases such as `Item`), frozen
  from the first release on: never edit a
  released schema. To change a stored
  model, follow the steps in that file: a
  new schema version, a migration stage,
  and a test that the previous version's
  data opens (`StoreTests`). `AppStore`
  opens the store (in memory for UI and
  snapshot tests); if it can't,
  `StoreErrorView` shows instead.
- Seed data (`SeedData`) fills the
  screens that need it in UI tests,
  snapshots and App Store screenshots
  (`ScreenID.isSeeded`, or launching with
  `-seedData`). Its text stands for
  what a user typed, so
  `LocalizationTests` lets it through.
- Notifications go through a `Notifier`
  that `AppLaunch` passes in: the phone's
  notification center normally,
  `SilentNotifier` in UI tests (no
  permission prompt, nothing scheduled),
  and `RecordingNotifier` in unit tests to
  check what's scheduled. `PhoneNotifier`
  talks to the center through
  `NotificationHub`, which unit tests fake:
  on iOS 27, XCTest can't see or answer
  the permission prompt (SpringBoard
  hosts it in another process), so no UI
  test touches it. What to schedule is
  decided in `Models/` (e.g. `Reminder`)
  and unit tested.
- Settings use `@AppStorage` with the
  `UserDefaults` `AppLaunch` passes in (an
  emptied suite in UI tests, set up per
  screen by `ScreenID.prepare`).
- The Xcode project is generated from
  `project.yml` by XcodeGen. Never add a
  `.xcodeproj`; put new source files
  under `Sample/` (picked up
  automatically) and
  build settings in `project.yml`.
  Info.plist is generated from
  `INFOPLIST_KEY_*` settings there. Add
  permission strings the same way.
- Who owns `.github/scripts`: in
  `gastly92/ios-template` it holds the
  real, tracked scripts, and a change to
  one is made there. In an app made from
  the template it is an ignored link
  into `.ci` (the template's `.github`
  at the release the app pins), which
  `.github/setup-ci.sh` makes and
  `.gitignore` lists: the app's git
  tracks nothing in it, so a file added
  or edited there never reaches the
  app's commits or CI. Locally it may
  stay (a refresh of `.ci` fetches and
  checks out the pin without cleaning,
  so a stray file or an edited script
  can skew later local checks or block
  the checkout) or be lost when `.ci`
  is made again: rely on neither, and
  put nothing there. An app's own
  scripts live in tracked paths outside
  it (e.g. `.github/<name>.sh` or a
  folder of the app's own, such as
  `.github/art/`), and its workflows and
  docs name them there. A fix to a
  shared script is made in the template
  and reaches the app in a release.
- After pushing, check CI with the GitHub
  MCP tools (`actions_list`,
  `get_job_logs`) and fix failures before
  calling the work done. Re-read Swift
  changes carefully first, since each CI
  round trip takes a few minutes.

## Shipping to the phone (TestFlight)
- `.github/workflows/testflight.yml`
  (manual, `workflow_dispatch`) archives,
  cloud-signs with an App Store Connect
  API key, uploads to TestFlight, and tags
  the commit (e.g. `v0.4.6-build12`).
  The tag is made with GitHub's API
  (`tag-build.sh`) and never fails an
  uploaded build: if it can't be made,
  the job passes with a warning and the
  summary names the tag and commit to
  make by hand. Don't run that job
  again: App Store Connect refuses a
  build number twice.
- One-time setup (bundle ID, App Store
  Connect app, an API key, and the repo
  secrets `APPLE_TEAM_ID`,
  `ASC_ISSUER_ID`, `ASC_KEY_ID` and
  `ASC_KEY_P8`): the steps are in
  `docs/NEW-APP.md`; walk the user through
  them. Never print, log, or ask for the
  secrets.
- Walking the user through any setup (this
  guide, the snapshot app, iCloud): in the
  chat, one step at a time, waiting for
  each, never only in a PR description.
  Ask for a one-time setting before the
  step that would trip over it. Give each
  URL in its own plain-text code block
  for pasting into Safari. Chat links
  can open in the in-app browser. Use
  the real repo, especially for .pem,
  .p8 and secret entry. Ask the user to
  copy a value only in the step that
  pastes it; put every name or value to
  copy in its own code block (a table
  cell can't be copied alone).
- Only with explicit upload approval,
  trigger TestFlight with
  `actions_run_trigger` (`run_workflow`,
  `workflow_id: testflight.yml`,
  `ref: main`, `upload: true`). If unable
  to dispatch, send the workflow URL
  from docs/NEW-APP.md step 8. Confirm
  "Upload succeeded" and the build number.
  Check automatic distribution or assign
  each build to the group manually.
  Confirm that build launches on iPhone.
  The build shows in
  TestFlight about 5–15 min later.
- Version scheme (`MARKETING_VERSION` in
  `project.yml`; Apple allows only three
  numbers): a new app starts at 0.0.1.
  Before 1.0, `0.<step>.0` when a planned
  step lands, patch for fixes between
  steps, bumped in the same PR. Never
  upload 1.0.0 early: App Store Connect
  won't take a lower version after it.
  1.0.0 is the first App Store release;
  after that, patch for bug fixes, minor
  for new features. Build number =
  workflow run number (automatic).
- iOS 17+, iPhone only, portrait.
  `ITSAppUsesNonExemptEncryption` is NO;
  keep it that way unless adding real
  encryption.
- Capabilities that need entitlements
  (HealthKit, push, iCloud, App Groups)
  need extra signing setup: a
  `.entitlements` file via `project.yml`,
  the capability enabled on the App ID,
  and the file named in `testflight.yml`
  (`entitlements:`): it archives with
  `CODE_SIGNING_ALLOWED=NO`, so the
  shared workflow signs them in and checks
  the signed app has each
  (`entitlements.sh`). Run it with
  `upload` off to check without
  uploading. iCloud sync
  step by step, with what was learned
  building it: `docs/ICLOUD.md`. A Home
  Screen widget (an app extension: its
  own entitlements in `extensions:`, App
  Groups matching the app's, and the
  coverage policy for code tests can't
  run, `.github/untested.txt`):
  `docs/WIDGETS.md`.
- Keep the privacy manifest
  (`Sample/PrivacyInfo.xcprivacy`) and
  the privacy page (`site/privacy.html`)
  true to what the app does: update both
  when adding tracking, collected data, or
  APIs Apple requires a reason for (e.g.
  `UserDefaults` / `@AppStorage`: reason
  `CA92.1`). `PrivacyInfoTests` checks the
  manifest.
- Claims about the app are accurate and
  scoped, wherever they appear: the App
  Store listing and its privacy
  answers, posters and captions,
  `site/`, the README and in-app copy.
  Say what the app itself does, not
  what happens to the user's data
  everywhere. Before writing "nothing
  leaves the phone", "offline", "no
  data collected" or the like, account
  for each way out: what the user
  shares or saves on purpose (the Share
  Sheet, Files, Photos), what the
  system syncs or backs up (iCloud,
  CloudKit, device backups, App Groups
  and the Keychain), and every outside
  service the app or its backend talks
  to (an API, a sign-in, a bank or AI
  provider). Name the exception or
  narrow the claim ("the app uploads
  nothing; a copy you share goes where
  you send it"), and keep the listing,
  the privacy manifest and the privacy
  page saying the same thing. A claim
  no test or code path backs is
  rewritten or dropped.
- `site/` holds the App Store support and
  privacy pages; `pages.yml` publishes
  them to GitHub Pages (calling
  `app-pages.yml`) on each push to
  `main` that changes them, at
  `https://<owner>.github.io/<repo>/` and
  `.../privacy.html` (the URLs App Store
  Connect asks for). Keep the support page
  true to the app's features.
- App Store screenshots: `AppStoreTests`
  draws them with `AppStoreShots` from the
  same screens as the snapshots, framed
  and captioned by `Poster` (the
  `Screens` package's `Posters` product,
  so a release bump brings its fixes; the
  app keeps its shots, captions and
  colors), on each phone `PosterPhone`
  lists (a 6.9-inch iPhone, saved large
  and medium, and the iPhone Duo open,
  `-duo`), at the sizes App Store Connect
  takes; the images to upload are in
  `SampleTests/__Snapshots__/AppStoreTests/`.
  Update the shots and captions when a
  pictured screen or a listed feature
  changes.
- The app icon comes from
  `.github/scripts/app-icon.sh <mark>
  <color> <color>` (a letter or two on a
  gradient, in light, dark and tinted),
  and the product page header from
  `.github/scripts/app-header.sh`. Both
  run in the cloud session (ImageMagick).
  Use the same colors in `AppStoreTests`.
