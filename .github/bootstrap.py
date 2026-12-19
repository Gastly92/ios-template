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
import setup_state as progress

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


def latest_job(repo, head, runs, file, name):
  # Match the workflow before its job. A
  # queued run may have no jobs yet. An
  # older success must never stand in.
  path = f".github/workflows/{file}.yml"
  matches = [
    r for r in runs
    if r.get("head_sha") == head
    and r.get("path") == path
    and r.get("event") in (
      "pull_request", "workflow_dispatch")
    and (r.get("head_repository") or {})
    .get("full_name", "").lower()
    == repo.lower()]
  run = max(matches, default={},
            key=lambda r: r["run_number"])
  link = run.get("html_url",
                 f"https://github.com/{repo}/actions")
  if (run.get("status") != "completed"
      or run.get("conclusion") != "success"):
    return {}, link
  # Actions jobs are scoped to this run.
  # Latest excludes old attempts.
  data, _ = audit.api(
    repo, f"/actions/runs/{run['id']}/jobs"
    "?filter=latest&per_page=100")
  jobs = [
    j for j in data.get("jobs", [])
    if j.get("name") == name
    and j.get("head_sha") == head
    and j.get("run_id") == run["id"]]
  if len(jobs) != 1:
    return {}, link
  job = jobs[0]
  if job.get("conclusion") != "success":
    return {}, link
  return job, link


def evidence(repo, head, report,
             receipt=None):
  prefix = f"/commits/{head}"
  url = f"https://github.com/{repo}/commit/{head}/checks"
  data, why = audit.api(
    repo, "/actions/runs?per_page=100"
    + f"&head_sha={head}")
  runs = data.get("workflow_runs", [])
  if data.get("total_count") != len(runs):
    runs = []
    why = why or "incomplete run list"
  for run in runs:
    if "action_required" in (
        run.get("status"),
        run.get("conclusion")):
      actor = run.get("actor") or {}
      print("Held run", head,
            actor.get("login", "unknown"),
            run.get("name"),
            run.get("html_url", url))
      print("Owner: check before approval.")
  gate, link = latest_job(
    repo, head, runs, "ios-build", "CI Gate")
  ready = bool(gate)
  report("CI Gate", ready or None, link, why)
  job, link = latest_job(
    repo, head, runs, "repository-setup",
    "Verify repository setup")
  verified = any(
    step.get("name") ==
    "Authenticate snapshot app"
    and step.get("conclusion") == "success"
    for step in job.get("steps", []))
  if verified and receipt is not None:
    receipt["audit"] = job["run_id"]
  report("Setup + App token",
         verified or None, link, why)
  data, why = audit.api(
    repo, prefix + "/statuses?per_page=100")
  snap = next((
    s for s in data
    if s.get("context") == "Snapshots"), {})
  ok = (snap.get("state") == "success"
        and (snap.get("creator") or {}).get(
          "login") == "github-actions[bot]")
  report("Snapshots", ok or None, url, why)
  return ready and ok


def merge_status(repo, pr, data, report):
  link = f"https://github.com/{repo}/pull/{pr}"
  state = data.get("mergeable_state")
  clear = (state == "clean"
           and data.get("mergeable") is True
           and not data.get("draft")
           and data.get("state") == "open")
  note = str(state or "unknown")
  if not clear:
    note += ". Inspect the merge box."
  report("Merge readiness", clear or None,
         link, note)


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
  rules, ok = audit.audit(
    repo, report, pr, head)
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
  merge_status(repo, pr, latest, report)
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
    if note.startswith("Owner confirmed"):
      state = "OWNER CONFIRMED"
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


def introduced_state(repo, pr):
  for page in range(1, 31):
    files, why = audit.api(
      repo, f"/pulls/{pr}/files?"
      f"per_page=100&page={page}")
    if why:
      return False
    if any(f.get("filename") == progress.FILE
           and f.get("status") == "added"
           for f in files):
      return True
    if len(files) < 100:
      break
  return False


def deployment(repo, sha, manual):
  path = "/actions/workflows/pages.yml"
  print(f"https://github.com/{repo}{path}")
  query = path + "/runs?branch=main"
  if not manual:
    query += f"&head_sha={sha}"
  runs, why = audit.api(repo, query)
  latest = next(iter(
    runs.get("workflow_runs", [])), {})
  print(latest.get("html_url", why))
  ref = latest.get("head_sha")
  if not (ref and latest.get("id")
          and latest.get("conclusion")
          == "success"):
    return None
  if manual:
    if str(latest["id"]) != manual[0]:
      return None
    if ref != sha:
      result, _ = audit.api(
        repo, f"/compare/{sha}...{ref}")
      if result.get("status") != "ahead":
        return None
  elif ref != sha or not live(repo, sha):
    return None
  return dict(pages=latest["id"],
              deployed=ref,
              manual=manual[1:] if manual
              else None)


