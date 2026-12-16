"""Scoped reporting interface tests: no scientific or warehouse acceptance claim."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

from jsonschema import ValidationError

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from check_miaybe_interface import load_interface, assess_claim, validate_contract
from assess_miaybe_proposal import PROPOSAL, read_json


class MiaybeInterfaceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.contract, cls.spec = load_interface()

    def case(self, id_):
        return deepcopy(next(x for x in self.contract["examples"] if x["id"] == id_))

    def test_all_examples_and_preserved_scope(self):
        self.assertEqual(len(self.contract["elements"]), 11)
        self.assertEqual({x["proposal_id"] for x in self.contract["elements"]},
                         {e["id"] for e in self.spec["elements"]})
        self.assertEqual(self.contract["status"], "provisional-awaiting-terroir-executable-validation")
        satisfied = set()
        for x in self.contract["examples"]:
            with self.subTest(example=x["id"]):
                self.assertEqual(assess_claim(x, self.contract, self.spec), x["expected"])
                if x["expected"] == "candidate-satisfied":
                    satisfied.add(x["pathway"])
        self.assertEqual(satisfied, set(self.contract["pathways"]))

    def test_mismatched_role_grain_or_condition_is_rejected(self):
        for k, bad in (("entity", "sample"), ("required_when", {"always": True}),
                       ("registry_role", "endpoint-observation"), ("logical_entity", "sample")):
            c = deepcopy(self.contract)
            row = next(e for e in c["elements"] if e["proposal_id"] == "MIAYBE-P002")
            row[k] = bad
            with self.subTest(key=k), self.assertRaises(ValueError):
                validate_contract(c, self.spec, read_json(PROPOSAL / "semantic-profile.json"))
        x = self.case("example-measurement-unit")
        x["target"]["entity"] = "sample"
        with self.assertRaisesRegex(ValueError, "wrong grain"):
            assess_claim(x, self.contract, self.spec)

    def test_typed_value_does_not_substitute_for_semantic_evidence(self):
        x = self.case("example-measurement-unit")
        x["value"]["code"] = 1
        with self.assertRaises(ValidationError):
            assess_claim(x, self.contract, self.spec)
        x = self.case("example-measurement-unit")
        x["checks"]["quantity_basis"] = {"state": "contradicted", "evidence_ref": "example:wrong analyte"}
        self.assertEqual(assess_claim(x, self.contract, self.spec), "rejected-evidence")
        del x["checks"]["quantity_basis"]
        with self.assertRaisesRegex(ValueError, "exactly"):
            assess_claim(x, self.contract, self.spec)
        x = self.case("example-measurement-unit")
        del x["checks"]["semantic_match"]["evidence_ref"]
        with self.assertRaises(ValidationError):
            assess_claim(x, self.contract, self.spec)

    def test_automatic_and_derivation_require_versioned_input_and_qualification(self):
        for case in ("example-unit-id", "example-sample-time"):
            x = self.case(case)
            del x["transform"]["revision"]
            with self.subTest(example=case), self.assertRaises(ValidationError):
                assess_claim(x, self.contract, self.spec)
        x = self.case("example-sample-time")
        x["transform"]["inputs"] = []
        with self.assertRaises(ValidationError):
            assess_claim(x, self.contract, self.spec)
        x = self.case("example-sample-time")
        x["checks"]["dependencies_complete"] = {"state": "unresolved", "reason": "no actual clock anchor"}
        self.assertEqual(assess_claim(x, self.contract, self.spec), "unresolved-evidence")
        self.assertEqual(assess_claim(self.case("rejected-nominal-schedule"), self.contract, self.spec),
                         "rejected-evidence")

    def test_external_no_identifier_only_acceptance(self):
        x = self.case("example-method-id")
        x["checks"]["external_resolvable"] = {"state": "unresolved", "reason": "access pending"}
        self.assertEqual(assess_claim(x, self.contract, self.spec), "unresolved-evidence")
        x = self.case("example-method-id")
        del x["source"]["revision"]
        with self.assertRaises(ValidationError):
            assess_claim(x, self.contract, self.spec)
        x = self.case("example-recipe-id")
        x["checks"]["external_role_binding"] = {"state": "contradicted", "evidence_ref": "example:not used"}
        self.assertEqual(assess_claim(x, self.contract, self.spec), "rejected-evidence")

    def test_manual_fallback_requires_resolved_alternatives(self):
        x = self.case("example-time-origin")
        self.assertEqual(assess_claim(x, self.contract, self.spec), "candidate-satisfied")
        x["alternatives"]["automatic"] = {"state": "unresolved", "reason": "log unchecked"}
        self.assertEqual(assess_claim(x, self.contract, self.spec), "unresolved-alternatives")
        x["alternatives"]["existing"] = {"state": "available-qualified", "reason": "already reported",
                                          "evidence_ref": "example:source inventory"}
        self.assertEqual(assess_claim(x, self.contract, self.spec), "manual-fallback-unjustified")
        del x["alternatives"]["external"]
        with self.assertRaises(ValidationError):
            assess_claim(x, self.contract, self.spec)
        x = self.case("example-time-origin")
        del x["alternatives"]["derived"]["evidence_ref"]
        with self.assertRaises(ValidationError):
            assess_claim(x, self.contract, self.spec)

    def test_applicability_and_value_are_distinct_from_manual_obligation(self):
        x = self.case("example-culture-mode")
        x["context"]["mode_relevant"] = None
        self.assertEqual(assess_claim(x, self.contract, self.spec), "unresolved-applicability")
        x["context"]["mode_relevant"] = False
        self.assertEqual(assess_claim(x, self.contract, self.spec), "not-applicable")
        x["context"] = {}
        with self.assertRaisesRegex(ValueError, "applicability"):
            assess_claim(x, self.contract, self.spec)

    def test_release_is_only_reporting_candidate_not_forecast_eligibility(self):
        self.assertEqual(assess_claim(self.case("unknown-release-prospective"), self.contract, self.spec),
                         "unresolved-value")
        self.assertEqual(assess_claim(self.case("unknown-release-retrospective"), self.contract, self.spec),
                         "not-applicable")
        x = self.case("example-release-time")
        missing_version = deepcopy(x)
        del missing_version["target"]["record_version"]
        with self.assertRaises(ValidationError):
            assess_claim(missing_version, self.contract, self.spec)
        self.assertEqual(x["value"]["elapsed"], 30)
        # A known late release is good reporting, not a timely prospective predictor.
        # The existing #269 timing gate—not this interface—decides use at a cutoff.
        self.assertEqual(assess_claim(x, self.contract, self.spec), "candidate-satisfied")
        self.assertNotIn("scientific_outcome", x)

    def test_missing_value_cannot_be_supplied_by_unsupported_manual_assertion(self):
        x = self.case("unknown-release-prospective")
        x["value"] = {"elapsed": 0, "unit": "h", "clock_id": "c1"}
        with self.assertRaises(ValidationError):
            assess_claim(x, self.contract, self.spec)


if __name__ == "__main__":
    unittest.main()
