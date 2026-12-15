import json
from collections import Counter
from pathlib import Path
import sys
import unittest


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from explorer_corpus import v1_execution_review
from run_v1_corpus import FEATURES, OUTPUT, QUALIFICATION_SHA256, analyst_tables, projected


class V1ExecutionTests(unittest.TestCase):
    def test_frozen_aggregate_and_browser_projection(self):
        summary = json.loads((OUTPUT / "summary.json").read_bytes())
        rows = summary["records"]
        base = {row["sqi"]: row for row in rows if row["view"] == "reference-complete"}
        self.assertEqual(base.keys(), FEATURES.keys())
        self.assertEqual(Counter(row["status"] for row in rows),
                         {"matched": 12, "diagnostic": 3, "inapplicable": 13})
        self.assertEqual(Counter(row["qualification"] for row in base.values()), {"eligible": 4, "limited": 3})
        self.assertEqual(summary["inputs"]["qualification"]["sha256"], QUALIFICATION_SHA256)
        self.assertEqual(summary["inputs"]["qualification"]["reviewer"]["human_status"], "pending")
        self.assertEqual(summary["coverage"]["generation"], {"generated": 7, "pending": 276, "unsupported": 3})
        self.assertEqual((summary["coverage"]["sq"], summary["coverage"]["pairs"]), (221, 286))
        self.assertEqual(sum(row["view_effect"] == "same_required_evidence" for row in rows), 8)
        for row in rows:
            if row["view_effect"] == "same_required_evidence":
                self.assertEqual(row["metrics"], base[row["sqi"]]["metrics"])
        for sqi in ("SQI-0270", "SQI-0243"):
            control = base[sqi]["negative_control"]
            self.assertEqual((control["qualification"], control["outcome"]),
                             ("unsuitable", "insufficient_evidence"))

        assembly = json.loads((ROOT / "benchmarks/synthetic/assembly/freeze-explorer-summary.json").read_bytes())
        projection = v1_execution_review(ROOT, {"pin": assembly["catalog_pin"], "assembly": assembly})
        self.assertEqual(len(projection["records"]), 28)
        visible = json.dumps(projection)
        for restricted in ("oracle/", "runner/", "controlled_records_sha256", "predictions", "arm_means"):
            self.assertNotIn(restricted, visible)

    def test_only_authorized_measurements_enter_method_inputs(self):
        # No dimensions or oracle files need to be opened for a scalar task.
        tables = analyst_tables(ROOT, {"artifacts": [{"role": "oracle", "table": "runs", "path": "missing"}]})
        tables.update({
            "studies": {"study": {}}, "cohorts": {"cohort": {"study": "study"}},
            "arms": {"arm": {"cohort": "cohort"}}, "runs": {"allowed": {"arm": "arm", "site": "site"}},
            "samples": {"sample": {"run": "allowed", "sampled_at": 72}},
            "aliquots": {"aliquot": {"sample": "sample"}},
            "assays": {key: {"aliquot": "aliquot", "modality": "product", "method": "sec",
                              "available_at": hour, "batch": "batch"}
                       for key, hour in {"on-time": 96, "late": 97}.items()},
            "features": {"quality-aggregate_sec": {"unit": "fraction"}, "other": {"unit": "fraction"}},
            "measurements": {key: {"assay": assay, "feature": feature, "state": "observed",
                                   "value": 0.04, "limit": None}
                             for key, assay, feature in (("yes", "on-time", "quality-aggregate_sec"),
                                                         ("late", "late", "quality-aggregate_sec"),
                                                         ("other", "on-time", "other"))},
        })
        result = projected(tables, {"sqi": "SQI-0243", "runs": ["allowed"]},
                           {"rules": [], "pathway_cuts": {}}, 2)
        self.assertEqual([(row["assay"], row["feature"]) for row in result],
                         [("on-time", "quality-aggregate_sec")])
