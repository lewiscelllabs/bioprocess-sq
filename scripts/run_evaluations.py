"""Replay the locked M3 fixture selection. See docs/benchmark-execution.md."""
import argparse
from dataclasses import asdict
from importlib.metadata import version
import json
import math
from pathlib import Path
import platform
import subprocess
import sys
import tempfile

import numpy as np
from jsonschema import Draft202012Validator

from benchmark_qualification import scientific_hash

from evaluation_templates import IMPLEMENTATIONS, MethodResult
from execution_plan import CLOCKS, REPORT, ROOT, digest, plan
from run_template_pilot import baseline_rmse, score as pilot_score

RESAMPLING = {"seed": 3301, "draws": 4096, "level": 0.95}
WORKER_ENV = {"OPENBLAS_NUM_THREADS": "1", "MKL_NUM_THREADS": "1", "OMP_NUM_THREADS": "1"}


def invoke(method, bundle):
    """No external code, plugin names, inherited environment or scorer arguments."""
    if method not in IMPLEMENTATIONS:
        raise ValueError("Only reviewed built-ins are enabled")
    with tempfile.TemporaryDirectory() as work:
        run = subprocess.run(
            [sys.executable, "-I", "-B", str(ROOT / "scripts/execution_worker.py")],
            input=json.dumps([method, asdict(bundle)], allow_nan=False), text=True,
            capture_output=True, check=True, timeout=30, cwd=work, env=WORKER_ENV,
        )
    answer = json.loads(run.stdout)
    if answer.get("interval") is not None:
        answer["interval"] = tuple(answer["interval"])
    return MethodResult(**answer)


def ranks(values):
    """Midranks at a fixed resolution, so BLAS roundoff cannot break ties."""
    values = np.round(values, decimals=12)
    return np.array([(values < x).sum() + ((values == x).sum() + 1) / 2 for x in values])


def predictive_metrics(predictions, withheld):
    units = sorted(withheld)
    y = np.array([withheld[u] for u in units])
    estimate = np.array([predictions[u] for u in units])
    squared = (estimate - y) ** 2
    rng = np.random.default_rng(RESAMPLING["seed"])
    samples = rng.choice(squared, (RESAMPLING["draws"], len(units)))
    draws = np.sqrt(samples.mean(axis=1))
    rho = None
    y_rank, estimate_rank = ranks(y), ranks(estimate)
    if np.ptp(y_rank) and np.ptp(estimate_rank):
        rho = float(np.corrcoef(y_rank, estimate_rank)[0, 1])
    return {"test_rmse": float(np.sqrt(squared.mean())), "spearman": rho,
            "uncertainty": {**RESAMPLING, "method": "test-unit percentile RMSE",
                            "bounds": np.quantile(draws, [0.025, 0.975]).tolist(),
                            "bootstrap_sd": float(draws.std(ddof=1))}}


def finite(number):
    return type(number) in (int, float) and math.isfinite(number)


def score(binding, template, reference, rows, withheld, result):
    """Validate the answer before gating. A rejection never counts as recovery."""
    rule, params = template["acceptance"], binding["parameters"]
    per_unit = template["scoring"] == "per_unit_rmse"
    interval = template["output"] == "interval_estimate"
    residual = result.training_residual_rmse
    if not finite(residual) or residual < 0 or type(result.abstained) is not bool:
        raise ValueError("Invalid fit diagnostic")
    if result.abstained:
        if (not template.get("supports_insufficient_evidence") or not result.abstention_reason
                or result.predictions or result.value is not None or result.interval is not None):
            raise ValueError("Malformed abstention")
        return {"outcome_source": "method_abstained", "outcome": "insufficient_evidence",
                "reason": result.abstention_reason, "training_residual_rmse": residual,
                "computational_pass": bool(reference.get("deliberately_non_identifiable")
                                           and reference["expected_result"] == "insufficient_evidence")}
    if per_unit:
        if (not withheld or result.value is not None or result.interval is not None
                or set(result.predictions) != set(withheld)
                or not all(map(finite, result.predictions.values())) or rule["kind"] != "beats_baseline"):
            raise ValueError("Incomplete or invalid predictions")
        if template.get("precision_gate") and residual > params["precision_requirement"]:
            return {"outcome_source": "scorer_rejected", "outcome": "insufficient_evidence",
                    "computational_pass": False, "training_residual_rmse": residual}
        metrics = predictive_metrics(result.predictions, withheld)
        if template["id"] == "screen-ridge":
            if (not result.coefficients or len(result.coefficients) != len(params["predictor_columns"])
                    or not all(map(finite, result.coefficients))):
                raise ValueError("Missing standardized coefficients")
            base = baseline_rmse(params["baseline"], binding, rows, withheld)
            passed = (metrics["test_rmse"] < base and metrics["spearman"] is not None
                      and metrics["spearman"] >= rule["margin"])
            return {**metrics, "baseline_rmse": base, "coefficients": result.coefficients,
                    "training_residual_rmse": residual, "outcome_source": "scored",
                    "outcome": "beats_baseline" if passed else "failed",
                    "computational_pass": passed and reference["expected_result"] == "beats_baseline"}
    else:
        if (not finite(result.value) or not finite(reference.get("value")) or result.predictions
                or interval != (result.interval is not None)):
            raise ValueError("Malformed scalar or absent oracle")
        if interval:
            lo, hi = result.interval
            if not finite(lo) or not finite(hi) or not lo <= result.value <= hi:
                raise ValueError("Invalid interval")
            if rule["kind"] != "interval_covers_reference" or not rule.get("interval_discipline"):
                raise ValueError("Missing interval discipline")
            covered = lo <= reference["value"] <= hi
            width_ok = hi - lo <= rule["margin"]
            passed = covered and width_ok
            return {"estimate": result.value, "error": abs(result.value - reference["value"]),
                    "uncertainty": {"method": "paired percentile", "level": 0.95,
                                    "seed": params["seed"], "draws": params["draws"],
                                    "bounds": result.interval},
                    "covered": covered, "width_ok": width_ok, "outcome_source": "scored",
                    "outcome": "matches_reference" if passed else "failed",
                    "computational_pass": passed and reference["expected_result"] == "matches_reference"}
        if rule["kind"] == "exact_match":
            labels = sorted({row[params["group_endpoint"][0]] for row in rows})
            if type(result.value) is not int or not 0 <= result.value < len(labels):
                raise ValueError("Unknown category")
            passed = result.value == reference["value"]
            return {"estimate": labels[result.value], "error": int(not passed),
                    "outcome_source": "scored", "outcome": "matches_reference" if passed else "failed",
                    "computational_pass": passed and reference["expected_result"] == "matches_reference"}
        if rule["kind"] != "absolute_tolerance":
            raise ValueError("Unsupported scalar criterion")
        metrics = {}
    scored = pilot_score(binding, template, reference, rows, withheld, result)
    return {**metrics, **{k: scored[k] for k in ("outcome", "outcome_source", "estimate", "error",
                                                "baseline_rmse", "training_residual_rmse")},
            "computational_pass": scored["passed"] and scored["outcome_source"] == "scored"}


