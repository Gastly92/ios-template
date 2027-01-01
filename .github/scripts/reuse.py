#!/usr/bin/env python3
"""Whether the iOS suite (the build, each
test shard, the Release build and coverage)
already passed on what this run would
test, so app-ci.yml's Mac jobs can skip.

  reuse.py pr    a PR's push
  reuse.py main  a push to main
  reuse.py recorded <evidence> <tar> <list>
    a run that drew new screens' images

A PR run saves what it tests as evidence
(the `ci-evidence` artifact): the base
commit, the template's .github, the CI
settings and a hash of every file of the
PR's merge commit but docs. A later run of
the same workflow on the same PR, with the
same evidence, reuses that run only if its
suite jobs themselves passed. A green run
that skipped them proves nothing: the
search goes on to the run that tested.

On main, a merged PR's files skip the
suite when the PR's last run passed it on
them. If that run reused another, or the
PR's branch lacked files main had, the
evidence of the run that tested must match
main's. A
push that changes only docs since main's
previous commit skips it too, when that
commit's run on main passed the suite on
the same template, or skipped it for one
of these reasons, followed back to the
run that tested.

Anything missing, unreadable, failed or
different means the full suite. So does a
newer run that failed the suite on the
same evidence, whatever passed before it,
a recording, and Re-run all jobs (on main
too).

A run whose unit session only drew new
screens' images (run-tests.sh) passes the
suite without them in its files. Before
its Save new images job pushes them,
`recorded` saves the run's evidence again
with those images among its build inputs,
each by path and content. So the run is
proof for the commit that adds exactly
them, which then starts no Mac, and for
no tree without them. That evidence
counts even if the run didn't end green:
its own push starts the next run, which
cancels it. Its suite jobs must still
have passed.

Needs GH_TOKEN, CI (the template's commit)
and PARALLEL, UI_TESTS, COMPILED_STRINGS
(the settings); `pr` also PR, HEAD, BRANCH
and RECORD.
"""
import hashlib
import io
import json
import os
import subprocess
import sys
import tarfile
import zipfile

VERSION = 1
ARTIFACT = "ci-evidence"
FILE = "evidence.json"
TEMPLATE = "Gastly92/ios-template"
# Runs looked at, newest first.
LIMIT = 30
# Docs-only commits on main followed back.
DEPTH = 10
# How a job that ran and didn't pass ends
# (not cancelled or skipped: those tested
# nothing).
BROKEN = ("failure", "timed_out",
          "startup_failure",
          "action_required")
# What a reused run must share with this
# one, and how the summary names it.
CHECKS = (
    ("version", "evidence format"),
    ("repo", "repository"),
    ("workflow", "workflow"),
    ("pr", "pull request"),
    ("base", "base commit"),
    ("template", "template revision"),
    ("settings", "CI settings"),
    ("inputs", "build inputs"),
)


class Skip(Exception):
    """Why a run can't be reused."""


class Failed(Exception):
    """A run failed the suite on these very
    inputs: no older run counts either."""


class Api:
    """GitHub's REST API, through gh."""

    def get(self, path, **query):
        cmd = ["gh", "api", "-X", "GET"]
        cmd.append(path)
        for key, value in query.items():
            cmd += ["-f", f"{key}={value}"]
        return json.loads(self.read(cmd))

    def blob(self, path):
        return self.read(["gh", "api", path])

    @staticmethod
    def read(cmd):
        return subprocess.run(
            cmd, capture_output=True,
            check=True).stdout


def is_doc(path):
    """Files no build or test reads: the PR
    filter's docs, but only where nothing
    bundles them. A .md inside the app, its
    tests, a package or .github may be a
    resource or a fixture, so it counts as
    a build input."""
    top, _, rest = path.partition("/")
    if top in ("docs", "site"):
        return bool(rest)
    return not rest and path.endswith(".md")


