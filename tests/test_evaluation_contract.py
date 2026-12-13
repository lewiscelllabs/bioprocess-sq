"""Tests for the joint evaluation and reference contract (#49 and #203).

Positive tests assert the shipped contract validates and the pilot executes. The
reuse test #49 asks for is :meth:`ReuseTest.test_second_instance_runs_on_configuration_alone`.
Negative tests mutate one invariant each in a temporary copy and assert the validator
fails with a specific message, so a later revision cannot quietly drop one.
"""
from __future__ import annotations

import copy
import dataclasses
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import yaml
from collections.abc import Mapping
from jsonschema import Draft202012Validator

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from evaluation_contract import (  # noqa: E402
    PUBLIC_PROPERTY_FIELDS,
    PUBLIC_REFERENCE_FIELDS,
    PUBLIC_SPLIT_FIELDS,
    coverage_summary,
    compare_to_pin,
    v1_denominator,
    load_contracts,
    portfolio_digests,
    public_projection,
    schema_errors,
    validator_for,
)
from evaluation_contract import AnalystBundle  # noqa: E402
from evaluation_templates import IMPLEMENTATIONS, MethodResult  # noqa: E402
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
            templates["bindings"][0]["parameters"]["precision_requirement"] = "tiny"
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
        self.assert_fails(mutate, "lack an affirmative review decision")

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
        problems, _ = compare_to_pin(pin, current)
        self.assertTrue(any(target in p and "changed" in p for p in problems), problems)

    def test_counts_alone_would_not_have_caught_it(self):
        """A count-preserving edit leaves every count equal, which is the #212 gap."""
        pin = json.loads((CONTRACT_DIR / "v1-portfolio-pin.json").read_text())
        current = copy.deepcopy(portfolio_digests())
        target = sorted(current["records"]["instances"])[0]
        current["records"]["instances"][target] = "f" * 64
        self.assertEqual(current["counts"], pin["counts"])
        problems, _ = compare_to_pin(pin, current)
        self.assertTrue(problems)

    def test_post_pin_admission_is_allowed_and_not_an_error(self):
        """V2 admission must be able to continue while V1 stays frozen."""
        pin = json.loads((CONTRACT_DIR / "v1-portfolio-pin.json").read_text())
        current = copy.deepcopy(portfolio_digests())
        current["records"]["questions"]["SQ-9999"] = "a" * 64
        problems, admissions = compare_to_pin(pin, current)
        self.assertEqual(problems, [])
        self.assertIn("question SQ-9999", admissions)

    def test_admission_does_not_move_the_frozen_denominator(self):
        pin = json.loads((CONTRACT_DIR / "v1-portfolio-pin.json").read_text())
        before = v1_denominator(pin)
        current = copy.deepcopy(portfolio_digests())
        for index in range(5):
            current["records"]["questions"][f"SQ-99{index:02d}"] = "a" * 64
            current["records"]["instances"][f"SQI-99{index:02d}"] = "b" * 64
        problems, admissions = compare_to_pin(pin, current)
        self.assertEqual(problems, [])
        self.assertEqual(len(admissions), 10)
        self.assertEqual(v1_denominator(pin), before)
        self.assertEqual(before["questions"], 221)
        self.assertEqual(before["instances"], 286)

    def test_removing_a_pinned_record_is_still_an_error(self):
        pin = json.loads((CONTRACT_DIR / "v1-portfolio-pin.json").read_text())
        current = copy.deepcopy(portfolio_digests())
        target = sorted(current["records"]["questions"])[0]
        del current["records"]["questions"][target]
        problems, _ = compare_to_pin(pin, current)
        self.assertTrue(any(target in p for p in problems), problems)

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

    def test_non_identifiable_contexts_decline_to_answer(self):
        """Every deliberately non-identifiable context must return insufficient
        evidence, and each must do so for its own recorded reason."""
        rows = {
            (r["instance"], r["context"]): r for r in self.results
            if r["outcome"] == "insufficient_evidence"
        }
        self.assertEqual(
            set(rows),
            {("SQI-0008", "censored-origin"),
             ("SQI-0099", "observational"),
             ("SQI-0152", "evidence-removed")},
        )
        self.assertGreater(rows[("SQI-0008", "censored-origin")]["training_residual_rmse"], 1e-6)
        self.assertIn("observational", rows[("SQI-0099", "observational")]["detail"])
        detail = rows[("SQI-0152", "evidence-removed")]["detail"]
        self.assertIn("candidate(s) survive", detail)
        # The abstention must name the evidence it did not have, so a reader can
        # tell a declined answer from a failed one.
        self.assertIn("independent_measurement", detail)
        for row in rows.values():
            self.assertEqual(row["outcome_source"], "method_abstained")

    def test_pilot_preserves_the_existing_fixture_expectations(self):
        """Each primary context must still meet its own evaluation plan's oracle.

        The two scoring kinds are compared differently: a per-unit forecast against the
        plan's RMSE oracle, a scalar estimand against the plan's oracle value.
        """
        evaluations = {
            e["id"]: e
            for e in yaml.safe_load((ROOT / "catalog/evaluations.yaml").read_text())["evaluations"]
        }
        for row in self.results:
            if row["context"] != "primary":
                continue
            plan = evaluations[row["evaluation"]]
            with self.subTest(binding=row["binding"]):
                oracle = float(plan["oracle"])
                tolerance = max(float(plan["tolerance"]), 1e-8)
                if row["scoring"] == "per_unit_rmse":
                    self.assertAlmostEqual(row["test_rmse"], oracle, delta=tolerance)
                else:
                    self.assertIsNotNone(row["estimate"])
                    self.assertAlmostEqual(row["estimate"], oracle, delta=tolerance)

    def test_pilot_reproduces_the_legacy_runner(self):
        """The template-driven path must agree with the hand-coded runner it replaces.

        Compared at tolerance rather than exactly: the committed results.json was
        produced on a different numpy build, and these fixtures differ in the last bits
        across builds. In the environment this was developed in the forecasting
        agreement was bit-for-bit, baselines included.
        """
        legacy = {
            r["instance_id"]: r
            for r in json.loads((ROOT / "benchmarks/results.json").read_text())
        }
        for row in self.results:
            if row["context"] != "primary":
                continue
            recorded = legacy.get(row["instance"])
            if recorded is None:
                continue
            with self.subTest(instance=row["instance"]):
                if row["scoring"] == "per_unit_rmse":
                    self.assertAlmostEqual(row["test_rmse"], recorded["actual"], delta=1e-8)
                    self.assertAlmostEqual(
                        row["baseline_rmse"], recorded["baseline_rmse"], delta=1e-8
                    )
                else:
                    self.assertAlmostEqual(row["estimate"], recorded["actual"], delta=1e-8)

    def test_every_objective_in_the_pilot_is_covered_by_a_template(self):
        """#203's walkthrough: forecasting, characterization, comparison and
        association are executable from M3 fixtures."""
        documents = load_contracts()
        templates = {t["id"]: t for t in documents["templates.yaml"]["templates"]}
        executed = {
            templates[b["template"]]["objective"]
            for b in documents["templates.yaml"]["bindings"]
            if b["design_status"] == "executable-fixture"
        }
        self.assertEqual(
            executed,
            {"forecasting", "characterization", "comparison", "association",
             "explanation", "diagnosis"},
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
        self.assertIn("scripts.evaluation_templates.linear_forecast", implementations)
        forecast = {
            templates[b["template"]]["implementation"]
            for b in self.bindings.values()
            if b["template"] == "linear-forecast"
        }
        self.assertEqual(forecast, {"scripts.evaluation_templates.linear_forecast"})
        # Every executed binding resolves to a registered implementation.
        for binding in self.bindings.values():
            template = templates[binding["template"]]
            if binding["design_status"] == "executable-fixture":
                self.assertIn(template["implementation"], IMPLEMENTATIONS)

    def test_implementation_contains_no_instance_specific_branching(self):
        """Configuration-only reuse means the method cannot branch on which SQI it serves.

        Checked on executable string literals rather than on the file text: a docstring
        may cite the evaluation plan a template implements, which is useful to a reader
        and cannot affect behaviour. A catalog identifier in live code could.
        """
        import ast
        tree = ast.parse((ROOT / "scripts/evaluation_templates.py").read_text())
        docstrings = set()
        for node in ast.walk(tree):
            if isinstance(node, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                doc = ast.get_docstring(node, clean=False)
                if doc is not None:
                    docstrings.add(doc)
        for node in ast.walk(tree):
            if isinstance(node, ast.Constant) and isinstance(node.value, str):
                if node.value in docstrings:
                    continue
                for prefix in ("SQI-", "EVAL-", "REF-", "BIND-"):
                    self.assertNotIn(
                        prefix, node.value,
                        f"identifier {prefix!r} appears in executable code at line {node.lineno}",
                    )


def walk(node, path="bundle"):
    """Yield every (path, value) pair in an object graph, containers included.

    Containers are yielded as well as descended into. Yielding only leaves would make
    any check of the form ``isinstance(value, Mapping)`` silently vacuous, which is how
    an earlier version of these tests passed against a bundle that did carry the raw
    rows.
    """
    if dataclasses.is_dataclass(node) and not isinstance(node, type):
        yield path, node
        for f in dataclasses.fields(node):
            yield from walk(getattr(node, f.name), f"{path}.{f.name}")
    elif isinstance(node, Mapping):
        yield path, node
        for key, value in node.items():
            yield f"{path}[{key!r}]", key
            yield from walk(value, f"{path}[{key!r}]")
    elif isinstance(node, (list, tuple, set, frozenset)):
        yield path, node
        for index, item in enumerate(node):
            yield from walk(item, f"{path}[{index}]")
    else:
        yield path, node


class WalkHelperTest(unittest.TestCase):
    """The adversarial tests are only as good as the traversal they rely on."""

    def test_walk_yields_containers_not_only_leaves(self):
        found = dict(walk({"a": {"b": 1}}, "root"))
        self.assertIn("root", found)
        self.assertIsInstance(found["root"], Mapping)
        self.assertIsInstance(found["root['a']"], Mapping)

    def test_walk_descends_into_dataclass_fields_and_tuples(self):
        bundle = AnalystBundle(
            instance="SQI-0000", context="t", unit_key="u",
            predictor_columns=("x",), target_column="y",
            train=({"u": "1", "x": "2", "y": "3"},), test=({"u": "4", "x": "5"},),
        )
        paths = [p for p, _ in walk(bundle)]
        self.assertIn("bundle.train[0]", paths)
        self.assertIn("bundle.test[0]", paths)
        self.assertIn("bundle.train[0]['y']", paths)


class AdversarialIsolationTest(unittest.TestCase):
    """Treat the bundle as hostile input and search the whole object graph.

    An earlier revision of this contract kept the complete source rows on the bundle
    and filtered only in the accessor, so a method could read the withheld targets
    directly. These tests exist so that cannot recur: they inspect every field,
    including nested containers, rather than trusting the accessors.
    """

    def setUp(self):
        self.documents = load_contracts()
        self.templates = {t["id"]: t for t in self.documents["templates.yaml"]["templates"]}
        self.bindings = self.documents["templates.yaml"]["bindings"]

    def bundles(self):
        for binding in self.bindings:
            template = self.templates[binding["template"]]
            rows = run_template_pilot.read_rows(binding["dataset_ref"])
            retained, _ = run_template_pilot.withhold_rows(binding, rows)
            bundle, withheld = run_template_pilot.build_analyst_bundle(
                binding, template, retained)
            yield binding, template, rows, bundle, withheld

    def test_every_mapping_in_the_bundle_stays_within_the_permitted_columns(self):
        """No mapping anywhere in the object graph may carry an unpermitted column.

        This is the guarantee, rather than "no row equals a source row": where a
        binding permits every column of its fixture, a projected row legitimately
        equals the source row. What must never happen is a mapping carrying a column
        the binding did not permit, which is what a smuggled copy of the source rows
        would look like.
        """
        for binding, template, rows, bundle, _ in self.bundles():
            with self.subTest(binding=binding["id"]):
                allowed = {
                    frozenset(bundle.train_columns),
                    frozenset(bundle.test_columns),
                    frozenset(bundle.options),
                    frozenset(bundle.columns),
                }
                for path, value in walk(bundle):
                    if not isinstance(value, Mapping):
                        continue
                    keys = frozenset(value)
                    if keys in allowed:
                        continue
                    unpermitted = keys - set(bundle.train_columns) - set(bundle.options) \
                        - set(bundle.columns)
                    self.assertEqual(
                        unpermitted, set(),
                        f"{binding['id']}: unpermitted column(s) {sorted(unpermitted)} "
                        f"reachable at {path}",
                    )

    def test_withheld_target_values_appear_nowhere_in_the_test_projection(self):
        """The decisive test: the answer must not be reachable from the bundle.

        The target is legitimately present for training units, because the method has
        to fit on it. What must never be reachable is a *test* unit's target, so the
        check is scoped to the test projection and to each unit's own value.
        """
        for binding, template, rows, bundle, withheld in self.bundles():
            if not withheld:
                continue
            with self.subTest(binding=binding["id"]):
                target = binding["parameters"]["target_column"]
                self.assertNotIn(target, bundle.test_columns)
                for row in bundle.test:
                    self.assertNotIn(target, row)
                    unit = str(row[bundle.unit_key])
                    own = withheld[unit]
                    for key, value in row.items():
                        self.assertNotEqual(
                            float(value) if key != bundle.unit_key else None, own,
                            f"{binding['id']}: unit {unit} can read its own target "
                            f"under key {key!r}",
                        )
                # Anywhere in the object graph: a mapping that carries the target
                # column may only describe a training unit. This is what catches a
                # field that smuggles the full source rows in under another name.
                train_units = {str(r[bundle.unit_key]) for r in bundle.train}
                for path, value in walk(bundle):
                    if isinstance(value, Mapping) and target in value:
                        unit = str(value.get(bundle.unit_key))
                        self.assertIn(
                            unit, train_units,
                            f"{binding['id']}: target for non-training unit {unit} "
                            f"reachable at {path}",
                        )
                    if isinstance(value, Mapping) and value == withheld:
                        self.fail(f"withheld targets reachable at {path}")

    def test_training_targets_are_present_only_for_training_units(self):
        for binding, template, rows, bundle, withheld in self.bundles():
            if not withheld:
                continue
            with self.subTest(binding=binding["id"]):
                target = binding["parameters"]["target_column"]
                self.assertIn(target, bundle.train_columns)
                for row in bundle.train:
                    self.assertNotIn(str(row[bundle.unit_key]), withheld)

    def test_excluded_predictor_is_absent_from_the_censored_origin_bundle(self):
        """The censored-origin context exists to exclude day-3 lactate.

        If that column survives anywhere in the bundle the case is not actually
        censored. Checked structurally, on every key of every row and on every field
        name, rather than by value: a value could coincide with a permitted column's
        value, so key absence is the guarantee that matters.
        """
        binding = next(b for b in self.bindings if b["id"] == "BIND-0008-censored-origin")
        template = self.templates[binding["template"]]
        rows = run_template_pilot.read_rows(binding["dataset_ref"])
        retained, _ = run_template_pilot.withhold_rows(binding, rows)
        bundle, withheld = run_template_pilot.build_analyst_bundle(
            binding, template, retained)

        self.assertIn("day3_lactate", rows[0], "fixture should carry the column being excluded")
        self.assertNotIn("day3_lactate", binding["parameters"]["predictor_columns"])
        self.assertNotIn("day3_lactate", bundle.train_columns)
        self.assertNotIn("day3_lactate", bundle.test_columns)

        for path, value in walk(bundle):
            self.assertNotIn("day3_lactate", str(path), f"excluded column reachable at {path}")
            self.assertNotEqual(value, "day3_lactate", f"excluded column named at {path}")

        for row in bundle.train + bundle.test:
            self.assertNotIn("day3_lactate", row)

        # And the comparison that gives the test its meaning: the primary context on the
        # same instance does permit the column, so absence here is the censoring.
        primary = next(b for b in self.bindings if b["id"] == "BIND-0008-primary")
        primary_bundle, _ = run_template_pilot.build_analyst_bundle(
            primary, self.templates[primary["template"]], rows
        )
        self.assertIn("day3_lactate", primary_bundle.train_columns)

    def test_only_permitted_columns_appear_as_keys(self):
        for binding, template, rows, bundle, _ in self.bundles():
            with self.subTest(binding=binding["id"]):
                for row in bundle.train:
                    self.assertEqual(set(row) - set(bundle.train_columns), set())
                for row in bundle.test:
                    self.assertEqual(set(row) - set(bundle.test_columns), set())

    def test_split_assignment_never_reaches_the_method(self):
        for binding, template, rows, bundle, _ in self.bundles():
            split = binding["parameters"].get("split_column")
            if split is None:
                continue
            with self.subTest(binding=binding["id"]):
                assignments = {r[split] for r in rows}
                for path, value in walk(bundle):
                    self.assertNotEqual(str(path).split("[")[-1].strip("]'\""), split, path)
                    if isinstance(value, str) and value in assignments and value in {"train", "test"}:
                        self.fail(f"partition assignment {value!r} reachable at {path}")

    def test_no_runner_or_oracle_field_names_in_the_bundle(self):
        fields = set(AnalystBundle.__dataclass_fields__)
        for forbidden in ("reference", "oracle", "tolerance", "precision_requirement",
                          "baseline", "expected_result", "rows", "withheld"):
            self.assertNotIn(forbidden, fields)

    def test_method_signature_admits_only_the_analyst_bundle(self):
        import inspect
        for implementation in IMPLEMENTATIONS.values():
            with self.subTest(method=implementation.__name__):
                self.assertEqual(list(inspect.signature(implementation).parameters), ["bundle"])

    def test_train_and_test_units_are_disjoint(self):
        for binding, template, rows, bundle, withheld in self.bundles():
            with self.subTest(binding=binding["id"]):
                train_units = {str(r[bundle.unit_key]) for r in bundle.train}
                test_units = {str(r[bundle.unit_key]) for r in bundle.test}
                self.assertFalse(train_units & test_units)
                self.assertFalse(train_units & set(withheld))

    def test_scorer_only_inputs_are_declared_runner_zone(self):
        template = self.templates["linear-forecast"]
        zones = {i["name"]: i["zone"] for i in template["inputs"]}
        self.assertEqual(zones["precision_requirement"], "runner")
        self.assertEqual(zones["baseline"], "runner")
        self.assertEqual(zones["split_column"], "runner")
        self.assertEqual(zones["predictor_columns"], "analyst")

    def test_isolation_claim_is_scoped_in_the_docstring(self):
        """The contract must not overstate what this isolation provides.

        It is in-memory interface isolation, not filesystem or process isolation, and
        the docstring has to say so: a method is ordinary in-process Python and could
        read the oracle file itself.
        """
        doc = " ".join((AnalystBundle.__doc__ or "").split())
        self.assertIn("in-memory interface isolation", doc)
        self.assertIn("not filesystem or process isolation", doc)
        self.assertIn("separate process", doc)


class OutcomeSourceTest(unittest.TestCase):
    """Method abstention and scorer-imposed rejection must stay distinguishable."""

    def setUp(self):
        self.documents = load_contracts()
        self.templates = {t["id"]: t for t in self.documents["templates.yaml"]["templates"]}
        self.bindings = {b["id"]: b for b in self.documents["templates.yaml"]["bindings"]}
        self.references = {r["id"]: r for r in self.documents["references.yaml"]["references"]}

    def score_with(self, binding_id, result):
        binding = self.bindings[binding_id]
        template = self.templates[binding["template"]]
        reference = self.references[binding["reference"]]
        rows = run_template_pilot.read_rows(binding["dataset_ref"])
        retained, _ = run_template_pilot.withhold_rows(binding, rows)
        _, withheld = run_template_pilot.build_analyst_bundle(
            binding, template, retained)
        return run_template_pilot.score(binding, template, reference, rows, withheld, result)

    def test_censored_origin_is_a_method_abstention(self):
        row = next(
            r for r in run_template_pilot.run() if r["binding"] == "BIND-0008-censored-origin"
        )
        self.assertEqual(row["outcome"], "insufficient_evidence")
        self.assertEqual(row["outcome_source"], "method_abstained")

    def test_scorer_rejection_is_reachable_and_labelled_separately(self):
        """A method that answers with a large in-sample residual is rejected, not
        recorded as having abstained."""
        binding = self.bindings["BIND-0008-primary"]
        template = self.templates[binding["template"]]
        rows = run_template_pilot.read_rows(binding["dataset_ref"])
        retained, _ = run_template_pilot.withhold_rows(binding, rows)
        _, withheld = run_template_pilot.build_analyst_bundle(
            binding, template, retained)
        result = MethodResult(
            predictions={unit: value for unit, value in withheld.items()},
            training_residual_rmse=1.0,
            abstained=False,
        )
        scored = self.score_with("BIND-0008-primary", result)
        self.assertEqual(scored["outcome"], "insufficient_evidence")
        self.assertEqual(scored["outcome_source"], "scorer_rejected")
        self.assertIn("precision this evaluation requires", scored["detail"])

    def test_a_correct_answer_with_residual_scatter_is_not_rejected(self):
        """The dose-response case: residual scatter around 0.02 with an exactly
        recovered slope must score, because that template declares no precision gate."""
        row = next(r for r in run_template_pilot.run() if r["binding"] == "BIND-0004-primary")
        self.assertEqual(row["outcome"], "matches_reference")
        self.assertEqual(row["outcome_source"], "scored")
        self.assertGreater(row["training_residual_rmse"], 0.01)
        self.assertLess(row["error"], 1e-9)

    def test_only_per_unit_templates_declare_a_precision_gate(self):
        for template in self.documents["templates.yaml"]["templates"]:
            with self.subTest(template=template["id"]):
                if template.get("precision_gate"):
                    self.assertEqual(template["scoring"], "per_unit_rmse")

    def test_residual_is_documented_as_a_limited_diagnostic(self):
        doc = MethodResult.__doc__ or ""
        self.assertIn("limited precision diagnostic", doc)
        self.assertIn("not a test of identifiability", doc)
        gate = run_template_pilot.score.__doc__ or ""
        self.assertIn("Neither of the first two establishes", gate)


class ProjectionTest(unittest.TestCase):
    def setUp(self):
        self.documents = load_contracts()
        self.projection = public_projection(
            self.documents["templates.yaml"], self.documents["references.yaml"]
        )
        self.flat = json.dumps(self.projection, sort_keys=True)

    def test_projection_keys_stay_inside_the_whitelist(self):
        allowed = set(PUBLIC_REFERENCE_FIELDS) | {
            "properties", "split_policy", "corroboration", "numerical_uncertainty"
        }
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
        for forbidden in ("tolerance", "precision_requirement", "margin",
                          "pass_criterion", "acceptance"):
            self.assertNotIn(forbidden, projected_keys)

        for template in self.documents["templates.yaml"]["templates"]:
            tolerance = template["acceptance"].get("tolerance")
            if tolerance is not None:
                self.assertNotIn(repr(tolerance), self.flat)
        for binding in self.documents["templates.yaml"]["bindings"]:
            precision = binding["parameters"].get("precision_requirement")
            if precision is not None:
                self.assertNotIn(repr(precision), self.flat)


class AuthoritativePropertiesTest(unittest.TestCase):
    """references.yaml is authoritative for the three reference properties."""

    def setUp(self):
        self.documents = load_contracts()
        self.references = self.documents["references.yaml"]["references"]

    def test_every_property_carries_a_public_safe_basis(self):
        for reference in self.references:
            for name, prop in reference["properties"].items():
                with self.subTest(reference=reference["id"], property=name):
                    self.assertIn("basis", prop)
                    self.assertNotEqual(
                        " ".join(prop["basis"].split()),
                        " ".join(prop["evidence"].split()),
                    )

    def test_basis_is_projected_and_evidence_is_not(self):
        projection = public_projection(
            self.documents["templates.yaml"], self.documents["references.yaml"]
        )
        flat = " ".join(json.dumps(projection).split())
        for reference in self.references:
            for prop in reference["properties"].values():
                self.assertIn(" ".join(prop["basis"].split()), flat)
                self.assertNotIn(" ".join(prop["evidence"].split()), flat)

    def test_corroboration_distinguishes_the_three_kinds(self):
        for reference in self.references:
            with self.subTest(reference=reference["id"]):
                self.assertIn("corroboration", reference)
                for entry in reference["corroboration"]:
                    if entry["kind"] == "independent_corroboration":
                        self.assertFalse(entry["shares_generating_equations"])

    def test_supported_correctness_requires_independent_corroboration(self):
        for reference in self.references:
            independent = any(
                c["kind"] == "independent_corroboration"
                for c in reference["corroboration"]
            )
            status = reference["properties"]["reference_correctness"]["status"]
            with self.subTest(reference=reference["id"]):
                if status == "supported":
                    self.assertTrue(independent)

    def test_model_only_references_are_not_fully_supported(self):
        """The four whose truth exists only in the generating model."""
        expected = {
            "REF-feed-ate-randomized", "REF-feed-ate-observational",
            "REF-rca-root-cause", "REF-rca-root-cause-censored",
        }
        downgraded = {
            r["id"] for r in self.references
            if r["properties"]["reference_correctness"]["status"] == "partially_supported"
        }
        self.assertEqual(downgraded, expected)

    def test_corroboration_agreement_is_withheld_from_the_projection(self):
        """An agreement note can state the reference value itself."""
        projection = public_projection(
            self.documents["templates.yaml"], self.documents["references.yaml"]
        )
        for entry in projection["references"]:
            for item in entry.get("corroboration", []):
                self.assertNotIn("agreement", item)

    def test_units_agree_with_the_frozen_catalog_binding(self):
        """Raised by #33: SQI-0005 specifies uM and the manifest said mg/L."""
        instances = {
            i["id"]: i for i in
            yaml.safe_load((ROOT / "catalog/instances.yaml").read_text())["instances"]
        }
        for reference in self.references:
            unit = reference["estimand"].get("unit")
            if not unit:
                continue
            for instance_id in reference["instances"]:
                frozen = (instances[instance_id].get("bindings") or {}).get("unit")
                if frozen:
                    with self.subTest(reference=reference["id"]):
                        self.assertIn(frozen, unit)

    def test_qualification_drift_is_reported_not_silently_dropped(self):
        """The known QUAL-0099-CONFOUNDED disagreement must stay visible."""
        result = run_validator(CONTRACT_DIR)
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertIn("QUAL-0099-CONFOUNDED", result.stdout)
        self.assertIn("more permissive", result.stdout)


class CoverageTest(unittest.TestCase):
    def test_multiple_contexts_do_not_inflate_coverage(self):
        documents = load_contracts()
        summary = coverage_summary(documents["templates.yaml"])
        self.assertEqual(summary["distinct_instances"], 10)
        self.assertEqual(summary["evaluation_contexts"], 13)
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
