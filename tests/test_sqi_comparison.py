from copy import deepcopy
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from check_sqi_siblings import report
from generate_review_packets import load_yaml
from sqi_comparison import compare


class SiblingComparisonTest(unittest.TestCase):
    def setUp(self):
        self.left = {"id": "SQI-9001", "question_id": "SQ-0001", "evaluation_id": "EVAL-9001",
                     "bindings": {"endpoint": "VCD", "comparator": "baseline", "window": [0, 5],
                                  "evidence_standard": "controlled fixture", "unit": "cells/mL"}}
        self.right = {**deepcopy(self.left), "id": "SQI-9002", "evaluation_id": "EVAL-9002"}
        self.left_eval = {"id": "EVAL-9001", "instance_id": "SQI-9001", "eligibility": "Complete runs",
                          "analysis_plan": "Compare run maxima", "expected_output": "Difference",
                          "metric": "Absolute error", "acceptance_criterion": "Error below tolerance",
                          "split_policy": "Grouped by run"}
        self.right_eval = {**self.left_eval, "id": "EVAL-9002", "instance_id": "SQI-9002"}

    def compare(self):
        return compare(self.left, self.right, self.left_eval, self.right_eval)

    def test_exact_and_differently_worded_structured_matches(self):
        self.assertEqual(self.compare()[0], "sqi-structured-match")
        self.left["question"] = "What is the peak viable-cell density?"
        self.right["question"] = "Find the maximum VCD in the run."
        bindings = self.right["bindings"]
        self.right["bindings"] = dict(reversed(list(bindings.items())))
        self.right_eval["analysis_plan"] = "Compare  run\nmaxima"
        rule, evidence = self.compare()
        self.assertEqual(rule, "sqi-structured-match")
        self.assertIn("bindings.window", evidence["matching_fields"])
        self.assertIn("evaluation.analysis_plan", evidence["matching_fields"])

    def test_same_bindings_with_differing_protocols_overlap(self):
        self.right_eval.update(eligibility="All runs", split_policy="Held-out campaign",
                               acceptance_criterion="Error below tighter tolerance")
        rule, evidence = self.compare()
        self.assertEqual(rule, "sqi-potential-overlap")
        self.assertEqual(evidence["different_fields"],
                         ["evaluation.acceptance_criterion", "evaluation.eligibility", "evaluation.split_policy"])

    def test_material_binding_differences_are_review_context(self):
        self.right["bindings"].update(comparator="independent control", window=[5, 10],
                                      evidence_standard="observational", unit="cells/ML")
        rule, evidence = self.compare()
        self.assertEqual(rule, "sqi-binding-differences")
        self.assertEqual(evidence["different_fields"],
                         ["bindings.comparator", "bindings.evidence_standard", "bindings.unit", "bindings.window"])

    def test_incomplete_and_incompatible_inputs(self):
        self.right["bindings"].update(window="0 to 5", comparator="TBD")
        self.right["bindings"].pop("endpoint")
        self.right_eval["split_policy"] = ""
        rule, evidence = self.compare()
        self.assertEqual(rule, "sqi-insufficient-comparison")
        self.assertEqual(evidence["unresolved_fields"], [
            {"field": "bindings.comparator", "reason": "missing-or-unsupported-value"},
            {"field": "bindings.endpoint", "reason": "absent-on-one-side"},
            {"field": "bindings.window", "reason": "incompatible-value-shape"},
            {"field": "evaluation.split_policy", "reason": "missing-or-unsupported-value"},
        ])
        self.right_eval["instance_id"] = "SQI-9999"
        self.assertIn({"field": "evaluation", "reason": "absent-on-one-side"},
                      self.compare()[1]["unresolved_fields"])

    def test_batch_compares_new_pairs_and_catalog_siblings_only(self):
        catalog = ROOT / "catalog"
        instances = load_yaml(catalog / "instances.yaml")
        evaluations = load_yaml(catalog / "evaluations.yaml")
        base_instance = next(row for row in instances["instances"] if row["id"] == "SQI-0001")
        base_evaluation = next(row for row in evaluations["evaluations"] if row["id"] == "EVAL-0001")
        batch_instances, batch_evaluations = [], []
        for number in (9001, 9002):
            sqi_id, eval_id = f"SQI-{number}", f"EVAL-{number}"
            batch_instances.append({**base_instance, "id": sqi_id, "evaluation_id": eval_id,
                                    "question": f"Different wording {number}"})
            batch_evaluations.append({**base_evaluation, "id": eval_id, "instance_id": sqi_id,
                                      "eligibility": "A different set of runs than the catalog design"})
        with TemporaryDirectory() as directory:
            batch = Path(directory)
            for name, document, rows in (
                ("instances", instances, batch_instances), ("evaluations", evaluations, batch_evaluations)
            ):
                (batch / f"{name}.yaml").write_text(yaml.safe_dump({**document, name: rows}), encoding="utf-8")
            result = report(catalog, batch)
        self.assertEqual(result["pairs_compared"], 3)
        self.assertEqual(
            {(row["record_id"], row["evidence"]["candidate_id"], row["rule"]) for row in result["findings"]},
            {("SQI-9001", "SQI-9002", "sqi-structured-match"),
             ("SQI-9001", "SQI-0001", "sqi-potential-overlap"),
             ("SQI-9002", "SQI-0001", "sqi-potential-overlap")},
        )


if __name__ == "__main__":
    unittest.main()
