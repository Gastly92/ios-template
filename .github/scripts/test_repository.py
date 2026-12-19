"""Repository setup, without live writes."""
import io
import os
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import repository as setup
import bootstrap
sys.path.pop(0)

PROOF = dict(
  pr=1, audit=2, pages=3, head="a" * 40,
  merged="b" * 40, deployed="b" * 40,
  manual=None)

REPO = "Gastly92/quest"
ENV = dict(
  GITHUB_ACTIONS="true",
  GITHUB_REPOSITORY=REPO,
  HAS_KEY="true", HAS_ID="true",
  SLUG="gastly92-snapshots",
  AUTH="success", INSTALLATION="42")


class Setup(unittest.TestCase):
  def setUp(self):
    self.info = dict(
      full_name=REPO, default_branch="main",
      delete_branch_on_merge=True,
      allow_auto_merge=True, has_pages=True)
    self.checks = [
      dict(context=c, integration_id=15368)
      for c in ("CI Gate", "Snapshots")]
    self.pr = dict(
      required_approving_review_count=0)
    self.rules = [
      dict(type="deletion"),
      dict(type="non_fast_forward"),
      dict(type="pull_request",
           parameters=self.pr),
      dict(type="required_status_checks",
           parameters=dict(
             required_status_checks=(
               self.checks)))]
    self.site = dict(build_type="workflow")
    self.denied = ""
    self.writes = []

  def api(self, repo, path="", patch=None):
    self.assertEqual(repo, REPO)
    if self.denied:
      return {}, self.denied
    if patch:
      self.writes.append(patch)
      self.info.update(patch)
    if not path:
      return self.info, ""
    if path == "/pages":
      return self.site, ""
    self.assertTrue(path.startswith(
      "/rules/branches/main?"))
    return self.rules, ""

  def check(self, *args, code=1, env=ENV):
    out = io.StringIO()
    with (
      patch.object(setup, "api", self.api),
      patch.dict(os.environ, env,
                 clear=True),
      patch.object(sys, "stderr", out),
      patch.object(sys, "stdout", out),
      patch.object(sys, "argv",
                   ["audit", REPO, *args])
    ):
      self.assertEqual(setup.main(), code)
    return out.getvalue()

  def test_ready(self):
    self.check(code=0)
    self.assertFalse(self.writes)

  def test_missing(self):
    self.info.update(
      delete_branch_on_merge=False,
      allow_auto_merge=False,
      has_pages=False)
    self.rules.clear()
    result = self.check()
    self.assertEqual(
      result.count("**MISSING"), 4)
    self.assertFalse(self.writes)

  def test_unknown(self):
    for reason in ("HTTP 403", "HTTP 404",
                   "gh failed"):
      self.denied = reason
      result = self.check()
      self.assertIn(reason, result)
      self.assertNotIn("MISSING", result)
      self.assertIn("UNVERIFIED", result)

  def test_hidden(self):
    self.info.pop("allow_auto_merge")
    self.site.clear()
    self.assertEqual(self.check().count(
      "UNVERIFIED"), 2)

  def test_pages_source(self):
    self.site["build_type"] = "legacy"
    self.assertIn("MISSING", self.check())

  def test_rule_details(self):
    for rule in list(self.rules):
      self.rules.remove(rule)
      self.check()
      self.rules.append(rule)
    for check in self.checks:
      check["integration_id"] = None
      self.assertIn(check["context"],
                    self.check())
      check["integration_id"] = 15368
    self.checks[1]["context"] = (
      "Set Snapshots status")
    self.check()
    self.checks[1]["context"] = "Snapshots"
    self.pr.update(
      required_approving_review_count=1)
    self.check()

  def test_secret_is_not_installation(self):
    for field in ("HAS_ID", "HAS_KEY"):
      result = self.check(env={
        **ENV, field: "false",
        "AUTH": "skipped"})
      self.assertEqual(
        result.count("**MISSING"), 1)
      self.assertEqual(
        result.count("UNVERIFIED"), 2)
    result = self.check(env={
      **ENV, "AUTH": "failure"})
    self.assertNotIn("MISSING", result)
    self.check(env={**ENV, "SLUG": "other"})
    self.check(env={**ENV,
                    "INSTALLATION": ""})

  def test_partial_rules(self):
    self.rules[-1]["parameters"] = {}
    self.assertIn("UNVERIFIED", self.check())

  def test_gh_error(self):
    with patch.object(
        setup.subprocess, "run") as run:
      run.return_value.returncode = 1
      run.return_value.stderr = (
        "gh: Forbidden (HTTP 403)")
      self.assertEqual(setup.api(REPO),
                       ({}, "HTTP 403"))
      run.return_value.returncode = 0
      run.return_value.stdout = "null"
      self.assertTrue(setup.api(REPO)[1])


