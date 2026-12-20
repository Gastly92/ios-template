# CI improvements: findings and priorities

A review of the iOS CI that every app made
from this template runs, done on Dec 20, 2026
from the runs themselves, not only the YAML.
It ranks 11 changes to the template by what
they save, within the limit of one Mac per
run. Nothing here is built yet: this doc is
for agreeing the order.

Reviewers: argue the order. Each item says
why it sits where it does; propose a
different priority where you see it
differently, with the reason.

## The constraint

The account is a free open-source one: GitHub
runs at most 5 Macs at once across all its
repos, so each app uses one Mac per run.
Under heavy traffic a Mac job can wait in the
queue and be cancelled after about 15
minutes. Every change below either uses fewer
Mac minutes, starts fewer Mac jobs, or
removes a failure. None adds a retry or a
wait.

## What was read

- The workflows and scripts of this template
  (v2.6.0, `main` at 9283a08) and of the six
  apps that use it, all pinned to v2.4.2:
  one-hundo, novarena, less-money,
  one-very-last-story, hold-the-exif and
  program-flies.
- Every `iOS` and `Record snapshots` run and
  job (the API's timings, steps and logs) of
  the template from Dec 11, one-hundo from
  Dec 7, less-money from Dec 16, and the
  other four from Dec 19 (about 36 hours of
  heavy agent work).
- Logs of every failed Mac job, and of
  passing ones for retries that fired.

Numbers are counts from those runs. "Mac
minutes" is the time from a Mac job's first
step to its end.

## What the runs show

| Repo | Since | Mac min | Passed | Failed | Cancelled by a newer push |
|---|---|---|---|---|---|
| novarena | Dec 19 | 919 | 584 | 153 | 182 |
| hold-the-exif | Dec 19 | 809 | 396 | 180 | 234 |
| program-flies | Dec 19 | 772 | 331 | 197 | 244 |
| one-very-last-story | Dec 19 | 827 | 586 | 108 | 133 |
| less-money | Dec 16 | 864 | 589 | 160 | 115 |
| ios-template | Dec 11 | 630 | 471 | 51 | 108 |

- **Re-pushes cost the most.** In the four
  repos active since Dec 19, 22% of Mac time
  (about 790 minutes in 36 hours) went to
  runs that a newer push to the same PR
  cancelled 10 to 25 minutes in.
- **The queue is mostly fine.** The median
  wait for a Mac was under 10 seconds in
  every repo. Five jobs were cancelled in the
  queue, each after 15 minutes or more with
  no runner and no step run: one-hundo on Dec
  10 and Dec 14, ios-template on Dec 14 (the
  same hour), less-money on Dec 17. None
  since. Two of the five were the
  cache-warming build on `main`.
- **UI tests are 85 to 95% of test time.**
  `LocalizationTests` alone takes 2 to 6
  minutes (hold-the-exif 338 s for 9 screens,
  program-flies 368 s for 15). Unit and
  snapshot tests together take 20 to 50 s.
- **Most failures are real:** compile errors,
  unit tests, coverage and the screen list
  gate. The infrastructure ones are below,
  with the item that removes each.

## Ranked changes

### 1. Unit tests first, then UI tests

- **Change:** in `Build & Test`, run the unit
  test target (with `SnapshotTests` and
  `AppStoreTests`) as its own first
  `test-without-building` session. When it
  fails, skip the UI sessions and go to
  saving snapshot images.
- **Evidence:** a unit failure still runs 10
  to 15 minutes of UI tests. In 36 hours, 14
  runs in novarena, hold-the-exif and
  program-flies failed only in unit or
  snapshot tests (including missing
  references): about 170 Mac minutes.
  less-money and one-very-last-story show the
  same pattern.
- **Effort:** low to medium: a `unit` shard
  in `run-tests.sh`, step order in
  `app-ci.yml`. Coverage still merges every
  session.
- **Risk:** low. A unit session launches no
  app through XCUITest, so it adds no
  launch-stall exposure.
- **Why here:** the largest saving that is
  fully in CI's hands, and failing runs
  report 10+ minutes sooner.

### 2. Agents push once per round of fixes

- **Change:** a rule in `AGENTS.md`: each
  push starts a 15 to 25 minute Mac run and
  cancels the one in progress, so finish a
  round, run the local checks
  (`swiftlint.sh`, `check-lines.py`,
  ShellCheck), then push once.
- **Evidence:** about 790 Mac minutes in 36
  hours went to cancelled runs, the biggest
  single bucket.
- **Effort:** trivial.
- **Risk:** depends on every agent following
  it; no CI risk.
- **Why here:** the biggest bucket, but the
  saving depends on behaviour rather than
  code. Put it first if you trust the agents
  to follow it.

### 3. Docs-only PRs skip `main`'s run

- **Change:** `reuse.py main` looks for the
  PR run that tested the files. A docs-only
  PR never ran the suite, so `main` runs all
  of it. Add: when the merge commit's
  fingerprint (files but docs) equals its
  first parent's, and the parent's `main` run
  passed or reused a pass, skip the Mac jobs.
- **Evidence:** 6 of less-money's 13 merges
  since Dec 16 were docs-only PRs, each
  followed by a full 15 to 25 minute run on
  `main` (about 120 Mac minutes); 2 in
  ios-template.
- **Effort:** low: `reuse.py` and its tests.
- **Risk:** low; the same evidence rules as
  the PR-side reuse.
- **Why here:** a clear saving for little
  work. It only pays in repos that merge
  docs-only PRs often.

### 4. Posters drawn with Core Graphics

- **Change:** `AppStoreShots` draws the
  poster with SwiftUI's `ImageRenderer`. On
  GPU-less runners it sometimes stalls
  compiling shaders and returns a black
  image, so it draws up to `stallRetries`
  times. Draw the gradient, screen and
  caption with Core Graphics and Core Text,
  and drop the retry.
- **Evidence:** 4 runs failed outright on a
  poster black three times (ios-template 2,
  less-money 2), each re-run by hand; 22 more
  runs had to redraw one.
- **Effort:** medium.
- **Risk:** every App Store image is recorded
  again; caption layout may shift slightly.
- **Why here:** the most frequent flake that
  fails whole runs, and it replaces an
  existing retry.

### 5. Screen jumps in the template

- **Change:** one-hundo and novarena open
  screens inside one running app
  (`-screenJumps`, `App.show`,
  `AppLaunch.reset`). The template, and so
  hold-the-exif, program-flies, less-money
  and one-very-last-story, launch the app
  once per screen in `LocalizationCheck` and
  in most UI tests. Move the pieces into
  `Sample/` and the docs; each app then
  adopts them.
- **Evidence:** one-hundo checks 18 screens
  in 172 s with jumps; hold-the-exif takes
  338 s for 9 without. Most launch stalls
  (item 8) are in the localization shard.
- **Effort:** medium: template code plus one
  PR per app.
- **Risk:** state carried between jumps;
  one-hundo resets per jump and launches
  afresh when a jump fails.
- **Why here:** 3 to 5 Mac minutes a run in
  four apps and fewer stalls, but each app
  has to adopt it, so it pays later than 1 to
  4.

### 6. One Linux check job, one fetch

- **Change:** fold `Line length`, `String
  catalog`, `Workflows & scripts`,
  `SwiftLint` and `Screen list` into one
  Linux job. Let `Detect changes` fetch the
  template's `.github` once and pass it on as
  an artifact instead of each job checking it
  out from github.com. Start the Mac job only
  after the checks pass.
- **Evidence:** 8 pushes in 36 hours failed
  SwiftLint while their Mac job ran anyway
  (up to about 100 Mac minutes). On Dec 19 a
  SwiftLint job timed out fetching the
  template, and on Dec 20 a less-money Mac
  job failed in its first minute because its
  checkout couldn't reach github.com.
- **Effort:** low to medium.
- **Risk:** the Mac job starts about 40 s
  later on every run. Job names change; the
  ruleset requires only `CI Gate` and
  `Snapshots`.
- **Why here:** cuts doomed Mac starts and
  most GitHub download failures, at a small
  cost in time on every run.

### 7. New snapshots: no second run

- **Change:** when a run's only failures are
  "No reference was found" for images it just
  recorded, count the suite as passed, save
  the images as now, and record evidence so
  the snapshot app's images-only commit
  reuses the run.
- **Evidence:** each push that adds a screen
  fails, commits images, then runs everything
  again: about 17 to 20 Mac minutes.
  program-flies had 6 in 36 hours.
- **Effort:** medium: `run-tests.sh`,
  `save-snapshots.sh`, `reuse.py`.
- **Risk:** new images aren't compared by a
  later run. They were drawn by this run from
  the same code, and the maintainer looks at
  them anyway.
- **Why here:** sizeable for apps adding
  screens, but touches the most intricate
  scripts.

### 8. Find the launch-stall cause

- **Change:** keep the stalled attempt's
  `build/test.log` and result bundle as an
  artifact (today the re-run overwrites them,
  so the stall itself is never seen). Then
  test the leading suspect, the previous
  session's app still running when the next
  session reinstalls it, by ending each shard
  with `xcrun simctl terminate` at the shell.
- **Evidence:** 26 shard re-runs in 25 of the
  246 test runs whose logs were read (10%),
  mostly `localization`, and less-money's
  `main`. Two ios-template runs failed on
  launch errors and were re-run by hand.
- **Effort:** low for the logging; the fix
  depends on what it shows.
- **Risk:** none for the logging.
- **Why here:** the first step is diagnosis;
  items 5 and 9 already cut the number of
  launches.

### 9. `ui` classes in the main session

- **Change:** the `ui` shard only balances
  `parallel` mode. With one Mac, run those
  classes in the main UI session.
- **Evidence:** a session and its cold first
  launch cost about a minute; 4 of the
  re-runs were in `ui`.
- **Effort:** low.
- **Risk:** the summary loses the separate
  `ui` time.
- **Why here:** small, safe gain.

### 10. Cache key without the version

- **Change:** the key hashes all of
  `project.yml`, and feature PRs bump the
  version there, so each merge saves under a
  key no later PR matches. Hash it without
  the version lines, or add a restore key on
  the Xcode version alone.
- **Evidence:** 0 hits in novarena (41 runs),
  hold-the-exif (41) and one-very-last-story
  (36); 8 of 39 in less-money; 3 of 29 in
  program-flies. one-hundo and ios-template
  hit almost every time and build in about a
  minute instead of 1.5 to 2.
- **Effort:** low.
- **Risk:** low; xcodebuild rebuilds what
  changed.
- **Why here:** 30 to 60 s a run. It also
  makes the cache-warming build on `main`
  worth its queue slot (two of the five queue
  cancellations were that job).

### 11. One Mac per push while recording

- **Change:** with the label on, each push
  starts the `iOS` run and the recording at
  once. Do both in one Mac job, or skip the
  `iOS` Mac job while a recording is pending.
- **Evidence:** about 100 Mac minutes in
  novarena in 36 hours, and two Macs at once
  during recordings.
- **Effort:** medium to high: the Snapshots
  hold and `CI Gate` logic are intricate.
- **Risk:** the hold logic is the part most
  likely to break.
- **Why here:** real but occasional gain, for
  the riskiest change.

## The queue cancellation

No workflow setting makes GitHub wait longer
for a Mac, and automatic re-runs are ruled
out. What cuts exposure is fewer and shorter
Mac jobs: items 1 to 3, 5 to 7, 9 and 11. The
five cancellations fell on weekday afternoons
UTC.

## Smaller notes

- The apps are on v2.4.2; v2.6.0 adds the
  docs-only push reuse (#57) and the
  repository setup check (#56).
- Periphery warns on every run that Homebrew
  disables it on 2027-08-12. Plan its removal
  or replacement before then.
- `actions/create-github-app-token` warns
  that `app-id` is deprecated for
  `client-id`. Switch once the pinned
  actionlint knows it.
- The Release device build (about 40 s) could
  move to `main` and TestFlight only, if PR
  time matters more than catching
  optimizer-only breaks early.
- Moving more work to Linux isn't worth it:
  the apps use SwiftUI and SwiftData, and the
  Linux checks already cover what can run
  there.
