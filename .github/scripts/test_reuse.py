"""Cases for reuse.py: when a run may skip
the iOS suite because an earlier run of
the PR passed it. `Hub` stands in for
GitHub: each push runs reuse.py against
the runs, jobs and evidence the earlier
pushes left, in the one-Mac flow and with
`parallel`.
"""
import hashlib
import io
import json
import re
import subprocess
import tarfile
import tempfile
import unittest
import zipfile

import reuse

REPO = "o/app"
FILE = ".github/workflows/ios-build.yml"
SWIFT = "App/Views/Home.swift"
PACKAGE = "Packages/T/Package.swift"
SHOTS = "Tests/__Snapshots__/"
FILES = {
    "README.md": "1",
    "docs/GUIDE.md": "1",
    "site/index.html": "1",
    "project.yml": "1",
    FILE: "1",
    SWIFT: "1",
    "App/Help.md": "1",
    PACKAGE: "1",
    SHOTS + "a.png": "1",
    "Tests/Fixtures/case.md": "1",
}
# A new screen's image, and its content
# (as bytes: its ID is git's own).
NEW = SHOTS + "b.png"
PNG = "png:b"
DOC = {"README.md": "2"}
MORE = {"README.md": "3"}
CODE = {SWIFT: "2"}
# Another PR, as a template bump.
BUMP = {FILE: "2"}
AGAIN = {"GITHUB_RUN_ATTEMPT": "2"}
SERIAL = ["Build & Test"]
PARALLEL = [
    "Build for testing", "Test (main)",
    "Test (ui)", "Test (localization)",
    "Release build", "Coverage"]


DOWN = subprocess.CalledProcessError(
    1, "gh")


def sha(*parts):
    text = json.dumps(parts, sort_keys=True)
    return hashlib.sha1(
        text.encode()).hexdigest()


def zipped(text, name=reuse.FILE):
    raw = io.BytesIO()
    with zipfile.ZipFile(raw, "w") as files:
        files.writestr(name, text)
    return raw.getvalue()


