"""Tests for the joint evaluation and reference contract (#49 and #203).

Positive tests assert the shipped contract validates and the pilot executes. The
reuse test #49 asks for is :meth:`ReuseTest.test_second_instance_runs_on_configuration_alone`.
Negative tests mutate one invariant each in a temporary copy and assert the validator
fails with a specific message, so a later revision cannot quietly drop one.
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

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from evaluation_contract import (  # noqa: E402
    PUBLIC_PROPERTY_FIELDS,
    PUBLIC_REFERENCE_FIELDS,
    PUBLIC_SPLIT_FIELDS,
    coverage_summary,
    compare_to_pin,
    load_contracts,
    portfolio_digests,
    public_projection,
    schema_errors,
    validator_for,
)
from evaluation_templates import linear_forecast  # noqa: E402
import run_template_pilot  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
CONTRACT_DIR = ROOT / "benchmarks/evaluation"
VALIDATOR = ROOT / "scripts/validate_evaluation_contract.py"
PIN_SCRIPT = ROOT / "scripts/generate_portfolio_pin.py"


def run_validator(directory: Path) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(VALIDATOR), "--directory", str(directory)],
        capture_output=True,
        text=True,
        cwd=ROOT,
    )


class MutatedContract:
    """Copy the contract into a temporary directory and mutate it."""

    def __init__(self, mutate):
        self.mutate = mutate

    def __enter__(self) -> Path:
        self.tmp = tempfile.TemporaryDirectory()
        directory = Path(self.tmp.name) / "evaluation"
        shutil.copytree(CONTRACT_DIR, directory)
        templates = yaml.safe_load((directory / "templates.yaml").read_text())
        references = yaml.safe_load((directory / "references.yaml").read_text())
        self.mutate(templates, references)
        (directory / "templates.yaml").write_text(yaml.safe_dump(templates, sort_keys=False))
        (directory / "references.yaml").write_text(yaml.safe_dump(references, sort_keys=False))
        return directory

    def __exit__(self, *exc):
        self.tmp.cleanup()
        return False


class SchemaTest(unittest.TestCase):
    def test_new_schemas_are_valid_draft_2020_12(self):
        for name in (
            "evaluation-common.schema.json",
            "evaluation-template.schema.json",
            "reference-manifest.schema.json",
            "portfolio-pin.schema.json",
        ):
            with self.subTest(schema=name):
                Draft202012Validator.check_schema(
                    json.loads((ROOT / "schemas/corpus" / name).read_text())
                )

    def test_shipped_contract_conforms(self):
        self.assertEqual(schema_errors(load_contracts()), [])

    def test_pin_document_conforms(self):
        pin = json.loads((CONTRACT_DIR / "v1-portfolio-pin.json").read_text())
        errors = sorted(validator_for("portfolio-pin.schema.json").iter_errors(pin), key=str)
        self.assertEqual([e.message for e in errors], [])


class ValidatorTest(unittest.TestCase):
    def test_shipped_contract_validates(self):
        result = run_validator(CONTRACT_DIR)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("joint evaluation contract OK", result.stdout)

    def assert_fails(self, mutate, fragment):
        with MutatedContract(mutate) as directory:
            result = run_validator(directory)
        self.assertEqual(result.returncode, 1, f"expected failure, got:\n{result.stdout}")
        self.assertIn(fragment, result.stdout, result.stdout)

    def test_unknown_template_fails(self):
        def mutate(templates, references):
            templates["bindings"][0]["template"] = "no-such-template"
        self.assert_fails(mutate, "unknown template")

    def test_template_version_mismatch_fails(self):
        def mutate(templates, references):
            templates["bindings"][0]["template_version"] = "9.9.9"
        self.assert_fails(mutate, "binding requests 9.9.9")

    def test_unknown_reference_fails(self):
        def mutate(templates, references):
            templates["bindings"][0]["reference"] = "REF-does-not-exist"
        self.assert_fails(mutate, "unknown reference")

    def test_reference_not_listing_the_instance_fails(self):
        def mutate(templates, references):
            references["references"][0]["instances"] = ["SQI-0001"]
        self.assert_fails(mutate, "among the instances it can score")

    def test_evaluation_mismatch_with_catalog_fails(self):
        def mutate(templates, references):
            templates["bindings"][0]["evaluation"] = "EVAL-0009"
        self.assert_fails(mutate, "is linked to")

    def test_duplicate_context_fails(self):
        def mutate(templates, references):
            templates["bindings"][1]["context"] = templates["bindings"][0]["context"]
        self.assert_fails(mutate, "duplicate context")

    def test_missing_required_input_fails(self):
        def mutate(templates, references):
            del templates["bindings"][0]["parameters"]["target_column"]
        self.assert_fails(mutate, "missing required input target_column")

    def test_wrong_parameter_type_fails(self):
        def mutate(templates, references):
            templates["bindings"][0]["parameters"]["identifiability_precision"] = "tiny"
        self.assert_fails(mutate, "should be number")

    def test_column_absent_from_dataset_fails(self):
        def mutate(templates, references):
            templates["bindings"][0]["parameters"]["target_column"] = "not_a_column"
        self.assert_fails(mutate, "is not a column of the dataset")

    def test_predictor_absent_from_dataset_fails(self):
        def mutate(templates, references):
            templates["bindings"][0]["parameters"]["predictor_columns"] = ["day0_lactate", "ghost"]
        self.assert_fails(mutate, "names columns absent from the dataset")

    def test_undeclared_parameter_fails(self):
        def mutate(templates, references):
            templates["bindings"][0]["parameters"]["secret_threshold"] = 1
        self.assert_fails(mutate, "parameters not declared by template")

    def test_missing_dataset_ref_fails(self):
        def mutate(templates, references):
            templates["bindings"][0]["dataset_ref"] = "synthetic/generated/NOPE.csv"
        self.assert_fails(mutate, "does not exist")

    def test_required_property_not_supported_fails(self):
        def mutate(templates, references):
            references["references"][0]["properties"]["reference_correctness"]["status"] = "not_supported"
        self.assert_fails(mutate, "requires reference_correctness")

    def test_non_identifiable_case_expecting_a_value_fails(self):
        def mutate(templates, references):
            for reference in references["references"]:
                if reference.get("deliberately_non_identifiable"):
                    reference["expected_result"] = "beats_baseline"
        self.assert_fails(mutate, "expected_result")

    def test_non_identifiable_case_claiming_identifiability_fails(self):
        def mutate(templates, references):
            for reference in references["references"]:
                if reference.get("deliberately_non_identifiable"):
                    reference["properties"]["estimand_identifiability"]["status"] = "supported"
        # The schema forbids this outright, so the message comes from schema
        # conformance rather than the cross-check; either layer catching it is correct.
        self.assert_fails(mutate, "estimand_identifiability")

    def test_overlapping_partitions_fail(self):
        def mutate(templates, references):
            references["references"][0]["split"]["partitions"]["test"].append("0")
        self.assert_fails(mutate, "share units")

    def test_unsupported_split_kind_fails(self):
        def mutate(templates, references):
            references["references"][0]["split"]["kind"] = "grouped_holdout"
        self.assert_fails(mutate, "does not support")

    def test_pin_disagreement_between_contracts_fails(self):
        def mutate(templates, references):
            references["catalog_pin"]["questions"] = 999
        self.assert_fails(mutate, "disagrees with")

    def test_approved_status_without_human_review_fails(self):
        def mutate(templates, references):
            templates["status"] = "approved"
        self.assert_fails(mutate, "carry no recorded")

    def test_approved_status_with_a_not_fit_review_fails(self):
        def mutate(templates, references):
            templates["status"] = "approved"
            for binding in templates["bindings"]:
                binding["human_review"] = {
                    "decision": "fit",
                    "reviewer": "test",
                    "date": "2026-12-11",
                    "rationale": "test fixture",
                }
            templates["bindings"][0]["human_review"]["decision"] = "not_fit"
        self.assert_fails(mutate, "not fit for their question")

    def test_wrong_zone_fails(self):
        def mutate(templates, references):
            templates["zone"] = "analyst"
        self.assert_fails(mutate, "zone")


class PinTest(unittest.TestCase):
    """The V1 pin must catch a count-preserving change, which #212 could not."""

    def test_pin_verifies_against_the_current_catalog(self):
        result = subprocess.run(
            [sys.executable, str(PIN_SCRIPT), "--check"],
            capture_output=True, text=True, cwd=ROOT,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("verified by content", result.stdout)

    def test_edited_question_text_is_detected_and_named(self):
        pin = json.loads((CONTRACT_DIR / "v1-portfolio-pin.json").read_text())
        current = copy.deepcopy(portfolio_digests())
        target = sorted(current["records"]["questions"])[0]
        current["records"]["questions"][target] = "0" * 64
        problems = compare_to_pin(pin, current)
        self.assertTrue(any(target in p and "changed" in p for p in problems), problems)

    def test_counts_alone_would_not_have_caught_it(self):
        """A count-preserving edit leaves every count equal, which is the #212 gap."""
        pin = json.loads((CONTRACT_DIR / "v1-portfolio-pin.json").read_text())
        current = copy.deepcopy(portfolio_digests())
        target = sorted(current["records"]["instances"])[0]
        current["records"]["instances"][target] = "f" * 64
        self.assertEqual(current["counts"], pin["counts"])
        self.assertTrue(compare_to_pin(pin, current))

    def test_added_record_is_reported_as_a_frozen_denominator_change(self):
        pin = json.loads((CONTRACT_DIR / "v1-portfolio-pin.json").read_text())
        current = copy.deepcopy(portfolio_digests())
        current["records"]["questions"]["SQ-9999"] = "a" * 64
        problems = compare_to_pin(pin, current)
        self.assertTrue(any("SQ-9999" in p and "added" in p for p in problems), problems)

    def test_review_status_is_excluded_from_the_digest(self):
        pin = json.loads((CONTRACT_DIR / "v1-portfolio-pin.json").read_text())
        self.assertIn("review_status", pin["digested_fields"]["excluded"])
        self.assertNotIn("review_status", pin["digested_fields"]["questions"])
        self.assertNotIn("review_status", pin["digested_fields"]["instances"])


class PilotTest(unittest.TestCase):
    def setUp(self):
        self.results = run_template_pilot.run()

    def test_every_context_matches_its_expected_outcome(self):
        failures = [r for r in self.results if not r["passed"]]
        self.assertEqual(failures, [], failures)

    def test_identifiable_contexts_recover_the_reference_exactly(self):
        recovered = [r for r in self.results if r["expected"] == "beats_baseline"]
        self.assertEqual(len(recovered), 3)
        for row in recovered:
            with self.subTest(binding=row["binding"]):
                self.assertLessEqual(row["test_rmse"], 1e-8)
                self.assertLess(row["test_rmse"], row["baseline_rmse"])

    def test_non_identifiable_context_declines_to_answer(self):
        rows = [r for r in self.results if r["outcome"] == "insufficient_evidence"]
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["instance"], "SQI-0008")
        self.assertEqual(rows[0]["context"], "censored-origin")
        self.assertGreater(rows[0]["training_residual_rmse"], 1e-6)

    def test_pilot_preserves_the_existing_fixture_expectations(self):
        """The fixtures' own evaluation plans expect RMSE 0 within 1e-8."""
        evaluations = {
            e["id"]: e
            for e in yaml.safe_load((ROOT / "catalog/evaluations.yaml").read_text())["evaluations"]
        }
        for row in self.results:
            if row["context"] != "primary":
                continue
            plan = evaluations[row["binding"].replace("BIND-", "EVAL-").replace("-primary", "")]
            with self.subTest(binding=row["binding"]):
                self.assertAlmostEqual(row["test_rmse"], float(plan["oracle"]), delta=1e-8)

    def test_pilot_reproduces_the_legacy_runner(self):
        """The template-driven path must agree with the hand-coded runner it replaces.

        Compared at tolerance rather than exactly: the committed results.json was
        produced on a different numpy build, and these fixtures differ in the last bits
        across builds. In the environment this was developed in the agreement was
        bit-for-bit, baselines included.
        """
        legacy = {
            r["instance_id"]: r
            for r in json.loads((ROOT / "benchmarks/results.json").read_text())
        }
        for row in self.results:
            if row["context"] != "primary":
                continue
            recorded = legacy[row["instance"]]
            with self.subTest(instance=row["instance"]):
                self.assertAlmostEqual(row["test_rmse"], recorded["actual"], delta=1e-8)
                self.assertAlmostEqual(
                    row["baseline_rmse"], recorded["baseline_rmse"], delta=1e-8
                )


