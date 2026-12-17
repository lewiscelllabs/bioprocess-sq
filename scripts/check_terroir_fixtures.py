#!/usr/bin/env python3
"""Operator replay of the seven #35/#36 fixtures through P0 canonical relations.

References and scoring are operator-only. Existing workers receive allowlisted
analyst bundles, including no held-out target values in predictive bundles.
"""
import argparse
from contextlib import closing
from hashlib import sha256
import json

from check_analytical_fixtures import CHECKS, matches
from evaluation_contract import AnalystBundle, load_yaml
from execution_evidence import runtime_stamp
from execution_plan import validate_partition
from information_mask import drop_closure, project_rows
from qualification_diagnostics import diagnose
from run_evaluations import invoke
from terroir_cdm import ROOT, new_database, assert_valid, VERSION
from terroir_analytical import (
    BINDINGS, INPUT, analyst_projection, bindings, eligible_fields, load_analyst,
    retrieve, withheld_fields,
)

REQUEST_KEYS = {"route", "drop", "row", "omit_release"}
REFERENCES = "benchmarks/analytical-fixtures/references.yaml"


def verify_pins():
    manifest = bindings()
    for path, digest in manifest["pins"].items():
        if sha256((ROOT / path).read_bytes()).hexdigest() != digest:
            raise ValueError(f"P1 evidence pin mismatch: {path}")
    return manifest


def prediction_bundle(rows, split, feature, instance):
    """Existing linear worker contract, from already-redacted CDM rows.

    The historical builder requires held-out targets for its scoring return;
    we do not supply dummy targets or rejoin operator-only values to use it.
    """
    train, test = [], []
    for row in rows:
        basic = {k: row[k] for k in ("unit", feature)}
        if row[split] == "train":
            train.append({**basic, "endpoint": row["endpoint"]})
        elif row[split] == "test":
            test.append(basic)
        else:
            raise ValueError("Unknown partition")
    if not train or not test or {r["unit"] for r in train} & {r["unit"] for r in test}:
        raise ValueError("Missing or overlapping partitions")
    return AnalystBundle(instance, "analytical-fixture", "unit", (feature,), "endpoint",
                         tuple(train), tuple(test),
                         columns={"predictor_columns": [feature], "target_column": "endpoint"})


def predict(rows, split, feature, instance):
    bundle = prediction_bundle(rows, split, feature, instance)
    result = invoke("scripts.evaluation_templates.linear_forecast", bundle)
    return (None, "method-abstention") if result.abstained else (result.predictions, None)


def evaluate(db, fid, request):
    """Only public control selection/masks arrive here, never reference answers."""
    if set(request) - (REQUEST_KEYS - {"omit_release"}):
        raise ValueError("Unexpected scoring data in analyst request")
    rows, options = retrieve(db, fid)
    fields = bindings()["fixtures"][fid]["fields"]
    if "row" in request:
        row = request["row"]
        if not isinstance(row, int) or not 0 <= row < len(rows):
            raise ValueError("Invalid public source-row selector")
        rows = [rows[row]]
    if not set(request.get("drop", [])) <= set(fields):
        raise ValueError("Unknown reporting-field mask")
    dropped = drop_closure(request.get("drop", []), fields=list(fields), mode="reporting-field")
    rows = project_rows(rows, dropped)
    route = request.get("route")
    if fid == "A2":
        diagnostics = diagnose(rows, {"split_key": route, "split_group_key": "family"})
        for reason in ("missing-split-group", "missing-partition", "too-few-partitions", "partition-overlap"):
            if reason in diagnostics["flags"]:
                return None, reason
        # Only the accepted family split has admitted training targets.
        if route != "group_split":
            return None, "unqualified-split"
        return predict(rows, route, "feature", "SQI-0254")
    if fid == "A4":
        if route not in eligible_fields(db):
            return None, "inadmissible-at-origin"
        params = {"unit_key": "unit", "split_column": "split", "target_column": "endpoint",
                  "predictor_columns": [route]}
        split = {"group_by": "unit", "assignment_column": "split",
                 "forecast_origin": options["origin"], "horizon": options["horizon"],
                 "partitions": options["partitions"]}
        validate_partition(rows, params, split, options["clocks"])
        return predict(rows, "split", route, "SQI-0008")
    return CHECKS[fid](rows, options, route)


