"""Offline review of the two historical #226 snapshots. Run from the evidence root.

These are observations about pinned evidence, including defects. Do not use them
as invariants for future fixtures or as a scorer. No generator or method imports.
"""
import csv
import json
import unittest
from collections import Counter
from itertools import combinations, product
from math import sqrt
from pathlib import Path
from statistics import mean, variance

import yaml

PROTOTYPE = Path("benchmarks/synthetic/prototype-v1")
ANALYST = PROTOTYPE / "analyst"


def read(path):
    with Path(path).open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def fixture(n):
    return read(f"synthetic/generated/SQI-{n:04d}.csv")


def contrast(rows, key, positive, response):
    groups = [[response(r) for r in rows if (r[key] == positive) == flag]
              for flag in (True, False)]
    return mean(groups[0]) - mean(groups[1])


def rmse(errors):
    return sqrt(mean(e * e for e in errors))


def block_sums(block):
    # Keep ties exact at the observed six-decimal precision.
    values = [round(float(r["titer_hplc"]) * 10**6) for r in block]
    return [2 * sum(group) - sum(values) for group in combinations(values, 4)]


class SnapshotReview(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        def load(path):
            return yaml.safe_load(Path(path).read_text(encoding="utf-8"))

        cls.instances = {r["id"]: r for r in load("catalog/instances.yaml")["instances"]}
        cls.plans = {r["id"]: r for r in load("catalog/evaluations.yaml")["evaluations"]}
        cls.bindings = {r["id"]: r for r in load("benchmarks/evaluation/templates.yaml")["bindings"]}
        refs = load("benchmarks/evaluation/references.yaml")
        cls.refs = {r["id"]: r for r in refs["references"]}
        cls.families = {r["id"]: r for r in refs["families"]}
        cls.pilot = {r["binding"]: r for r in json.loads(
            Path("benchmarks/template_pilot_results.json").read_text())}

    def test_scope(self):
        self.assertEqual((len(self.instances), len(self.plans),
                          len({i["question_id"] for i in self.instances.values()})), (286, 286, 221))
        self.assertEqual(set(self.bindings), set(self.pilot))
        self.assertEqual((len(self.bindings), len({b["instance"] for b in self.bindings.values()})),
                         (13, 10))
        for b in self.bindings.values():
            self.assertEqual(self.instances[b["instance"]]["evaluation_id"], b["evaluation"])
            self.assertEqual(self.plans[b["evaluation"]]["instance_id"], b["instance"])
            self.assertIn(b["instance"], self.refs[b["reference"]]["instances"])

    def test_profile_and_zinc(self):
        for n, col in enumerate(("vcd", "titer", "viability"), start=1):
            rows = fixture(n)
            self.assertEqual({r["run"] for r in rows}, {"R01"})
            self.assertEqual(sorted(int(r["day"]) for r in rows), list(range(6)))
            harvest, = [r for r in rows if r["harvest"] == "True"]
            self.assertEqual(harvest["day"], "5")
            value = max(float(r[col]) for r in rows) if n == 1 else float(harvest[col])
            self.assertEqual(value, self.plans[f"EVAL-{n:04d}"]["oracle"])
        dose = fixture(4)
        self.assertEqual(Counter(r["zinc"] for r in dose), dict.fromkeys("1234", 4))
        means = [mean(float(r["titer"]) for r in dose if r["zinc"] == d) for d in "1234"]
        for left, right in zip(means, means[1:]):
            self.assertAlmostEqual(right - left, self.plans["EVAL-0004"]["oracle"])
        rows = fixture(5)
        self.assertEqual(len(rows), len({r["lot"] for r in rows}))
        diffs = [float(r["inhouse"]) - float(r["supplier"]) for r in rows]
        self.assertEqual(len(diffs), 8)
        self.assertAlmostEqual(mean(diffs), self.plans["EVAL-0005"]["oracle"])
        self.assertAlmostEqual(sqrt(variance(diffs) / len(diffs)), 0.008660254)
        ref = self.refs["REF-zinc-method-bias"]
        unit = self.instances["SQI-0005"]["bindings"]["unit"]
        self.assertEqual(unit, "uM")
        # The baseline and correction differ. Neither changes the lot observations.
        expected = unit if "corroboration" in ref else "mg/L"
        self.assertEqual(ref["estimand"]["unit"], expected)
        self.assertEqual(self.families[ref["family"]]["estimand"]["unit"], expected)

    def test_landmarks(self):
        for n in (8, 9, 13):
            rows = fixture(n)
            train, test = [[r for r in rows if r["split"] == part] for part in ("train", "test")]
            self.assertEqual((len(train), len(test), len({r["run"] for r in rows})), (20, 10, 30))
            binding = f"BIND-{n:04d}-primary"
            params = self.bindings[binding]["parameters"]
            target = params["target_column"]
            last = params["predictor_columns"][-1]
            if n == 9:
                # Secant from two training pairs. Verify the remaining pairs separately.
                a, b = train[:2]
                slope = (float(b[target]) - float(a[target])) / (float(b[last]) - float(a[last]))
                intercept = float(a[target]) - slope * float(a[last])
                self.assertTrue(all(abs(float(r[target]) - intercept - slope * float(r[last]))
                                    < 1e-10 for r in train[2:]))
                predicted = [intercept + slope * float(r[last]) for r in test]
                baseline = [mean(float(r[target]) for r in train)] * len(test)
            else:
                first = params["predictor_columns"][0]
                spec = self.instances[f"SQI-{n:04d}"]["bindings"]
                ratio = spec["horizon_day"] / spec["origin_day"]
                predicted = [float(r[first]) + ratio * (float(r[last]) - float(r[first])) for r in test]
                baseline = [float(r[last]) for r in test]
            for values, metric in [(predicted, "test_rmse"), (baseline, "baseline_rmse")]:
                error = rmse(v - float(r[target]) for v, r in zip(values, test, strict=True))
                self.assertAlmostEqual(error, self.pilot[binding][metric], places=10)

    def test_censored_counterexample(self):
        # Train-only lookup on a periodic pattern. No run ID, day 3 or test labels as inputs.
        rows = fixture(8)
        self.assertEqual(len({r["day0_lactate"] for r in rows}), 30)
        offsets = {}
        for r in rows:
            if r["split"] == "train":
                x = float(r["day0_lactate"])
                offsets[round(10 * x)] = float(r["day5_lactate"]) - x
        period = next(p for p in range(1, 11) if all(
            abs(v - offsets[k - p]) < 1e-10 for k, v in offsets.items() if k - p in offsets))
        self.assertEqual(period, 7)
        start = min(offsets)
        for r in rows:
            if r["split"] == "test":
                x = float(r["day0_lactate"])
                predicted = x + offsets[start + (round(10 * x) - start) % period]
                self.assertAlmostEqual(predicted, float(r["day5_lactate"]), places=10)

    def test_randomized(self):
        rows = read(ANALYST / "feed-runs.csv")
        self.assertEqual(len({r["run"] for r in rows}), 16)
        blocks = [[r for r in rows if r["campaign"] == c] for c in ("FC1", "FC2")]
        for block in blocks:
            self.assertEqual(Counter(r["arm"] for r in block), {"early": 4, "late": 4})
            self.assertEqual({r["clone"] for r in block}, {"CL-A", "CL-B"})

        def hplc(row):
            return float(row["titer_hplc"])

        effect = contrast(rows, "arm", "early", hplc)
        se = sqrt(sum(variance(hplc(r) for r in rows if r["arm"] == a) / 8
                      for a in ("early", "late")))
        result = self.pilot["BIND-0099-randomized"]
        self.assertAlmostEqual(effect, result["estimate"])
        self.assertAlmostEqual(se, result["method_evidence"]["standard_error"])
        for sign, bound in zip((-1, 1), result["interval"], strict=True):
            self.assertAlmostEqual(effect + sign * 2.160 * se, bound)
        distribution = [abs(a + b) for a, b in product(*map(block_sums, blocks))]
        observed = abs(round(effect * 8 * 10**6))
        self.assertEqual((sum(v >= observed for v in distribution), len(distribution)), (18, 4900))
        strata = [[r for r in rows if r["clone"] == c] for c in ("CL-A", "CL-B")]
        self.assertAlmostEqual(mean(contrast(s, "arm", "early", hplc) for s in strata), 0.0036632)
        # Separate, restricted check. Standardize the realized noiseless cells
        # without reading any counterfactual to construct the estimate.
        truth = yaml.safe_load((PROTOTYPE / "oracle/planted-truth.yaml").read_text())
        realized = {r["run"]: r["noiseless_harvest_titer_g_l"] for r in truth["per_run_truth"]}
        standardized = mean(contrast(s, "arm", "early", lambda r: realized[r["run"]])
                            for s in strata)
        held = truth["planted"]["feed_effect"]
        self.assertTrue(abs(standardized - held["average_treatment_effect_g_l"]) < 2e-10)
        by_run = {r["run"]: r for r in held["per_run"]}
        self.assertEqual(set(by_run), {r["run"] for r in rows})
        self.assertTrue(all(abs(realized[r["run"]] - by_run[r["run"]][r["arm"]]) < 1e-10
                            for r in rows))
        self.assertTrue(abs(standardized - mean(r["early"] - r["late"]
                                               for r in by_run.values())) < 2e-10)
        ref = self.refs["REF-feed-ate-randomized"]
        self.assertTrue(abs(standardized - ref["value"]) < 5e-6)
        lower, upper = result["interval"]
        self.assertTrue(lower < standardized < upper)
        pooled = se * 2  # equal arms, n=8
        width_limit = self.bindings["BIND-0099-randomized"]["parameters"]["max_interval_halfwidth_sd"]
        self.assertLessEqual((upper - lower) / 2, width_limit * pooled)
        obs = read(ANALYST / "feed-obs-runs.csv")
        self.assertEqual(Counter(r["arm"] for r in obs), {"early": 4, "late": 4})
        self.assertAlmostEqual(contrast(obs, "arm", "early", hplc), 0.00447275)
        self.assertEqual(self.pilot["BIND-0099-observational"]["outcome_source"], "method_abstained")

    def test_execution_selection(self):
        report = json.loads(Path("benchmarks/execution/execution.json").read_text())
        records = {r["manifest"]["binding"]: r for r in report["records"]}
        self.assertEqual((len(records), len(records.keys() & self.bindings.keys())), (15, 9))
        self.assertEqual("unit_conflict" in records["BIND-0005-primary"]["manifest"],
                         "corroboration" not in self.refs["REF-zinc-method-bias"])
        lots = read("benchmarks/execution/lots.csv")
        bias = mean(float(r["inhouse"]) - float(r["supplier"]) for r in lots)
        sample = records["BIND-0005-sampling"]["result"]
        self.assertAlmostEqual(bias, sample["estimate"])
        self.assertFalse(sample["covered"])
        runs = fixture(12)
        self.assertEqual(len({r["run"] for r in runs}), 16)
        cells = Counter((r["scale"], r["supplemented"]) for r in runs)
        self.assertEqual(sorted(cells.values()), [4] * 4)
        # Invert the order of differencing: contrast scales first, then arms.
        gaps = [contrast([r for r in runs if r["supplemented"] == arm],
                         "scale", "200", lambda r: float(r["titer"])) for arm in ("1", "0")]
        self.assertAlmostEqual(gaps[0] - gaps[1], self.plans["EVAL-0012"]["oracle"])
        clones = read("benchmarks/execution/clones.csv")
        self.assertEqual(len({r["clone"] for r in clones}), 40)
        self.assertEqual(Counter(r["split"] for r in clones), {"train": 30, "test": 10})
        self.assertEqual(records["BIND-0122-resolution"]["result"]["outcome_source"], "scorer_rejected")

    def test_clocks_and_rca(self):
        long = read(ANALYST / "measurements.csv")
        self.assertEqual(len(long), 476)
        self.assertTrue(all(float(r["sampled_at"]) <= float(r["available_at"]) for r in long))
        self.assertEqual(sum(float(r["value"]) < 0 for r in long), 29)
        self.assertEqual({r["arm"] for r in long if r["study"] == "FEED"
                          and float(r["sampled_at"]) == 24}, {"early"})
        rows = read(ANALYST / "media-runs.csv")
        self.assertEqual(len(rows), 8)
        self.assertEqual(len({(r["preparation_block"], r["preparation_deviation"])
                              for r in rows}), 2)
        full, reduced = [self.bindings["BIND-0152-" + name]["parameters"]
                         for name in ("full-evidence", "evidence-removed")]
        differences = []
        for key in full["candidate_columns"]:
            self.assertEqual(Counter(r[key] for r in rows), {"True": 4, "False": 4})
            diff = contrast(rows, key, "True", lambda r: float(r["lactate_probe_final"])
                            - float(r["lactate_ref_final"]))
            differences.append(diff)
        self.assertAlmostEqual(min(differences), 0.24220325)
        self.assertAlmostEqual(max(differences), 1.59575175)
        # Cross the two recorded endpoint choices with the two recorded decision rules.
        # Count qualifying contrasts without printing any candidate label or threshold.
        for endpoint in (full["outcome_column"], reduced["outcome_column"]):
            gaps = [abs(contrast(rows, k, "True", lambda r: float(r[endpoint])))
                    for k in full["candidate_columns"]]
            self.assertEqual([sum(x >= rule["contrast_threshold"] for x in gaps)
                              for rule in (full, reduced)], [1, 0])


if __name__ == "__main__":
    unittest.main(verbosity=2)
