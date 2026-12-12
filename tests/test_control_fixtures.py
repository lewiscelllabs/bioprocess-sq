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
import hashlib
import subprocess
import sys
import unittest
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import certify_non_identifiability as certifier  # noqa: E402
import run_template_pilot as runner  # noqa: E402
from evaluation_contract import load_contracts  # noqa: E402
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

    def test_replacement_control_resists_every_attack(self):
        manifest = yaml.safe_load((CENSORED / "manifest.yaml").read_text())
        context = manifest["contexts"]["censored_origin"]
        report = certifier.certify(
            "benchmarks/evaluation/fixtures/censored-forecast/runs.csv",
            context["permitted_columns"], "day5_lactate",
            irreducible=context["irreducible_spread"],
        )
        self.assertTrue(report["certified_non_identifiable"], report)
        self.assertGreater(report["best_attack_rmse"], report["threshold"])

    def test_the_attack_suite_still_breaks_the_old_control(self):
        """The regression witness: without this, the suite could be vacuous."""
        report = certifier.certify(
            "synthetic/generated/SQI-0008.csv", ["day0_lactate"], "day5_lactate"
        )
        self.assertFalse(report["certified_non_identifiable"])
        self.assertLess(report["best_attack_rmse"], 1e-12)
        self.assertIn("periodic", report["best_attack"])

    def test_the_certificate_detects_an_identifiable_context(self):
        """A certificate that passed everything would be worthless."""
        report = certifier.certify(
            "benchmarks/evaluation/fixtures/censored-forecast/runs.csv",
            ["day0_lactate", "day3_lactate"], "day5_lactate",
        )
        self.assertFalse(report["certified_non_identifiable"])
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

    def execute(self, binding_id, mutate=None):
        binding = copy.deepcopy(self.bindings[binding_id])
        template = self.templates[binding["template"]]
        if mutate:
            mutate(binding["parameters"])
        rows = runner.read_rows(binding["dataset_ref"])
        bundle, _ = runner.build_analyst_bundle(binding, template, rows)
        return IMPLEMENTATIONS[template["implementation"]](bundle)

    def test_fixture_carries_the_four_required_elements(self):
        rows = read(RCA / "clear.csv")
        self.assertTrue([r for r in rows if r["designated_failure"] == "True"],
                        "a designated failure is required")
        self.assertTrue([r for r in rows if r["feed_deviation"] == "True"])
        self.assertTrue([r for r in rows if r["sensor_artifact"] == "True"])
        self.assertTrue([r for r in rows if r["cohort"] == "corrective"],
                        "a randomized corrective trial is required")
        self.assertTrue(all("lactate_ref" in r for r in rows),
                        "an independent assay route is required")

    def test_deviation_precedes_the_excursion(self):
        for row in read(RCA / "clear.csv"):
            if row["feed_deviation"] == "True":
                self.assertLess(float(row["feed_deviation_hour"]),
                                float(row["excursion_onset_hour"]))

    def test_corrective_trial_is_balanced(self):
        trial = [r for r in read(RCA / "clear.csv") if r["cohort"] == "corrective"]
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
        """So the leg is necessary, not decorative."""
        def mutate(parameters):
            parameters.pop("corroboration_columns", None)
        result = self.execute("BIND-0152-full-evidence", mutate)
        self.assertTrue(result.abstained)
        self.assertIsNone(result.label)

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

    def test_restoring_the_legs_makes_the_ambiguous_scenario_determinate(self):
        """Confirms the abstention is caused by the withheld evidence, not the data."""
        def mutate(parameters):
            parameters["cohort_column"] = "cohort"
            parameters["corrective_action_column"] = "corrective_action"
            parameters["corrective_cohort"] = "corrective"
            parameters["corroboration_columns"] = ["lactate_probe", "lactate_ref"]
        result = self.execute("BIND-0152-evidence-removed", mutate)
        self.assertFalse(result.abstained)
        self.assertEqual(result.label, "feed_deviation")

    def test_both_contexts_reach_their_expected_outcome(self):
        rows = {r["binding"]: r for r in runner.run()}
        self.assertTrue(rows["BIND-0152-full-evidence"]["passed"])
        self.assertTrue(rows["BIND-0152-evidence-removed"]["passed"])
        self.assertEqual(rows["BIND-0152-evidence-removed"]["outcome_source"],
                         "method_abstained")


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
