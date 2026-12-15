#!/usr/bin/env python3
"""Replay the seven #35 analytical fixtures. Methods receive only analyst inputs."""

import argparse
from functools import lru_cache
import json
from math import isclose

from benchmark_evidence import checksum
from evaluation_contract import ROOT, AnalystBundle, load_contracts, load_yaml
from execution_evidence import runtime_stamp
from execution_plan import validate_partition
from qualification_diagnostics import diagnose
from run_evaluations import invoke
from run_template_pilot import build_analyst_bundle


DIRECTORY = ROOT / "benchmarks/analytical-fixtures"
TEMPLATES = ROOT / "benchmarks/evaluation/templates.yaml"


@lru_cache(maxsize=1)
def linear_template():
    return next(t for t in load_contracts()["templates.yaml"]["templates"]
                if t["implementation"] == "scripts.evaluation_templates.linear_forecast")


def predict(rows, *, split, feature, instance):
    binding = {
        "id": instance, "instance": instance, "context": "analytical-fixture",
        "parameters": dict(unit_key="unit", split_column=split, predictor_columns=[feature],
                           target_column="endpoint"),
    }
    bundle, _ = build_analyst_bundle(binding, linear_template(), rows)
    result = invoke(linear_template()["implementation"], bundle)
    return (None, "method-abstention") if result.abstained else (result.predictions, None)


def built_in(module, method, instance, rows, columns, options):
    # Fixture-specific preparation already projected rows to the permitted columns.
    bundle = AnalystBundle(instance, "analytical-fixture", "", (), None, tuple(rows), (),
                           columns=columns, options=options)
    result = invoke(f"scripts.{module}.{method}", bundle)
    if result.abstained:
        return None, "method-abstention"
    return result.value, None


def profile(rows, options, route):
    if not {"run", "day"} <= rows[0].keys():
        return None, "missing-linkage"
    selected = [{"vcd": r["vcd"]} for r in rows
                if r["run"] == options["run"] and r["day"] <= options["through_day"]]
    return built_in("evaluation_templates", "run_profile_summary", "SQI-0001", selected,
                    {"summary_column": "vcd"}, {"statistic": "max"})


def grouped(rows, options, route):
    diagnostics = diagnose(rows, {"split_key": route, "split_group_key": "family"})
    for reason in ("missing-split-group", "missing-partition", "too-few-partitions", "partition-overlap"):
        if reason in diagnostics["flags"]:
            return None, reason
    return predict(rows, split=route, feature="feature", instance="SQI-0254")


def assignment(rows, options, route):
    if route == "randomized":
        if "assignment" not in rows[0]:
            return None, "missing-assignment"
        fields = {"arm_column": "arm", "outcome_column": "endpoint",
                  "assignment_mechanism_column": "assignment"}
        expanded = [dict(arm=r["arm"], endpoint=r["endpoint"], assignment=r["assignment"])
                    for r in rows for _ in range(r["randomized"])]
        return built_in("evaluation_templates", "randomized_interval_contrast", "SQI-0099",
                        expanded, fields, {"test_arm": "treated", "comparator_arm": "control"})
    if route != "crude" and route not in rows[0]:
        return None, "missing-adjustment"
    strata = {r.get(route) for r in rows}

    def n(cell):
        return sum(r["observational"] for r in cell)

    def average(cell):
        return sum(r["endpoint"] * r["observational"] for r in cell) / n(cell)

    weighted = []
    for stratum in sorted(strata):
        control = [r for r in rows if r.get(route) == stratum and r["arm"] == "control"]
        treated = [r for r in rows if r.get(route) == stratum and r["arm"] == "treated"]
        if not n(control) or not n(treated):
            return None, "no-overlap"
        weighted.append((n(control) + n(treated)) * (average(treated) - average(control)))
    return sum(weighted) / n(rows), None


def temporal(rows, options, route):
    clocks = options["clocks"]
    clock = clocks.get(route)
    origin = options["origin"]
    if clock is None or not clock[0] <= clock[1] <= origin:
        return None, "inadmissible-at-origin"
    params = {"unit_key": "unit", "split_column": "split", "target_column": "endpoint",
              "predictor_columns": [route]}
    split = {"group_by": "unit", "assignment_column": "split", "forecast_origin": origin,
             "horizon": options["horizon"], "partitions": options["partitions"]}
    validate_partition(rows, params, split, clocks)
    return predict(rows, split="split", feature=route, instance="SQI-0008")


def reference_assay(rows, options, route):
    row, = rows
    if not {"sensor_source", "sensor_calibration", "source", "calibration"} <= row.keys():
        return None, "missing-reference-provenance"
    if row["sensor_source"] == row["source"] or row["sensor_calibration"] == row["calibration"]:
        return None, "shared-source-or-calibration"
    if row["sensor"] >= options["threshold"]:
        return None, "no-flagged-deviation"
    return ("process-deviation" if row["readout"] < options["threshold"] else "sensor-artifact"), None


