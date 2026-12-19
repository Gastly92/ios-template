"""Audit setup. See docs/NEW-APP.md."""
import argparse
import json
import os
import re
import subprocess
import sys

ACTIONS = 15368
FLAGS = {
  "delete_branch_on_merge": "Delete head",
  "allow_auto_merge": "Allow auto-merge",
}
APPS = "https://github.com/settings/installations"


def api(repo, path="", body=None,
        method="GET"):
  cmd = [
    "gh", "api", "--hostname", "github.com",
    f"repos/{repo}{path}",
  ]
  if body is not None:
    if os.getenv("GITHUB_ACTIONS"):
      raise SystemExit("No writes in CI")
    cmd += ["-X", method, "--input", "-"]
  try:
    result = subprocess.run(
      cmd, text=True, capture_output=True,
      timeout=30, input=json.dumps(body)
      if body is not None else None)
    if result.returncode:
      code = re.search(
        r"HTTP (\d+)", result.stderr)
      # Including ambiguous private 404s.
      return {}, (code[0] if code
                  else "gh failed")
    if body is not None:
      return {}, ""
    data = json.loads(result.stdout)
    array = (path.startswith("/rules/")
             or "/files?" in path
             or "/statuses?" in path)
    kind = list if array else dict
    if isinstance(data, kind):
      return data, ""
  except (ValueError, OSError,
          subprocess.TimeoutExpired):
    pass
  return {}, "API unavailable"


def protection(rules):
  # Effective rules for main, including
  # inherited rules. No inactive drafts.
  types = {r["type"] for r in rules}
  if None in types:
    return None, "rule type hidden"
  missing = {
    "deletion", "non_fast_forward",
    "pull_request",
  } - types
  checks = set()
  for rule in rules:
    params = rule.get("parameters", {})
    if rule["type"] == "pull_request":
      count = params.get(
        "required_approving_review_count")
      if count is None:
        return None, "approvals hidden"
      if count != 0:
        missing.add("zero approvals")
    if rule["type"] != (
        "required_status_checks"):
      continue
    for check in params[
        "required_status_checks"]:
      if check.get(
          "integration_id") == ACTIONS:
        checks.add(check["context"])
  needed = {"CI Gate", "Snapshots"}
  missing |= needed - checks
  return not missing, ", ".join(
    sorted(missing))


def snapshot(repo, env, report):
  secrets = (
    f"https://github.com/{repo}/settings/secrets/actions")
  for key in ["ID", "KEY"]:
    value = env.get("HAS_" + key)
    present = {
      "true": True, "false": False,
    }.get(value)
    report("SNAPSHOT_APP_" + key,
           present, secrets)
  auth = env.get("AUTH")
  passed = auth == "success"
  note = {
    "success": "", "failure": "failed",
    "skipped": "skipped",
  }.get(auth, "run CI")
  report("App authentication",
         True if passed else None,
         secrets, note)
  owner = repo.split("/")[0].lower()
  slug = env.get("SLUG")
  expected = (owner != "gastly92" or
              slug == "gastly92-snapshots")
  access = None
  hint = "verify installation and app"
  if passed and env.get(
      "INSTALLATION") and slug:
    access = expected
    hint = "" if expected else "wrong app"
  report("Snapshot installation access",
         access, APPS, hint)


def settings(repo, report):
  base = f"https://github.com/{repo}/settings"
  info, error = api(repo)
  name = info.get("full_name")
  match = (name.lower() == repo.lower()
           if name else None)
  report("Repository", match, base, error)
  for key, label in FLAGS.items():
    report(label, info.get(key), base, error)
  pages = base + "/pages"
  mode = None
  if info.get("has_pages") is False:
    report("Pages via Actions", False, pages)
  else:
    site, why = api(repo, "/pages")
    mode = site.get("build_type")
    report("Pages via Actions",
           mode == "workflow" if mode
           else None, pages, why)
  branch = info.get("default_branch")
  report("Default branch main",
         branch == "main" if branch
         else None, base, error)
  return info, mode


def extra_rules(rules):
  # Additional policy can still block a PR
  # that satisfies the template baseline.
  for rule in rules:
    kind = rule["type"]
    params = rule.get("parameters", {})
    if kind == "required_status_checks":
      for check in params.get(
          "required_status_checks", []):
        if check["context"] not in (
            "CI Gate", "Snapshots"):
          yield check["context"]
      if params.get(
          "strict_required_status_checks_policy"):
        yield "up-to-date branch"
    elif kind == "pull_request":
      for key, value in params.items():
        if value is True or (
            value and key.startswith(
              "required_")):
          yield key
    elif kind not in (
        "deletion", "non_fast_forward"):
      yield kind
      if kind == "code_scanning":
        for tool in params.get(
            "code_scanning_tools", []):
          yield tool.get("tool", "scanner")


def audit(repo, report):
  settings(repo, report)
  link = (
    f"https://github.com/{repo}/settings/rules")
  rules, why = api(
    repo,
    "/rules/branches/main?per_page=100")
  if why or len(rules) >= 100:
    ok, note = None, why or "rule limit"
  else:
    try:
      ok, note = protection(rules)
      extra = sorted(set(extra_rules(rules)))
      if extra:
        print("Additional requirements:",
              ", ".join(extra), link)
    except (KeyError, TypeError,
            AttributeError):
      ok, note = None, "invalid rules"
  report("main rules", ok, link, note)
  return rules, ok


def main():
  parser = argparse.ArgumentParser()
  parser.add_argument("repo")
  args = parser.parse_args()
  repo = args.repo
  if not re.fullmatch(
      r"[\w-]+/[\w.-]+", repo, re.ASCII
  ) or repo.split("/")[1] in (".", ".."):
    parser.error("Expected OWNER/REPO")
  lines = ["## Repository setup"]
  pending = []

  def report(label, ok, url, note=""):
    state = "UNVERIFIED"
    if ok is True:
      state = "OK"
    else:
      pending.append(label)
      if ok is False:
        state = "MISSING or incorrect"
    lines.append(
      f"- **{state}** [{label}]({url}) "
      + note)

  env = os.environ
  live = (env.get("GITHUB_ACTIONS")
          == "true" and
          env.get("GITHUB_REPOSITORY")
          == repo)
  snapshot(repo, env if live else {}, report)
  audit(repo, report)
  if pending:
    lines.append("\n**Setup incomplete.**")
  body = "\n".join(lines)
  print(body)
  if live and env.get("GITHUB_STEP_SUMMARY"):
    with open(env["GITHUB_STEP_SUMMARY"],
              "a") as summary:
      print(body, file=summary)
  return int(bool(pending))


if __name__ == "__main__":
  sys.exit(main())
