"""Run both setup paths offline."""
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

PROOF = dict(
  pr=1, audit=2, pages=3, head="a" * 40,
  merged="b" * 40, deployed="b" * 40,
  manual=None)

SCRIPT = ".github/scripts/setup-app.sh"
GUIDE = ".github/repository-setup.yml"


def run(root, *cmd, **kw):
  return subprocess.run(
    cmd, cwd=root, check=True,
    capture_output=True, text=True,
    **kw).stdout


def git(root, *args):
  return run(root, "git", *args).strip()


@unittest.skipUnless(
  Path(GUIDE).is_file(), "template only")
class SetupPaths(unittest.TestCase):
  def test_session_status(self):
    with tempfile.TemporaryDirectory() as d:
      app = Path(d)
      git(app, "init", "-q")
      scripts = app / ".github/scripts"
      scripts.mkdir(parents=True)
      dev = scripts / "setup-dev.sh"
      dev.write_text("echo installed\n")
      git(app, "add", ".")
      hook = ".github/setup-ci.sh"
      tool = ".github/setup_state.py"
      for name in (hook, tool):
        (app / name).write_bytes(
          Path(name).read_bytes())

      def session():
        return subprocess.run(
          ["bash", hook], cwd=app, text=True,
          stdout=subprocess.PIPE,
          stderr=subprocess.STDOUT,
          check=True).stdout

      self.assertEqual(session(),
                       "installed\n")
      run(app, "python3", tool, "init")
      self.assertTrue(session().startswith(
        "installed\nRepository: pending"))
      state = ".github/setup-state.json"
      (app / state).write_text(
        '{"repository":"pending"}')
      output = session()
      self.assertTrue(output.startswith(
        "installed\n"))
      self.assertIn("Warning:", output)
      self.assertIn(state, output)
      self.assertIn("unverified", output)
      dev.write_text("exit 1\n")
      with self.assertRaises(
          subprocess.CalledProcessError):
        session()

  def test_paths(self):
    with tempfile.TemporaryDirectory() as d:
      root = Path(d)
      for tool in ["gh", "convert"]:
        file = root / tool
        file.write_text(
          "#!/bin/sh\n" + (
            "exit 1" if tool == "gh"
            else "exit 0"))
        file.chmod(0o755)
      release = root / "releases"
      release.mkdir()
      (release / "latest").write_text(
        '{"tag_name":"v1.0.0"}')
      for mode in ["copy", "import"]:
        with self.subTest(mode=mode):
          self.exercise(root, mode)

  def test_release_lacks_package(self):
    """Template source newer than its
    latest release: setup stops before it
    changes anything."""
    with tempfile.TemporaryDirectory() as d:
      root = Path(d)
      gh = root / "gh"
      gh.write_text("#!/bin/sh\nexit 1")
      gh.chmod(0o755)
      release = root / "releases"
      release.mkdir()
      (release / "latest").write_text(
        '{"tag_name":"v1.0.0"}')
      app = root / "app"
      app.mkdir()
      git(app, "init", "-q")
      git(app, "config", "user.name", "test")
      git(app, "config", "user.email", "a@b")
      git(app, "remote", "add", "origin",
          "https://github.com/O/quest.git")
      tar = root / "files.tar"
      git(".", "archive", "-o", str(tar),
          "HEAD")
      run(app, "tar", "xf", str(tar))
      git(app, "add", ".")
      git(app, "commit", "-qm", "import")
      # The release: before the package.
      git(app, "checkout", "-q", "-b", "old")
      git(app, "rm", "-rq",
          ".github/packages")
      git(app, "commit", "-qm", "old")
      git(app, "tag", "v1.0.0")
      git(app, "checkout", "-q", "-")
      head = git(app, "rev-parse", "HEAD")
      env = dict(
        PATH=f"{root}:" + os.environ["PATH"],
        HOME=str(root),
        TEMPLATE_URL=app.as_uri(),
        TEMPLATE_API=root.as_uri())
      args = [SCRIPT, "Quest"]
      for field in [
          "repo", "main", "pages", "merge",
          "delete", "installation", "id",
          "key"]:
        args.extend(["--confirm", field])
      result = subprocess.run(
        args, cwd=app, env=env, text=True,
        capture_output=True)
      self.assertNotEqual(result.returncode,
                          0)
      self.assertIn("v1.0.0", result.stderr)
      self.assertIn(
        ".ci/.github/packages/Screens",
        result.stderr)
      self.assertEqual(
        git(app, "rev-parse", "HEAD"), head)
      self.assertEqual(
        git(app, "status", "--porcelain"),
        "")
      self.assertTrue(
        (app / "Sample").is_dir())

  def test_release_lacks_workflow(self):
    """A caller whose shared workflow the
    latest release lacks is left out."""
    flows = ".github/workflows/"
    with tempfile.TemporaryDirectory() as d:
      root = Path(d)
      for tool in ["gh", "convert"]:
        file = root / tool
        file.write_text(
          "#!/bin/sh\n" + (
            "exit 1" if tool == "gh"
            else "exit 0"))
        file.chmod(0o755)
      release = root / "releases"
      release.mkdir()
      (release / "latest").write_text(
        '{"tag_name":"v1.0.0"}')
      app = root / "app"
      app.mkdir()
      git(app, "init", "-q")
      git(app, "config", "user.name", "test")
      git(app, "config", "user.email", "a@b")
      git(app, "remote", "add", "origin",
          "https://github.com/O/quest.git")
      tar = root / "files.tar"
      git(".", "archive", "-o", str(tar),
          "HEAD")
      run(app, "tar", "xf", str(tar))
      git(app, "add", ".")
      git(app, "commit", "-qm", "import")
      # The release: before the workflow.
      git(app, "checkout", "-q", "-b", "old")
      git(app, "rm", "-q",
          flows + "app-screens.yml",
          flows + "translations.yml")
      git(app, "commit", "-qm", "old")
      git(app, "tag", "v1.0.0")
      git(app, "checkout", "-q", "-")
      env = dict(
        PATH=f"{root}:" + os.environ["PATH"],
        HOME=str(root),
        TEMPLATE_URL=app.as_uri(),
        TEMPLATE_API=root.as_uri())
      args = [SCRIPT, "Quest"]
      for field in [
          "repo", "main", "pages", "merge",
          "delete", "installation", "id",
          "key"]:
        args.extend(["--confirm", field])
      result = run(app, *args, env=env)
      self.assertIn(
        "translations.yml: v1.0.0 has no",
        result)
      self.assertFalse((
        app / flows / "translations.yml"
      ).exists())
      self.assertTrue((
        app / flows / "testflight.yml"
      ).is_file())

  def exercise(self, root, mode):
    app = root / mode
    app.mkdir()
    git(app, "init", "-q")
    git(app, "config", "user.name", "test")
    git(app, "config", "user.email", "a@b")
    git(app, "remote", "add", "origin",
        "https://github.com/O/quest.git")
    args = [SCRIPT, "Quest"]
    if mode == "import":
      for file in ["AGENTS.md", "PLAN.md"]:
        (app / file).write_text("Sample\n")
      git(app, "add", ".")
      git(app, "commit", "-qm", "notes")
      args.append("--import")

    # Only template files tracked in Git.
    tar = app.parent / "files.tar"
    git(".", "archive", "-o", str(tar),
        "HEAD")
    run(app, "tar", "xf", str(tar))
    git(app, "add", ".")
    git(app, "commit", "-qm", "import")
    git(app, "tag", "v1.0.0")
    sha = git(app, "rev-parse", "HEAD")
    env = dict(
      PATH=f"{root}:" + os.environ["PATH"],
      HOME=str(root),
      TEMPLATE_URL=app.as_uri(),
      TEMPLATE_API=root.as_uri())
    with self.assertRaises(
        subprocess.CalledProcessError):
      run(app, *args, env=env)
    self.assertTrue((app / SCRIPT).exists())
    for field in [
        "repo", "main", "pages", "merge",
        "delete", "installation", "id",
        "key"]:
      args.extend(["--confirm", field])
    result = run(app, *args, env=env)
    self.assertIn(sha, result)
    self.assertIn("offer TestFlight", result)
    self.assertIn("Device testing", result)
    for file in ["AGENTS.md", "README.md",
                 "docs/NEW-APP.md"]:
      guide = (app / file).read_text()
      self.assertIn("TestFlight", guide)
      self.assertIn("defer", guide)
    self.assertIn(sha, (
      app / "README.md").read_text())
    workflow = (app / ".github/workflows"
                / "repository-setup.yml")
    self.assertTrue(workflow.is_file())
    self.assertTrue((app / "Quest").is_dir())
    if mode == "import":
      for file in ["AGENTS.md", "PLAN.md"]:
        self.assertIn("Sample\n", (
          app / file).read_text())

    self.check_phone(app)
    self.exercise_gate(app, mode)

  def check_phone(self, app):
    docs = app / "docs"
    guide = (docs / "NEW-APP.md").read_text()
    snap = (docs / "SNAPSHOT-APP.md")
    agents = (app / "AGENTS.md").read_text()
    self.assertIn("Safari", agents)
    self.assertIn("plain-text", agents)
    for text in [guide, snap.read_text()]:
      self.assertNotIn("OWNER/REPO", text)
      self.assertNotIn("<owner>/<repo>",
                       text)
      self.assertNotIn("needs no approval",
                       text)
      lines = text.splitlines()
      for i, line in enumerate(lines):
        if "https://" in line:
          self.assertTrue(line.strip()
                          .startswith("https://"))
          for offset in [-1, 1]:
            self.assertEqual(
              lines[i+offset].strip(), "```")
      self.assertIn(
        "https://github.com/O/quest/settings/secrets/actions/new",
        text)
    self.assertIn(
      "https://github.com/O/quest/actions/workflows/testflight.yml",
      guide)
    self.assertIn(
      "Enable automatic distribution", guide)
    self.assertIn("Upload to TestFlight",
                  guide)

  def check_scope(self, app):
    workflow = json.loads(run(
      app, "ruby", "-ryaml", "-rjson", "-e",
      """
      puts JSON.generate(YAML.safe_load(
        File.read(ARGV[0]), aliases: true))
      """,
      ".github/workflows/repository-setup.yml"))
    events = workflow.get("on",
                          workflow.get("true"))
    self.assertIsNone(events["pull_request"])
    jobs = workflow["jobs"]
    audit = jobs["audit"]
    self.assertEqual(audit["permissions"], {
      "contents": "read", "pages": "read",
      "pull-requests": "read"})
    env = audit["steps"][-1]["env"]
    self.assertIn("head.sha",
                  env["AUDIT_HEAD"])
    self.assertIn("inputs.audit_pr",
                  env["AUDIT_PR"])
    job = jobs["publication"]
    self.assertIn("refs/heads/main",
                  job["if"])
    self.assertEqual(
      set(job["permissions"].values()),
      {"read"})
    self.assertIn("--verify-publication",
                  job["steps"][-1]["run"])
    step = jobs["scope"]["steps"][-1]
    out = app.parent / (app.name + ".out")
    env = dict(PATH=os.environ["PATH"],
               GITHUB_OUTPUT=str(out))
    run(app, "bash", "-eo", "pipefail",
        "-c", step["run"], env=env)
    self.assertEqual(out.read_text().strip(),
                     "needed=true")



  def exercise_gate(self, app, mode):
    # Execute the generated workflow step
    # with the same shell options as CI.
    file = app / ".github/setup-state.json"
    code = ".github/setup_state.py"
    # Check the caller actually wires the
    # step into the required job.
    workflow = json.loads(run(
      app, "ruby", "-ryaml", "-rjson", "-e",
      """
      puts JSON.generate(YAML.safe_load(
        File.read(ARGV[0]), aliases: true))
      """,
      ".github/workflows/ios-build.yml"))
    events = workflow.get("on",
                          workflow.get("true"))
    self.assertIn("pull_request", events)
    job = workflow["jobs"]["gate"]
    self.assertEqual(job["name"], "CI Gate")
    self.assertIn("ios", job["needs"])
    steps = job["steps"]
    checkout = steps[0]["with"]
    self.assertEqual(
      checkout["fetch-depth"], 0)
    self.assertIn("scripts/gate.sh",
                  steps[-2]["run"])
    step = steps[-1]
    self.assertEqual(step["env"]["BASE"],
                     "origin/main")
    self.assertEqual(" ".join(
      step["if"].split()),
      "github.event_name == 'pull_request' "
      "|| github.event_name == "
      "'workflow_dispatch'")
    self.assertNotIn(
      "continue-on-error", step)
    script = step["run"]
    self.assertIn("git show", script)

    def commit():
      git(app, "add", "-A")
      git(app, "commit", "-qm", "test")
      return git(app, "rev-parse", "HEAD")

    base = "HEAD^" if mode == "import" else (
      "HEAD")
    env = dict(
      BASE=git(app, "rev-parse", base),
      PATH=os.environ["PATH"])

    def gate(allowed):
      result = subprocess.run(
        ["bash", "-eo", "pipefail", "-c",
         script], cwd=app, env=env,
        capture_output=True, text=True)
      self.assertEqual(
        result.returncode == 0, allowed,
        result.stdout + result.stderr)

    def write(**changes):
      state = json.loads(file.read_text())
      state.update(changes)
      file.write_text(json.dumps(state))

    if mode == "import":
      for i in range(320):
        (app / f"!{i}.md").write_text("x")
    commit()
    self.check_scope(app)
    gate(True)
    env["BASE"] = git(app, "rev-parse",
                      "HEAD")
    (app / "note.md").write_text("docs")
    commit()
    gate(True)
    (app / "site/index.html").write_text("x")
    commit()
    gate(True)
    project = app / "project.yml"
    signing = project.read_text().replace(
      'DEVELOPMENT_TEAM: ""',
      'DEVELOPMENT_TEAM: "ABCDE12345"')
    project.write_text(signing)
    commit()
    gate(True)
    project.write_text(signing.replace(
      "      - Quest\n",
      "      - Feature\n", 1))
    commit()
    gate(False)
    project.write_text(signing)
    (app / "Feature.swift").write_text("x")
    commit()
    gate(False)
    env["AUTHOR"] = "dependabot[bot]"
    gate(True)
    del env["AUTHOR"]

    # Completion mixed into feature work
    # cannot open its own gate, even if a
    # PR changes the validator itself.
    write(repository="verified",
          evidence=PROOF,
          testflight="deferred")
    (app / code).write_text("exit(0)")
    commit()
    gate(False)
    git(app, "checkout", "-q", env["BASE"])
    file.unlink()
    commit()
    gate(False)
    git(app, "checkout", "-q", env["BASE"])
    write(repository="verified",
          evidence=PROOF)
    verified = commit()
    gate(True)
    env["SOURCE"] = "fork/app"
    gate(False)
    del env["SOURCE"]
    env["BASE"] = verified

    def step(*args):
      return run(app, "python3", code, *args)

    for key in ("bundle-id", "connect-app"):
      step(key)
    latest = commit()
    gate(True)
    env["BASE"] = latest
    self.assertIn("api-key", step("status"))
    with self.assertRaises(
        subprocess.CalledProcessError):
      step("internal")
    write(completed=[])
    commit()
    gate(False)
    git(app, "checkout", "-q", latest)
    write(testflight="deferred")
    deferred = commit()
    gate(True)
    env["BASE"] = deferred
    (app / "Feature.swift").write_text("x")
    commit()
    gate(True)
    git(app, "checkout", "-q", deferred)
    for key in ("api-key", "github-secrets"):
      step(key)
    step("upload", "--build", "9")
    step("internal")
    step("upload", "--build", "10")
    self.assertIn("step: internal",
                  step("status"))
    step("internal")
    self.assertIn("installation",
                  step("status"))
    write(testflight="installed")
    commit()
    gate(False)
    state = json.loads(file.read_text())
    state["completed"].append("installation")
    file.write_text(json.dumps(state))
    installed = commit()
    gate(True)
    env["BASE"] = installed
    (app / "Feature.swift").write_text("x")
    commit()
    gate(True)
