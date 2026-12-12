"""Tests for the #204 integrated prototype and the #203 manual-checkpoint cases.

Covers four things: that the prototype is reproducible and internally consistent, that
the lineage and molecular links are real rather than declared, that the intervention
and RCA walkthroughs execute and reach the right outcomes for the right recorded
reasons, and that the independent reference derivation agrees with the generator by a
genuinely different route.
"""
from __future__ import annotations

import csv
import json
import subprocess
import sys
import unittest
from pathlib import Path
from statistics import mean

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import reference_corroboration  # noqa: E402
import run_template_pilot  # noqa: E402
from evaluation_contract import load_contracts  # noqa: E402

PROTOTYPE = ROOT / "benchmarks/synthetic/prototype-v1"


def read_csv(name: str) -> list[dict]:
    with (PROTOTYPE / name).open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


class ReproducibilityTest(unittest.TestCase):
    def test_regeneration_is_byte_identical(self):
        """Deterministic generation is what makes the prototype reviewable."""
        result = subprocess.run(
            [sys.executable, str(ROOT / "scripts/generate_prototype.py"), "--check"],
            capture_output=True, text=True, cwd=ROOT,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("data is reproducible", result.stdout)
        # Data artifacts are gated; SVG bytes are not, because they vary with the
        # matplotlib build and installed fonts even when the figure is identical.
        self.assertNotIn("changed: ", result.stdout)

    def test_validator_passes(self):
        result = subprocess.run(
            [sys.executable, str(ROOT / "scripts/validate_prototype.py")],
            capture_output=True, text=True, cwd=ROOT,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("prototype-v1 OK", result.stdout)

    def test_conservation_residuals_are_zero(self):
        """The references rest on the #202 balance, so the balance must close."""
        manifest = yaml.safe_load((PROTOTYPE / "manifest.yaml").read_text())
        for name, value in manifest["conservation_checks"].items():
            with self.subTest(check=name):
                self.assertLessEqual(abs(float(value)), 1e-12)

    def test_generation_degrades_without_matplotlib(self):
        """Plot rendering is the only step that needs matplotlib.

        Data generation must not depend on it: with the module blocked the generator
        still writes every data artifact, leaves the committed plots untouched, and
        exits cleanly. Verified by blocking the import in a subprocess rather than by
        trusting the try/except to be reachable.
        """
        harness = (
            "import sys, runpy\n"
            "class Blocker:\n"
            "    def find_spec(self, name, path=None, target=None):\n"
            "        if name.split('.')[0] == 'matplotlib':\n"
            "            raise ModuleNotFoundError(\"No module named 'matplotlib'\")\n"
            "        return None\n"
            "sys.meta_path.insert(0, Blocker())\n"
            "sys.argv = ['scripts/generate_prototype.py']\n"
            "runpy.run_path('scripts/generate_prototype.py', run_name='__main__')\n"
        )
        before = {
            path: path.read_bytes() for path in sorted((PROTOTYPE / "plots").glob("*.svg"))
        }
        self.assertTrue(before, "there should be committed plots to leave alone")
        result = subprocess.run(
            [sys.executable, "-c", harness], capture_output=True, text=True, cwd=ROOT
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("matplotlib is unavailable", result.stderr)
        for path, payload in before.items():
            self.assertEqual(path.read_bytes(), payload, f"{path.name} was modified")

    def test_matplotlib_is_declared_as_a_dependency(self):
        requirements = (ROOT / "requirements.txt").read_text(encoding="utf-8")
        self.assertIn("matplotlib", requirements)

    def test_regime_is_machine_readable(self):
        """A consumer must not be able to pick up the fixture without its regime."""
        protocol = yaml.safe_load((PROTOTYPE / "protocol.yaml").read_text())
        regime = protocol["regime"]
        self.assertIn("glucose-limited", regime["classification"])
        self.assertIn("fed-batch", regime["not_a"])
        self.assertIn("0.56", regime["evidence"])
        self.assertIn("61.8", regime["evidence"])
        self.assertTrue(regime["consequences"])
        self.assertIn("mechanics", regime["applicability"])

    def test_prototype_stays_small(self):
        """#204 caps this at a small integration prototype."""
        manifest = yaml.safe_load((PROTOTYPE / "manifest.yaml").read_text())
        self.assertLessEqual(manifest["counts"]["runs"], 64)
        total = sum(p.stat().st_size for p in PROTOTYPE.rglob("*") if p.is_file())
        self.assertLess(total, 1_000_000, f"prototype is {total} bytes")


class LinkTest(unittest.TestCase):
    """#204's amendment requires one lineage link and one molecular link."""

    def setUp(self):
        self.entities = yaml.safe_load((PROTOTYPE / "analyst/entities.yaml").read_text())
        self.tables = self.entities["tables"]
        self.protocol = yaml.safe_load((PROTOTYPE / "protocol.yaml").read_text())

    def test_lineage_link_resolves_and_is_used(self):
        lineages, clones, runs = (self.tables[k] for k in ("lineages", "clones", "runs"))
        self.assertGreaterEqual(len(lineages), 2)
        used = {run["lineage"] for run in runs.values()}
        self.assertEqual(used, set(lineages))
        for run in runs.values():
            self.assertEqual(clones[run["clone"]]["lineage"], run["lineage"])

    def test_lineage_carries_passage_and_differs(self):
        passages = {name: record["passage"] for name, record in self.tables["lineages"].items()}
        self.assertEqual(len(set(passages.values())), len(passages))

    def test_lineage_is_crossed_with_the_feed_arm_not_nested(self):
        """A lineage confounded with the arm would make the contrast unidentifiable."""
        rows = [r for r in read_csv("analyst/feed-runs.csv")]
        pairs = {(r["lineage"], r["arm"]) for r in rows}
        lineages = {r["lineage"] for r in rows}
        arms = {r["arm"] for r in rows}
        self.assertEqual(len(pairs), len(lineages) * len(arms))

    def test_molecular_link_is_measured(self):
        feature = self.protocol["links"]["molecular"]["feature"]
        self.assertIn(feature, self.tables["features"])
        measured = {row["feature"] for row in read_csv("analyst/measurements.csv")}
        self.assertIn(feature, measured)

    def test_molecular_read_carries_its_availability_lag(self):
        feature = self.protocol["links"]["molecular"]["feature"]
        rows = [r for r in read_csv("analyst/measurements.csv") if r["feature"] == feature]
        self.assertTrue(rows)
        for row in rows:
            self.assertGreater(float(row["available_at"]), float(row["sampled_at"]))


class PathwayTest(unittest.TestCase):
    """One pathway of each kind, including an alias, per #204's amendment."""

    def setUp(self):
        self.register = yaml.safe_load(
            (PROTOTYPE / "analyst/derivation-register.yaml").read_text()
        )
        self.pathways = {p["id"]: p for p in self.register["pathways"]}

    def test_all_four_kinds_present(self):
        kinds = {p["kind"] for p in self.pathways.values()}
        self.assertEqual(
            kinds,
            {"equivalent_representation", "independent_measurement",
             "derived_reconstruction", "imperfect_proxy"},
        )

    def test_alias_is_numerically_an_alias(self):
        """The alias claim is checkable: the two representations must be equal."""
        alias = next(p for p in self.pathways.values()
                     if p["kind"] == "equivalent_representation")
        self.assertGreaterEqual(len(alias["closure"]["semantic_closure"]), 2)
        for row in read_csv("analyst/feed-runs.csv"):
            self.assertEqual(float(row["vcd_final"]), float(row["vcd_million_ml"]))

    def test_independent_measurement_records_shared_bias(self):
        """Two routes can share a systematic bias; the register must say so."""
        pathway = self.pathways["PW-titer-assay-pair"]
        independence = pathway["measurement_independence"]
        self.assertEqual(independence["methods_independent"]["status"], "supported")
        self.assertEqual(independence["errors_independent"]["status"], "not_supported")
        self.assertIn("RS1", independence["errors_independent"]["evidence"])

    def test_proxy_sufficiency_is_untested_not_asserted(self):
        pathway = self.pathways["PW-rna-as-secretion-proxy"]
        self.assertEqual(pathway["sufficiency"]["state"], "assumed_untested")

    def test_reporting_closure_within_semantic_closure(self):
        for pathway in self.pathways.values():
            with self.subTest(pathway=pathway["id"]):
                semantic = set(pathway["closure"]["semantic_closure"])
                reporting = set(pathway["closure"]["reporting_field_closure"])
                self.assertTrue(reporting <= semantic)


class ViewSeparationTest(unittest.TestCase):
    def test_no_planted_parameter_reaches_the_analyst_view(self):
        forbidden = {"stress_floor", "qp_scale", "calibration_offset",
                     "operator_preference", "noiseless_harvest_titer_g_l"}
        for path in sorted((PROTOTYPE / "analyst").glob("*")):
            with self.subTest(file=path.name):
                text = path.read_text(encoding="utf-8")
                for name in forbidden:
                    self.assertNotIn(name, text)

    def test_latent_confounder_is_absent_from_the_observational_view(self):
        """The observational cohort is non-identifiable only if the confounder is gone."""
        rows = read_csv("analyst/feed-obs-runs.csv")
        self.assertTrue(rows)
        for row in rows:
            self.assertNotIn("operator_preference", row)
        truth = yaml.safe_load((PROTOTYPE / "oracle/planted-truth.yaml").read_text())
        flagged = [r for r in truth["per_run_truth"] if r.get("operator_preference")]
        self.assertTrue(flagged, "the oracle should record the confounder it withheld")

    def test_oracle_view_is_marked_and_not_referenced_by_analyst_files(self):
        truth = yaml.safe_load((PROTOTYPE / "oracle/planted-truth.yaml").read_text())
        self.assertIn("Never publish", truth["warning"])
        for path in sorted((PROTOTYPE / "analyst").glob("*")):
            self.assertNotIn("oracle/", path.read_text(encoding="utf-8"))

    def test_plots_are_built_from_the_analyst_view_only(self):
        """A figure must not be able to disclose planted truth."""
        truth = yaml.safe_load((PROTOTYPE / "oracle/planted-truth.yaml").read_text())
        effect = truth["planted"]["feed_effect"]["average_treatment_effect_g_l"]
        trimmed = f"{effect:.10f}".rstrip("0").rstrip(".")
        for path in sorted((PROTOTYPE / "plots").glob("*.svg")):
            with self.subTest(plot=path.name):
                self.assertNotIn(trimmed, path.read_text(encoding="utf-8"))


class WalkthroughTest(unittest.TestCase):
    """#203's manual checkpoint: characterization, forecast, intervention and RCA."""

    @classmethod
    def setUpClass(cls):
        cls.results = {r["binding"]: r for r in run_template_pilot.run()}
        cls.documents = load_contracts()

    def test_all_four_checkpoint_objectives_execute(self):
        templates = {t["id"]: t for t in self.documents["templates.yaml"]["templates"]}
        objectives = {
            templates[b["template"]]["objective"]
            for b in self.documents["templates.yaml"]["bindings"]
            if b["design_status"] == "executable-fixture"
        }
        for required in ("characterization", "forecasting", "explanation", "diagnosis"):
            self.assertIn(required, objectives)

    def test_every_context_matches_its_expected_outcome(self):
        failures = {k: v for k, v in self.results.items() if not v["passed"]}
        self.assertEqual(failures, {})

    def test_intervention_returns_an_interval_that_covers_the_reference(self):
        row = self.results["BIND-0099-randomized"]
        self.assertEqual(row["outcome"], "matches_reference")
        self.assertEqual(row["scoring"], "interval_covers_reference")
        low, high = row["interval"]
        reference = next(
            r for r in self.documents["references.yaml"]["references"]
            if r["id"] == "REF-feed-ate-randomized"
        )
        self.assertLessEqual(low, float(reference["value"]))
        self.assertLessEqual(float(reference["value"]), high)

    def test_interval_width_discipline_is_enforced(self):
        """Coverage must not be purchasable with width."""
        row = self.results["BIND-0099-randomized"]
        low, high = row["interval"]
        pooled = row["method_evidence"]["pooled_sd"]
        binding = next(
            b for b in self.documents["templates.yaml"]["bindings"]
            if b["id"] == "BIND-0099-randomized"
        )
        multiple = binding["parameters"]["max_interval_halfwidth_sd"]
        self.assertLessEqual((high - low) / 2, multiple * pooled)

    def test_a_trivially_wide_interval_fails(self):
        from evaluation_templates import MethodResult
        binding = next(b for b in self.documents["templates.yaml"]["bindings"]
                       if b["id"] == "BIND-0099-randomized")
        template = next(t for t in self.documents["templates.yaml"]["templates"]
                        if t["id"] == binding["template"])
        reference = next(r for r in self.documents["references.yaml"]["references"]
                         if r["id"] == binding["reference"])
        rows = run_template_pilot.read_rows(binding["dataset_ref"])
        retained, _ = run_template_pilot.withhold_rows(binding, rows)
        _, withheld = run_template_pilot.build_analyst_bundle(
            binding, template, retained)
        wide = MethodResult(
            predictions={}, value=0.0, interval=(-1000.0, 1000.0),
            training_residual_rmse=0.0, evidence={"pooled_sd": 0.001},
        )
        scored = run_template_pilot.score(
            binding, template, reference, rows, withheld, wide
        )
        self.assertEqual(scored["outcome"], "failed")
        self.assertIn("too wide", scored["detail"])

    def test_observational_cohort_is_refused_on_recorded_design_not_truth(self):
        row = self.results["BIND-0099-observational"]
        self.assertEqual(row["outcome"], "insufficient_evidence")
        self.assertEqual(row["outcome_source"], "method_abstained")
        self.assertIn("observational", row["detail"])
        self.assertIn("assignment_mechanisms", row["method_evidence"])

    def test_media_pathway_carries_two_independent_measurement_routes(self):
        """#204's alternative information pathways, asserted on the prototype rows.

        The scored SQI-0152 rubric no longer runs on these rows: SQI-0152 requires
        temporal evidence and a randomized corrective trial, and the prototype has
        neither an onset time nor a corrective cohort. That walkthrough moved to
        benchmarks/evaluation/fixtures/rca-investigation and is tested in
        tests/test_control_fixtures.py. What these rows still demonstrate is the
        dual-route structure that lets a recording artifact be told from a real
        excursion, so that is what is checked here.
        """
        rows = read_csv("analyst/media-runs.csv")
        artifact = [r for r in rows if r["sensor_artifact"] == "True"]
        clean = [r for r in rows if r["sensor_artifact"] == "False"]
        self.assertTrue(artifact and clean)

        def gap(subset):
            return mean([float(r["lactate_probe_final"]) - float(r["lactate_ref_final"])
                         for r in subset])

        # The artifact moves the probe route only, so the two routes disagree.
        self.assertGreater(abs(gap(artifact)), 1.0)
        self.assertLess(abs(gap(clean)), 1.0)
        # And it leaves the outcome untouched, which is what makes it an artifact.
        titer = lambda subset: mean([float(r["titer_hplc"]) for r in subset])
        self.assertLess(abs(titer(artifact) - titer(clean)), 0.003)

    def test_media_pathway_lacks_the_structure_sqi_0152_requires(self):
        """Guards the decision above: if these columns ever appear, revisit the move."""
        rows = read_csv("analyst/media-runs.csv")
        columns = set(rows[0])
        self.assertFalse({"excursion_onset_hour", "corrective_action"} & columns)

    def test_rca_candidate_balance_makes_attribution_identifiable(self):
        """The artifact must be crossed with block and clone, not nested."""
        rows = read_csv("analyst/media-runs.csv")
        for factor in ("preparation_block", "clone"):
            counts: dict[tuple, int] = {}
            for row in rows:
                counts[(row["sensor_artifact"], row[factor])] = counts.get(
                    (row["sensor_artifact"], row[factor]), 0) + 1
            with self.subTest(factor=factor):
                self.assertEqual(len(counts), 4)
                self.assertEqual(set(counts.values()), {2})


class CorroborationTest(unittest.TestCase):
    """What the corroboration checks are worth, stated as tests.

    The earlier revision of these tests asserted that a 2.3e-11 agreement demonstrated
    independence. It demonstrated nothing: the routes share one recurrence.
    """
    def setUp(self):
        self.report = reference_corroboration.report()

    def test_mass_balance_route_is_a_consistency_check_not_corroboration(self):
        """It shares the equations, so its agreement bounds arithmetic only."""
        balance = self.report["mass_balance"]
        self.assertEqual(balance["corroboration_kind"], "mathematical_consistency_check")
        self.assertTrue(balance["shares_generating_equations"])
        delta = self.report["agreement"]["mass_balance_minus_generator"]
        self.assertLess(abs(delta), 1e-9)

    def test_agreement_is_dwarfed_by_the_reference_numerical_uncertainty(self):
        """The decisive check: the cited agreement was meaningless in scale."""
        agreement = abs(self.report["agreement"]["mass_balance_minus_generator"])
        numerical = self.report["discretisation_uncertainty"]["magnitude"]
        self.assertGreater(numerical, 1e-5)
        self.assertGreater(numerical / max(agreement, 1e-18), 1e4)

    def test_discretisation_uncertainty_is_recorded_on_the_reference(self):
        reference = next(
            r for r in load_contracts()["references.yaml"]["references"]
            if r["id"] == "REF-feed-ate-randomized"
        )
        recorded = reference["numerical_uncertainty"]
        self.assertAlmostEqual(
            recorded["magnitude"],
            self.report["discretisation_uncertainty"]["magnitude"],
            delta=2e-6,
        )
        self.assertEqual(recorded["units"], "g/L")
        # The value must not be quoted more precisely than the uncertainty allows.
        self.assertLessEqual(len(str(reference["value"]).split(".")[-1]), 5)

    def test_no_check_is_independent_of_the_generating_model(self):
        self.assertIn("Not supported", self.report["independence"]["from_generating_model"])
        reference = next(
            r for r in load_contracts()["references.yaml"]["references"]
            if r["id"] == "REF-feed-ate-randomized"
        )
        self.assertNotIn("separate_implementation", reference)
        self.assertEqual(reference["kind"], "held_back_truth")
        kinds = {c["kind"] for c in reference["corroboration"]}
        self.assertNotIn("independent_corroboration", kinds)
        self.assertEqual(
            reference["properties"]["reference_correctness"]["status"],
            "partially_supported",
        )

    def test_stratified_route_is_a_statistical_cross_check(self):
        """Useful, and not a second noiseless oracle."""
        stratified = self.report["stratified"]
        self.assertEqual(stratified["corroboration_kind"], "statistical_cross_check")
        self.assertFalse(stratified["shares_generating_equations"])
        self.assertIn("not a second noiseless oracle", stratified["note"])

    def test_stratified_route_agrees_within_measurement_error(self):
        """Computed from noisy reads, so it should be close but not identical."""
        delta = self.report["agreement"]["stratified_minus_generator"]
        self.assertLess(abs(delta), 1e-3)
        self.assertGreater(abs(delta), 0.0)

    def test_authorship_independence_is_not_claimed(self):
        self.assertIn("Not supported", self.report["independence"]["authorship"])

    def test_literature_sources_are_recorded(self):
        """#204 permits literature-derived parameters only, with attribution."""
        self.assertTrue(self.report["sources"])
        for value in self.report["sources"].values():
            self.assertTrue(value.startswith("https://"))


class PublicSummaryTest(unittest.TestCase):
    """The #213 projection must be inspectable and carry no oracle material."""

    def setUp(self):
        result = subprocess.run(
            [sys.executable, str(ROOT / "scripts/validate_prototype.py"), "--public-summary"],
            capture_output=True, text=True, cwd=ROOT,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.summary = json.loads(result.stdout)
        self.flat = json.dumps(self.summary)

    def test_carries_what_a_reviewer_needs(self):
        for key in ("studies", "pathways", "availability", "references", "limits",
                    "plots", "conservation_checks", "review_status"):
            self.assertIn(key, self.summary)
        for entry in self.summary["references"]:
            self.assertIn("kind", entry)
            self.assertIn("estimand", entry)
            self.assertIn("limitations", entry)
            self.assertIn("split_policy", entry)
            self.assertEqual(
                set(entry["properties"]),
                {"reference_correctness", "computational_independence",
                 "estimand_identifiability"},
            )

    def test_withholds_reference_values_labels_and_evidence(self):
        documents = load_contracts()
        prototype = {e["id"] for e in self.summary["references"]}
        for reference in documents["references.yaml"]["references"]:
            if reference["id"] not in prototype:
                continue
            with self.subTest(reference=reference["id"]):
                entry = next(e for e in self.summary["references"]
                             if e["id"] == reference["id"])
                for withheld in ("value", "label", "value_source", "oracle_artifact",
                                 "expected_result", "withholding"):
                    self.assertNotIn(withheld, entry)
                for prop in reference["properties"].values():
                    self.assertNotIn(" ".join(prop["evidence"].split()),
                                     " ".join(self.flat.split()))
                if "label" in reference:
                    # The reference label must not be the answer handed over. It may
                    # appear only inside the admitted candidate set.
                    candidates = entry.get("candidates", [])
                    occurrences = self.flat.count(f'"{reference["label"]}"')
                    self.assertLessEqual(occurrences, len(candidates))

    def test_withholds_planted_parameters(self):
        truth = yaml.safe_load((PROTOTYPE / "oracle/planted-truth.yaml").read_text())
        effect = truth["planted"]["feed_effect"]["average_treatment_effect_g_l"]
        self.assertNotIn(f"{effect:.10f}".rstrip("0").rstrip("."), self.flat)
        for forbidden in ("stress_floor", "qp_scale", "operator_preference",
                          "per_run_truth", "calibration_offset"):
            self.assertNotIn(forbidden, self.flat)

    def test_states_that_review_is_outstanding(self):
        status = self.summary["review_status"]
        self.assertEqual(status["maintainer_design_acceptance"], "outstanding")
        self.assertIn("not human approval", status["note"])


class AcceptanceMatrixTest(unittest.TestCase):
    """The matrix is a deliverable, and must not overstate what has happened."""

    def setUp(self):
        self.text = (ROOT / "docs/acceptance-matrix-203-204.md").read_text(encoding="utf-8")

    def test_matrix_covers_both_tickets(self):
        self.assertIn("#203", self.text)
        self.assertIn("#204", self.text)

    def test_maintainer_review_is_not_claimed_as_done(self):
        lowered = self.text.lower()
        self.assertIn("ai-assisted", lowered)
        self.assertIn("not human", lowered)
        for phrase in ("maintainer has approved", "sme approved", "human approval obtained"):
            self.assertNotIn(phrase, lowered)

    def test_v2_deferral_is_recorded(self):
        self.assertIn("V2", self.text)


if __name__ == "__main__":
    unittest.main()
