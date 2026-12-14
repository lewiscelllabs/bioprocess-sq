"""Regression and negative controls for the small #33 execution selection."""
from copy import deepcopy
import csv
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch

from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from check_execution_replay import compare
from evaluation_templates import MethodResult
from execution_coverage import coverage
from execution_evidence import current_inputs, runtime_stamp, science_checksum
from execution_plan import CLOCKS, DIRECTORY, REPORT, digest, plan, prepare, validate_partition
from explorer_execution import projection
from generate_benchmark_index import load_datasets
from generate_catalog_explorer import build_index
from run_evaluations import WORKER_ENV, execute, invoke, predictive_metrics, score
from transfer_reference import scale_interaction


class ExecutionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.files, cases = plan()
        cls.cases = {c[0]["id"]: c for c in cases}
        cls.report = json.loads(REPORT.read_bytes())
        cls.rows = {r["manifest"]["binding"]: r for r in cls.report["records"]}
        cls.questions = build_index()["questions"]
        cls.datasets = load_datasets(ROOT)[0]

    def grade(self, name, answer, reference=None):
        binding, template, ref, *_, rows, bundle, withheld = self.cases["BIND-" + name]
        return score(binding, template, reference or ref, rows, withheld, answer)

    def test_replay_every_context_and_verify_digests(self):
        schema = json.loads((ROOT / "schemas/execution.schema.json").read_bytes())
        validator = Draft202012Validator(schema)
        validator.validate(self.report)
        self.assertEqual(len(self.report["records"]), 15)
        self.assertEqual(self.cases.keys(), self.rows.keys())
        self.assertEqual(current_inputs(self.report["files"]), self.files)
        environment = {**runtime_stamp(), "worker": WORKER_ENV}
        replay = {**self.report, "environment": environment, "files": self.files, "records": []}
        for name, case in self.cases.items():
            with self.subTest(binding=name):
                saved = self.rows[name]
                fresh = execute(case, self.files, environment)
                for record, stamp, files in ((saved, self.report["environment"], self.report["files"]),
                                             (fresh, environment, self.files)):
                    self.assertEqual(digest([files, stamp, record["manifest"]]), record["fingerprint"])
                    self.assertEqual(digest([record["fingerprint"], record["result"]]), record["evidence_sha256"])
                replay["records"].append(fresh)
        compare(self.report, json.loads(json.dumps(replay, allow_nan=False)))
        self.assertEqual(sum(r["result"]["computational_pass"] for r in self.rows.values()), 13)
        # #33 recorded a unit_conflict marker here because SQI-0005 specifies uM while
        # the reference manifest specified mg/L. The #203 correction resolved that at the
        # source: both reference entries are now uM, matching the frozen SQI binding, and
        # a unit-consistency check in scripts/validate_evaluation_contract.py keeps them
        # aligned. The detector in run_evaluations.py stays as a live guard; what changes
        # is that it must no longer fire.
        self.assertNotIn("unit_conflict", self.rows["BIND-0005-primary"]["manifest"])
        self.assertEqual(
            self.rows["BIND-0005-primary"]["manifest"]["estimand"]["unit"], "uM")
        self.assertFalse(
            any("unit_conflict" in r["manifest"] for r in self.rows.values()),
            "no execution context should carry a unit conflict after the #203 correction")
        self.assertEqual(self.rows["BIND-0004-primary"]["manifest"]["objective"], "association")
        self.assertTrue(all(r["manifest"]["qualification"] == "pending" for r in self.rows.values()))
        bad = deepcopy(self.report)
        bad["records"][-1]["result"]["computational_pass"] = True
        self.assertFalse(validator.is_valid(bad))

    def test_rank_ties_survive_machine_roundoff_without_rounding_rmse(self):
        truth = {"a": 1., "b": 2., "c": 2., "d": 3.}
        noisy = {**truth, "b": 2. + 1e-15, "c": 2. - 1e-15}
        metrics = predictive_metrics(noisy, truth)
        self.assertAlmostEqual(metrics["spearman"], 1.)
        self.assertGreater(metrics["test_rmse"], 0.)
        self.assertLess(predictive_metrics({**truth, "b": 2.001}, truth)["spearman"], 1.)
        self.assertIsNone(predictive_metrics(dict.fromkeys(truth, 1.), truth)["spearman"])

    def test_interval_width_coverage_and_malformed_results(self):
        def interval(lo, hi):
            return self.grade("0005-sampling", MethodResult({}, 0, 0.2, interval=[lo, hi]))
        self.assertTrue(interval(0.175, 0.225)["computational_pass"])
        self.assertFalse(interval(-10, 10)["computational_pass"])
        with self.assertRaises(ValueError):
            interval(0.25, 0.15)
        with self.assertRaises(ValueError):
            interval(0.15, float("nan"))
        recorded = self.rows["BIND-0005-sampling"]["result"]
        self.assertFalse(recorded["covered"])
        self.assertTrue(recorded["width_ok"])
        self.assertFalse(recorded["computational_pass"])

    def test_abstention_is_not_rejection_or_a_correct_point_answer(self):
        self.assertEqual(self.rows["BIND-0008-censored-origin"]["result"]["outcome_source"], "method_abstained")
        rejection = self.rows["BIND-0122-resolution"]["result"]
        self.assertEqual(rejection["outcome_source"], "scorer_rejected")
        self.assertFalse(rejection["computational_pass"])
        self.assertNotIn("test_rmse", rejection)
        abstain = MethodResult({}, 1, abstained=True, abstention_reason="unavailable")
        self.assertFalse(self.grade("0008-primary", abstain)["computational_pass"])
        withheld = self.cases["BIND-0008-censored-origin"][-1]
        for residual in (0, 1):
            self.assertFalse(self.grade("0008-censored-origin", MethodResult(withheld, residual))["computational_pass"])
        with self.assertRaises(ValueError):
            self.grade("0008-primary", MethodResult({"unexpected": 7}, 100))
        with self.assertRaises(ValueError):
            self.grade("0008-primary", MethodResult(withheld, -1))

    def test_oracle_failure_missing_reference_and_wrong_category(self):
        self.assertFalse(self.grade("0010-primary", MethodResult({}, 0, 2))["computational_pass"])
        self.assertFalse(self.grade("0011-primary", MethodResult({}, 0, 4))["computational_pass"])
        with self.assertRaises(ValueError):
            self.grade("0011-primary", MethodResult({}, 0, 3), {"kind": "analytic"})
        b, t, ref, *_, rows, _, _ = self.cases["BIND-0012-primary"]
        self.assertAlmostEqual(scale_interaction(rows), -0.3)
        with self.assertRaises(ValueError):
            prepare(b, t, {**ref, "value": 0.3})
        with self.assertRaises(ValueError):
            scale_interaction(rows[1:])

    def test_split_group_assignment_and_both_clocks(self):
        b, _, ref, *_, rows, _, _ = self.cases["BIND-0008-primary"]
        params, split, clock = b["parameters"], ref["split"], CLOCKS[b["instance"]]
        for altered in (rows[:-1], rows + rows[:1], [{**rows[0], "split": "test"}, *rows[1:]]):
            with self.assertRaises(ValueError):
                validate_partition(altered, params, split, clock)
        for timing in ((3, 4), (4, 4), (5, 3)):
            with self.assertRaises(ValueError):
                validate_partition(rows, params, split, {**clock, "day3_lactate": timing})
        for column in ("day5_lactate", "proxy", "split"):
            with self.assertRaises(ValueError):
                validate_partition(rows, {**params, "predictor_columns": [column]}, split, clock)

    def test_worker_only_receives_projection_and_builtin_name(self):
        _, template, *_, bundle, withheld = self.cases["BIND-0122-primary"]
        with patch("run_evaluations.subprocess.run") as call:
            with self.assertRaises(ValueError):
                invoke("external.module", bundle)
            call.assert_not_called()
            call.return_value.stdout = '{"predictions": {}, "training_residual_rmse": 0}'
            invoke(template["implementation"], bundle)
            kwargs = call.call_args.kwargs
            method, payload = json.loads(kwargs["input"])
            self.assertEqual(method, template["implementation"])
            self.assertEqual(len(payload["test"]), 10)
            self.assertEqual(set(kwargs["env"]), {"OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"})
            self.assertNotIn("precision_requirement", kwargs["input"])
            self.assertNotIn("reference", kwargs["input"])
            for row in payload["test"]:
                self.assertEqual(set(row), {"clone", "early_vcd", "early_qp"})
            self.assertFalse(set(withheld) & {r["clone"] for r in payload["train"]})

    def test_public_disclosure_and_staleness(self):
        view = projection(ROOT, self.questions, self.datasets)
        self.assertEqual(view["state"], "ready")
        with patch("explorer_execution.runtime_stamp", return_value=self.report["environment"]):
            original = projection(ROOT, self.questions, self.datasets)
        self.assertNotIn("environment", original)
        for environment in (
            {**self.report["environment"], "python": "3.12.100"},
            {**self.report["environment"], "packages": {**self.report["environment"]["packages"], "numpy": "9.9.9"}},
        ):
            with patch("explorer_execution.runtime_stamp", return_value=environment):
                changed = projection(ROOT, self.questions, self.datasets)
            self.assertEqual(changed, {**original, "environment": "changed"})
        questions = deepcopy(self.questions)
        instance = next(i for q in questions for i in q["instances"] if i["id"] == "SQI-0122")
        instance["evaluation"]["metric"] = "revised metric"
        self.assertEqual(projection(ROOT, questions, self.datasets),
                         {"version": 1, "state": "stale", "reason": "inputs-changed"})
        text = json.dumps(view)
        for token in ("REF-", "BIND-", "parameters", "threshold", "precision_requirement",
                      "partitions", "value_source", "harvest_qp", "oracle_artifact", "C38"):
            self.assertNotIn(token, text)
        datasets = deepcopy(self.datasets)
        datasets["fixture-SQI-0005"]["distribution"] = "restricted"
        self.assertNotIn("EVAL-0005", projection(ROOT, self.questions, datasets)["by_evaluation"])
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            for source in [*self.files, "benchmarks/datasets.yaml", str(REPORT.relative_to(ROOT))]:
                (root / source).parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(ROOT / source, root / source)
            for name in ("scripts/run_evaluations.py", "benchmarks/execution/references.yaml",
                         "benchmarks/execution/templates.yaml", "benchmarks/execution/clones.csv",
                         "benchmarks/evaluation/templates.yaml", "benchmarks/evaluation/portfolio-pin.json",
                         "benchmarks/execution/execution.json"):
                path = root / name
                original = path.read_bytes()
                path.write_bytes(original + b"PRIVATE_SENTINEL")
                reason = "artifact-unverified" if path.name == "execution.json" else "inputs-changed"
                self.assertEqual(projection(root, self.questions, self.datasets),
                                 {"version": 1, "state": "stale", "reason": reason})
                path.write_bytes(original)
            report_path = root / REPORT.relative_to(ROOT)
            tampered = deepcopy(self.report)
            tampered["environment"]["python"] = "3.12.100"
            self.assertEqual(science_checksum(tampered), science_checksum(self.report))
            report_path.write_text(json.dumps(tampered))
            self.assertEqual(projection(root, self.questions, self.datasets),
                             {"version": 1, "state": "stale", "reason": "artifact-unverified"})
            shutil.copyfile(REPORT, report_path)
            with (root / "benchmarks/datasets.yaml").open("a") as stream:
                stream.write("\n- {id: locked, distribution: restricted, path: benchmarks/execution/clones.csv}\n")
            self.assertNotIn("EVAL-0122", projection(root, self.questions, self.datasets)["by_evaluation"])
            (root / REPORT.relative_to(ROOT)).unlink()
            self.assertEqual(projection(root, self.questions, self.datasets)["state"], "missing")

    def test_portable_replay_rejects_changed_inputs_and_results(self):
        candidate = deepcopy(self.report)
        candidate["environment"]["python"] = "3.12.100"
        for record in candidate["records"]:
            fingerprint = digest([candidate["files"], candidate["environment"], record["manifest"]])
            record["fingerprint"] = fingerprint
            record["evidence_sha256"] = digest([fingerprint, record["result"]])
        self.assertEqual(science_checksum(candidate), science_checksum(self.report))
        candidate["files"] = self.files
        compare(self.report, candidate)
        candidate["records"][0]["result"]["test_rmse"] += 1e-13
        self.assertNotEqual(science_checksum(candidate), science_checksum(self.report))
        compare(self.report, candidate)
        candidate["records"][0]["result"]["test_rmse"] += 1e-5
        with self.assertRaisesRegex(ValueError, "Replay result differs"):
            compare(self.report, candidate)
        candidate["files"] = {}
        with self.assertRaisesRegex(ValueError, "Replay inputs"):
            compare(self.report, candidate)

    def test_distinct_coverage(self):
        rows = list(coverage())
        self.assertEqual([rows[0][k] for k in ("contexts", "pilot_sqi", "executed_sqi", "without_executed_sqi")],
                         [15, 12, 26, 260])
        with (DIRECTORY / "coverage.csv").open() as stream:
            self.assertEqual(list(csv.DictReader(stream)), [{k: str(v) for k, v in r.items()} for r in rows])
