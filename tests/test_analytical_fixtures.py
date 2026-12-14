"""Regression checks for the exact-answer #35 mechanism fixtures."""

from copy import deepcopy
import json
from pathlib import Path
import sys
import unittest


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from check_analytical_fixtures import DIRECTORY, replay, run_control
from evaluation_contract import load_yaml


class AnalyticalFixturesTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.inputs = load_yaml(DIRECTORY / "inputs.yaml")
        cls.fixtures = cls.inputs["fixtures"]
        cls.refs = load_yaml(DIRECTORY / "references.yaml")["fixtures"]

    def test_control_replay(self):
        report = replay()
        self.assertEqual(report["evidence_scope"], "mechanism-only")
        self.assertEqual(report["verified_sqis"], [])
        for row in report["controls"]:
            with self.subTest(fixture=row["fixture"], control=row["control"]):
                self.assertTrue(row["matches_reference"], row)

    def test_anchors_use_frozen_instances_and_cover_catalog_objectives(self):
        pin = json.loads((ROOT / "benchmarks/evaluation/portfolio-pin.json").read_bytes())
        self.assertEqual(self.inputs["catalog_commit"], pin["commit"])
        self.assertEqual(self.inputs["catalog_aggregate"], pin["aggregate"])
        instances = {r["id"]: r for r in load_yaml(ROOT / "catalog/instances.yaml")["instances"]}
        evaluations = {r["id"]: r for r in load_yaml(ROOT / "catalog/evaluations.yaml")["evaluations"]}
        questions = {r["id"]: r for r in load_yaml(ROOT / "catalog/questions.yaml")["questions"]}
        expected_objectives = {r["id"] for r in load_yaml(ROOT / "catalog/objectives.yaml")["objectives"]}
        objectives = set()
        dependencies = set()
        self.assertEqual(self.fixtures.keys(), self.refs.keys())
        self.assertEqual(set(self.fixtures), {"A1", "A2", "A3", "A4", "A5", "A6", "A7"})
        for fixture_id, fixture in self.fixtures.items():
            anchors = fixture["anchors"]
            self.assertEqual(len(anchors), len(set(anchors)))
            self.assertIn(len(anchors), range(1, 4))
            dependencies.update(fixture["dependency_classes"])
            for anchor in anchors:
                self.assertIn(anchor, pin["records"]["instances"])
                instance = instances[anchor]
                self.assertEqual(evaluations[instance["evaluation_id"]]["instance_id"], anchor)
                objectives.add(questions[instance["question_id"]]["objective_id"])
            controls = self.refs[fixture_id]["controls"].values()
            self.assertEqual({c["status"] for c in controls}, {"tested-sufficient", "tested-insufficient"})
            for route in fixture.get("routes", {}).values():
                self.assertTrue(set(route["requires"]) <= set(fixture["columns"]))
                self.assertTrue(route["condition"])
        self.assertEqual(objectives, expected_objectives)
        self.assertEqual(dependencies, {"identity-linkage", "grouping-independence", "assignment-design",
                                        "time-availability", "measurement-derivation"})

    def test_held_out_targets_and_forbidden_predictors_cannot_change_predictions(self):
        for fixture_id, positive, split_column, forbidden in (
            ("A2", "grouped", "group_split", ["row_split"]),
            ("A4", "on-time", "split", ["delayed", "future"]),
        ):
            fixture = deepcopy(self.fixtures[fixture_id])
            control = self.refs[fixture_id]["controls"][positive]
            baseline = run_control(fixture_id, fixture, control)
            for row in fixture["rows"]:
                if row[fixture["columns"].index(split_column)] == "test":
                    for key in ["endpoint", *forbidden]:
                        row[fixture["columns"].index(key)] = 999
            with self.subTest(fixture=fixture_id):
                self.assertIsNone(baseline[1])
                self.assertEqual(run_control(fixture_id, fixture, control), baseline)

    def test_causal_overlap_is_required(self):
        fixture = deepcopy(self.fixtures["A3"])
        for row in fixture["rows"]:
            if row[:1] == [0] and row[2] == "treated":
                row[4] = 0
        control = self.refs["A3"]["controls"]["adjust-W"]
        self.assertEqual(run_control("A3", fixture, control), (None, "no-overlap"))

    def test_known_optimum_routes_and_each_required_member(self):
        fixture = self.fixtures["A7"]
        reference = self.refs["A7"]
        minima = {frozenset(route) for route in reference["known_inclusion_minimal_sets"]}
        self.assertEqual(minima, {frozenset(route["requires"]) for route in fixture["routes"].values()})
        universe = set(fixture["columns"])
        for route in minima:
            self.assertEqual(len(route), reference["minimum_cardinality"])
            self.assertEqual(run_control("A7", fixture, {"drop": sorted(universe - route)}), (2, None))
            for element in route:
                with self.subTest(route=sorted(route), missing=element):
                    self.assertEqual(run_control("A7", fixture, {"drop": sorted((universe - route) | {element})}),
                                     (None, "missing-constraint"))