class Hub:
    """A repo with one PR, and GitHub's API
    for it."""

    def __init__(self, parallel=False):
        self.parallel = parallel
        self.ui = "SettingsTests"
        self.trees = {}
        self.commits = {}
        self.runs = []
        self.jobs = {}
        self.saved = {}
        self.pulls = {}
        self.calls = []
        # The template's commit (an app's
        # pin) and its .github tree.
        self.ci = "c1"
        self.github = dict(c1="t1", c2="t2")
        self.files = dict(FILES)
        # Main's files the branch lacks.
        self.behind = {}
        self.base = self.commit(FILES, [])
        self.head = self.base
        self.pr = 7
        self.down = False

    def commit(self, files, parents):
        tree = sha(files)
        self.trees[tree] = dict(files)
        name = sha(tree, parents,
                   len(self.commits))
        self.commits[name] = {
            "sha": name,
            "parents": [
                {"sha": p} for p in parents],
            "commit": {
                "tree": {"sha": tree}},
        }
        return name

    def env(self, commit, **more):
        ref = f"{REPO}/{FILE}@refs/heads/x"
        env = {
            "GITHUB_REPOSITORY": REPO,
            "GITHUB_SHA": commit,
            "GITHUB_RUN_ID":
                str(len(self.runs) + 100),
            "GITHUB_WORKFLOW_REF": ref,
            "CI": self.ci,
            "PARALLEL":
                str(self.parallel).lower(),
            "UI_TESTS": self.ui,
            "COMPILED_STRINGS": "true",
            "PR": str(self.pr),
            "HEAD": self.head,
            "BRANCH": "topic",
        }
        env.update(more)
        return env

    def push(self, change=None,
             ends="success", **more):
        """A push to the PR and its run: the
        decision, then the suite's jobs (if
        they run) ending as `ends`."""
        self.files.update(change or {})
        self.head = self.commit(
            self.files, [self.head])
        merge = self.commit(
            {**self.files, **self.behind},
            [self.base, self.head])
        env = self.env(merge, **more)
        found = reuse.decide("pr", self, env)
        self.add(found, ends)
        return found

    def other(self, change):
        """Another PR lands on main; this
        one's branch doesn't take it in."""
        self.behind.update(change)
        self.base = self.commit(
            {**FILES, **self.behind},
            [self.base])

    def add(self, found, ends):
        number = len(self.runs) + 1
        run = {
            "id": number + 99,
            "run_number": number,
            "path": FILE,
            "event": "pull_request",
            "head_branch": "topic",
            "head_sha": self.head,
            "status": "completed",
            "conclusion": ends,
            "html_url":
                f"https://x/{number}",
            "ci": self.ci,
        }
        if ends == "pending":
            run.update(status="in_progress",
                       conclusion=None)
        names = (PARALLEL if self.parallel
                 else SERIAL)
        if found["run"]:
            # Skipped: a matrix job keeps
            # its bare name.
            names = [n.split(" (")[0]
                     for n in names]
            ends = "skipped"
            run["conclusion"] = "success"
        state = run["conclusion"]
        jobs = [("Checks / Detect changes",
                 "success")]
        jobs += [(f"Checks / {name}",
                  state and ends)
                 for name in names]
        jobs.append(("CI Gate", state))
        self.jobs[run["id"]] = [
            {"name": name, "conclusion": end}
            for name, end in jobs]
        saved = found["evidence"]
        if saved:
            self.saved[run["id"]] = zipped(
                json.dumps(saved))
        self.runs.append(run)

    def main_run(self, commit, found=None,
                 ends="success"):
        """main's run of `commit`: the suite
        ending as `ends`, or skipped when
        `found` names a run to reuse."""
        head = self.head
        self.head = commit
        self.add(found or reuse.result(),
                 ends)
        self.head = head
        run = self.runs[-1]
        run.update(event="push",
                   head_branch="main")
        return run

    def docs_pr(self, change, base):
        """A PR changing only docs on main's
        commit `base`: its run skips the
        suite and saves no evidence."""
        files = dict(self.trees[
            self.commits[base]["commit"]
            ["tree"]["sha"]])
        files.update(change)
        self.files = files
        self.base = base
        self.head = self.commit(
            files, [base])
        self.add(reuse.result(), "success")
        run = self.runs[-1]
        for job in self.jobs[run["id"]]:
            quick = ("CI Gate", "Checks / "
                     "Detect changes")
            if job["name"] not in quick:
                job["conclusion"] = "skipped"
        return run

    def land(self, **more):
        """Merge the open PR onto its base:
        the new main commit and main's
        decision."""
        found = self.merge(**more)
        return self.last, found

    def merge(self, base=None, pull=True,
              **more):
        """Squash the PR onto main (or push
        its files there); main's run
        decides."""
        commit = self.commit(
            {**self.files, **self.behind},
            [base or self.base])
        self.last = commit
        self.pulls[commit] = [{
            "number": self.pr,
            "merged_at": "now",
            "head": {"sha": self.head,
                     "ref": "topic"},
        }] * pull
        return reuse.decide(
            "main", self,
            self.env(commit, PR="", HEAD="",
                     BRANCH="", **more))

    # GitHub's API.

    def get(self, path, **query):
        self.calls.append(path)
        if self.down:
            raise DOWN
        routes = (
            (r"/git/trees/(\w+)", self.tree),
            (r"/commits/(\w+)/pulls",
             self.pulls.get),
            (r"/commits/(\w+)",
             self.commits.get),
            (r"/runs/(\d+)/jobs",
             self.listed),
            (r"/runs/(\d+)/artifacts",
             self.artifacts),
            (r"/runs/(\d+)", self.run),
            (r"/runs", self.listing),
        )
        for pattern, route in routes:
            found = re.search(
                pattern + "$", path)
            if found:
                return route(*found.groups(),
                             **query)
        raise KeyError(path)

    def blob(self, path):
        run = re.search(r"/(\d+)/zip$", path)
        return self.saved[int(run.group(1))]

    def tree(self, name, recursive=0):
        if name in self.github:
            return {"tree": [{
                "path": ".github",
                "type": "tree",
                "sha": self.github[name]}]}
        assert recursive
        tree = [dict(path="App", type="tree",
                     mode="040000", sha="x")]
        tree += [
            dict(path=path, type="blob",
                 mode="100644",
                 sha=reuse.blob(text.encode())
                 if text.startswith("png:")
                 else sha(text))
            for path, text
            in self.trees[name].items()]
        return {"tree": tree,
                "truncated": False}

    def run(self, number):
        found = next(
            r for r in self.runs
            if r["id"] == int(number))
        me = ("Gastly92/ios-template/.github"
              "/workflows/app-ci.yml@v1")
        called = {"path": me,
                  "sha": found["ci"]}
        return dict(
            found,
            referenced_workflows=[called])

    def listed(self, run, **_):
        jobs = self.jobs[int(run)]
        return {"jobs": jobs,
                "total_count": len(jobs)}

    def artifacts(self, run, **_):
        found = int(run) in self.saved
        return {"artifacts": [
            {"id": int(run),
             "name": reuse.ARTIFACT,
             "expired": False}] * found}

    def listing(self, head_sha=None, **_):
        runs = self.runs
        if head_sha:
            runs = [
                r for r in runs
                if r["head_sha"] == head_sha]
        return {"workflow_runs": runs}


