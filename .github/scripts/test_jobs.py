"""Which of app-ci.yml's jobs run: reads
the workflow itself and works out each
job's `if`, as GitHub does, for a PR's
push with and without a run to reuse, a
docs-only PR, a recording, a manual run
and a push to main, in the one-Mac flow
and with `parallel`.
"""
import json
import os
import pathlib
import re
import subprocess
import tempfile
import unittest

import reuse

HERE = pathlib.Path(__file__).parent
WORKFLOW = HERE.parent / "workflows" \
    / "app-ci.yml"
FILE = json.loads(subprocess.run(
    ["ruby", "-ryaml", "-rjson", "-e", """
      print JSON.generate(YAML.safe_load(
        File.read(ARGV[0]), aliases: true))
    """, str(WORKFLOW)],
    capture_output=True, text=True,
    check=True,
).stdout)
JOBS = FILE["jobs"]
TOKEN = re.compile(r"""\s*(?:
    '((?:[^']|'')*)'
    | ([A-Za-z_][\w.*-]*)
    | (==|!=|&&|\|\||[!(),])
)""", re.X)
STATUS = re.compile(
    r"\b(always|cancelled|failure|success)"
    r"\(")
QUICK = {"checks"}
# The checks only a code change gets, by
# step name, when the cache has no image.
SWIFT = {"SwiftLint image",
         "actions/cache/restore",
         "SwiftLint", "Pack the image",
         "Screen list"}
MAC = {"build", "test", "coverage",
       "release", "serial"}
# The context of the last simulate().
LAST = {}


def truthy(value):
    return value not in (None, False, "", 0)


def number(value):
    if value in (None, ""):
        return 0
    try:
        return float(value)
    except ValueError:
        return float("nan")


def same(left, right):
    """GitHub's ==: text without case, mixed
    types as numbers."""
    both = isinstance(left, str) \
        and isinstance(right, str)
    if both:
        return left.lower() == right.lower()
    if type(left) is type(right):
        return left == right
    return number(left) == number(right)


def text(value):
    if isinstance(value, bool):
        return str(value).lower()
    if value is None:
        return ""
    return str(value)


class Expression:
    """A GitHub expression, with the
    operators and functions app-ci.yml's
    conditions use."""

    def __init__(self, source, context):
        self.tokens = []
        position = 0
        source = source.strip()
        while position < len(source):
            found = TOKEN.match(
                source, position)
            assert found, source[position:]
            position = found.end()
            self.tokens.append(
                found.groups())
        self.context = context

    def peek(self):
        if not self.tokens:
            return None
        return self.tokens[0][2]

    def take(self, operator):
        if self.peek() != operator:
            return False
        self.tokens.pop(0)
        return True

    def value(self):
        result = self.either()
        assert not self.tokens, self.tokens
        return result

    def either(self):
        left = self.both()
        while self.take("||"):
            right = self.both()
            left = left if truthy(left) \
                else right
        return left

    def both(self):
        left = self.equal()
        while self.take("&&"):
            right = self.equal()
            left = right if truthy(left) \
                else left
        return left

    def equal(self):
        left = self.unary()
        if self.take("=="):
            return same(left, self.unary())
        if self.take("!="):
            right = self.unary()
            return not same(left, right)
        return left

    def unary(self):
        if self.take("!"):
            return not truthy(self.unary())
        if self.take("("):
            inner = self.either()
            assert self.take(")")
            return inner
        string, name, other = \
            self.tokens.pop(0)
        assert other is None, other
        if name is None:
            return string.replace("''", "'")
        if self.take("("):
            return self.call(name)
        return self.lookup(name)

    def call(self, name):
        args = []
        while not self.take(")"):
            args.append(self.either())
            self.take(",")
        if name == "contains":
            items = args[0] or []
            return any(same(item, args[1])
                       for item in items)
        # No job failed or was cancelled
        # here.
        return {"always": True,
                "success": True,
                "cancelled": False,
                "failure": False}[name]

    def lookup(self, name):
        if name in ("true", "false"):
            return name == "true"
        found = self.context
        for part in name.split("."):
            if part == "*":
                if isinstance(found, dict):
                    found = list(
                        found.values())
            elif isinstance(found, list):
                found = [item.get(part)
                         for item in found]
            elif isinstance(found, dict):
                found = found.get(part)
            else:
                return None
        return found