def fingerprint(api, repo, tree, more=()):
    """A hash of every file but docs, and
    of `more`: files (path, mode, blob)
    the tree doesn't have yet."""
    data = api.get(
        f"repos/{repo}/git/trees/{tree}",
        recursive=1)
    if data.get("truncated"):
        raise Skip("the file list is cut")
    files = [
        (e["path"], e["mode"], e["sha"])
        for e in data["tree"]
        if e["type"] != "tree"
        and not is_doc(e["path"])]
    have = {path for path, _, _ in files}
    for path, _, _ in more:
        if path in have:
            raise Skip(f"{path} isn't new")
    lines = sorted(
        "\t".join(file)
        for file in files + list(more))
    text = "\n".join(lines).encode()
    return hashlib.sha256(text).hexdigest()


def template(api, commit):
    """The template's .github (workflows
    and scripts) at the commit this run
    uses, as its tree: the same for two
    commits only if every file is."""
    data = api.get(
        f"repos/{TEMPLATE}/git/trees/{commit}")
    found = [e["sha"] for e in data["tree"]
             if e["path"] == ".github"
             and e["type"] == "tree"]
    if len(found) != 1:
        raise Skip("no template .github")
    return found[0]


def settings(env):
    tests = env.get("UI_TESTS", "").split()
    return {
        "parallel":
            env.get("PARALLEL") == "true",
        "ui-tests": " ".join(tests),
        "compiled-strings":
            env.get("COMPILED_STRINGS")
            == "true",
    }


def workflow(env):
    """The caller's file, from
    owner/repo/path@ref."""
    ref = env["GITHUB_WORKFLOW_REF"]
    return ref.split("/", 2)[2].rsplit(
        "@", 1)[0]


def state(api, env, tree):
    """What a run on this tree tests."""
    repo = env["GITHUB_REPOSITORY"]
    return {
        "version": VERSION,
        "repo": repo,
        "workflow": workflow(env),
        "template": template(api, env["CI"]),
        "settings": settings(env),
        "inputs":
            fingerprint(api, repo, tree),
    }


def required(mode):
    """The jobs that are the suite."""
    if not mode["parallel"]:
        return ["Build & Test"]
    names = ["Build for testing",
             "Test (main)",
             "Test (localization)"]
    if mode["ui-tests"]:
        names.append("Test (ui)")
    return names + ["Release build",
                    "Coverage"]


def passed(api, repo, run, mode):
    """Raises unless each suite job of the
    run ran once and passed: Failed if one
    failed (or can't be told apart), Skip
    if it only didn't run or finish."""
    data = api.get(
        f"repos/{repo}/actions/runs/{run}/jobs",
        filter="latest", per_page=100)
    jobs = data["jobs"]
    if data["total_count"] != len(jobs):
        raise Failed("its job list is cut")
    unfinished = None
    for name in required(mode):
        found = [
            j["conclusion"] for j in jobs
            if j["name"].split(" / ")[-1]
            == name]
        if len(found) > 1:
            raise Failed(f"{name} ran twice")
        end = found[0] if found else None
        if end in BROKEN:
            raise Failed(f"{name}: {end}")
        if end == "success":
            continue
        end = end or "unfinished"
        note = f"{name}: {end}"
        if not found:
            note = f"{name} didn't run"
        unfinished = unfinished or Skip(note)
    if unfinished:
        raise unfinished


def evidence(api, repo, run):
    """What the run saved that it tests."""
    data = api.get(
        f"repos/{repo}/actions/runs/{run}"
        "/artifacts",
        name=ARTIFACT, per_page=100)
    found = [a["id"]
             for a in data["artifacts"]
             if a["name"] == ARTIFACT
             and not a["expired"]]
    if len(found) != 1:
        raise Skip("no evidence saved")
    raw = api.blob(
        f"repos/{repo}/actions/artifacts"
        f"/{found[0]}/zip")
    try:
        with zipfile.ZipFile(
                io.BytesIO(raw)) as files:
            size = sum(i.file_size for i
                       in files.infolist())
            if (files.namelist() != [FILE]
                    or size > 10000):
                raise ValueError()
            record = json.loads(
                files.read(FILE))
    except (zipfile.BadZipFile, ValueError):
        record = None
    if not isinstance(record, dict):
        raise Skip("unreadable evidence")
    return record


def differs(mine, theirs, run):
    """Why the run's evidence isn't this
    run's, or None."""
    if (theirs.get("run") != run["id"]
            or theirs.get("head")
            != run["head_sha"]):
        return "evidence of another run"
    for key, label in CHECKS:
        if (key not in theirs
                or theirs[key] != mine[key]):
            return f"different {label}"
    return None


