from collections import defaultdict
import csv
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

import yaml

from scripts.generate_catalog_summary import build_summary, build_instance_index


ROOT = Path(__file__).resolve().parents[1]


class InstanceCoverageTests(unittest.TestCase):
    def test_multiple_children_generate_complete_index(self):
        catalog = ROOT / "catalog"
        rows = list(csv.DictReader(build_instance_index(catalog).splitlines(), delimiter="\t"))
        records = yaml.safe_load((catalog / "instances.yaml").read_text())["instances"]
        self.assertCountEqual([row["SQI"] for row in rows], [row["id"] for row in records])
        forecast = [row for row in rows if row["SQ"] == "SQ-0124"]
        self.assertGreaterEqual(len(forecast), 3)
        self.assertIn("executed-synthetic", {row["Evaluation execution status"] for row in forecast})
        self.assertIn("planned", {row["Evaluation execution status"] for row in forecast})
        self.assertIn("2–5 (", build_summary(catalog))

    def test_plan_covers_current_parents_and_tranche_links(self):
        catalog = ROOT / "catalog"
        questions = yaml.safe_load((catalog / "questions.yaml").read_text())["questions"]
        instances = yaml.safe_load((catalog / "instances.yaml").read_text())["instances"]
        plan = yaml.safe_load((ROOT / "review/instance_coverage_plan.yaml").read_text())["questions"]
        self.assertEqual(set(plan), {question["id"] for question in questions})
        by_id = {instance["id"]: instance for instance in instances}
        by_parent = defaultdict(list)
        for instance in instances:
            by_parent[instance["question_id"]].append(instance["id"])
        for parent, entry in plan.items():
            tranche = entry.get("tranche", [])
            represented = entry["existing_instance_ids"] + [candidate["instance_id"] for candidate in tranche]
            self.assertCountEqual(represented, by_parent[parent], parent)
            for candidate in tranche:
                instance = by_id[candidate["instance_id"]]
                self.assertEqual(instance["bindings"], candidate["bindings"])
                self.assertEqual(instance["evaluation_id"], candidate["evaluation_id"])
                self.assertEqual(instance["design_status"], "protocol-only")

    def test_admitted_ammonia_forecast_is_a_distinct_sibling(self):
        result = subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "check_sqi_siblings.py")],
            cwd=ROOT, check=True, capture_output=True, text=True,
        )
        report = json.loads(result.stdout)
        matches = [
            finding for finding in report["findings"]
            if "SQI-0282" in {finding["record_id"], finding["evidence"]["candidate_id"]}
        ]
        for finding in matches:
            self.assertEqual(finding["rule"], "sqi-insufficient-comparison", finding)
        comparisons = matches + [
            pair for pair in report["binding_differences"]
            if "SQI-0282" in {pair["record_id"], pair["candidate_id"]}
        ]
        self.assertTrue(comparisons)
        print("Admission #152 sibling comparisons:", comparisons)

    def test_weighted_clone_equivalence_has_a_reciprocal_planned_evaluation(self):
        catalog = ROOT / "catalog"
        instances = yaml.safe_load((catalog / "instances.yaml").read_text())["instances"]
        evaluations = yaml.safe_load((catalog / "evaluations.yaml").read_text())["evaluations"]
        weighted = next(instance for instance in instances if instance["id"] == "SQI-0286")
        same_clone = next(instance for instance in instances if instance["id"] == "SQI-0223")
        evaluation = next(plan for plan in evaluations if plan["id"] == weighted["evaluation_id"])

        self.assertEqual(weighted["question_id"], same_clone["question_id"])
        self.assertEqual(weighted["pattern_ids"], same_clone["pattern_ids"])
        weights = weighted["bindings"]["clone_weights"]
        self.assertGreater(len(weights), 1)
        self.assertTrue(all(weight > 0 for weight in weights.values()))
        self.assertAlmostEqual(sum(weights.values()), 1.0)
        self.assertEqual(weighted["design_status"], "protocol-only")
        self.assertEqual(evaluation["instance_id"], weighted["id"])
        self.assertEqual(evaluation["execution_status"], "planned")
        self.assertIsNone(evaluation["dataset_ref"])
        self.assertIsNone(evaluation["oracle"])

    def test_validator_accepts_distinct_siblings_and_checks_links(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for directory in ("catalog", "schemas", "review", "synthetic"):
                shutil.copytree(ROOT / directory, root / directory)
            script = root / "scripts" / "validate_catalog.py"
            script.parent.mkdir()
            for name in (script.name, "catalog_yaml.py"):
                shutil.copy(ROOT / "scripts" / name, script.parent / name)
            path = root / "catalog" / "instances.yaml"
            original = path.read_text()
            cases = [
                (None, None, None),
                ("id", "SQI-0001", "Duplicate ID"),
                ("question_id", "SQ-9999", "unknown parent"),
                ("pattern_ids", ["SQP-999"], "pattern outside parent"),
                ("evaluation_id", "EVAL-0001", "broken evaluation link"),
                ("bindings", None, "Review duplicate scientific bindings"),
            ]
            for key, value, expected in cases:
                with self.subTest(field=key):
                    document = yaml.safe_load(original)
                    rows = document["instances"]
                    variant = next(row for row in rows if row["id"] == "SQI-0215")
                    if key == "bindings":
                        baseline = next(row for row in rows if row["id"] == "SQI-0013")
                        value = dict(reversed(list(baseline["bindings"].items())))
                        value["mode"] = "  FED-BATCH "
                    if key is not None:
                        variant[key] = value
                    path.write_text(yaml.safe_dump(document, sort_keys=False))
                    result = subprocess.run([sys.executable, str(script)], capture_output=True, text=True)
                    self.assertEqual(result.returncode == 0, key in (None, "bindings"), result.stderr)
                    if expected:
                        self.assertIn(expected, result.stdout + result.stderr)