class Case(unittest.TestCase):
    def modes(self):
        """A hub for each flow, its first
        push (code) tested and green."""
        for parallel in (False, True):
            hub = Hub(parallel)
            with self.subTest(hub=parallel):
                self.runs(hub.push(CODE))
                yield hub

    def runs(self, found, why=""):
        """The full suite, and why."""
        self.assertIsNone(found["run"],
                          found["why"])
        self.assertIn(why,
                      reuse.summary(found))

    def reuses(self, found, number):
        """The suite is that run's; the
        evidence saved says so."""
        run = found["run"]
        self.assertIsNotNone(run, found)
        self.assertEqual(
            run["run_number"], number)
        saved = found["evidence"]
        if saved:
            self.assertEqual(
                saved["source"], run["id"])
        self.assertIn(
            f"[run #{number}]"
            f"(https://x/{number})",
            reuse.summary(found))

    def unsaved(self, found):
        self.assertIsNone(found["evidence"])


class PullRequest(Case):
    def test_docs_follow_up(self):
        for hub in self.modes():
            self.reuses(hub.push(DOC), 1)

    def test_every_doc(self):
        for hub in self.modes():
            found = hub.push({
                "docs/GUIDE.md": "2",
                "site/index.html": "2",
                "ITERATION.md": "new"})
            self.reuses(found, 1)

    def test_pending_code_run(self):
        for hub in self.modes():
            hub.push({SWIFT: "3"}, "pending")
            self.runs(hub.push(DOC))

    def test_failed_code_run(self):
        for ends in ("failure", "cancelled"):
            for hub in self.modes():
                hub.push({SWIFT: "3"}, ends)
                found = hub.push(DOC)
                self.runs(found)

    def test_red_run_with_green_suite(self):
        """Only a whole green run counts."""
        for state in (
                dict(conclusion="failure"),
                dict(status="in_progress")):
            for hub in self.modes():
                hub.runs[0].update(state)
                self.runs(hub.push(DOC))

    def test_other_commit(self):
        """Evidence names its commit."""
        for hub in self.modes():
            hub.runs[0]["head_sha"] = "other"
            self.runs(hub.push(DOC), """\
evidence of another run""")

    def test_newer_red_run(self):
        """Green, then the suite fails on
        the same files (a full re-run of a
        docs push): the next docs push
        doesn't reuse the older green
        run."""
        for hub in self.modes():
            red = hub.push(DOC, "failure",
                           **AGAIN)
            self.runs(red)
            self.runs(hub.push(MORE), """\
on the same inputs: older runs don't \
count""")

    def test_newer_red_shard(self):
        """One job failed, the rest never
        ran."""
        for end in reuse.BROKEN:
            for hub in self.modes():
                hub.push(DOC, "cancelled",
                         **AGAIN)
                job = hub.jobs[101][1]
                job["conclusion"] = end
                self.runs(hub.push(MORE))

    def test_newer_unfinished_run(self):
        """Cancelled or still running, the
        suite failed nothing: the run that
        passed still counts."""
        for ends in ("cancelled", "pending"):
            for hub in self.modes():
                hub.push(DOC, ends, **AGAIN)
                found = hub.push(MORE)
                self.reuses(found, 1)

    def test_newer_red_other_files(self):
        for hub in self.modes():
            hub.push({SWIFT: "3"}, "failure")
            back = dict(CODE, **DOC)
            self.reuses(hub.push(back), 1)

    def test_green_again(self):
        """A later green suite counts, and
        reuse runs after it are skipped."""
        for hub in self.modes():
            hub.push(DOC, "failure", **AGAIN)
            again = hub.push(MORE, **AGAIN)
            self.runs(again)
            self.reuses(hub.push(DOC), 3)
            self.reuses(hub.push(MORE), 3)

    def test_failed_job_in_green_run(self):
        for hub in self.modes():
            job = hub.jobs[100][-2]
            job["conclusion"] = "failure"
            self.runs(hub.push(DOC))

    def test_changed_base(self):
        for hub in self.modes():
            hub.base = hub.commit(
                dict(FILES, **MORE),
                [hub.base])
            self.runs(hub.push(DOC), """\
different base commit""")

    def test_changed_template(self):
        for hub in self.modes():
            hub.ci = "c2"
            self.runs(hub.push(DOC), """\
different template revision""")

    def test_same_template_files(self):
        """The template's own PRs: a new
        commit each push, the same
        .github."""
        for hub in self.modes():
            hub.ci = "c3"
            hub.github["c3"] = "t1"
            self.reuses(hub.push(DOC), 1)

    def test_changed_inputs(self):
        changes = (
            {SWIFT: "3"},
            {FILE: "2"},
            {"project.yml": "2"},
            {PACKAGE: "2"},
            {SHOTS + "a.png": "2"},
            {SHOTS + "b.png": "1"},
            {"Tests/Fixtures/case.md": "2"},
            {"App/Help.md": "2"},
            {".github/NOTES.md": "new"},
        )
        for change in changes:
            for hub in self.modes():
                change = dict(change, **DOC)
                found = hub.push(change)
                self.runs(found, """\
different build inputs""")

    def test_changed_settings(self):
        for hub in self.modes():
            hub.ui = ""
            self.runs(hub.push(DOC))
        for hub in self.modes():
            found = hub.push(
                DOC,
                COMPILED_STRINGS="false")
            self.runs(found)

    def test_other_mode(self):
        for hub in self.modes():
            hub.parallel = not hub.parallel
            self.runs(hub.push(DOC))

    def test_consecutive_docs(self):
        for hub in self.modes():
            for text in "234":
                found = hub.push(
                    {"README.md": text})
                self.reuses(found, 1)
            # The two green runs between
            # tested nothing themselves.
            notes = [
                (run["run_number"], why[-9:])
                for run, why
                in found["notes"]]
            self.assertEqual(
                notes, [(3, ": skipped"),
                        (2, ": skipped")])

    def test_skipped_run_is_no_proof(self):
        """A green run that reused another
        isn't evidence once that one's is
        gone."""
        for hub in self.modes():
            self.reuses(hub.push(DOC), 1)
            del hub.saved[100]
            self.runs(hub.push(MORE))

    def test_back_to_tested_files(self):
        """What a run tested counts, not the
        push before."""
        for hub in self.modes():
            self.runs(hub.push({SWIFT: "3"}))
            back = dict(CODE, **DOC)
            found = hub.push(back)
            self.reuses(found, 1)

    def test_newest_tested_run(self):
        for hub in self.modes():
            self.runs(hub.push({SWIFT: "3"}))
            found = hub.push(DOC)
            self.reuses(found, 2)

    def test_recording(self):
        for hub in self.modes():
            found = hub.push(
                DOC,
                RECORD="true")
            self.runs(found)
            self.unsaved(found)

    def test_rerun(self):
        for hub in self.modes():
            found = hub.push(DOC, **AGAIN)
            self.runs(found)
            self.assertIsNone(
                found["evidence"]["source"])

    def test_other_pull_request(self):
        for hub in self.modes():
            hub.pr = 8
            self.runs(hub.push(DOC))

    def test_other_workflow(self):
        for hub in self.modes():
            hub.runs[0]["path"] = "other.yml"
            self.runs(hub.push(DOC))

    def test_copied_evidence(self):
        """Evidence names its own run."""
        for hub in self.modes():
            self.runs(hub.push({SWIFT: "3"}))
            hub.saved[101] = hub.saved[100]
            hub.files[SWIFT] = "2"
            self.reuses(hub.push(DOC), 1)
            del hub.saved[100]
            self.runs(hub.push(MORE))

    def test_unreadable_evidence(self):
        for raw in (b"", zipped("["),
                    zipped("[]"),
                    zipped("{}", "other")):
            for hub in self.modes():
                hub.saved[100] = raw
                found = hub.push(DOC)
                self.runs(found)

    def test_job_ran_twice(self):
        for hub in self.modes():
            jobs = hub.jobs[100]
            jobs.append(dict(jobs[1]))
            self.runs(hub.push(DOC))

    def test_stale_merge_commit(self):
        for hub in self.modes():
            found = hub.push(DOC, HEAD="old")
            self.runs(found)
            self.unsaved(found)

    def test_api_down(self):
        for hub in self.modes():
            hub.down = True
            self.runs(hub.push(DOC),
                      "CalledProcessError")


