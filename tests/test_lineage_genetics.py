"""Exercise #207's actual shared tables, cohort splits, references and display projection."""
import csv
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from catalog_yaml import safe_load
from explorer_lineage import build_lineage_preview
from generate_lineage import (
    CONFIG, DATA, DICTIONARY, build, culture_inputs, load_config, screen_measurements, simulate_vessel, write_dataset,
)
from core_culture import Coupling, simulate
from lineage_genetics import GENOTYPE_FEATURES, core_callback, rng_for
from validate_multimodal_entities import validate_entities


class LineageStudyTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.config = load_config()
        cls.analyst, cls.states, cls.splits, cls.reference = build(cls.config, "fixture")
        cls.tables = cls.analyst["tables"]

    def test_typed_links_and_independent_units(self):
        self.assertEqual(validate_entities(self.analyst, safe_load(DICTIONARY.read_bytes())), [])
        self.assertEqual(len(self.tables["clones"]), 36)
        self.assertEqual(len(self.tables["runs"]), 432)
        units = set()
        for run, vessel in self.tables["runs"].items():
            state = self.states[vessel["lineage"]]
            self.assertEqual(vessel["unit"], state.clone_id)
            self.assertEqual(vessel["block"], state.founder_id)
            self.assertEqual(self.tables["lineages"][state.founder_id]["parent"], None)
            self.assertEqual(self.tables["lineages"][state.lineage_id]["parent"], state.parent_id)
            self.assertEqual(self.tables["clones"][state.clone_id]["host"], state.host_id)
            self.assertEqual(self.tables["clones"][state.clone_id]["construct"], state.construct_id)
            self.assertEqual(self.splits[run]["passage"], state.passage)
            units.add(vessel["unit"])
            measures = self.tables["measurements"]
            counts = [measures[f"{run}-genotype-{i}"]["value"] for i in range(len(GENOTYPE_FEATURES))]
            self.assertEqual(sum(counts), self.config["genotype_sample_cells"])
        self.assertEqual(units, self.tables["clones"].keys())

    def test_holdouts_and_forecast_availability(self):
        for scheme, groups in (
            ("founder_split", ("founder", "clone", "lineage")),
            ("clone_split", ("clone", "lineage")),
        ):
            partitions = ("train", "validation", "test")
            for i, partition in enumerate(partitions):
                rows = [r for r in self.splits.values() if r[scheme] == partition]
                self.assertTrue(rows)
                for other in partitions[i + 1:]:
                    other_rows = [r for r in self.splits.values() if r[scheme] == other]
                    for key in groups:
                        self.assertFalse({r[key] for r in rows} & {r[key] for r in other_rows})
        test_clones = {r["clone"] for r in self.splits.values() if r["founder_split"] == "test"}
        early = screen_measurements(self.analyst, test_clones, 5)
        self.assertTrue(early)
        self.assertEqual({obs["feature"] for obs in early.values()}, {"bulk-copy-number"})
        all_screen = screen_measurements(self.analyst, test_clones, 96)
        self.assertIn("specific-productivity", {obs["feature"] for obs in all_screen.values()})
        for obs in all_screen.values():
            assay = self.tables["assays"][obs["assay"]]
            sample = self.tables["samples"][self.tables["aliquots"][assay["aliquot"]]["sample"]]
            vessel = self.tables["runs"][sample["run"]]
            self.assertEqual(vessel["arm"], "arm-screen")
            self.assertIn(vessel["clone"], test_clones)

    def test_independent_reference_and_controls(self):
        regimes = set()
        qps = set()
        for state in self.states.values():
            ref = self.reference[state.clone_id]
            regimes.add(ref["regime"])
            passage = ref["by_passage"][state.passage]
            qps.add(round(passage["qp_pg_cell_h"], 6))
            self.assertAlmostEqual(sum(c.fraction for c in state.components), 1)
            for component in state.components:
                self.assertGreaterEqual(component.fraction, 0)
                self.assertIs(type(component.genotype.copies_per_cell), int)
                self.assertAlmostEqual(component.fraction, passage["fractions"][component.genotype.feature_id])
            self.assertAlmostEqual(state.mean_copies, passage["bulk_copies_per_cell"])
            self.assertAlmostEqual(state.expression_capacity, passage["expression_capacity"])
            verify = passage["verification_sample"]
            self.assertEqual(sum(verify["counts"].values()), verify["cells"])
            for genotype, count in verify["counts"].items():
                lo, hi = verify["fraction_intervals"][genotype]
                self.assertLessEqual(0, lo)
                self.assertLessEqual(hi, 1)
                self.assertLessEqual(lo, count / verify["cells"] + 1e-12)
                self.assertLessEqual(count / verify["cells"], hi + 1e-12)
        for ref in self.reference.values():
            delta = ref["late_minus_early"]
            if ref["regime"] in {"stable", "stable-mixture"}:
                self.assertAlmostEqual(delta["qp_pg_cell_h"], 0)
                self.assertFalse(ref["decline_label"])
            if ref["regime"] == "dosage-loss":
                self.assertLess(delta["bulk_copies_per_cell"], 0)
            if ref["regime"] == "masked-mixture":
                passages = self.config["passages"]
                early = ref["by_passage"][passages[0]]
                late = ref["by_passage"][passages[-1]]
                self.assertAlmostEqual(early["bulk_copies_per_cell"], 2)
                self.assertAlmostEqual(late["bulk_copies_per_cell"], 2)
                self.assertGreater(late["fractions"]["genotype-low-dosage"],
                                   early["fractions"]["genotype-low-dosage"])
                self.assertLess(delta["qp_pg_cell_h"], 0)
        self.assertEqual(len(regimes), 4)
        self.assertGreater(len(qps), len(regimes))
        self.assertTrue(any(ref["decline_label"] for ref in self.reference.values()))

    def test_core_coupling_is_constant_within_run(self):
        for state in self.states.values():
            callback = core_callback(state)
            self.assertEqual(callback(0, None), Coupling(state.growth_scale, state.expression_capacity))
            self.assertEqual(callback(0, None), callback(72, None))

    def test_merged_core_and_reference_scope(self):
        inputs = culture_inputs()
        protocol, parameters, initial, kinetics = inputs
        self.assertEqual(protocol["log_run_sd"], 0.06)
        self.assertEqual(protocol["harvest_hour"], 72)
        run, vessel = next(iter(self.tables["runs"].items()))
        state = self.states[vessel["lineage"]]
        trajectory = simulate_vessel(inputs, state, run, self.config["seed"])
        self.assertEqual(trajectory.points[0].inventory.volume_l, vessel["scale_l"])
        self.assertEqual(self.tables["events"][trajectory.events[0].event.event_id]["at"], 24)
        terminal = trajectory.points[-1]
        self.assertGreater(terminal.stress, 0.99)
        noise = self.config["assay_log_sd"]
        factor = rng_for(self.config["seed"], run, "specific-productivity").lognormvariate(-noise**2 / 2, noise)
        self.assertAlmostEqual(self.tables["measurements"][run + "-productivity-0"]["value"],
                               terminal.qp_pg_cell_h * factor)
        self.assertEqual(self.tables["measurements"][run + "-process-1"]["value"],
                         terminal.inventory.viable_billion /
                         (terminal.inventory.viable_billion + terminal.inventory.dead_billion))
        # Within a clone, use common random numbers to isolate the capacity effect.
        # The study itself keeps independent vessel draws.
        masses = {}
        for state in self.states.values():
            if state.passage not in (1, 30):
                continue
            result = simulate(initial, kinetics, [event.event for event in trajectory.events],
                              harvest_hour=protocol["harvest_hour"], run_id=state.clone_id,
                              seed=self.config["seed"], step_hours=parameters["step_hours"],
                              log_sd=protocol["log_run_sd"], coupling=core_callback(state))
            masses.setdefault(state.clone_id, {})[state.passage] = result.harvest.transfer.product_g
        for clone, pair in masses.items():
            self.assertAlmostEqual(1 - pair[30] / pair[1], self.reference[clone]["qp_loss_fraction"], places=12)

    def test_withheld_changes_cannot_enter_screen(self):
        changed = deepcopy(self.analyst)
        tables = changed["tables"]
        clones = {row["clone"] for row in self.splits.values() if row["founder_split"] == "test"}
        before = screen_measurements(self.analyst, clones, 96)
        for key, row in tables["measurements"].items():
            row["decline_label"] = "forbidden"
            if key not in before:
                row["value"] = -999
        self.assertEqual(screen_measurements(changed, clones, 96), before)
        self.assertFalse({"vcd", "viability"} & {row["feature"] for row in before.values()})
        self.assertNotIn("specific-productivity", {
            row["feature"] for row in screen_measurements(changed, clones, 95).values()
        })

    def test_regeneration_and_provenance(self):
        with TemporaryDirectory() as folder:
            first, second = Path(folder) / "first", Path(folder) / "second"
            write_dataset(CONFIG, "fixture", first)
            write_dataset(CONFIG, "fixture", second)
            manifest = json.loads((first / "manifest.json").read_text())
            self.assertEqual(len(manifest["generator_revision"]), 40)
            self.assertEqual(manifest["verification"], "mathematical_consistency_check")
            self.assertIn("scripts/core_culture.py", manifest["source_sha256"])
            for name, digest in manifest["source_sha256"].items():
                self.assertEqual(sha256((ROOT / name).read_bytes()).hexdigest(), digest)
            self.assertEqual(manifest["configuration_sha256"], sha256(CONFIG.read_bytes()).hexdigest())
            self.assertEqual((first / "manifest.json").read_bytes(), (second / "manifest.json").read_bytes())
            for name, digest in manifest["files"].items():
                data = (first / name).read_bytes()
                self.assertEqual(data, (second / name).read_bytes())
                self.assertEqual(sha256(data).hexdigest(), digest)
            analyst = (first / "analyst/entities.json").read_text()
            for forbidden in ("decline_label", "founder_split", "clone_split", "stable-mixture", "verification_sample"):
                self.assertNotIn(forbidden, analyst)
            with self.assertRaises(FileExistsError):
                write_dataset(CONFIG, "fixture", first)

    def test_distinct_preview_remains_observed_only(self):
        with patch("generate_lineage.analytical_reference", side_effect=AssertionError("reference accessed")):
            preview = build_lineage_preview()
        self.assertEqual(set(preview), {"nested_runs", "plots"})
        self.assertEqual(len(preview["plots"]), 4)
        for series in preview["plots"].values():
            self.assertEqual(len(series), 4)
            for clone in series:
                self.assertEqual([element[0] for element in clone], self.config["passages"])
                self.assertTrue(all(element[1] >= 0 for element in clone))

    def test_coverage_resolves_all_lineage_rows(self):
        with (DATA / "coverage/sqi-study-coverage.csv").open(newline="") as handle:
            expected = {r["sqi_id"]: r["eval_id"] for r in csv.DictReader(handle) if r["study"] == "LINEAGE"}
        with (DATA / "lineage/sqi-coverage.csv").open(newline="") as handle:
            records = list(csv.DictReader(handle))
        self.assertEqual(len(records), len(expected))
        self.assertEqual({r["sqi_id"]: r["eval_id"] for r in records}, expected)
        self.assertTrue(all(r["scope"] in {"demonstrated", "partial", "deferred"} for r in records))

    def test_default_build_has_no_showcase_data(self):
        with TemporaryDirectory() as folder:
            output = Path(folder) / "index.html"
            builder = [sys.executable, "scripts/generate_catalog_explorer.py", "--lexical-only", "--output", str(output)]
            subprocess.run(builder, cwd=ROOT, check=True, capture_output=True, text=True)
            self.assertNotIn('"lineage_preview":', output.read_text())
            bad = subprocess.run(builder + ["--lineage-preview", "--hosted-review"], cwd=ROOT,
                                 capture_output=True, text=True)
            self.assertNotEqual(bad.returncode, 0)
            self.assertIn("requires an offline inspection build", bad.stderr)