class ReuseTest(unittest.TestCase):
    """#49: a second compatible instance must run through the same implementation
    using configuration alone."""

    def setUp(self):
        self.documents = load_contracts()
        self.bindings = {b["id"]: b for b in self.documents["templates.yaml"]["bindings"]}
        self.results = {r["binding"]: r for r in run_template_pilot.run()}

    def test_sqi_0008_is_the_pilot(self):
        self.assertIn("BIND-0008-primary", self.bindings)
        self.assertTrue(self.results["BIND-0008-primary"]["passed"])

    def test_second_instance_runs_on_configuration_alone(self):
        pilot = self.bindings["BIND-0008-primary"]
        for other_id in ("BIND-0009-primary", "BIND-0013-primary"):
            other = self.bindings[other_id]
            with self.subTest(binding=other_id):
                self.assertNotEqual(other["instance"], pilot["instance"])
                # Same template and same version: no new evaluation method.
                self.assertEqual(other["template"], pilot["template"])
                self.assertEqual(other["template_version"], pilot["template_version"])
                # They differ only in configuration.
                self.assertNotEqual(other["parameters"], pilot["parameters"])
                self.assertTrue(self.results[other_id]["passed"])

    def test_one_implementation_serves_every_executed_context(self):
        templates = {t["id"]: t for t in self.documents["templates.yaml"]["templates"]}
        implementations = {
            templates[b["template"]].get("implementation")
            for b in self.bindings.values()
            if "implementation" in templates[b["template"]]
        }
        self.assertEqual(implementations, {"scripts.evaluation_templates.linear_forecast"})

    def test_implementation_contains_no_instance_specific_branching(self):
        """Configuration-only reuse means the method cannot know which SQI it serves."""
        source = (ROOT / "scripts/evaluation_templates.py").read_text()
        self.assertNotIn("SQI-", source)
        self.assertNotIn("EVAL-", source)
        self.assertNotIn("REF-", source)