def find(api, mine, branch, notes):
    """The newest green PR run of this
    workflow that tested what `mine` says
    and passed the suite; `notes` gets why
    each newer one didn't. None too when
    a newer run failed the suite on the
    same inputs, green runs before it or
    not: runs of every state are read."""
    repo = mine["repo"]
    path = mine["workflow"]
    name = path.rsplit("/", 1)[-1]
    data = api.get(
        f"repos/{repo}/actions/workflows"
        f"/{name}/runs",
        branch=branch, event="pull_request",
        per_page=100)
    runs = [
        r for r in data["workflow_runs"]
        if r["path"] == path
        and r["event"] == "pull_request"
        and r["id"] != mine.get("run")]
    runs.sort(key=lambda r: r["run_number"],
              reverse=True)
    for run in runs[:LIMIT]:
        try:
            theirs = evidence(
                api, repo, run["id"])
            why = differs(mine, theirs, run)
            if why:
                raise Skip(why)
            passed(api, repo, run["id"],
                   mine["settings"])
            # A run that drew new images
            # is cancelled by the run its
            # own push of them starts.
            drew = theirs.get("recorded")
            if not (green(run) or drew):
                raise Skip("it isn't green")
        except Skip as skip:
            notes.append((run, str(skip)))
            continue
        except Failed as failed:
            notes.append((run, f"""\
{failed}, on the same inputs: older runs \
don't count"""))
            return None
        return dict(
            run,
            recorded=theirs.get("recorded"))
    return None


def since(run):
    """How this run's files differ from
    the reused run's, for the summary."""
    if run.get("recorded"):
        return """\
Only docs and the new snapshot images that \
run drew itself were added since it"""
    return "Only docs changed since that run"


def green(run):
    return (run["status"], run["conclusion"]
            ) == ("completed", "success")


RERUN = """\
Re-run all jobs runs the suite again."""


def rerun(env):
    attempt = env.get("GITHUB_RUN_ATTEMPT")
    return int(attempt or 1) > 1


def result(run=None, why="", notes=(),
           saved=None, docs=False):
    return {"run": run, "why": why,
            "notes": list(notes),
            "evidence": saved, "docs": docs}


def pull_request(api, env):
    """A PR's push: the run to reuse, and
    this run's own evidence."""
    if env.get("RECORD") == "true":
        return result(why="""\
A recording draws every image again.""")
    repo = env["GITHUB_REPOSITORY"]
    sha = env["GITHUB_SHA"]
    commit = api.get(
        f"repos/{repo}/commits/{sha}")
    parents = [p["sha"]
               for p in commit["parents"]]
    # What the jobs check out: the PR's
    # last commit merged into its base.
    if (len(parents) != 2
            or parents[1] != env["HEAD"]):
        raise Skip("""\
this run's commit isn't the PR's merge""")
    mine = state(
        api, env,
        commit["commit"]["tree"]["sha"])
    mine.update(
        pr=int(env["PR"]),
        run=int(env["GITHUB_RUN_ID"]),
        head=env["HEAD"], base=parents[0],
        merge=sha, source=None)
    if rerun(env):
        return result(saved=mine, why=RERUN)
    notes = []
    run = find(api, mine, env["BRANCH"],
               notes)
    if not run:
        return result(
            notes=notes, saved=mine, why="""\
No earlier run of this PR passed it on the \
same base, template and build inputs.""")
    # For readers only: the next run looks
    # the tested run up again itself.
    mine["source"] = run["id"]
    return result(run, notes=notes,
                  saved=mine, why=f"""\
{since(run)} passed \
the build, tests, Release build and \
coverage in this PR, on the same base, \
template and build inputs. They don't run \
again; the quick checks do. Re-run all \
jobs to run them anyway.""")


def ran(api, repo, run):
    """Whether the run's own tests and
    Release build passed (a docs-only PR
    skips them, yet passes)."""
    data = api.get(
        f"repos/{repo}/actions/runs/{run}/jobs",
        per_page=100)
    names = {
        j["name"].split("/ ")[-1]
        for j in data["jobs"]
        if j["conclusion"] == "success"}
    return "Build & Test" in names or {
        "Test (main)", "Release build",
        "Coverage"} <= names


