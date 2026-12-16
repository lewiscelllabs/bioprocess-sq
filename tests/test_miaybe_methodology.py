"""Lean #37 logical model, representative harmonization and priority diagnostics."""
from copy import deepcopy
import os
from pathlib import Path
import sys
import unittest

from jsonschema import ValidationError

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from assess_miaybe_methodology import (  # noqa: E402
    compare_examples, knee, methodology_assessment, normalize_source,
    stable_float_values, validate_profile,
)
from assess_miaybe_proposal import PROPOSAL, load_proposal, read_json, verified_input  # noqa: E402
import json


class MiaybeMethodologyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.spec, _, _ = load_proposal()
        cls.profile = read_json(PROPOSAL / "semantic-profile.json")
        cls.demo = read_json(PROPOSAL / "harmonization-examples.json")
        offline = os.environ.get("MIAYBE_EVIDENCE_ROOT")
        cls.evidence_root = Path(offline) if offline else None
        cls.registry = json.loads(verified_input(cls.spec["source_pins"]["registry"], cls.evidence_root))
        cls.report = methodology_assessment(cls.evidence_root)

    def test_full_conceptual_population_not_new_fields(self):
        validate_profile(self.profile, self.spec, self.registry)
        self.assertEqual(len(self.profile["role_bindings"]), 66)
        self.assertEqual(len(self.profile["reporting_semantic_bindings"]), 11)
        self.assertEqual(sum(v["disposition"] == "baseline-or-unresolved-logical-role"
                             for v in self.profile["role_bindings"].values()), 50)
        profile = deepcopy(self.profile)
        del profile["role_bindings"]["endpoint-observation"]
        with self.assertRaisesRegex(ValueError, "All independent roles"):
            validate_profile(profile, self.spec, self.registry)

    def test_semantic_mappings_and_time_keep_source_grain(self):
        result = compare_examples(self.demo, self.profile)
        a, b = result["normalized_sources"]
        for key in ("o1", "o2", "o3"):
            x, y = a["observations"][key], b["observations"][key]
            self.assertEqual(x["canonical_value"], y["canonical_value"])
            self.assertNotEqual(x["identity"]["namespace"], y["identity"]["namespace"])
            self.assertEqual(x["sample_clock"]["hours"], y["sample_clock"]["hours"])
            self.assertNotEqual(x["release_clock"]["hours"], y["release_clock"]["hours"])
            self.assertIn("sample_source", y["sample_clock"])
        self.assertEqual(b["observations"]["o1"]["canonical_value"], 1000000)
        self.assertEqual(b["observations"]["o1"]["original"]["unit"], "cells/L")
        self.assertEqual(b["observations"]["o1"]["transform"]["scale"], "1/1000")
        self.assertEqual(a["contrast"]["level"], b["contrast"]["level"])
        self.assertNotEqual(a["contrast"]["local_group"], b["contrast"]["local_group"])

    def test_same_unit_different_measurand_and_basis_are_not_equivalent(self):
        source = deepcopy(self.demo["sources"][0])
        source["observations"][0]["analyte"] = "total-cells"  # same unit, wrong quantity
        with self.assertRaisesRegex(ValueError, "does not match"):
            normalize_source(source, self.profile)
        source = deepcopy(self.demo["sources"][1])
        source["mappings"][2]["source_unit"] = "mmol/L"  # no mass/molar conversion authorized
        source["observations"][2]["unit"] = "mmol/L"
        with self.assertRaisesRegex(ValueError, "incompatible"):
            normalize_source(source, self.profile)
        demo = deepcopy(self.demo)
        demo["sources"][1]["contrast"]["level"] = 8
        with self.assertRaisesRegex(ValueError, "explicit levels"):
            compare_examples(demo, self.profile)

    def test_clock_and_method_identity_are_not_guessed(self):
        source = deepcopy(self.demo["sources"][0])
        source["observations"][0]["release_time"]["value"] = 23
        with self.assertRaisesRegex(ValueError, "Release precedes"):
            normalize_source(source, self.profile)
        source = deepcopy(self.demo["sources"][0])
        source["sample"]["unit_ref"] = "unlinked"
        with self.assertRaisesRegex(ValueError, "wrong experimental unit"):
            normalize_source(source, self.profile)
        source = deepcopy(self.demo["sources"][0])
        source["material_use"]["recipe_ref"] = "lot"
        with self.assertRaisesRegex(ValueError, "wrong-grain"):
            normalize_source(source, self.profile)
        demo = deepcopy(self.demo)
        demo["sources"][1]["methods"][0]["revision"] = "2"
        with self.assertRaisesRegex(ValueError, "not semantically matched"):
            compare_examples(demo, self.profile)

    def test_missing_and_censored_values_preserve_state(self):
        source = deepcopy(self.demo["sources"][0])
        obs = source["observations"][0]
        obs["status"] = "unavailable"
        obs["reason"] = "example missing measurement"
        with self.assertRaises(ValidationError):  # no numeric substitute
            normalize_source(source, self.profile)
        del obs["value"]
        x = normalize_source(source, self.profile)["observations"]["o1"]
        self.assertIsNone(x["canonical_value"])
        self.assertEqual(x["status"], "unavailable")
        obs["status"] = "censored"
        obs["censor_limit"] = {"value": 5000, "qualifier": "<"}
        x = normalize_source(source, self.profile)["observations"]["o1"]
        self.assertIsNone(x["canonical_value"])
        self.assertEqual(x["original"]["censor_limit"]["value"], 5000)

    def test_diagnostics_preserve_population_and_no_verified_coverage(self):
        r = self.report
        self.assertEqual(stable_float_values(r), read_json(PROPOSAL / "methodology-assessment.json"))
        d = r["priority_diagnostics"]
        self.assertEqual((d["known"], d["unknown"], d["four_or_five"]), (764, 341, 562))
        self.assertEqual(d["score_frequencies"]["4"], 503)
        self.assertEqual(d["dimensions"]["economic_value"]["unknown"], 191)
        self.assertAlmostEqual(d["midpoint_composite_pearson_scientific_commercial"], .910039438979)
        self.assertEqual(r["denominators"]["catalog_sqi"], 286)
        self.assertEqual(r["denominators"]["priority_eligible_sqi"], 285)
        self.assertIsNone(r["denominators"]["verified_coverage"])
        k = r["descriptive_knees_on_accepted_curves"]
        self.assertEqual(k["field-count"]["uniform"]["any_instance"]["candidate_budgets"], [7])
        self.assertEqual(k["reporting-burden"]["uniform"]["any_instance"]["candidate_budgets"], [9])
        s = r["descriptive_knees_under_availability_sensitivity"]["endpoint_observation_unavailable"]
        self.assertEqual(s["field-count"]["any_instance"]["candidate_budgets"], [8])
        self.assertEqual(s["field-count"]["endpoint"]["any_sq"], 38)
        five = r["fixed_portfolio_cross_evaluation"][1]["candidate_projection"]
        self.assertAlmostEqual(five["uniform"]["weighted_any"], 138/221)
        self.assertLess(five["uniform"]["weighted_fractional"], five["uniform"]["weighted_any"])

    def test_no_forced_elbow_for_flat_or_linear_gain(self):
        points = [{"budget": n, "value": n} for n in range(5)]
        self.assertEqual(knee(points, "value")["candidate_budgets"], [])
        points = [{"budget": n, "value": 0} for n in range(5)]
        self.assertEqual(knee(points, "value")["candidate_budgets"], [])


if __name__ == "__main__":
    unittest.main()