class IsolationTest(unittest.TestCase):
    def setUp(self):
        self.documents = load_contracts()
        self.templates = {t["id"]: t for t in self.documents["templates.yaml"]["templates"]}

    def test_method_signature_admits_only_the_analyst_bundle(self):
        import inspect
        parameters = list(inspect.signature(linear_forecast).parameters)
        self.assertEqual(parameters, ["bundle"])

    def test_test_rows_exclude_the_target_column(self):
        binding = self.documents["templates.yaml"]["bindings"][0]
        template = self.templates[binding["template"]]
        rows = run_template_pilot.read_rows(binding["dataset_ref"])
        bundle, withheld = run_template_pilot.build_analyst_bundle(binding, template, rows)
        self.assertTrue(withheld)
        for row in bundle.test_features():
            self.assertNotIn(bundle.target_column, row)

    def test_train_and_test_units_are_disjoint(self):
        for binding in self.documents["templates.yaml"]["bindings"]:
            template = self.templates[binding["template"]]
            rows = run_template_pilot.read_rows(binding["dataset_ref"])
            bundle, _ = run_template_pilot.build_analyst_bundle(binding, template, rows)
            with self.subTest(binding=binding["id"]):
                self.assertFalse(set(bundle.train_units) & set(bundle.test_units))

    def test_scorer_only_inputs_are_declared_runner_zone(self):
        template = self.templates["linear-forecast"]
        zones = {i["name"]: i["zone"] for i in template["inputs"]}
        self.assertEqual(zones["identifiability_precision"], "runner")
        self.assertEqual(zones["baseline"], "runner")
        self.assertEqual(zones["split_column"], "runner")
        self.assertEqual(zones["predictor_columns"], "analyst")

    def test_bundle_has_no_field_for_scoring_information(self):
        from evaluation_contract import AnalystBundle
        fields = set(AnalystBundle.__dataclass_fields__)
        for forbidden in ("reference", "oracle", "tolerance", "identifiability_precision",
                          "baseline", "expected_result"):
            self.assertNotIn(forbidden, fields)


