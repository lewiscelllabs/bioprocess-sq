"""Tests for the provisional shared corpus interface contracts (#55 stubs).

Positive tests assert the shipped examples validate. Negative tests assert each
cross-cutting invariant actually fires, so a later revision by #200-#203 or #49
cannot quietly drop one.
"""
from __future__ import annotations

import copy
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import yaml
from jsonschema import Draft202012Validator
from referencing import Registry, Resource

ROOT = Path(__file__).resolve().parents[1]
SCHEMA_DIR = ROOT / "schemas/corpus"
EXAMPLE = ROOT / "benchmarks/synthetic/interface-v0"
SCRIPT = ROOT / "scripts/validate_corpus_interfaces.py"


def registry() -> Registry:
    return Registry().with_resources(
        [(p.name, Resource.from_contents(json.loads(p.read_text())))
         for p in sorted(SCHEMA_DIR.glob("*.schema.json"))])


def validator(name: str) -> Draft202012Validator:
    return Draft202012Validator(json.loads((SCHEMA_DIR / name).read_text()), registry=registry())


def load(rel: str):
    return yaml.safe_load((EXAMPLE / rel).read_text())


def run_validator(root: Path) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(SCRIPT), "--root", str(root)],
                          capture_output=True, text=True)


class SchemaTest(unittest.TestCase):
    def test_every_schema_is_valid_draft_2020_12(self):
        for path in sorted(SCHEMA_DIR.glob("*.schema.json")):
            with self.subTest(schema=path.name):
                Draft202012Validator.check_schema(json.loads(path.read_text()))

    def test_examples_conform(self):
        pairs = {
            "analyst/entities.yaml": "entities.schema.json",
            "analyst/derivation-register.yaml": "derivation-register.schema.json",
            "evaluation-templates.yaml": "evaluation-template.schema.json",
            "oracle/reference-manifest.yaml": "reference-manifest.schema.json",
            "corpus-manifest.yaml": "corpus-manifest.schema.json",
        }
        for rel, schema in pairs.items():
            with self.subTest(contract=rel):
                self.assertEqual(list(validator(schema).iter_errors(load(rel))), [])

    def test_derivation_kinds_require_their_fields(self):
        """Per-kind requirements: assumptions, sufficiency, measurement independence."""
        check = validator("derivation-register.schema.json")
        base = load("analyst/derivation-register.yaml")
        for kind, dropped in (("derived_reconstruction", "assumptions"),
                              ("imperfect_proxy", "sufficiency"),
                              ("independent_measurement", "measurement_independence")):
            with self.subTest(kind=kind):
                doc = copy.deepcopy(base)
                target = next(p for p in doc["pathways"] if p["kind"] == kind)
                target.pop(dropped, None)
                self.assertTrue(list(check.iter_errors(doc)),
                                f"{kind} without {dropped} should be rejected")

    def test_non_identifiable_case_must_expect_insufficient_evidence(self):
        check = validator("reference-manifest.schema.json")
        doc = load("oracle/reference-manifest.yaml")
        target = next(r for r in doc["references"] if r.get("deliberately_non_identifiable"))
        target["expected_result"] = "value"
        self.assertTrue(list(check.iter_errors(doc)))

    def test_reference_properties_are_evidenced_not_boolean(self):
        check = validator("reference-manifest.schema.json")
        doc = load("oracle/reference-manifest.yaml")
        doc["references"][0]["properties"]["reference_correctness"] = True
        self.assertTrue(list(check.iter_errors(doc)))


