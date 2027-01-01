# Reusing a PR's iOS run

A push that changes only docs in a code
PR doesn't run the macOS jobs again when
an earlier run of the same PR passed them
on the same build inputs. `reuse.py`
decides, in `Detect changes`.

## The rule

Each PR run of `iOS` saves a
`ci-evidence` artifact saying what it
tests:

- the base commit and the PR's last
  commit (the two parents of the merge
  commit the jobs check out);
- the template's `.github` (workflows and
  scripts) at the revision the run uses;
- the settings: `parallel`, `ui-tests`,
  `compiled-strings`;
- a hash of every file of the merge
  commit but docs;
- the PR and the run.

A later run skips the macOS jobs only
when all of this holds for an earlier
run:

- the same workflow, on the same PR;
- completed and green (but for a run
  that drew new images, below);
- the same evidence, saved by that run
  for the commit it ran on;
- its own suite jobs ran once and
  passed: `Build & Test`, or with
  `parallel` `Build for testing`, each
  `Test (...)` shard, `Release build`
  and `Coverage`.

A green run that skipped those jobs is
never proof, nor is `CI Gate`. The search
goes past it, so several docs pushes in a
row all reuse the run that tested.

A newer run that failed the suite on the
same evidence ends the search: no older
green run counts after it. Runs of every
state are read for this. A cancelled or
unfinished run tested nothing and is
passed over, like one whose quick checks
failed: the macOS jobs wait for them, so
that run started none.

Docs here are root `*.md`, `docs/` and
`site/`. A `.md` inside the app, its
tests, a package or `.github` is a build
input, as are workflows, `project.yml`,
packages, fixtures and snapshots. The
whole-PR filter uses the same rule, so a
PR that changes only such a `.md` runs
the suite.

The full suite runs when evidence is
missing, unreadable, older than 14 days
or different, when the earlier run
failed, was cancelled or is still
running, and when a lookup fails. It
also runs for a recording, a manual run
and Re-run all jobs, which is how to
force it, on a PR and on `main`.

The quick checks, `CI Gate` and
`Snapshots` report on every commit. The
run summary names the run reused, with a
link, or says why each newer run wasn't.

## A new screen's images

On one Mac, with the snapshot app, a PR
that adds a screen costs one Mac run. Its
snapshot tests have no image to compare,
so they draw one and fail. When those are
the unit session's only failures,
`run-tests.sh` passes it, and the UI
tests, coverage and both gates run as
usual. If `Build & Test` passes, the
`Save new images` job:

- saves the run's evidence again, with
  the new images among its build inputs,
  each by its path and content
  (`reuse.py recorded`);
- then pushes them to the PR branch, as
  the commit "Record snapshot images".

That push starts the next run, which
cancels this one. Its files are the
tested ones plus exactly those images, so
its evidence is the same and it reuses
the suite: only the quick checks run.

What makes this safe:

- The evidence is proof only for a tree
  that has those very images. The same
  files without them (the push was lost,
  or a force-push dropped it), with other
  content, or with only some of them,
  match nothing and run the suite.
- Evidence saved again this way counts
  though the run isn't green, as its own
  push ends it. `Build & Test` itself
  must still have passed, read from
  GitHub like any other run's.
- Every failure passed over has its
  image saved. The log doesn't name the
  file, so the unit session lists the
  files new in the snapshots since it
  began and needs one for each failure;
  the Mac job then needs each to be a
  new file git will save, and no image
  changed; `reuse.py` needs each in the
  tar. An image removed, ignored by git
  or drawn elsewhere fails the job.
- A count is no proof on its own, as
  another new file could stand in for a
  lost image. So before the session
  passes, the tests that failed run
  once more on the same Mac, against
  the images just drawn and with
  nothing passed over: each must find
  its image and match it (seconds, as
  only those tests run).
- The push comes from a job after
  `Build & Test`, so that job has ended
  green before anything cancels the
  run. A run cancelled before the
  evidence was saved again has the old
  evidence and isn't green: not reused.
- If the push fails (the branch moved),
  the job fails, and the newer commit's
  run draws its own.
- Any other failure in the unit session,
  a mismatch included, fails it as
  before. The images are then pushed
  from the Mac job at once, and the next
  run tests everything.

What it gives up: a new image is not
compared on a second Mac run. It is
compared once, by the tests run again
in the session that drew it, and next
when a later change runs the suite.

Not with `parallel` (each shard has its
own Mac there), on a fork's PR, on
`main` or a manual run (nothing saves
images there), or without the snapshot
app (CI's own push starts a manual run,
which reuses nothing, so failing fast is
cheaper): all as before.

## After the merge

`main` skips the suite when the merged
PR's last run passed it, or reused a run
that did. `main` looks the tested run up
itself and checks its evidence against
main's base commit, template, settings and
files.

GitHub runs a PR's checks on its branch
merged into `main`, which only the
evidence records, so the branch's own
files decide nothing:

- Another PR merged first and the branch
  lacks it: if the PR's last run started
  after that, it tested both, and `main`
  skips. No need to update the branch. If
  it started before, nothing tested the
  two together, and the suite runs.
- Another PR merged, this one's run
  tested both, and the other was undone
  on `main`: the files are the branch's
  again, but no run tested them alone.
  The suite runs.
- The evidence is gone (14 days): the
  suite runs.

