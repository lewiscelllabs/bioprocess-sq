"""Check #35 mechanism links and named alternatives against their source records."""

from collections import Counter
import hashlib
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from check_analytical_fixtures import DIRECTORY, replay
from evaluation_contract import load_yaml


class AnalyticalRegistryLinksTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.links = load_yaml(DIRECTORY / "registry-links.yaml")
        cls.inputs = load_yaml(DIRECTORY / "inputs.yaml")["fixtures"]
        cls.references = load_yaml(DIRECTORY / "references.yaml")["fixtures"]
        cls.registry_bytes = (ROOT / cls.links["registry"]["path"]).read_bytes()
        cls.registry = json.loads(cls.registry_bytes)

    def test_registry_pin_and_anchor_membership(self):
        self.assertEqual(hashlib.sha256(self.registry_bytes).hexdigest(), self.links["registry"]["sha256"])
        self.assertEqual(self.registry["version"], self.links["registry"]["version"])
        self.assertEqual(self.inputs.keys(), self.links["fixtures"].keys())
        for fixture, spec in self.links["fixtures"].items():
            inputs = self.inputs[fixture]
            self.assertEqual(set(inputs["anchors"]), spec["anchors"].keys())
            supplied = set(inputs["columns"]) | {f"options.{key}" for key in inputs.get("options", {})}
            for anchor, mapping in spec["anchors"].items():
                with self.subTest(fixture=fixture, anchor=anchor):
                    instance = self.registry["instances"][anchor]
                    refinement = instance.get("refinement", {})
                    slots = set(instance["core"]) | set(refinement.get("add", []))
                    slots -= set(refinement.get("remove", []))
                    for condition, info in instance["conditions"].items():
                        if info["status"] == "indicated":
                            slots.update(self.registry["condition_rules"][condition]["slots"])
                    self.assertTrue(mapping)
                    self.assertLessEqual(mapping.keys(), supplied)
                    for elements in mapping.values():
                        self.assertTrue(elements)
                        self.assertLessEqual(set(elements), slots & self.registry["elements"].keys())

    def test_named_sets_replay_and_proposals_stay_unexecuted(self):
        results = {(r["fixture"], r["control"]): r for r in replay()["controls"]}
        pin = self.links["shared_harness"]
        self.assertEqual(pin["status"], "replayed")
        raw = (ROOT / pin["path"]).read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(), pin["sha256"])
        shared = json.loads(raw)
        self.assertEqual(shared["analytical"].keys(), self.links["fixtures"].keys())
        self.assertEqual(shared["inputs"]["registry"], self.links["registry"])
        self.assertEqual(shared["verified_catalog_sqis_by_analytical_fixtures"], [])
        self.assertEqual(shared["biological"]["registry_alternatives"], self.links["registry_alternatives"])
        self.assertEqual(shared["biological"]["corpus_substitution"], self.links["corpus"]["alternatives"])
        for fixture, spec in self.links["fixtures"].items():
            ref = self.references[fixture]
            proposals = {r["route"] for r in ref.get("proposed", [])}
            inputs = self.inputs[fixture]
            evidence = shared["analytical"][fixture]
            self.assertEqual(evidence["evidence_scope"], self.links["fixture_evidence_scope"])
            self.assertEqual(evidence["named_sets"].keys(), spec["sets"].keys())
            for control in evidence["controls"]:
                self.assertEqual(control, results[fixture, control["control"]])
            self.assertEqual({r["control"] for r in evidence["controls"]}, ref["controls"].keys())
            for name, record in spec["sets"].items():
                with self.subTest(fixture=fixture, name=name):
                    if record["status"] == "analytically-proposed":
                        self.assertEqual(evidence["named_sets"][name], record)
                        self.assertIn(record["proposal"], proposals)
                        self.assertNotIn("control", record)
                        continue
                    row = results[fixture, record["control"]]
                    self.assertEqual(evidence["named_sets"][name], {**record, **row})
                    self.assertTrue(row["matches_reference"])
                    self.assertEqual(row["status"], record["status"])
                    if "route" in record:
                        route = inputs["routes"][record["route"]]
                        control = ref["controls"][record["control"]]
                        retained = set(inputs["columns"]) - set(control.get("drop", []))
                        self.assertLessEqual(set(route["requires"]), retained)
                        if "route" in control:
                            self.assertEqual(control["route"], record["route"])
        for sqi, records in self.links["registry_alternatives"].items():
            declared = self.registry["instances"][sqi]["alternatives"]["routes"]
            self.assertEqual(records.keys(), {r["id"] for r in declared})
            self.assertTrue(all(r == {"status": "analytically-proposed"} for r in records.values()))

    def test_corpus_dispositions_match_the_merged_handoff(self):
        corpus = self.links["corpus"]
        raw = (ROOT / corpus["path"]).read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(), corpus["sha256"])
        handoff = json.loads(raw)
        self.assertEqual(handoff["state"], corpus["review"])
        self.assertEqual(handoff["inputs"]["freeze_sha256"], corpus["freeze_sha256"])
        qualification = handoff["inputs"]["qualification"]
        self.assertEqual(qualification["commit"], corpus["qualification_commit"])
        self.assertEqual(hashlib.sha256((ROOT / qualification["path"]).read_bytes()).hexdigest(),
                         qualification["sha256"])
        rows = handoff["records"]
        self.assertEqual(Counter(r["view_effect"] for r in rows), corpus["view_counts"])
        baselines = {r["context"]: r for r in rows if r["view"] == "reference-complete"}
        accounted = set(corpus["other_contexts"])
        for context, record in corpus["other_contexts"].items():
            with self.subTest(context=context):
                row = baselines[context]
                for key in ("sqi", "evaluation", "qualification"):
                    self.assertEqual(record[key], row[key])
        for record in corpus["alternatives"].values():
            context = record["context"]
            accounted.add(context)
            anchor = self.registry["instances"][record["sqi"]]
            self.assertEqual(anchor["eval_id"], record["evaluation"])
            self.assertIn(anchor["id"], self.links["fixtures"][record["fixture"]]["anchors"])
            self.assertEqual(record["status"], "unresolved")
            row = baselines[context]
            self.assertEqual(row["view"], record["baseline_view"])
            self.assertEqual(row["sqi"], record["sqi"])
            self.assertEqual(row["evaluation"], record["evaluation"])
            self.assertEqual(row["qualification"], record["baseline_qualification"])
            self.assertEqual(row["status"], "matched")
            self.assertEqual(row["runs"], record["baseline_population"])
            self.assertEqual(row["metrics"]["matched"], record["baseline_matches"])
            self.assertEqual(row["metrics"]["tolerance"], record["tolerance"])
            self.assertEqual(row["limitation"], record["scope"])
            self.assertEqual({r["view"]: r["view_effect"] for r in rows
                              if r["context"] == context and r["view"] != row["view"]},
                             record["other_views"])
            self.assertTrue(record["reason"])
        self.assertEqual(accounted, baselines.keys())
