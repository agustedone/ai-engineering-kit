import contextlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from engine import state, workflow

ROOT = state.ROOT
CONTRACT = ROOT / "examples/pilot/json-contract.json"
DESIGN = ROOT / "examples/design-es.md"


class Fixture(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name).resolve()
        self.home = self.tmp / "personal"
        self.target = self.tmp / "work space"
        self.target.mkdir()
        self.state = self.home / "tasks" / "a.json"
        self.bin = self.tmp / "bin"
        self.bin.mkdir()
        env = patch.dict(os.environ, {"AEK_HOME": str(self.home), "PATH": str(self.bin) + os.pathsep + os.environ["PATH"],
                                      "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"})
        env.start()
        self.addCleanup(env.stop)
        self.git("init", "-q")
        self.commit()

    def git(self, *args):
        return subprocess.run(["git", *args], cwd=self.target, check=True, capture_output=True)

    def commit(self):
        self.git("-c", "user.name=Fixture", "-c", "user.email=test@example.org",
                 "commit", "-q", "--allow-empty", "-m", "Fixture")

    def cli(self, *args, code=0, data=""):
        result = subprocess.run([sys.executable, str(ROOT / "eng.py"), *args],
                                input=data, capture_output=True, text=True, cwd=self.tmp, timeout=15)
        self.assertEqual(result.returncode, code, (args, result.stderr, result.stdout[:200]))
        self.assertNotIn("Traceback", result.stderr)
        return result.stdout if code in (0, 1) else result.stderr

    def read(self):
        return json.loads(self.state.read_text())

    def start(self, mode="implement"):
        self.cli("new", "a", mode, "Objetivo de prueba", "--repo", self.target)
        self.cli("plan", "a")
        self.cli("design", "a", DESIGN, "--contract", CONTRACT)

    def confirm(self, ok=True):
        code = "APROBAR " + self.read()["fingerprint"][:10] if ok else "sí"
        with contextlib.redirect_stdout(io.StringIO()), patch("sys.stdout.isatty", return_value=True), \
                patch("sys.stdin.isatty", return_value=True), patch("builtins.input", return_value=code):
            workflow.run(type("Args", (), {"command": "approve", "id": "a"})())

    def fake(self, name, status=0):
        path = self.bin / name
        path.write_text("#!" + sys.executable + "\nimport json,os,sys\n"
                        "print(json.dumps([sys.argv[1:], os.getcwd()]))\n"
                        f"sys.exit({status})\n")
        path.chmod(0o700)


