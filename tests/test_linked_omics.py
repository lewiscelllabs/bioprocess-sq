import csv
from copy import deepcopy
from dataclasses import replace
from itertools import combinations
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace as Record
import unittest

import numpy as np
import yaml

from scripts.generate_linked_omics import (
    CONFIG, DESIGN, ROOT, RunInput, fixture, generate, partitions, registered_titer, summary,
)
from scripts.linked_omics import LineageInput, OBSERVED, ObservationModel, feature_axes
from scripts.validate_multimodal_entities import assay_sample, available_assays, validate_entities


class LinkedOmicsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.config = yaml.safe_load(CONFIG.read_bytes())
        cls.profile = cls.config["profiles"]["fixture"]
        cls.runs = list(fixture(cls.config, cls.profile))
        directory = TemporaryDirectory()
        cls.addClassCleanup(directory.cleanup)
        cls.root = Path(directory.name) / "fixture"
        cls.report = generate(cls.config, cls.profile, cls.runs, cls.root,
                              provenance={"mode": "test"})
        cls.analyst = cls.root / "analyst"
        cls.entities = json.loads((cls.analyst / "entities.json").read_text())
        cls.index = json.loads((cls.analyst / "matrix-index.json").read_text())

    def test_assay_axes_roundtrip_to_shared_contract(self):
        tables = self.entities["tables"]
        for name, block in self.index["blocks"].items():
            unique = set()
            for shard in block["shards"]:
                with np.load(self.analyst / shard["file"], allow_pickle=False) as data:
                    values, states, limits = (data[key] for key in ("values", "states", "limits"))
                    self.assertEqual(values.shape, (len(shard["assay_ids"]), len(block["feature_ids"])))
                    self.assertEqual(values.shape, states.shape)
                    self.assertEqual(values.shape, limits.shape)
                    self.assertTrue((values[states != OBSERVED] == 0).all())
                    self.assertTrue((limits[states == 1] > 0).all())
                    self.assertTrue((limits[states != 1] == 0).all())
                    self.assertTrue(np.isfinite(values).all())
                    for assay in shard["assay_ids"]:
                        self.assertEqual(tables["assays"][assay]["modality"], name)
                        self.assertNotIn(assay, unique)
                        unique.add(assay)
                    if not tables["matrices"].get(name):
                        cells = []
                        for value, state, limit in zip(values[0], states[0], limits[0]):
                            cells.append(dict(value=value.item() if state == OBSERVED else None,
                                              state=self.index["states"][state],
                                              limit=limit.item() if state == 1 else None))
                        tables["matrices"][name] = dict(modality=name, assay_ids=shard["assay_ids"][:1],
                                                        feature_ids=block["feature_ids"], cells=[cells])
            self.assertEqual(len(unique), block["shape"][0])
        try:
            self.assertEqual(validate_entities(self.entities, yaml.safe_load((DESIGN / "dictionary.yaml").read_bytes())), [])
        finally:
            tables["matrices"].clear()

    def test_release_clock_and_paired_serial_linkage(self):
        run = self.runs[0]
        time = self.config["sample_hours"][0]
        visible = list(available_assays(self.entities, run.id, time + 2))
        tables = self.entities["tables"]
        self.assertEqual([tables["assays"][key]["modality"] for key in visible], ["metabolite"])
        paired = [assay_sample(tables, key) for key in available_assays(self.entities, run.id, time + 34)]
        self.assertEqual(paired.count(f"S-{run.samples[0].event_id}"), 3)
        self.assertEqual(tables["events"][run.events[0].id]["run"], run.id)

    def test_grouped_split_and_leakage_guards(self):
        split = partitions(self.runs)
        for attribute in ("founder", "clone", "lineage"):
            groups = [{getattr(run.lineage, attribute) for run in self.runs if split[run.id] == name}
                      for name in ("train", "validation", "test")]
            self.assertTrue(all(a.isdisjoint(b) for a, b in combinations(groups, 2)))
        injected = replace(self.runs[0], campaign=self.runs[-1].campaign)
        with self.assertRaisesRegex(ValueError, "crosses split"):
            partitions([*self.runs, injected])
        self.assertFalse(any("partitions" in path.name for path in self.analyst.iterdir()))
        self.assertNotIn("product_g", json.dumps(self.entities))
        self.assertNotIn("copy_number", json.dumps(self.entities))

    def test_inherit_upstream_founder_membership(self):
        # Deliberately use an order different from sorted campaign assignment.
        labels = {"train": "validation", "validation": "test", "test": "train"}
        local = partitions(self.runs)
        upstream = {run.lineage.founder: labels[local[run.id]] for run in self.runs}
        self.assertEqual(partitions(self.runs, upstream), {k: labels[v] for k, v in local.items()})
        bad = dict(upstream)
        bad[self.runs[0].lineage.founder] = "test"
        with self.assertRaisesRegex(ValueError, "crosses split"):
            partitions(self.runs, bad)
        del bad[self.runs[0].lineage.founder]
        with self.assertRaisesRegex(ValueError, "Incomplete"):
            partitions(self.runs, bad)

    def test_held_out_measurements_cannot_change_explorer(self):
        membership = partitions(self.runs)
        tables = self.entities["tables"]
        depths = json.loads((self.analyst / "rna-offsets.json").read_text())
        matrices = {}
        for name, block in self.index["blocks"].items():
            matrices[name] = []
            for shard in block["shards"]:
                with np.load(self.analyst / shard["file"], allow_pickle=False) as data:
                    matrices[name].extend(zip(shard["assay_ids"], data["values"], data["states"], data["limits"]))
        before = summary(self.entities, matrices, depths, membership)
        for rows in matrices.values():
            for assay, values, states, limits in rows:
                sample = tables["samples"][assay_sample(tables, assay)]
                if membership[sample["run"]] != "train":
                    values.fill(12345)
                    states.fill(OBSERVED)
                    limits.fill(0)
                    depths.pop(assay, None)
        self.assertEqual(before, summary(self.entities, matrices, depths, membership))

    def test_mass_route_requires_fraction_clock_and_unique_matching_sample(self):
        tables = deepcopy(self.entities["tables"])
        run = self.runs[0]
        event = tables["events"][f"EH-{run.id}"]
        event["available_at"] = run.harvest_hour + 24
        self.assertNotIn(run.id, registered_titer(tables, run.harvest_hour + 12))
        key = f"AH-{run.id}-product-mass"
        tables["outcomes"]["duplicate"] = tables["outcomes"][key]
        with self.assertRaisesRegex(ValueError, "unique"):
            registered_titer(tables, run.harvest_hour + 24)
        tables["outcomes"][key]["harvest"] = f"H-{self.runs[1].id}"
        with self.assertRaisesRegex(ValueError, "different samples"):
            registered_titer(tables, run.harvest_hour + 24)

    def test_matched_titer_reconstruction_and_availability(self):
        tables = self.entities["tables"]
        self.assertEqual(registered_titer(tables, self.config["harvest_hour"] + 11), {})
        estimates = registered_titer(tables, self.config["harvest_hour"] + 12)
        for run in self.runs:
            target = tables["measurements"][f"AH-{run.id}-titer"]["value"]
            self.assertAlmostEqual(estimates[run.id], target, places=14)
        run = self.runs[0]
        record = tables["measurements"].pop(f"AH-{run.id}-product-mass")
        outcome = tables["outcomes"].pop(f"AH-{run.id}-product-mass")
        try:
            self.assertNotIn(run.id, registered_titer(tables, self.config["harvest_hour"] + 12))
        finally:
            tables["measurements"][f"AH-{run.id}-product-mass"] = record
            tables["outcomes"][f"AH-{run.id}-product-mass"] = outcome

    def test_lagged_coupling_and_negative_control(self):
        run = self.runs[0]
        model = ObservationModel(self.config["seed"], feature_axes(self.profile["features"]))
        perturbed = (run.samples[0], replace(run.samples[1], stress=1), run.samples[2])
        base = list(model.observe(run.id, run.lineage, run.samples, "batch"))
        altered = list(model.observe(run.id, run.lineage, perturbed, "batch"))
        for name in ("rna", "protein", "metabolite"):
            np.testing.assert_array_equal(base[0][1][name][0], altered[0][1][name][0])
        self.assertNotEqual(base[1][1]["rna"][0][1], altered[1][1]["rna"][0][1])
        np.testing.assert_array_equal(base[1][1]["protein"][0], altered[1][1]["protein"][0])
        self.assertNotEqual(base[2][1]["protein"][0][1], altered[2][1]["protein"][0][1])
        for modality in ("protein", "metabolite"):
            self.assertEqual(base[2][1][modality][0][2], altered[2][1][modality][0][2])
        new_lineage = replace(run.lineage, copy_number=run.lineage.copy_number * 100)
        more_dosage = list(model.observe(run.id, new_lineage, run.samples, "batch"))
        self.assertNotEqual(base[0][1]["rna"][0][0], more_dosage[0][1]["rna"][0][0])

    def test_actual_lineage_interface_uses_mixture_capacity(self):
        run = self.runs[0]
        model = ObservationModel(self.config["seed"], feature_axes(self.profile["features"]))
        state = Record(founder_id="F", clone_id="CL", lineage_id="L", mean_copies=2,
                       expression_efficiency=0.9, expression_capacity=0.62)
        first = LineageInput.from_state(state)
        state.expression_capacity = 0.12
        second = LineageInput.from_state(state)
        self.assertEqual(first.copy_number, second.copy_number)
        rna = [next(model.observe(run.id, lineage, run.samples, "batch"))[1]["rna"][0][0]
               for lineage in (first, second)]
        self.assertGreater(rna[0], rna[1])

    def test_core_adapter_uses_pre_withdrawal_amounts(self):
        run = self.runs[0]
        inventory = Record(viable_billion=3, dead_billion=5, volume_l=2, glucose_mmol=8, lactate_mmol=6, product_g=1)
        sample = Record(event_id="sampleX", hour=24, kind="sample", volume_l=0.5)
        harvest_event = Record(event_id="harvestX", hour=120, kind="harvest")
        harvest = Record(event=harvest_event, transfer=inventory)
        trajectory = Record(points=[Record(hour=24, stress=0.3, inventory=inventory)], harvest=harvest, events=[
            Record(event=sample, before=inventory, after=Record(volume_l=1.5, glucose_mmol=0, lactate_mmol=0)),
            harvest,
        ])
        result = RunInput.from_core(run.id, run.campaign, run.arm, run.lineage, trajectory, passage=5)
        self.assertEqual(result.samples[0].glucose_mmol_l, 4)
        self.assertEqual(result.samples[0].stress, 0.3)
        self.assertEqual(result.events[0].volume_l, 0.5)
        self.assertEqual(result.harvest_event, "harvestX")
        self.assertEqual(result.product_g, 1)
        self.assertEqual(result.terminal_viability, 0.375)

    def test_projection_replays_and_reports_signal_and_null(self):
        path = self.root / "explorer-summary.json"
        actual = json.loads(path.read_text())
        committed = json.loads(CONFIG.with_name("explorer-summary.json").read_text())
        measured = json.loads(CONFIG.with_name("resource-measurements.json").read_text())
        if np.__version__ == measured["numpy"]:
            self.assertEqual(actual, committed)
        self.assertEqual(actual["matrices"]["rna"]["shape"], committed["matrices"]["rna"]["shape"])
        self.assertLessEqual(path.stat().st_size, 32768)
        self.assertEqual(actual["runs"], sum(name == "train" for name in partitions(self.runs).values()))
        self.assertGreater(actual["correlations"]["rna/metabolite"]["pearson_r"], 0.7)
        self.assertLess(abs(actual["correlations"]["rna-null/metabolite"]["pearson_r"]), 0.45)

    def test_sqi_mapping_tracks_all_approved_omics_rows(self):
        with (ROOT / "benchmarks/synthetic/coverage/sqi-study-coverage.csv").open() as source:
            approved = {row["sqi_id"]: row["eval_id"] for row in csv.DictReader(source) if row["study"] == "OMICS"}
        with CONFIG.with_name("coverage.csv").open() as source:
            local = {row["sqi_id"]: row["eval_id"] for row in csv.DictReader(source)}
        self.assertEqual(local, approved)