def evaluate(source, context):
    """An `if` (bare or in ${{ }}), or a
    string with ${{ }} in it."""
    source = source.strip()
    parts = re.split(
        r"\$\{\{(.*?)\}\}", source,
        flags=re.S)
    if len(parts) == 1:
        return Expression(
            source, context).value()
    values = [
        Expression(part, context).value()
        if index % 2 else part
        for index, part in enumerate(parts)]
    if len(parts) == 3 and not (
            parts[0] or parts[2]):
        return values[1]
    return "".join(text(v) for v in values)


def simulate(event="pull_request",
             ref="refs/pull/7/merge",
             action="synchronize",
             labels=(), label=None,
             steps=None, attempt=1,
             fork=False, **inputs):
    """The jobs that run. `steps` are the
    outputs Detect changes' steps would
    write, if they run."""
    given = {}
    # YAML reads the key `on` as true.
    events = FILE.get("true") or FILE["on"]
    declared = events[
        "workflow_call"]["inputs"]
    for name, input_ in declared.items():
        given[name] = inputs.pop(
            name.replace("-", "_"),
            input_["default"])
    assert not inputs, inputs
    head = "them/app" if fork else "me/app"
    github = {
        "event_name": event, "ref": ref,
        "repository": "me/app",
        "run_attempt": str(attempt),
        "event": {
            "action": action,
            "label": {"name": label},
            "pull_request": {
                "labels": [
                    {"name": name}
                    for name in labels],
                "head": {"repo": {
                    "full_name": head}}},
        },
    }
    context = {"inputs": given,
               "github": github,
               "steps": {}}
    changes = JOBS["changes"]
    # Each step's outputs, when its `if`
    # lets it run.
    ran = set()
    for step in changes["steps"]:
        name = step.get("id")
        if not truthy(evaluate(
                step.get("if", "true"),
                context)):
            continue
        ran.add(step.get("name") or name)
        if not name:
            continue
        outputs = dict(
            (steps or {}).get(name, {}))
        if name == "run":
            outputs["run"] = text(evaluate(
                step["env"]["RUN"], context))
        context["steps"][name] = {
            "outputs": outputs,
            "outcome": "success"}
    done = {"changes": truthy(evaluate(
        changes["if"], context))}
    outputs = {
        name: text(evaluate(value, context))
        for name, value
        in changes["outputs"].items()}
    context["needs"] = {
        "changes": {"outputs": outputs}}

    def runs(name):
        if name in done:
            return done[name]
        job = JOBS[name]
        needs = job.get("needs", [])
        if isinstance(needs, str):
            needs = [needs]
        source = job.get("if", "true")
        ready = all(
            [runs(need) for need in needs])
        if STATUS.search(source):
            ready = True
        done[name] = ready and truthy(
            evaluate(source, context))
        return done[name]

    other = ("changes", "ios-update",
             "unhold")
    LAST.clear()
    LAST.update(context, ran=ran)
    return {name for name in JOBS
            if name not in other
            and runs(name)}


def checks(**given):
    """The names of the Quick checks steps
    that run, when the job does and each
    step before passed (a cache miss)."""
    if "checks" not in simulate(**given):
        return None
    context = dict(LAST, steps={})
    found = set()
    for step in JOBS["checks"]["steps"]:
        name = step.get("name") \
            or step["uses"].split("@")[0]
        ran = truthy(evaluate(
            step.get("if", "true"), context))
        if ran:
            found.add(name)
        if "id" in step:
            context["steps"][step["id"]] = {
                "outcome": "success"
                if ran else "skipped",
                "outputs": {}}
    return found


def pattern(glob):
    """A glob of the filter's, as a regex:
    * stays in a folder, ** doesn't."""
    parts = re.split(r"(\*\*|\*)", glob)
    return "".join(
        {"**": ".*", "*": "[^/]*"}.get(
            part, re.escape(part))
        for part in parts) + "$"


def changed(*paths):
    """The filter step's output for a PR
    changing these files: code if any file
    passes every pattern (`every`)."""
    step = next(
        step for step
        in JOBS["changes"]["steps"]
        if step.get("id") == "filter")
    options = step["with"]
    assert options[
        "predicate-quantifier"] == "every"
    globs = re.findall(
        r"- '(.*)'", options["filters"])

    def passes(path, glob):
        if glob.startswith("!"):
            return not re.match(
                pattern(glob[1:]), path)
        return bool(
            re.match(pattern(glob), path))

    code = any(
        all(passes(path, glob)
            for glob in globs)
        for path in paths)
    return {"filter": {
        "code": str(code).lower()}}


