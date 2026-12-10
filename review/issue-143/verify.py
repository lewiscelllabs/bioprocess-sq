"""Check provenance, pinned catalog references, and decision-package consistency."""

import csv
import io
import re
import subprocess
import unittest
from collections import Counter
from pathlib import Path

import yaml


PACKAGE = Path(__file__).resolve().parent
ROOT = PACKAGE.parents[1]
AUDIT = "f6b1105b11e2130a06a3dfd1570d08e8d36e8bca"
INPUT = "85c9370693a47ee827177ceee2d72984b174a439"
BRANCH_BASE = "4c29d37a3047e5249f040b0df658ec33b7c1dec1"
AUDIT_GAPS = "review/issue-142/prioritized-gaps.csv"
REPO_WEB = "https://github.com/lewiscelllabs/bioprocess-sq"


def git_file(revision, path):
    return subprocess.check_output(
        ["git", "show", f"{revision}:{path}"], cwd=ROOT, encoding="utf-8"
    )


def read_catalog(revision, name):
    records = yaml.safe_load(git_file(revision, f"catalog/{name}.yaml"))[name]
    return {record["id"]: record for record in records}


class DecisionPackage(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with (PACKAGE / "gap-dispositions.csv").open(encoding="utf-8", newline="") as handle:
            cls.rows = list(csv.DictReader(handle))
        cls.gaps = list(csv.DictReader(io.StringIO(git_file(AUDIT, AUDIT_GAPS))))
        cls.catalog = {
            name: read_catalog(INPUT, name)
            for name in ("questions", "instances", "patterns", "evaluations")
        }

    def test_each_source_gap_once_with_traceable_provenance(self):
        self.assertCountEqual([row["gap_id"] for row in self.rows],
                              [gap["gap_id"] for gap in self.gaps])
        by_id = {row["gap_id"]: row for row in self.rows}
        for line, gap in enumerate(self.gaps, start=2):
            with self.subTest(gap=gap["gap_id"]):
                row = by_id[gap["gap_id"]]
                self.assertEqual(row["source_reference"], f"{REPO_WEB}/blob/{AUDIT}/{AUDIT_GAPS}#L{line}")
                for field, source in (
                    ("audit_route", "provisional_route"), ("audit_pattern_gap", "pattern_gap"),
                    ("priority", "priority"), ("anchor_sq_id", "parent_sq_id"),
                    ("anchor_sqi_id", "closest_sqi_id"), ("literature_reference", "evidence_reference"),
                ):
                    self.assertEqual(row[field], gap[source])
                self.assertTrue(set(gap["parent_pattern_ids"].split("|"))
                                <= set(row["patterns_considered"].split()))
                self.assertEqual(row["review_status"], "advisory-maintainer-pending")
                self.assertTrue(row["scientific_rationale"].strip())
                self.assertTrue(row["step3_handoff_or_open_question"].strip())

    def test_existing_references_and_sibling_routes_match_catalog(self):
        questions = self.catalog["questions"]
        instances = self.catalog["instances"]
        patterns = self.catalog["patterns"]
        evaluations = self.catalog["evaluations"]
        main = read_catalog(BRANCH_BASE, "questions")
        dependencies = set()
        for row in self.rows:
            with self.subTest(gap=row["gap_id"]):
                anchor = instances[row["anchor_sqi_id"]]
                self.assertEqual(anchor["question_id"], row["anchor_sq_id"])
                self.assertEqual(evaluations[anchor["evaluation_id"]]["instance_id"], anchor["id"])
                considered = set(row["patterns_considered"].split())
                self.assertTrue(considered and considered <= patterns.keys())
                self.assertTrue(set(row["other_records_considered"].split())
                                <= questions.keys() | instances.keys())
                selected = row["pattern_to_use_or_propose"]
                destination = row["destination_sq"]
                if row["decision"] == "reuse-sibling":
                    self.assertIn(selected, questions[destination]["pattern_ids"])
                    if destination not in main:
                        dependencies.add(row["gap_id"])
                elif row["decision"] == "admit-sq-reuse":
                    self.assertIn(selected, considered)
                    self.assertEqual(destination, "new SQ")
                elif row["decision"] == "admit-sq-new-sqp":
                    self.assertTrue(selected.startswith("proposed: "))
                    self.assertEqual(destination, "new SQ")
                else:
                    self.assertEqual(row["decision"], "defer")
                    self.assertEqual(destination, "unresolved")
                    self.assertEqual(selected, "none selected")
        self.assertEqual(dependencies, {"GAP-142-0216"})

    def test_catalog_delta_from_branch_base(self):
        additions = {
            "patterns": {f"SQP-{n:03}" for n in range(49, 51)},
            "questions": {f"SQ-{n:04}" for n in range(216, 218)},
            "instances": {f"SQI-{n:04}" for n in range(223, 240)},
            "evaluations": {f"EVAL-{n:04}" for n in range(223, 240)},
            "objectives": set(),
            "domains": set(),
            "supporting": set(),
        }
        for name, added in additions.items():
            with self.subTest(collection=name):
                before = read_catalog(BRANCH_BASE, name)
                after = read_catalog(INPUT, name)
                self.assertEqual(after.keys() - before.keys(), added)
                self.assertEqual({key: after[key] for key in before}, before)

    def test_summary_counts_and_pattern_briefs(self):
        readme = (PACKAGE / "README.md").read_text(encoding="utf-8")
        briefs = (PACKAGE / "pattern-proposals.md").read_text(encoding="utf-8")
        groups = {
            "Sibling SQI": [row for row in self.rows if row["audit_route"] == "sibling SQI"],
            "Separate canonical admission": [row for row in self.rows
                                             if row["audit_route"] == "separate canonical admission"],
            "**Total**": self.rows,
            "High priority": [row for row in self.rows if row["priority"] == "high"],
            "Medium priority": [row for row in self.rows if row["priority"] == "medium"],
        }
        decisions = ("reuse-sibling", "admit-sq-reuse", "admit-sq-new-sqp", "defer")
        for label, rows in groups.items():
            with self.subTest(label=label):
                counts = Counter(row["decision"] for row in rows)
                cells = [str(counts[decision]) for decision in decisions] + [str(len(rows))]
                if label == "**Total**":
                    cells = [f"**{cell}**" for cell in cells]
                self.assertIn("| " + " | ".join([label, *cells]) + " |", readme)
        sections = re.split(r"^## ", briefs, flags=re.MULTILINE)[1:]
        by_name = {section.splitlines()[0]: section for section in sections}
        proposals = {
            row["pattern_to_use_or_propose"].removeprefix("proposed: "): row["gap_id"]
            for row in self.rows if row["decision"] == "admit-sq-new-sqp"
        }
        self.assertCountEqual([section.splitlines()[0] for section in sections], proposals)
        for name, gap in proposals.items():
            with self.subTest(proposal=name):
                section = by_name[name]
                self.assertIn(gap, section)
                for heading in ("Template", "Proposed canonical SQ.", "Exemplar SQI.",
                                "Expected evidence.", "Compatibility."):
                    self.assertIn(f"**{heading}**", section)
                template_slots = re.findall(r"\{([a-z_]+)\}", section)
                defined_slots = re.findall(r"^\| `([a-z_]+)` \|", section, re.MULTILINE)
                self.assertCountEqual(template_slots, defined_slots)
                self.assertTrue(template_slots)


if __name__ == "__main__":
    unittest.main(verbosity=2)
