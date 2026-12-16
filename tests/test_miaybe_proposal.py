"""Proposal validation; no assertion of biological or official MIAYBE sufficiency."""
from copy import deepcopy
import os
from pathlib import Path
import sys
import unittest

from jsonschema import ValidationError

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from assess_miaybe_proposal import (  # noqa: E402
    PROPOSAL, assess, assess_example, load_proposal, read_json, validate_json,
    verified_input,
)


class MiaybeProposalTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.spec, cls.examples, cls.legacy = load_proposal()
        offline = os.environ.get("MIAYBE_EVIDENCE_ROOT")
        cls.evidence_root = Path(offline) if offline else None
        cls.assessment = assess(cls.spec, cls.examples, cls.legacy, cls.evidence_root)

    def test_reproducible_assessment_and_accepted_scope(self):
        self.assertEqual(self.assessment, read_json(PROPOSAL / "assessment.json"))
        d = self.assessment["denominators"]
        self.assertEqual((d["catalog_sq"], d["catalog_sqi"]), (221, 286))
        self.assertEqual(d["admitted_verified_complete_routes"], 0)
        self.assertIsNone(d["verified_only_coverage"])
        self.assertEqual(d["verified_count_unknown_sqi"], 286)
        self.assertEqual(len(self.assessment["field_role_dispositions"]), 16)
        self.assertEqual(len(self.assessment["non_field_role_dispositions"]), 50)
        self.assertEqual(len(self.spec["elements"]), 11)

    def test_projected_counts_and_burden_are_separate(self):
        row = self.assessment["portfolios"][1]
        self.assertEqual((row["role_count"], row["illustrative_role_burden"]), (5, 6))
        self.assertEqual(tuple(row["candidate_projection"][k] for k in
                               ("any_sq", "all_catalog_sq", "sqis")), (138, 116, 150))
        self.assertEqual(row["withhold_unresolved_or_conditional_routes"]["any_sq"], 124)
        self.assertEqual(self.assessment["portfolios"][4]["candidate_projection"]["any_sq"], 182)
        self.assertTrue(all(s["candidate_projection"]["any_sq"] < 138
                            for s in self.assessment["unavailable_role_sensitivity"]))
        self.assertTrue(all(s["shortlist"]["any_sq"] < 138
                            for s in self.assessment["unavailable_baseline_sensitivity"]))
        self.assertIsNone(self.assessment["legacy_comparison"]["coverage"])

    def test_example_burden_and_unresolved_are_not_compliance(self):
        cases = {x["id"]: x for x in self.assessment["examples"]}
        claims = cases["time-course-contrast"]["claim_counts"]
        self.assertEqual(claims["applicable_information_occurrences"], 18)
        self.assertEqual(claims["manual"], 0)
        self.assertEqual(claims["all_manual_if_every_provided_occurrence_reentered"], 18)
        self.assertEqual(cases["manual-fallback"]["claim_counts"]["manual"], 1)
        self.assertEqual(cases["single-unit-cross-section"]["claim_counts"]["not_applicable"], 6)
        unresolved = cases["unresolved-forecast"]
        self.assertEqual(unresolved["review"], "gaps")
        self.assertEqual({g["role"] for g in unresolved["gaps"]}, {"release-time", "clone-id", "method-id"})

    def test_missing_required_or_inapplicable_value_rejected(self):
        case = deepcopy(self.examples[0])
        del case["records"][0]["elements"]["MIAYBE-P001"]
        with self.assertRaisesRegex(ValueError, "explicit gap"):
            assess_example(case, self.spec)
        case = deepcopy(self.examples[1])
        case["records"][1]["elements"]["MIAYBE-P002"] = self.examples[0]["records"][3]["elements"]["MIAYBE-P002"]
        with self.assertRaisesRegex(ValueError, "inapplicable"):
            assess_example(case, self.spec)

    def test_clocks_and_unit_links_cannot_be_fabricated(self):
        case = deepcopy(self.examples[0])
        case["records"][3]["unit_ref"] = "not-a-unit"
        with self.assertRaisesRegex(ValueError, "unit reference"):
            assess_example(case, self.spec)
        case = deepcopy(self.examples[0])
        case["records"][3]["elements"]["MIAYBE-P003"]["value"]["clock_id"] = "missing-clock"
        with self.assertRaisesRegex(ValueError, "nonexistent clock"):
            assess_example(case, self.spec)
        case = deepcopy(self.examples[0])
        case["records"][3]["elements"]["MIAYBE-P007"]["value"]["elapsed"] = 23
        with self.assertRaisesRegex(ValueError, "Release time precedes"):
            assess_example(case, self.spec)

    def test_release_evidence_optional_for_retrospective_claims(self):
        case = deepcopy(self.examples[0])
        obs = case["records"][3]
        obs["context"]["prospective_use"] = False
        report = assess_example(case, self.spec)
        self.assertEqual(report["review"], "complete")
        self.assertEqual(report["claim_counts"]["applicable_information_occurrences"], 17)
        obs["elements"]["MIAYBE-P007"] = {"status": "unknown", "reason": "no release log"}
        self.assertEqual(assess_example(case, self.spec)["review"], "complete")
        del obs["elements"]["MIAYBE-P007"]
        self.assertEqual(assess_example(case, self.spec)["review"], "complete")
        obs["context"]["prospective_use"] = True
        report = assess_example(case, self.spec)
        self.assertEqual(report["review"], "gaps")
        self.assertIn({"record": obs["id"], "role": "release-time", "reason": "release metadata absent"},
                      report["gaps"])

    def test_unaligned_release_clock_is_not_a_retrospective_gap(self):
        case = deepcopy(self.examples[0])
        obs = case["records"][3]
        clock = deepcopy(next(r for r in case["records"] if r["entity"] == "clock"))
        clock["id"] = "other-clock"
        clock["elements"]["MIAYBE-P004"]["value"]["clock_id"] = "other-clock"
        clock["elements"]["MIAYBE-P004"]["value"]["event"] = "different actual event"
        case["records"].append(clock)
        obs["elements"]["MIAYBE-P007"]["value"]["clock_id"] = "other-clock"
        self.assertIn({"record": obs["id"], "role": "release-time",
                       "reason": "sample and release clocks need alignment"},
                      assess_example(case, self.spec)["gaps"])
        obs["context"]["prospective_use"] = False
        self.assertEqual(assess_example(case, self.spec)["review"], "complete")

    def test_bad_type_and_derived_provenance_rejected(self):
        case = deepcopy(self.examples[0])
        value = case["records"][3]["elements"]["MIAYBE-P003"]
        value["value"]["elapsed"] = "twenty-four"
        with self.assertRaises(ValidationError):
            assess_example(case, self.spec)
        case = deepcopy(self.examples[0])
        del case["records"][3]["elements"]["MIAYBE-P003"]["provenance"]["inputs"]
        with self.assertRaises(ValidationError):
            validate_json({"version": self.spec["version"], "examples": [case]},
                          read_json(PROPOSAL / "examples.schema.json"))

    def test_pin_digest_mismatch_rejected(self):
        pin = {**self.spec["source_pins"]["registry"], "sha256": "0" * 64}
        with self.assertRaisesRegex(ValueError, "Digest mismatch"):
            verified_input(pin, self.evidence_root)


if __name__ == "__main__":
    unittest.main()