CODE = {"filter": {"code": "true"}}
DOCS = {"filter": {"code": "false"}}
REUSE = dict(CODE, reuse={"run": "100"})
TESTED = {"tested": {"tested": "true"}}
WARM = dict(TESTED, warm={"warm": "true"})
FRESH = dict(TESTED, warm={"warm": "false"})
DOCS_MAIN = {"tested": {"tested": "true",
                        "docs": "true"},
             "warm": {"warm": "true"}}
MAIN = dict(event="push",
            ref="refs/heads/main")
RECORD = dict(record=True, hold=True)
LABEL = "record-snapshots"


class Jobs(unittest.TestCase):
    def suite(self, parallel, record=False):
        """The jobs that are the suite."""
        if not parallel:
            return {"serial"}
        if record:
            return {"build", "test"}
        return MAC - {"serial"}

    def modes(self):
        for parallel in (False, True):
            with self.subTest(mode=parallel):
                yield parallel

    def test_mac_jobs(self):
        """A new Mac job needs a place in
        these cases."""
        macs = {
            name
            for name, job in JOBS.items()
            if job["runs-on"]
            != "ubuntu-latest"}
        self.assertEqual(macs, MAC)

    def test_code_push(self):
        for parallel in self.modes():
            self.assertEqual(
                simulate(parallel=parallel,
                         steps=CODE),
                QUICK | self.suite(parallel))

    def test_reused_push(self):
        """No Mac job; every quick check
        still reports on the commit."""
        for parallel in self.modes():
            self.assertEqual(
                simulate(parallel=parallel,
                         steps=REUSE),
                QUICK)

    def test_docs_only_pr(self):
        """The whole-PR filter, as before:
        no lookup either."""
        for parallel in self.modes():
            steps = dict(REUSE, **DOCS)
            self.assertEqual(
                simulate(parallel=parallel,
                         steps=steps),
                QUICK)
        self.assertEqual(
            simulate(steps=DOCS), QUICK)

    def test_filter_is_reuse_docs(self):
        """The PR filter and reuse.py agree
        on what a doc is."""
        for path in (
            "README.md", "ITERATION.md",
            "docs/NEW-APP.md",
            "docs/appstore/header.png",
            "site/index.html",
            "App/Help.md",
            "AppTests/Fixtures/case.md",
            "Packages/T/README.md",
            ".github/NOTES.md",
            "tools/README.md",
            "App/docs/a.md", "docs",
            "project.yml", "App/Home.swift",
        ):
            code = changed(path) == CODE
            self.assertEqual(
                code, not reuse.is_doc(path),
                path)

    def test_nested_markdown_only_pr(self):
        """A Markdown fixture or resource
        is a build input: the suite runs,
        with no earlier run needed."""
        for parallel in self.modes():
            for path in (
                    "App/Help.md",
                    "AppTests/Fixtures/a.md"):
                steps = changed(
                    path, "README.md")
                self.assertEqual(
                    simulate(parallel=parallel,
                             steps=steps),
                    QUICK
                    | self.suite(parallel))

    def test_root_docs_only_pr(self):
        """Still cheap."""
        for parallel in self.modes():
            steps = changed(
                "README.md", "docs/a/b.md",
                "site/style.css")
            self.assertEqual(
                simulate(parallel=parallel,
                         steps=steps),
                QUICK)

    def test_recording(self):
        """Never reused, even on docs."""
        for parallel in self.modes():
            for steps in (REUSE, DOCS):
                for event in (
                    dict(action="labeled",
                         label=LABEL),
                    dict(labels=[LABEL]),
                ):
                    found = simulate(
                        parallel=parallel,
                        steps=steps,
                        **RECORD, **event)
                    self.assertEqual(
                        found,
                        QUICK
                        | self.suite(
                            parallel, True))

    def test_recording_other_events(self):
        for event in (
                dict(action="labeled",
                     label="lgtm:claude"),
                dict(action="synchronize")):
            self.assertEqual(
                simulate(steps=REUSE,
                         **RECORD, **event),
                set())

    def test_manual_run(self):
        for parallel in self.modes():
            found = simulate(
                event="workflow_dispatch",
                ref="refs/heads/topic",
                parallel=parallel,
                steps=REUSE)
            self.assertEqual(
                found,
                QUICK | self.suite(parallel))

    def test_main(self):
        for parallel in self.modes():
            found = simulate(
                parallel=parallel, **MAIN)
            self.assertEqual(
                found,
                QUICK | self.suite(parallel))

    def test_main_tested(self):
        """Only the build, for the cache,
        and only when it's due."""
        for parallel in self.modes():
            found = simulate(
                parallel=parallel,
                steps=WARM, **MAIN)
            self.assertEqual(
                found,
                QUICK | {"build"})
            found = simulate(
                parallel=parallel,
                steps=FRESH, **MAIN)
            self.assertEqual(
                found, QUICK)
            self.assertIn(
                "Saved build", LAST["ran"])

    def test_main_docs_only(self):
        """No Mac job at all: the previous
        commit warmed the cache."""
        for parallel in self.modes():
            found = simulate(
                parallel=parallel,
                steps=DOCS_MAIN, **MAIN)
            self.assertEqual(
                found, QUICK)
            self.assertNotIn(
                "Saved build", LAST["ran"])

    def test_untested_skips_the_look(self):
        """A full run saves a new build
        itself, whatever its age."""
        push = dict(steps=CODE)
        for given in (MAIN, push):
            for parallel in self.modes():
                simulate(parallel=parallel,
                         **given)
                self.assertNotIn(
                    "Saved build",
                    LAST["ran"])

    def test_reuse_only_in_a_pr(self):
        """A branch's push is no PR: its
        `tested` step doesn't run."""
        found = simulate(
            event="push",
            ref="refs/heads/release",
            steps=dict(TESTED, **REUSE))
        self.assertEqual(
            found,
            QUICK | {"serial"})


