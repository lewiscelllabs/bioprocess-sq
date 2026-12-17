"""Scoped #287 coverage, safe disclosure and real #284 input tests."""
from pathlib import Path
from copy import deepcopy
import json
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from explorer_reuse import verified_portfolio, build_coverage, composition_results, execute_source, build_reuse
from explorer_miaybe import build_capture
from explorer_compositions import build_compositions
from generate_catalog_explorer import build_index, render
from generate_benchmark_index import build_benchmark_index
from shared_study_coverage import public_projection


class ScientificReuse(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.index = build_index()
        cls.index["benchmark"] = build_benchmark_index(ROOT, cls.index["questions"])
        cls.index["benchmark"]["shared_study_plan"] = public_projection(ROOT)
        cls.bundle = verified_portfolio(ROOT)
        cls.coverage = build_coverage(ROOT, cls.index, cls.bundle)

    def test_exact_denominators_and_distinct_overlap(self):
        c = self.coverage
        self.assertEqual(c["summary"], dict(sq=221, sqi=286, attempted=25, matched=14,
            abstained=11, untested=261, matched_any_sq=14, matched_all_sq=9,
            attempted_sq=25, biological_pairs=12, biological_matched=12))
        ids = [i["id"] for q in c["questions"] for i in q["instances"]]
        self.assertEqual(len(set(ids)), 286)
        self.assertEqual([p["projected_and_matched"] for p in c["portfolios"]], [0,10,10,13,13,14,14,14])
        self.assertEqual([p["matched_with_observed_used_roles_contained"] for p in c["portfolios"]],
                         [0,11,11,14,14,14,14,14])
        self.assertEqual(c["pathway_occurrences"], dict(automatic=897, existing=740, derived=6, external=0, manual=0))
        self.assertEqual(c["gap_sqi_counts"]["culture-mode"], 7)

    def test_disclosure_and_composition(self):
        payload = json.dumps(self.coverage)
        for forbidden in ("expected_reference", "reference_kind", "predictions_count", "source_lexeme",
                          "controlled_inventory_verified", "withheld_test_targets", "reference_sha256"):
            self.assertNotIn(forbidden, payload)
        capture = build_capture(ROOT)
        comp = build_compositions(ROOT, capture, self.index,
                                  accepted_aggregates=composition_results(self.coverage))
        self.assertEqual(len(comp["use_cases"]), 6)
        records = [x for c in comp["use_cases"] for x in c["constituents"]]
        self.assertTrue(any(any(e["independent_recovery"] for e in x["evidence"]["miaybe_results"]) for x in records))
        self.assertTrue(any(not x["evidence"]["miaybe_results"] for x in records))
        with patch("explorer_reuse.digest", return_value="invalid"):
            with self.assertRaisesRegex(ValueError, "evidence drift"):
                verified_portfolio(ROOT)

    def test_real_source_formats_and_negative(self):
        inp = [json.loads((ROOT / f"synthetic/miaybe-demo/{n}.json").read_text()) for n in ("long","wide")]
        results = [execute_source(x) for x in inp]
        for r in results:
            self.assertEqual(r["status"], "answered")
            self.assertEqual(r["verification"]["status"], "matched")
            self.assertEqual(len(r["canonical"]), 6)
        self.assertEqual(results[0]["result"], results[1]["result"])
        self.assertNotEqual(results[0]["mapping"]["source_sha256"], results[1]["mapping"]["source_sha256"])
        bad = deepcopy(inp[0]); bad["source"]["metadata"] = {}
        r = execute_source(bad)
        self.assertEqual(r["status"], "abstained")
        self.assertIsNone(r["result"])
        with self.assertRaises(ValueError):
            execute_source({"sqi":"SQI-0129"})
        # This candidate local request must never enter a hosted build.
        with self.assertRaisesRegex(ValueError, "offline build"):
            render({"miaybe_capture": {"reuse":{"local":{"input":bad}}}}, source_base="https://example.org")