class WorkflowTest(Fixture):
    def test_no_apply_before_approval(self):
        self.start()
        self.cli("build", "a", code=2)
        self.cli("approve", "a", data="APROBAR " + self.read()["fingerprint"][:10], code=2)
        with self.assertRaises(ValueError):
            self.confirm(False)
        self.assertEqual(self.read()["phase"], "designed")
        self.assertFalse(self.git("status", "--porcelain").stdout)

    def test_confirm_one_time(self):
        self.start()
        self.confirm()
        self.assertTrue(json.loads(self.cli("status", "a"))["current"])
        self.assertIn("IMPLEMENTACIÓN", self.cli("build", "a"))
        self.cli("build", "a", code=2)
        self.assertEqual(self.read()["phase"], "consumed")
        self.assertIn("INDEPENDIENTE", self.cli("review", "a"))

    def test_fresh_workspace(self):
        self.cli("new", "a", "plugin", "-", data="Descripción")
        repo = Path(self.read()["repo"])
        self.assertTrue((repo / ".git").is_dir())
        self.assertEqual(self.state.stat().st_mode & 0o777, 0o600)
        self.assertEqual(self.home.stat().st_mode & 0o777, 0o700)
        self.cli("plan", "a")
        self.assertEqual(self.read()["base"]["commit"], "UNBORN")
        self.cli("design", "a", "--contract", CONTRACT, data=DESIGN.read_text())
        self.confirm()
        self.cli("build", "a")

    def test_replacement_cancels_grant(self):
        self.start()
        self.confirm()
        self.cli("design", "a", "--contract", CONTRACT, data=DESIGN.read_text() + "\nCambio significativo.")
        self.cli("build", "a", code=2)
        self.confirm()
        self.cli("plan", "a")
        self.cli("build", "a", code=2)

    def test_revoke(self):
        self.start()
        self.confirm()
        self.cli("revoke", "a")
        self.cli("build", "a", code=2)

    def test_changed_head(self):
        self.start()
        self.confirm()
        self.commit()
        self.assertFalse(json.loads(self.cli("status", "a"))["current"])
        self.cli("build", "a", code=2)

    def test_changed_branch_same_head(self):
        self.start()
        self.confirm()
        self.git("checkout", "-q", "-b", "other")
        self.cli("build", "a", code=2)

    def test_drift_between_plan_and_design(self):
        self.cli("new", "a", "skill", "X", "--repo", self.target)
        self.cli("plan", "a")
        self.commit()
        self.cli("design", "a", DESIGN, "--contract", CONTRACT, code=2)

    def test_changed_tree(self):
        self.start()
        self.confirm()
        (self.target / "another.txt").write_text("preserve")
        self.cli("build", "a", code=2)
        self.git("add", "another.txt")
        self.cli("build", "a", code=2)
        self.cli("plan", "a", code=2)
        self.cli("review", "a")
        self.assertEqual((self.target / "another.txt").read_text(), "preserve")

    def test_changed_policy(self):
        self.start()
        self.confirm()
        with patch.object(state, "policy", return_value="different"), self.assertRaises(ValueError):
            state.current(self.read())

    def test_changed_objective(self):
        self.start()
        self.confirm()
        d = self.read()
        d["objective"] = "Cambio no autorizado"
        state.store(self.state, d)
        self.cli("build", "a", code=2)

    def test_malformed_design_and_controls(self):
        self.cli("new", "a", "skill", "X")
        self.cli("plan", "a")
        self.cli("design", "a", "--contract", CONTRACT, data="Me parece bien", code=2)
        self.cli("design", "a", ROOT / "templates/design.md", "--contract", CONTRACT, code=2)
        self.cli("design", "a", "--contract", CONTRACT, data=DESIGN.read_text() + "\x1b[2J", code=2)
        self.cli("design", "a", "--contract", CONTRACT, data=DESIGN.read_text() * 2, code=2)

    def test_readonly_never_builds(self):
        for mode in state.READ_ONLY:
            self.cli("new", mode, mode, "Examinar", "--repo", self.target)
            self.assertIn("SOLO ANÁLISIS", self.cli("plan", mode))
            self.cli("design", mode, DESIGN, "--contract", CONTRACT, code=2)
            self.cli("build", mode, code=2)

    def test_duplicate_and_bad_ids(self):
        self.cli("new", "../escape", "skill", "X", code=2)
        self.cli("new", "a", "skill", "X")
        self.cli("new", "a", "skill", "Y", code=2)
        self.assertEqual(self.read()["objective"], "X")

    def test_refuses_state_in_repository(self):
        with patch.dict(os.environ, {"AEK_HOME": str(self.target / "private")}):
            self.cli("new", "a", "harness", "X", "--repo", self.target, code=2)
            self.assertFalse((self.target / "private").exists())

    def test_kit_stays_separate(self):
        self.cli("new", "a", "skill", "X", "--repo", ROOT, code=2)

    def test_lock(self):
        self.start()
        with state.locked("a"):
            self.cli("build", "a", code=2)
            self.assertIn("otra operación", self.cli("plan", "a", code=2))

    def test_adapters_without_shell_and_cwd(self):
        self.cli("new", "a", "security-ai", "$(echo SHOULD_NOT_EXPAND)", "--repo", self.target)
        for agent in ("codex", "claude"):
            self.fake(agent)
            for action in ("plan", "review"):
                argv, cwd = json.loads(self.cli(action, "a", "--agent", agent))
                self.assertEqual(cwd, str(self.target))
                self.assertEqual(argv[:-1], (["--sandbox", "read-only", "--ask-for-approval", "never"]
                                              if agent == "codex" else ["--permission-mode", "plan"]))
                self.assertIn("$(echo SHOULD_NOT_EXPAND)", argv[-1])
            self.cli("design", "a", DESIGN, "--contract", CONTRACT, "--direct")
            self.confirm()
            argv, _ = json.loads(self.cli("build", "a", "--agent", agent))
            self.assertEqual(argv[:-1], (["--sandbox", "workspace-write", "--ask-for-approval", "on-request"]
                                          if agent == "codex" else ["--permission-mode", "default"]))

    def test_failed_launch_consumes(self):
        self.start()
        self.fake("claude", 3)
        self.cli("design", "a", DESIGN, "--direct", "--contract", CONTRACT, "--agent", "claude")
        self.confirm()
        self.cli("build", "a", "--agent", "claude", code=3)
        self.cli("build", "a", code=2)