def push(api, env):
    """A push to main: the run that passed
    the suite on these files."""
    if rerun(env):
        return result(why=RERUN)
    return tested(api, env,
                  env["GITHUB_SHA"], 0)


def tested(api, env, sha, depth):
    """The run that passed the suite on
    main's files at `sha`: its merged PR's,
    or, for a docs-only commit, the one
    behind main's previous commit."""
    found = merged(api, env, sha)
    if found["run"]:
        return found
    docs = docs_only(api, env, sha, depth)
    if docs["run"]:
        return docs
    return result(
        notes=found["notes"] + docs["notes"],
        why=f"{found['why']} {docs['why']}")


def merged(api, env, sha):
    """The PR run that passed the suite on
    the files of the PR merged at `sha`."""
    repo = env["GITHUB_REPOSITORY"]
    pulls = api.get(
        f"repos/{repo}/commits/{sha}/pulls")
    done = [p for p in pulls
            if p.get("merged_at")]
    if not done:
        return result(
            why="Not a PR's merge.")
    pull = done[0]
    head = pull["head"]["sha"]
    commit = api.get(
        f"repos/{repo}/commits/{sha}")
    theirs = api.get(
        f"repos/{repo}/commits/{head}")
    tree = commit["commit"]["tree"]["sha"]
    theirs = theirs["commit"]["tree"]["sha"]
    # This workflow's newest PR run on the
    # PR's last commit.
    path = workflow(env)
    data = api.get(
        f"repos/{repo}/actions/runs",
        head_sha=head, event="pull_request",
        per_page=100)
    runs = [r for r in data["workflow_runs"]
            if r["path"] == path]
    last = max(
        runs, default=None,
        key=lambda r: r["run_number"])
    ended = last and last["conclusion"]
    if ended != "success":
        return result(why="""\
The PR's last run didn't pass.""")
    number = pull["number"]
    if tree == theirs and ran(
            api, repo, last["id"]):
        return result(last, why=f"""\
The same files passed the tests and the \
Release build in that run of PR #{number}: \
none here.""")
    # That run reused another, or main had
    # files the PR's branch lacked (another
    # PR merged first). A PR's run tests its
    # branch merged into main, which only
    # its evidence records: find the run
    # that tested main's files on its base.
    parents = commit["parents"]
    if not parents:
        return result(why="No base commit.")
    mine = state(api, env, tree)
    mine.update(pr=number,
                base=parents[0]["sha"])
    notes = []
    run = find(api, mine,
               pull["head"]["ref"], notes)
    if not run:
        return result(notes=notes, why=f"""\
No run of PR #{number} passed the suite on \
main's base, template and build inputs.""")
    if run["id"] == last["id"]:
        return result(run, why=f"""\
That run of PR #{number} tested it merged \
into main's previous commit, and passed \
on these files: none here.""")
    return result(run, notes=notes, why=f"""\
In PR #{number}: {since(run).lower()} \
passed the build, tests, \
Release build and coverage on main's base, \
template and build inputs: none here.""")


def main_run(api, env, sha):
    """This workflow's newest run on main
    for `sha`, or None."""
    repo = env["GITHUB_REPOSITORY"]
    path = workflow(env)
    branch = env.get(
        "GITHUB_REF_NAME") or "main"
    data = api.get(
        f"repos/{repo}/actions/runs",
        head_sha=sha, event="push",
        per_page=100)
    runs = [r for r in data["workflow_runs"]
            if r["path"] == path
            and r["event"] == "push"
            and r["head_branch"] == branch]
    return max(
        runs, default=None,
        key=lambda r: r["run_number"])


def run_template(api, repo, run):
    """The template's .github that a run
    used, from the workflows it called."""
    data = api.get(
        f"repos/{repo}/actions/runs/{run}")
    me = (f"{TEMPLATE}/.github/workflows"
          "/app-ci.yml@")
    shas = [
        w["sha"] for w
        in data.get("referenced_workflows")
        or []
        if w["path"].startswith(me)]
    if not shas:
        raise Skip("no template revision")
    return template(api, shas[0])