WAIT = "Wait for the recording"
START = "Start the waiting tests"


class Waiting(unittest.TestCase):
    """A push while the label is on: the
    suite waits for the recording
    (wait-recording.sh), one Mac, not
    two."""

    def ran(self, **given):
        simulate(**given)
        return LAST["ran"]

    def test_push_with_the_label_waits(self):
        for parallel in (False, True):
            self.assertIn(WAIT, self.ran(
                labels=[LABEL], steps=CODE,
                parallel=parallel))

    def test_it_is_the_recorded_event(self):
        """Waits exactly when the same
        event starts a recording."""
        for event in (
                dict(labels=[LABEL]),
                dict(labels=["lgtm:dot"]),
                dict(),
                dict(action="opened",
                     labels=[LABEL]),
                dict(action="reopened",
                     labels=[LABEL])):
            waits = WAIT in self.ran(
                steps=CODE, **event)
            records = bool(simulate(
                steps=CODE, **RECORD,
                **event))
            self.assertEqual(
                waits, records, event)

    def test_nothing_to_wait_with(self):
        """No Mac would run anyway: docs
        only, or a run to reuse."""
        for steps in (DOCS, REUSE):
            self.assertNotIn(WAIT, self.ran(
                labels=[LABEL], steps=steps))

    def test_a_rerun_tests(self):
        """Only a first attempt waits:
        the recording's end, or Re-run all
        jobs, runs the suite."""
        given = dict(labels=[LABEL],
                     steps=CODE, attempt=2)
        self.assertNotIn(
            WAIT, self.ran(**given))
        self.assertEqual(
            simulate(**given),
            QUICK | {"serial"})

    def test_others_never_wait(self):
        for given in (
                dict(fork=True),
                dict(event="workflow_dispatch",
                     ref="refs/heads/topic"),
                dict(**MAIN),
                dict(**RECORD)):
            self.assertNotIn(WAIT, self.ran(
                labels=[LABEL], steps=CODE,
                **given), given)

    def test_waits_before_any_mac(self):
        """In Detect changes, which every
        other job needs, and it may cancel
        the run."""
        changes = JOBS["changes"]
        names = [step.get("name") for step
                 in changes["steps"]]
        self.assertIn(WAIT, names)
        self.assertEqual(
            changes["permissions"]["actions"],
            "write")
        step = changes["steps"][
            names.index(WAIT)]
        self.assertIn(
            "wait-recording.sh wait",
            step["run"])

    def test_label_off_by_hand_starts(self):
        """No recording ends then, so
        its run starts the tests."""
        off = dict(action="unlabeled",
                   steps=CODE, **RECORD)
        self.assertIn(START, self.ran(
            label=LABEL, **off))
        other = dict(label="lgtm:dot")
        for given in (
                dict(**other, **off),
                dict(action="labeled",
                     label=LABEL,
                     steps=CODE, **RECORD),
                dict(action="unlabeled",
                     label=LABEL,
                     steps=CODE)):
            self.assertNotIn(
                START, self.ran(**given))
        names = [step.get("name") for step
                 in JOBS["changes"]["steps"]]
        step = JOBS["changes"]["steps"][
            names.index(START)]
        self.assertIn(
            "wait-recording.sh resume",
            step["run"])


