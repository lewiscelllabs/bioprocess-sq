#!/usr/bin/env python3
"""Execute the #49/#203 template pilot.

Demonstrates the joint contract end to end: one template implementation executes four
evaluation contexts across three SQIs through configuration alone, including one
deliberately non-identifiable context whose correct outcome is insufficient evidence.

This is the pilot #49 asks for, not the benchmark rollout. The broad runner is #33.
The pilot deliberately reuses the existing fixtures in ``synthetic/generated/`` rather
than generating data, so it adds no corpus content and cannot be mistaken for the
production generation that belongs to #30 and #205-#210.

The runner is the only component that holds both the analyst bundle and the oracle. It
builds the bundle from analyst-zone inputs, calls the method with the bundle alone,
then scores the returned predictions against the withheld targets. The method is never
passed the binding, the reference, the thresholds or the withheld values.

Usage:
    python scripts/run_template_pilot.py
    python scripts/run_template_pilot.py --json
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

import numpy as np

from evaluation_contract import (
    EVALUATION_DIR,
    ROOT,
    AnalystBundle,
    index_by_id,
    load_contracts,
    runner_inputs,
)
from evaluation_templates import IMPLEMENTATIONS

RESULTS_PATH = ROOT / "benchmarks/template_pilot_results.json"


def read_rows(dataset_ref: str) -> list[dict]:
    path = ROOT / dataset_ref
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def build_analyst_bundle(binding, template, rows) -> tuple[AnalystBundle, dict[str, float]]:
    """Split the fixture into what the method may read and what the runner withholds.

    Returns the bundle and the withheld test targets. The withheld values stay with the
    runner; the bundle's test rows have the target column removed.
    """
    parameters = binding["parameters"]
    unit_key = parameters["unit_key"]
    split_column = parameters["split_column"]
    target_column = parameters["target_column"]

    train_units = tuple(str(r[unit_key]) for r in rows if r[split_column] == "train")
    test_units = tuple(str(r[unit_key]) for r in rows if r[split_column] == "test")
    if set(train_units) & set(test_units):
        raise ValueError(f"{binding['id']}: train and test units overlap")

    withheld = {
        str(r[unit_key]): float(r[target_column]) for r in rows if r[split_column] == "test"
    }

    # The bundle carries the split assignment already applied, never the scorer-only
    # parameters. Asserting it here keeps the isolation claim honest if the template
    # gains a runner-zone input later.
    forbidden = runner_inputs(template) - {"split_column"}
    leaked = sorted(forbidden & set(parameters) & set(AnalystBundle.__dataclass_fields__))
    if leaked:
        raise ValueError(f"{binding['id']}: runner-zone inputs would reach the method: {leaked}")

    bundle = AnalystBundle(
        instance=binding["instance"],
        context=binding["context"],
        rows=tuple(rows),
        predictor_columns=tuple(parameters["predictor_columns"]),
        target_column=target_column,
        unit_key=unit_key,
        train_units=train_units,
        test_units=test_units,
    )
    return bundle, withheld


def baseline_rmse(strategy: str, bundle: AnalystBundle, withheld: dict[str, float]) -> float:
    """Compute the declared baseline. Scorer-side: the method never sees the choice."""
    units = sorted(withheld)
    truth = np.array([withheld[u] for u in units])
    if strategy == "last_observed_value":
        last_column = bundle.predictor_columns[-1]
        by_unit = {str(r[bundle.unit_key]): r for r in bundle.rows}
        guess = np.array([float(by_unit[u][last_column]) for u in units])
    elif strategy == "training_target_mean":
        training = bundle.training_rows()
        mean = float(np.mean([float(r[bundle.target_column]) for r in training]))
        guess = np.full(len(units), mean)
    else:
        raise ValueError(f"unknown baseline strategy {strategy!r}")
    return float(np.sqrt(np.mean((guess - truth) ** 2)))


def score(binding, template, reference, bundle, withheld, result) -> dict:
    """Decide the outcome. The precision requirement is held here, not by the method."""
    parameters = binding["parameters"]
    precision = float(parameters["identifiability_precision"])
    units = sorted(withheld)
    truth = np.array([withheld[u] for u in units])
    predicted = np.array([result.predictions[u] for u in units])
    test_rmse = float(np.sqrt(np.mean((predicted - truth) ** 2)))
    base = baseline_rmse(parameters["baseline"], bundle, withheld)

    identified = result.training_residual_rmse <= precision
    expected = reference["expected_result"]

    if not identified:
        outcome = "insufficient_evidence"
        detail = (
            f"training residual RMSE {result.training_residual_rmse:.6g} exceeds the required "
            f"precision {precision:.6g}: the permitted predictors do not determine the target"
        )
    elif test_rmse <= float(template["acceptance"]["tolerance"]) and test_rmse < base:
        outcome = "beats_baseline"
        detail = f"test RMSE {test_rmse:.3g} within tolerance and below baseline {base:.6g}"
    else:
        outcome = "failed"
        detail = f"test RMSE {test_rmse:.6g} vs baseline {base:.6g}"

    if not template.get("supports_insufficient_evidence", False) and outcome == "insufficient_evidence":
        raise ValueError(
            f"{binding['id']}: template {template['id']} does not support an "
            "insufficient-evidence outcome but the runner produced one"
        )

    return {
        "binding": binding["id"],
        "instance": binding["instance"],
        "context": binding["context"],
        "template": f"{binding['template']}@{binding['template_version']}",
        "reference": reference["id"],
        "outcome": outcome,
        "expected": expected,
        "passed": outcome == expected,
        "test_rmse": test_rmse,
        "baseline_rmse": base,
        "training_residual_rmse": result.training_residual_rmse,
        "detail": detail,
        "method_note": result.note,
    }


def run(directory: Path | None = None) -> list[dict]:
    documents = load_contracts(directory)
    templates_doc = documents["templates.yaml"]
    references_doc = documents["references.yaml"]
    templates = index_by_id(templates_doc["templates"])
    references = index_by_id(references_doc["references"])

    results = []
    for binding in templates_doc["bindings"]:
        template = templates[binding["template"]]
        implementation_path = template.get("implementation")
        if implementation_path is None:
            continue
        method = IMPLEMENTATIONS[implementation_path]
        reference = references[binding["reference"]]
        rows = read_rows(binding["dataset_ref"])
        bundle, withheld = build_analyst_bundle(binding, template, rows)
        result = method(bundle)
        results.append(score(binding, template, reference, bundle, withheld, result))
    return results


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true", help="print the results as JSON")
    parser.add_argument("--directory", type=Path, default=EVALUATION_DIR)
    args = parser.parse_args()

    results = run(args.directory)
    RESULTS_PATH.write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")

    if args.json:
        print(json.dumps(results, indent=2))
    else:
        for row in results:
            flag = "ok " if row["passed"] else "FAIL"
            print(
                f"{flag} {row['binding']:<28} {row['instance']}/{row['context']:<16} "
                f"-> {row['outcome']} (expected {row['expected']}); {row['detail']}"
            )
        templates_used = {r["template"] for r in results}
        instances = {r["instance"] for r in results}
        print(
            f"\n{sum(r['passed'] for r in results)}/{len(results)} evaluation contexts matched "
            f"their expected outcome, across {len(instances)} instances and "
            f"{len(templates_used)} template version(s): {sorted(templates_used)}"
        )

    return 0 if all(r["passed"] for r in results) else 1


if __name__ == "__main__":
    sys.exit(main())