def reconstruct(rows, options, route):
    if route == "direct":
        return {r["unit"]: r["direct"] for r in rows}, None
    if not {"gain", "offset"} <= rows[0].keys() or any(r["gain"] == 0 for r in rows):
        return None, "missing-calibration"
    return {r["unit"]: (r[route] - r["offset"]) / r["gain"] for r in rows}, None


def optimize(rows, options, route):
    available = rows[0].keys()
    if not {"rate", "ammonia", "titer"} <= available or not {"viable", "nonviable"} & available:
        return None, "missing-constraint"
    projected = [dict(rate=r["rate"], ammonia=r["ammonia"], titer=r["titer"],
                      viable=r["viable"] if "viable" in available else 100 - r["nonviable"])
                 for r in rows]
    return built_in("execution_methods", "constrained_maximum", "SQI-0011", projected,
                    {"decision_columns": ["rate", "ammonia", "viable", "titer"]}, options)


CHECKS = {"A1": profile, "A2": grouped, "A3": assignment, "A4": temporal,
          "A5": reference_assay, "A6": reconstruct, "A7": optimize}


def run_control(fixture_id, fixture, control):
    """Construct one explicit control projection. #36 owns general semantic masking."""
    columns = fixture["columns"]
    dropped = set(control.get("drop", []))
    if dropped - set(columns):
        raise ValueError(f"{fixture_id}: unknown projected column")
    source = fixture["rows"]
    if "row" in control:
        source = [source[control["row"]]]
    rows = [{key: value for key, value in zip(columns, row, strict=True) if key not in dropped}
            for row in source]
    options = fixture.get("options", {})
    route = control.get("route")
    if control.get("omit_release"):
        options = {**options, "clocks": {k: v for k, v in options["clocks"].items() if k != route}}
    return CHECKS[fixture_id](rows, options, route)


def matches(observed, declared, tolerance):
    if isinstance(declared, dict):
        return (isinstance(observed, dict) and observed.keys() == declared.keys()
                and all(matches(observed[key], value, tolerance) for key, value in declared.items()))
    if isinstance(declared, (int, float)):
        return isinstance(observed, (int, float)) and isclose(observed, declared, abs_tol=tolerance, rel_tol=0)
    return observed == declared


def replay():
    input_path = DIRECTORY / "inputs.yaml"
    reference_path = DIRECTORY / "references.yaml"
    inputs = load_yaml(input_path)
    references = load_yaml(reference_path)
    method_files = ("check_analytical_fixtures", "evaluation_contract", "evaluation_templates",
                    "execution_methods", "execution_plan", "execution_worker",
                    "qualification_diagnostics", "run_evaluations", "run_template_pilot")
    results = []
    for fixture_id, fixture in inputs["fixtures"].items():
        ref = references["fixtures"][fixture_id]
        for name, control in ref["controls"].items():
            observed, reason = run_control(fixture_id, fixture, control)
            tolerance = references["absolute_tolerance"]
            compare_to = control.get("compare_to")
            target = ref["controls"][compare_to]["value"] if compare_to else control.get("value")
            if reason is None and target is not None and not matches(observed, target, tolerance):
                reason = "outside-tolerance"
            status = "tested-insufficient" if reason else "tested-sufficient"
            verified = (status == control["status"] and reason == control.get("reason")
                        and matches(observed, control.get("value"), tolerance))
            results.append({"fixture": fixture_id, "control": name, "status": status,
                            "observed": observed, "reason": reason, "matches_reference": verified})
    return {
        "fixture_version": inputs["version"],
        "reference_version": references["version"],
        "evidence_scope": "mechanism-only",
        "verified_sqis": [],
        "catalog_commit": inputs["catalog_commit"],
        "tolerance": references["absolute_tolerance"],
        "environment": runtime_stamp(),
        "input_sha256": {str(p.relative_to(ROOT)): checksum(p)
                         for p in (input_path, reference_path, TEMPLATES,
                                   *(ROOT / "scripts" / f"{name}.py" for name in method_files))},
        "controls": results,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true", help="Emit observed results and exact input digests")
    args = parser.parse_args()
    report = replay()
    failures = [r for r in report["controls"] if not r["matches_reference"]]
    if args.json:
        print(json.dumps(report, indent=2, allow_nan=False))
    else:
        total = len(report["controls"])
        print(f"{total - len(failures)}/{total} controls matched independent references")
        for row in failures:
            print(json.dumps(row, allow_nan=False))
    return bool(failures)


if __name__ == "__main__":
    raise SystemExit(main())
