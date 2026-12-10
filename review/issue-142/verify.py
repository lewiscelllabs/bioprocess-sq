"""Reconcile the #142 audit artifacts against the pinned Git objects."""

import csv
from collections import Counter, defaultdict
from pathlib import Path
import subprocess
import unittest

import yaml


AUDIT = Path(__file__).resolve().parent
ROOT = AUDIT.parents[1]
BASELINE = "85c9370693a47ee827177ceee2d72984b174a439"
MAIN_AT_PIN = "12e4fa7002d01c7d21dcbd0b9265c6be9e4afb03"


def catalog(revision, collection):
    contents = subprocess.check_output(
        ["git", "show", f"{revision}:catalog/{collection}.yaml"],
        cwd=ROOT,
        text=True,
    )
    return yaml.safe_load(contents)[collection]


def read_csv(name):
    with (AUDIT / name).open(newline="", encoding="utf-8") as artifact:
        return list(csv.DictReader(artifact))


class AuditReconciliation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.questions = catalog(BASELINE, "questions")
        cls.instances = catalog(BASELINE, "instances")
        cls.evaluations = catalog(BASELINE, "evaluations")
        cls.ledger = read_csv("sq-adequacy-ledger.csv")
        cls.gaps = read_csv("prioritized-gaps.csv")

    def test_each_canonical_sq_and_all_linked_records(self):
        instances_by_sq = defaultdict(list)
        for instance in self.instances:
            instances_by_sq[instance["question_id"]].append(instance)
        evaluations = {evaluation["id"]: evaluation for evaluation in self.evaluations}

        self.assertCountEqual([row["sq_id"] for row in self.ledger],
                              [sq["id"] for sq in self.questions])
        self.assertCountEqual([sqi for row in self.ledger for sqi in row["sqi_ids"].split("|")],
                              [sqi["id"] for sqi in self.instances])
        self.assertCountEqual([ev for row in self.ledger for ev in row["evaluation_ids"].split("|")],
                              [ev["id"] for ev in self.evaluations])
        rows = {row["sq_id"]: row for row in self.ledger}
        for sq in self.questions:
            with self.subTest(sq=sq["id"]):
                row = rows[sq["id"]]
                instances = instances_by_sq[sq["id"]]
                linked = [evaluations[i["evaluation_id"]] for i in instances]
                self.assertEqual([e["instance_id"] for e in linked], [i["id"] for i in instances])
                self.assertEqual(row["pattern_ids"].split("|"), sq["pattern_ids"])
                self.assertEqual(row["objective_id"], sq["objective_id"])
                self.assertEqual(row["scope"], sq["scope"])
                self.assertEqual(row["sqi_ids"].split("|"), [i["id"] for i in instances])
                self.assertEqual(row["evaluation_ids"].split("|"), [e["id"] for e in linked])
                self.assertEqual(row["evaluation_execution_status"].split("|"),
                                 [e["execution_status"] for e in linked])
                self.assertEqual(row["source_sq_review_status"], sq["review_status"])
                self.assertEqual(row["source_sqi_review_status"].split("|"),
                                 [i["review_status"] for i in instances])
                self.assertEqual(row["audit_review_status"], "advisory-maintainer-pending")
                self.assertTrue(row["scientific_rationale"].strip())
        self.assertEqual(Counter(e["execution_status"] for e in self.evaluations),
                         {"planned": 214, "executed-synthetic": 25})

    def test_gap_routes_priorities_and_backlinks(self):
        self.assertCountEqual([row["gap_ids"] for row in self.ledger if row["gap_ids"]],
                              [gap["gap_id"] for gap in self.gaps])
        gaps = {gap["gap_id"]: gap for gap in self.gaps}
        routes = {
            "sibling SQI": "sibling-scenario-missing",
            "separate canonical admission": "separate-canonical-intent-uncovered",
        }
        for row in self.ledger:
            with self.subTest(sq=row["sq_id"]):
                if not row["gap_ids"]:
                    self.assertEqual(row["adequacy_disposition"], "provisionally-adequate")
                    self.assertEqual(row["priority"], "routine")
                    continue

                gap = gaps[row["gap_ids"]]
                self.assertEqual(gap["parent_sq_id"], row["sq_id"])
                self.assertIn(gap["closest_sqi_id"], row["sqi_ids"].split("|"))
                self.assertEqual(gap["parent_pattern_ids"], row["pattern_ids"])
                self.assertEqual(row["priority"], gap["priority"])
                self.assertIn(gap["priority"], {"high", "medium"})
                self.assertIn(gap["pattern_gap"], {"no", "possible"})
                self.assertEqual(row["adequacy_disposition"], routes[gap["provisional_route"]])
                for field in ("proposed_context_and_target", "comparator_or_design",
                              "scientific_difference_and_importance", "uncertainty_and_alternatives"):
                    self.assertTrue(gap[field].strip())

    def test_main_to_baseline_record_delta(self):
        expected_additions = {
            "patterns": [f"SQP-{n:03}" for n in range(49, 51)],
            "questions": [f"SQ-{n:04}" for n in range(216, 218)],
            "instances": [f"SQI-{n:04}" for n in range(223, 240)],
            "evaluations": [f"EVAL-{n:04}" for n in range(223, 240)],
            "supporting": [],
        }
        for collection, added_ids in expected_additions.items():
            with self.subTest(collection=collection):
                before = {r["id"]: r for r in catalog(MAIN_AT_PIN, collection)}
                after = {r["id"]: r for r in catalog(BASELINE, collection)}
                self.assertCountEqual(after.keys() - before.keys(), added_ids)
                self.assertEqual({key: after[key] for key in before}, before)


if __name__ == "__main__":
    unittest.main(verbosity=2)
