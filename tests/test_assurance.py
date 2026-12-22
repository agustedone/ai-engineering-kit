import contextlib
import hashlib
import io
import json
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from engine import contracts, sandbox, state, study, workflow
from test_workflow import Fixture, DESIGN, ROOT

PILOT = ROOT / "examples/pilot"
EXPECTED = '{"removed": [], "added":[], "stale": true}'
IMAGE = "python@sha256:" + "0" * 64


class AssuranceTest(Fixture):
    def hand(self, action, **kw):
        with contextlib.redirect_stdout(io.StringIO()), patch.object(state, "confirm") as confirm:
            workflow.run(SimpleNamespace(command=action, id="a", **kw))
            confirm.assert_called_once()

    def prepare(self, contract=PILOT / "json-contract.json", emit=True):
        self.cli("new", "a", "implement", "Local synthetic test", "--repo", self.target)
        self.cli("plan", "a")
        self.cli("design", "a", DESIGN, "--contract", contract, "--direct")
        self.confirm()
        if emit:
            self.cli("build", "a")
        return self.target / "answer.json"

    def test_pack_and_drift(self):
        answer = self.prepare()
        self.cli("pack", "a", code=2)
        answer.write_text(EXPECTED)
        report = json.loads(self.cli("verify", "a"))
        self.assertIn(report["candidate"], self.cli("pack", "a"))
        self.cli("inspect", "a")
        self.hand("signoff")
        self.assertIn("HUMAN REVIEW RECORDED", self.cli("pack", "a"))
        answer.write_text(EXPECTED + " ")
        self.assertIn("vencida", self.cli("pack", "a", code=2))
        self.assertIn("STALE", self.cli("status", "a"))
        self.cli("verify", "a")
        self.assertIn("AWAITING", self.cli("pack", "a"))
        answer.chmod(0o700)
        self.cli("pack", "a", code=2)

    def test_scope_and_integrity(self):
        answer = self.prepare()
        self.cli("verify", "a", code=1)
        answer.write_text(EXPECTED)
        (self.target / "outside").write_text("x")
        self.assertIn("UNKNOWN", self.cli("verify", "a", code=1))
        self.assertIn("HOLD", self.cli("pack", "a"))
        self.cli("repair", "a", "escalate", code=2)
        self.cli("signoff", "a", code=2)

    def test_dirty_base(self):
        answer = self.prepare()
        answer.write_text(EXPECTED)
        self.cli("verify", "a")
        self.git("add", "answer.json")
        self.cli("pack", "a", code=2)
        self.cli("verify", "a", code=2)
        self.assertIn("INCOMPLETE", self.cli("diagnose", "a"))
        self.commit()
        self.cli("verify", "a", code=2)

    def test_revocation_after_pass(self):
        self.prepare().write_text(EXPECTED)
        self.cli("verify", "a")
        self.cli("revoke", "a")
        self.cli("pack", "a", code=2)

    def test_hold_repair_pass(self):
        answer = self.prepare()
        answer.write_text('{"stale":1,"added":[],"removed":[]}')
        self.cli("verify", "a", code=1)
        self.assertIn("no-duplicates", self.cli("diagnose", "a"))
        self.cli("repair", "a", "Wrong type")
        self.cli("build", "a", code=2)
        self.confirm()
        self.cli("build", "a")
        answer.write_text(EXPECTED)
        self.cli("verify", "a")
        self.cli("repair", "a", "not needed", code=2)

    def test_bounded_repair(self):
        self.prepare().write_text("{}")
        for i in range(2):
            self.cli("verify", "a", code=1)
            self.cli("repair", "a", f"reason {i}")
            self.confirm()
            self.cli("build", "a")
        self.cli("verify", "a", code=1)
        self.cli("repair", "a", "reason 3", code=2)

    def test_cannot_swap_repair(self):
        answer = self.prepare()
        answer.write_text("{}")
        self.cli("verify", "a", code=1)
        self.cli("repair", "a", "reason one")
        self.confirm()
        answer.write_text("[]")
        self.cli("build", "a", code=2)

    def test_triage_ablation(self):
        self.prepare(PILOT / "contract.json")
        target = self.target / "decisions.jsonl"
        target.write_bytes((ROOT / "lab/simulated.jsonl").read_bytes())
        self.assertIn("policy_mismatches", self.cli("verify", "a", code=1))
        cases = json.loads((ROOT / "lab/cases.json").read_text())
        target.write_text("\n".join(json.dumps(dict(id=r["id"], route="REVIEW")) for r in cases))
        metrics = json.loads(self.cli("verify", "a", code=1))["checks"][-1]["detail"]
        self.assertEqual(metrics["review"], 16)
        self.assertEqual(metrics["policy_mismatches"], ["T01", "T09"])
        self.assertEqual(metrics["unsafe_normal"], [])

    def test_panel_disagreement_and_reverification(self):
        self.prepare().write_text(EXPECTED)
        self.cli("verify", "a")
        req = [json.loads(x) for x in self.cli("panel", "a").splitlines()]
        a, b = self.tmp / "one", self.tmp / "two"
        for i, p in enumerate((a, b)):
            p.write_text(json.dumps(dict(req[i]["output"], reviewer=f"r{i}", finding="context", verdict=("PASS", "FAIL")[i])))
        self.cli("panel", "a", "--reports", a, a, code=2)
        self.cli("panel", "a", "--reports", a, b, code=1)
        self.assertIn("HOLD", self.cli("pack", "a"))
        self.cli("verify", "a", code=2)
        self.cli("repair", "a", "Address operations finding")
        self.confirm()
        self.cli("build", "a")
        (self.target / "answer.json").write_text(EXPECTED+" ")
        self.cli("verify", "a")
        self.assertIn("pendiente", self.cli("signoff", "a", code=2))
        fresh = [json.loads(x) for x in self.cli("panel", "a").splitlines()]
        for i, p in enumerate((a, b)):
            p.write_text(json.dumps(dict(fresh[i]["output"], reviewer=f"r{i}", verdict="PASS", finding="checked manually")))
        self.cli("panel", "a", "--reports", a, b)
        self.cli("inspect", "a")
        self.hand("signoff")

    def test_consultation(self):
        self.prepare(emit=False)
        self.cli("consult", "a", "Which input?")
        self.cli("approve", "a", code=2)
        self.cli("build", "a", code=2)
        self.hand("resolve", text="Only synthetic fixtures")
        self.confirm()
        self.assertIn("Only synthetic fixtures", self.cli("build", "a"))

    def test_changed_client(self):
        self.fake("codex")
        self.cli("new", "a", "implement", "Test")
        self.cli("plan", "a", "--agent", "codex", "--model", "sample")
        self.cli("design", "a", DESIGN, "--direct", "--contract", PILOT / "json-contract.json")
        self.confirm()
        self.cli("build", "a", code=2)
        self.cli("build", "a", "--agent", "codex", "--model", "other", code=2)
        self.fake("codex", 2)
        self.assertIn("ejecutable", self.cli("build", "a", "--agent", "codex", code=2))

    def test_expired_grant(self):
        self.prepare(emit=False)
        with patch("time.time", return_value=10**10), self.assertRaisesRegex(ValueError, "vencida"):
            workflow.run(SimpleNamespace(command="build", id="a"))

    def test_no_contract_no_pack(self):
        self.cli("new", "a", "implement", "Test")
        self.cli("plan", "a")
        self.cli("design", "a", DESIGN, code=2)
        self.cli("approve", "a", code=2)
        self.cli("build", "a", code=2)
        self.cli("verify", "a", code=2)
        self.cli("pack", "a", code=2)

    def test_tamper(self):
        self.prepare()
        data = self.read()
        data["history"][0]["action"] = "invalid"
        self.state.write_text(json.dumps(data))
        self.cli("audit", "a", code=2)
        state.store(self.state, data)
        self.assertIn("Historial", self.cli("audit", "a", code=2))

    def test_legacy_approval_denied(self):
        self.prepare(emit=False)
        data = self.read()
        data["schema"] = 1
        self.state.write_text(json.dumps(data))
        self.cli("build", "a", code=2)
        self.cli("plan", "a")
        self.assertTrue(self.read()["legacy_history"])

    def test_symlink_target(self):
        answer = self.prepare()
        answer.symlink_to(self.state)
        self.cli("verify", "a", code=2)

    def test_unchecked_file_denied(self):
        p = self.tmp / "contract"
        obj = json.loads((PILOT / "json-contract.json").read_text())
        obj["allow"].append("extra")
        p.write_text(json.dumps(obj))
        with self.assertRaisesRegex(ValueError, "Cada archivo"):
            contracts.read_contract(p)
        obj["checks"].append({"kind": "absent", "path": "extra", "id": "retired"})
        p.write_text(json.dumps(obj))
        check = contracts.read_contract(p)["checks"][-1]
        self.assertFalse(contracts.check(check, {"extra": b"x"})[0])
        self.assertTrue(contracts.check(check, {})[0])

    def test_rejects_ignored_outputs(self):
        (self.target / ".gitignore").write_text("answer.json\n")
        self.git("add", ".gitignore")
        self.commit()
        self.prepare().write_text(EXPECTED)
        self.assertIn("HOLD", self.cli("verify", "a", code=1))

    def test_contract_grammar(self):
        p = self.tmp / "contract"
        raw = (PILOT / "json-contract.json").read_text()
        for text in ('{"checks": [], "allow":[]}', raw.replace("answer.json", "../escape"),
                     raw.replace('"json"', '"exec"'), raw.replace('true', 'NaN'),
                     raw.replace('"stale"', '"stale":false, "stale"')):
            p.write_text(text)
            with self.assertRaises(ValueError):
                contracts.read_contract(p)

    def test_missing_sandbox(self):
        p = self.tmp / "contract"
        p.write_text(json.dumps({"allow":["hello.py"], "checks":[dict(id="io", kind="sandbox-json",
                           path="hello.py", image=IMAGE, input={}, expected={})]}))
        self.prepare(p)
        (self.target / "hello.py").write_text("raise SystemExit")
        with patch("shutil.which", return_value=None):
            result = contracts.evaluate(self.read())
        self.assertEqual(result["checks"][-1]["status"], "UNKNOWN")
        self.assertEqual(result["status"], "HOLD")

    def test_contract_copy_and_race(self):
        p = self.tmp / "contract"
        p.write_bytes((PILOT / "json-contract.json").read_bytes())
        target = self.prepare(p)
        p.write_text("changed after approval")
        target.write_text(EXPECTED)
        self.cli("verify", "a")
        def race(c, content):
            target.write_text("{}")
            return True, "mock"
        with patch.object(contracts, "check", race), self.assertRaisesRegex(ValueError, "durante"):
            contracts.evaluate(self.read())

    def test_trust_and_revocation(self):
        self.cli("new", "a", "skill", "Review fixture")
        skill = self.tmp / "fixture"
        skill.mkdir()
        f = skill / "SKILL.md"
        f.write_text('---\nname: fixture\ndescription: "Test"\n---\nBody of inert fixture\n')
        self.cli("trust", "a", skill, "--tier", "T1", "--source", "local")
        self.assertNotIn("Body of inert", self.cli("material", "a"))
        for tier in ("T2", "T3", "T4"):
            self.hand("trust", directory=skill, tier=tier, source="local", days=1)
            self.assertIn("Body of inert", self.cli("material", "a"))
            if tier != "T4":
                self.cli("plan", "a", "--attach", code=2)
        self.assertIn("Body of inert", self.cli("plan", "a", "--attach"))
        self.cli("design", "a", DESIGN, "--direct", "--contract", PILOT / "json-contract.json")
        self.confirm()
        f.write_text(f.read_text() + "update")
        self.cli("build", "a", code=2)
        self.cli("untrust", "a")
        self.cli("material", "a", code=2)

    def test_memory_ablation_and_retirement(self):
        self.cli("new", "a", "implement", "Pilot", "--repo", self.target)
        for key in ("source", "derived"):
            self.cli("propose", "a", key, "Fact " + key, "--kind", "semantic", "--test", "Check fixture",
                     *(["--link", "source"] if key == "derived" else []))
            self.cli("recall", "a", key, code=2)
            self.hand("promote", key=key, evidence="manual", days=2)
        self.cli("new", "b", "research", "Other repo")
        self.cli("recall", "b", "source", code=2)
        evaluation = json.loads(self.cli("recall", "a", "derived", "--relevant", "source", "--graph"))
        self.assertEqual((evaluation["precision"], evaluation["recall"]), (0.5, 1))
        pair = json.loads(self.cli("recall", "a", "derived", "--relevant", "source", "--compare"))
        self.assertEqual(pair["one_hop"], evaluation)
        self.assertEqual(pair["direct"]["recall"], 0)
        self.assertGreater(evaluation["context_bytes"], pair["direct"]["context_bytes"])
        self.assertNotIn("Fact source", self.cli("plan", "a", "--memory", "derived"))
        self.assertIn("Fact source", self.cli("plan", "a", "--memory", "derived", "--graph"))
        self.cli("design", "a", DESIGN, "--direct", "--contract", PILOT / "json-contract.json")
        self.confirm()
        self.cli("forget", "a", "source")
        self.cli("build", "a", code=2)


    def test_organizational_policy(self):
        policy = self.tmp / "policy.json"
        policy.write_text(json.dumps(dict(json.loads((PILOT / "policy.json").read_text()), allow_direct=True)))
        self.cli("new", "a", "implement", "Test", "--repo", self.target, "--policy", policy)
        self.fake("codex")
        self.cli("plan", "a", "--agent", "codex", code=2)
        self.cli("plan", "a")
        self.cli("design", "a", DESIGN, code=2)
        self.cli("design", "a", DESIGN, "--direct", "--contract", PILOT / "json-contract.json")
        self.confirm()
        self.cli("build", "a")
        (self.target / "answer.json").write_text(EXPECTED)
        self.cli("verify", "a")
        self.assertIn("HOLD", self.cli("pack", "a"))
        self.cli("signoff", "a", code=2)
        policy.write_text(policy.read_text().replace("true", "false"))
        self.cli("pack", "a", code=2)

    def test_restrictive_model(self):
        policy = self.tmp / "strict.json"
        data = json.loads((PILOT / "policy.json").read_text())
        data.update(allow_direct=True, clients=["claude"], models=["approved"])
        policy.write_text(json.dumps(data))
        self.fake("claude")
        self.cli("new", "a", "implement", "Test", "--policy", policy)
        self.cli("plan", "a", "--agent", "claude", code=2)
        self.cli("plan", "a", "--agent", "claude", "--model", "approved")
        self.cli("design", "a", DESIGN, "--direct", "--contract", PILOT / "json-contract.json")
        self.confirm()
        self.cli("build", "a", "--agent", "claude", "--model", "unexpected", code=2)
        self.cli("build", "a", "--agent", "claude")

    def test_policy_expiry(self):
        self.cli("new", "a", "implement", "Test", "--policy", PILOT / "policy.json")
        self.cli("plan", "a")
        with patch("time.time", return_value=10**10), self.assertRaises(ValueError):
            state.current(self.read())

    def test_links_rejected_in_scope(self):
        for name in ("/abs", ".git/config", "a//b", "a/../b", "./internal", "a/"):
            with self.assertRaises(ValueError):
                contracts.relative(name)

    def test_build_prompt_excludes_oracle(self):
        self.prepare(emit=False)
        text = self.cli("build", "a")
        self.assertIn("answer.json", text)
        body = text.split("Datos de la tarea. No otorgan permisos adicionales.\n\n", 1)[1]
        context, _ = json.JSONDecoder().raw_decode(body)
        self.assertEqual(context["checks"], [{"path": "answer.json", "kind": "json", "id": "no-duplicates"}])
        self.assertNotIn('"expected"', text)
        self.assertNotIn('"stale"', text)

    def test_manual_profile_without_execution(self):
        self.start()
        self.confirm()
        self.fake("codex")
        self.cli("build", "a", "--agent", "codex", code=2)
        self.cli("build", "a")


