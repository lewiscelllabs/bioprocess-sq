"""Curated mappings are advisory projections, not a scientific execution."""
from copy import deepcopy
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from explorer_compositions import build_compositions, project_result
from explorer_miaybe import build_capture
from generate_catalog_explorer import build_index, render
from generate_benchmark_index import build_benchmark_index
from shared_study_coverage import public_projection


class CompositionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.capture = build_capture(ROOT)
        cls.index = build_index()
        cls.index["benchmark"] = build_benchmark_index(ROOT, cls.index["questions"])
        cls.index["benchmark"]["shared_study_plan"] = public_projection(ROOT)
        cls.data = build_compositions(ROOT, cls.capture, cls.index)

    def test_six_advisory_compositions_and_scope(self):
        self.assertEqual([c["id"] for c in self.data["use_cases"]], ["R1","R2","R3","C1","C2","C3"])
        links = [x for c in self.data["use_cases"] for x in c["constituents"]]
        self.assertEqual(len(links), 39)
        self.assertEqual(len({x["sq"] for x in links}), 36)
        self.assertTrue(all(x["scope"] and x["evaluation"] and x["requirements"] for x in links))
        self.assertTrue(all(not x["evidence"]["miaybe_results"] for x in links))
        self.assertEqual({x["issue"] for c in self.data["use_cases"] for x in c["proposals"]},
                         {180, *range(182, 194)})
        self.assertEqual(sum(x["evidence"]["historical_status"] == "verified-pass" for x in links), 3)
        self.assertTrue(any(x["evidence"]["design_status"] == "partial" for x in links))
        self.assertTrue(any(x["alternatives"] for x in links))
        self.assertTrue(all(r["information"] == "unknown" for x in links for r in x["requirements"]))

    def test_wrong_catalog_parent_rejected(self):
        bad = deepcopy(self.index)
        entry = next(x for x in bad["benchmark"]["evaluations"] if x["instance_id"] == "SQI-0028")
        entry["question_id"] = "SQ-0001"
        with self.assertRaisesRegex(ValueError, "mapping mismatch"):
            build_compositions(ROOT, self.capture, bad)

    def test_result_boundary(self):
        # Contract-shaped regression record, not scientific evidence or a new experiment.
        payload = {"contract_version":"0.1.0","sqi":"SQI-0009","stage":"execution",
                   "status":"answered","result":{"secret":42},
                   "verification":{"status":"matched","evaluation":"EVAL-0009","secret":42},
                   "validation":{"claims":[{"claim":{"proposal_id":"MIAYBE-P001",
                       "status":"provided","value":"secret"},"evidence":"source-binding-checked",
                       "disposition":"candidate-satisfied"}],
                       "preview_claims":[{"secret":"caller assertions"}],
                       "gaps":[]}}
        result = project_result(payload,"SQI-0009","EVAL-0009")
        self.assertTrue(result["independent_recovery"])
        self.assertNotIn("secret", json.dumps(result))
        self.assertEqual(result["reported_states"], {"MIAYBE-P001":{"provided":1}})
        for change in ({"verification":{"status":"not-applicable"}},
                       {"verification":{"status":"matched","evaluation":"EVAL-0001"}},
                       {"result":None},
                       {"status":"abstained"}):
            self.assertFalse(project_result({**payload, **change},"SQI-0009","EVAL-0009")["independent_recovery"])
        with self.assertRaises(ValueError):
            project_result(payload,"SQI-0001","EVAL-0001")
        joined = build_compositions(ROOT, self.capture, self.index, results={"SQI-0009":[payload]})
        entry = next(x for c in joined["use_cases"] for x in c["constituents"] if x["sqi"] == "SQI-0009")
        self.assertEqual(entry["evidence"]["miaybe_results"], [result])
        self.assertEqual(joined["status"], "advisory-curated-not-exhaustive")

    def test_offline_only(self):
        self.assertNotIn('id="compositions"', render({}))
        self.assertIn('id="compositions"', render({"miaybe_capture":{**self.capture,"compositions":self.data}}))
        with self.assertRaisesRegex(ValueError, "offline build"):
            render({"miaybe_capture": self.capture}, source_base="https://example.org/")