class ProjectionTest(unittest.TestCase):
    def setUp(self):
        self.documents = load_contracts()
        self.projection = public_projection(
            self.documents["templates.yaml"], self.documents["references.yaml"]
        )
        self.flat = json.dumps(self.projection, sort_keys=True)

    def test_projection_keys_stay_inside_the_whitelist(self):
        allowed = set(PUBLIC_REFERENCE_FIELDS) | {"properties", "split_policy"}
        for entry in self.projection["references"]:
            with self.subTest(reference=entry["id"]):
                self.assertEqual(set(entry) - allowed, set())
                for prop in entry["properties"].values():
                    self.assertEqual(set(prop) - set(PUBLIC_PROPERTY_FIELDS), set())
                self.assertEqual(set(entry["split_policy"]) - set(PUBLIC_SPLIT_FIELDS), set())

    def test_value_sources_and_evidence_are_withheld(self):
        normalised = " ".join(self.flat.split())
        for reference in self.documents["references.yaml"]["references"]:
            with self.subTest(reference=reference["id"]):
                self.assertNotIn(" ".join(reference["value_source"].split()), normalised)
                for prop in reference["properties"].values():
                    self.assertNotIn(" ".join(prop["evidence"].split()), normalised)

    def test_split_membership_is_withheld(self):
        for reference in self.documents["references.yaml"]["references"]:
            for units in (reference["split"].get("partitions") or {}).values():
                self.assertNotIn(json.dumps(sorted(units)), self.flat)

    def test_review_safe_fields_are_present(self):
        """#203 asks for public-safe reference kind, estimand, split policy, the three
        property assessments and limitations."""
        for entry in self.projection["references"]:
            with self.subTest(reference=entry["id"]):
                self.assertIn("kind", entry)
                self.assertIn("estimand", entry)
                self.assertIn("limitations", entry)
                self.assertEqual(
                    set(entry["properties"]),
                    {"reference_correctness", "computational_independence",
                     "estimand_identifiability"},
                )
                self.assertIn("status", entry["properties"]["reference_correctness"])
                self.assertIn("kind", entry["split_policy"])

    def test_acceptance_thresholds_are_withheld(self):
        """No threshold field or value may be projected.

        Checked on keys and numeric values, not on words: the families' prose
        legitimately explains that agreement is judged within a tolerance, which is
        review-safe. What must not escape is the number.
        """
        def keys(node):
            if isinstance(node, dict):
                for key, value in node.items():
                    yield key
                    yield from keys(value)
            elif isinstance(node, list):
                for item in node:
                    yield from keys(item)

        projected_keys = set(keys(self.projection))
        for forbidden in ("tolerance", "identifiability_precision", "margin",
                          "pass_criterion", "acceptance"):
            self.assertNotIn(forbidden, projected_keys)

        for template in self.documents["templates.yaml"]["templates"]:
            tolerance = template["acceptance"].get("tolerance")
            if tolerance is not None:
                self.assertNotIn(repr(tolerance), self.flat)
        for binding in self.documents["templates.yaml"]["bindings"]:
            precision = binding["parameters"].get("identifiability_precision")
            if precision is not None:
                self.assertNotIn(repr(precision), self.flat)


