# CI improvements: findings and priorities

A review of the iOS CI that every app made
from this template runs, done on Dec 20, 2026
from the runs themselves, not only the YAML.
It ranks 10 changes to the template by what
they save, within the limit of one Mac per
run, plus one guideline for agents that ships
alongside them. It is also the list of ideas
explored so far, built or not, for the next
agent to pick up: start with where things
stand, below.

Reviewers: argue the order. Each item says
why it sits where it does; propose a
different priority where you see it
differently, with the reason.

## Where things stand (Dec 28, 2026)

- **Built and released:** item 1 (v2.7.0,
  #60), item 3 (v2.9.0, #63) and item 2
  (v2.10.0, #66): unit tests run first,
  and a failure there skips the UI
  sessions. Apps get item 2 with the
  bump and no PR of their own; its
  numbers in apps are still to be read
  from the bump PRs' runs. The shared
  Snapshots check, `app-status.yml`, came
  in v2.8.0.
- **Also released:** in v2.10.1, the
  first step of item 7 (a stalled try's
  log and results are kept as an
  artifact, and the app it left is ended
  before the second try, #68), item 9
  (the cache key leaves out the version,
  #68) and a TestFlight fix: the upload
  workflow fetches the template in every
  build, as an app's project lists the
  `Screens` package from it (#70). In
  v2.11.0, item 4: posters drawn with
  Core Graphics, in the `Screens`
  package's `Posters` product (#69).
  Unlike the others an app adopts item 4
  in a PR of its own, as the poster code
  was copied into each app's tests:
  program-flies (#27), hold-the-exif
  (#23), one-very-last-story (#75) and
  less-money (#60) have. Its section
  has the rest, and the follow-up
  (even caption lines, in v2.16.0).
- **Released in v2.12.0:** item 5 (#75):
  one Linux job for the quick checks,
  which the Mac jobs wait for; one fetch
  of the template a run; SwiftLint's
  image from the Actions cache. Apps get
  it with the bump and no PR of their
  own.
- **Released in v2.13.0:** item 6 (#76):
  a new screen's images cost one Mac
  run, not two. Apps with the snapshot
  app get it with the bump.
- **Released in v2.14.0:** item 8 (#77):
  on one Mac, `ui-tests`' classes run in
  the rest session, not one of their
  own. Apps get it with the bump.
- **Released in v2.14.1:** the tag after
  an upload (#78), made with GitHub's
  API and never failing an uploaded
  build. Not yet shown on a real upload.
- **Released in v2.14.2:** item 7's next
  step (#79): what the simulator held
  before each test session, logged and
  saved with a stalled try.
- **Released in v2.15.0:** item 10
  (#80): a push while the label is on
  takes one Mac, not two. Apps get it
  with the bump.
- **Released in v2.15.1:** item 7's
  trial (#81): on one Mac the
  localization session runs before
  `rest`.
- **Released in v2.15.2:** each
  session logs the Mac's busiest
  processes (item 7, #83), to compare
  a stall's with.
- **Counted on Dec 28:** the trial
  (item 7, "The count"), with a second
  look at the whole list from the apps'
  runs on v2.15.2: "Reassessed", next.
  No longer owed.
- **Tracked, nothing built:** a failed
  screen jump in hold-the-exif's
  localization check (run 51943682946,
  Dec 26), which passed on a re-run of
  the same commit. A UI-test flake of
  its own, not item 7's launch stall:
  "A failed screen jump", below.
- **Not built:**
  the push-once guideline.
- [x] **Decided, `stall-fix`** (the
  maintainer, Dec 30): wait for the late
  report, option 1 in item 7's "Found:
  the app did launch".
- **Released in v2.17.0** (Dec 30): that
  wait, in the `Screens` package. Apps
  get it with the bump alone: their own
  `app.launch()` becomes the patient one
  (#98; "Ship it once" says how). Also
  #96: Periphery leaves the shared
  package out of an app's check.
- **Built, not released:** after a stall
  in `rest`, only the stalled tests run
  again, and the results of a session
  whose app stopped answering are kept
  (item 7, "The failures nobody had
  read"). Apps get both with the bump.
- **Released in v2.16.0:** even caption
  lines (item 4) and a strict jump in the
  package (item 3). An app's bump fails
  Periphery until its tests use the jump
  (item 3's follow-up).
- [x] **Decided, `jump-bumps`** (the
  maintainer, Dec 28): the four other
  apps switched to the package's jump in
  their bump PRs, not through a v2.16.1.
  It added no Mac run beyond the bump's.
- **Built, not released:** item 11, a Mac
  on `main` only when its saved build is
  due (the maintainer agreed, Dec 30).
  Apps get it with the bump alone.
- **App pins** (`ios-build.yml` on each
  default branch), read Dec 30, 23:09
  UTC: all six apps v2.17.0, no app
  edited for it. A pin is not adoption;
  the next point is.
- **Adoption** (each default branch's
  `project.yml` and tests, read Dec 23,
  the jump tests from the bumps, Dec 29;
  none of it measured here, the numbers
  are in each item):
  - The `Screens` package (item 3): all
    six apps list it. No app is left to
    wire up.
  - Strict jump tests (item 3's
    follow-up): all six apps use the
    package's, since their v2.16.0 bumps
    (one-hundo #162, novarena #153,
    hold-the-exif #39, program-flies #50,
    less-money #61, one-very-last-story
    #77). Their own helpers are gone.
  - Shared posters (item 4):
    program-flies, hold-the-exif,
    one-very-last-story, less-money and,
    since Jan 2, one-hundo (#172).
    novarena has none.
- [x] **Decided, `ux-prototyper`** (the
  maintainer, Dec 30): dropped. The chat
  apps are getting a version of it of
  their own.

## Reassessed (Dec 28, 2026)

Read from the runs of all seven repos,
nothing changed in any. Two windows, kept
apart: the trial's "before" side uses jobs
from Dec 18 on (older template versions);
everything else counts only runs created
from Dec 26, 02:41 UTC, when the last app
moved to v2.15.2, to Dec 28, 11:20 UTC:
189 Mac jobs that ran a step, about 3,000
Mac minutes (passed 1,902, failed 911,
cancelled 190).

- **What holds up:**
  - Cancelled by a newer push: 6% of Mac
    time, from 24% at the baseline.
  - 102 runs passed `CI Gate` with no Mac
    job (docs-only or reuse: items 1, 6
    and #57).
  - 12 pushes failed `Quick checks` and
    started no Mac (item 5).
  - 12 jobs failed in the unit session
    and skipped their UI sessions,
    about 13 minutes each (item 2).
  - No second hard jump failure ("A
    failed screen jump"). Two logged
    fallbacks ("Jump to ... failed;
    launching it") in
    one-very-last-story, runs
    51904522423 and 52158488331, both in
    jobs that failed; why they failed
    wasn't read.
- **Item 7's trial:** launch stalls fell
  from 11% of jobs to 5.5%, on few jobs,
  and now land in `rest` too. The
  logging before a session shows no
  cause. The count and
  what follows are under item 7, "The
  count".
- **The queue is not fine any more.** 44
  Mac jobs were cancelled after 15
  minutes with no runner and no step
  run (Dec 26: 25, Dec 27: 16, Dec 28:
  3; novarena 16, program-flies 11,
  one-very-last-story 8, one-hundo 4,
  hold-the-exif 4, less-money 1),
  against 5 in the whole baseline. The
  count includes the hourly retries.
  For jobs that did get a Mac, the
  median wait is still 10 s, the 90th
  percentile 10 minutes. No setting
  changes this ("The queue
  cancellation"): only fewer and
  shorter Mac jobs do.
- **Four minutes before the first
  test.** In every app the `Test
  (unit)` step waits a median 237 to
  268 s before its session starts ("Seen
  on the way", item 2: `simctl list`
  while the simulator boots). Summed
  over the 118 jobs whose log shows the
  unit session starting (98 to 415 s
  each): 492 Mac minutes, 16% of the
  3,000, the largest fixed cost seen.
  The 189 jobs and their minutes are
  those of `iOS` and `Record snapshots`
  only, no TestFlight job; a job that
  never reached the step, or was
  cancelled in it, adds nothing to the
  492. What it is made of, and what
  was tried: "The wait before the unit
  session", below.
- **Job length now:** a passing `Build &
  Test` took a median 19 minutes in
  less-money and hold-the-exif, 21 in
  one-very-last-story, 28 in one-hundo,
  30 in novarena and 32 in
  program-flies (its localization step:
  956 s).
- **Black posters:** 15 redraws ("Poster
  came out black"), 12 in
  one-very-last-story and 3 in
  less-money, the two apps then still
  on their own poster code (item 4).
  None elsewhere. Both moved to the
  shared posters on Dec 28.
- **Read on Dec 30:** why jobs failed in
  `Test (rest)`: item 7, "The failures
  nobody had read".
- **Read on Dec 30:** cache hits per app
  (item 9, "Result").
- **Not read:** the tag after an upload.

### The order now

A proposal, for the maintainer to decide.
Only the first is agreed, and done.

1. **Done: shared posters** in
   one-very-last-story (#75) and
   less-money (#60), merged Dec 28
   (item 4). Then even caption lines,
   released in v2.16.0.
2. **The wait before the unit session:**
   closed for now. Shorter jobs remain
   the only lever on the queue.
3. **Item 7:** keep the new order for
   now. The stall's cause was read from
   the kept bundles on Dec 30, and the
   fix (`stall-fix`) built. Count late
   launches and stalls once apps have
   run v2.17.0 for a week or so. To
   beat: 5 stalls in 91 jobs.
4. **Dropped:** the throwaway launch in
   the pseudo-language (stalls land in
   `rest` too). **Lower:** the push-once
   guideline, as cancelled work is 6%
   without it.

### The wait before the unit session

Looked into on Dec 28, after the list
above put it first. Nothing was built.

- **What it is:** the logs already
  say. The `Boot the simulator` step
  picks the device in 2 to 3 s and
  returns. The `Test (unit)` step then
  picks it again (`pick`: two `simctl
  list` calls), and that takes the
  three to four minutes (novarena
  52076234703: 3 min 16 s;
  hold-the-exif 52004176568: 4 min
  8 s). CoreSimulator barely answers
  while the simulator boots.
- **Known since November:** novarena
  #33 (its `docs/CI-SPEED.md`, deleted
  in that PR, at `f25df67`) measured
  the same: listing the booted device
  took about 3 minutes, and the boot
  keeps the Mac at a load of 300 to 600
  for 10 to 15 minutes, on every boot,
  from many services. It tried, and
  dropped: booting before the build
  (the build took 7 to 9.5 minutes),
  building first (finding the
  simulator took 6 minutes), booting
  during the build (2.5 minutes
  slower), pausing first-boot services
  with SIGSTOP (tests 14.5 minutes for
  8) and a saved, booted simulator (no
  faster: the work runs on every
  boot). Its conclusion: a bigger
  runner, or fewer launches.
- **Read online** (Dec 28): CircleCI's
  "Reducing iOS Simulator CPU Overhead
  on macOS Executors" (May 2026) gives
  two fixes: a warm simulator's saved
  data, which #33 tried, and stopping
  the two `diagnosticd` log daemons,
  which #33 had not (`sudo launchctl
  unload -w` on the Mac's, `simctl
  spawn ... killall diagnosticd` in
  the simulator). Both daemons lead
  the busiest processes before every
  session here. Apple's forums have
  `simctl` taking minutes while
  CoreSimulator is busy, with no fix.
- **Tried: stopping `diagnosticd`**
  (draft #90, closed unmerged; run
  52292982489, attempt 3; the first
  two got no Mac). After the boot and
  before each session, `run-tests.sh`
  ran both commands.
  - The Mac's daemon was unloaded and
    stayed gone. The simulator's was
    not stopped: the first try timed
    out after 30 s, the simulator
    still booting, and the simulator
    has no `killall`. The one left
    used 5 to 12% CPU before each
    session.
  - No gain: 3 min 54 s from the boot
    to the unit session starting, the
    usual; load 419, 370 and 644
    before the three sessions, the
    usual. The boot step took 85 s for
    7 (the unload 18 s, the timeout
    30).
  - One run, so no proof of no effect,
    but nothing to build on either.
    Its localization session failed:
    "A failed screen jump", second
    occurrence.
- **Not tried:** passing the device the
  boot step picked to the test step,
  so `pick` doesn't ask again. #33's
  tries say xcodebuild would wait on
  the same busy service instead.
  Killing the simulator's `diagnosticd`
  from the Mac by process ID: at 5 to
  12% of a load in the hundreds, not
  worth a Mac run.
- **So:** closed for now. The wait is
  the simulator's boot, which this CI
  can't make lighter; what cuts it is
  a bigger runner (the owner's call) or
  fewer Mac jobs.

## Ship it once: shared, not copied

The rule for every item here and every
later change: build it so that a release
reaches every app through its pins, with
no PR in each app beyond Dependabot's bump.
The working rules for agents are in
`AGENTS.md`, "Releases need no app changes".

- **Broken twice, so now checked**
  (the maintainer, Dec 30: rollouts
  should "just hit the apps free of
  needing changes like this"). v2.16.0's
  strict jump needed an edit in five apps'
  bump PRs. The launch stall fix (#97) was
  about to need one in all six, as a new
  `launchPatiently()` for each app's copied
  `App.start` to call. Both were written
  down as steps for the apps, with this
  rule already here: nothing tested it.
  Before a release, #98 moved the second
  into the package, and added the `Last
  release's app` step
  (`released-app.sh`) to `Build & Test`.
- **For the next major version:** changes
  that need an edit in every app wait
  here and ship together, e.g. as v3.0.0
  (the maintainer, Dec 30). No date, and
  nothing waits yet.

- **Shared already:** the reusable
  workflows (`app-ci.yml`, `app-upload.yml`,
  `app-pages.yml`, `app-schema.yml`,
  `app-status.yml`), the scripts and the
  checkers (`.ci`, fetched at the pinned
  release), and the `Screens` package.
  Change these and a release delivers it.
- **Still copied into each app:** the
  caller workflows (`ios-build.yml`,
  `record-snapshots.yml`, `testflight.yml`,
  `pages.yml`, `snapshot-status.yml`,
  `schema-build.yml`, `translations.yml`),
  `project.yml`, `.swiftlint.yml`,
  `.github/setup-ci.sh`, `AGENTS.md`, and
  the Swift helpers in `Sample/`,
  `SampleTests/` and `SampleUITests/`
  (`ScreenHost`, `AppLaunch`, view and UI
  test helpers). A change to any of these
  needs a PR in every app. v2.8.0's
  `snapshot-status.yml` swap and v2.9.0's
  package wiring were both that kind.
- **How:** put the logic behind a shared
  workflow, script, action or package, and
  keep the copied file a thin caller whose
  inputs are the app's settings. When a
  change must touch a copied file, make it
  the last one: move what changes into the
  shared piece in the same release, so the
  next change to it needs no app PR.
  Callers that read only `inputs` and pass
  them on (like `snapshot-status.yml` now)
  are the model.
- **Before opening app PRs:** check whether
  the change could ship shared instead, and
  say why not in the template PR if it
  can't.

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
step to its end, put in a bucket by how the
job ended. The table's buckets add up to its
total.

Cutoff: runs created up to Dec 20, 2026 at
17:00 UTC. The newest run read was novarena's
at 16:42, program-flies's at 16:56;
ios-template's newest then was at 08:02 and
one-hundo's on Dec 18.

Representative runs, to compare the same
buckets later:

- **Cancelled by a newer push:** novarena
  50580334278, hold-the-exif 50536192705,
  program-flies 50616641316,
  one-very-last-story 50510951473.
- **Queue cancellation:** one-hundo
  49309113246 and 48582616324, ios-template
  49311478769, less-money 50084571745.
- **Black poster failure:** ios-template
  50407890287, less-money 50421222469.
- **GitHub unreachable during checkout:**
  less-money 50602724160.

## What the runs show

| Repo | Since | Mac min | Passed (min) | Failed (min) | Cancelled by a newer push (min) |
|---|---|---|---|---|---|
| novarena | Dec 19 | 919 | 584 | 153 | 182 |
| hold-the-exif | Dec 19 | 809 | 396 | 180 | 234 |
| program-flies | Dec 19 | 772 | 331 | 197 | 244 |
| one-very-last-story | Dec 19 | 827 | 586 | 108 | 133 |
| less-money | Dec 16 | 864 | 589 | 160 | 115 |
| ios-template | Dec 11 | 630 | 471 | 51 | 108 |

- **Re-pushes cost the most.** In the four
  repos active since Dec 19, 24% of Mac time
  (793 of 3,327 minutes in 36 hours) went to
  runs that a newer push to the same PR
  cancelled 10 to 25 minutes in. That is time
  spent, not all of it avoidable.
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

### 1. Docs-only PRs skip `main`'s run

- **Status:** released in v2.7.0 (one-hundo,
  one-very-last-story and program-flies pin
  v2.7.0 or later). First result, in the
  template itself: after docs-only PR #64
  merged on Dec 22, `main`'s run 50971327285
  skipped every macOS job (0 Mac minutes)
  and took about a minute, `CI Gate` green.
  First app results, program-flies on
  v2.9.0, Dec 22: three docs-only merges
  (#15, #16, #18; runs 50961884703,
  50963562366, 50969386869) each skipped
  all five macOS jobs, 0 Mac minutes, 1 to
  1.5 minutes of wall time, `CI Gate`
  green. Against the baseline below, each
  saved a 15 to 25 minute Mac job.
- **Change:** `reuse.py main` looks for the
  PR run that tested the files. A docs-only
  PR never ran the suite, so `main` ran all
  of it. Now, when every file but docs is the
  same as at main's previous commit, `main`
  reuses that commit's run if it passed the
  suite on the same template, or follows its
  proof back to the run that tested. The
  cache-warming build is skipped too.
- **Evidence rule:** reuse only a run that
  really ran the whole suite (`Build & Test`,
  or each parallel job) and passed, on the
  same fingerprint, workflow, template
  revision and CI settings. A newer run that
  failed on the same inputs wins over any
  older pass. A green run that itself skipped
  the suite (a docs-only gate or an earlier
  reuse) proves nothing on its own: follow it
  back to the run that tested, as `reuse.py`
  does for PRs. Re-run all jobs still forces
  the full suite on `main`.
- **Effort:** low: `reuse.py` and its tests,
  extending the reuse from #57.
- **Risk:** low with the rule above. Prove it
  in one app (less-money merges the most
  docs-only PRs) before moving every pin.
- **Why first:** it saves a whole Mac job,
  not part of one, for little code, and
  builds on reuse that already shipped.


#### Baseline (before)

Every run of `iOS` on `main` from Dec 1 to
Dec 20, 2026 (20:15 UTC), whose commit
changed only docs since its parent (by
`reuse.py`'s rule). Mac minutes count each
Mac job from its first step to its end; wall
time is the run's start to its end.

| Repo | Main runs | Docs-only | Mac min on them | Wall min on them |
|---|---|---|---|---|
| novarena | 74 | 9 | 195 | 153 |
| less-money | 24 | 8 | 135 | 172 |
| one-hundo | 28 | 3 | 116 | 75 |
| ios-template | 38 | 5 | 115 | 72 |
| one-very-last-story | 31 | 3 | 57 | 59 |
| program-flies | 13 | 3 | 45 | 48 |
| hold-the-exif | 8 | 0 | 0 | 0 |

In all, 31 docs-only runs on `main` spent 663
Mac minutes; 19 of them since Dec 11 (the
one-Mac `Build & Test` era), 333 Mac minutes.
Among them: less-money run 49310776635 (Dec
14), whose `Build & Test` was cancelled in
the queue and turned `main` red, and
ios-template run 50674563372, 16.5 minutes
after merging PR #58, a docs-only PR.

Replaying the new rule read-only against
GitHub's API for the 19 docs-only merges
since Dec 11: 7 would have reused main's
previous run directly (less-money 4, novarena
2, program-flies 1; e.g. less-money run
50599168951 would reuse 50507315039). Most of
the others go back through a merged PR whose
run saved no evidence (the apps are on
v2.4.2, before PR runs saved it), so the
stricter proof from review runs the suite for
them. Once an app pins this template, its
code PRs save evidence and those cases can
skip too, which the trial measures.

#### How the result is measured (after)

- **Which runs:** every `iOS` run on `main`
  in the trial app from the merge of the pin
  onwards, compared with the baseline window
  above.
- **A skip shows as:** `Detect changes`
  summary "iOS suite reused ... Only docs
  changed since main's previous commit", the
  "iOS suite reused" notice, and no macOS job
  in the run (0 Mac minutes).
- **Numbers:** docs-only runs on `main`, how
  many skipped, Mac minutes and wall time on
  them (target: 0 Mac minutes, about 1 minute
  of wall time for the quick checks).
- **Safety:** each skipped run's `CI Gate` is
  green and its summary links the run that
  tested, which must have run `Build & Test`
  and passed; the next code merge's run on
  `main` passes the full suite on top of the
  skipped commits.

### 2. Unit tests first, then UI tests

- **Status:** released in v2.10.0 (#66).
  It ships in `app-ci.yml` and
  `run-tests.sh` alone, so an app needs
  only Dependabot's bump.
- **Change:** in `Build & Test`, the unit
  test target (with `SnapshotTests` and
  `AppStoreTests`) runs as its own first
  `test-without-building` session, `Test
  (unit)`. Only when it passes does
  `run-tests.sh` write the step output
  `ui`, which `Test (rest)` (the old main
  session's UI tests), `Test (ui)` and
  `Test (localization)` each need. When it
  fails, they are skipped, the summary
  says "UI tests skipped: the unit tests
  failed", and the job goes on to save the
  snapshot images. Coverage merges every
  session: `unit`, `rest`, `ui` (if set)
  and `localization`. An app with every
  UI test class in `ui-tests` (or none but
  `LocalizationTests`) has no test for
  `rest`: `rest-tests.py` reads the
  sources `project.yml` lists for the UI
  tests (and its local packages) after
  the unit session, and only when it
  finds no type for `rest` is that
  session skipped and left out of the
  merge. Every doubt counts as a class,
  so the session runs: every class the
  sources declare, whatever its parents
  or methods (no test method syntax is
  read), Swift Testing, and any source
  or `project.yml` entry it can't read. A
  `rest` that ran must leave its result
  or the
  merge fails. `parallel` mode is
  as before: each shard has its own Mac
  there, and a unit job would be one
  more.
- **Evidence:** the baseline below. The
  first count, on Dec 20, was 14 runs and
  about 170 Mac minutes in three apps in
  36 hours.
- **Effort:** low to medium: the `unit` and
  `rest` shards in `run-tests.sh`, the
  step order in `app-ci.yml`, and
  `test_shards.py`.
- **Risk:** low. A unit session launches no
  app through XCUITest, so it adds no
  launch-stall exposure. A push whose unit
  tests fail no longer learns in the same
  run whether its UI tests pass too: 15
  of the baseline's 82 failed main
  sessions had a UI failure beside the
  unit one.
- **Why here:** the largest saving that is
  fully in CI's hands, and it cuts the wait
  for a failed run's result right away. It
  stays ahead of screen jumps, which need
  changes in each app.

#### Baseline (before)

Every `iOS` run created from Dec 19, 2026
(00:00 UTC) to Dec 22 (09:45), each
attempt of `Build & Test` counted on its
own, read from the job's steps and log. A
job is "unit only" when a unit test
failed and no UI test did, in any session.
Many ended as cancelled (a newer push)
after every test step had finished; they
count by their steps.

| Repo | Runs | Jobs run | Main failed | Unit only | UI min after (low) | (high) |
|---|---|---|---|---|---|---|
| hold-the-exif | 95 | 81 | 22 | 19 | 150 | 274 |
| program-flies | 102 | 72 | 22 | 16 | 143 | 253 |
| one-very-last-story | 89 | 75 | 17 | 8 | 92 | 147 |
| less-money | 67 | 58 | 12 | 8 | 54 | 127 |
| novarena | 127 | 110 | 9 | 3 | 41 | 57 |
| ios-template | 50 | 31 | 0 | 0 | 0 | 0 |
| All | 530 | 427 | 82 | 54 | 480 | 858 |

- **The saving:** 54 jobs failed only in
  unit or snapshot tests, and their UI
  sessions then used 480 to 858 Mac
  minutes in 3.4 days: 9 to 16 minutes of
  a 20-minute job. The low figure is the
  `ui` and `localization` steps plus the
  UI tests' own seconds in the main
  session; the high one adds all of the
  main session but its unit tests'
  seconds, some of which the unit session
  keeps.
- **What failed:** 42 of the 54 had a
  missing reference image (a new screen's
  first push; for 35 it was the only
  failure), 7 more another snapshot or
  poster failure, and 5 only other unit
  tests.
- **The other 28 failed main sessions:** 10
  failed in UI tests alone; 15 in unit
  and UI tests (their UI sessions would be
  skipped too, uncounted here); 2 without
  a failed test (novarena 50434586986 hit
  the step's time limit, less-money
  50973999004's unit test runner hung);
  1 was still running.
- **Examples:** program-flies 50616641316
  (16.6 minutes of UI tests after a missing
  image), hold-the-exif 50485487506
  (`SessionTests`, 8.7), novarena
  50520690806 (`FightSpeedTests`, 13.6).
- **An empty session isn't free:** in
  hold-the-exif and program-flies every UI
  class but `LocalizationTests` is in
  `ui-tests`, so the main session ran no
  UI test, yet started the UI test runner
  ("Executed 0 tests"; 133 s in one
  hold-the-exif log). From review of #66:
  `Test (rest)` is skipped for such an
  app, so those two apps lose that
  session on every run, passing or not.

#### Result (after)

- **A passing run runs every session**
  (#66, run 51025614178, the template
  with `ui-tests` set): `Test (unit)`,
  `Test (rest)`, `Test (ui)` and `Test
  (localization)` each ran and passed, in
  that order; the merge took all four and
  the coverage gate read 697 of 697
  lines, which the unit session alone
  can't reach.

  | Step | Before (6 runs) | After |
  |---|---|---|
  | `Test (main)` | 392 to 510 s | none |
  | `Test (unit)` | none | 257 s |
  | `Test (rest)` | none | 93 s |
  | `Test (ui)` | 30 to 236 s | 34 s |
  | `Test (localization)` | 67 to 246 s | 70 s |
  | All test steps | 529 to 769 s | 454 s |
  | `Build & Test` | 760 to 996 s | 612 s |

  Before: the six latest green runs, Dec
  21 (50698562543 to 50904128963). One run
  after, on runners whose times vary this
  much, shows no added cost, not a
  saving: the extra session's start is
  within the noise.
- **What a unit failure now costs:** the
  unit step, 257 s here. Its session took
  62 s (19 tests, 10 s of test time); the
  193 s before it were `run-tests.sh`
  waiting on `simctl list` while the
  simulator booted, a wait the first test
  step had before too. Against the
  baseline's 9 to 16 minutes of UI
  sessions after a unit failure, that
  whole time is saved: about 480 to 860
  Mac minutes over the baseline's 3.4
  days.
- **The skip, proven without a red run:**
  `test_shards.py` runs `Build & Test`'s
  own test steps from `app-ci.yml` with
  `run-tests.sh` and a stand-in
  `xcodebuild`. With a failing unit test,
  one session starts (`unit`), no `ui`
  output is written, the UI steps, the
  merge and the coverage gate don't run,
  and `Save snapshot images` and `Upload
  snapshot diffs` do. With all passing,
  the sessions and the merged bundles
  are the four above; a failed UI session
  still lets its siblings run; a
  recording runs only `unit`.
- **No tests for `rest`, on real Xcode**
  (run 51037244310): for one run the
  template named both of its UI classes
  in `ui-tests`, as hold-the-exif does.
  `Test (unit)` logged "the rest session
  is skipped", `Test (rest)` showed as
  skipped, `Test (ui)` and `Test
  (localization)` passed, the merge took
  the three results and coverage stayed
  697 of 697. The setting was reverted
  after.
- **Measure in apps, after the release:**
  for each job whose `Test (unit)`
  failed, the UI steps show as skipped
  and the summary says "UI tests
  skipped"; compare such jobs' length
  with the baseline's 20 minutes.
- **Seen on the way, not changed:** that
  193 s wait for the booting simulator
  sits in every run's first test step.
  Worth a look under item 7 or 8.

### 3. Screen jumps, piloted in one app

- **Status:** released in v2.9.0 (Dec 21),
  adopted by program-flies in its PR #20
  (Dec 22). Its `Test (localization)` step
  took 21 min 48 s on a passing re-run
  (run 50826138379, attempt 2;
  `testEveryScreen` 619 s), and two first
  attempts ran into the 25-minute step
  limit (50826138379 attempt 1,
  50921801380). With jumps: 5 min 15 s
  (run 50933141271; `testEveryScreen` 283
  s). The other five apps have since
  wired it up too (all six list the
  package, read Dec 23), with #20 as
  the pattern. The jumps and the
  localization check are a package,
  `.github/packages/Screens`, that apps
  get with the template's `.github` at the
  release they pin, so later fixes come
  with a release bump. Each app adopts it
  once, in the same PR as v2.8.0's
  one-time `snapshot-status.yml` swap: list
  the package in `project.yml`, mark
  `ScreenID` as `Sendable` and
  `Jumpable`, add
  `screenJumps` and `AppLaunch.reset`,
  use `App.show` and the shared
  `LocalizationCheck`, and delete its own
  copies (one-hundo and novarena had
  their own jumps). A host whose `body`
  makes what the screen shows also counts
  jumps, so a jump to the screen already
  shown runs it again (`AGENTS.md`):
  novarena, hold-the-exif and one-hundo
  each needed that. An app that skipped
  it would keep launching once per
  screen, its localization step growing
  with each new screen.
- **Baseline:** `LocalizationTests` time in
  each app's latest passing `Build & Test`
  (Dec 20-21), screens at that commit:

  | App | Screens | Time | Run |
  | --- | --- | --- | --- |
  | template | 6 | 77 s | 50729908226 |
  | less-money | 15 | 215 s | 50724603078 |
  | hold-the-exif | 22 | 340 s | 50822624846 |
  | one-very-last-story | 26 | 380 s | 50821408466 |
  | program-flies | 58 | 905 s | 50814621164 |
  | one-hundo (jumps) | 38 | 201 s | 50810626880 |
  | novarena (jumps) | 50 | 258 s | 50824007398 |

  A launch per screen costs 13 to 16 s a
  screen; with jumps about 5 s. In
  program-flies the step grew from 6 min
  to 15 with its screens; two runs on Dec
  21 (50827718119, 50826138379) stalled
  in it and its re-run hit the 25-minute
  step limit.
- **Measure:** the same test's time (and
  UI test launches, 12 before in the
  template: 6 in `LocalizationTests`, 6 in
  the other classes; 5 after) on the
  template PR's run and on each app's
  first run with it, and how often the
  logged "Jump to ... failed" relaunch
  shows up.
- **Template result** (PR #63, run
  50858774904, against 50729908226):
  `LocalizationTests` 76.6 s with 6
  launches before, 69.5 s with 2 after
  (44.6 s in run 50852081205); all UI
  tests 180 s before, 152 s after;
  `Build & Test` 14 min 54 s before, 12
  min 52 s after. Six screens leave
  little to save; each further screen
  saves 13 to 16 s.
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
  (item 7) are in the localization shard.
- **Effort:** medium: template code plus one
  PR per app.
- **Risk:** state carried between jumps;
  one-hundo resets per jump and launches
  afresh when a jump fails.
- **Why here:** 3 to 5 Mac minutes a run in
  four apps and fewer stalls. The pilot
  ended up in program-flies, whose
  localization step was timing out, and it
  shipped as a shared package so later
  fixes need no app PR.
- **Follow-up: strict jumps for jump
  tests.** `ScreenJumping.show` falls back
  to a fresh launch when a jump fails and
  only logs it. That's right for general UI
  tests, but a test of the jump itself
  then passes without jumping:
  program-flies #20's
  `testJumpStartsAfresh` shows `.note`,
  closes its hint, shows `.note` again and
  checks the hint is back, which a fresh
  launch also does. Add a strict helper
  (or policy) to `ScreenTests` that fails
  when an app it already launched can't
  jump, and never counts a fresh launch as
  success. Test the in-process jump count
  advancing (`note 0` to `note 1`), the
  failure when a jump is blocked, and the
  reset of transient UI state. Adopt it in
  program-flies' `JumpTests` and in new
  apps' jump tests. `LocalizationCheck`
  already fails on a failed jump, so it
  stays as is. The logic ships through the
  package pin; apps change only the tests
  that need it.
  Released in v2.16.0:
  `ScreenJumping.jump(to:in:)`. It jumps
  within the app it's given and fails if
  it can't, and has no launch to fall
  back on, so nothing to mistake for a
  jump. `JumpTests` here test it once for
  every app: a jump shows the screen
  afresh, and one that can't be made
  fails.
  - Before it, five apps wrote their own
    `App.jump`, which calls `show` and
    checks the count of jumps went up by
    one, with a `testLaunchIsNoJump` that
    expects its failure. Dot found that
    test too loose in program-flies #48:
    its check of the count sat inside the
    expected failure, so either failing
    passed it. That PR was closed
    for the package's jump; the five
    had the loose one until v2.16.0.
  - **Done in each app's bump PR**
    (Dec 28), as the bump fails without
    it: Periphery reads the package too,
    and calls a
    jump no test uses unused code
    (one-very-last-story run
    52430485041). Nothing here showed
    it, as `Sample`'s tests use it.
    The sample's `app.jump(to:)` replaced
    `App.jump` and `jumps`, and
    `testLaunchIsNoJump` went, saving a
    launch (10 to 15 s) in every run.

### 4. Posters drawn with Core Graphics

- **Status:** released in v2.11.0 (#69).
  The drawing is `Poster` in the `Screens`
  package's `Posters` product:
  gradient, caption, phone frame, status
  bar and screen, drawn into a bitmap at
  each App Store size, with the saved
  file's check (`PosterFile`). No
  `ImageRenderer`, no redraw, no black
  check. The template's `AppStoreShots`
  is a thin caller (its shots, captions
  and colors); `Poster.swift` and
  `BlackImage.swift` are gone from its
  tests.
- **Adopting it, app by app:** not a
  blind copy. As of Jan 2, every app
  with posters has:
  - program-flies (#27), hold-the-exif
    (#23), one-very-last-story (#75) and
    less-money (#60) adopted it, one PR
    each: the
    `Posters` product listed for the unit
    test target in `project.yml`, the
    template's `AppStoreShots.swift`, the
    app's `Poster.swift` and
    `BlackImage.swift` deleted, and the
    App Store images recorded again
    (deleted in the PR).
  - one-hundo came last (#172, Jan 2,
    on v2.20.0). It had its own drawing,
    as it saves a third output, the
    iPhone Duo's inner screen, which
    `Poster` didn't draw until then
    (next point). It still used
    `ImageRenderer`, and a poster came
    out black on Jan 1 (run 53088754903,
    attempt 1). Now it takes the
    template's `AppStoreShots.swift`
    unchanged; its own `Poster.swift`
    and device list are deleted. Its 21
    images were deleted in the PR and
    drawn again in one Mac run
    (53265260218, reused by the images'
    commit): same names and sizes, and
    only the gradient's middle changed.
    No app draws a poster with
    `ImageRenderer` any more.
  - In one-very-last-story and
    less-money the run that drew the
    images passed the whole suite, with
    no black poster and no second try
    (52333985684, 52401338245), and the
    images' commit reused it: one Mac
    run each, after three and one
    cancelled waiting for a Mac.
  - novarena has no App Store posters:
    nothing to do.

  Later poster fixes come with a
  release.
- **The iPhone Duo (#106, v2.20.0):**
  `Poster` takes a `phone`
  (`PosterPhone`: the screen in points,
  its safe area, its corners, whether an
  island is drawn, and the sizes saved).
  `.iPhone` is the default and draws as
  before, pixel for pixel, so an app's
  calls and images don't change. `.duo`
  is the Duo open (669 x 951 points,
  saved at 2007 x 2853 as `-duo`, the
  one size App Store Connect's Duo slot
  takes; no island, as where it sits
  isn't known). `Sample`'s
  `AppStoreShots` draws every shot on
  `PosterPhone.all`.
  - An app gets Duo posters by taking
    the template's `AppStoreShots.swift`
    (one file, one PR an app; it can't
    come with a release, as the app's
    own file draws the screen): CI
    records the new `-duo` images as
    missing ones, and the iPhone images
    stay. The maintainer wants every app
    to have them (Jan 1). one-hundo has
    them (#172). Still to do, when asked:
    hold-the-exif, program-flies,
    less-money and one-very-last-story.
  - The Duo's safe area is an iPhone's,
    as Apple publishes none. Nothing has
    been seen on a real Duo or uploaded
    to App Store Connect's Duo slot.
  - Not done: a Duo look in `Looks`
    (one-hundo's snapshots have one).
    It is the app's own file too, and
    adds an image a screen; the
    maintainer hasn't asked for it.
- **What changed in the pictures:** the
  gradient's middle is a little bluer
  (Core Graphics blends the two colors
  differently from SwiftUI), and a
  caption of two lines breaks elsewhere
  (next point). Sizes, frame, status bar
  and screen are the same.
- **Follow-up, released in v2.16.0: even
  caption lines.**
  `Poster` filled a caption's first line,
  so a caption of two lines could leave
  one word on the second ("Every balance
  in one / place"); SwiftUI broke it
  evenly. Now `Caption` (in `Posters`)
  draws in the narrowest width that takes
  no more lines, never narrower than the
  longest word. A caption on one line, or
  with a hand break (`\n`), is drawn as
  before, so hold-the-exif's (all broken
  by hand) and program-flies' (one line)
  shouldn't change. The template's own
  ("Keep track of / everything") is
  already as even as it gets, so
  `CaptionTests` covers this, not its
  images.
  - The release that has it changes the
    App Store images of less-money (two
    captions) and one-very-last-story
    (one). Done in their bump PRs (#61
    and #77): the old images were
    deleted in the push that adopted the
    jump, so one full Mac run tested it
    and drew them.
  - Even isn't always the best reading:
    one-very-last-story's likely becomes
    "Play a story, a / turn at a time"
    (measured with a font like iOS's, not
    drawn). A hand break after the comma
    fixes it there.
- **A poster that can't be drawn** fails
  the test with no retry, and a saved
  image App Store Connect wouldn't take
  is deleted, so CI never commits one.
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

### 5. One Linux check job, one fetch

- **Status:** released in v2.12.0 (#75).
  It ships in `app-ci.yml` and
  `swiftlint.sh` alone, so an app needs
  only Dependabot's bump.
  - `Quick checks` is the one Linux job:
    a step each for `Line length`, `Test
    the scripts`, `String catalog`,
    `ShellCheck`, `actionlint`, `Runner
    labels`, and for code `SwiftLint` and
    `Screen list`. Each runs whatever the
    others found, so one run names every
    failure.
  - `Build & Test` (with `parallel`:
    `Build for testing` and `Release
    build`) needs it: a failed check
    starts no Mac. A recording with a
    failed check records nothing and
    keeps its label.
  - `Detect changes` saves the
    template's `.github` as the run's
    `ci-template` artifact (a tar, 30
    days); every other job unpacks it
    into `.ci`. A run reaches github.com
    for the template once, not once a
    job.
  - The image: `swiftlint.sh --key` names
    the cache key from the pin, the job
    loads the image from the cache on a
    hit, and on a miss pulls as before
    and saves it (`--save`). A PR's own
    save serves only that PR; the first
    run on `main` after a pin moves
    serves every PR.
- **Result** (#75, run 51472015729, a
  cache miss): `Quick checks` took 44 s
  (script tests 12 s, checkers 6 s,
  SwiftLint with its pull 10 s, saving
  the image 7 s). `Build & Test` was
  queued 52 s after `Detect changes`
  ended; before, it was queued in the
  same second. That is the cost on every
  passing run, close to the 40 s
  forecast. Linux jobs a code run starts:
  2, from 6.
- **Not shown on a real run:** a failed
  check skipping the Mac job, which
  would take a red run. `test_jobs.py`
  checks the wiring: each Mac job needs
  `Quick checks`, and none has a status
  function that would run it after a
  failure.
- **Measure in apps, after the
  release:** pushes whose `Quick checks`
  failed (each one a Mac job not
  started), and runs lost to a template
  or image download.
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
  checkout couldn't reach github.com. On
  Dec 21 one-hundo's `main` (run
  50833113142, after Dependabot's #142)
  failed in SwiftLint: pulling
  `ghcr.io/realm/swiftlint:0.65.1` timed
  out ("dial tcp ... i/o timeout") within
  30 s, though the same commit passed on
  the PR.
- **Also: cache the SwiftLint image.**
  `swiftlint.sh` pulls the image pinned in
  `.github/swiftlint/Dockerfile` from
  ghcr.io on every run. Save it with
  `docker save` to an Actions cache keyed
  on that pin, and `docker load` it before
  linting, so ghcr.io is reached only when
  the pin changes. This fits in the same
  shared Linux job, so it ships with a
  release and no app change.
- **Effort:** low to medium.
- **Risk:** the Mac job starts about 40 s
  later on every run. Job names change; the
  ruleset requires only `CI Gate` and
  `Snapshots`.
- **Why here:** cuts doomed Mac starts and
  most GitHub download failures, at a small
  cost in time on every run.

### 6. New snapshots: no second run

- **Status:** released in v2.13.0 (#76).
  It ships in `app-ci.yml`,
  `run-tests.sh`, `save-snapshots.sh`
  and `reuse.py`, so an app needs only
  Dependabot's bump. One Mac and the
  snapshot app only; `docs/CI-REUSE.md`
  ("A new screen's images") has the rule
  and why it is safe.
  - The unit session passes when missing
    images are its only failures, each
    has its new file, and the tests that
    drew them pass when run once more
    against them. It says how many it
    drew.
  - The rest of `Build & Test` runs. If
    it passes, the Mac job leaves the
    images as an artifact and the new
    `Save new images` job saves the
    evidence again with them, then
    pushes them.
  - That push's run reuses the suite:
    quick checks only, no Mac.
- **What changed since the ranking:**
  item 2 already cut the first run to
  the build and the unit session. So
  this saves less than the 17 to 20
  minutes forecast: the first run is now
  a full one, and the second costs no
  Mac. The saving is the first run's
  build, Release build and unit session,
  and one Mac start fewer for each new
  screen.
- **The run that drew the images ends
  cancelled**, by the run its own push
  starts, so its `CI Gate` never
  reports. The images' commit carries
  the green `CI Gate`.
- **Result** (#76): one image was
  deleted in the PR so CI had to draw
  it. Run 51496108451: the unit session
  said "Drew 1 new snapshot images; no
  other test failed" and passed, all
  four sessions and both gates ran,
  `Build & Test` passed in 16 min 11 s,
  and `Save new images` (22 s) saved
  the evidence again and pushed the
  image. Its `CI Gate` was cancelled 3 s
  later by run 51498806337 on the
  images' commit, which reused the
  suite ("Only docs and the new snapshot
  images that run drew itself were
  added"): no Mac job, `CI Gate` and
  `Snapshots` green. The image drawn was
  byte for byte main's.
- **After review** (#76): a count of new
  files is no proof each failure has its
  image, so the tests that drew images
  now run once more against them before
  the session passes. With five images
  deleted across two test classes (run
  51503756248), that second run took 15
  s, "Drew 5 new snapshot images; no
  other test failed, and those tests
  pass against them", and run
  51505880759 on the images' commit
  reused the suite. After the merge,
  `main` (run 51508957724) reused the
  same run.
- **Measure in apps, after the
  release:** for each "Record snapshot
  images" commit, whether its run
  reused the suite, and the Mac minutes
  of the run that drew them.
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

### 7. Find the launch-stall cause

- **Status:** the logging is released
  (v2.10.1, #68). Before a shard runs once
  more, `run-tests.sh` moves the first
  try's `build/test.log` and result
  bundle to `build/stalls/<shard>.*`,
  and `Upload stalled tries` saves them
  as the `stalls-<attempt>` artifact
  (with `parallel`,
  `stalls-<shard>-<attempt>`) for 7
  days, whatever the job's result. The
  attempt is GitHub's, 1 unless the job
  was re-run, so each keeps its own. No
  artifact for an attempt means it ran
  no shard again.
  On Dec 22, three of six Mac runs of
  #66 ran a shard again, and one took 26
  minutes for it.
- **First artifact, first finding**
  (#68, run 51152331497): `localization`
  stalled ("does not have a process ID",
  200 s), ran once more and failed in 22
  s: "Failed to get background assertion
  for target app with pid 17266". That
  pid lies between the first try's
  xcodebuild (16630) and the second's
  (21237), so it is the app the first
  try launched and never got hold of,
  still running. So before running a
  shard once more, `run-tests.sh` now
  ends the app at the shell (`xcrun
  simctl terminate`, 30 s at most). One
  run is the evidence so far: read the
  next artifacts to see whether second
  tries still fail this way. Ending the
  app after every shard, the suspect
  below, is not built.
- **Three artifacts read** (Dec 24; the
  logs, not the result bundles): runs
  51152331497, 51218167159 and
  51472453070, all in this repo.
  - The same stall each time:
    `localization`, in the session's
    first launch, "does not have a
    process ID" after 196, 141 and 176
    s. No other shard, no other sign.
  - The app left running (the first
    finding) is not the rule: in the
    two runs since `run-tests.sh` ends
    the app before the second try,
    `simctl terminate` found "nothing
    to terminate", and both second
    tries passed (the test in 47 and
    79 s).
  - A stall costs about 7 minutes
    before the second try starts (from
    the end of the session before it
    to the warning: 6 min 57 s and 7
    min 23 s), though the launch wait
    is only 2.5 to 3. The rest is
    xcodebuild before the test starts
    and after it fails.
  - So the suspect below is neither
    shown nor ruled out: nothing was
    running by the time the first try
    had failed, which says nothing
    about the moment of the launch.
    The next step that could tell is
    cheap: log `simctl spawn ...
    launchctl list` (or the app's
    process) just before the
    localization session, and read it
    in the next stall.
- **Released in v2.14.2 (#79):** before
  each
  try of a session, `run-tests.sh`
  (`seen`) reads the simulator's
  services and the Mac's load. The log
  gets one line every time ("Before the
  localization session: app running:
  no; load: ..."), so a stall has tries
  that didn't to compare with, and a
  stalled try's `stalls` artifact gets
  the whole of it
  (`<shard>.before.txt`: the services
  and the Mac's 20 busiest processes).
  It only reads, takes 20 s at most and
  can't fail a run. Since #79, "yes"
  needs the app's own label with a
  process ID, and "no" both the app's
  ID and the whole list. **Shown on real
  runs (PR #79):** with the app not
  running, each session says "no" (run
  51638299504); with the app launched
  on purpose before the localization
  session (a probe commit, since
  reverted), it says "yes" (run
  51653464702: `UIKitApplication:` and
  the bundle ID among the services).
  Right after the boot, the simulator
  once took over 20 s to answer:
  "unknown", not "no". **One trial of
  the suspect:** in that probe run the
  app was running when the localization
  session began, and the launch didn't
  stall (one run: no proof either way).
  **To read at the
  next stall:** was the app running
  before the try that stalled, and was
  the load higher than before tries
  that didn't.
  - No stall artifact since Dec 24
    02:09 UTC, across the Mac runs of
    #76 and #77.
- **Read with the logging (Dec 25):**
  the first stall since v2.14.2, run
  51738662379 (`32c140b`, #80).
  - The app was not running before the
    try that stalled ("app running: no",
    and no entry of it among the
    simulator's services). The leading
    suspect, the last session's app
    still running, is ruled out for
    this stall.
  - The load was the usual (350 before
    the stalled try, 300 before the
    second, which passed in 78 s).
  - xcodebuild itself was slow: started
    at 06:33:12 UTC, its first line at
    06:36:43; then the launch got no
    process ID for 156 s.
- **Released in v2.15.2 (#83): the
  Mac's busiest processes, every
  session.** In
  that stall they were Spotlight's
  indexers (seven `mdworker_shared`,
  started 20 s before) and two Mac
  services just started, but a stalled
  try was the only one whose processes
  were kept, so nothing says whether
  they always are. Each session's log
  now has them, folded ("The Mac's
  busiest processes before the ...
  session": 20, by name, with CPU and
  time running); the artifact keeps
  the whole paths. To read with the
  trial's count: what a stalled try has
  that the same session's other tries
  don't.
- **Six stalls side by side** (this
  repo's four artifacts and
  one-very-last-story's two, Dec 22 to
  25): every one is the `localization`
  session, in its first launch (five
  "does not have a process ID" after
  141 to 196 s, one launch that took
  188 s and then "Failed to
  terminate"); every second try
  passed. None in `unit` or `rest`,
  though `rest` also begins with a
  launch and makes many more. Two were
  at the same time in two repos (Dec
  25, 06:31 and 06:33 UTC).
- **The rate (Dec 18 to 25,** jobs with
  the "once more" warning, which also
  counts the rarer runner and simulator
  retries): 53 of 485 Mac test jobs,
  11%.

  | Repo | Jobs | Stalled |
  | --- | --- | --- |
  | ios-template | 51 | 7 |
  | one-very-last-story | 88 | 15 |
  | program-flies | 59 | 14 |
  | hold-the-exif | 62 | 6 |
  | less-money | 217 | 10 |
  | one-hundo | 8 | 1 |

  At 2.5 to 4 minutes each, two to
  three hours of Mac time a week.
  novarena was not counted.
- **Two suspects now:** the session's
  launch itself (the only one in the
  pseudo-language: its first launch may
  make the simulator do work that now
  and then hangs, done by the second
  try), or its place (last, on a Mac
  loaded the longest).
- **Trial, released in v2.15.1 (#81,
  Dec 25, 21:33 UTC):** on
  one Mac the localization session
  runs before `rest`. Nothing else
  changes: the same sessions, tests
  and time, and a failed one still
  lets the other run.
  - **What it can show:** evidence, not
    the cause. Stalls that stay with
    `localization` point at its own
    launch; stalls that move to `rest`
    point at its place. Neither names
    the mechanism, and the place is not
    simply load: in #81's own run the
    load was 521 before `unit`, 547
    before `localization` and 442
    before `rest`, so it need not rise
    with the order.
  - **How to read it:** for each
    session, first-launch stalls per
    one-Mac job that ran it, in jobs
    that ran the old order and jobs
    that ran the new (read from each
    job, below), in the same apps.
    Count only first-launch
    stalls ("does not have a process
    ID", the launch timeout, "Failed to
    terminate" in a session's first
    launch): leave out the retries for
    a runner that didn't start or a
    simulator that dropped out, and a
    UI query that timed out inside a
    test, which is no retry at all. The
    11% above counts every "once more"
    warning and doesn't split by
    session, so it is not that
    baseline: count it again this way
    from the same weeks' logs when the
    trial is read. Leave out parallel
    mode, where the order doesn't
    change.
  - **What follows:** nothing is
    decided by it alone. A throwaway
    launch in the pseudo-language
    before the session (10 to 15 s a
    run) is worth trying only if the
    stalls clearly stay with
    `localization`; if they move or
    spread, look at the place first.
  - **The count was owed** (done Dec
    28: "The count", below). As
    planned on Dec 26: not run yet,
    and nothing is scheduled to run
    it. When: a few days after
    Dec 26. Where: the six repos of
    the rate above and novarena, which
    that rate left out.
  - **Before starting, in a new
    session:** it has only this repo.
    Ask the maintainer to let it
    attach the six app repos
    (gastly92/novarena,
    one-very-last-story, one-hundo,
    program-flies, less-money,
    hold-the-exif), with API access:
    git-only read access can't list
    their Actions runs (403). Only
    read there. The numbers under
    "First runs" below were read from
    logs in a session that is gone;
    GitHub has the runs.
  - **Which order a job ran** is read
    from the job, never from a date:
    in its steps (the jobs API lists
    them in the order they ran), `Test
    (localization)` before `Test
    (rest)` is the new order, after it
    the old. A date would mix the two:
    #81's own runs (51829956613,
    51832456440) ran the new order
    before the merge, a bump PR runs
    v2.15.1 before it merges, and an
    older branch or a re-run still
    runs the old order afterwards.
    Leave out a job that ran only one
    of the two sessions, or neither
    (unit failed, cancelled, an app
    with no `rest`).
  - **Landmarks, not the split:** this
    repo's `main` has the new order
    from `19184f0` (Dec 25, 21:12
    UTC), and v2.15.1 was published at
    21:33 UTC. On Dec 25, 22:20 UTC,
    no app's default branch had it
    (pins from v2.9.0 to v2.15.0).
    The apps moved on Dec 26 (UTC),
    all to v2.15.2, the trial and the
    logging in one bump:

    | App | PR | `main` from | At |
    | --- | --- | --- | --- |
    | hold-the-exif | #29 | `de43e8c` | 01:55 |
    | program-flies | #35 | `dca76a6` | 01:55 |
    | one-very-last-story | #58 | `7f3e30d` | 01:56 |
    | novarena | #143 | `955aabd` | 01:56 |
    | less-money | #48 | `8b74e10` | 02:41 |
    | one-hundo | #151 | `cf0a670` | 02:41 |
  - **How:** as in "How to read it",
    from each job's "once more"
    warning and its log (the warning
    names the session; the log, or the
    `stalls` artifact for 7 days, says
    which kind of retry). Write the
    two rates for each session here,
    old order and new, with the number
    of jobs behind each, repo by repo.
  - **How the first rate found its
    jobs** (the script is gone; this
    is what it did, to start from):
    each repo's runs created since a
    date (`actions/runs?created=>=`),
    of `ios-build.yml` and
    `record-snapshots.yml`; in each,
    the jobs named `Build & Test` or
    ending `/ Test` that passed or
    failed and ran at least one test
    step; a job counted as stalled if
    any of its annotations
    (`check-runs/<job id>/annotations`)
    said "once more" or "stalled". The
    count owed needs more than that:
    the order from the job's steps,
    the session from the warning, and
    the kind of retry from the log.
    In-test recoveries ("Long-press
    read as a tap", "Tap on a field
    lost", "Poster came out black")
    are only log lines, never that
    warning: don't count them.
  - **First runs on the new order
    (Dec 25 and 26):** no launch stall
    in seven one-Mac jobs, 21
    sessions: this repo's #83
    (51861276239) and the six bump
    PRs (novarena 51870049463,
    one-very-last-story 51870063883,
    one-hundo 51870099667 and
    less-money 51870164075, both on
    attempt 2 after no Mac was
    assigned, program-flies
    51870124769, hold-the-exif
    51870196178). Too few to say
    where stalls land, at about one
    job in nine. What they do show:
    - The app was running before none
      of the sessions that could be
      read. Two of the seven `unit`
      sessions said "unknown" (#83's
      and less-money's): the
      simulator's list wasn't read
      that early. Why isn't known.
    - Spotlight's indexers
      (`mdworker_shared`) were among
      the busiest before 10 of the 14
      UI sessions, up to 13 of the 20
      rows, and before no `unit`
      session. None stalled, so they
      don't mark a stall.
    - Widget extensions and
      `diagnosticd` lead most lists:
      what a session that runs fine
      looks like.
    - Load before a session: 278 to
      645.
    - Five in-test recovery lines, of
      three kinds, none a launch
      stall and none counted. Three
      "Long-press read as a tap": this
      repo's #83 (23:14 UTC; here one
      test taps first on purpose, so
      every run has it),
      one-very-last-story (00:44) and
      one-hundo (02:24; whether those
      two apps keep such a test was
      not checked). One "Tap on a
      field lost": one-hundo (02:24).
      One "Poster came out black":
      less-money (02:21), which still
      draws with its own copy. The
      other three jobs had none.
- **The count (Dec 28):** one-Mac `Build
  & Test` jobs from Dec 18 to Dec 28,
  11:20 UTC, in the six apps and this
  repo. The order is read from each
  job's steps; a stall is the "An app
  launch stalled" warning, which names
  the session. A session counts when
  its step passed or failed.

  | Order | Jobs | With a launch stall |
  | --- | --- | --- |
  | Before v2.10.0 (main, ui, localization) | 433 | 49 (11.3%) |
  | Old (unit, rest, ui, localization) | 80 | 9 (11.3%) |
  | New (unit, localization, rest) | 91 | 5 (5.5%) |

  By session, stalls of sessions run:

  | Order | First UI session | `ui` | Last session |
  | --- | --- | --- | --- |
  | Before v2.10.0 | main 6 of 433 | 12 of 234 | localization 33 of 368 |
  | Old | rest 1 of 80 | 1 of 41 | localization 8 of 80 |
  | New | localization 3 of 91 | none | rest 2 of 91 |

  New order, by repo (jobs; stalls in
  localization, in rest): hold-the-exif
  12; 1, 1. novarena 13; 1, 1. one-hundo
  11; 1, 0. program-flies 25; 0, 0.
  one-very-last-story 19; 0, 0.
  less-money 8; 0, 0. ios-template 3; 0,
  0. Old order, localization: this repo
  5 of 26, one-very-last-story 2 of 9,
  less-money 1 of 12, the others 0 (rest
  and ui: this repo, 1 each).
  - **What it says:** localization
    stalled less once it ran first (3.3%
    from 9 to 10%), and `rest`, now
    last, stalled 2 times in 91 where
    it had once in 80. So the place
    counts, more than the session's own
    launch. Few jobs: evidence, not
    proof.
  - **Still a session's first launch,
    every time.** The five stalled tries
    kept (`stalls` artifacts, read Dec
    28): three in localization's only
    test, two in the first test of
    `rest` (hold-the-exif 51904249042,
    novarena 52161087216 attempt 5),
    whose later tests then passed. Three
    said "does not have a process ID",
    two Xcode's launch timeout.
  - **A stall in `rest` costs more:** the
    whole session runs again, 9 and 14
    minutes in before the warning.
  - **A stall twice:** one-hundo
    51977080856 stalled in localization
    on both tries and failed. The rule
    gives one more try, so it stood.
  - **The other retries, left out
    above:** "The UI test runner didn't
    start" 3 times in 91 jobs on the
    new order (localization 2, rest 1),
    none in 80 on the old, 4 in 433
    before. Each was "The test runner
    crashed while preparing to run
    tests", 4 to 5.5 minutes into
    xcodebuild. With them, jobs with any
    retry: 12.5%, 11.3%, 8.8%.
  - **What the logging says** (v2.15.2:
    313 tries, 188 of them of a UI
    session, 8 retried): the app was
    running before none (21 `unit`
    tries and one of localization said
    "unknown"). Load before the 5
    stalled tries: median 381, before
    the 180 that ran fine 439. No
    process marks a stall: Spotlight's
    `mdworker_shared` was among the
    busiest before half the tries that
    ran fine and 2 of the 8 retried;
    `diagnosticd` and `apsd` before
    all of both.
  - **So:** the samples taken before a
    session give no evidence for #79's
    suspects (the app left running,
    the load) or for Spotlight. They
    don't rule out contention during
    the launch itself: five stalled
    tries, one reading each, taken
    before the launch began. The next
    logging has to tell them apart
    while a launch stalls (the
    simulator's log, or a sample of
    what holds the launch), saved
    with the stalled try. Not needed:
    Xcode saves both (next).
  - **Keep the new order for now:** on
    the lower rate of jobs with a
    stall seen so far, not a proven
    gain. `rest` stalled more than
    before, and each stall there costs
    a whole session again. Count again
    with more jobs.
- **Found: the app did launch** (Dec 30,
  from the 17 `stalls` artifacts still
  kept, Dec 23 to 28). When a launch
  fails, Xcode saves a five-second
  sample of every process on the Mac
  (`spindump`) and its own session log
  in the result bundle, so no new
  logging was needed.
  - **"Does not have a process ID"** (9
    of the 17): all 12 launches that
    failed this way had started the app,
    1 to 31 s after XCTest asked.
    XCTest then waits 60 s for the
    simulator to report it running. The
    report came 73 to 187 s after the
    launch in 7, 484 s in one, and not
    before the test ended in 4. In the
    6 launches of those same sessions
    that worked it took under 1 s.
  - **What holds the report up:** it
    goes through `runningboardd` and
    `testmanagerd`, partly on threads of
    the lowest priority (4), which run
    only when nothing else wants the
    CPU. 14 of the 15 samples show 230
    to 600 such simulator threads ready
    to run and given no CPU for over
    3 s before the sample, some for
    minutes, with `testmanagerd`'s,
    `runningboardd`'s or SpringBoard's
    among them. The 15th
    (one-very-last-story 51727785729)
    has 57, and shows the report itself
    waiting on `runningboardd`.
  - **Not proven:** Xcode samples only
    failed launches, so none shows a
    good one to compare. The sampler
    itself takes about a quarter of the
    CPU while it runs, so the samples
    don't say what kept the Mac busy
    before. The waits do predate it.
  - **Why load didn't show it:** load
    counts the threads waiting, not
    whether the lowest ones get a turn.
  - **Xcode's launch timeout** (3 of the
    17): the launch itself took 83 to
    151 s, past the same 60 s. Samples
    show the same waiting; likely the
    same cause, at an earlier step.
  - **The other 5:** the test runner
    didn't start (3) and "Failed to
    terminate" (2). No sample, not
    explained.
- **Options, `stall-fix`** (the first
  chosen, Dec 30):
  1. **Wait for the late report**: in the
     shared
     package, when a launch fails with
     exactly this message, wait up to
     about 3 more minutes for the app to
     be reported running, then go on.
     Tied to a detected sign, never
     blind. In 7 of the 12 it would
     have come within 187 s, saving the
     session's second run, which stays
     for the others.
     **A trap, seen in CI** (#97, run
     52657529072, with a stall forced by
     freezing `testmanagerd`): marking
     the failure expected isn't enough.
     XCTest throws to end the test
     anyway, whatever
     `continueAfterFailure`, and the
     test then passes with nothing
     checked. So a small Objective-C
     function, `LaunchCatching`, catches
     it, for this message only.
     **Proven, forced** (runs
     52661367993 attempt 2, and
     52688775492: 100 s): in `rest`,
     with `continueAfterFailure` off,
     the report came 254 s after the
     launch; the test went on, did its
     steps, and the 7 after it passed.
     A third time by accident (run
     52719405288 attempt 4, #99): after
     276 s, and the 10 after it passed.
     No real stall has met it yet.
     **When no report comes** the test
     fails and must end there: localization
     goes on after a failure, so it would
     add errors of its own, and the shard
     would then not run again (it does
     only when a stall is the one failure,
     before any UI test passed). So
     `LaunchCatching` lets XCTest's throw
     through (Dot's review of #97).
     **No app edits** (#98): the first
     version needed `launchPatiently()` in
     each app's `App.start`. Now the
     package replaces what `launch()` does
     (`LaunchReplacing`, Objective-C) when
     `App.start` calls
     `ScreenJumping.forget()`, as all six
     apps' do right before they launch
     (read Dec 30). It covers every later
     launch in the session too, such as
     one-very-last-story's plain
     `app.launch()` in a test.
     **Proven, forced** (run 52699068399):
     v2.16.0's sample app, its code as
     released, with the new package. In
     `rest` the report came after 101 s
     and the test went on; localization,
     told no report came, failed with that
     one error, ran once more and passed.
     **Proven once, forced** (run
     52688775492): localization's launch
     stalled, and the package was told no
     report came, skipping its 3 minutes.
     The test failed with that one error
     and no step after it; the shard ran
     once more and passed.
  2. **Wait before the session** until a
     lowest-priority command gets a
     turn. It might prevent both kinds,
     but costs time in every run, and
     nothing shows yet how long.
  3. **Leave it:** the second run
     already saves most jobs.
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
  items 3 and 8 already cut the number of
  launches.

#### The failures nobody had read

Read on Dec 30: every job that failed in
`Test (rest)` in the runs created from Dec
26, 02:41 to Dec 28, 11:20 UTC. 15 jobs,
not the 11 first counted: two are later
attempts of novarena run 52279616419, and
two were in runs a push then cancelled.

- **Real, 10:** eight in program-flies (a
  long playthrough test of screens being
  written, each fixed in the app or the
  test by a later commit), one test in
  less-money that could never pass, one in
  novarena that looked for old text.
- **Slow runner, 1:** novarena
  52161087216, `testBacksAway`: queries
  took 5 to 15 s each. Attempt 5 passed.
- **No answer, 2:** one-very-last-story,
  "An app that stops answering" below.
- **Out of time, 2:** novarena
  52279616419, attempts 4 and 7. One test
  stalled, the other 46 passed, and the
  second run of all 47 hit the step's 25
  minutes. A third the same day, run
  52339404229: 4 of 48 stalled. The three
  jobs took about 2 hours of Mac time.
  Two were late launches (v2.17.0 may
  save those), one a hung close (it
  doesn't).

**Built:** after a stall in `rest` or
`ui`, only the stalled tests run again
(`launch-stall.py` names them from the
log, and names none unless every other
test ended), and `xcresulttool merge`
joins both tries' results for coverage.
If a test didn't run or the results can't
be joined, the whole session runs, as
before. The two UI steps' limit is 35
minutes, not 25: one first try alone took
24 min 47 s, and a passing `rest` 23.8.

**Proven, forced** (#99, run 52760562227
attempt 2, `testmanagerd` frozen at
`rest`'s first launch): `testAddsAnItem`
failed with "never reported running", the
10 tests after it passed, and it alone
ran again and passed. That took 35 s from
the warning to the joined results. The
first try covered 572 of the app's 697
lines, the second 328, joined 575: the
coverage gate needs both, and passed at
697 with the other sessions.
**Seen on the way:** the freeze lasted
518 s and the test failed only after it
ended, not after 60 + 180 s. So while
`testmanagerd` itself hangs, the waits
don't end on time; what bounds them is
the step's 35 minutes.

### 8. `ui` classes in the main session

- **Status:** released in v2.14.0 (#77).
  It ships in `app-ci.yml` alone: the
  one-Mac job sets no `UI_TESTS`, so
  `run-tests.sh` skips no class in the
  rest session and the `Test (ui)` step
  is gone. With `parallel` nothing
  changes. An app needs only
  Dependabot's bump, and keeps its
  `ui-tests` setting (it still balances
  `parallel`, and stays in the
  evidence).
- **Before** (run 51496108451, Dec 24):
  `Test (rest)` 105 s and `Test (ui)`
  47 s, for the one class in `ui-tests`
  here, `SettingsTests`.
- **After** (#77, run 51626828209):
  `Test (rest)` 132 s with
  `SettingsTests` in it, no `Test (ui)`:
  20 s less than the two together. One
  run on each side, on runners whose
  sessions vary by more than that (the
  localization session took 272 s
  before and 75 s after), so read it as
  "one session fewer", not as a
  measured saving. Coverage and both
  gates passed.
- **Since this ships, this repo's CI
  runs no `ui` shard**: that path of
  `run-tests.sh` is covered by
  `test_shards.py` and by apps with
  `parallel` alone.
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

### 9. Cache key without the version

- **Status:** released in v2.10.1 (#68).
  The key hashes `project.yml` without its
  `MARKETING_VERSION` and
  `CURRENT_PROJECT_VERSION` lines. Every
  app's key changes once with the
  release, so its first `main` run after
  the bump builds without a cache and
  saves the new one.
- **Result** (each repo's last five green
  PR runs with a Mac, read Dec 30): all
  hit in ios-template, less-money,
  one-hundo, one-very-last-story and
  program-flies; 3 of 5 in hold-the-exif
  and 2 of 5 in novarena. The five misses
  came just after the key changed: a PR
  that changed it itself, or later ones
  while `main`'s refresh got no Mac.
  `Build` took 58 and 63 s with a hit in
  novarena, 103 to 126 s without; 77 to
  85 s and 80 to 149 s in hold-the-exif.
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

### 10. One Mac per push while recording

- **Status:** released in v2.15.0
  (#80). Of
  the two ways below, the second: the
  suite waits for the recording.
  - A push while the label is on starts
    a recording, as before. Its `iOS`
    run now cancels itself in `Detect
    changes` (`wait-recording.sh wait`),
    before any Mac job. `CI Gate` then
    reads cancelled, which the ruleset
    doesn't take: the commit can't merge
    untested, whatever `Snapshots` says.
    The hold logic is untouched.
  - Images changed: the recording pushes
    them, and that commit's run tests
    them, as before. One Mac run saved.
  - Nothing changed, or the label taken
    off by hand: no commit follows, so
    the waiting run is run again
    (`wait-recording.sh resume`, from
    `save-snapshots.sh` and from the
    `unlabeled` run). Only a first
    attempt waits, so it tests then, as
    does Re-run all jobs at any time.
  - A recording that fails keeps the
    label, and the commit stays
    untested and unmergeable until a
    push, or the label coming off.
  - It waits only where the same event
    starts a recording (`synchronize`
    with the label), the suite would
    run (code, nothing to reuse) and
    the PR isn't a fork's.
  - The two sides can't miss each other
    (review of #80). Before it cancels,
    `wait` reads the label and the PR's
    head again, as its event may be
    minutes old: off, or moved, and the
    tests run. `resume` runs once the
    label is off, and follows this PR's
    run (by PR number: two PRs can share
    a commit) to the end of its `Detect
    changes` before deciding, so a run
    still cancelling is started again
    and one that didn't wait is left.
    Before starting it, the head and the
    label are read once more.
  - The gain needs a push with the
    label already on. So add the label
    first, then push a visual change:
    recording, then one suite, where
    push-then-label ran a suite that
    failed on the old images first.
- **Shown on real runs (PR #80,
  Dec 25):** each with the label on,
  then a push.
  - Nothing changed (`c71587a`): `iOS`
    run 51718652952 cancelled itself in
    `Detect changes` (`CI Gate`:
    cancelled; PR blocked). Recording
    51718653019 found no new image, took
    the label off and ran that run
    again: attempt 2 ran the suite and
    passed. `Snapshots` was green from
    the recording's end and the PR
    stayed blocked until `CI Gate`
    passed.
  - Label off by hand (`184b767`): run
    51723603726 cancelled itself; the
    label's removal cancelled the
    recording, and the `unlabeled` run
    (51723744964) started attempt 2,
    which tested (cut short by the next
    push).
  - Images changed (`2ccfae4`, one image
    replaced by a wrong one on purpose):
    run 51723992499 cancelled itself;
    recording 51723992493 put the right
    image back in `473e952`, whose run
    51736560724 ran the suite and
    passed. One Mac run, not two.
  - Recording failed (the same
    recording's first attempt, cancelled
    waiting for a Mac): the label stayed
    on, `Snapshots` pending, `CI Gate`
    cancelled, PR blocked, until Re-run
    failed jobs an hour later.
- **Not shown:** parallel mode (the same
  `Detect changes`; script tests only),
  an app (apps get it with a release),
  and a PR without the snapshot app's
  secrets.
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

### 11. A Mac on `main` only when due

- **Status:** built, not released. Found
  on Dec 30, after the ranking; the
  maintainer agreed the same day.
- **Evidence:** a tested merge skipped the
  suite but still took a Mac for `Build
  for testing`, to save a build PRs start
  from. Runs on `main` in the seven repos
  from Dec 26, 02:41 UTC to Dec 30, 23:42:
  that job ran 36 times (median 2.6
  minutes) and 20 times got no Mac in 15
  minutes, 16 of those since Dec 29. Of
  the 28 red runs on `main`, 27 were only
  for lack of a Mac (these 20 and 7 full
  suites). A red run also costs the next
  docs-only merge its reuse
  (`docs/CI-REUSE.md`).
- **Change:** `Detect changes` lists main's
  saved builds and asks for a Mac only
  when none has the same packages and
  `project.yml`, or the newest is three
  days old (`build-cache.sh`, which also
  makes that part of the key). If the
  list can't be read, it refreshes, as
  before.
- **The key's order:** a Mac sorted the
  package files by its language, Linux by
  bytes. For novarena's 141 files that
  gave another key, so Linux would never
  have found its build. Both now sort by
  bytes: novarena's key changes once, the
  other six keep theirs (compared Dec 30).
- **Expected:** the same merges replayed
  under this rule: 21 refreshes for 57
  (one-hundo's superseded one included),
  and 11 without a Mac or cancelled for
  21. The replay starts with nothing
  saved in each repo, so it should
  overstate what's left.
- **Costs:** a PR may start from a build
  up to three days older, and rebuild a
  little more. The check for a newer iOS
  is in the same job, so its PR can come
  a few days later. A new Xcode is known
  only on a Mac: PRs build without a
  saved build until the next refresh.
- **Left:** a refresh that is due and gets
  no Mac still turns `main` red, and the
  next merge asks again.
- **Effort:** low. **Risk:** low.
- **To measure:** red runs on `main` and
  refreshes per merge, once apps have it.

### 12. Say what a time-out cut short

- **Status:** built, not released. The
  maintainer asked for it on Dec 30.
- **Evidence:** novarena run 52831851352,
  attempt 4 (Dec 30, on v2.16.0): `Test
  (rest)` hit its 25 minutes, and after 45
  minutes on a Mac the log said only
  "timed out". `run-tests.sh` prints a
  session's log at its end, which the
  limit comes before. No `stalls` artifact
  either. The one such step in the six
  apps' failed jobs from Dec 29 to 30.
- **Also found:** the limit ends the
  step's own shell, not `run-tests.sh` or
  `xcodebuild`, which that job's cleanup
  found still running. A localization
  check cut short would have shared the
  simulator with the session after it.
- **Tried on a Mac** (run 52890395241,
  with limits of 1 and 2 minutes): the
  first version named the running test,
  but left `run-tests.sh` going, which
  started another `xcodebuild`; told a
  session cut before its tests with the
  log of the one before; and printed
  hundreds of lines `xcodebuild` adds as
  it's ended.
- **Then fixed and shown** (run
  52896451226, with two tests made to
  sleep): each session told with its own
  running test and the results before it,
  its results closed within a minute or
  so, and nothing left running.
- **Change:** `cut-short.sh` ends that
  `run-tests.sh` and its `xcodebuild` (as
  Ctrl-C does, so it can close its
  results; two minutes at most), prints
  each test's result and the running
  test's steps, and keeps the log and
  results in the `stalls` artifact. The
  step still fails. With `parallel`, `Run
  tests` gets a 25-minute limit of its
  own and the job 32, so there is time to
  tell.
- **Effort:** low. **Risk:** low: it does
  nothing unless a session was cut.
- **Left:** why that session took so long
  isn't known; the next one will say.

### 13. `main` trusts a PR behind it

- **Status:** built, not released. The
  maintainer asked on Jan 1 why `main`
  ran the suite after a green PR.
- **Evidence:** GitHub runs a PR's checks
  on its branch merged into `main`.
  `reuse.py` compared main's files with
  the branch's alone, so after another PR
  merged (often the template's bump) it
  saw other files and ran the suite, on
  files the PR's run had just tested.
  Eight merges on Dec 31 and Jan 1, each
  on the very files its PR's run tested:
  less-money #67, #69 and #71,
  one-very-last-story #84 and #88,
  novarena #156, one-hundo #167 and
  program-flies #58. Three of them got no
  Mac.
- **Change:** `main` no longer reads the
  branch's files. It looks for the run
  whose evidence has its base, template,
  settings and files, as it did for a run
  that reused another. Apps get it with
  the bump alone.
- **Also closed** (Dot's review of #107):
  a change merged and undone on `main`
  while the PR was open left main's files
  equal to the branch's, and `main`
  skipped though the PR's run had tested
  them with that change. The evidence
  tells the two apart.
- **Checked:** the new rule, read-only on
  the last five runs of `main` in each of
  the six apps: all eight skip, and every
  run that skipped before still does.
- **Still runs the suite:** a PR whose
  last run started before the other
  merge, as nothing tested the two
  together, or whose evidence is over 14
  days old (new: the branch's files were
  enough before).
- **Effort:** low. **Risk:** low.
- **To measure:** full suites on `main`
  after a merge, once apps have it.

### Alongside: push once per round

- **Change:** a rule in `AGENTS.md`: each
  push starts a 15 to 25 minute Mac run and
  cancels the one in progress, so finish a
  round, run the local checks
  (`swiftlint.sh`, `check-lines.py`,
  ShellCheck), then push once.
- **Evidence:** 793 Mac minutes in 36 hours
  went to runs a newer push cancelled, the
  biggest single bucket. That is gross time
  spent on cancelled work, not a forecast:
  some later pushes follow useful CI feedback
  or were needed anyway.
- **Effort:** trivial.
- **Risk:** depends on every agent following
  it; no CI risk.
- **Why alongside:** it needs no CI change
  and blocks nothing, so it can ship now in
  parallel with the ranked items rather than
  as a step before them.

## The queue cancellation

No workflow setting makes GitHub wait longer
for a Mac, and automatic re-runs are ruled
out. What cuts exposure is fewer and shorter
Mac jobs: items 1 to 3, 5, 6, 8 and 10, and
pushing once per round. The five
cancellations fell on weekday afternoons UTC.

Since Dec 26 this is the largest loss:
44 jobs in 2.3 days ("Reassessed", at the
top).

A sixth wait, on Dec 21: one-hundo run
50833113142's `Build for testing` got no
Mac for 37 minutes and was cancelled with
no step run, after its SwiftLint job had
already failed (item 5). With item 5's
order (the Mac job starts only after the
checks pass) it would not have queued at
all.

## The tag after an upload

Found after the ranking, on Dec 21. Not
ranked: it costs no Mac time, but it turns
a good upload red. Released in v2.14.1
(#78):
`Tag the build` runs `tag-build.sh`,
which makes the tag with the API, takes
a tag already on the commit as made,
and otherwise warns and passes, the
summary naming the tag and commit to
make by hand (`test_tag.py`).

Not shown on a real upload: whether the
API takes a tag that `git push` refused.
It can only be shown by an upload whose
commit changed a workflow file since
the last tag, so the first app upload
after a release bump shows it. If the
API refuses too, that upload passes
untagged and says so, which is still
better than today's red run, and the
next thing to try is below.

- **Change:** in `app-upload.yml`, `Tag the
  build` makes the tag with GitHub's API
  (`gh api repos/$GITHUB_REPOSITORY/git/refs`
  with `ref=refs/tags/$tag` and
  `sha=$GITHUB_SHA`, `GH_TOKEN` set to the
  job's token) instead of `git tag` and `git
  push`. When the tag still can't be made,
  the step warns and the summary says the
  build was uploaded untagged, with the tag's
  name and commit, and the job passes.
- **Evidence:** program-flies run 50918545513
  (v2.8.0) uploaded build 12 ("Upload
  succeeded"), then failed in `Tag the
  build`: `refusing to allow a GitHub App to
  create or update workflow
  .github/workflows/ios-build.yml without
  workflows permission`. Its commit was the
  first upload after a Dependabot PR changed
  the workflow files; builds 7 to 11, with no
  workflow change since their previous tag,
  tagged fine. The job's token can't be given
  `workflows`: it isn't one of the
  permissions a workflow can ask for.
- **Apps:** only the pin moves. The step
  lives in `app-upload.yml`, and creating a
  ref needs `contents: write`, which each
  app's `testflight.yml` already grants its
  `upload` job. No app secret, permission or
  file changes.
- **Effort:** low: one step, the summary and
  `test_upload.py`.
- **Risk:** not yet shown that the API takes
  a tag that `git push` refuses. Prove it in
  the template before a release: tag a commit
  that changes a workflow file since the last
  tag, with the job's token. If the API
  refuses too, try the push from a full
  checkout (`fetch-depth: 0`), which is also
  only a pin bump. The last resort is the
  snapshot app's token with its `Workflows`
  permission; that one is more than a bump,
  as each app's `testflight.yml` would have
  to pass the app's two secrets.
- **Why the job passes untagged:** a red run
  invites "Re-run failed jobs", which would
  archive and upload again under the same
  build number (the run number doesn't change
  on a re-run), and App Store Connect refuses
  a build number twice. The tag is
  bookkeeping; the upload is the result.

## An app that stops answering

A UI test fails with "Failed to get
matching snapshots: Timed out while
evaluating UI query", after three tries of
about 31 s each. Seen three times, only in
one-very-last-story (all failed test jobs
of the six apps, Dec 26 to 30, searched
for it), each in another test:

- run 51904522423, Dec 26: `testPickModel`,
  after a jump. A re-run passed.
- run 52158488331, Dec 27, on `main`:
  `testLongPressDeletes`, after a long
  press. Not re-run.
- run 52643808823, Dec 30:
  `testPlaysAndResumes`, after a new
  launch and a tap. A re-run passed.

- **Not known:** whether the app froze or
  the simulator did: no results were kept.
  One app in six points at the app; the
  tests after it passing says nothing
  either way.
- **Built:** `run-tests.sh` keeps a session
  that failed this way, or by a failed
  jump, in the `stalls` artifact (7 days):
  the test's screenshots and the
  simulator's log. Nothing runs again.
- **Next time:** read them before
  re-running, and put the cause here. A
  freeze is one-very-last-story's to fix.

## A failed screen jump

A UI-test flake seen once, tracked here
apart from item 7. Since Dec 30 a jump
waits for its button (the last points,
below); nothing runs again for it.

- **What happened:** hold-the-exif PR
  #31, commit `50bb508`, run
  51943682946 of `iOS` (v2.15.2, one
  Mac), Dec 26. Attempt 1 failed
  `Build & Test` (job 160600300527):
  in the localization session,
  `LocalizationTests.testEveryScreen`
  failed after 394.5 s with one error,
  `[formats] Jump failed`
  (`LocalizationCheck.swift:75`). The
  unit and rest sessions passed.
  Attempt 2, Re-run failed jobs on the
  same commit with no change (job
  160607606676), passed: the same test
  in 349.3 s.
- **Not a launch stall:** the app had
  launched and its first screen was
  checked; a jump inside it failed.
  None of `launch-stall.py`'s signs was
  in the log, so `run-tests.sh` ran
  nothing again and saved no `stalls`
  artifact, as it should. The check behaved
  as designed too: a failed jump fails
  that screen, which alone gets a fresh
  launch; the screens after it go on
  by jumps within that app. Keep it out
  of item 7's count.
- **What the log holds:** `formats` is
  the second screen, so this was the
  session's first jump, within 20 s of
  the test's start, right after the
  first launch (on `start`, at 1.09 s).
  The activity log shows what followed:
  the check launched the app again on
  `formats` at 20.44 s (ending the
  first app, which was still running),
  and every later screen was reached by
  a jump in that second app, to the
  last one. Two launches in all.
  What the failed jump itself did is
  not in the job log, and attempt 1's
  result bundle was not kept. Before
  the session: "app running: no; load:
  568.87 332.00 154.78"; attempt 2,
  which passed, had 644.57, so load
  alone doesn't tell the two apart.
- **Not known:** whether the toggle or
  the screen's button wasn't there yet
  just after the launch, or a tap was
  lost; and whether it is tied to the
  first jump or to `formats`. One
  occurrence in one app.
- **If it comes back:** note the run,
  app, screen and attempt here before
  re-running, and save the result
  bundle or the test's full activity
  log if the tools allow. Two or more make it
  worth a change, and then the first
  is evidence, not a retry: e.g. the
  check logging what was on screen
  when a jump fails. A retry stays
  ruled by AGENTS.md: only tied to a
  detected stall sign, never blind. A
  re-run of the failed job by the PR's
  author is the answer meanwhile,
  reported as a re-run in the
  readiness comment.
- **Second occurrence, Dec 28, with a
  caveat:** this repo's draft #90 (an
  experiment that unloaded the Mac's
  `diagnosticd`; closed unmerged), run
  52292982489, attempt 3, job
  161810095483. `testEveryScreen`
  failed after 148.5 s with two
  errors: `[itemsEmpty] Jump failed`
  (`LocalizationCheck.swift:75`) and
  "Failed to terminate
  com.gastly92.sample:9917: Failed to
  terminate com.gastly92.sample:0"
  (`App.swift:36`). Unit and rest
  passed. Two errors, so no second
  try, as the rule says. Before the
  session: "app running: no; load:
  370.09 261.42 130.65". Not re-run:
  the PR was closed. It ran with the
  experiment's change, so it may not
  be the same flake; count it as half
  a second one. What was on screen
  when the jump failed is still not
  logged.
- **Seen in the log, twice:** here, in
  `testFailedJumpFails`, on Dec 30 (run
  52657529072, #98's branch) and Dec 31
  (run 52894425646, #101's), by UTC. The
  test launches the app and jumps at
  once. The jump found its toggle and
  stopped there, with no tap: `jump`
  looks once whether the toggle can be
  tapped (`isHittable`), and just after
  the launch it couldn't yet. A tenth of
  a second later the test tapped it. The
  test then failed as no jump button was
  open. The first case, above, was a
  first jump right after a launch too,
  so this may be its cause; its log
  can't say.
- **Fixed, not released:** the
  maintainer agreed on Dec 30. `jump`
  waits up to 5 s for the toggle to be
  ready, as it does for the screen's
  button. It waits for a condition and
  taps nothing twice. Apps get it in a
  release, with no edits. The cost: a
  toggle under an open menu takes 5 s to
  give up on.
- **To count, once apps have it:** the
  job log says "Jump to ... waited for its
  button: ready" (a run this saved), "never
  ready", and "Jump to ... failed;
  launching it", which no log showed for a
  test that passed.

## Smaller notes

- App pins are under where things stand,
  at the top. v2.6.0 added the docs-only
  push reuse (#57) and the repository
  setup check (#56), v2.7.0 item 1,
  v2.8.0 the shared Snapshots check;
  v2.9.0 item 3.
- Pages: on Dec 16 one-hundo's deploy
  (run 49854175584) failed twice because
  `actions/deploy-pages` listed the run's
  artifacts and found none, a moment after
  the upload finished; a manual re-run
  deployed. Decided Dec 17: no retry or
  script of our own; back the upstream
  fix instead (actions/deploy-pages issues
  #451 and #338, and PR #399, which deploys
  by artifact id). If it lands, pass the
  upload's `artifact_id` in
  `app-pages.yml`.
- A recording saves every image that
  differs by a byte, so now and then one
  that only differs by a runner's
  rendering: in PR #80's third trial it
  also saved an App Store poster (5,003
  of 3.8 million pixels, each at most 3
  levels of 255 off, in one strip). The
  comparison's precision lets such an
  image pass; a recording has no such
  allowance. Harmless, but a commit to
  look at; saving only images past the
  precision would avoid it. Not built.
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
- Translated screens (Dec 31): one-hundo's
  Korean work (its PR #117) left
  `run-tests.sh test screens` here, but
  it drew only for an app whose snapshot
  tests save the pictures themselves and
  that has a workflow to call it: app
  files, which a release can't reach.
  #104 copied both into the sample, so
  every other app would have needed a
  one-time setup. The maintainer asked
  for no follow-up in apps, so both
  moved behind what apps already have:
  the script launches the app's own
  snapshot tests in the language with
  recording on, moves the images they
  write to `build/screens` and puts the
  English ones back, and `Build & Test`
  runs it as its last step
  (`screens.sh`) in a PR that changes
  the catalog and in a run started by
  hand, on the Mac the tests have. The
  sample's `Looks` is as before #104,
  and `app-screens.yml` and
  `translations.yml`, never released,
  are gone. A language the built app
  has no folder for fails (it would
  show English: Dot's review of #104),
  as does one that saved no picture
  (`test_screens.py`). one-hundo's own
  workflow and `SCREEN_PREVIEWS` tests
  keep working (the script leaves
  pictures the tests saved themselves);
  dropping them is its planned cleanup,
  after it pins this, and
  hold-the-exif adds only its words.
  Once no app saves its own, the
  `SCREEN_PREVIEWS` path can go (a
  major). Cost: a run started by hand
  in a translated app draws them even
  when only the tests were wanted
  (CI's own push of images without the
  snapshot app included). The sample has
  English alone, so this repo's CI
  never draws: the proof is an app's
  run. A second language in the sample
  would fix that but hand every new app
  a language to keep translated, so it
  stays out.
