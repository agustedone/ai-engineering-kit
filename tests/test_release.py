import contextlib
import io
import json
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import patch

from engine import architecture, contracts, state, workflow, staging, study
from reference.check_release import compare
from test_workflow import Fixture, DESIGN, CONTRACT, ROOT

PILOT = ROOT / "examples/pilot"
ARCH = ROOT / "examples/architecture.json"
ANSWER = '{"added":[], "removed":[], "stale":true}\n'


class Release(Fixture):
    def begin(self, contract=CONTRACT, *extra):
        self.cli("new", "a", "implement", "Synthetic", "--repo", self.target)
        self.cli("plan", "a")
        self.cli("design", "a", DESIGN, "--contract", contract, *extra)
        self.confirm()
        prompt = self.cli("build", "a")
        self.assertIn(self.read()["ticket"], prompt)
        self.assertNotIn('"expected"', prompt)
        return self.read()["ticket"]

    def send(self, files=None, code=0, ticket=None):
        return self.cli("submit", "a", code=code, data=json.dumps({
            "ticket": ticket or self.read()["ticket"],
            "files": {"answer.json": ANSWER} if files is None else files}))

    def sign(self):
        with contextlib.redirect_stdout(io.StringIO()), patch.object(state, "confirm") as human:
            workflow.run(SimpleNamespace(command="signoff", id="a"))
            human.assert_called_once()

    def test_full_staged_cycle(self):
        self.begin()
        self.cli("verify", "a", code=2)
        self.send()
        self.send(code=2)
        self.cli("export", "a", code=2)
        r = json.loads(self.cli("verify", "a"))
        self.assertIn("inspect", self.cli("signoff", "a", code=2))
        view = json.loads(self.cli("inspect", "a"))
        self.assertEqual(view["review"]["answer.json"]["after"], ANSWER)
        self.cli("export", "a", code=2)
        self.sign()
        data = json.loads(self.cli("export", "a"))
        self.assertEqual(data["files"], {"answer.json": ANSWER})
        self.assertEqual(state.digest(data["files"]), r["effective"])
        self.assertEqual(view["effective_digest"], r["effective"])
        self.assertFalse(self.git("status", "--porcelain").stdout)
        self.cli("verify", "a")
        self.cli("export", "a", code=2)
        self.cli("signoff", "a", code=2)
        self.assertIn("agotado", self.cli("verify", "a", code=2))
        self.cli("inspect", "a")
        self.sign()
        self.cli("revoke", "a")
        self.cli("export", "a", code=2)

    def test_repair_does_not_replay(self):
        ticket = self.begin()
        self.send({"answer.json": "{}"})
        self.cli("verify", "a", code=1)
        self.cli("repair", "a", "Wrong schema")
        self.confirm()
        self.cli("build", "a")
        self.send(ticket=ticket, code=2)
        self.cli("verify", "a", code=2)
        self.send()
        self.cli("verify", "a")

    def test_unknown_blocks_repair(self):
        path = self.tmp / "sandbox.json"
        path.write_text(json.dumps({"allow":["answer.json"], "checks":[dict(kind="sandbox-json", id="probe",
            path="answer.json", input={}, expected={}, image="python@sha256:"+"0"*64)]}))
        self.begin(path)
        self.send()
        with contextlib.redirect_stdout(io.StringIO()), patch("shutil.which", return_value=None):
            self.assertEqual(workflow.run(SimpleNamespace(command="verify", id="a")), 1)
        self.assertIn("INCONCLUSIVE", self.cli("diagnose", "a"))
        self.cli("repair", "a", "Fix missing runtime", code=2)
        self.assertEqual(self.read()["repairs"], 0)
        self.cli("export", "a", code=2)

    def test_triage_export_matches_policy(self):
        self.begin(PILOT / "contract.json")
        raw = (ROOT / "lab/simulated.jsonl").read_text()
        self.send({"decisions.jsonl": raw})
        report = json.loads(self.cli("verify", "a"))
        self.assertEqual(set(report["transformations"]["decisions.jsonl"]), {"T01", "T04", "T09"})
        self.assertNotEqual(report["raw"], report["effective"])
        self.cli("inspect", "a")
        self.sign()
        payload = json.loads(self.cli("export", "a"))
        self.assertEqual(state.digest(payload["files"]), report["effective"])
        effective = payload["files"]["decisions.jsonl"]
        check = self.read()["contract"]["checks"][0]
        self.assertFalse(contracts.triage(raw.encode(), check)[0])
        self.assertTrue(contracts.triage(effective.encode(), check)[0])
        self.assertEqual(self.read()["staged"]["raw"]["decisions.jsonl"], raw)

    def test_untrusted_delivery(self):
        ticket = self.begin()
        for files in [{}, {"answer.json": None}, {"other": "a"}, {"../other":"a"}, {"answer.json":"\0"}]:
            self.send(files, code=2)
        self.cli("submit", "a", code=2, data='{"ticket":"'+ticket+'","files":{"answer.json":"ok","answer.json":"bad"}}')
        self.send({"answer.json": "x"*1048576}, code=2)
        self.send()
        self.cli("verify", "a")
        self.cli("inspect", "a")
        self.sign()
        (self.target / "new").write_text("base drift")
        self.cli("export", "a", code=2)

    def test_agent_cannot_inherit_write_access(self):
        self.fake("codex")
        self.cli("new", "a", "implement", "Example")
        self.cli("plan", "a", "--agent", "codex")
        self.cli("design", "a", DESIGN, "--contract", CONTRACT, "--agent", "codex", code=2)
        self.cli("design", "a", DESIGN, "--contract", CONTRACT)
        self.assertEqual(self.read()["profile"]["agent"], "text")
        self.confirm()
        self.cli("build", "a", "--agent", "codex", code=2)
        self.cli("build", "a")

    def test_decision_bound(self):
        self.begin(CONTRACT, "--decision", ARCH)
        self.assertEqual(self.read()["decision"]["chosen"], "queued")
        self.send()
        self.cli("verify", "a")
        self.assertIn("queued", self.cli("pack", "a"))

    def test_direct_no_export(self):
        self.cli("new", "a", "implement", "Test", "--repo", self.target)
        self.cli("plan", "a")
        self.cli("design", "a", DESIGN, "--contract", CONTRACT, "--direct")
        self.confirm()
        self.cli("build", "a")
        self.send(code=2)
        (self.target / "answer.json").write_text(ANSWER)
        self.cli("verify", "a")
        self.cli("inspect", "a")
        self.sign()
        self.cli("export", "a", code=2)


