"""Which of app-ci.yml's jobs run: reads
the workflow itself and works out each
job's `if`, as GitHub does, for a PR's
push with and without a run to reuse, a
docs-only PR, a recording, a manual run
and a push to main, in the one-Mac flow
and with `parallel`.
"""
import json
import pathlib
import re
import subprocess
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
QUICK = {"lines", "strings", "scripts"}
SWIFT = {"lint", "screens"}
MAC = {"build", "test", "coverage",
       "release", "serial"}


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
             steps=None, **inputs):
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
    github = {
        "event_name": event, "ref": ref,
        "event": {
            "action": action,
            "label": {"name": label},
            "pull_request": {"labels": [
                {"name": name}
                for name in labels]},
        },
    }
    context = {"inputs": given,
               "github": github,
               "steps": {}}
    changes = JOBS["changes"]
    # Each step's outputs, when its `if`
    # lets it run.
    for step in changes["steps"]:
        name = step.get("id")
        if not name or not truthy(evaluate(
                step.get("if", "true"),
                context)):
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
    return {name for name in JOBS
            if name not in other
            and runs(name)}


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
DOCS_MAIN = {"tested": {"tested": "true",
                        "docs": "true"}}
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
                QUICK | SWIFT
                | self.suite(parallel))

    def test_reused_push(self):
        """No Mac job; every quick check
        still reports on the commit."""
        for parallel in self.modes():
            self.assertEqual(
                simulate(parallel=parallel,
                         steps=REUSE),
                QUICK | SWIFT)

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
                    QUICK | SWIFT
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
                        QUICK | SWIFT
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
                found, QUICK | SWIFT
                | self.suite(parallel))

    def test_main(self):
        for parallel in self.modes():
            found = simulate(
                parallel=parallel, **MAIN)
            self.assertEqual(
                found, QUICK | SWIFT
                | self.suite(parallel))

    def test_main_tested(self):
        """Only the build, for the cache."""
        for parallel in self.modes():
            found = simulate(
                parallel=parallel,
                steps=TESTED, **MAIN)
            self.assertEqual(
                found,
                QUICK | SWIFT | {"build"})

    def test_main_docs_only(self):
        """No Mac job at all: the previous
        commit warmed the cache."""
        for parallel in self.modes():
            found = simulate(
                parallel=parallel,
                steps=DOCS_MAIN, **MAIN)
            self.assertEqual(
                found, QUICK | SWIFT)

    def test_reuse_only_in_a_pr(self):
        """A branch's push is no PR: its
        `tested` step doesn't run."""
        found = simulate(
            event="push",
            ref="refs/heads/release",
            steps=dict(TESTED, **REUSE))
        self.assertEqual(
            found,
            QUICK | SWIFT | {"serial"})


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
