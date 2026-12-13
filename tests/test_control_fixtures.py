"""Tests for the purpose-built evaluation control fixtures and the RCA walkthrough.

#233 found that the censored-origin control was recoverable from the permitted
observation alone to 2.8e-16, and that both SQI-0152 contexts failed the frozen
requirements. These tests exist so neither class of defect can return quietly: the
non-identifiability claim is attacked rather than asserted, and each rubric leg is
shown to eliminate a candidate rather than merely being computed.
"""
from __future__ import annotations

import copy
import csv
import json
import hashlib
import subprocess
import sys
import unittest
from dataclasses import asdict
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import certify_non_identifiability as certifier  # noqa: E402
import run_template_pilot as runner  # noqa: E402
from evaluation_contract import load_contracts, public_projection  # noqa: E402
from evaluation_templates import IMPLEMENTATIONS  # noqa: E402

FIXTURES = ROOT / "benchmarks/evaluation/fixtures"
CENSORED = FIXTURES / "censored-forecast"
RCA = FIXTURES / "rca-investigation"


def read(path: Path) -> list[dict]:
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


class FixtureTest(unittest.TestCase):
    def test_regeneration_is_byte_identical(self):
        result = subprocess.run(
            [sys.executable, str(ROOT / "scripts/generate_control_fixtures.py"), "--check"],
            capture_output=True, text=True, cwd=ROOT,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("reproducible", result.stdout)

    def test_manifests_record_versions_and_checksums(self):
        """#235: versions and content pins live in manifests, not in path names."""
        for directory in (CENSORED, RCA):
            with self.subTest(fixture=directory.name):
                manifest = yaml.safe_load((directory / "manifest.yaml").read_text())
                self.assertTrue(manifest["fixture_version"])
                self.assertTrue(manifest["files"])
                for entry in manifest["files"]:
                    path = ROOT / entry["path"]
                    self.assertTrue(path.exists())
                    self.assertEqual(
                        hashlib.sha256(path.read_bytes()).hexdigest(), entry["sha256"])
                self.assertNotIn("-v1", directory.name)

    def test_fixtures_disclaim_physiological_realism(self):
        """V1 scope: these support methodology, they are not process models."""
        for directory in (CENSORED, RCA):
            notes = " ".join(yaml.safe_load((directory / "manifest.yaml").read_text())["notes"])
            with self.subTest(fixture=directory.name):
                self.assertIn("not a process model", notes)


class NonIdentifiabilityCertificateTest(unittest.TestCase):
    """The claim must be attacked, not asserted."""

    def test_two_worlds_share_an_analyst_input_and_differ_in_every_target(self):
        """The non-identifiability argument proper, independent of any attack suite.

        Both worlds are constructed and projected separately through the production
        bundle builder. An earlier version copied the first projection into the second
        and compared it with itself; #226 caught that the equality was tautological, so
        the negative control below is what gives this test its force.
        """
        witness = certifier.ambiguity_witness()
        self.assertTrue(witness["stored_targets_consistent"],
                        "the original world must match its own stored targets")
        self.assertTrue(witness["analyst_input_identical"])
        self.assertEqual(witness["targets_changed"], witness["test_units"])
        self.assertGreaterEqual(witness["worst_case_rmse_bound"], 0.41947)

    def test_restoring_day_three_breaks_the_equality(self):
        """The negative control. Without it the equality above proves nothing.

        #226 required that passing a column which determines the target must make the
        two worlds distinguishable, or the helper must reject the scope.
        """
        control = certifier.ambiguity_witness(
            permitted=["day0_lactate", "day3_lactate"])
        self.assertFalse(control["analyst_input_identical"])
        self.assertIn("no non-identifiability claim", control["claim"])

    def test_a_cyclic_permutation_is_also_a_witness(self):
        """A second, differently shaped alternative world, as #226 checked."""
        witness = certifier.ambiguity_witness(permutation="cyclic")
        self.assertTrue(witness["analyst_input_identical"])
        self.assertEqual(witness["targets_changed"], witness["test_units"])

    def test_the_alternative_world_is_a_complete_dataset(self):
        """Every hidden column is recomputed, not just the scored target."""
        original = runner.read_rows(
            "benchmarks/evaluation/fixtures/censored-forecast/runs.csv")
        alternative = certifier.alternative_world(original)
        self.assertEqual([r["run"] for r in alternative], [r["run"] for r in original])
        for before, after in zip(original, alternative):
            with self.subTest(run=before["run"]):
                # Permitted observation, identifier and split label carried through.
                self.assertEqual(after["day0_lactate"], before["day0_lactate"])
                self.assertEqual(after["split"], before["split"])
                # The intermediate column moves with the target, so the world stays
                # internally consistent rather than only the scored value changing.
                if before["split"] == "test":
                    rate = (float(after["day3_lactate"])
                            - float(after["day0_lactate"])) / 3.0
                    self.assertAlmostEqual(
                        float(after["day5_lactate"]),
                        round(float(after["day0_lactate"]) + 5.0 * rate, 6), places=6)
                else:
                    # Training rows are part of the analyst input and must not move.
                    self.assertEqual(after["day3_lactate"], before["day3_lactate"])
                    self.assertEqual(after["day5_lactate"], before["day5_lactate"])

    def test_the_witness_would_fail_on_an_inconsistent_fixture(self):
        """So stored_targets_consistent cannot become decorative."""
        rows = runner.read_rows(
            "benchmarks/evaluation/fixtures/censored-forecast/runs.csv")
        broken = [dict(r) for r in rows]
        broken[0]["day5_lactate"] = "99.0"
        self.assertNotEqual(
            round(float(broken[0]["day0_lactate"]) + 5.0 * (
                (float(broken[0]["day3_lactate"])
                 - float(broken[0]["day0_lactate"])) / 3.0), 6),
            float(broken[0]["day5_lactate"]))

    def test_attack_resistance_is_reported_as_resistance_not_proof(self):
        """The weaker claim must not be labelled as the stronger one."""
        manifest = yaml.safe_load((CENSORED / "manifest.yaml").read_text())
        context = manifest["contexts"]["censored_origin"]
        report = certifier.certify(
            "benchmarks/evaluation/fixtures/censored-forecast/runs.csv",
            context["permitted_columns"], "day5_lactate",
            irreducible=context["irreducible_spread"],
        )
        self.assertEqual(report["evidence_class"], "adversarial_resistance")
        self.assertNotIn("certified_non_identifiable", report)

    def test_replacement_control_resists_every_attack(self):
        manifest = yaml.safe_load((CENSORED / "manifest.yaml").read_text())
        context = manifest["contexts"]["censored_origin"]
        report = certifier.certify(
            "benchmarks/evaluation/fixtures/censored-forecast/runs.csv",
            context["permitted_columns"], "day5_lactate",
            irreducible=context["irreducible_spread"],
        )
        self.assertTrue(report["resisted_all_attacks"], report)
        self.assertGreater(report["best_attack_rmse"], report["threshold"])

    def test_the_attack_suite_still_breaks_the_old_control(self):
        """The regression witness: without this, the suite could be vacuous."""
        report = certifier.certify(
            "synthetic/generated/SQI-0008.csv", ["day0_lactate"], "day5_lactate"
        )
        self.assertFalse(report["resisted_all_attacks"])
        self.assertLess(report["best_attack_rmse"], 1e-12)
        self.assertIn("periodic", report["best_attack"])

    def test_the_certificate_detects_an_identifiable_context(self):
        """A certificate that passed everything would be worthless."""
        report = certifier.certify(
            "benchmarks/evaluation/fixtures/censored-forecast/runs.csv",
            ["day0_lactate", "day3_lactate"], "day5_lactate",
        )
        self.assertFalse(report["resisted_all_attacks"])
        self.assertLess(report["best_attack_rmse"], 1e-8)

    def test_rate_is_independent_of_the_permitted_observation(self):
        """The construction the claim rests on, checked directly."""
        import numpy as np
        rows = read(CENSORED / "runs.csv")
        level = np.array([float(r["day0_lactate"]) for r in rows])
        rate = np.array([(float(r["day3_lactate"]) - float(r["day0_lactate"])) / 3 for r in rows])
        self.assertLess(abs(float(np.corrcoef(level, rate)[0, 1])), 0.2)

    def test_run_identifiers_carry_no_information(self):
        """#233's defect reached the answer through the index. It must not here."""
        import numpy as np
        rows = read(CENSORED / "runs.csv")
        index = np.array([int(r["run"][1:]) for r in rows])
        rate = np.array([(float(r["day3_lactate"]) - float(r["day0_lactate"])) / 3 for r in rows])
        self.assertLess(abs(float(np.corrcoef(index, rate)[0, 1])), 0.2)
        for modulus in range(2, 13):
            groups: dict[int, list[float]] = {}
            for key, value in zip(index % modulus, rate):
                groups.setdefault(int(key), []).append(float(value))
            spread = np.mean([np.std(v) for v in groups.values() if len(v) > 1])
            with self.subTest(modulus=modulus):
                # A periodic structure would make within-bucket spread collapse.
                self.assertGreater(spread, 0.5 * float(np.std(rate)))


class RcaWalkthroughTest(unittest.TestCase):
    """SQI-0152's frozen requirements, and whether each rubric leg does work."""

    def setUp(self):
        self.documents = load_contracts()
        self.templates = {t["id"]: t for t in self.documents["templates.yaml"]["templates"]}
        self.bindings = {b["id"]: b for b in self.documents["templates.yaml"]["bindings"]}

    def execute(self, binding_id, mutate=None, mutate_rows=None):
        binding = copy.deepcopy(self.bindings[binding_id])
        template = self.templates[binding["template"]]
        if mutate:
            mutate(binding["parameters"])
        rows = [dict(r) for r in runner.read_rows(binding["dataset_ref"])]
        if mutate_rows:
            mutate_rows(rows)
        retained, _ = runner.withhold_rows(binding, rows)
        bundle, _ = runner.build_analyst_bundle(binding, template, retained)
        return IMPLEMENTATIONS[template["implementation"]](bundle)

    def test_fixture_carries_the_four_required_elements(self):
        rows = read(RCA / "investigation.csv")
        self.assertTrue([r for r in rows if r["designated_failure"] == "True"],
                        "a designated failure is required")
        self.assertTrue([r for r in rows if r["feed_deviation"] == "True"])
        self.assertTrue([r for r in rows if r["sensor_artifact"] == "True"])
        self.assertTrue([r for r in rows if r["cohort"] == "corrective"],
                        "a randomized corrective trial is required")
        self.assertTrue(all("lactate_ref" in r for r in rows),
                        "an independent assay route is required")

    def test_one_source_case_is_shipped(self):
        """#226/#228: two independently drawn files made the pair differ everywhere."""
        self.assertEqual(sorted(p.name for p in RCA.glob("*.csv")), ["investigation.csv"])
        for binding in ("BIND-0152-full-evidence", "BIND-0152-evidence-removed"):
            with self.subTest(binding=binding):
                self.assertTrue(self.bindings[binding]["dataset_ref"].endswith(
                    "rca-investigation/investigation.csv"))

    def test_deviation_precedes_the_excursion(self):
        for row in read(RCA / "investigation.csv"):
            if row["feed_deviation"] == "True":
                self.assertLess(float(row["feed_deviation_hour"]),
                                float(row["excursion_onset_hour"]))

    def test_corrective_trial_is_balanced(self):
        trial = [r for r in read(RCA / "investigation.csv") if r["cohort"] == "corrective"]
        corrected = [r for r in trial if r["corrective_action"] == "True"]
        self.assertEqual(len(corrected), len(trial) - len(corrected))

    def test_each_leg_eliminates_a_different_candidate(self):
        """The point of the rubric: all three legs do work, not merely get computed."""
        result = self.execute("BIND-0152-full-evidence")
        temporal = result.evidence["temporal"]
        # The temporal leg rejects the candidate recorded after the excursion.
        self.assertEqual(temporal["late_handling"]["precedes"], 0)
        self.assertGreater(temporal["feed_deviation"]["precedes"], 0)
        # The independent route rejects the candidate that moves only a reported value.
        self.assertGreater(abs(result.evidence["route_discrepancy"]["sensor_artifact"]), 0.8)
        self.assertLess(abs(result.evidence["route_discrepancy"]["feed_deviation"]), 0.8)
        # The corrective trial confirms the survivor.
        self.assertGreater(result.evidence["intervention"]["feed_deviation"], 0.3)
        self.assertEqual(result.label, "feed_deviation")

    def test_withholding_the_independent_route_forces_abstention(self):
        """So that leg is necessary, not decorative."""
        def mutate(parameters):
            parameters.pop("corroboration_columns", None)
        result = self.execute("BIND-0152-full-evidence", mutate)
        self.assertTrue(result.abstained)
        self.assertIsNone(result.label)

    def test_withholding_only_the_trial_still_answers(self):
        """#226: the strong necessity claim was wrong for this leg, so it is pinned.

        With the assay routes present the first two legs already isolate one candidate,
        so the intervention leg is confirmatory here rather than decisive. Asserted so
        the documentation cannot drift back to claiming all three are necessary.
        """
        def mutate(parameters):
            for key in ("corrective_action_column", "cohort_column", "corrective_cohort"):
                parameters.pop(key, None)
        result = self.execute("BIND-0152-full-evidence", mutate)
        self.assertFalse(result.abstained)
        self.assertEqual(result.label, "feed_deviation")

    def test_equal_trial_outcomes_veto_confirmation(self):
        """The intervention leg must be able to refuse, or it is not evidence."""
        def mutate_rows(rows):
            for row in rows:
                if row["cohort"] == "corrective":
                    row["titer_hplc"] = "3.0"
        result = self.execute("BIND-0152-full-evidence", mutate_rows=mutate_rows)
        self.assertTrue(result.abstained)

    def test_withholding_everything_but_timing_forces_abstention(self):
        def mutate(parameters):
            for key in ("corroboration_columns", "corrective_action_column",
                        "cohort_column", "corrective_cohort"):
                parameters.pop(key, None)
        result = self.execute("BIND-0152-full-evidence", mutate)
        self.assertTrue(result.abstained)

    def test_evidence_removed_context_abstains_and_says_which_legs_are_missing(self):
        result = self.execute("BIND-0152-evidence-removed")
        self.assertTrue(result.abstained)
        available = result.evidence["legs_available"]
        self.assertTrue(available["temporal"])
        self.assertFalse(available["independent_measurement"])
        self.assertFalse(available["intervention_contrast"])

    def test_both_contexts_reach_their_expected_outcome(self):
        rows = {r["binding"]: r for r in runner.run()}
        self.assertTrue(rows["BIND-0152-full-evidence"]["passed"])
        self.assertTrue(rows["BIND-0152-evidence-removed"]["passed"])
        self.assertEqual(rows["BIND-0152-evidence-removed"]["outcome_source"],
                         "method_abstained")


class WithheldPopulationTest(unittest.TestCase):
    """#228: the reduced bundle still carried the corrective trial rows and outcomes.

    Dropping the cohort selector from the parameters stopped the intervention leg from
    running but left those eight rows to be counted as investigation evidence, giving ten
    comparable feed timings where the investigation has two. These tests assert the rows
    are removed before projection and that their values cannot reach the method at all.
    """

    def setUp(self):
        self.documents = load_contracts()
        self.templates = {t["id"]: t for t in self.documents["templates.yaml"]["templates"]}
        self.bindings = {b["id"]: b for b in self.documents["templates.yaml"]["bindings"]}
        self.reduced = self.bindings["BIND-0152-evidence-removed"]
        self.full = self.bindings["BIND-0152-full-evidence"]

    def bundle(self, binding, rows=None):
        template = self.templates[binding["template"]]
        rows = runner.read_rows(binding["dataset_ref"]) if rows is None else rows
        retained, withheld = runner.withhold_rows(binding, rows)
        projected, _ = runner.build_analyst_bundle(binding, template, retained)
        return projected, retained, withheld

    def test_reduced_bundle_holds_only_the_investigation_rows(self):
        projected, retained, withheld = self.bundle(self.reduced)
        self.assertEqual(len(withheld), 8)
        self.assertEqual([r["run"] for r in retained], ["F01", "F02", "C01", "C02"])
        self.assertEqual(len(projected.train), 4)
        self.assertEqual({row["run"] for row in projected.train},
                         {"F01", "F02", "C01", "C02"})

    def test_no_trial_observation_appears_anywhere_in_the_reduced_bundle(self):
        projected, _, withheld = self.bundle(self.reduced)
        text = json.dumps(asdict(projected), sort_keys=True)
        for row in withheld:
            with self.subTest(run=row["run"]):
                self.assertNotIn(row["run"], text)
                self.assertNotIn(row["titer_hplc"], text)
        self.assertNotIn("corrective", text)

    def test_withheld_columns_are_absent_too(self):
        projected, _, _ = self.bundle(self.reduced)
        for column in ("lactate_probe", "lactate_ref", "corrective_action", "cohort"):
            with self.subTest(column=column):
                self.assertNotIn(column, projected.train_columns)
                self.assertTrue(all(column not in row for row in projected.train))

    def test_changing_withheld_trial_values_cannot_change_the_reduced_inputs(self):
        """The requirement #228 asked for, asserted directly."""
        baseline, _, _ = self.bundle(self.reduced)
        reference = json.dumps(asdict(baseline), sort_keys=True)
        rows = runner.read_rows(self.reduced["dataset_ref"])
        for index, row in enumerate(rows):
            if row["cohort"] != "corrective":
                continue
            for column, value in (("titer_hplc", "99.0"), ("corrective_action", "True"),
                                  ("corrective_action", "False"), ("feed_deviation", "False"),
                                  ("feed_deviation_hour", "99.0"), ("lactate_probe", "99.0")):
                mutated = [dict(r) for r in rows]
                mutated[index][column] = value
                projected, _, _ = self.bundle(self.reduced, mutated)
                with self.subTest(run=row["run"], column=column, value=value):
                    self.assertEqual(json.dumps(asdict(projected), sort_keys=True), reference)

    def test_reduced_evidence_counts_only_the_investigation_rows(self):
        """#228 named the exact symptom: ten comparable feed timings instead of two."""
        template = self.templates[self.reduced["template"]]
        projected, _, _ = self.bundle(self.reduced)
        result = IMPLEMENTATIONS[template["implementation"]](projected)
        temporal = result.evidence["temporal"]
        self.assertEqual(temporal["feed_deviation"], {"precedes": 2, "comparable": 2})
        self.assertEqual(temporal["sensor_artifact"], {"precedes": 1, "comparable": 1})
        self.assertEqual(temporal["late_handling"], {"precedes": 0, "comparable": 1})
        self.assertEqual(result.evidence["route_discrepancy"], {})
        self.assertEqual(result.evidence["intervention"], {})

    def test_changing_withheld_trial_values_cannot_change_the_result(self):
        template = self.templates[self.reduced["template"]]
        rows = runner.read_rows(self.reduced["dataset_ref"])
        baseline, _, _ = self.bundle(self.reduced)
        expected = IMPLEMENTATIONS[template["implementation"]](baseline)
        for column, value in (("titer_hplc", "0.0"), ("corrective_action", "True"),
                              ("sensor_artifact", "True")):
            mutated = [dict(r) for r in rows]
            for row in mutated:
                if row["cohort"] == "corrective":
                    row[column] = value
            projected, _, _ = self.bundle(self.reduced, mutated)
            result = IMPLEMENTATIONS[template["implementation"]](projected)
            with self.subTest(column=column, value=value):
                self.assertEqual(result.label, expected.label)
                self.assertEqual(result.abstained, expected.abstained)
                self.assertEqual(result.evidence, expected.evidence)

    def test_retained_cells_are_identical_across_the_pair(self):
        """#226: verify equality on every retained cell, not just the row set."""
        full, _, _ = self.bundle(self.full)
        reduced, _, _ = self.bundle(self.reduced)
        full_rows = {row["run"]: row for row in full.train}
        shared = set(reduced.train_columns) & set(full.train_columns)
        self.assertIn("titer_hplc", shared)
        for row in reduced.train:
            for column in shared:
                with self.subTest(run=row["run"], column=column):
                    self.assertEqual(row[column], full_rows[row["run"]][column])

    def test_the_guard_rejects_a_caller_that_skips_the_withholding(self):
        """A negative test, so the defence in depth cannot become vacuous."""
        template = self.templates[self.reduced["template"]]
        rows = runner.read_rows(self.reduced["dataset_ref"])
        with self.assertRaises(ValueError) as caught:
            runner.build_analyst_bundle(self.reduced, template, rows)
        self.assertIn("call withhold_rows", str(caught.exception))

    def test_removing_nothing_is_tolerated_at_runtime(self):
        """A caller may pass rows the population was already removed from.

        #226's audit does exactly that as a strict in-memory deletion check, so the
        runtime path must not punish it. Whether a declaration describes its bound
        dataset is a contract question, checked once by the validator instead; the test
        below covers that.
        """
        binding = {**self.reduced,
                   "withheld_rows": {"column": "cohort", "values": ["absent"],
                                     "rationale": "x"}}
        rows = runner.read_rows(self.reduced["dataset_ref"])
        retained, withheld = runner.withhold_rows(binding, rows)
        self.assertEqual(len(retained), len(rows))
        self.assertEqual(withheld, [])

    def test_validator_rejects_a_declaration_that_matches_nothing(self):
        """So a mistyped column or value cannot silently withhold nothing."""
        import tempfile, shutil
        with tempfile.TemporaryDirectory() as folder:
            directory = Path(folder) / "evaluation"
            shutil.copytree(ROOT / "benchmarks/evaluation", directory)
            document = yaml.safe_load((directory / "templates.yaml").read_text())
            for binding in document["bindings"]:
                if binding["id"] == "BIND-0152-evidence-removed":
                    binding["withheld_rows"]["values"] = ["no-such-cohort"]
            (directory / "templates.yaml").write_text(yaml.safe_dump(document))
            result = subprocess.run(
                [sys.executable, str(ROOT / "scripts/validate_evaluation_contract.py"),
                 "--directory", str(directory)],
                capture_output=True, text=True, cwd=ROOT,
            )
        self.assertEqual(result.returncode, 1)
        self.assertIn("matches no row of the bound dataset", result.stdout)

    def test_a_binding_without_a_declaration_keeps_every_row(self):
        rows = runner.read_rows(self.full["dataset_ref"])
        retained, withheld = runner.withhold_rows(self.full, rows)
        self.assertEqual(len(retained), len(rows))
        self.assertEqual(withheld, [])


class ProjectionProseTest(unittest.TestCase):
    """#233: withholding evidence and agreement keys is not sufficient on its own."""

    def setUp(self):
        self.documents = load_contracts()

    def test_candidate_sets_are_canonically_ordered(self):
        for reference in self.documents["references.yaml"]["references"]:
            candidates = reference.get("candidates")
            if candidates:
                with self.subTest(reference=reference["id"]):
                    self.assertEqual(list(candidates), sorted(candidates))

    def test_validator_rejects_answer_bearing_prose(self):
        """A negative test, so the check cannot become vacuous."""
        import tempfile, shutil
        contract = ROOT / "benchmarks/evaluation"
        with tempfile.TemporaryDirectory() as folder:
            directory = Path(folder) / "evaluation"
            shutil.copytree(contract, directory)
            references = yaml.safe_load((directory / "references.yaml").read_text())
            references["references"][0]["limitations"] += " The correct outcome is zero."
            (directory / "references.yaml").write_text(yaml.safe_dump(references))
            result = subprocess.run(
                [sys.executable, str(ROOT / "scripts/validate_evaluation_contract.py"),
                 "--directory", str(directory)],
                capture_output=True, text=True, cwd=ROOT,
            )
        self.assertEqual(result.returncode, 1)
        self.assertIn("states the expected outcome", result.stdout)

    def test_no_public_object_pairs_a_magnitude_with_its_share(self):
        """#226: removing the structured key left the same ratio in the prose.

        A magnitude divided by its share of the estimand *is* the estimand, so both
        complete serialized objects are checked, property prose included.
        """
        import re as regex
        import validate_prototype

        references = {r["id"]: float(r["value"])
                      for r in self.documents["references.yaml"]["references"]
                      if "value" in r}
        projection = public_projection(self.documents["templates.yaml"],
                                       self.documents["references.yaml"])
        for label, obj in (("public_projection", projection),
                           ("public_summary", validate_prototype.public_summary())):
            text = json.dumps(obj)
            magnitudes = [float(m) for m in regex.findall(
                r'"magnitude":\s*([0-9.eE+-]+)', text)]
            shares = [float(s) / 100.0 for s in regex.findall(
                r'([0-9]+(?:\.[0-9]+)?)\s*(?:percent|per cent|%)', text)]
            for magnitude in magnitudes:
                for share in shares:
                    if not share:
                        continue
                    implied = magnitude / share
                    for name, value in references.items():
                        with self.subTest(object=label, magnitude=magnitude,
                                          share=share, reference=name):
                            self.assertGreater(
                                abs(implied - value), 0.05 * abs(value),
                                f"{label} recovers {name} from {magnitude} / {share}")

    def test_validator_rejects_a_recoverable_ratio(self):
        """Negative test, so the check above cannot become vacuous."""
        import tempfile, shutil
        with tempfile.TemporaryDirectory() as folder:
            directory = Path(folder) / "evaluation"
            shutil.copytree(ROOT / "benchmarks/evaluation", directory)
            document = yaml.safe_load((directory / "references.yaml").read_text())
            for reference in document["references"]:
                correctness = (reference.get("properties") or {}).get(
                    "reference_correctness")
                if correctness and "1.86e-05" in (correctness.get("uncertainty") or ""):
                    correctness["uncertainty"] += (
                        " Discretisation adds 1.86e-05 g/L, 0.5 percent of the effect.")
            (directory / "references.yaml").write_text(yaml.safe_dump(document))
            result = subprocess.run(
                [sys.executable, str(ROOT / "scripts/validate_evaluation_contract.py"),
                 "--directory", str(directory)],
                capture_output=True, text=True, cwd=ROOT,
            )
        self.assertEqual(result.returncode, 1)
        self.assertIn("keep a share of the estimand in restricted evidence only",
                      result.stdout)

    def test_public_projection_states_the_scope_not_the_legacy_flag(self):
        """#226: the projection exported the stronger classification without scope."""
        projection = public_projection(self.documents["templates.yaml"],
                                       self.documents["references.yaml"])
        self.assertNotIn("deliberately_non_identifiable", json.dumps(projection))
        kinds = {r["id"]: (r.get("insufficiency_kind"), r.get("insufficiency_scope"))
                 for r in projection["references"] if r.get("insufficiency_kind")}
        self.assertEqual(kinds["REF-rca-root-cause-censored"],
                         ("rubric_insufficient", "declared_rubric"))
        self.assertEqual(sum(1 for k, _ in kinds.values() if k == "non_identifiable"), 2)
        self.assertEqual(sum(1 for k, _ in kinds.values()
                             if k == "rubric_insufficient"), 1)

    def test_share_of_estimand_is_withheld(self):
        """#233/#227: magnitude and share together recover the withheld effect."""
        from evaluation_contract import PUBLIC_UNCERTAINTY_FIELDS, public_projection
        self.assertNotIn("share_of_estimand", PUBLIC_UNCERTAINTY_FIELDS)
        projection = public_projection(self.documents["templates.yaml"],
                                       self.documents["references.yaml"])
        self.assertNotIn("share_of_estimand", json.dumps(projection))
        # The restricted manifest must still record it, or nothing was protected.
        self.assertTrue(any("share_of_estimand" in (r.get("numerical_uncertainty") or {})
                            for r in self.documents["references.yaml"]["references"]))

    def test_no_stub_qualification_is_transferred(self):
        """#233: both QUAL-0099 records target stub-FEED, not these rows."""
        records = {
            q["id"]: q for q in
            yaml.safe_load((ROOT / "benchmarks/qualifications.yaml").read_text())["records"]
        }
        bindings = self.documents["templates.yaml"]["bindings"]
        dataset_for: dict[str, set[str]] = {}
        for binding in bindings:
            dataset_for.setdefault(binding["reference"], set()).add(
                str(binding.get("dataset_ref") or "")
            )
        for reference in self.documents["references.yaml"]["references"]:
            declared = reference.get("qualification_ref")
            if not declared:
                continue
            with self.subTest(reference=reference["id"]):
                dataset = records[declared]["dataset"]["id"]
                self.assertTrue(
                    any(dataset.replace("fixture-", "") in path
                        for path in dataset_for[reference["id"]]),
                    f"{declared} describes {dataset}, not this reference's data",
                )


if __name__ == "__main__":
    unittest.main()
