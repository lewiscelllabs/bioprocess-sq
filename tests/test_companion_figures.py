import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from analyze_companion_figures import (
    ABLATION,
    FIXTURES,
    REGISTRY,
    analyze,
    candidate_routes,
    coverage,
    link_ablation,
    pinned_bytes,
    portfolios,
    priority_scenarios,
    validate_fixture_closeout,
    verified_routes,
)


class CompanionFiguresTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registry = json.loads(pinned_bytes(REGISTRY))

    def test_candidate_alternatives_respect_dependencies(self):
        row = self.registry["instances"]["SQI-0043"]
        routes, _ = candidate_routes(row, self.registry["condition_rules"])
        roles = {route["id"]: set(route["elements"]) for route in routes}
        self.assertTrue({"working-volume", "vcd-series"} <= roles["calculate-qp"])
        self.assertNotIn("working-volume", roles["qualified-qp"])
        self.assertNotIn("derived-endpoint", roles["calculate-qp"])

    def test_complete_routes_and_canonical_accounting(self):
        canonical = {"SQ-1": ["a", "b", "c"], "SQ-2": ["d"]}
        weights = {"SQ-1": .5, "SQ-2": .5}
        pair = frozenset({"x", "y"})
        routes = {"a": [pair, pair, frozenset({"z"})], "b": [pair], "d": [pair]}
        self.assertEqual(coverage({"x"}, routes, canonical, weights)["sqis"], [])
        alternate = coverage({"z"}, routes, canonical, weights)
        self.assertEqual(alternate["any_sq"], ["SQ-1"])
        self.assertAlmostEqual(alternate["weighted_fractional"], 1 / 6)
        result = coverage({"x", "y"}, routes, canonical, weights)
        self.assertEqual(result["any_sq"], ["SQ-1", "SQ-2"])
        self.assertEqual(result["all_eligible_sq"], ["SQ-1", "SQ-2"])
        self.assertEqual(result["all_catalog_sq"], ["SQ-2"])
        self.assertEqual(result["weighted_any"], 1)

    def test_exact_portfolio_known_optimum_with_complements(self):
        canonical = {"SQ-1": ["a"], "SQ-2": ["b"]}
        pair = frozenset({"x", "y"})
        routes = {"a": [pair], "b": [pair, frozenset({"z"})]}
        costs = {"x": 1, "y": 1, "z": 1}
        support = {"x": {"SQ-1", "SQ-2"}, "y": {"SQ-1", "SQ-2"}, "z": {"SQ-2"}}
        curves = portfolios(routes, canonical, {"SQ-1": .5, "SQ-2": .5}, costs, support)
        self.assertEqual(curves["frequency"][1]["sqis"], 0)
        self.assertEqual(curves["exact"][1]["fields"], ["z"])
        self.assertEqual(curves["exact"][2]["fields"], ["x", "y"])

    def test_candidate_frequencies_match_registry_export(self):
        from generate_requirement_registry import support_rows

        weights = priority_scenarios(None, self.registry["canonical_index"])
        result = analyze(self.registry, weights, [])
        expected = {row[0]: (row[1], row[2]) for row in support_rows(self.registry)}
        actual = {r["field"]: (len(r["candidate_sq"]), len(r["candidate_sqi"]))
                  for r in result["field_support"]}
        self.assertEqual(actual, expected)
        self.assertEqual(result["catalog_sq"], 221)
        self.assertEqual(result["catalog_sqi"], 286)
        self.assertEqual(len(result["unresolved_verified_sqi"]), 286)
        self.assertEqual(result["curves"]["verified-only"]["field-count"]["uniform"], {})
        self.assertEqual(list(weights), ["uniform"])

    def test_closeout_preserves_crosswalk_and_pins_merged_replay(self):
        original = {"fixtures": {"A1": {"anchors": {"SQI-0001": {}}}},
                    "shared_harness": {"issue": 36, "status": "unresolved"}}
        closeout = {**original, "shared_harness": {"issue": 36, "status": "replayed", **ABLATION}}
        validate_fixture_closeout(original, closeout)
        with self.assertRaisesRegex(ValueError, "merged ablation pin"):
            validate_fixture_closeout(original, {**closeout, "shared_harness": original["shared_harness"]})
        with self.assertRaisesRegex(ValueError, "frozen crosswalk"):
            validate_fixture_closeout(original, {**closeout, "fixtures": {}})

    def test_ablation_joins_are_scoped_to_matching_catalog_records(self):
        fixtures = {"fixtures": {"A1": {"anchors": {"SQI-0001": {}}}}}
        ablation = {
            "version": 1,
            "inputs": {"links": FIXTURES, "registry": REGISTRY},
            "analytical": {"A1": {"evidence_scope": "mechanism-only", "anchors": ["SQI-0001"],
                                  "registry_links": {"SQI-0001": {"sq": "SQ-0001",
                                                                  "evaluation": "EVAL-0001"}}}},
            "biological": {"contexts": {"SQI-0001": {"sq": "SQ-0001", "evaluation": "EVAL-0001",
                                                    "context": "core-peak_observed_vcd"}}},
        }
        self.assertEqual(link_ablation(ablation, self.registry, fixtures), {
            "SQI-0001": {"mechanism_fixtures": ["A1"], "corpus_contexts": ["core-peak_observed_vcd"]}
        })
        ablation["biological"]["contexts"]["SQI-0001"]["evaluation"] = "EVAL-0002"
        with self.assertRaisesRegex(ValueError, "join mismatch"):
            link_ablation(ablation, self.registry, fixtures)

    def test_unavailable_measurements_and_fixture_controls_earn_no_credit(self):
        route = {"sqi": "SQI-0001", "evaluation": "EVAL-0001", "route": "example",
                 "context": "synthetic-example", "view": "example-view",
                 "outcome": "tested-sufficient", "applicability": "applicable",
                 "evidence": "synthetic-ablation-supported",
                 "fields": ["sample-time"], "requires_baseline": ["time-series"],
                 "available_baseline": ["time-series"], "source_record": "case-1",
                 "conditions": "Test scope only."}
        self.assertEqual(verified_routes([route], self.registry), [route])
        for patch in ({"evidence": "mechanism-represented"}, {"available_baseline": []},
                      {"applicability": "unknown"}, {"outcome": "same_required_evidence"},
                      {"outcome": "tested-insufficient"}):
            self.assertEqual(verified_routes([{**route, **patch}], self.registry), [])
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            verified_routes([route, route], self.registry)
        with self.assertRaisesRegex(ValueError, "mismatched"):
            verified_routes([{**route, "evaluation": "EVAL-0002"}], self.registry)


if __name__ == "__main__":
    unittest.main()