class Bootstrap(unittest.TestCase):
  def setUp(self):
    self.info = dict(
      full_name=REPO, default_branch="main",
      delete_branch_on_merge=True,
      allow_auto_merge=True, has_pages=True)
    self.mode = "workflow"
    self.rules = []
    self.writes = []
    self.auth = "success"
    self.head = "a" * 40
    self.runs = [
      self.run_info("ios-build", 1),
      self.run_info("repository-setup", 2)]
    self.fetches = []
    self.secrets = [
      {"name": "SNAPSHOT_APP_ID"},
      {"name": "SNAPSHOT_APP_KEY"}]
    self.deny = ""
    self.checks = True
    self.args = bootstrap.argparse.Namespace(
      repo=REPO, approve=None, pr=None,
      confirm=["installation"])

  def api(self, repo, path="", body=None,
          method="GET"):
    self.assertEqual(REPO, repo)
    if body:
      change = (method, path, body)
      self.writes.append(change)
      if not path:
        self.info.update(body)
      elif path == "/pages":
        self.info["has_pages"] = True
        self.mode = body["build_type"]
      elif path == "/rulesets":
        self.rules.extend(body["rules"])
      else:
        self.fail(path)
      return {}, ""
    if self.deny:
      return {}, self.deny
    if not path:
      return self.info, ""
    if path == "/pages":
      return {"build_type": self.mode}, ""
    if path.startswith("/actions/secrets"):
      return dict(
        total_count=len(self.secrets),
        secrets=self.secrets), ""
    if path.startswith("/rules/"):
      return self.rules, ""
    if path == "/pulls/1":
      return dict(
        state="open", base=dict(ref="main"),
        head=dict(sha=self.head,
                  repo=self.info)), ""
    if path.startswith("/actions/runs?"):
      return dict(
        total_count=len(self.runs),
        workflow_runs=self.runs), ""
    if path.startswith("/actions/runs/"):
      number = int(path.split("/")[3])
      self.fetches.append(number)
      name = ("CI Gate" if number % 2
              else "Verify repository setup")
      step = "Authenticate snapshot app"
      return dict(jobs=[dict(
        name=name, run_id=number,
        head_sha=self.head,
        conclusion="success", steps=[
          dict(name=step,
               conclusion=self.auth)])]), ""
    if "/statuses?" in path:
      bot = "github-actions[bot]"
      return [
        dict(state="success",
             context="Snapshots",
             creator=dict(login=bot))
      ] if self.checks else [], ""
    self.fail(path)

  def run_phase(self, code=1):
    out = io.StringIO()
    with (
      patch.object(setup, "api", self.api),
      patch.object(sys, "stdout", out)
    ):
      got = bootstrap.checkpoint(self.args)
    self.assertEqual(code, got,
                     out.getvalue())
    return out.getvalue()

  def test_preflight(self):
    self.assertIn("NOT READY",
                  self.run_phase(0))
    self.args.confirm = []
    self.assertIn("installation",
                  self.run_phase())
    self.secrets.pop()
    self.args.confirm = ["installation",
                         "key"]
    self.assertIn("MISSING",
                  self.run_phase())
    self.assertFalse(self.writes)

  def test_inaccessible(self):
    for reason in ("HTTP 403", "HTTP 404"):
      self.deny = reason
      self.assertIn(reason, self.run_phase())
    self.args.confirm = list(
      bootstrap.FIELDS.values())
    self.assertIn("OWNER CONFIRMED",
                  self.run_phase(0))
    self.deny = ""
    self.info["full_name"] = "other/app"
    self.run_phase()
    self.assertFalse(self.writes)

  def test_preview_and_apply(self):
    self.info.update(allow_auto_merge=False,
                     has_pages=False)
    plan = [
      ("PATCH", "", dict(
        allow_auto_merge=True)),
      ("POST", "/pages", dict(
        build_type="workflow"))]
    with patch.object(sys, "stdout",
                      io.StringIO()):
      key = bootstrap.preview(REPO, "", plan)
    self.assertIn(key, self.run_phase())
    self.assertFalse(self.writes)
    self.args.approve = key
    self.run_phase(0)
    self.args.approve = key
    self.run_phase(0)
    self.assertEqual(self.writes, plan)

  def test_changed_plan(self):
    self.mode = "legacy"
    text = self.run_phase()
    self.assertIn('"PUT"', text)
    self.args.approve = text.split(
      "--approve ")[1].split()[0]
    self.info["allow_auto_merge"] = False
    with self.assertRaises(SystemExit):
      self.run_phase()
    self.assertFalse(self.writes)

  def test_ci_and_rules(self):
    self.args.pr = 1
    self.args.confirm = []
    self.checks = False
    self.assertNotIn("--approve",
                     self.run_phase())
    self.checks = True
    self.rules.append(dict(type="creation"))
    text = self.run_phase()
    self.args.approve = text.split(
      "--approve ")[1].split()[0]
    self.run_phase(0)
    self.run_phase(0)
    self.assertEqual(self.rules[0],
                     dict(type="creation"))
    self.assertEqual(self.writes, [
      ("POST", "/rulesets",
       bootstrap.new_rules())])
    for auth in ("skipped", "failure", ""):
      self.auth = auth
      self.assertIn("UNVERIFIED",
                    self.run_phase())

  def test_conflict(self):
    self.args.pr = 1
    self.rules = [dict(
      type="pull_request", parameters=dict(
        required_approving_review_count=2))]
    self.assertNotIn("--approve",
                     self.run_phase())
    self.assertFalse(self.writes)

  def test_publication(self):
    run = dict(head_sha=PROOF["merged"],
               id=3,
               conclusion="success")
    merge = dict(merged=True,
                 head=dict(sha=self.head,
                           repo=self.info),
                 base=dict(ref="main"),
                 merge_commit_sha="b" * 40)
    page = dict(content="YWJj")
    responses = [
      merge, [dict(status="added",
                   filename=(
                     bootstrap.progress.FILE))],
      dict(workflow_runs=[run]),
      page, page, self.info,
      dict(build_type="workflow"),
      bootstrap.new_rules()["rules"],
      self.api(REPO, "/actions/runs?")[0],
      self.api(REPO, "/actions/runs/1/x")[0],
      self.api(REPO, "/actions/runs/2/x")[0],
      self.api(REPO, "/statuses?")[0]]
    for content, auth in [
        (b"abc", "success"),
        (b"different", "success"),
        (b"abc", "skipped"),
        (b"abc", "failure")]:
      self.auth = auth
      responses[-2] = self.api(
        REPO, "/actions/runs/2/x")[0]
      with (
        patch.object(setup, "api",
          side_effect=[(r, "") for r
                       in responses]),
        patch.object(setup.subprocess,
                     "run") as curl,
        patch.object(sys, "stdout",
                     io.StringIO())
      ):
        curl.return_value.returncode = 0
        curl.return_value.stdout = content
        status = bootstrap.published(REPO, 1)
        if (content == b"abc" and
            auth == "success"):
          self.assertEqual(status, PROOF)
        else:
          self.assertIsNone(status)

  def run_info(self, workflow, number):
    return dict(
      id=number, run_number=number,
      path=f".github/workflows/{workflow}.yml",
      head_sha=self.head,
      head_repository=dict(full_name=REPO),
      event="pull_request",
      status="completed",
      conclusion="success")

  def test_duplicate_runs(self):
    self.args.pr = 1
    self.rules = bootstrap.new_rules()[
      "rules"]
    self.runs.extend([
      self.run_info("ios-build", 3),
      self.run_info("repository-setup", 4),
      self.run_info("irrelevant", 5),
      dict(self.run_info("ios-build", 7),
           head_sha="b" * 40)])
    self.runs.reverse()
    self.run_phase(0)
    self.assertEqual(self.fetches, [3, 4])

  def test_no_stale_success(self):
    self.args.pr = 1
    self.rules = bootstrap.new_rules()[
      "rules"]
    for workflow, number in [
        ("ios-build", 3),
        ("repository-setup", 4)]:
      latest = self.run_info(
        workflow, number)
      self.runs.append(latest)
      for status, outcome in [
          ("queued", None),
          ("in_progress", None),
          ("completed", "failure")]:
        latest.update(status=status,
                      conclusion=outcome)
        self.assertIn("UNVERIFIED",
                      self.run_phase())
      self.runs.pop()

  def test_device_handoff(self):
    cmd = ["bootstrap", REPO, "--pr", "1",
           "--published"]
    cases = [
      ([], 2, "Offer TestFlight"),
      (["--defer-testflight"], 0,
       "deferred"),
      (["--installed-build", "9"], 0,
       "Build: 9")]
    for flags, code, message in cases:
      state = bootstrap.progress
      start = dict(state.INITIAL)
      if "--installed-build" in flags:
        start.update(repository="verified",
                     evidence=PROOF,
                     internal_build=9,
                     build=9, completed=list(
                       state.STEPS[:-1]))
      out = io.StringIO()
      with (
        patch.dict(os.environ, {},
                   clear=True),
        patch.object(sys, "argv",
                     cmd + flags),
        patch.object(sys, "stdout", out),
        patch.object(state, "load",
                     return_value=start),
        patch.object(state, "save",
                     side_effect=state.summary),
        patch.object(
          bootstrap, "published",
          return_value=PROOF) as pages
      ):
        self.assertEqual(
          bootstrap.main(), code)
        self.assertIn(message,
                      out.getvalue())
        pages.return_value = None
        self.assertEqual(bootstrap.main(), 1)

  def test_manual_pages(self):
    run = dict(head_sha="c" * 40, id=3,
               conclusion="success")
    urls = ["https://example.org/",
            "https://example.org/privacy"]
    for status in [
        "ahead", "diverged", None]:
      with (
        patch.object(setup, "api",
          side_effect=[
            (dict(workflow_runs=[run]), ""),
            (dict(status=status), "")]),
        patch.object(sys, "stdout",
                     io.StringIO())
      ):
        data = bootstrap.deployment(
          REPO, "b" * 40, ["3", *urls])
        if status == "ahead":
          self.assertEqual(data["manual"],
                           urls)
        else:
          self.assertIsNone(data)