def proof(api, env, run, inputs):
    """Raises unless `run` passed the whole
    suite this run would: Skip if it used
    another template, settings or non-doc
    files, or didn't run every suite job;
    Failed if one failed."""
    repo = env["GITHUB_REPOSITORY"]
    if run_template(api, repo, run["id"]) \
            != template(api, env["CI"]):
        raise Skip("another template")
    passed(api, repo, run["id"],
           settings(env))
    if run["event"] == "push":
        # A push's run checks out its own
        # commit, whose workflows (and so
        # settings) are build inputs.
        head = api.get(
            f"repos/{repo}/commits"
            f"/{run['head_sha']}")
        tested_inputs = fingerprint(
            api, repo,
            head["commit"]["tree"]["sha"])
    else:
        # A PR's run tests a merge commit
        # that only its evidence records:
        # without it, nothing is proven.
        theirs = evidence(
            api, repo, run["id"])
        if theirs.get("run") != run["id"]:
            raise Skip("not its evidence")
        if theirs.get("settings") \
                != settings(env):
            raise Skip("other CI settings")
        tested_inputs = theirs.get("inputs")
    if tested_inputs != inputs:
        raise Skip("different build inputs")


def docs_only(api, env, sha, depth):
    """For a commit that changes only docs
    since main's previous one: that
    commit's main run, if it passed the
    suite on the same template, or the run
    its own decision followed back to."""
    repo = env["GITHUB_REPOSITORY"]
    commit = api.get(
        f"repos/{repo}/commits/{sha}")
    parents = commit["parents"]
    if not parents:
        return result(why="No base commit.")
    parent = parents[0]["sha"]
    before = api.get(
        f"repos/{repo}/commits/{parent}")
    tree = commit["commit"]["tree"]["sha"]
    inputs = fingerprint(api, repo, tree)
    if inputs != fingerprint(
            api, repo,
            before["commit"]["tree"]["sha"]):
        return result(why="""\
More than docs changed since main's \
previous commit.""")
    short = f"`{parent[:7]}`"
    run = main_run(api, env, parent)
    if not run or not green(run):
        return result(why=f"""\
Main's previous commit {short} has no \
green run.""")
    if run_template(api, repo, run["id"]) \
            != template(api, env["CI"]):
        return result(why=f"""\
Main's previous commit {short} ran on \
another template revision.""")
    try:
        passed(api, repo, run["id"],
               settings(env))
    except Failed as failed:
        return result(why=f"""\
Main's run of {short}: {failed}.""")
    except Skip:
        # It skipped the suite too: follow
        # its proof back.
        if depth >= DEPTH:
            return result(why="""\
Too many docs-only commits in a row.""")
        found = tested(api, env, parent,
                       depth + 1)
        if not found["run"]:
            return result(
                notes=found["notes"],
                why=f"""\
Main's previous commit {short} skipped \
the suite, and its proof doesn't hold: \
{found['why']}""")
        # The run that tested, checked for
        # this run: not only the skipped
        # one's template.
        try:
            proof(api, env, found["run"],
                  inputs)
        except (Skip, Failed) as why:
            return result(
                notes=found["notes"],
                why=f"""\
Main's previous commit {short} skipped \
the suite, and the run behind it doesn't \
prove this one: {why}.""")
        return result(
            found["run"],
            notes=found["notes"],
            docs=True, why=f"""\
Only docs changed since main's previous \
commit {short}, which reused that run: \
{found['why']}""")
    return result(run, docs=True, why=f"""\
Only docs changed since main's previous \
commit {short}, whose run on main passed \
the build, tests, Release build and \
coverage on the same template: none \
here.""")


IMAGES = "/__Snapshots__/"


def blob(data):
    """The content's git blob ID."""
    head = b"blob %d\0" % len(data)
    return hashlib.sha1(
        head + data).hexdigest()


def drawn(path):
    """The files of the tar of new images,
    as git will have them: (path, mode,
    blob). Only regular files in a
    snapshot folder."""
    found = []
    with tarfile.open(path) as tar:
        for item in tar:
            if item.isdir():
                continue
            name = item.name
            parts = name.split("/")
            if (not item.isfile()
                    or name.startswith("/")
                    or ".." in parts
                    or IMAGES not in name
                    or is_doc(name)):
                raise Skip(
                    f"{name} is no image")
            mode = "100644"
            if item.mode & 0o111:
                mode = "100755"
            data = tar.extractfile(item)
            found.append(
                (name, mode,
                 blob(data.read())))
    if not found:
        raise Skip("no image")
    return found