def execute(case, files, environment):
    b, t, ref, sq, sqi, evaluation, rows, bundle, withheld = case
    manifest = {
        "sq": sq["id"], "sqi": sqi["id"], "evaluation": evaluation["id"],
        "revisions": {"sqi": scientific_hash(sqi), "evaluation": digest(evaluation),
                      "binding": digest(b), "template": digest(t), "reference": digest(ref)},
        "dataset": {"id": b["dataset_ref"], "sha256": files[b["dataset_ref"]],
                    "type": "synthetic", "rows": len(rows), "test_units": len(withheld)},
        "binding": b["id"], "context": b["context"], "design": b["design_status"],
        "template": t["id"], "version": t["version"], "implementation": t["implementation"],
        "objective": t["objective"], "catalog_objective": sq["objective_id"],
        "parameters": b["parameters"], "output": t["output"], "metric": t["metric"],
        "acceptance": t["acceptance"], "reference": ref["id"], "kind": ref["kind"],
        "estimand": ref["estimand"], "split": ref["split"], "properties": ref["properties"],
        "limitations": ref["limitations"], "expected": ref["expected_result"],
        "qualification": "pending", "reference_source": ref["value_source"],
    }
    catalog_unit = sqi["bindings"].get("unit")
    if catalog_unit and catalog_unit.replace("µ", "u") != ref["estimand"].get("unit", "").replace("µ", "u"):
        manifest["unit_conflict"] = {"catalog": catalog_unit, "reference": ref["estimand"].get("unit")}
    if "separate_implementation" in ref:
        manifest["separation"] = ref["separate_implementation"]
    if withheld:
        manifest["clock"] = CLOCKS[sqi["id"]]
    fingerprint = digest([files, environment, manifest])
    result = invoke(t["implementation"], bundle)
    scored = score(b, t, ref, rows, withheld, result)
    return {"manifest": manifest, "fingerprint": fingerprint, "status": "executed",
            "result": scored, "evidence_sha256": digest([fingerprint, scored])}


def run():
    files, cases = plan()
    environment = {"python": platform.python_version(), "system": platform.system(),
                   "machine": platform.machine(), "worker": WORKER_ENV,
                   "packages": {name: version(name) for name in ("numpy", "PyYAML", "jsonschema", "referencing")}}
    report = {"schema_version": "1.0.0", "contract": "0.3.0", "zone": "runner",
            "environment": environment, "files": files,
            "records": [execute(case, files, environment) for case in cases]}
    schema = json.loads((ROOT / "schemas/execution.schema.json").read_text())
    Draft202012Validator(schema).validate(report)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, help="Write a new runner-zone evidence file")
    parser.add_argument("--check", action="store_true", help="Require byte-identical evidence")
    args = parser.parse_args()
    report = run()
    data = json.dumps(report, sort_keys=True, indent=2, allow_nan=False) + "\n"
    for row in report["records"]:
        result = row["result"]
        print(row["manifest"]["binding"], result["outcome_source"], result["outcome"],
              "PASS" if result["computational_pass"] else "FAIL")
    if args.check and REPORT.read_bytes() != data.encode():
        raise SystemExit("Evidence differs from the recorded run (including environment)")
    if args.output:
        args.output.write_text(data)


if __name__ == "__main__":
    main()
