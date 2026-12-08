import copy
import unittest

import yaml

from scripts.literature_priorities import PILOT, build_report, summarize


class LiteraturePrioritiesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.protocol = yaml.safe_load((PILOT / "protocol.yaml").read_text())
        cls.evidence = yaml.safe_load((PILOT / "evidence.yaml").read_text())

    def test_pilot_retains_uncertainty_and_conserves_weight(self):
        report = build_report(self.protocol, self.evidence)
        self.assertEqual(report["prevalence"]["primary"]["included_studies"], 5)
        self.assertEqual(report["mapping_status_counts"], {"matched": 2, "ambiguous": 1, "unmatched": 2})
        self.assertEqual(report["weights"]["balanced"]["score_bounds"]["SQ-0110"], [10, 85])
        self.assertEqual(report["weights"]["balanced"]["complete_scores"], {})
        uniform = report["weights"]["uniform_sq"]
        self.assertAlmostEqual(sum(uniform["sqi"].values()), 1)
        self.assertAlmostEqual(sum(uniform["objective"].values()), 1)
        self.assertAlmostEqual(uniform["sqi"]["SQI-0013"] * 3, uniform["sq"]["SQ-0124"])

    def test_study_counts_once_per_objective_despite_multiple_intents(self):
        questions = {key: {"objective_id": "comparison", "domain_ids": ["growth"]} for key in ("a", "b")}
        intents = [{"status": "matched", "sq": key} for key in ("a", "a", "b")]
        report = summarize({"study": intents}, questions, {}, ["comparison"], ["growth"])
        self.assertEqual(report["study_counts"]["objective"], {"comparison": 1})
        self.assertEqual(report["study_counts"]["sq"], {"a": 1, "b": 1})

    def test_rejects_instance_of_different_parent(self):
        evidence = copy.deepcopy(self.evidence)
        evidence["records"][25065633]["intents"][0]["sqis"] = ["SQI-0099"]
        with self.assertRaisesRegex(ValueError, "does not belong"):
            build_report(self.protocol, evidence)
