"""App onboarding progress and CI policy."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys

FILE = ".github/setup-state.json"
STEPS = [
  "bundle-id", "connect-app", "api-key",
  "github-secrets", "upload", "internal",
  "installation",
]
INITIAL = dict(
  repository="pending",
  testflight="pending",
  completed=[], build=None)


def require(ok, message):
  if not ok:
    raise ValueError(message)


def validate(state):
  require(isinstance(state, dict)
          and state.keys() == INITIAL.keys(),
          "Invalid setup fields")
  if state == INITIAL:
    return
  require(state["repository"] == "verified",
          "Verify repository first")
  done = state["completed"]
  require(isinstance(done, list)
          and done == STEPS[:len(done)],
          "Unexpected milestone order")
  build = state["build"]
  if "upload" in done:
    require(type(build) is int and build > 0,
            "Record uploaded build number")
  else:
    require(build is None, "No upload yet")
  choices = (["installed"] if done == STEPS
             else ["pending", "deferred"])
  require(state["testflight"] in choices,
          "Invalid TestFlight status")


def transition(old, new):
  validate(old)
  validate(new)
  n = len(old["completed"])
  require(new["completed"][:n]
          == old["completed"],
          "Lost setup milestones")
  if old["repository"] == "verified":
    require(new["repository"] == "verified",
            "Lost repository verification")
  if old["build"] is not None:
    require(new["build"] >= old["build"],
            "Build number regressed")
    if old["testflight"] == "installed":
      require(old == new,
              "Install already recorded")


def summary(state):
  validate(state)
  print("Repository:", state["repository"])
  status = state["testflight"]
  print("Device testing:", status)
  if state["build"]:
    print("Build:", state["build"])
  if status == "installed":
    return
  if status == "deferred":
    print("Deferred. Testing unavailable.")
  if state == INITIAL:
    print("Verify setup and Pages first.")
  else:
    print("Next TestFlight step:",
          STEPS[len(state["completed"])])
  if status == "pending":
    print("Pause features. See step 3 in"
          " docs/NEW-APP.md.")


def load():
  path = Path(FILE)
  require(not path.is_symlink(),
          "Expected regular setup file")
  state = json.loads(path.read_text())
  validate(state)
  return state


def save(state):
  validate(state)
  path = Path(FILE)
  require(not path.is_symlink(),
          "Expected regular setup file")
  path.write_text(
    json.dumps(state, indent=2) + "\n")
  summary(state)
  print("Save progress in a state-only PR.")


def record(step, build=None):
  state = load()
  done = state["completed"]
  if step == "repository":
    if state != INITIAL:
      summary(state)
      return
    state["repository"] = "verified"
  elif step == "defer":
    state["testflight"] = "deferred"
  elif step == "upload" and "upload" in done:
    require(done != STEPS and build
            and build > state["build"],
            "Expected newer upload")
    state["build"] = build
    state["testflight"] = "pending"
  else:
    require(done != STEPS and
            STEPS[len(done)] == step,
            "Check the next milestone")
    if step == "upload":
      state["build"] = build
    if step == "installation":
      require(build == state["build"],
              "Confirm the uploaded build")
      state["testflight"] = "installed"
    else:
      state["testflight"] = "pending"
    done.append(step)
  save(state)


def git(*args):
  return subprocess.check_output(
    ["git", *args]).decode(
      "utf-8", errors="surrogateescape")


def setup_fix(path):
  return (path.endswith(".md")
          or path.startswith("site/")
          or path in {
            "project.yml",
            ".github/bootstrap.py",
            ".github/repository.py",
            ".github/workflows/pages.yml",
            ".github/workflows/testflight.yml",
            ".github/workflows/repository-setup.yml",
          })


def gate(base, bot):
  # HEAD is the tested merge or dispatch.
  def read(ref):
    entry = git("ls-tree", ref, "--", FILE)
    require(entry.startswith("100644 blob "),
            "Missing or invalid setup file")
    state = json.loads(git(
      "show", f"{ref}:{FILE}"))
    validate(state)
    return state

  if not git("log", "-1", "--format=%H",
             base, "--", FILE):
    require(read("HEAD") == INITIAL,
            "Bootstrap must start pending")
    return
  old = read(base)
  summary(old)
  paths = set(git(
    "diff", "--name-only", "--no-renames",
    "-z", base + "...HEAD").split("\0"))
  paths.discard("")
  if FILE in paths:
    source = os.getenv("SOURCE")
    if source:
      require(source == os.getenv(
        "GITHUB_REPOSITORY"),
        "Record progress in the app repo")
    require(paths == {FILE} and not bot,
            "Use a separate setup-state PR")
    transition(old, read("HEAD"))
    return
  if bot or all(map(setup_fix, paths)):
    return
  require(old["repository"] == "verified"
          and old["testflight"] in (
            "installed", "deferred"),
          "Finish the TestFlight handoff"
          " on main before feature work.")


def main():
  parser = argparse.ArgumentParser()
  parser.add_argument("command", choices=[
    "init", "status", "gate", *STEPS[:-1]])
  parser.add_argument("--build", type=int)
  args = parser.parse_args()
  cmd = args.command
  if cmd == "gate":
    gate(os.environ["BASE"],
         os.getenv("AUTHOR")
         == "dependabot[bot]")
  elif cmd == "status":
    summary(load())
  elif cmd == "init":
    require(not Path(FILE).exists()
            and not Path(FILE).is_symlink(),
            "Setup state already exists")
    Path(FILE).write_text(
      json.dumps(INITIAL, indent=2) + "\n")
  else:
    record(cmd, args.build)


if __name__ == "__main__":
  try:
    main()
  except (ValueError, OSError) as error:
    sys.exit(str(error))
