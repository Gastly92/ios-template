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
sys.path.pop(0)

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

  def test_only_explicit_flags(self):
    flag = "--enable-merge-settings"
    self.info["allow_auto_merge"] = False
    with self.assertRaises(SystemExit):
      self.check(flag, REPO)
    with self.assertRaises(SystemExit):
      self.check(flag, "x/y", env={})
    self.assertFalse(self.writes)
    # Local runs cannot attest app access.
    self.check(flag, REPO, env={})
    self.check(flag, REPO, env={})
    self.assertEqual(self.writes, [
      {"allow_auto_merge": True}])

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