class ExampleContentTest(unittest.TestCase):
    def test_all_four_pathway_kinds_present(self):
        kinds = {p["kind"] for p in load("analyst/derivation-register.yaml")["pathways"]}
        self.assertEqual(kinds, {"equivalent_representation", "independent_measurement",
                                 "derived_reconstruction", "imperfect_proxy"})

    def test_a_pathway_spans_several_information_categories(self):
        """#201 amendment: reconstruction may need measurement, annotation and linkage."""
        spans = [p for p in load("analyst/derivation-register.yaml")["pathways"]
                 if len(p["information_categories"]) > 1]
        self.assertTrue(spans)

    def test_method_and_error_independence_recorded_separately(self):
        """#201 amendment: two instruments can share a systematic bias."""
        pathway = next(p for p in load("analyst/derivation-register.yaml")["pathways"]
                       if p["kind"] == "independent_measurement")
        independence = pathway["measurement_independence"]
        self.assertNotEqual(independence["methods_independent"]["status"],
                            independence["errors_independent"]["status"],
                            "the example should show the two coming apart")

    def test_observation_carries_sampling_and_availability_separately(self):
        lagged = [o for o in load("analyst/entities.yaml")["entities"]["observations"]
                  if o["available_at"] > o["sampled_at"]]
        self.assertTrue(lagged, "an availability lag case is needed for forecast cutoffs")

    def test_unsupported_combination_is_recorded(self):
        self.assertTrue(load("oracle/reference-manifest.yaml")["unsupported"])

    def test_no_contract_claims_approved(self):
        for rel in ("analyst/entities.yaml", "analyst/derivation-register.yaml",
                    "evaluation-templates.yaml", "oracle/reference-manifest.yaml",
                    "corpus-manifest.yaml"):
            with self.subTest(contract=rel):
                self.assertEqual(load(rel)["status"], "provisional-stub")

    def test_catalog_pin_matches_frozen_revision(self):
        pin = load("analyst/entities.yaml")["catalog_pin"]
        for key in ("questions", "instances", "evaluations", "patterns"):
            data = yaml.safe_load(subprocess.check_output(
                ["git", "show", f"{pin['commit']}:catalog/{key}.yaml"], cwd=ROOT))
            with self.subTest(record=key):
                self.assertEqual(pin[key], len(data[key]))


class ValidatorTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.root = self.tmp / "interface-v0"
        shutil.copytree(EXAMPLE, self.root)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def write(self, rel: str, doc) -> None:
        (self.root / rel).write_text(yaml.safe_dump(doc, sort_keys=False))

    def test_shipped_example_passes(self):
        result = run_validator(EXAMPLE)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_copy_passes_before_mutation(self):
        self.assertEqual(run_validator(self.root).returncode, 0)

    def test_pin_disagreement_is_caught(self):
        doc = yaml.safe_load((self.root / "analyst/derivation-register.yaml").read_text())
        doc["catalog_pin"]["commit"] = "0" * 40
        self.write("analyst/derivation-register.yaml", doc)
        result = run_validator(self.root)
        self.assertEqual(result.returncode, 1)
        self.assertIn("catalog pin disagrees", result.stdout)

    def test_wrong_pinned_counts_are_caught(self):
        for rel in ("analyst/entities.yaml", "analyst/derivation-register.yaml",
                    "oracle/reference-manifest.yaml", "corpus-manifest.yaml"):
            doc = yaml.safe_load((self.root / rel).read_text())
            doc["catalog_pin"]["questions"] = 999
            self.write(rel, doc)
        result = run_validator(self.root)
        self.assertEqual(result.returncode, 1)
        self.assertIn("catalog pin questions=999", result.stdout)

    def test_oracle_leak_into_analyst_view_is_caught(self):
        doc = yaml.safe_load((self.root / "analyst/entities.yaml").read_text())
        doc["entities"]["observations"][0]["view"] = "oracle"
        self.write("analyst/entities.yaml", doc)
        result = run_validator(self.root)
        self.assertEqual(result.returncode, 1)
        self.assertIn("oracle observation", result.stdout)

    def test_analyst_artifact_naming_an_oracle_path_is_caught(self):
        path = self.root / "analyst/entities.yaml"
        path.write_text(path.read_text() + "\n# see oracle/reference-manifest.yaml\n")
        result = run_validator(self.root)
        self.assertEqual(result.returncode, 1)
        self.assertIn("names an oracle path", result.stdout)

    def test_broken_cross_reference_is_caught(self):
        doc = yaml.safe_load((self.root / "evaluation-templates.yaml").read_text())
        doc["bindings"][0]["reference"] = "REF-does-not-exist"
        self.write("evaluation-templates.yaml", doc)
        result = run_validator(self.root)
        self.assertEqual(result.returncode, 1)
        self.assertIn("unknown reference", result.stdout)

    def test_unknown_parent_key_is_caught(self):
        doc = yaml.safe_load((self.root / "analyst/entities.yaml").read_text())
        doc["entities"]["runs"]["F1"]["parents"]["clone"] = "CL-missing"
        self.write("analyst/entities.yaml", doc)
        result = run_validator(self.root)
        self.assertEqual(result.returncode, 1)
        self.assertIn("not found", result.stdout)

    def test_overlapping_split_partitions_are_caught(self):
        doc = yaml.safe_load((self.root / "oracle/reference-manifest.yaml").read_text())
        doc["references"][0]["split"]["partitions"]["confirmation"] = ["FC1"]
        self.write("oracle/reference-manifest.yaml", doc)
        result = run_validator(self.root)
        self.assertEqual(result.returncode, 1)
        self.assertIn("appears in both", result.stdout)

    def test_alias_closing_over_one_element_is_caught(self):
        """An alias that closes over a single element leaves the information behind."""
        doc = yaml.safe_load((self.root / "analyst/derivation-register.yaml").read_text())
        alias = next(p for p in doc["pathways"] if p["kind"] == "equivalent_representation")
        alias["closure"]["semantic_closure"] = ["observation.titer"]
        alias["closure"]["reporting_field_closure"] = []
        self.write("analyst/derivation-register.yaml", doc)
        result = run_validator(self.root)
        self.assertEqual(result.returncode, 1)
        self.assertIn("at least two elements", result.stdout)

    def test_reporting_closure_outside_semantic_closure_is_caught(self):
        doc = yaml.safe_load((self.root / "analyst/derivation-register.yaml").read_text())
        doc["pathways"][0]["closure"]["reporting_field_closure"] = ["observation.unrelated"]
        self.write("analyst/derivation-register.yaml", doc)
        result = run_validator(self.root)
        self.assertEqual(result.returncode, 1)
        self.assertIn("not contained in the semantic closure", result.stdout)

    def test_stale_manifest_digest_is_caught(self):
        doc = yaml.safe_load((self.root / "corpus-manifest.yaml").read_text())
        doc["contracts"]["entities"]["sha256"] = "0" * 64
        self.write("corpus-manifest.yaml", doc)
        result = run_validator(self.root)
        self.assertEqual(result.returncode, 1)
        self.assertIn("digest stale", result.stdout)

    def test_variant_withholding_unknown_pathway_is_caught(self):
        doc = yaml.safe_load((self.root / "corpus-manifest.yaml").read_text())
        doc["availability_variants"][0]["withheld_pathways"] = ["PW-nope"]
        self.write("corpus-manifest.yaml", doc)
        result = run_validator(self.root)
        self.assertEqual(result.returncode, 1)
        self.assertIn("withholds unknown pathway", result.stdout)

    def test_claiming_approved_is_caught(self):
        doc = yaml.safe_load((self.root / "analyst/entities.yaml").read_text())
        doc["status"] = "approved"
        self.write("analyst/entities.yaml", doc)
        result = run_validator(self.root)
        self.assertEqual(result.returncode, 1)
        self.assertIn("design gate has not accepted", result.stdout)

    def test_non_identifiable_case_claiming_identifiability_is_caught(self):
        doc = yaml.safe_load((self.root / "oracle/reference-manifest.yaml").read_text())
        target = next(r for r in doc["references"] if r.get("deliberately_non_identifiable"))
        target["properties"]["estimand_identifiability"]["status"] = "supported"
        self.write("oracle/reference-manifest.yaml", doc)
        result = run_validator(self.root)
        self.assertEqual(result.returncode, 1)
        self.assertIn("recorded as supported", result.stdout)


if __name__ == "__main__":
    unittest.main()