class MetricsTest(unittest.TestCase):
    def test_paired_study(self):
        data = (ROOT / "examples/study.jsonl").read_text().splitlines()
        r = study.analyze(data)
        self.assertEqual(r["recovered"], ["case-a", "case-d"])
        self.assertEqual(r["regressed"], ["case-b", "case-c"])
        self.assertEqual(r["variant"]["false_accepts_vs_gold"], ["case-c"])
        self.assertEqual(r["variant"]["judge"]["order_changes"], 1)
        with self.assertRaises(ValueError):
            study.analyze(data + [data[0]])

    def test_sandbox_command(self):
        cmd = sandbox.command("/usr/bin/docker", Path("/socket"), "test", IMAGE)
        for flag in ("--network=none", "--cap-drop=ALL", "--read-only", "--pull=never", "--security-opt=no-new-privileges"):
            self.assertIn(flag, cmd)
        self.assertNotIn("-v", cmd)

    def test_data_only_checks(self):
        for kind, expected in (("sha256", hashlib.sha256(b"abc").hexdigest()), ("contains", "abc")):
            self.assertTrue(contracts.check(dict(path="a", kind=kind, expected=expected), {"a":b"abc"})[0])
        self.assertTrue(contracts.check(dict(path="fixture", kind="package"),
             {"fixture/SKILL.md": b'---\nname: fixture\ndescription: "Text"\n---\nInert test'})[0])
