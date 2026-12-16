"""Regression checks for the shared #35/#36 masking and recovery harness."""

from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from information_mask import drop_closure, project_rows
from run_information_ablation import report
from check_analytical_fixtures import CHECKS


class InformationAblationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.evidence = report(include_subsets=True)
        cls.fixtures = cls.evidence["analytical"]

    def test_transitive_closure_and_no_mutation(self):
        rows = [{"id": "r1", "value": 5, "alias": 5, "derived": 5, "proxy": 5}]
        options = {"fields": rows[0], "equivalents": [("value", "alias")],
                   "requires": {"derived": ["alias"], "proxy": ["derived"]}}
        self.assertEqual(drop_closure(["value"], mode="reporting-field", **options), {"value"})
        cut = drop_closure(["value"], mode="semantic-information", **options)
        self.assertEqual(cut, {"value", "alias", "derived", "proxy"})
        self.assertEqual(project_rows(rows, cut), [{"id": "r1"}])
        self.assertEqual(rows[0]["derived"], 5)
        with self.assertRaises(ValueError):
            drop_closure(["unknown"], mode="reporting-field", **options)

    def test_all_subsets_and_known_optimum(self):
        self.assertEqual(set(self.fixtures), {f"A{i}" for i in range(1, 8)})
        self.assertEqual(self.evidence["verified_catalog_sqis_by_analytical_fixtures"], [])
        for row in self.fixtures.values():
            for mode in row["modes"].values():
                self.assertEqual(mode["tested_subsets"], 2 ** len(mode["universe"]))
                self.assertEqual(len({tuple(result["kept"]) for result in mode["subsets"]}),
                                 mode["tested_subsets"])
        a7 = self.fixtures["A7"]["modes"]
        fields = a7["reporting-field"]
        self.assertTrue(fields["independent_optimum_verified"])
        self.assertEqual(fields["minimum_cardinality"], 4)
        self.assertEqual(len(fields["global_minima"]), 2)
        self.assertNotIn("viable", fields["necessary_across_recoveries"])
        self.assertNotIn("nonviable", fields["necessary_across_recoveries"])
        information = a7["semantic-information"]
        self.assertIn("viable", information["necessary_across_recoveries"])
        self.assertEqual(information["universe"]["viable"], ["viable", "nonviable"])

    def test_route_recovery_and_failed_or_unexecuted_alternatives(self):
        a6 = self.fixtures["A6"]
        rows = a6["modes"]["reporting-field"]["subsets"]
        recovered = next(row for row in rows if row["kept"] == ["gain", "offset", "signal", "unit"])
        self.assertEqual(recovered["fixed_route_status"], "tested-insufficient")
        self.assertEqual(recovered["route_recovery_status"], "tested-sufficient")
        alternatives = a6["named_sets"]
        self.assertEqual(alternatives["imperfect-proxy"]["reason"], "outside-tolerance")
        self.assertEqual(alternatives["alternate-calibrated-assay"]["status"], "analytically-proposed")
        a3 = self.fixtures["A3"]["modes"]["reporting-field"]
        self.assertEqual(len(a3["global_minima"]), 3)

    def test_release_and_holdout_controls(self):
        a2 = self.fixtures["A2"]["named_sets"]
        self.assertEqual(a2["row-holdout"]["reason"], "partition-overlap")
        for control in self.fixtures["A4"]["controls"]:
            if control["control"] != "on-time":
                self.assertEqual(control["reason"], "inadmissible-at-origin")

    def test_leakage_and_withdrawn_fields_cannot_reach_the_method(self):
        from run_information_ablation import route_outcome

        rows = [[{"day": 0, "vcd": 4, "truth": 400, "proxy": 4}]]
        with patch.dict(CHECKS, {"A1": unittest.mock.Mock(return_value=(4, None))}):
            result = route_outcome("A1", "profile", set(rows[0][0]), rows, {},
                                   {"day", "vcd"}, [4], 1e-9)
            CHECKS["A1"].assert_called_once_with([{"day": 0, "vcd": 4}], {}, "profile")
        self.assertEqual(result["status"], "tested-sufficient")
