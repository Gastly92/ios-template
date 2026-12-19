"""Local state persists between sessions."""
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import setup_state as state
sys.path.pop(0)


PROOF = dict(
  pr=1, audit=2, pages=3, head="a" * 40,
  merged="b" * 40, deployed="b" * 40,
  manual=None)


class Progress(unittest.TestCase):
  def setUp(self):
    temp = tempfile.TemporaryDirectory()
    self.addCleanup(temp.cleanup)
    path = Path(temp.name) / "state.json"
    self.path = path
    path.write_text(json.dumps(state.INITIAL))
    for mock in [
        patch.object(state, "FILE",
                     str(path)),
        patch.object(sys, "stdout",
                     io.StringIO())]:
      mock.start()
      self.addCleanup(mock.stop)

  def test_requires_verified_repo(self):
    for key in ["bundle-id", "defer"]:
      with self.assertRaises(ValueError):
        state.record(key)
      self.assertEqual(state.load(),
                       state.INITIAL)

  def test_unexpected_data(self):
    self.path.write_text(json.dumps(dict(
      state.INITIAL, credential="example")))
    with self.assertRaises(ValueError):
      state.load()

  def test_defer_resume_install(self):
    state.record("repository", receipt=PROOF)
    state.record("bundle-id")
    state.record("defer")
    self.assertEqual(
      state.load()["testflight"], "deferred")
    for key in state.STEPS[1:-1]:
      state.record(key, 10 if key == "upload"
                   else None)
    before = state.load()
    self.assertEqual(before["testflight"],
                     "pending")
    with self.assertRaises(ValueError):
      state.record("installation", 9)
    self.assertEqual(state.load(), before)
    state.record("installation", 10)
    installed = state.load()
    self.assertEqual(installed["testflight"],
                     "installed")
    with self.assertRaises(ValueError):
      state.transition(installed, before)

  def test_proof_required(self):
    for bad in (None, {}, dict(PROOF,
                              audit=None)):
      with self.assertRaises(ValueError):
        state.record("repository",
                     receipt=bad)
    self.assertEqual(state.load(),
                     state.INITIAL)

  def test_new_build_needs_group(self):
    state.record("repository", receipt=PROOF)
    for key in state.STEPS[:-1]:
      state.record(key, 9)
    old = state.load()
    state.record("upload", 10)
    new = state.load()
    state.transition(old, new)
    self.assertIsNone(new["internal_build"])
    self.assertNotIn("internal",
                     new["completed"])
    with self.assertRaises(ValueError):
      state.validate(dict(old, build=10))
    with self.assertRaises(ValueError):
      state.record("installation", 10)
    state.record("internal")
    state.record("installation", 10)
    self.assertEqual(
      state.load()["internal_build"], 10)
