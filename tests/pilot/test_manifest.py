import json
import re
import subprocess
import unittest
from pathlib import Path

import yaml
from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parents[2]
PILOT = ROOT / "explorer" / "pilot"
CASES = {"SQI-0099", "SQI-0216", "SQI-0001", "SQI-0221",
         "PILOT-SQI-YEAST", "PILOT-SQI-BACTERIA"}


def read_pinned_catalog(sha, collection):
    document = subprocess.check_output(
        ["git", "show", f"{sha}:catalog/{collection}.yaml"], cwd=ROOT, text=True
    )
    return {item["id"]: item for item in yaml.safe_load(document)[collection]}


class PilotManifestTests(unittest.TestCase):
    def test_shapes_and_source_links(self):
        manifest = json.loads((PILOT / "manifest.json").read_text())
        schema = json.loads((PILOT / "schema.json").read_text())
        Draft202012Validator.check_schema(schema)
        validator = Draft202012Validator(schema)
        self.assertEqual(manifest["format_version"], 1)
        sha = manifest["source_sha"]
        self.assertRegex(sha, re.compile(r"^[a-f0-9]{40}$"))
        self.assertCountEqual([case["id"] for case in manifest["cases"]], CASES)
        instances = read_pinned_catalog(sha, "instances")
        questions = read_pinned_catalog(sha, "questions")
        evaluations = read_pinned_catalog(sha, "evaluations")
        vocabularies = manifest["sq_vocabularies"]
        for collection in ("objectives", "domains", "patterns"):
            source = read_pinned_catalog(sha, collection)
            entries = vocabularies[collection]
            self.assertCountEqual([entry["id"] for entry in entries], source.keys())
            for entry in entries:
                self.assertEqual(entry, {key: source[entry["id"]][key] for key in entry})
        sq_validator = Draft202012Validator(schema["$defs"]["sq"])
        for case in manifest["cases"]:
            with self.subTest(case=case["id"]):
                data = case["instance"]
                evaluation = case["evaluation"]
                validator.validate(data)
                sq_validator.validate({
                    "question": case["canonical"],
                    "objective_id": case["objective"],
                    **case["sq"],
                })
                self.assertTrue(evaluation["information"])
                if case["id"].startswith("PILOT-"):
                    self.assertNotIn(case["id"], instances)
                    self.assertTrue(evaluation["id"].startswith("PILOT-"))
                    continue
                source = instances[case["id"]]
                self.assertEqual(source["question_id"], data["parent"])
                self.assertEqual(source["evaluation_id"], evaluation["id"])
                self.assertEqual(evaluations[evaluation["id"]]["instance_id"], case["id"])
                parent = questions[data["parent"]]
                self.assertEqual(parent["objective_id"], case["objective"])
                self.assertEqual(parent["question"], case["canonical"])
                self.assertEqual(parent["domain_ids"], case["sq"]["domain_ids"])
                self.assertIn(case["sq"]["pattern_id"], parent["pattern_ids"])
                for field in case["sq"].keys() - {"domain_ids", "pattern_id"}:
                    self.assertEqual(case["sq"][field], parent["signature"][field])
        cases = {case["id"]: case for case in manifest["cases"]}
        frontier = cases["SQI-0221"]["evaluation"]
        self.assertEqual(frontier["result"]["type"], "set")
        self.assertCountEqual(frontier["reference"]["answer"], ["A", "B", "E"])
        self.assertEqual(cases["PILOT-SQI-YEAST"]["instance"]["organism"], "NCBITaxon:4932")
        self.assertEqual(cases["PILOT-SQI-BACTERIA"]["instance"]["lineage"], "K-12")
