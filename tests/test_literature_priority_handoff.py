import json
from math import fsum
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from export_literature_priority_handoff import OUTPUT, allocation, archived_dimensions, render_exports


class LiteraturePriorityHandoffTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.exports = render_exports()
        cls.evidence = json.loads(cls.exports["evidence.json"])
        cls.weights = json.loads(cls.exports["weights.json"])

    def test_exports_reproduce_byte_for_byte(self):
        for filename, content in self.exports.items():
            with self.subTest(filename=filename):
                self.assertEqual((OUTPUT / filename).read_bytes(), content.encode("utf-8"))

    def test_corpus_and_archive_remain_distinct(self):
        coverage = self.evidence["coverage"]
        self.assertEqual(coverage["canonical_sqs"], 221)
        self.assertEqual(coverage["eligible_sqis"], 285)
        self.assertEqual(coverage["complete_sqs"], 29)
        self.assertEqual(coverage["dimensions"], {"numeric": 764, "unknown": 341, "invalid_model_output": 0})
        views = self.evidence["prevalence"]
        self.assertEqual(views["primary"]["included_studies"], 308)
        self.assertEqual(views["possible_campaign_overlap"]["included_studies"], 307)
        self.assertEqual(views["unresolved_eligibility_denominator_only"]["included_studies"], 309)
        self.assertEqual(sum(count > 0 for count in views["primary"]["study_counts"]["sq"].values()), 72)
        self.assertTrue(any(row["observed_studies"] == 0 and row["dimensions"]["demand"]["value"] is not None
                            for row in self.evidence["sq"].values()))
        self.assertEqual(sum(bool(row["ineligible_archived_demand_sources"]) for row in self.evidence["sq"].values()), 39)
        self.assertEqual(views["plausible_ambiguous_parent"]["top_objectives_up_to_three_places_with_ties"],
                         ["explanation", "comparison", "state-estimation", "transfer"])
        self.assertFalse(any(views["plausible_ambiguous_parent"]["study_counts"]["sqi"].values()))

    def test_weights_conserve_each_parent_across_all_runs(self):
        def check(run):
            weights = run["weights"]
            self.assertEqual(weights["sq"].keys(), self.evidence["sq"].keys())
            self.assertAlmostEqual(fsum(weights["sq"].values()), 1)
            self.assertAlmostEqual(fsum(weights["objective"].values()), 1)
            for sq, row in self.evidence["sq"].items():
                self.assertAlmostEqual(
                    fsum(weights["sqi"][sqi] for sqi in row["eligible_sqis"])
                    + weights["unallocated_by_sq"].get(sq, 0),
                    weights["sq"][sq],
                )

        check(self.weights["uniform_sq"])
        self.assertEqual(set(self.weights["uniform_sq"]["weights"]["sq"].values()), {1 / 221})
        scenarios = self.weights["scenarios"]
        for scenario in scenarios.values():
            for run in (*scenario["unknown_score_sensitivity"].values(), *scenario["supported_range_sensitivity"].values()):
                check(run)
        for target, views in self.weights["stakeholder_interpolation"].items():
            self.assertEqual(views["0"]["unknown_score_sensitivity"], scenarios["balanced"]["unknown_score_sensitivity"])
            for view in views.values():
                for run in view["unknown_score_sensitivity"].values():
                    check(run)
            for fill, run in views["1"]["unknown_score_sensitivity"].items():
                self.assertAlmostEqual(run["score_sum"], scenarios[target]["unknown_score_sensitivity"][fill]["score_sum"])
        for scenario in self.weights["flagged_demand_as_unknown_sensitivity"].values():
            for run in scenario["unknown_score_sensitivity"].values():
                check(run)

    def test_unknown_and_invalid_have_separate_status(self):
        archive = {
            "questions_reviewed": 1, "dimensions_scored": 0,
            "rows": [{"sq_id": "SQ", "catalog_commit": "pin", "candidate_pmids": [],
                      "scores": {"unknown": {"value": None, "pmids": []},
                                 "invalid": {"value": None, "pmids": [], "status": "invalid_model_output"}}}],
        }
        scores, statuses = archived_dimensions(archive, "pin", {"SQ": {}}, ["unknown", "invalid"])
        self.assertEqual(statuses, {"numeric": 0, "unknown": 1, "invalid_model_output": 1})
        self.assertEqual(scores["SQ"]["invalid"]["bounds"], [0, 5])

    def test_zero_denominator_and_parent_without_eligible_siblings(self):
        objective = {"comparison": ["SQ"]}
        siblings = {"SQ": []}
        self.assertIsNone(allocation({"SQ": 0}, objective, siblings)["weights"])
        weights = allocation({"SQ": 1}, objective, siblings)["weights"]
        self.assertEqual(weights["sqi"], {})
        self.assertEqual(weights["unallocated_by_sq"], {"SQ": 1})
