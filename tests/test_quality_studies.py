"""Checks for #209's tranche fixture and sealed temporal views."""
import hashlib
import json
from pathlib import Path
from statistics import mean
from tempfile import TemporaryDirectory
import unittest

from scripts.generate_quality_studies import SOURCE, build, coverage, generate, load_yaml
from scripts.quality_study_evidence import handling_reference, reference_manifest
from scripts.quality_study_inputs import FixtureInputs, MolecularRead, project


class QualityStudiesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.config = load_yaml(SOURCE / "config.yaml")
        cls.doc, cls.refs, cls.split = build(cls.config, FixtureInputs())
        cls.t = cls.doc["tables"]
        cls.clock = cls.config["clock_hours"]

    def test_repeatable_and_group_disjoint(self):
        self.assertEqual((self.doc, self.refs, self.split), build(self.config, FixtureInputs()))
        t = self.t
        for field in ("site", "campaign", "unit", "clone", "lineage"):
            train = {t["runs"][r][field] for r in self.split["train"]}
            test = {t["runs"][r][field] for r in self.split["test"]}
            self.assertFalse(train & test, field)

    def test_release_and_abort_do_not_leak(self):
        test = self.split["test"]
        origin = self.clock["forecast"]
        projected = project(self.t, test, origin)
        self.assertEqual(set(projected["runs"]), set(test))
        for row in projected["measurements"]:
            self.assertLessEqual(max(row["sampled_at"], row["available_at"]), origin)
            self.assertNotIn(row["feature"], ("titer", "aggregate_sec", "glycan_main"))
        late_proteins = [row for row in project(self.t, test, self.clock["harvest"])["measurements"]
                         if row["feature"] == "stress_protein" and row["available_at"] > origin]
        self.assertTrue(late_proteins)
        self.assertNotIn("abort", {event["kind"] for event in projected["events"]})
        self.assertNotIn("harvest", {event["kind"] for event in projected["events"]})
        self.assertTrue(any(event["kind"] == "feed" and event["phase"] == "planned"
                            for event in projected["events"]))
        self.assertTrue(any(r["status"] == "competing_abort" for r in self.refs.values()))
        for run in self.refs:
            if self.refs[run]["status"] == "competing_abort":
                self.assertNotIn("titer_reference", self.refs[run])
                self.assertNotIn(run, self.t["harvests"])

    def test_measurement_route_and_temporal_control(self):
        runs = [r for r, row in self.t["runs"].items() if row["arm"] == "investigation-standard"]
        full = project(self.t, runs, self.clock["investigation"])
        late = {e["run"] for e in full["events"] if e["kind"] == "feed"
                and e["phase"] == "executed" and e["at"] == self.clock["late_feed"]}
        early = self.clock["early_read"]
        self.assertLess(self.clock["planned_feed"], early)
        self.assertLess(early, self.clock["late_feed"])
        self.assertLess(early, self.clock["late_handling"])
        values = {(r["run"], r["feature"]): r["value"] for r in full["measurements"]
                  if r["sampled_at"] == early}
        on_time = set(runs) - late
        self.assertGreater(mean(values[r, "glucose_orthogonal"] for r in on_time),
                           mean(values[r, "glucose_orthogonal"] for r in late) + 2)
        disagreement = [values[r, "glucose_orthogonal"] - values[r, "glucose_probe"] for r in on_time]
        self.assertTrue(any(abs(gap) < 0.1 for gap in disagreement))
        self.assertTrue(any(gap > 1 for gap in disagreement))
        for campaign in {r["campaign"] for r in self.t["runs"].values()}:
            corrected = [self.refs[r]["titer_reference"] for r, row in self.t["runs"].items()
                         if row["campaign"] == campaign and row["arm"] == "correction-corrective"]
            usual = [self.refs[r]["titer_reference"] for r, row in self.t["runs"].items()
                     if row["campaign"] == campaign and row["arm"] == "correction-usual"]
            if corrected:
                self.assertEqual(len(corrected), len(usual))
                self.assertGreater(mean(corrected), mean(usual))

    def test_source_and_handling_counter_controls(self):
        runs = [r for r, row in self.t["runs"].items() if row["arm"] == "investigation-standard"]
        late = {e["run"] for e in self.t["events"].values() if e["run"] in runs and e["kind"] == "feed"
                and e["phase"] == "executed" and e["at"] == self.clock["late_feed"]}
        normal = [r for r in runs if r not in late]
        case = next(r for r in runs if r in late)
        self.assertEqual(handling_reference(self.t, self.refs, case, normal, self.config)["result"], "mixed")
        self.assertEqual(handling_reference(self.t, self.refs, case, normal, self.config,
                                            challenged=False)["result"], "source")
        self.assertEqual(handling_reference(self.t, self.refs, normal[0], normal[1:], self.config,
                                            challenged=False)["result"], "null")
        reduced = handling_reference(self.t, self.refs, case, normal, self.config, prompt_available=False)
        self.assertEqual(reduced["result"], "insufficient_evidence")
        self.assertNotEqual(reduced["source_only"], reduced["handling_only"])
        self.assertEqual(sum(reduced["source_only"]), sum(reduced["handling_only"]))
        reduced_view = project(self.t, [case], self.clock["investigation"], preparations={"delayed"})
        self.assertEqual({r["preparation"] for r in reduced_view["measurements"]}, {"delayed"})
        restored = project(self.t, [case], self.clock["investigation"],
                           preparations={"delayed", "protected", "prompt"})
        self.assertTrue(all(row in restored["measurements"] for row in reduced_view["measurements"]))

    def test_rejects_broken_shared_clock(self):
        class EarlyMolecular(FixtureInputs):
            def molecular(self, plan, history, lineage, config):
                hour = config["clock_hours"]["early_read"]
                return MolecularRead(hour, hour - 1, 1)

        with self.assertRaisesRegex(ValueError, "invalid molecular release"):
            build(self.config, EarlyMolecular())

    def test_output_validation_and_reviewed_controls(self):
        from validate_evaluation_contract import check_authoritative_properties

        reference = reference_manifest(self.doc, self.config)
        self.assertEqual(reference["zone"], "oracle")
        errors = []
        check_authoritative_properties({"references.yaml": reference}, errors)
        self.assertEqual(errors, [])
        for entry in reference["references"]:
            self.assertEqual(entry["properties"]["reference_correctness"]["status"], "partially_supported")
            self.assertTrue(all(prop["basis"] != prop["evidence"] for prop in entry["properties"].values()))
            self.assertEqual({item["kind"] for item in entry["corroboration"]}, {"generator_held_truth"})

        self.assertIn("SQI-0243", {r["sqi_id"] for r in coverage()})
        with TemporaryDirectory() as directory:
            path = Path(directory)
            generate(path, SOURCE / "config.yaml", "core")
            manifest = json.loads((path / "manifest.json").read_text())
            for name, sha in manifest["artifact_sha256"].items():
                self.assertEqual(hashlib.sha256((path / name).read_bytes()).hexdigest(), sha)
            bundle = json.loads((path / "runner/transfer-test.json").read_text())
            self.assertNotIn("outcomes", bundle)
            results = json.loads((path / "summary.json").read_text())
            self.assertTrue(results["reviewed_203_controls"]["rca"]["full_answered"])
            self.assertTrue(results["reviewed_203_controls"]["rca"]["strict_removal_abstained"])
            self.assertGreater(results["reviewed_203_controls"]["censored_forecast"]["two_world_rmse_lower_bound"], 0)