def recorded(api, env, saved, images):
    """A run's evidence with the images it
    drew among its build inputs. Raises
    Skip if the evidence isn't this run's
    or the images aren't new files."""
    repo = env["GITHUB_REPOSITORY"]
    sha = env["GITHUB_SHA"]
    run = int(env["GITHUB_RUN_ID"])
    if (saved.get("run") != run
            or saved.get("merge") != sha
            or saved.get("version")
            != VERSION):
        raise Skip("not this run's evidence")
    commit = api.get(
        f"repos/{repo}/commits/{sha}")
    tree = commit["commit"]["tree"]["sha"]
    if saved.get("inputs") != fingerprint(
            api, repo, tree):
        raise Skip("other build inputs")
    return dict(
        saved, recorded=len(images),
        inputs=fingerprint(
            api, repo, tree, images))


def complete(images, wanted):
    """Raises Skip unless every image a
    test passed on drawing (`wanted`, the
    unit session's list) is among those
    saved."""
    have = {path for path, _, _ in images}
    names = [name for name in wanted if name]
    if not names:
        raise Skip("no list of images drawn")
    for name in names:
        if name not in have:
            raise Skip(f"{name} isn't saved")
    return images


def record(evidence, images, wanted):
    """`reuse.py recorded`: fails unless
    the new evidence is written."""
    with open(evidence,
              encoding="utf-8") as file:
        saved = json.load(file)
    with open(wanted,
              encoding="utf-8") as file:
        names = file.read().splitlines()
    try:
        found = recorded(
            Api(), os.environ, saved,
            complete(drawn(images), names))
    except Skip as skip:
        sys.exit(f"::error::Couldn't add "
                 f"the images to the "
                 f"evidence: {skip}.")
    with open(FILE, "w",
              encoding="utf-8") as file:
        json.dump(found, file)
    print(f"{found['recorded']} new images "
          "are now among this run's build "
          "inputs.")


def decide(mode, api, env):
    """Never fails: an error is a full
    run."""
    try:
        if mode == "main":
            return push(api, env)
        return pull_request(api, env)
    except Skip as skip:
        return result(why=f"""\
Couldn't look for an earlier run: {skip}.""")
    except Exception as error:
        print(repr(error),
              getattr(error, "stderr", b""))
        kind = type(error).__name__
        return result(why=f"""\
Couldn't look for an earlier run: {kind}.""")


def link(run):
    return (f"[run #{run['run_number']}]"
            f"({run['html_url']})"
            f" (`{run['head_sha'][:7]}`)")


def summary(found):
    run = found["run"]
    if run:
        lines = ["### iOS suite reused", "",
                 f"From {link(run)}."]
    else:
        lines = ["### iOS suite runs", ""]
    lines.append(found["why"])
    if found["notes"]:
        lines += ["", "Not used:", ""]
    for other, why in found["notes"]:
        lines.append(
            f"- {link(other)}: {why}")
    return "\n".join(lines) + "\n"


def main():
    mode = sys.argv[1]
    if mode == "recorded":
        record(*sys.argv[2:5])
        return
    env = os.environ
    found = decide(mode, Api(), env)
    text = summary(found)
    print(text)
    path = env["GITHUB_STEP_SUMMARY"]
    with open(path, "a",
              encoding="utf-8") as file:
        file.write(text)
    if found["evidence"]:
        with open(FILE, "w",
                  encoding="utf-8") as file:
            json.dump(found["evidence"],
                      file)
    run = found["run"]
    if not run:
        return
    url = run["html_url"]
    print("::notice title=iOS suite reused"
          f"::Passed in {url}")
    out = (f"run={run['id']}\nurl={url}\n"
           "tested=true\n")
    if found["docs"]:
        out += "docs=true\n"
    with open(env["GITHUB_OUTPUT"], "a",
              encoding="utf-8") as file:
        file.write(out)


if __name__ == "__main__":
    main()
