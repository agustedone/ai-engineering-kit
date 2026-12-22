"""Run actual command parsing, locking, persistence, checks and evidence on disposable repos."""
from contextlib import ExitStack, redirect_stdout
import io
import json
import sys
from unittest.mock import patch

import eng
from engine import contracts, state, staging, sandbox
from reference.lifecycle import Model
from test_release import ANSWER, PILOT
from test_workflow import Fixture, DESIGN, CONTRACT


class Trace(Fixture):
    def setUp(self):
        super().setUp()
        self.rule = self.tmp / "policy"
        self.rule.write_bytes((PILOT / "policy.json").read_bytes())
        self.cli("new", "a", "implement", "Disposable task", "--repo", self.target, "--policy", self.rule)
        self.cli("plan", "a")
        self.cli("design", "a", DESIGN, "--contract", CONTRACT)
        self.original = self.state.read_bytes()
        self.proposal = self.tmp / "proposal"

    def run_step(self, op, text):
        d = self.read()
        if op == "drift":
            (self.target / "another").write_text("drift")
            return 0
        if op == "retire":
            self.cli("forget", "a", "rule")
            return 0
        if op == "policy":
            self.rule.write_text(self.rule.read_text().replace("true", "false"))
            return 0
        if op == "expire":
            d["expires"] = 0
            state.store(self.state, d)
            return 0
        args = [op, "a"]
        with ExitStack() as stack:
            stack.enter_context(patch.object(state, "confirm"))
            stack.enter_context(redirect_stdout(io.StringIO()))
            if op == "submit":
                self.proposal.write_text(json.dumps({"ticket":d.get("ticket"), "files":{"answer.json":text}}))
                args.append(str(self.proposal))
            if op == "repair":
                args.append("Compare missing obligations")
            if op in ("fail", "mixed"):
                args[0] = "verify"
            if op == "mixed":
                stack.enter_context(patch.object(sandbox, "run", side_effect=sandbox.Unavailable("offline")))
            if op == "interrupt":
                args[0] = "verify"
                stack.enter_context(patch.object(contracts, "evaluate", side_effect=OSError("interrupted")))
            if op in ("accept", "reject", "unknown"):
                args = ["panel", "a", "--reports"]
                for role in ("correctness", "operations"):
                    file = self.tmp / role
                    verdict = {"accept":"PASS", "reject":"FAIL", "unknown":"UNKNOWN"}[op]
                    file.write_text(json.dumps(dict(reviewer=role, role=role, finding="Disposable evidence",
                        verdict=verdict if role == "operations" else "PASS", evidence=state.digest(d["report"]))))
                    args.append(str(file))
            args[1] = getattr(self, "task", "a")
            stack.enter_context(patch.object(sys, "argv", ["eng.py", *args]))
            try:
                return eng.main()
            except (ValueError, OSError):
                return 2

    def trace(self, actions, first=ANSWER):
        model = Model(revision=self.read()["revision"])
        prefix = []
        for op in actions.split():
            prefix.append(op)
            expected = model.step(op)
            observed = self.run_step(op, ANSWER+" " if model.repairs else first)
            d = self.read()
            actual = (observed, d["phase"], d["revision"], d["repairs"], d["verifications"],
                      d["submitted"], bool(d["signoff"]), bool(d.get("inspected")), bool(d.get("grant")))
            target = (expected, model.phase, model.revision, model.repairs, model.checks,
                      model.submitted, model.signed, model.inspected, model.phase == "approved")
            self.assertEqual(actual, target, "First divergent prefix: " + " ".join(prefix))
            if model.phase == "consumed":
                self.assertEqual((d.get("report") or {}).get("status"), None if not model.report else
                                 "PASS" if model.report == "PASS" else "HOLD", prefix)
                status = (d.get("panel") or {}).get("status")
                self.assertEqual(status, "HOLD" if model.panel in ("FAIL", "UNKNOWN") else model.panel or None, prefix)

    def test_panel_and_reverification(self):
        self.trace("build approve build build submit submit verify inspect signoff accept signoff export "
                   "verify export signoff inspect unknown signoff accept signoff export verify export revoke export")

    def test_panel_rejection_and_recovery(self):
        self.trace("approve build submit reject verify inspect reject verify accept repair build approve build "
                   "submit verify accept inspect signoff export")

    def test_failure_and_interrupt(self):
        self.trace("approve build submit fail repair approve build submit interrupt export verify inspect accept signoff export",
                   first="{}")

    def test_expired_submission(self):
        self.trace("approve build expire submit verify inspect export")

    def test_stale_checkout(self):
        self.trace("approve build submit verify inspect accept signoff drift export verify export")

    def test_policy_change(self):
        self.trace("approve build submit verify inspect accept signoff policy export signoff")

    def test_unavailable_and_fail(self):
        policy = json.loads(self.rule.read_text())
        policy["isolation"] = "allow-sandbox"
        self.rule.write_text(json.dumps(policy))
        contract = json.loads(CONTRACT.read_text())
        contract["checks"].append(dict(id="run", path="answer.json", kind="sandbox-json",
                                       input={}, expected={}, image="python@sha256:"+"0"*64))
        path = self.tmp / "mixed"
        path.write_text(json.dumps(contract))
        self.cli("new","b","implement","Synthetic","--policy",self.rule)
        self.cli("plan","b")
        self.cli("design","b",DESIGN,"--contract",path)
        self.state = self.home / "tasks/b.json"
        self.task = "b"
        self.trace("approve build submit mixed repair signoff export mixed verify", first="{}")
        self.assertEqual(json.loads(self.cli("diagnose","b"))["next"], "REPLAN")

    def test_ignored_path_is_not_a_new_file(self):
        (self.target / ".git/info/exclude").write_text("answer.json\n")
        (self.target / "answer.json").write_text("private")
        self.trace("approve build")
        self.assertEqual(self.run_step("submit", ANSWER), 2)

    def test_ignored_alias_before_export(self):
        self.trace("approve build submit verify inspect accept signoff")
        (self.target / ".git/info/exclude").write_text("ANSWER.json\n")
        (self.target / "ANSWER.json").write_text("private")
        self.assertEqual(self.run_step("export", ANSWER), 2)

    def test_crash_during_save(self):
        d = self.read()
        with patch("os.replace", side_effect=OSError("write failure")), self.assertRaises(OSError):
            state.store(self.state, d)
        self.assertEqual(self.state.read_bytes(), self.original)
        self.assertEqual(sorted(p.name for p in self.state.parent.iterdir()), ["a.json", "a.lock"])

    def test_legacy_consultation(self):
        d = self.read()
        d.pop("delivery")
        d.update(pending="old decision", phase="approved", grant=d["fingerprint"])
        state.store(self.state, d)
        self.cli("resolve", "a", "do not migrate authority", code=2)
        self.cli("build", "a", code=2)
        self.cli("plan", "a")
        self.assertIn("old decision", str(self.read()["archives"]))
        self.assertIsNone(self.read()["grant"])

    def test_interruption_budget(self):
        self.trace("approve build submit interrupt interrupt verify")
        report = json.loads(self.cli("diagnose", "a"))
        self.assertEqual(report["next"], "REPLAN")
        self.assertEqual(report["remaining_verifications"], 0)

    def test_console_interrupt(self):
        self.trace("approve build submit verify inspect accept signoff")
        with patch("builtins.print", side_effect=BrokenPipeError()):
            self.assertEqual(self.run_step("export", ANSWER), 2)
        self.assertEqual(self.read()["history"][-1]["action"], "export-stream-failed")
        self.assertEqual(self.run_step("export", ANSWER), 0)
        self.assertEqual(self.read()["history"][-1]["action"], "export-stream-flushed")

    def test_retired_lesson(self):
        from engine import workflow
        from types import SimpleNamespace
        self.cli("propose","a","rule","Synthetic premise","--kind","semantic","--test","Fixture")
        with patch.object(state, "confirm"), redirect_stdout(io.StringIO()):
            workflow.run(SimpleNamespace(command="promote", id="a", key="rule", days=1, evidence="fixture"))
        self.cli("plan","a","--memory","rule")
        self.cli("design","a",DESIGN,"--contract",CONTRACT)
        self.trace("approve build submit verify inspect accept signoff retire export")

    def test_repair_cannot_replay_and_keeps_lineage(self):
        self.trace("approve build submit fail repair approve build",first="{}")
        self.assertEqual(self.run_step("submit","{}"),2)
        self.assertEqual(self.run_step("submit",ANSWER),0)
        self.assertEqual(self.read()["prior_submissions"][0]["raw"], {"answer.json":"{}"})
        self.assertEqual(self.read()["repairs"],1)

    def test_exact_size_and_empty_file(self):
        from engine.staging import MAX_BYTES
        self.trace("approve build")
        path = self.tmp/"proposal"
        encoded = json.dumps({"files":{"answer.json":""},"ticket":self.read()["ticket"]})
        path.write_bytes(encoded.encode().ljust(MAX_BYTES+1,b" "))
        self.cli("submit","a",path,code=2)
        path.write_bytes(encoded.encode().ljust(MAX_BYTES,b" "))
        self.cli("submit","a",path)
        self.cli("verify","a",code=1)
        self.assertEqual(self.read()["staged"]["files"],{"answer.json":""})


from unittest import TestCase


class Mutations(TestCase):
    def test_production_predicate_omissions(self):
        from engine import control
        from reference.check_release import compare
        original = control.obligations
        for key in ("current","staged","inspected","signed","scope","check0","check1","panel"):
            def omit(*args, **kw):
                flags = original(*args, **kw)
                flags.pop(key)
                return flags
            with self.subTest(omission=key), patch.object(control, "obligations", omit):
                with self.assertRaises(RuntimeError):
                    compare(control.allowed)
        self.assertFalse(control.allowed(["PASS"], "PASS", current=True, staged=True, inspected=True, signed=True))