def tar_of(files, mode=0o644):
    """A tar as save-snapshots.sh makes
    it, in a temporary file."""
    file = tempfile.NamedTemporaryFile(
        suffix=".tar")
    with tarfile.open(file.name, "w") as tar:
        for name, text in files.items():
            data = text.encode()
            item = tarfile.TarInfo(name)
            item.size = len(data)
            item.mode = mode
            tar.addfile(item,
                        io.BytesIO(data))
    return file


class NewImages(Case):
    """A run whose unit session drew a new
    screen's images: its evidence, saved
    again with them, is proof for the
    commit that adds exactly them."""

    def drew(self, hub, files=None,
             ends="cancelled"):
        """A code push whose run drew
        `files`, saved its evidence again
        and was cancelled by its own push
        of them. Its number."""
        found = hub.push({SWIFT: "3"})
        self.runs(found)
        saved = found["evidence"]
        run = hub.runs[-1]
        with tar_of(files
                    or {NEW: PNG}) as tar:
            images = reuse.drawn(tar.name)
        new = reuse.recorded(
            hub, self.job(saved), saved,
            images)
        self.assertEqual(
            new["recorded"], len(images))
        hub.saved[run["id"]] = zipped(
            json.dumps(new))
        run["conclusion"] = ends
        return run["run_number"]

    def job(self, saved):
        return {
            "GITHUB_REPOSITORY": REPO,
            "GITHUB_SHA": saved["merge"],
            "GITHUB_RUN_ID":
                str(saved["run"])}

    def hub(self):
        hub = Hub()
        self.runs(hub.push(CODE))
        return hub

    def test_images_commit_reuses(self):
        for ends in ("cancelled", "success",
                     "failure"):
            hub = self.hub()
            number = self.drew(
                hub, ends=ends)
            found = hub.push({NEW: PNG})
            self.reuses(found, number)
            self.assertIn(
                "new snapshot images that "
                "run drew itself",
                reuse.summary(found))

    def test_run_still_ending(self):
        """The next run can start before
        the cancelled one has ended."""
        hub = self.hub()
        number = self.drew(hub)
        hub.runs[-1].update(
            status="in_progress",
            conclusion=None)
        self.reuses(
            hub.push({NEW: PNG}), number)

    def test_docs_after_the_images(self):
        hub = self.hub()
        number = self.drew(hub)
        hub.push({NEW: PNG})
        self.reuses(hub.push(DOC), number)
        self.reuses(hub.push(MORE), number)

    def test_merge(self):
        hub = self.hub()
        number = self.drew(hub)
        self.reuses(
            hub.push({NEW: PNG}), number)
        self.reuses(hub.merge(), number)

    def test_without_the_images(self):
        """The same files but the images
        (the push of them was lost): the
        run proves nothing there."""
        hub = self.hub()
        self.drew(hub)
        self.runs(hub.push(DOC))

    def test_other_content(self):
        hub = self.hub()
        self.drew(hub)
        self.runs(hub.push({NEW: "png:c"}))

    def test_another_file_too(self):
        hub = self.hub()
        self.drew(hub)
        change = {NEW: PNG, SWIFT: "4"}
        self.runs(hub.push(change))

    def test_only_some_images(self):
        hub = self.hub()
        other = SHOTS + "c.png"
        self.drew(
            hub, {NEW: PNG, other: "png:c"})
        self.runs(hub.push({NEW: PNG}))

    def test_suite_job_must_pass(self):
        for end in ("failure", "cancelled",
                    None):
            hub = self.hub()
            self.drew(hub)
            job = hub.jobs[101][1]
            self.assertEqual(
                job["name"],
                "Checks / Build & Test")
            job["conclusion"] = end
            self.runs(hub.push({NEW: PNG}))

    def test_unrecorded_cancelled_run(self):
        """Only evidence saved again lets
        a run that isn't green count."""
        hub = self.hub()
        self.runs(hub.push({SWIFT: "3"}))
        hub.runs[-1]["conclusion"] = \
            "cancelled"
        self.runs(hub.push(DOC))

    def test_not_new(self):
        """An image the files already have
        would change, not add: refused."""
        hub = self.hub()
        with self.assertRaises(reuse.Skip):
            self.drew(
                hub, {SHOTS + "a.png": PNG})

    def test_other_evidence(self):
        hub = self.hub()
        found = hub.push({SWIFT: "3"})
        saved = found["evidence"]
        with tar_of({NEW: PNG}) as tar:
            images = reuse.drawn(tar.name)
        for change in (
                dict(run=1),
                dict(merge="other"),
                dict(version=0),
                dict(inputs="other")):
            with self.assertRaises(
                    reuse.Skip):
                reuse.recorded(
                    hub, self.job(saved),
                    dict(saved, **change),
                    images)

    def test_only_snapshot_files(self):
        for name in (
                SWIFT, "project.yml",
                "../" + NEW, "/" + NEW,
                "docs/__Snapshots__/b.png"):
            with tar_of({name: PNG}) as tar:
                with self.assertRaises(
                        reuse.Skip):
                    reuse.drawn(tar.name)
        with tar_of({}) as tar:
            with self.assertRaises(
                    reuse.Skip):
                reuse.drawn(tar.name)

    def test_every_image_drawn(self):
        """Each image a test passed on
        drawing must be among those saved,
        or no evidence is written."""
        other = SHOTS + "c.png"
        with tar_of({NEW: PNG}) as tar:
            images = reuse.drawn(tar.name)
        self.assertEqual(
            reuse.complete(images, [NEW]),
            images)
        for wanted in ([NEW, other],
                       [other], [], [""]):
            with self.assertRaises(
                    reuse.Skip):
                reuse.complete(
                    images, wanted)

    def test_files_as_git_has_them(self):
        data = b"\x89PNG image"
        want = subprocess.run(
            ["git", "hash-object",
             "--stdin"],
            input=data, capture_output=True,
            check=True).stdout.decode()
        self.assertEqual(
            reuse.blob(data), want.strip())
        with tar_of({NEW: PNG}) as tar:
            self.assertEqual(
                reuse.drawn(tar.name),
                [(NEW, "100644",
                  reuse.blob(PNG.encode()))])
        with tar_of(
                {NEW: PNG}, 0o755) as tar:
            found = reuse.drawn(tar.name)
            self.assertEqual(
                found[0][1], "100755")


