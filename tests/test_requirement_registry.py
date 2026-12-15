import json
import sys
import tempfile
import unittest
from collections import Counter
from pathlib import Path

from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from generate_requirement_registry import (  # noqa: E402
    DATA, build_registry, candidate_slots, check_alternatives, instance_index, load_catalog,
    registry_json, support_rows,
)


class RequirementRegistryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registry = build_registry()

    def test_complete_population_with_existing_joins(self):
        registry = self.registry
        self.assertEqual(len(registry["templates"]), 52)
        self.assertEqual(len(registry["canonical_index"]), 221)
        self.assertEqual(len(registry["instances"]), 286)
        self.assertEqual(len({row["eval_id"] for row in registry["instances"].values()}), 286)
        for sq, instances in registry["canonical_index"].items():
            for sqi in instances:
                row = registry["instances"][sqi]
                self.assertEqual(row["sq_id"], sq)
                self.assertTrue(row["core"])
                self.assertTrue(row["gaps"])
                self.assertEqual(row["evidence"], "analytically-derived")
                self.assertEqual(row["human_review"], "pending")

    def test_as_of_fields_and_independent_references(self):
        cases = self.registry["instances"]
        rules = self.registry["condition_rules"]
        forecast = candidate_slots(cases["SQI-0008"], rules)
        self.assertTrue({"sample-time", "release-time", "decision-origin", "evaluation-split"} <= forecast)
        algebra = candidate_slots(cases["SQI-0119"], rules)
        self.assertTrue({"pair-link", "sample-time", "transform-lineage"} <= algebra)
        self.assertFalse({"decision-origin", "independent-reference", "evaluation-split"} & algebra)
        self.assertIn("independent-reference", candidate_slots(cases["SQI-0118"], rules))

    def test_alternative_paths_have_scoped_dependencies(self):
        qp = self.registry["instances"]["SQI-0043"]
        self.assertNotIn("endpoint-observation", qp["core"])
        calculated, supplied = qp["alternatives"]["routes"]
        self.assertIn("product-mass-change", calculated["requires"])
        self.assertIn("working-volume", calculated["dependencies"]["cell-exposure"])
        self.assertNotIn("working-volume", supplied["requires"])
        calculated["dependencies"]["cell-exposure"].append("unknown-slot")
        try:
            with self.assertRaisesRegex(ValueError, "Invalid dependency"):
                check_alternatives(qp["alternatives"], self.registry["elements"])
        finally:
            calculated["dependencies"]["cell-exposure"].pop()

    def test_audit_uses_four_cases_per_objective_and_preserves_before_after(self):
        audit = self.registry["audit"]
        counts = Counter(case["objective_id"] for case in audit["cases"])
        self.assertEqual(counts, dict.fromkeys(counts, 4))
        self.assertEqual(len(counts), 10)
        self.assertGreater(audit["checkpoints_total"], audit["checkpoints_found_before"])
        self.assertGreater(audit["checkpoints_found_after"], audit["checkpoints_found_before"])
        self.assertTrue(all(case["discrepancy_or_uncertainty"] for case in audit["cases"]))

    def test_model_rankings_and_sample_schedule_comparisons_have_distinct_inputs(self):
        cases = self.registry["instances"]
        rules = self.registry["condition_rules"]
        predicted = candidate_slots(cases["SQI-0159"], rules)
        observed = candidate_slots(cases["SQI-0161"], rules)
        schedules = candidate_slots(cases["SQI-0239"], rules)
        self.assertIn("conditional-distribution", predicted)
        self.assertNotIn("endpoint-observation", predicted)
        self.assertTrue({"decision-cost", "endpoint-observation"} <= observed)
        self.assertTrue({"evaluation-split", "release-time", "endpoint-observation"} <= schedules)
        self.assertNotIn("conditional-distribution", schedules)

    def test_export_schema(self):
        schema = json.loads((DATA / "registry.schema.json").read_text(encoding="utf-8"))
        Draft202012Validator.check_schema(schema)
        Draft202012Validator(schema).validate(self.registry)

    def test_generated_handoff_matches_sources(self):
        self.assertEqual((DATA / "registry.json").read_text(encoding="utf-8"), registry_json(self.registry))
        self.assertEqual((DATA / "instance-index.md").read_text(encoding="utf-8"), instance_index(self.registry))

    def test_figure_support_deduplicates_canonical_questions(self):
        rows = {row[0]: row[1:] for row in support_rows(self.registry)}
        units = [row for row in self.registry["instances"].values()
                 if "unit-id" in candidate_slots(row, self.registry["condition_rules"])]
        self.assertEqual(rows["unit-id"][:2], (len({row["sq_id"] for row in units}), len(units)))
        self.assertLess(*rows["unit-id"][:2])
        self.assertTrue(all(sq <= sqi and core <= sq and conditional <= sq
                            for sq, sqi, core, conditional in rows.values()))
        self.assertNotIn("endpoint-observation", rows)
        self.assertNotIn("working-volume", rows)

    def test_pin_detects_catalog_drift_before_derivation(self):
        pin = json.loads((DATA / "input-pin.json").read_text(encoding="utf-8"))
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for path in pin["sha256"]:
                dest = root / path
                dest.parent.mkdir(exist_ok=True)
                dest.write_bytes((ROOT / path).read_bytes())
            target = root / "catalog/questions.yaml"
            target.write_bytes(target.read_bytes() + b"\n")
            with self.assertRaisesRegex(ValueError, "Frozen input changed: catalog/questions.yaml"):
                load_catalog(root, pin)


if __name__ == "__main__":
    unittest.main()
