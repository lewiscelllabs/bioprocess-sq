"""V1 reporting closeout tests; separate from frozen P4's test_miaybe*.py count."""
from copy import deepcopy
import sys
from pathlib import Path
import unittest

from jsonschema import ValidationError

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from check_reporting_specification import (
    load_provisional, validate_roles, validate_evidence, verify_pins,
)
from check_miaybe_interface import assess_claim, load_interface
from assess_miaybe_proposal import PROPOSAL, ROOT, read_json
from assess_miaybe_methodology import normalize_source, prospective_timing_eligible, numeric_retrospective_candidate


class ReportingSpecificationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.spec, cls.contract, cls.definitions, cls.examples = load_provisional()
        cls.interface, cls.base = load_interface()
        d = ROOT / "review/terroir"
        cls.audit, cls.integrated, cls.feedback, cls.core = (read_json(d / f) for f in (
            "final-assessment.json", "integrated-results.json", "integrated-feedback.json", "core-contract.json"))
        cls.assessment = read_json(PROPOSAL / "assessment.json")
        cls.method = read_json(PROPOSAL / "methodology-assessment.json")

    def example(self, id_):
        return deepcopy(next(x for x in self.examples if x["id"] == id_))

    def test_all_24_cases_replay_with_refined_gates(self):
        self.assertEqual(len(self.examples), 24)
        for example in self.examples:
            with self.subTest(id=example["id"]):
                self.assertEqual(assess_claim(example, self.contract, self.definitions), example["expected"])

    def test_no_new_universal_or_manual_obligations(self):
        self.assertEqual(len(self.spec["elements"]), 11)
        self.assertEqual(self.spec["policy"]["universal_mandatory_roles"], [])
        self.assertEqual(self.spec["policy"]["mandatory_manual_roles"], [])
        self.assertFalse(self.spec["policy"]["additional_human_adjudication_required_for_v1_closeout"])
        self.assertFalse(self.spec["policy"]["new_experimental_measurements_required_for_v1"])
        for new, old in zip(self.spec["elements"], self.base["elements"]):
            self.assertEqual((new["id"], new["required_when"], new["value_schema"]),
                             (old["id"], old["required_when"], old["value_schema"]))
            self.assertFalse(new["v1_assessment"]["manual_necessity_demonstrated"])
        self.assertTrue(all(x["v1_assessment"]["scope_status"] == "untested" for x in self.spec["elements"][7:]))
        self.assertTrue(all(x["v1_assessment"]["observed_acquisition_pathways"] == [] for x in self.spec["elements"][7:]))

    def test_semantic_refinement_cannot_be_bypassed_by_old_claim(self):
        old = deepcopy(next(x for x in self.interface["examples"] if x["id"] == "example-method-id"))
        with self.assertRaisesRegex(ValueError, "exactly"):
            assess_claim(old, self.contract, self.definitions)
        self.assertEqual(assess_claim(self.example("method-label-not-sop"), self.contract, self.definitions),
                         "unresolved-evidence")
        self.assertEqual(assess_claim(self.example("aggregate-not-delivered-exposure"), self.contract, self.definitions),
                         "rejected-evidence")
        self.assertEqual(assess_claim(self.example("missing-unit-not-dimensionless"), self.contract, self.definitions),
                         "rejected-evidence")

    def test_manual_fallback_and_external_linkage_remain_conditional(self):
        for case, outcome in (("manual-reentry-not-justified", "manual-fallback-unjustified"),
                              ("manual-fallback-premature", "unresolved-alternatives"),
                              ("blocked-external-reference", "unresolved-evidence")):
            self.assertEqual(assess_claim(self.example(case), self.contract, self.definitions), outcome)

    def test_release_reporting_does_not_authorize_prospective_use(self):
        self.assertEqual(assess_claim(self.example("unknown-release-prospective"), self.contract, self.definitions),
                         "unresolved-value")
        self.assertEqual(assess_claim(self.example("unknown-release-retrospective"), self.contract, self.definitions),
                         "not-applicable")
        self.assertEqual(assess_claim(self.example("release-clock-not-aligned"), self.contract, self.definitions),
                         "unresolved-evidence")
        # The historical #269 semantic gate—not reporting conformance—checks cutoff.
        profile = read_json(PROPOSAL / "semantic-profile.json")
        demo = read_json(PROPOSAL / "harmonization-examples.json")
        source = deepcopy(demo["sources"][1])
        obs = normalize_source(source, profile)["observations"]["o1"]
        self.assertTrue(numeric_retrospective_candidate(obs))
        self.assertFalse(prospective_timing_eligible(obs, decision_clock=obs["sample_clock"]["identity"], decision_hours=25))
        del source["observations"][0]["release_time"]
        unknown = normalize_source(source, profile)["observations"]["o1"]
        self.assertTrue(numeric_retrospective_candidate(unknown))
        self.assertFalse(prospective_timing_eligible(unknown, decision_clock=unknown["sample_clock"]["identity"], decision_hours=1000))

    def test_immutable_projections_and_one_demonstrated_pair(self):
        p = self.spec["evidence"]["projected"]
        self.assertEqual((p["field_count_knee"], p["illustrative_burden_knee"]), (7, 9))
        self.assertIsNone(p["portfolio_verified_coverage"])
        b = self.spec["evidence"]["biological"]
        self.assertEqual((b["replayed_pairs"], b["eligible_pairs"], b["unreplayed_pairs"]), (1, 12, 11))
        self.assertEqual((b["metrics"]["matched"], b["metrics"]["compared"]), (12, 12))
        self.assertEqual(self.spec["evidence"]["fixtures"]["verified_catalog_sqis"], [])
        self.assertEqual(self.spec["evidence"]["structural"]["scoped_preservation"],
                         {"scoped-evidence-only": 24, "untested": 42})

    def test_mutated_metrics_and_role_evidence_rejected(self):
        for field, value in [("replayed_pairs", 12), ("qualified_biological_substitutions", 1)]:
            s = deepcopy(self.spec)
            s["evidence"]["biological"][field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                validate_evidence(s, self.audit, self.integrated, self.feedback, self.assessment, self.method)
        s = deepcopy(self.spec)
        s["elements"][-1]["v1_assessment"]["biological_evidence"] = "route-component-supported"
        with self.assertRaisesRegex(ValueError, "overstated"):
            validate_roles(s, self.base, self.interface, self.integrated, self.feedback, self.core)
        s = deepcopy(self.spec)
        s["elements"][0]["required_when"] = {"flag":"always-manual"}
        with self.assertRaises((ValueError, ValidationError)):
            validate_roles(s, self.base, self.interface, self.integrated, self.feedback, self.core)

    def test_changed_historical_pin_fails(self):
        s = deepcopy(self.spec)
        s["source_pins"]["review/miaybe-proposal/assessment.json"]["sha256"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "Pinned input changed"):
            verify_pins(s)


if __name__ == "__main__":
    unittest.main()