class Main(Case):
    def test_merged_docs_follow_up(self):
        for hub in self.modes():
            hub.push(DOC)
            hub.push(MORE)
            self.reuses(hub.merge(), 1)

    def test_rerun(self):
        """Re-run all jobs, on main too."""
        for hub in self.modes():
            hub.push(DOC)
            found = hub.merge(**AGAIN)
            self.runs(found, reuse.RERUN)
        for hub in self.modes():
            self.runs(hub.merge(**AGAIN))

    def test_merged_tested_commit(self):
        for hub in self.modes():
            self.reuses(hub.merge(), 1)

    def test_evidence_needed(self):
        """Gone after 14 days, say."""
        for hub in self.modes():
            hub.saved.clear()
            self.runs(hub.merge(), """\
no evidence saved""")

    def test_other_change_reverted(self):
        """The run tested this PR with
        another's change, undone on main
        before the merge: the files are the
        branch's, but nothing tested them
        alone."""
        for change in (BUMP, {PACKAGE: "2"}):
            for hub in self.modes():
                hub.other(change)
                hub.push({SWIFT: "3"})
                hub.behind.clear()
                hub.other({})
                found = hub.merge()
                head, main = (
                    hub.commits[c]["commit"]
                    ["tree"] for c in
                    (hub.head, hub.last))
                self.assertEqual(head, main)
                self.runs(found, """\
different base commit""")

    def test_unrelated_push(self):
        for hub in self.modes():
            hub.push(DOC)
            self.runs(hub.merge(pull=False))

    def test_other_files(self):
        for hub in self.modes():
            hub.push(DOC)
            hub.files[SWIFT] = "3"
            self.runs(hub.merge())

    def test_behind_main(self):
        """Another PR merged first, then
        this one's run tested both."""
        for hub in self.modes():
            hub.other(BUMP)
            hub.push({SWIFT: "3"})
            found = hub.merge()
            self.reuses(found, 2)
            self.assertIn(
                "tested it merged into main",
                found["why"])

    def test_docs_behind_main(self):
        """Its last run reused that one."""
        for hub in self.modes():
            hub.other(BUMP)
            hub.push({SWIFT: "3"})
            hub.push(DOC)
            self.reuses(hub.merge(), 2)

    def test_untested_with_main(self):
        """The other PR merged after this
        one's last run: nothing tested the
        two together."""
        for hub in self.modes():
            hub.other(BUMP)
            self.runs(hub.merge(), """\
different base commit""")

    def test_main_moved_again(self):
        """Tested with one, not the next."""
        for hub in self.modes():
            hub.other(BUMP)
            hub.push({SWIFT: "3"})
            hub.other({"project.yml": "4"})
            self.runs(hub.merge(), """\
different base commit""")

    def test_behind_main_failed(self):
        for hub in self.modes():
            hub.other(BUMP)
            hub.push({SWIFT: "3"}, "failure")
            self.runs(hub.merge(), """\
The PR's last run didn't pass.""")

    def test_behind_main_lost_evidence(self):
        for hub in self.modes():
            hub.other(BUMP)
            hub.push({SWIFT: "3"})
            del hub.saved[101]
            self.runs(hub.merge())

    def test_behind_main_template(self):
        for hub in self.modes():
            hub.other(BUMP)
            hub.push({SWIFT: "3"})
            hub.ci = "c2"
            self.runs(hub.merge(), """\
different template revision""")

    def test_changed_base(self):
        """Main moved, to the same files."""
        for hub in self.modes():
            hub.push(DOC)
            moved = hub.commit(
                FILES, [hub.base])
            self.runs(hub.merge(moved), """\
different base commit""")

    def test_failed_last_run(self):
        for hub in self.modes():
            hub.push({SWIFT: "3"}, "failure")
            self.runs(hub.merge())

    def test_lost_evidence(self):
        for hub in self.modes():
            hub.push(DOC)
            del hub.saved[100]
            self.runs(hub.merge())

    def test_changed_template(self):
        for hub in self.modes():
            hub.push(DOC)
            hub.ci = "c2"
            self.runs(hub.merge())


