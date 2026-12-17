"""Executable end-to-end reporting/representation/answer controls for #284."""
import copy
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from run_miaybe_demo import run, mapping_document, SOURCE_DIR, HOUR_US
from evaluation_templates import MethodResult


class MiaybeDemoTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.long = json.loads((SOURCE_DIR / "long.json").read_text())
        cls.wide = json.loads((SOURCE_DIR / "wide.json").read_text())
        cls.a = run(cls.long)
        cls.b = run(cls.wide)

    def input(self, wide=False):
        return copy.deepcopy(self.wide if wide else self.long)

    def assert_no_result(self, report, status):
        self.assertEqual(report["status"], status)
        self.assertIsNone(report["result"])
        self.assertTrue(report["validation"]["gaps"])

    def test_equivalent_canonical_inputs_and_independently_verified_answer(self):
        for result in (self.a, self.b):
            self.assertEqual(result["status"], "answered")
            self.assertEqual(result["verification"]["status"], "matched")
            self.assertEqual(result["verification"]["error"], 0)
            self.assertEqual(result["result"], {"unit": "10^6 cells/mL", "values": {"R01": 8.0}})
            self.assertEqual(len(result["canonical"]), 6)
            self.assertEqual(len(result["validation"]["applicability"]), 11)
            self.assertTrue(all(c["disposition"] in {"candidate-satisfied", "not-applicable"}
                                for c in result["validation"]["claims"]))
            self.assertTrue(any(c["claim"]["proposal_id"] == "MIAYBE-P007"
                                and c["disposition"] == "not-applicable" for c in result["validation"]["claims"]))
            self.assertEqual(result["validation"]["pathway_counts"]["manual"], 0)
            self.assertTrue(all(r["release_state"] == "unknown" and r["acquisition_time_id"] is None
                                for r in result["canonical"]))
        fields = ("contract_id", "version_id", "unit_id", "observation_id", "sample_id", "assay_id",
                  "basis", "normalized_us", "clock_origin", "clock_unit",
                  "canonical_numeric", "canonical_unit")
        def projection(report):
            return [tuple(r[k] for k in fields) for r in report["canonical"]]
        self.assertEqual(projection(self.a), projection(self.b))
        self.assertNotEqual(self.a["mapping"]["source_sha256"], self.b["mapping"]["source_sha256"])
        self.assertEqual([r["original_unit"] for r in self.a["canonical"]], ["10^6 cells/mL"] * 6)
        self.assertEqual([r["original_unit"] for r in self.b["canonical"]], ["cell/L"] * 6)
        self.assertEqual(self.a["canonical"][3]["source_lexeme"], "8")
        self.assertEqual(self.b["canonical"][3]["source_lexeme"], "8000000000")
        self.assertEqual(self.a["canonical"][3]["original_time"], "3")
        self.assertEqual(self.b["canonical"][3]["original_time"], "72")
        self.assertEqual(self.a["canonical"][3]["normalized_us"], 72 * HOUR_US)
        self.assertEqual(self.a["canonical"][3]["contract_id"], "BIND-0001-primary")
        self.assertEqual(self.a["canonical"][3]["clock_origin"], "inoculation")
        self.assertEqual(self.a["canonical"][3]["clock_unit"], "R01")

    def test_recoverable_metadata_and_residual_manual_annotation(self):
        p = self.input()
        # Without local dictionary, explicitly documented metadata is needed.
        dictionary = mapping_document()["mappings"]["sqi-0001-long"]["dictionary"]
        p["source"]["metadata"] = {k: v for k, v in dictionary.items() if k != "id"}
        manual = run(p)
        self.assertEqual(manual["status"], "answered")
        self.assertGreater(manual["validation"]["pathway_counts"]["manual"], 0)
        self.assertEqual(manual["result"], self.a["result"])
        p["source"]["metadata"].pop("clock_origin")
        absent = run(p)
        self.assert_no_result(absent, "abstained")
        self.assertTrue(any(c["disposition"] == "unresolved-value" for c in absent["validation"]["claims"]))
        p["source"]["metadata"]["dictionary_id"] = dictionary["id"]
        recovered = run(p)
        self.assertEqual(recovered["result"], self.a["result"])
        self.assertEqual(recovered["validation"]["pathway_counts"]["manual"], 0)

    def test_loss_of_unit_identity_or_linkage(self):
        p = self.input()
        p["source"]["csv"] = p["source"]["csv"].replace("R01,3,8", ",3,8")
        self.assert_no_result(run(p), "abstained")
        p = self.input()
        p["source"]["metadata"] = {
            k: v for k, v in mapping_document()["mappings"]["sqi-0001-long"]["dictionary"].items()
            if k not in {"id", "linkage"}}
        self.assert_no_result(run(p), "abstained")
        p["source"]["metadata"]["linkage"] = "unknown sample identity"
        self.assert_no_result(run(p), "rejected")

    def test_incompatible_or_ambiguous_semantics(self):
        for field, value in (("native_unit", "mg/L"), ("native_unit", "cell/L"), ("basis", "total cells"),
                             ("quantity_kind", "cell mass"), ("time_kind", "nominal"),
                             ("clock_origin", "harvest"), ("time_scale", "h"), ("unit_kind", "sample")):
            with self.subTest(field=field, value=value):
                p = self.input()
                p["source"]["metadata"][field] = value
                self.assert_no_result(run(p), "rejected")
        p = self.input()
        p["source"]["metadata"] = {"dictionary_id": "unqualified-custom"}
        self.assert_no_result(run(p), "rejected")
        p = self.input()
        p["source"]["metadata"] = {}
        self.assert_no_result(run(p), "abstained")

    def test_missing_values_and_missing_rows_not_imputed(self):
        p = self.input(True)
        p["source"]["csv"] = p["source"]["csv"].replace("8000000000", "")
        r = run(p)
        self.assert_no_result(r, "abstained")
        self.assertEqual(r["canonical"][3]["value_state"], "unavailable")
        self.assertIsNone(r["canonical"][3]["canonical_numeric"])
        self.assertEqual(r["verification"]["status"], "not-run")
        self.assertTrue(any(g["classification"] == "missing-measurement" for g in r["validation"]["gaps"]))
        p = self.input()
        p["source"]["csv"] = p["source"]["csv"].replace("R01,3,8\n", "")
        r = run(p)
        self.assert_no_result(r, "abstained")
        self.assertEqual(len(r["canonical"]), 5)

    def test_duplicate_and_off_grid_rejected(self):
        for old, new in (("R01,3,8", "R01,2,8"), ("R01,3,8", "R01,3.5,8"),
                         ("R01,3,8", "R01,3,NaN"), ("R01,3,8", "R01,3,-8")):
            with self.subTest(new=new):
                p = self.input()
                p["source"]["csv"] = p["source"]["csv"].replace(old, new)
                self.assert_no_result(run(p), "rejected")

    def test_caller_claim_cannot_recover_missing_metadata(self):
        p = self.input()
        p["source"]["metadata"] = {}
        p["claims"] = [self.a["validation"]["claims"][0]["claim"]]
        r = run(p)
        self.assert_no_result(r, "abstained")
        self.assertEqual(r["validation"]["preview_claims"][0]["evidence"], "caller-asserted-only")
        p["claims"][0]["target"]["entity"] = "observation"
        self.assert_no_result(run(p), "rejected")

    def test_scientific_answer_not_verified_for_different_profile(self):
        p = self.input()
        p["source"]["csv"] = p["source"]["csv"].replace("R01,3,8", "R01,3,9")
        r = run(p)
        self.assertEqual(r["result"]["values"]["R01"], 9)
        self.assertEqual(r["verification"]["status"], "not-applicable")

    def test_independent_scorer_detects_incorrect_method(self):
        with patch("run_miaybe_demo.invoke", return_value=MethodResult({}, 0, value=7)) as method:
            r = run(self.long)
        self.assert_no_result(r, "rejected")
        self.assertEqual(r["verification"]["status"], "failed")
        args = method.call_args.args
        self.assertEqual(set(args[1].train[0]), {"run", "vcd"})
        self.assertNotIn("oracle", repr(args[1]))
        self.assertNotIn("reference", repr(args[1]))

    def test_validation_only_never_runs_cdm_or_method(self):
        with patch("run_miaybe_demo.new_database") as db, patch("run_miaybe_demo.invoke") as method:
            r = run(self.long, validate_only=True)
            self.assertEqual((r["stage"], r["status"]), ("validation", "ready"))
            self.assertIsNone(r["canonical"])
            self.assertIsNone(r["result"])
            self.assertEqual(r["verification"]["status"], "not-run")
            db.assert_not_called()
            method.assert_not_called()

    def test_unexpected_input_fields_rejected(self):
        p = self.input()
        p["source"]["oracle"] = 8
        self.assert_no_result(run(p), "rejected")


if __name__ == "__main__":
    unittest.main()