class Projection(TestCase):
    def test_finite_guard(self):
        results = compare()
        self.assertEqual(results["projections"], 1296)
        self.assertEqual(results["released"], 1)
        self.assertEqual(len(results["detected_omissions"]), 8)

    def test_path_aliases(self):
        for paths in [["a", "a/b"], ["Readme","README"], ["Á/b","A\u0301/b"], ["a."], ["a\nb"]]:
            with self.assertRaises(ValueError):
                staging.validate_paths(paths, {})

    def test_architecture(self):
        record = architecture.read(ARCH)
        self.assertEqual(architecture.assess(record)["status"], "PASS")
        record["chosen"] = "serial"
        self.assertEqual(architecture.assess(record)["status"], "HOLD")
        record["chosen"] = "queued"
        record["options"]["serial"]["throughput"]["value"] = 150
        self.assertEqual(architecture.assess(record)["dominated_by"], ["serial"])
        del record["options"]["serial"]["recovery"]
        with self.assertRaises(ValueError):
            architecture.assess(record)

    def test_paired_magnitude_and_protocol(self):
        rows = (ROOT / "examples/study.jsonl").read_text().splitlines()
        protocol = ROOT / "examples/protocol.json"
        result = study.analyze(rows, protocol)
        self.assertEqual(result["protocol"]["decision"], "STOP")
        self.assertEqual(result["paired"]["minutes"]["mean_delta"], 0.5)
        self.assertEqual(result["paired"]["mcnemar_exact_two_sided"], 1)
        self.assertEqual(result["variant"]["minutes_per_success"], 7)
        self.assertEqual(result["paired"], study.analyze(reversed(rows))["paired"])
        with self.assertRaises(ValueError):
            study.analyze(rows[1:], protocol)

    def test_exact_and_zero_success(self):
        first = json.loads((ROOT / "examples/study.jsonl").read_text().splitlines()[0])
        rows = [json.dumps(dict(first, id=f"k{i}")) for i in range(6)]
        r = study.analyze(rows)
        self.assertEqual(r["paired"]["mcnemar_exact_two_sided"], 2/64)
        self.assertIsNone(r["baseline"]["minutes_per_success"])
        first["variant"] = first["baseline"]
        self.assertIsNone(study.analyze([json.dumps(first)])["paired"]["mcnemar_exact_two_sided"])


class ExtraGuards(Fixture):
    def test_staged_only_policy(self):
        file = self.tmp / "rules"
        file.write_text(json.dumps(dict(json.loads((PILOT / "policy.json").read_text()), verification_limit=1)))
        self.cli("new", "a", "implement", "Test", "--policy", file)
        self.cli("plan", "a")
        self.cli("design", "a", DESIGN, "--contract", CONTRACT, "--direct", code=2)
        self.cli("design", "a", DESIGN, "--contract", CONTRACT)
        self.confirm()
        self.cli("build", "a")
        self.cli("submit", "a", data=json.dumps({"ticket":self.read()["ticket"],"files":{"answer.json":ANSWER}}))
        self.cli("verify", "a")
        self.cli("verify", "a", code=2)
        self.cli("inspect", "a")
        self.cli("signoff", "a", code=2)
        requests = [json.loads(line)["output"] for line in self.cli("panel","a").splitlines()]
        files = [self.tmp/"one", self.tmp/"two"]
        for req, p in zip(requests,files):
            p.write_text(json.dumps(dict(req, reviewer="same", finding="Evidence", verdict="PASS")))
        self.cli("panel", "a", "--reports", *files, code=2)

    def test_no_contract_with_agent(self):
        self.fake("claude")
        self.cli("new", "a", "implement", "Test")
        self.cli("plan", "a", "--agent", "claude")
        self.cli("design", "a", DESIGN, "--direct", code=2)
        self.cli("build", "a", "--agent", "claude", code=2)
