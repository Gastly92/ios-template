"""Local repository setup checkpoints."""
import argparse
import base64
import subprocess
import hashlib
import json
import os
import re
import sys

import repository as audit

FIELDS = {
  "Repository": "repo",
  "Default branch main": "main",
  "Delete head": "delete",
  "Allow auto-merge": "merge",
  "Pages via Actions": "pages",
  "Installation": "installation",
  "SNAPSHOT_APP_ID": "id",
  "SNAPSHOT_APP_KEY": "key",
}


def preflight(repo, report):
  info, mode = audit.settings(repo, report)
  report("Installation", None, audit.APPS)
  url = (
    f"https://github.com/{repo}/settings/secrets/actions")
  data, why = audit.api(
    repo, "/actions/secrets?per_page=100")
  entries = data.get("secrets", [])
  names = {s.get("name") for s in entries}
  complete = (data.get("total_count")
              == len(entries)
              and None not in names)
  for key in ("ID", "KEY"):
    name = "SNAPSHOT_APP_" + key
    ok = name in names
    report(name, ok if ok or complete
           else None, url, why)
  print("NOT READY YET: token, CI Gate,"
        " Snapshots and main rules")
  changes = []
  flags = {k: True for k in audit.FLAGS
           if info.get(k) is False}
  if flags:
    changes.append(("PATCH", "", flags))
  method = None
  if info.get("has_pages") is False:
    method = "POST"
  elif mode == "legacy":
    method = "PUT"
  if method:
    print("Pages may publish site content.")
    changes.append((method, "/pages", {
      "build_type": "workflow"}))
  return changes


def new_rules():
  params = dict(
    required_approving_review_count=0,
    dismiss_stale_reviews_on_push=False,
    require_code_owner_review=False,
    require_last_push_approval=False,
    required_review_thread_resolution=False)
  checks = [
    dict(context=name, integration_id=15368)
    for name in ("CI Gate", "Snapshots")]
  status = {
    "strict_required_status_checks_policy":
      False,
    "required_status_checks": checks,
  }
  return dict(
    name="main", enforcement="active",
    target="branch", bypass_actors=[],
    conditions=dict(ref_name=dict(
      include=["~DEFAULT_BRANCH"],
      exclude=[])),
    rules=[
      dict(type="deletion"),
      dict(type="non_fast_forward"),
      dict(type="pull_request",
           parameters=params),
      dict(type="required_status_checks",
           parameters=status)])


def conflict(rules):
  for rule in rules:
    params = rule.get("parameters", {})
    if params.get(
        "required_approving_review_count"):
      return True
    for check in params.get(
        "required_status_checks", []):
      if (check["context"] in
          ("CI Gate", "Snapshots")
          and check.get("integration_id")
          != audit.ACTIONS):
        return True
  return False


def evidence(repo, head, report):
  prefix = f"/commits/{head}"
  url = f"https://github.com/{repo}/commit/{head}/checks"
  data, why = audit.api(
    repo,
    prefix + "/check-runs?per_page=100")
  checks = data.get("check_runs", [])

  def passed(name):
    matches = [
      c for c in checks
      if c.get("name") == name
      and (c.get("app") or {}).get("id")
      == audit.ACTIONS
      and c.get("head_sha") == head]
    if len(matches) == 1:
      return matches[0]
    return {}

  gate = passed("CI Gate")
  ready = gate.get("conclusion") == "success"
  report("CI Gate", ready or None, url, why)
  data, why = audit.api(
    repo, prefix + "/statuses?per_page=100")
  snap = next((
    s for s in data
    if s.get("context") == "Snapshots"), {})
  ok = (snap.get("state") == "success"
        and (snap.get("creator") or {}).get(
          "login") == "github-actions[bot]")
  report("Snapshots", ok or None, url, why)
  job = passed("Verify repository setup")
  link = job.get("details_url", url)
  verified = False
  if job.get("conclusion") == "success":
    match = re.search(
      r"/actions/runs/(\d+)/job/(\d+)",
      link)
    if match:
      path = "/actions/jobs/" + match[2]
      run, _ = audit.api(repo, path)
      verified = (
        run.get("head_sha") == head and
        any(step.get("name") ==
            "Authenticate snapshot app"
            and step.get("conclusion")
            == "success"
            for step in run.get(
              "steps", [])))
  report("Setup + App token",
         verified or None, link)
  return ready and ok