class Checks(unittest.TestCase):
    """The one Linux job and the template
    it and the others unpack."""

    def needs(self, name):
        """Every job the job waits for."""
        needs = JOBS[name].get("needs", [])
        if isinstance(needs, str):
            needs = [needs]
        found = set(needs)
        for need in needs:
            found |= self.needs(need)
        return found

    def test_macs_wait_for_checks(self):
        """A Mac starts only once the
        checks passed: no status function
        lets one run after a failure."""
        for name in MAC:
            self.assertIn(
                "checks", self.needs(name),
                name)
            self.assertIsNone(STATUS.search(
                JOBS[name].get("if", "")),
                name)

    def test_swift_checks_need_code(self):
        every = checks(steps=CODE)
        self.assertLessEqual(SWIFT, every)
        docs = checks(steps=DOCS)
        self.assertEqual(
            every - docs, SWIFT)
        for name in ("Line length",
                     "Test the scripts",
                     "String catalog",
                     "ShellCheck",
                     "actionlint",
                     "Runner labels"):
            self.assertIn(name, docs)

    def test_checks_on_main_and_record(self):
        for given in (
            MAIN, dict(steps=TESTED, **MAIN),
            dict(steps=DOCS, labels=[LABEL],
                 **RECORD),
        ):
            self.assertLessEqual(
                SWIFT, checks(**given))

    def test_each_check_runs_alone(self):
        """A failed check doesn't hide the
        next: each has its own condition,
        which a failure doesn't stop."""
        steps = JOBS["checks"]["steps"]
        names = [step.get("name")
                 for step in steps]
        first = names.index("Line length")
        for step in steps[first:]:
            self.assertIn(
                "!cancelled()", step["if"],
                step.get("name"))

    def test_one_fetch(self):
        """Only Detect changes fetches the
        template; every other job unpacks
        its copy before a script runs or
        the project (which lists the
        Screens package there) is made."""
        for name, job in JOBS.items():
            steps = job["steps"]
            fetches = [
                step for step in steps
                if "ios-template" in str(
                    step.get("with", {}).get(
                        "repository", ""))]
            self.assertEqual(
                len(fetches),
                name == "changes", name)
            if name == "changes":
                continue
            uses = [
                index for index, step
                in enumerate(steps)
                if re.search(
                    r"\.ci/|xcodegen",
                    step.get("run", ""))]
            unpack = [
                index for index, step
                in enumerate(steps)
                if step.get("name")
                == "Unpack the template"]
            self.assertEqual(
                len(unpack), 1, name)
            self.assertLess(
                unpack[0], uses[0], name)
            got = steps[unpack[0] - 1]
            self.assertEqual(
                got["with"]["name"],
                "ci-template", name)

    def test_template_packed(self):
        steps = JOBS["changes"]["steps"]
        names = [step.get("name")
                 for step in steps]
        at = names.index("Pack the template")
        self.assertEqual(
            steps[at + 1]["with"]["name"],
            "ci-template")
        self.assertNotIn("if", steps[at])
        self.assertNotIn("if", steps[at + 1])


