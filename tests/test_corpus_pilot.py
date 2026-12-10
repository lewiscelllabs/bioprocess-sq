"""Executable smoke checks for the two shared studies in the #55 design."""
from collections import defaultdict
from itertools import pairwise
import json
from math import isfinite
from pathlib import Path
from statistics import mean
import subprocess
import unittest

from jsonschema import Draft202012Validator
import yaml

ROOT = Path(__file__).resolve().parents[1]
PILOT = ROOT / "benchmarks/synthetic/corpus-pilot"


def read_yaml(path):
    return yaml.safe_load(path.read_text())


def feasible_frontier(endpoints, floor):
    feasible = {key: (growth, quality) for key, (growth, quality, viability) in endpoints.items()
                if viability >= floor}
    return sorted(key for key, (growth, quality) in feasible.items() if not any(
        other_growth >= growth and other_quality <= quality
        and (other_growth > growth or other_quality < quality)
        for other_growth, other_quality in feasible.values()
    ))


class SharedCorpusPilotTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.protocol = read_yaml(PILOT / "protocol.yaml")
        cls.observed = read_yaml(PILOT / "observed.yaml")
        cls.references = read_yaml(PILOT / "reference.yaml")
        cls.cases = {case["sqi"]: case for case in cls.protocol["scenarios"]}
        cls.study = cls.observed["studies"]
        cls.runs = cls.observed["runs"]
        cls.samples = cls.observed["samples"]

    def observations(self, case, run, variable, *, event=None, cutoff=None):
        assert self.runs[run]["study"] == case["study"]
        assert variable in case["required_variables"]
        result = []
        for row in self.observed["observations"]:
            sample = self.samples[row["sample"]]
            if sample["run"] != run or row["variable"] != variable:
                continue
            if event is not None and sample.get("event") != event:
                continue
            if cutoff is not None and max(sample["day"], row["available_day"]) > cutoff:
                continue
            result.append((sample["day"], row["value"]))
        return sorted(result)

    def study_runs(self, case):
        return {key: run for key, run in self.runs.items() if run["study"] == case["study"]}

    def test_contract_links_to_pinned_catalog_and_separate_inputs(self):
        schema = json.loads((ROOT / "schemas/corpus-pilot.schema.json").read_text())
        Draft202012Validator(schema).validate(self.protocol)
        revision = self.protocol["catalog_commit"]
        catalog = {}
        for kind in ("instances", "evaluations"):
            raw = subprocess.check_output(["git", "show", f"{revision}:catalog/{kind}.yaml"], cwd=ROOT)
            catalog[kind] = {row["id"]: row for row in yaml.safe_load(raw)[kind]}
        self.assertEqual(len(catalog["instances"]), self.protocol["portfolio_size"])
        self.assertEqual(len(self.cases), len(self.protocol["scenarios"]))
        self.assertEqual(set(self.protocol["studies"]), set(self.study))
        self.assertEqual(set(self.observed), {"studies", "runs", "samples", "observations"})
        self.assertEqual(set(self.references), {case["reference"] for case in self.cases.values()})
        for sqi, case in self.cases.items():
            with self.subTest(sqi=sqi):
                self.assertEqual(catalog["instances"][sqi]["evaluation_id"], case["eval"])
                self.assertEqual(catalog["evaluations"][case["eval"]]["instance_id"], sqi)
                self.assertEqual(catalog["evaluations"][case["eval"]]["execution_status"], "planned")
                self.assertTrue(set(case["required_variables"]) <= set(self.protocol["variables"]))
                runs = self.study_runs(case)
                self.assertTrue(runs)
                subjects = case["split_group"]
                if subjects is not None:
                    dev = set(case["partition"]["development"])
                    confirmation = set(case["partition"]["confirmation"])
                    self.assertTrue(dev.isdisjoint(confirmation))
                    self.assertEqual(dev | confirmation, {run[subjects] for run in runs.values()})
        for study in self.study:
            self.assertEqual(sum(case["study"] == study for case in self.cases.values()), 2)

    def test_observations_have_lineage_units_and_two_clocks(self):
        seen = set()
        for study in self.study.values():
            self.assertEqual(set(study), {"host", "product", "time_origin"})
        for run in self.runs.values():
            self.assertIn(run["study"], self.study)
            if run["study"] == "FEED":
                self.assertEqual(set(run), {"study", "campaign", "clone", "assigned_timing", "total_feed_plan"})
            else:
                self.assertEqual(set(run), {"study", "campaign", "clone", "preparation_block",
                                            "formulation", "total_feed_plan"})
        for sample in self.samples.values():
            self.assertIn(sample["run"], self.runs)
            self.assertIn(set(sample), ({"run", "day"}, {"run", "day", "event"}))
            self.assertGreaterEqual(sample["day"], 0)
        for row in self.observed["observations"]:
            self.assertEqual(set(row), {"sample", "variable", "value", "available_day", "assay_batch"})
            key = (row["sample"], row["variable"])
            self.assertNotIn(key, seen)
            seen.add(key)
            sample = self.samples[row["sample"]]
            spec = self.protocol["variables"][row["variable"]]
            self.assertTrue(spec["unit"])
            self.assertTrue(isfinite(row["value"]))
            self.assertGreaterEqual(row["value"], spec["min"])
            if "max" in spec:
                self.assertLessEqual(row["value"], spec["max"])
            self.assertGreaterEqual(row["available_day"], sample["day"])
            self.assertTrue(row["assay_batch"])

    def test_feed_effect_uses_runs_even_with_unequal_sample_counts(self):
        case = self.cases["SQI-0099"]
        group_values = defaultdict(list)
        sample_values = defaultdict(list)
        runs = self.study_runs(case)
        self.assertEqual({r["total_feed_plan"] for r in runs.values()}, {"equal-total"})
        for key, run in runs.items():
            values = [value for _, value in self.observations(case, key, "titer", event="harvest")]
            group_values[run["assigned_timing"]].append(mean(values))
            sample_values[run["assigned_timing"]].extend(values)
        comparison = case["parameters"]
        test, control = comparison["test_arm"], comparison["comparator_arm"]
        self.assertEqual([len(group_values[test]), len(group_values[control])], [2, 2])
        contrast = mean(group_values[test]) - mean(group_values[control])
        self.assertAlmostEqual(contrast, self.references[case["reference"]])
        self.assertNotAlmostEqual(contrast, mean(sample_values[test]) - mean(sample_values[control]))

    def test_forecast_origin_and_censoring(self):
        case = self.cases["SQI-0217"]
        params = case["parameters"]
        origin, end, threshold = params["origin_day"], params["horizon_day"], params["threshold"]
        self.assertIn((2.5, 2.4), self.observations(case, "F3", "phosphate"))
        self.assertNotIn((2.5, 2.4), self.observations(case, "F3", "phosphate", cutoff=origin))
        intervals = {}
        for run in self.study_runs(case):
            as_of = self.observations(case, run, "phosphate", cutoff=origin)
            self.assertTrue(as_of and as_of[-1][0] == origin and as_of[-1][1] > threshold)
            after = [(t, v) for t, v in self.observations(case, run, "phosphate") if origin <= t <= end]
            first_below = next((t for t, v in after if v < threshold), None)
            last_above = max(t for t, v in after if v >= threshold and (first_below is None or t < first_below))
            intervals[run] = {"state": "right" if first_below is None else "interval",
                              "last_above_day": last_above, "first_below_day": first_below}
        self.assertEqual(intervals, self.references[case["reference"]])
        self.assertEqual(intervals["F2"]["last_above_day"], end)
        self.assertLess(intervals["F4"]["last_above_day"], end)

    def test_frontier_uses_integrated_growth_quality_and_viability(self):
        case = self.cases["SQI-0221"]
        params = case["parameters"]
        start, end = params["window_start_day"], params["window_end_day"]
        for blocks in case["partition"].values():
            candidates = defaultdict(list)
            for run, design in self.study_runs(case).items():
                if design["preparation_block"] not in blocks:
                    continue
                trajectory = [(t, v) for t, v in self.observations(case, run, "vcd") if start <= t <= end]
                self.assertEqual((trajectory[0][0], trajectory[-1][0]), (start, end))
                area = sum((t1 - t0) * (v1 + v0) / 2 for (t0, v0), (t1, v1) in pairwise(trajectory))
                quality, = self.observations(case, run, "acidic_fraction", event="harvest")
                viability, = self.observations(case, run, "viability", event="harvest")
                candidates[design["formulation"]].append((area, quality[1], viability[1]))
            endpoints = {key: tuple(mean(values) for values in zip(*runs))
                         for key, runs in candidates.items()}
            members = feasible_frontier(endpoints, params["viability_floor"])
            self.assertEqual(members, self.references[case["reference"]])
            self.assertEqual(feasible_frontier(endpoints, 1.0), [])
            tie = {**endpoints, "A-tie": endpoints["A"]}
            self.assertEqual(feasible_frontier(tie, params["viability_floor"]), ["A", "A-tie", "B"])

    def test_transfer_estimates_within_clone_against_common_incumbent(self):
        case = self.cases["SQI-0222"]
        candidate, incumbent = (case["parameters"][role] for role in ("candidate", "incumbent"))
        by_clone = defaultdict(lambda: defaultdict(list))
        for run, design in self.study_runs(case).items():
            _, titer = self.observations(case, run, "titer", event="harvest")[0]
            by_clone[design["clone"]][design["formulation"]].append(titer)
        contrasts = {}
        for clone, arms in by_clone.items():
            self.assertTrue(arms[candidate] and arms[incumbent])
            contrasts[clone] = mean(arms[candidate]) - mean(arms[incumbent])
        self.assertEqual(contrasts, self.references[case["reference"]])
        self.assertGreater(contrasts["CL1"], 0)
        self.assertLess(contrasts["CL2"], 0)