def after_ci(repo, pr, report):
  data, why = audit.api(repo, f"/pulls/{pr}")
  source = data.get("head", {})
  head = source.get("sha", "")
  if (data.get("state") != "open"
      or data.get("base", {}).get("ref")
      != "main"
      or (source.get("repo") or {}).get(
        "full_name", "").lower()
      != repo.lower()
      or not re.fullmatch("[a-f0-9]{40}",
                          head)):
    raise SystemExit(
      "Need same-repo PR to main " + why)
  print("Setup PR head", head)
  ready = evidence(repo, head, report)
  rules, ok = audit.audit(repo, report)
  changes = []
  if ok is False and ready:
    if conflict(rules):
      print("Rule conflict. Check Safari.")
    else:
      changes = [
        ("POST", "/rulesets", new_rules())]
  latest, _ = audit.api(repo, f"/pulls/{pr}")
  current = latest.get("head", {})
  if current.get("sha") != head:
    raise SystemExit("Recheck PR head")
  return head, changes


def preview(repo, head, changes):
  text = json.dumps(
    [repo, head, changes], indent=2,
    sort_keys=True)
  print("Proposed changes", text)
  return hashlib.sha256(
    text.encode()).hexdigest()[:16]


def checkpoint(args):
  repo = args.repo
  pending = []
  unsafe = []

  def report(label, ok, url, note=""):
    key = FIELDS.get(label)
    if label in ("Repository",
                 "Default branch main"):
      if ok is not True:
        unsafe.append(label)
    state = "OK"
    if ok is None and key in args.confirm:
      state = "OWNER CONFIRMED"
    elif ok is not True:
      pending.append(label)
      state = "MISSING or incorrect"
      if ok is None:
        state = "UNVERIFIED"
        if key and not args.pr:
          note += " --confirm " + key
    print(state, label, url, note)

  if args.pr:
    head, changes = after_ci(
      repo, args.pr, report)
  else:
    head = ""
    changes = preflight(repo, report)
  if changes and not unsafe:
    token = preview(repo, head, changes)
    if args.approve:
      if args.approve != token:
        raise SystemExit("Preview changed")
      for method, path, body in changes:
        _, error = audit.api(
          repo, path, body, method)
        if error:
          print("Write blocked", path, error)
          break
      args.approve = None
      return checkpoint(args)
    print("Only after explicit approval:",
          "--approve", token)
  if pending:
    print("STOP. Setup incomplete.")
  else:
    print("PR checks verified" if args.pr
          else "Preflight passed")
  return int(bool(pending))


def published(repo, pr):
  data, why = audit.api(repo, f"/pulls/{pr}")
  sha = data.get("merge_commit_sha")
  if not (data.get("merged") and sha
          and data["base"]["ref"] == "main"):
    print("Merge unverified", why)
    return 1
  path = "/actions/workflows/pages.yml"
  print(f"https://github.com/{repo}{path}")
  runs, why = audit.api(
    repo, path + "/runs?branch=main"
    + f"&head_sha={sha}")
  latest = next(iter(
    runs.get("workflow_runs", [])), {})
  print(latest.get("html_url", why))
  if (latest.get("head_sha") != sha or
      latest.get("conclusion") != "success"):
    print("Pages publish unverified")
    return 1
  owner, name = repo.split("/")
  site = (
    f"https://{owner.lower()}.github.io/{name}/")
  for page in ["index.html", "privacy.html"]:
    url = site + page
    print(url)
    source, why = audit.api(
      repo,
      f"/contents/site/{page}?ref={sha}")
    expected = source.get("content")
    if not expected:
      print("Cannot read published ref", why)
      return 1
    result = subprocess.run(
      ["curl", "-qfsS", "--max-time", "20",
       url], capture_output=True)
    if (result.returncode or result.stdout
        != base64.b64decode(expected)):
      print("Check page or custom domain")
      return 1
  return 0


def main():
  if os.getenv("GITHUB_ACTIONS"):
    raise SystemExit("Local use only")
  parser = argparse.ArgumentParser(
    allow_abbrev=False)
  parser.add_argument("repo")
  parser.add_argument("--pr", type=int)
  parser.add_argument("--approve")
  parser.add_argument(
    "--published", action="store_true")
  parser.add_argument(
    "--confirm", action="append", default=[],
    choices=list(FIELDS.values()))
  args = parser.parse_args()
  if not re.fullmatch(
      r"[\w-]+/[\w.-]+", args.repo, re.ASCII
  ) or args.repo.split("/")[1] in (
      ".", ".."):
    parser.error("Expected OWNER/REPO")
  if args.pr is not None and args.pr < 1:
    parser.error("Expected PR number")
  if args.pr and args.confirm:
    parser.error("Confirm only pre-push")
  if args.published:
    if not args.pr or args.approve:
      parser.error("Use --pr N --published")
    return published(args.repo, args.pr)
  return checkpoint(args)


if __name__ == "__main__":
  sys.exit(main())