class NewImages(unittest.TestCase):
    """A new screen's images are pushed by
    a job of their own, after the Mac job
    that drew them has passed."""

    def steps(self, job):
        return [step.get("name")
                or step["uses"].split("@")[0]
                for step
                in JOBS[job]["steps"]]

    def test_pushed_after_the_suite(self):
        job = JOBS["images"]
        self.assertEqual(
            job["needs"], "serial")
        self.assertEqual(
            job["runs-on"], "ubuntu-latest")
        self.assertIsNone(
            STATUS.search(job["if"]))
        for images, runs in (
                ("true", True), ("", False)):
            needs = {"serial": {"outputs": {
                "images": images}}}
            self.assertEqual(
                truthy(evaluate(
                    job["if"],
                    {"needs": needs})),
                runs)

    def test_evidence_before_the_push(self):
        """The push starts the run that
        reads the evidence, and ends this
        one: nothing comes after it."""
        steps = self.steps("images")
        self.assertEqual(
            steps[-1], "Push the images")
        added = steps.index(
            "Add the images to the evidence")
        self.assertEqual(
            steps[added + 1],
            "actions/upload-artifact")
        upload = JOBS["images"][
            "steps"][added + 1]["with"]
        self.assertEqual(
            upload["name"], reuse.ARTIFACT)
        self.assertEqual(
            upload["path"], reuse.FILE)
        self.assertTrue(upload["overwrite"])

    def test_mac_job_leaves_the_tar(self):
        steps = JOBS["serial"]["steps"]
        save = next(
            index for index, step
            in enumerate(steps)
            if step.get("id") == "save")
        upload = next(
            step for step in steps[save:]
            if step.get("with", {}).get(
                "name") == "new-snapshots")
        self.assertEqual(
            upload["with"]["path"].split(),
            ["build/new-snapshots.tar",
             "build/new-images.txt"])
        self.assertIn(
            "steps.save.outputs.deferred",
            upload["if"])
        self.assertIn(
            "steps.save.outputs.deferred",
            JOBS["serial"]["outputs"]["images"])

    def test_only_where_ci_can_push(self):
        """Not on main or a manual run,
        which save nothing, for a fork's
        PR, whose branch CI can't push to,
        or without the snapshot app, whose
        push is what starts the run that
        reuses this one."""
        step = next(
            step for step
            in JOBS["serial"]["steps"]
            if step.get("name")
            == "Test (unit)")
        source = step["env"]["NEW_IMAGES"]
        for event, head, want, app in (
            ("pull_request", "o/app",
             "save", True),
            ("pull_request", "o/app",
             "", False),
            ("pull_request", "fork/app",
             "", True),
            ("push", None, "", True),
            ("workflow_dispatch", None,
             "", True),
        ):
            env = {"HAS_APP":
                   str(app).lower()}
            repo = {"full_name": head}
            github = {
                "event_name": event,
                "repository": "o/app",
                "event": {"pull_request": {
                    "head": {"repo": repo}}}}
            self.assertEqual(
                evaluate(source, {
                    "github": github,
                    "env": env}),
                want, (event, head, app))

    def test_parallel_saves_at_once(self):
        """The matrix's main shard has no
        `recorded` output: never deferred
        there."""
        names = [step.get("name")
                 for step
                 in JOBS["test"]["steps"]]
        self.assertIn(
            "Save snapshot images", names)
        self.assertNotIn(
            "new-snapshots",
            str(JOBS["test"]["steps"]))


class Lint(unittest.TestCase):
    """swiftlint.sh's modes for CI's cache
    of the image, with a stand-in
    docker."""

    def run_script(self, *args, have=True):
        with tempfile.TemporaryDirectory() \
                as folder:
            docker = pathlib.Path(
                folder) / "docker"
            docker.write_text(f"""#!/bin/sh
case "$1" in
  info) exit 0;;
  image) exit {0 if have else 1};;
  save) echo image > "$3";;
esac
""")
            docker.chmod(0o755)
            out = pathlib.Path(
                folder) / "out"
            args = [
                str(out) if a == "OUT" else a
                for a in args]
            path = folder + os.pathsep \
                + os.environ["PATH"]
            done = subprocess.run(
                [str(HERE / "swiftlint.sh"),
                 *args],
                capture_output=True,
                text=True, check=True,
                env=dict(os.environ,
                         PATH=path))
            return (done.stdout.strip(),
                    out.exists())

    def test_key_names_the_pin(self):
        pin = HERE.parent / "swiftlint" \
            / "Dockerfile"
        version = re.search(
            r"^FROM .*:(.+)$",
            pin.read_text(), re.M).group(1)
        key, _ = self.run_script("--key")
        self.assertRegex(
            key,
            r"^key=swiftlint-[a-z0-9.-]+$")
        self.assertTrue(
            key.endswith("-" + version), key)

    def test_save(self):
        self.assertEqual(
            self.run_script("--save", "OUT"),
            ("saved=true", True))

    def test_save_without_the_image(self):
        self.assertEqual(
            self.run_script(
                "--save", "OUT", have=False),
            ("", False))


class Expressions(unittest.TestCase):
    def test_values(self):
        context = {"a": dict(b="X", n=True)}
        for source, value in (
            ("a.b == 'x'", True),
            ("a.b != 'x' || a.c == ''",
             True),
            ("!a.n && 'y' || 'z'", "z"),
            ("${{ a.n && a.b }}", "X"),
            ("${{ a.n }}-${{ a.c }}",
             "true-"),
            ("contains(a.*, 'x')", True),
            ("a.n == 'true'", False),
            ("!cancelled() && (a.c || a.n)",
             True),
        ):
            self.assertEqual(
                evaluate(source, context),
                value, source)


if __name__ == "__main__":
    unittest.main()
