import itertools
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from engine import architecture, experiment, sandbox, state, study, validation
from test_workflow import Fixture, CONTRACT, DESIGN

EXAMPLES = state.ROOT / "examples"


class Studies(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.protocol = Path(folder.name) / "protocol"
        self.receipt = Path(folder.name) / "receipt"
        self.rows = (EXAMPLES/"study.jsonl").read_text().splitlines()

    def test_exact_power(self):
        self.assertEqual(experiment.power(5, 1, 1), 0)
        self.assertEqual(experiment.power(6, 1, 1), 1)
        self.assertAlmostEqual(experiment.power(6, 1, 0), 2/64)
        self.assertEqual(experiment.power(20, 0, 0), 0)
        self.assertLessEqual(experiment.power(100, 0.4, 0), .05)
        with self.assertRaises(ValueError):
            experiment.power(50, .2, .5)

    def test_exhaustive_power(self):
        # Eight pairs can reject only with 6+ one-sided discordances and no losses.
        probability = 0
        for outcomes in itertools.product((-1,0,1), repeat=8):
            if abs(sum(outcomes)) >= 6 and abs(sum(outcomes)) == sum(map(abs, outcomes)):
                mass = 1
                for value in outcomes:
                    mass *= {-1:0.1,0:0.4,1:0.5}[value]
                probability += mass
        self.assertAlmostEqual(experiment.power(8, .6, .4), probability)

    def test_field_requires_frozen_plan(self):
        p = json.loads((EXAMPLES/"protocol.json").read_text())
        p["source"] = "field"
        self.protocol.write_text(json.dumps(p))
        with self.assertRaises(ValueError):
            experiment.register(self.protocol)
        p.update(planning=dict(pilot="Independent pilot", versions="Frozen versions", stop_rule="Stop",
               blinding="Hidden arm", unit="One task", discordance=.5, target_power=.8))
        self.protocol.write_text(json.dumps(p))
        record = experiment.register(self.protocol)
        self.assertFalse(record["target_met"])
        self.assertEqual(sum(r["first"]=="variant" for r in record["schedule"]), 2)
        with self.assertRaises(ValueError):
            study.analyze(self.rows, self.protocol)
        self.receipt.write_text(json.dumps(record))
        result = study.analyze(self.rows, self.protocol, self.receipt)
        self.assertIn("insufficient-planned-power",result["protocol"]["stop_reasons"])
        p["min_gain"] = .2
        self.protocol.write_text(json.dumps(p))
        with self.assertRaises(ValueError):
            study.analyze(self.rows, self.protocol, self.receipt)

    def test_registration_and_inputs(self):
        p = EXAMPLES / "protocol.json"
        record = experiment.register(p)
        record["schedule"].pop()
        self.receipt.write_text(json.dumps(record))
        with self.assertRaises(ValueError):
            study.analyze(self.rows, p, self.receipt)
        r = study.analyze(self.rows)
        self.assertEqual(r["variant"]["unresolved_gold"],["case-b"])
        self.assertEqual(r["variant"]["decision_coverage"],.75)
        self.assertEqual(r["variant"]["judge"]["order_changes"],1)

    def test_traceable_decision(self):
        decision = architecture.read(EXAMPLES / "plugin-harness.json")
        result = architecture.assess(decision)
        self.assertEqual(len(result["pending_review"]), 3)
        self.assertFalse(result["production_authorized"])
        decision["scenarios"]["cost"]["trace"]["control"] = "coverage"
        with self.assertRaises(ValueError):
            architecture.assess(decision, {"checks":[]})
        valid = architecture.assess(decision, {"checks":[{"id":"coverage"}]})
        self.assertNotIn("cost", valid["pending_review"])

    def test_duplicate_vs_tie(self):
        d = architecture.read(EXAMPLES/"batch-inventory.json")
        d["options"]["serial"] = json.loads(json.dumps(d["options"]["versioned"]))
        with self.assertRaises(ValueError):
            architecture.assess(d)
        d["options"]["serial"]["cost"]["source"] = "Independent estimate"
        self.assertEqual(architecture.assess(d)["tied"], ["serial"])
        d["options"]["Serial"] = d["options"]["serial"]
        with self.assertRaises(ValueError):
            architecture.assess(d)

    def test_sources_units(self):
        d = architecture.read(EXAMPLES/"plugin-harness.json")
        metric = d["options"]["bounded"]["cost"]
        metric["basis"] = "measured"
        with self.assertRaises(ValueError):
            architecture.assess(d)
        metric["artifact_sha256"] = state.digest({"test":42})
        self.assertEqual(architecture.assess(d)["status"],"PASS")
        metric["unit"] = "days"
        with self.assertRaises(ValueError):
            architecture.assess(d)

    def test_optional_probes(self):
        self.assertEqual(validation.probes(None)["status"],"UNVERIFIED")
        with patch("shutil.which",return_value=None):
            self.assertEqual(validation.client_flags("claude")["status"],"UNVERIFIED")
        with patch.object(sandbox,"run",side_effect=[b"42", b"0", sandbox.Unavailable("output limit"),
                                                    sandbox.Unavailable("sandbox timeout")]):
            result = validation.probes("python@sha256:"+"0"*64)
        self.assertEqual(result["status"],"PASS")
        self.assertEqual(len(result["probes"]),4)


class Cases(Fixture):
    def test_design_and_pack(self):
        for key in ("plugin-harness","batch-inventory"):
            path = EXAMPLES / (key+".json")
            self.assertEqual(json.loads(self.cli("assess",path))["status"],"PASS")
            self.cli("new",key,"harness","Example")
            self.cli("plan",key)
            self.cli("design",key,DESIGN,"--contract",CONTRACT,"--decision",path)
            self.assertEqual(json.loads(self.cli("brief",key))["decision"],architecture.read(path))
