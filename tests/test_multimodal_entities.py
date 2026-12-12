import copy
import json
import unittest

from scripts.validate_corpus_interfaces import load_yaml
from scripts.validate_multimodal_entities import (
    BROWSE_BYTES,
    BROWSE_LIMIT,
    EXAMPLE,
    available_assays,
    browse_projection,
    validate_artifacts,
    validate_entities,
    validate_register,
)


class MultimodalEntityTests(unittest.TestCase):
    def setUp(self):
        self.doc = load_yaml(EXAMPLE / "analyst/entities.yaml")
        self.dictionary = load_yaml(EXAMPLE / "dictionary.yaml")
        self.tables = self.doc["tables"]

    def assert_rejected(self, message):
        self.assertTrue(
            any(message in error for error in validate_entities(self.doc, self.dictionary)),
            msg=message,
        )

    def test_artifacts(self):
        self.assertEqual(validate_artifacts(), [])

    def test_missing_parent_even_when_table_empty(self):
        self.tables["aliquots"].clear()
        self.assert_rejected("invalid aliquot")

    def test_forecast_eligibility_and_temporal_validation(self):
        self.assertEqual(set(available_assays(self.doc, "R1", 24)), {"CELL1"})
        self.assertEqual(set(available_assays(self.doc, "R1", 26)), {"CELL1", "MET1"})
        self.assertNotIn("RNA1", set(available_assays(self.doc, "R1", 53)))
        self.assertIn("RNA1", set(available_assays(self.doc, "R1", 54)))
        self.tables["assays"]["RNA1"]["available_at"] = 23
        self.assert_rejected("result available before sampling")

    def test_execution_time_is_separate_from_plan(self):
        self.tables["events"]["E2"]["available_at"] = 24
        self.assert_rejected("execution reported before occurrence")

    def test_wrong_cardinality(self):
        self.tables["assays"]["RNA1"]["aliquot"] = ["Q1", "Q2"]
        self.assert_rejected("invalid aliquot")

    def test_duplicate_measurement_grain(self):
        self.tables["measurements"]["ME100"] = copy.deepcopy(self.tables["measurements"]["ME1"])
        self.assert_rejected("duplicate observation grain")

    def test_matrix_axes_and_state(self):
        self.tables["matrices"]["MX1"]["feature_ids"] = ["rna-hc", "vcd"]
        self.assert_rejected("shape does not match axes")
        self.tables["matrices"]["MX1"]["cells"][0].append({"value": 0, "state": "observed", "limit": None})
        self.assert_rejected("invalid modality")

    def test_censored_is_not_zero(self):
        self.tables["measurements"]["ME2"]["value"] = 0
        self.assert_rejected("invalid modality or measurement value/state")

    def test_sibling_lineage_is_not_clone_ancestry(self):
        self.tables["lineages"]["L2"] = {"host": "H1", "parent": "L0", "passage": 2, "bank": "work"}
        self.tables["clones"]["C1"]["lineage"] = "L2"
        self.assert_rejected("passage outside clone lineage")

    def test_cross_fraction_outcome(self):
        self.tables["outcomes"]["O3"]["measurement"] = "ME2"
        self.assert_rejected("measurement is not from the linked product sample")

    def test_analyst_rejects_reserved_references_and_paths(self):
        for secret in ("REF-restricted-sentinel", "oracle/restricted.yaml", "BIND-scorer"):
            with self.subTest(secret=secret):
                self.tables["cohorts"]["CO1"]["label"] = secret
                self.assert_rejected("restricted path or identifier")

    def test_register_corpus_resolution_and_alias_closure(self):
        register = load_yaml(EXAMPLE / "derivation-register.yaml")
        alias = register["pathways"][0]
        alias["route"] = ["feature.legacy-mapping"]
        errors = validate_register(register, self.doc, self.dictionary)
        self.assertIn("unknown corpus identifier", " ".join(errors))
        self.assertIn("omitted from semantic closure", " ".join(errors))

    def test_projection_is_bounded_and_allowlists_relationships(self):
        self.tables["cohorts"]["CO1"]["label"] = "private-sentinel"
        for i in range(100):
            self.tables["matrices"][f"M{i}"] = copy.deepcopy(self.tables["matrices"]["MX1"])
        projection = browse_projection(self.doc)
        payload = json.dumps(projection)
        for excluded in ("private-sentinel", "rna-hc", "cells", "campaign-a"):
            self.assertNotIn(excluded, payload)
        self.assertEqual(len(projection["rows"]["matrices"]), BROWSE_LIMIT)
        self.assertEqual(projection["counts"]["matrices"], 102)
        self.assertEqual(projection["rows"]["assays"][0]["aliquot"], "Q1")
        self.assertLess(len(payload.encode()), load_yaml(EXAMPLE / "budget.yaml")["caps"]["max_public_projection_bytes"])

    def test_projection_worst_case_identifier_lengths(self):
        for i in range(25):
            key = f"x{i:02d}" + "x" * 61
            for table in ("studies", "cohorts", "arms", "runs", "samples", "aliquots", "assays"):
                row = {field: key for field in next(iter(self.tables[table].values()))}
                self.tables[table][key] = row
            self.tables["matrices"][key] = {"modality": key, "assay_ids": [key] * 100, "feature_ids": [key]}
        payload = browse_projection(self.doc)
        self.assertLessEqual(len(json.dumps(payload).encode()), BROWSE_BYTES)
        self.assertLessEqual(len(payload["rows"]["matrices"][0]["assay_ids"]), 4)

    def test_budget_envelope(self):
        budget = load_yaml(EXAMPLE / "budget.yaml")
        w, caps = budget["workload"], budget["caps"]
        process = w["max_process_rows_per_run"] * w["process_bytes_per_row"]
        molecular = w["max_molecular_assays_per_run"] * w["max_features_per_assay"]
        molecular *= w["bytes_per_matrix_cell_including_state_and_limit"]
        total = w["max_runs"] * (process + molecular) + w["max_linkage_index_and_manifest_bytes"]
        self.assertLess(total, caps["max_inflated_analyst_bytes"])


if __name__ == "__main__":
    unittest.main()
