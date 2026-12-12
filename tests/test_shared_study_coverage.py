import copy
import json
from pathlib import Path
import sys
from unittest import TestCase
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import shared_study_coverage as coverage


class SharedStudyCoverageTests(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.design = coverage.load_design(ROOT)

    def test_exact_frozen_portfolio_and_tiers(self):
        coverage.validate(ROOT, self.design)
        report = coverage.summarize(ROOT, self.design)
        self.assertEqual(report["catalog_pin"]["commit"][:7], "95b6d11")
        self.assertEqual(report["catalog_pin"]["evaluations"], 286)
        portfolio = report["portfolio"]
        self.assertEqual((portfolio["sqs"], portfolio["sqis"]), (221, 286))
        self.assertEqual(portfolio["mapping_status"], {"planned": 250, "partial": 33, "unsupported": 3})
        self.assertEqual(portfolio["baseline_evidence"]["standalone_executable_fixture"], 25)
        self.assertEqual(portfolio["baseline_evidence"]["shared_study_smoke_only"], 4)
        self.assertEqual(report["priority_handoff"]["v1_sqis_missing_from_priority_pin"], ["SQI-0286"])
        self.assertEqual(len(report["priority_handoff"]["sqs_without_observed_studies"]), 149)
        tiers = [sqi for tier in report["priority_tiers"].values() for sqi in tier]
        self.assertEqual(len(tiers), len(set(tiers)))
        self.assertEqual(set(tiers), {r["sqi_id"] for r in self.design[2]})
        baseline = report["uniform_sq_panel_order"]
        self.assertEqual(baseline[:2], ["FEED/core", "MEDIA/core"])
        for scenario in report["alternative_panel_orders"].values():
            self.assertEqual(set(scenario), {"0", "2.5", "5"})
            for order in scenario.values():
                self.assertCountEqual(order, baseline)

    def test_uniform_sq_first_and_no_credit_for_siblings_or_gaps(self):
        def row(panel, sq_id, status="planned"):
            return {"study": "TEST", "panel": panel, "sq_id": sq_id, "mapping_status": status}

        rows = [row("many-instances", "A")] * 25 + [
            row("many-parents", "B"), row("many-parents", "C"), row("gap", "D", "partial"),
        ]
        uniform = dict.fromkeys("ABCD", 0.25)
        priority = {"A": 1.0, "B": 0.0, "C": 0.0, "D": 0.0}
        self.assertEqual(coverage.sequence(rows, uniform, priority), ["TEST/many-parents", "TEST/many-instances"])
        self.assertEqual(coverage.sequence(rows, priority, uniform), ["TEST/many-instances", "TEST/many-parents"])

    def test_invalid_mappings_fail(self):
        for delta in (
            {"sqi_id": "SQI-0002"}, {"eval_id": "EVAL-0002"}, {"panel": "absent"},
            {"sqi_source": "missing"}, {"current_evidence": "protocol_only"},
            {"reference_answer_proposal": ""}, {"origin": "new_to_v1"},
        ):
            with self.subTest(delta=delta):
                design = copy.deepcopy(self.design)
                design[2][0].update(delta)
                with self.assertRaisesRegex(ValueError, "frozen|metadata|design|fixture|provenance|Duplicate"):
                    coverage.validate(ROOT, design)

    def test_omissions_and_false_identification_fail(self):
        design = copy.deepcopy(self.design)
        design[2].pop()
        with self.assertRaisesRegex(ValueError, "every frozen SQI"):
            coverage.validate(ROOT, design)
        design = copy.deepcopy(self.design)
        case = next(case for case in design[0]["control_cases"] if case["kind"] == "non_identifiable")
        case["expected"] = "point_estimate"
        with self.assertRaisesRegex(ValueError, "insufficient-evidence"):
            coverage.validate(ROOT, design)

    def test_public_projection_ignores_hidden_fields_and_live_catalog(self):
        design = copy.deepcopy(self.design)
        secret = "restricted-fixture-sentinel"
        design[2][0]["oracle_config"] = secret
        design[2][0]["reference_answer_proposal"] = secret
        design[0]["studies"]["FEED"]["hidden_reference_path"] = secret
        with patch.object(coverage, "load_design", return_value=design):
            public = coverage.public_projection(Path("/no-live-catalog"))
        self.assertNotIn(secret, json.dumps(public))
        self.assertEqual(public["catalog_pin"]["questions"], 221)
        self.assertEqual(len(public["mappings"]), 286)
        self.assertEqual(public["mappings"][0]["current_evidence"], "standalone_executable_fixture")
        self.assertTrue(all(row["sqi_source"].startswith("instances.yaml#L") for row in public["mappings"]))
