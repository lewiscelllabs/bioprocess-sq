"""Cross-check #232 on the committed pilot without generating a new study."""
from copy import deepcopy
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import prototype_contract as bridge
import validate_prototype
from run_template_pilot import build_analyst_bundle, read_rows, withhold_rows
from validate_corpus_interfaces import ROOT, load_yaml
from validate_multimodal_entities import assay_sample, available_assays, validate_entities, validate_register


class ContractTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc, cls.register, cls.mask = bridge.audit()
        cls.dictionary = load_yaml(bridge.EXAMPLE / "dictionary.yaml")
        cls.analyst = bridge.PILOT / "analyst"

    def test_envelope_is_not_dictionary_evidence(self):
        raw = load_yaml(self.analyst / "entities.yaml")
        self.assertEqual(len(raw["tables"]), 9)
        self.assertIn("entity tables or version", validate_entities(raw, self.dictionary)[0])
        tables = self.doc["tables"]
        self.assertEqual(len(tables), 18)
        self.assertTrue(all(tables.values()))
        self.assertEqual({key: run["unit"] for key, run in tables["runs"].items()},
                         {"FC1-R01": "FC1-R01", "FC2-R06": "FC2-R06"})
        self.assertEqual(validate_entities(self.doc, self.dictionary), [])
        self.assertEqual(validate_register(self.register, self.doc, self.dictionary), [])

    def test_route_selectors_resolve_on_the_same_sample(self):
        tables = self.doc["tables"]
        for run in bridge.RUNS:
            sample = tables["harvests"][run]["sample"]
            observed = {"feature." + row["feature"]: row for row in tables["measurements"].values()
                        if assay_sample(tables, row["assay"]) == sample and row["state"] == "observed"}
            for path in self.register["pathways"]:
                target, (alternate,) = path["target"], path["route"]
                closure = path["closure"]
                self.assertEqual(set(closure["semantic_closure"]), {target, alternate})
                self.assertEqual(closure["reporting_field_closure"], [target])
                a, b = observed[target], observed[alternate]
                if path["kind"] == "equivalent_representation":
                    self.assertEqual((a["assay"], a["value"]), (b["assay"], b["value"]))
                else:
                    self.assertNotEqual(a["assay"], b["assay"])
                    for read in (a, b):
                        self.assertEqual(tables["outcomes"][read["assay"]]["harvest"], run)
                    self.assertEqual(path["measurement_independence"]["errors_independent"]["status"],
                                     "not_supported")

    def test_signed_read_and_inclusive_cutoffs(self):
        tables = self.doc["tables"]
        self.assertEqual(tables["measurements"]["FC1-R01-h0-lactate_ref"]["value"], -0.003918)
        for run in bridge.RUNS:
            def methods(at):
                return {tables["assays"][a]["method"] for a in available_assays(self.doc, run, at)}
            self.assertEqual(methods(23), set())
            self.assertEqual(methods(24), {"lactate_ref"})
            self.assertEqual(methods(72), {"lactate_ref", "vcd_counter", "titer_probe"})
            self.assertEqual(methods(96) - methods(95), {"transcript_qpcr", "titer_hplc"})

    def test_invalid_typed_joins_and_times(self):
        for table, key, field, value, error in (
            ("assays", "FC1-R01-h72-titer_probe", "aliquot", "missing", "invalid aliquot"),
            ("samples", "FC1-R01-h48", "event", "FC2-R06-withdrawal", "matching execution"),
            ("outcomes", "FC1-R01-h72-titer_probe", "harvest", "FC2-R06", "linked product sample"),
            ("assays", "FC2-R06-h48-transcript_qpcr", "available_at", 47, "before sampling"),
            ("harvests", "FC1-R01", "recovered_l", 0, "invalid recovered_l"),
        ):
            with self.subTest(field=field):
                doc = deepcopy(self.doc)
                doc["tables"][table][key][field] = value
                self.assertIn(error, str(validate_entities(doc, self.dictionary)))

    def test_missing_selectors_and_closure(self):
        for feature in ("vcd_million_ml", "titer_hplc"):
            doc = deepcopy(self.doc)
            del doc["tables"]["features"][feature]
            self.assertIn("unknown corpus identifier", str(validate_register(self.register, doc, self.dictionary)))
        broken = deepcopy(self.register)
        broken["pathways"][0]["closure"]["semantic_closure"].pop()
        self.assertIn("omitted", str(validate_register(broken, self.doc, self.dictionary)))

    def test_shared_standard_cannot_be_promoted_to_independent_errors(self):
        legacy = load_yaml(self.analyst / "derivation-register.yaml")
        pair = next(p for p in legacy["pathways"] if p["kind"] == "independent_measurement")
        pair["measurement_independence"]["errors_independent"]["status"] = "supported"
        with self.assertRaisesRegex(ValueError, "shared error"):
            bridge.typed_register(legacy, self.doc, load_yaml(bridge.PILOT / "protocol.yaml"))

    def test_reject_corrupted_source_rows(self):
        original = bridge.read_csv
        for filename, key, field, value, error in (
            ("measurements.csv", "titer_probe", "unit", "mg/L", "unit mismatch"),
            ("measurements.csv", "titer_hplc", "available_at", "72", "wrong lag"),
            ("measurements.csv", "titer_hplc", "clone", "CL-B", "identity mismatch"),
            ("feed-runs.csv", None, "vcd_million_ml", "0", "alias mismatch"),
            ("feed-runs.csv", None, "titer_probe", "0", "titer join"),
        ):
            def corrupt(path):
                rows = original(path)
                if path.name == filename:
                    next(r for r in rows if r["run"] == "FC1-R01" and r.get("assay") == key)[field] = value
                return rows
            with self.subTest(field=field), patch.object(bridge, "read_csv", corrupt):
                with self.assertRaisesRegex(ValueError, error):
                    bridge.audit()

    def test_h24_mask_identifies_arm_and_unexpected_missingness_fails(self):
        self.assertEqual(self.mask, {"FEED": {"early": 8, "late": 0}, "FEED_OBS": {"early": 4, "late": 0}})
        self.assertNotIn(24, {s["sampled_at"] for s in self.doc["tables"]["samples"].values()})
        original = bridge.read_csv

        def omit(path):
            return [r for r in original(path) if not (r.get("sampled_at") == "24.0" and r["run"] == "FC3-O01")]
        with patch.object(bridge, "read_csv", omit), self.assertRaisesRegex(ValueError, "schedule"):
            bridge.audit()

    def test_current_bindings_are_arm_aware_and_do_not_use_the_schedule_or_split(self):
        doc = load_yaml(ROOT / "benchmarks/evaluation/templates.yaml")
        templates = {t["id"]: t for t in doc["templates"]}
        bindings = [b for b in doc["bindings"] if b["instance"] == "SQI-0099"]
        self.assertEqual(len(bindings), 2)
        for binding in bindings:
            rows = read_rows(binding["dataset_ref"])
            bundle, _ = build_analyst_bundle(binding, templates[binding["template"]], rows)
            self.assertEqual(len(bundle.train), len(rows))
            self.assertFalse(bundle.test)
            for row in bundle.train:
                self.assertEqual(set(row), {"run", "assignment_mechanism", "arm", "titer_hplc"})

    def test_run_and_campaign_boundaries_with_shared_clones(self):
        rows = bridge.read_csv(self.analyst / "feed-runs.csv")
        for split in ("development", "confirmation"):
            group = [r for r in rows if r["split"] == split]
            self.assertEqual(len(group), 8)
            self.assertEqual({r["clone"] for r in group}, {"CL-A", "CL-B"})
        for field, value, message in (("split", "confirmation", "partition"), ("run", rows[1]["run"], "duplicate"),
                                      ("campaign", "FC2", "partition")):
            broken = [dict(rows[0], **{field: value}), *rows[1:]]
            errors = []
            with patch.object(validate_prototype.csv, "DictReader", return_value=broken):
                validate_prototype.check_holdout(errors)
            self.assertIn(message, str(errors))

    def test_bounded_evidence_without_rows_or_answers(self):
        evidence = bridge.evidence()
        self.assertEqual(len(evidence["resolved"]), 2)
        self.assertEqual(set(evidence["unavailable"]), {"PW-harvest-titer", "PW-rna-as-secretion-proxy"})
        payload = json.dumps(evidence)
        for token in ("FC1-R01", "operator_preference", "preparation_deviation", "oracle/", "REF-", "0.033787"):
            self.assertNotIn(token, payload)