class MainDocs(Case):
    """A push to main that changes only
    docs since main's previous commit."""

    def hubs(self, ends="success"):
        """A hub for each flow, main's
        commit run on main as `ends`."""
        for parallel in (False, True):
            hub = Hub(parallel)
            with self.subTest(hub=parallel):
                yield hub, hub.main_run(
                    hub.base, ends=ends)

    def test_docs_pr(self):
        for hub, tested in self.hubs():
            hub.docs_pr(DOC, hub.base)
            _, found = hub.land()
            self.reuses(found,
                        tested["run_number"])
            self.assertTrue(found["docs"])
            self.assertIn(
                "Only docs changed since",
                found["why"])

    def test_direct_push(self):
        for hub, tested in self.hubs():
            hub.docs_pr(DOC, hub.base)
            _, found = hub.land(pull=False)
            self.reuses(found,
                        tested["run_number"])

    def test_docs_in_a_row(self):
        """Back to the run that tested."""
        for hub, tested in self.hubs():
            for change in (DOC, MORE):
                hub.docs_pr(change, hub.base)
                commit, found = hub.land()
                number = tested["run_number"]
                self.reuses(found, number)
                hub.main_run(commit, found)
                hub.base = commit

    def test_code_pr(self):
        for hub, _ in self.hubs():
            hub.docs_pr(CODE, hub.base)
            _, found = hub.land()
            self.runs(found, "More than")
            self.assertFalse(found["docs"])

    def test_nested_markdown(self):
        """A .md in the app is a build
        input."""
        for hub, _ in self.hubs():
            hub.docs_pr({"App/Help.md": "2"},
                        hub.base)
            _, found = hub.land()
            self.runs(found, "More than")

    def test_failed_main_run(self):
        for hub, _ in self.hubs("failure"):
            hub.docs_pr(DOC, hub.base)
            _, found = hub.land()
            self.runs(found, "no green run")

    def test_pending_main_run(self):
        for hub, _ in self.hubs("pending"):
            hub.docs_pr(DOC, hub.base)
            _, found = hub.land()
            self.runs(found, "no green run")

    def test_cancelled_main_run(self):
        for hub, _ in self.hubs("cancelled"):
            hub.docs_pr(DOC, hub.base)
            _, found = hub.land()
            self.runs(found, "no green run")

    def test_red_job_in_green_run(self):
        for hub, tested in self.hubs():
            hub.jobs[tested["id"]][1][
                "conclusion"] = "failure"
            hub.docs_pr(DOC, hub.base)
            _, found = hub.land()
            self.runs(found, "Main's run of")

    def test_newer_failure(self):
        """A failed run after the pass, on
        the same files, wins."""
        for hub, tested in self.hubs():
            hub.docs_pr(DOC, hub.base)
            commit, found = hub.land()
            self.reuses(found,
                        tested["run_number"])
            hub.main_run(commit, None,
                         "failure")
            hub.docs_pr(MORE, commit)
            _, found = hub.land()
            self.runs(found, "no green run")

    def test_other_template(self):
        for hub, _ in self.hubs():
            hub.docs_pr(DOC, hub.base)
            hub.ci = "c2"
            _, found = hub.land()
            self.runs(found,
                      "another template")

    def test_same_template_files(self):
        """A new release whose .github is
        the same counts as the same."""
        for hub, tested in self.hubs():
            hub.github["c3"] = "t1"
            hub.docs_pr(DOC, hub.base)
            hub.ci = "c3"
            _, found = hub.land()
            self.reuses(found,
                        tested["run_number"])

    def test_rerun(self):
        for hub, _ in self.hubs():
            hub.docs_pr(DOC, hub.base)
            _, found = hub.land(**AGAIN)
            self.runs(found, reuse.RERUN)

    def test_too_many_in_a_row(self):
        for hub, tested in self.hubs():
            for _ in range(reuse.DEPTH + 1):
                hub.docs_pr(
                    {"README.md": f"{_}9"},
                    hub.base)
                commit, found = hub.land()
                number = tested["run_number"]
                self.reuses(found, number)
                hub.main_run(commit, found)
                hub.base = commit
            hub.docs_pr(DOC, hub.base)
            _, found = hub.land()
            self.runs(found, "Too many")

    def unproven(self, hub, why):
        """The merge runs the suite, as its
        PR's run doesn't prove it. So does a
        docs-only push after it, even when
        main's run skipped on that run's
        strength (an older script did)."""
        run = hub.runs[-1]
        commit, found = hub.land()
        self.runs(found, why)
        hub.main_run(commit,
                     reuse.result(run))
        hub.docs_pr(DOC, commit)
        _, found = hub.land()
        self.runs(found, why)

    def test_proof_on_other_template(self):
        for parallel in (False, True):
            with self.subTest(hub=parallel):
                hub = Hub(parallel)
                hub.ci = "c2"
                self.runs(hub.push(CODE))
                hub.ci = "c1"
                self.unproven(hub, """\
different template""")

    def test_proof_missing_a_shard(self):
        """A PR run without every parallel
        shard proves nothing."""
        hub = Hub(parallel=True)
        self.runs(hub.push(CODE))
        jobs = hub.jobs[hub.runs[-1]["id"]]
        jobs[:] = [
            j for j in jobs
            if "local" not in j["name"]]
        self.unproven(hub, """\
Test (localization) didn""")

    def test_proof_without_evidence(self):
        """A PR run's merge tree is known
        only from its evidence."""
        for parallel in (False, True):
            with self.subTest(hub=parallel):
                hub = Hub(parallel)
                self.runs(hub.push(CODE))
                del hub.saved[
                    hub.runs[-1]["id"]]
                self.unproven(
                    hub, "no evidence")

    def test_proof_of_another_merge(self):
        """The PR run tested a merge tree
        other than these files."""
        for parallel in (False, True):
            with self.subTest(hub=parallel):
                hub = Hub(parallel)
                self.runs(hub.push(CODE))
                run = hub.runs[-1]["id"]
                saved = json.loads(
                    zipfile.ZipFile(io.BytesIO(
                        hub.saved[run])).read(
                        reuse.FILE))
                saved["inputs"] = "other"
                hub.saved[run] = zipped(
                    json.dumps(saved))
                self.unproven(
                    hub, "different build")

    def test_proof_of_a_tested_merge(self):
        """Back through a tested merge to the
        PR run that tested it."""
        for parallel in (False, True):
            with self.subTest(hub=parallel):
                hub = Hub(parallel)
                self.runs(hub.push(CODE))
                commit, found = hub.land()
                self.reuses(found, 1)
                hub.main_run(commit, found)
                hub.docs_pr(DOC, commit)
                _, found = hub.land()
                self.reuses(found, 1)
                self.assertTrue(found["docs"])

    def test_no_main_branch_run(self):
        """A run of the same commit on
        another branch isn't main's."""
        for hub, tested in self.hubs():
            tested["head_branch"] = "topic"
            hub.docs_pr(DOC, hub.base)
            _, found = hub.land()
            self.runs(found, "no green run")


class Docs(unittest.TestCase):
    def test_docs(self):
        for path in ("README.md",
                     "docs/a/b.png",
                     "site/style.css"):
            self.assertTrue(
                reuse.is_doc(path))

    def test_inputs(self):
        for path in ("App/Help.md", "docs",
                     ".github/a.md",
                     "tools/README.md",
                     "App/docs/a.md",
                     "notes.txt"):
            self.assertFalse(
                reuse.is_doc(path))


if __name__ == "__main__":
    unittest.main()