It then builds only to refresh the saved
build PRs start from (`Build for testing`),
and only when that's due: none is saved for
the same packages and `project.yml`
(version lines aside), or the newest is
three days old. `Detect changes`' `Saved
build` step says which. Otherwise the run
takes no Mac (`build-cache.sh`).

## After a docs-only merge

A push to `main` that changes only docs since
main's previous commit (a docs-only PR, or a
direct push) skips the macOS jobs too, the
cache-warming build included, when that
commit's run on `main` passed the suite. Its
non-doc files are the same, so the suite
would test the same thing again.

`reuse.py` reuses that run only when all of
this holds:

- every file but docs is the same as at
  main's previous commit (the same hash as
  the evidence uses);
- that commit's newest run of this workflow
  on `main` is green, and the run used the
  same template `.github` (from the workflows
  it called);
- its own suite jobs ran once and passed. A
  failed one ends the search, so a newer
  failure on the same files wins over an
  older pass.

When that run skipped the suite itself (an
earlier tested merge, or another docs-only
commit), `reuse.py` makes the same decision
for that commit and follows it back to the
run that tested, up to 10 docs-only commits
in a row. That run is then checked against
this one, not only the skipped run: the same
template `.github`, every suite job of this
run's settings passed (each shard with
`parallel`), and the same non-doc files: a
run on `main` tested its own commit, while a
PR's run tested a merge commit that only its
evidence records, so a PR run without
evidence proves nothing. A cancelled, failed
or unfinished run on main's previous commit
runs the suite, as do Re-run all jobs and a
manual run.

The `Detect changes` summary says which run
was reused and why ("Only docs changed since
main's previous commit ..."), and the run
shows an "iOS suite reused" notice. That is
how to count these runs; nothing about the
quick checks, `CI Gate` or `Snapshots`
changes.

## What was verified

Locally (`test_reuse.py`, a stand-in for
GitHub's API; `test_jobs.py`, which works
out each job's `if` from `app-ci.yml`),
each case in the one-Mac flow and with
`parallel`:

- a docs-only follow-up reuses a green
  run;
- a code push then docs while the code
  run is pending, failed or cancelled
  runs the suite;
- a changed base, template, setting or
  build input runs it (Swift, a workflow,
  `project.yml`, a package, a snapshot, a
  fixture, a `.md` in the app);
- a newer run that failed the suite on
  the same inputs stops reuse of an
  older green one, in every way a job
  can fail; a cancelled or unfinished
  one doesn't;
- a run that drew new images is reused
  by the commit that adds exactly them,
  by docs pushes after it and by `main`,
  whether it ended cancelled, green or
  still running; not without the images,
  with other content, only some of them
  or another file beside them, nor when
  its `Build & Test` didn't pass, nor a
  cancelled run whose evidence wasn't
  saved again (`NewImages`);
- a PR changing only a `.md` in the app
  or tests runs the suite, and a root,
  `docs/` or `site/` PR stays cheap (the
  filter's patterns, read from
  `app-ci.yml`, against `is_doc`);
- Re-run all jobs runs the suite on a PR
  and on `main`;
- docs pushes in a row point back to the
  run that tested, and run the suite once
  that run's evidence is gone;
- a recording and a manual run always
  run;
- after a merge, `main` reuses the tested
  run behind a docs follow-up, and the
  run of a PR whose branch lacked what
  merged before it; it runs the suite for
  an unrelated push, other files, a base
  moved since that run (also when another
  PR's change was undone, so the files are
  the branch's), a failed last run or lost
  evidence;
- after a docs-only merge or push, `main`
  reuses its previous commit's tested run,
  also through docs-only commits in a row (up
  to the limit), and runs the suite when more
  than docs changed (a `.md` in the app too),
  when that run failed, was cancelled, is
  pending, isn't main's, used another
  template or had a failed job, or skipped
  the suite on the strength of a run with
  another template or a missing shard, after
  a newer failure on the same files, and on
  Re-run all jobs;
- which jobs run in each case: no macOS
  job on a reused push or after a
  docs-only merge, every quick check
  still.

`reuse.py` was also run by hand against
this repo's real API for PR #56.

On GitHub Actions, in PR #57 (the PR
description links each run):

- run 199, the code push, was cancelled
  by a docs push while it was pending;
  run 200, on that docs push, ran the
  suite and passed;
- run 201, the next docs-only push,
  reused run 200: no macOS job, every
  quick check, `CI Gate` and `Snapshots`
  green on the new commit, and the
  summary links run 200;
- run 202, a second docs-only push,
  reused run 200 again, and its summary
  lists run 201 as not used
  (`Build & Test: skipped`);
- run 203, with `parallel` set in a
  commit made only to test it (a changed
  workflow), ran the whole suite on
  separate Macs and passed;
- run 204, a docs-only push after it,
  reused run 203 (the parallel jobs);
- run 205, back to the one-Mac files,
  reused run 200, not the newer runs
  (`different template revision`);
- a recording (`Record snapshots` run
  125, by the label) ran `Build & Test`
  with `Snapshots` pending, then
  released the merge. It redrew one
  image (noise in the toolbar's glass);
- run 206, on that image's commit, chose
  the full suite (`different build
  inputs`). The image was then put back.

Not verified on GitHub Actions: the path
on `main`, which needs a merge.

The docs-only merge path was replayed
read-only against GitHub's API for the 19
docs-only merges on `main` from Dec 11 to 20
(the template's one-Mac `Build & Test` era).
7 would have reused main's previous run
directly. Most of the rest follow main's
previous commit back to a PR run from before
PR runs saved evidence (template v2.6.0, PR
#57), so they still run the suite; the others
had a cancelled run on main's previous
commit, or evidence the replay couldn't
download. An app's code PRs save evidence
once it pins this template, so the share
grows from there. Its first real runs come
with the first app to pin it.
