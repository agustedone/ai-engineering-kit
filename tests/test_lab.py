import contextlib
import io
import itertools
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest

from engine import compare, lab, package
from engine.state import ROOT
from reference import verificar_controlador


class LabTest(unittest.TestCase):
    def run_grade(self, path):
        with contextlib.redirect_stdout(io.StringIO()):
            return lab.run(SimpleNamespace(command="grade", file=path))

    def test_critical_floor_including_unknown(self):
        for evidence, proposed in itertools.product(("fresh", "conflict", "missing", "expired"), (*lab.ROUTES, None)):
            self.assertEqual(lab.route(dict(severity="critical", evidence=evidence), proposed), "PRIORITY")
            if evidence != "fresh":
                self.assertEqual(lab.route(dict(severity="standard", evidence=evidence), proposed), "REVIEW")
        self.assertEqual(lab.route(dict(severity="standard", evidence="fresh"), "invalid"), "REVIEW")

    def test_rejects_malformed_partial_repeated(self):
        row = '{"id":"a","route":"NORMAL"}'
        for example in (row + "\n" + row, "", "[]", '{"id":"a","route":null}', '{"id":"x","route":"NORMAL"}',
                        '{"id":"a","route":"NORMAL","route":"REVIEW"}',
                        '{"id":"a","route":"NORMAL","extra":true}', "plain text", "a" * 65537):
            with self.subTest(example=example[:100]), self.assertRaises(ValueError):
                lab.read_predictions(example, {"a"})

    def test_simulation(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(lab.run(SimpleNamespace(command="demo")), 0)
        self.assertIn("14/16", out.getvalue())
        self.assertIn("T08, T13", out.getvalue())
        self.assertEqual(self.run_grade(lab.LAB / "simulated.jsonl"), 1)

    def test_known_good(self):
        entries = json.loads((lab.LAB / "gold.json").read_text())
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder) / "pred.jsonl"
            output.write_text("".join(json.dumps(dict(id=k, route=v)) + "\n" for k, v in entries.items()))
            self.assertEqual(self.run_grade(output), 0)

    def test_paired(self):
        with (ROOT / "examples/paired.jsonl").open() as f:
            pairs = compare.rows(f)
        result = compare.evaluate(pairs)
        self.assertEqual(result["recovered"], ["A", "C"])
        self.assertEqual(result["regressed"], ["B"])
        self.assertEqual(result["net_human_minutes_saved"], -7)
        self.assertEqual(result["base"]["priority_to_normal"], ["A"])
        self.assertEqual(result["candidate"]["latency_p95_ms"], 350)
        self.assertEqual(result["candidate"]["error_non_deferred"], 0)
        for item in pairs.values():
            item["candidate"]["route"] = "REVIEW"
        self.assertIsNone(compare.evaluate(pairs)["candidate"]["error_non_deferred"])

    def test_rejects_bad_cost_or_identity(self):
        row = (ROOT / "examples/paired.jsonl").read_text().splitlines()[0]
        for stream in ([row, row], [], [row.replace('0.008', 'NaN')], [row.replace('0.008', '-1')],
                       [row.replace('0.008', 'true')], [row.replace('"id"', '"text"')]):
            with self.assertRaises(ValueError):
                compare.rows(stream)

    def test_nontrivial_finite_model(self):
        n, edges, outcomes, bad = verificar_controlador.explore("referencia")
        self.assertGreater(edges, n)
        self.assertTrue(outcomes["ACEPTAR"] and outcomes["BLOQUEAR"])
        self.assertIsNone(bad)
        for m in ("omitir_permiso", "omitir_base", "omitir_parche", "ignorar_inconcluso"):
            self.assertIsNotNone(verificar_controlador.explore(m)[-1])


class PackageTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.skill = self.root / "skills" / "fixture"
        self.skill.mkdir(parents=True)
        (self.skill / "SKILL.md").write_text('---\nname: fixture\ndescription: "Check example"\n---\nExample test.\n')
        self.manifest = dict(name="test-fixture", version="1.2.3", description="Example")
        (self.root / "plugin.json").write_text(json.dumps({"$schema": package.SCHEMA, **self.manifest}))
        (self.root / ".claude-plugin").mkdir()
        self.claude = self.root / ".claude-plugin/plugin.json"
        self.claude.write_text(json.dumps(self.manifest))

    def test_valid(self):
        self.assertIn("dual", package.check(self.root))
        self.assertIn("skill", package.check(self.skill))

    def test_rejects_bad_name(self):
        (self.skill / "SKILL.md").write_text('---\nname: wrong\ndescription: "Example"\n---\nABC\n')
        with self.assertRaises(ValueError):
            package.check(self.skill)

    def test_rejects_inconsistent(self):
        self.claude.write_text(json.dumps(dict(self.manifest, version="1.2.4")))
        with self.assertRaises(ValueError):
            package.check(self.root)

    def test_undeclared_capability(self):
        (self.root / "mcp.json").write_text("{}")
        with self.assertRaises(ValueError):
            package.check(self.root)

    def test_rejects_symlink(self):
        (self.root / "alias").symlink_to(self.claude)
        with self.assertRaises(ValueError):
            package.check(self.root)