def live(repo, sha):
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
      return False
    result = subprocess.run(
      ["curl", "-qfsS", "--max-time", "20",
       url], capture_output=True)
    if (result.returncode or result.stdout
        != base64.b64decode(expected)):
      print("Check page or custom domain")
      return False
  return True


def published(repo, pr, manual=None):
  data, why = audit.api(repo, f"/pulls/{pr}")
  sha = data.get("merge_commit_sha")
  source = data.get("head", {})
  head = source.get("sha")
  if not (data.get("merged") and sha and head
          and data["base"]["ref"] == "main"
          and (source.get("repo") or {})
          .get("full_name", "").lower()
          == repo.lower()
          and introduced_state(repo, pr)):
    print("Setup merge unverified", why)
    return None
  receipt = deployment(repo, sha, manual)
  if not receipt:
    print("Pages publish unverified")
    return None
  receipt.update(pr=pr, head=head,
                 merged=sha)
  outstanding = []

  def report(label, ok, url, note=""):
    if ok is not True:
      outstanding.append(label)
      print("Outstanding", label, url, note)

  audit.audit(repo, report, pr, head,
              receipt)
  evidence(repo, head, report, receipt)
  return None if outstanding else receipt


def handoff(args, receipt):
  progress.record("repository",
                  receipt=receipt)
  if args.defer_testflight:
    progress.record("defer")
    return 0
  if args.installed_build:
    progress.record("installation",
                    args.installed_build)
    return 0
  state = progress.load()
  if state["testflight"] != "pending":
    return 0
  print("Offer TestFlight guidance now:"
        " bundle ID, App Store Connect app,"
        " API credentials, GitHub secrets,"
        " first upload, internal testing and"
        " iPhone installation.")
  print("Wait for authorization or explicit"
        " deferral before proposing work."
        " See docs/NEW-APP.md, steps 4–8.")
  return 2


def publication_job():
  # A main-branch dispatch strictly for
  # verification. No checkout edits.
  env = os.environ
  if (env.get("GITHUB_EVENT_NAME")
      != "workflow_dispatch"
      or env.get("GITHUB_REF")
      != "refs/heads/main"):
    raise SystemExit("Dispatch on main")
  repo = env["GITHUB_REPOSITORY"]
  pr = int(env["SETUP_PR"])
  pages = env.get("PAGES", "").split()
  if pr < 1 or len(pages) not in (0, 3):
    raise SystemExit("Invalid inputs")
  receipt = published(
    repo, pr, pages or None)
  if not receipt:
    raise SystemExit("Pages or audit failed")
  state = dict(progress.INITIAL,
               repository="verified",
               evidence=receipt)
  progress.validate(state)
  print("Verified", repo, env["GITHUB_SHA"],
        env["GITHUB_RUN_ID"])
  text = json.dumps(state, indent=2)
  print("Verified setup state", text)
  with open(env["GITHUB_STEP_SUMMARY"],
            "a") as out:
    print("### Verified setup state",
          f"\n```json\n{text}\n```",
          file=out)
  return 0


def main():
  if os.getenv("GITHUB_ACTIONS"):
    if sys.argv[1:] == [
        "--verify-publication"]:
      return publication_job()
    raise SystemExit("Local use only")
  parser = argparse.ArgumentParser(
    allow_abbrev=False)
  parser.add_argument("repo")
  parser.add_argument("--pr", type=int)
  parser.add_argument("--approve")
  parser.add_argument(
    "--confirmed-pages", nargs=3,
    metavar=("RUN", "SUPPORT", "PRIVACY"))
  device = (
    parser.add_mutually_exclusive_group())
  device.add_argument(
    "--defer-testflight",
    action="store_true")
  device.add_argument(
    "--installed-build", type=int)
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
  if args.installed_build is not None:
    if args.installed_build < 1:
      parser.error("Expected build number")
  if (args.defer_testflight or
      args.installed_build or
      args.confirmed_pages):
    if not args.published:
      parser.error("Verify Pages first")
  if args.published:
    if not args.pr or args.approve:
      parser.error("Use --pr N --published")
    receipt = published(
      args.repo, args.pr,
      args.confirmed_pages)
    if not receipt:
      print("Repository: unverified.")
      print("Device testing: not assessed.")
      return 1
    try:
      return handoff(args, receipt)
    except (ValueError, OSError) as error:
      print("Cannot record progress", error)
      return 1
  return checkpoint(args)


if __name__ == "__main__":
  sys.exit(main())
