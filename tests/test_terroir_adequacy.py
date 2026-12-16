"""Review-limited #38 regression checks; no production TERROIR inference."""
from copy import deepcopy
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from check_terroir_adequacy import (
    OUTPUT, PLAN, build_report, fixture_transport, replay_pinned_inputs, transport,
)
from evaluation_contract import load_yaml


class TerroirAdequacyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = build_report()

    def test_historical_report_is_unchanged(self):
        self.assertEqual(self.report, json.loads(OUTPUT.read_text()))
        self.assertEqual(self.report["input_commit"], load_yaml(PLAN)["input_commit"])

    def test_historical_replay_rejects_mismatched_pin(self):
        plan = deepcopy(load_yaml(PLAN))
        plan["pins"]["review/miaybe-proposal/semantic-profile.json"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "Historical commit does not match pinned evidence"):
            replay_pinned_inputs(plan)

    def test_all_existing_controls_preserved(self):
        fixtures = self.report["fixture_roundtrips"]
        self.assertEqual(set(fixtures), {f"A{i}" for i in range(1, 8)})
        self.assertEqual(sum(len(x["controls"]) for x in fixtures.values()), 33)
        for fid, item in fixtures.items():
            with self.subTest(fixture=fid):
                self.assertTrue(item["source_preserved"])
                self.assertTrue(item["agrees_with_accepted_controls"])
                self.assertTrue(all(x["matches_reference"] for x in item["controls"].values()))
                self.assertEqual(item["terroir_status"], "blocked")

    def test_no_invented_cdm_coverage(self):
        r = self.report
        d = r["denominators"]
        self.assertEqual((d["catalog_sq"], d["catalog_sqi"]), (221, 286))
        self.assertEqual(d["actual_cdm_mappings"], 0)
        self.assertEqual(d["actual_cdm_roundtrips"], 0)
        self.assertIsNone(d["verified_harmonizable_sq"])
        self.assertIsNone(d["verified_harmonizable_sqi"])
        self.assertIsNone(d["verified_sufficient_set_coverage"])
        ids = {x["registry_role"] for x in r["mapping_review"]}
        self.assertFalse(ids & r["remaining_role_dispositions"].keys())
        self.assertEqual(len(ids | r["remaining_role_dispositions"].keys()), 66)
        self.assertEqual(sum(x["proposal_id"] is not None for x in r["mapping_review"]), 11)
        for row in r["mapping_review"]:
            self.assertIsNone(row["CDM_path"])
            self.assertEqual(row["semantic_mapping_status"], "untested")

    def test_failure_classes_and_discriminating_negative_probes(self):
        probes = self.report["negative_probes"] + self.report["semantic_probes"]
        self.assertTrue(all(x["passed"] for x in probes))
        self.assertTrue({"source-reporting", "semantic-mapping", "representation",
                         "transformation", "access-query", "scientific-adequacy"}
                        <= {x.get("gap_class") for x in probes})
        by_name = {x["test"]: x for x in probes}
        self.assertEqual(by_name["lost-failing-replicate"]["observed"]["observed"], 5)
        self.assertEqual(by_name["misjoined-run"]["observed"]["observed"], 9)
        self.assertEqual(by_name["wrong-numeric-scale"]["observed"]["observed"], 4000)
        self.assertEqual(by_name["A3-crude"]["observed"]["observed"], 3)

    def test_cell_transport_keeps_null_types_and_duplicate_rows(self):
        columns = ["id", "value", "status"]
        rows = [["001", None, "unknown"], ["001", None, "not-applicable"],
                ["001", 0, "provided"], ["001", 0, "provided"]]
        meta = {"clock": {"origin": "declared"}, "uncertainty": None}
        self.assertEqual(transport(columns, rows, meta), (columns, rows, meta))
        fixture = {"columns": columns, "rows": rows, "options": meta}
        self.assertEqual(fixture_transport(fixture), deepcopy(fixture))

    def test_corpus_is_not_credited_for_replay(self):
        corpus = self.report["selected_corpus_context"]
        self.assertTrue(corpus["status"].startswith("blocked"))
        self.assertEqual(corpus["accepted_baseline_not_reexecuted"]["metrics"]["matched"], 12)
        self.assertEqual(corpus["accepted_baseline_not_reexecuted"]["sqi"], "SQI-0001")


if __name__ == "__main__":
    unittest.main()
