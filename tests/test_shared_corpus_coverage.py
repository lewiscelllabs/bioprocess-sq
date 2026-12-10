"""Validate the proposed study matrix against the exact pinned catalog."""
from collections import Counter
import csv
from pathlib import Path
import re
import subprocess
import unittest

import yaml


ROOT = Path(__file__).resolve().parents[1]
MATRIX = ROOT / "benchmarks/synthetic/coverage-v0.1"
SMOKE = {"SQI-0099": "FEED", "SQI-0217": "FEED", "SQI-0221": "MEDIA", "SQI-0222": "MEDIA"}


class SharedCorpusCoverageTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        definition = yaml.safe_load((MATRIX / "studies.yaml").read_text())
        cls.studies = definition["studies"]
        cls.revision = definition["catalog_revision"]
        with (MATRIX / "sqi-study-coverage.csv").open(newline="") as stream:
            cls.rows = list(csv.DictReader(stream))
        cls.catalog = {}
        cls.catalog_lines = {}
        for key in ("questions", "instances", "evaluations"):
            raw = subprocess.check_output(
                ["git", "show", f"{cls.revision}:catalog/{key}.yaml"], cwd=ROOT, text=True
            )
            cls.catalog[key] = {record["id"]: record for record in yaml.safe_load(raw)[key]}
            cls.catalog_lines[key] = raw.splitlines()

    def test_every_pinned_instance_maps_once_with_its_recorded_evaluation(self):
        instances = self.catalog["instances"]
        self.assertEqual(len(self.rows), 222)
        self.assertEqual(Counter(row["sqi_id"] for row in self.rows), Counter(instances.keys()))
        links = {"sqi_source": ("instances", "sqi_id"), "eval_source": ("evaluations", "eval_id")}
        for row in self.rows:
            with self.subTest(sqi=row["sqi_id"]):
                instance = instances[row["sqi_id"]]
                question = self.catalog["questions"][instance["question_id"]]
                evaluation = self.catalog["evaluations"][instance["evaluation_id"]]
                self.assertEqual(row["sq_id"], question["id"])
                self.assertEqual(row["objective"], question["objective_id"])
                self.assertEqual(row["domains"].split(";"), question["domain_ids"])
                self.assertEqual(row["eval_id"], evaluation["id"])
                self.assertEqual(row["sqi_id"], evaluation["instance_id"])
                for key, (file, id_field) in links.items():
                    url = row[key]
                    expected_url = (
                        f"https://github.com/lewiscelllabs/bioprocess-sq/blob/"
                        f"{self.revision}/catalog/{file}.yaml#L"
                    )
                    self.assertTrue(url.startswith(expected_url))
                    line = int(url.split("#L")[-1])
                    self.assertRegex(self.catalog_lines[file][line - 1], rf"^\s*- id: {re.escape(row[id_field])}$")

    def test_panels_and_gap_flags_resolve_to_study_contract(self):
        expected_panels = {
            (study, panel)
            for study, definition in self.studies.items()
            for panel in definition["panels"]
        }
        self.assertEqual({(row["study"], row["panel"]) for row in self.rows}, expected_panels)
        for study in self.studies.values():
            self.assertTrue(set(study["joins"]) <= set(self.studies))
            self.assertTrue(study["independent_units"])
            self.assertTrue(study["core_data"])
        split = {
            "expand-pilot": ("expand_pilot", "add_panel_to_pilot"),
            "non-study-fixtures": ("model_fixture", "model_fixture"),
            "deferred-product-scope": ("separate_product_review", "separate_product_review"),
        }
        for row in self.rows:
            with self.subTest(sqi=row["sqi_id"]):
                launch = self.studies[row["study"]]["launch"]
                modes = split.get(launch, ("new_study_core", "new_study_panel"))
                work = modes[row["panel"] != "core"]
                self.assertEqual(row["study_work"], work)
                new_study = work in {"new_study_core", "new_study_panel", "separate_product_review"}
                cohort = work in {"new_study_panel", "add_panel_to_pilot"}
                self.assertEqual(row["additional_study_family"], str(new_study).lower())
                self.assertEqual(row["additional_cohort"], str(cohort).lower())
                self.assertEqual(row["additional_measurements"], str(bool(row["measurement_additions"])).lower())
                self.assertTrue(row["design_condition"])

    def test_reference_work_distinguishes_fixture_evidence_from_corpus_planning(self):
        kinds = {"calculation", "planted_effect", "heldout", "orthogonal", "model_oracle", "deferred"}
        for row in self.rows:
            with self.subTest(sqi=row["sqi_id"]):
                self.assertTrue(row["reference_answer_proposal"])
                self.assertIn(row["reference_kind"], kinds)
                evaluation = self.catalog["evaluations"][row["eval_id"]]
                if evaluation["execution_status"] == "executed-synthetic":
                    self.assertEqual(row["current_evidence"], "standalone_executable_fixture")
                    self.assertEqual(row["reference_work"], "recompute_for_shared_corpus")
                elif row["sqi_id"] in SMOKE:
                    self.assertEqual(row["study"], SMOKE[row["sqi_id"]])
                    self.assertEqual(row["current_evidence"], "shared_study_smoke_only")
                    self.assertEqual(row["reference_work"], "extend_beyond_smoke")
                else:
                    self.assertEqual(row["current_evidence"], "protocol_only")
                    is_deferred = row["study_work"] == "separate_product_review"
                    work = "deferred_to_separate_review" if is_deferred else "materialize_reference"
                    self.assertEqual(row["reference_work"], work)
                    self.assertEqual(row["reference_kind"] == "deferred", is_deferred)
                self.assertEqual(row["reference_kind"] == "model_oracle", row["study_work"] == "model_fixture")