def score(value, reason, control, controls, tolerance):
    """Same independent reference comparisons and disposition rule as #35."""
    compare_to = control.get("compare_to")
    target = controls[compare_to]["value"] if compare_to else control.get("value")
    if reason is None and target is not None and not matches(value, target, tolerance):
        reason = "outside-tolerance"
    status = "tested-insufficient" if reason else "tested-sufficient"
    return {"observed": value, "reason": reason, "status": status,
            "matches_reference": (status == control["status"] and reason == control.get("reason")
                                  and matches(value, control.get("value"), tolerance))}


def failure_layer(control_name, reason):
    """Classify deliberate controls, not diagnosed defects of the accepted CDM."""
    if reason is None:
        return None
    if reason == "outside-tolerance" or reason == "method-abstention":
        return "scientific-adequacy"
    if reason.startswith("missing-") or control_name == "unknown-release":
        return "source-reporting"
    return "semantic-eligibility"


def replay():
    manifest = verify_pins()
    inputs = load_yaml(ROOT / INPUT)
    analyst = analyst_projection(inputs)
    # Only the operator retains the original input and independent answers.
    reference = load_yaml(ROOT / REFERENCES)
    results, preservation = [], []
    with closing(new_database()) as db, closing(new_database()) as unknown:
        load_analyst(db, analyst)
        load_analyst(unknown, {"A4": analyst["A4"]}, omit_release="timely")
        assert_valid(db)
        for fid, fixture in inputs["fixtures"].items():
            projected, options = retrieve(db, fid)
            original = [dict(zip(fixture["columns"], r, strict=True)) for r in fixture["rows"]]
            expected = [{k: v for k, v in row.items() if k not in withheld_fields(fid, row)} for row in original]
            preservation.append({"fixture": fid, "source_rows": len(original),
                                 "retrieved_rows": len(projected),
                                 "withheld_cells": sum(len(withheld_fields(fid, row)) for row in original),
                                 "matches_analyst_projection": (expected == projected
                                     and options == fixture.get("options", {}))})
            controls = reference["fixtures"][fid]["controls"]
            for name, control in controls.items():
                request = {k: v for k, v in control.items() if k in REQUEST_KEYS}
                value, reason = evaluate(unknown if request.pop("omit_release", False) else db, fid, request)
                outcome = score(value, reason, control, controls, reference["absolute_tolerance"])
                results.append({"fixture": fid, "control": name,
                                "failure_layer": failure_layer(name, outcome["reason"]), **outcome})
        routes = db.execute("""SELECT study_id,pathway_id,declared_complete
            FROM terroir.v_route_evidence ORDER BY study_id,pathway_id""").fetchall()
    return {
        "binding_version": manifest["version"], "core_version": VERSION,
        "source_commit": manifest["source_commit"], "evidence_scope": "mechanism-only",
        "verified_sqis": [], "qualified_biological_substitutions": 0,
        "tolerance": reference["absolute_tolerance"], "environment": runtime_stamp(),
        "input_sha256": manifest["pins"],
        "adapter_sha256": {str(p.relative_to(ROOT)): sha256(p.read_bytes()).hexdigest()
                           for p in (BINDINGS, ROOT / "scripts/terroir_analytical.py", ROOT / "scripts/check_terroir_fixtures.py")},
        "preservation": preservation, "declared_fixture_routes": routes, "controls": results,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true", help="Operator-only report with observed answers")
    args = parser.parse_args()
    report = replay()
    controls = report["controls"]
    passed = sum(c["matches_reference"] for c in controls)
    preservation = report["preservation"]
    retained = sum(r["matches_analyst_projection"] for r in preservation)
    if args.json:
        print(json.dumps(report, indent=2, allow_nan=False))
    else:
        print(f"{retained}/{len(preservation)} analyst fixture projections preserved; "
              f"{passed}/{len(controls)} independent controls matched through TERROIR.")
        for row in [r for r in controls if not r["matches_reference"]]:
            print(json.dumps(row, allow_nan=False))
    return int(passed != 33 or len(controls) != 33 or retained != 7 or len(preservation) != 7)


if __name__ == "__main__":
    raise SystemExit(main())
