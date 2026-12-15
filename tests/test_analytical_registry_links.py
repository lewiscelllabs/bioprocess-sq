"""Check #35 mechanism links and named alternatives against their source records."""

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
        for fixture, spec in self.links["fixtures"].items():
            ref = self.references[fixture]
            proposals = {r["route"] for r in ref.get("proposed", [])}
            inputs = self.inputs[fixture]
            for name, record in spec["sets"].items():
                with self.subTest(fixture=fixture, name=name):
                    if record["status"] == "analytically-proposed":
                        self.assertIn(record["proposal"], proposals)
                        self.assertNotIn("control", record)
                        continue
                    row = results[fixture, record["control"]]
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

    def test_corpus_baselines_do_not_credit_alternatives(self):
        for record in self.links["corpus"]["alternatives"].values():
            anchor = self.registry["instances"][record["sqi"]]
            self.assertEqual(anchor["eval_id"], record["evaluation"])
            self.assertIn(anchor["id"], self.links["fixtures"][record["fixture"]]["anchors"])
            self.assertEqual(record["status"], "unresolved")
            self.assertEqual(record["baseline_view"], "reference-complete")
            self.assertLessEqual(set(record["other_views"].values()), {"same_required_evidence", "inapplicable"})
            self.assertTrue(record["reason"])