class CoverageTest(unittest.TestCase):
    def test_multiple_contexts_do_not_inflate_coverage(self):
        documents = load_contracts()
        summary = coverage_summary(documents["templates.yaml"])
        self.assertEqual(summary["distinct_instances"], 3)
        self.assertEqual(summary["evaluation_contexts"], 4)
        self.assertLess(summary["distinct_instances"], summary["evaluation_contexts"])

    def test_one_instance_carries_two_contexts(self):
        documents = load_contracts()
        contexts = [
            b["context"] for b in documents["templates.yaml"]["bindings"]
            if b["instance"] == "SQI-0008"
        ]
        self.assertEqual(sorted(contexts), ["censored-origin", "primary"])


class IdentifierIndependenceTest(unittest.TestCase):
    """Corpus-local identifiers must not depend on the future #34 registry."""

    def test_no_information_element_identifiers_appear(self):
        for path in (
            CONTRACT_DIR / "templates.yaml",
            CONTRACT_DIR / "references.yaml",
            ROOT / "schemas/corpus/evaluation-template.schema.json",
            ROOT / "schemas/corpus/reference-manifest.schema.json",
            ROOT / "schemas/corpus/evaluation-common.schema.json",
        ):
            with self.subTest(path=path.name):
                text = path.read_text()
                self.assertNotIn("MIAYBE", text)
                self.assertNotIn("IE-", text)
                self.assertNotIn("information_element", text)


if __name__ == "__main__":
    unittest.main()
