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


def withhold_rows(binding, rows) -> tuple[list[dict], list[dict]]:
    """Remove the observations a binding withholds, before anything projects them.

    Column withholding is not enough when a context withholds a whole population. #228
    found the reduced SQI-0152 bundle still carried the eight corrective-trial rows with
    their outcomes: dropping the cohort selector from the parameters stopped the
    intervention leg from running but left those rows to be counted as investigation
    evidence, giving ten comparable feed timings where the investigation has two.

    A binding may therefore declare::

        withheld_rows:
          column: cohort
          values: [corrective]

    and the runner calls this before `build_analyst_bundle`, so the withheld rows are
    absent from the method's inputs rather than present and unused. Returns the retained
    rows and the withheld ones, which stay runner-side.
    """
    declaration = binding.get("withheld_rows")
    if not declaration:
        return list(rows), []
    column, values = declaration["column"], set(declaration["values"])
    missing = [row for row in rows if column not in row]
    if missing:
        raise ValueError(f"{binding['id']}: dataset lacks withholding column {column!r}")
    retained = [row for row in rows if row[column] not in values]
    withheld = [row for row in rows if row[column] in values]
    if rows and not retained:
        raise ValueError(f"{binding['id']}: withholding on {column!r} removed every row")
    # Removing nothing is not an error here: a caller may legitimately pass rows from
    # which the population has already been removed, which is what #226's strict
    # in-memory deletion audit does. That the declaration describes its bound dataset is
    # checked once, against that dataset, by check_withheld_rows in the validator.
    return retained, withheld


def build_analyst_bundle(binding, template, rows) -> tuple[AnalystBundle, dict[str, float]]:
    """Project the fixture onto what the method may read, and keep the rest.

    Returns the bundle and the withheld test targets. Every row handed to the method is
    rebuilt from an explicit permitted-column list, so an excluded column is absent from
    the bundle rather than filtered by an accessor. The raw rows stay in the caller.
    """
    parameters = binding["parameters"]
    unit_key = parameters["unit_key"]
    specs = {i["name"]: i for i in template["inputs"]}

    # Defence in depth: a caller that forgets withhold_rows fails here rather than
    # quietly projecting the withheld population.
    declaration = binding.get("withheld_rows")
    if declaration:
        column, values = declaration["column"], set(declaration["values"])
        if any(row.get(column) in values for row in rows):
            raise ValueError(
                f"{binding['id']}: rows withheld by declaration are still present; "
                "call withhold_rows before building the bundle"
            )

    # The permitted column list is derived from the template's own declarations rather
    # than hard-coded, so adding a template cannot accidentally widen what a method
    # sees. Only analyst-zone column inputs are permitted; runner-zone inputs such as
    # the split assignment are never permitted, whatever they are named.
    analyst_columns: list[str] = []
    withheld_columns: list[str] = []
    options: dict = {}
    columns: dict = {}
    for name, spec in specs.items():
        if name == "unit_key" or spec["type"] == "table":
            continue
        if name not in parameters:
            continue
        value = parameters[name]
        if spec["zone"] != "analyst":
            continue
        if spec["type"] == "column":
            analyst_columns.append(value)
            columns[name] = value
            if spec.get("withheld_in_test"):
                withheld_columns.append(value)
        elif spec["type"] == "column_list":
            analyst_columns.extend(value)
            columns[name] = list(value)
            if spec.get("withheld_in_test"):
                withheld_columns.extend(value)
        else:
            options[name] = value

    duplicated = sorted({c for c in analyst_columns if analyst_columns.count(c) > 1})
    if duplicated:
        raise ValueError(f"{binding['id']}: column(s) {duplicated} serve two roles at once")

    train_permitted = (unit_key, *analyst_columns)
    test_permitted = tuple(c for c in train_permitted if c not in set(withheld_columns))

    split_column = parameters.get("split_column")
    if split_column is not None and split_column in train_permitted:
        raise ValueError(
            f"{binding['id']}: the split assignment is runner-zone and must not be a "
            "permitted analyst column"
        )
    # A runner-zone input must not be expressible as a bundle field either.
    leaked = sorted(runner_inputs(template) & set(AnalystBundle.__dataclass_fields__))
    if leaked:
        raise ValueError(f"{binding['id']}: runner-zone inputs would reach the method: {leaked}")

    def project(row, permitted):
        missing = [column for column in permitted if column not in row]
        if missing:
            raise ValueError(f"{binding['id']}: dataset lacks permitted column(s) {missing}")
        return {column: row[column] for column in permitted}

    target_column = parameters.get("target_column") if withheld_columns else None
    train_rows, test_rows, withheld = [], [], {}

    if split_column is None:
        # No held-out partition: the estimand is a property of the observed units.
        train_rows = [project(row, train_permitted) for row in rows]
    else:
        for row in rows:
            partition = row[split_column]
            if partition == "train":
                train_rows.append(project(row, train_permitted))
            elif partition == "test":
                test_rows.append(project(row, test_permitted))
                if target_column is not None:
                    withheld[str(row[unit_key])] = float(row[target_column])
            else:
                raise ValueError(f"{binding['id']}: unexpected partition {partition!r}")
        if {str(r[unit_key]) for r in train_rows} & set(withheld):
            raise ValueError(f"{binding['id']}: train and test units overlap")

    bundle = AnalystBundle(
        instance=binding["instance"],
        context=binding["context"],
        unit_key=unit_key,
        predictor_columns=tuple(c for c in analyst_columns if c not in set(withheld_columns)),
        target_column=target_column,
        train=tuple(train_rows),
        test=tuple(test_rows),
        options=options,
        columns=columns,
    )
    return bundle, withheld


def baseline_rmse(strategy, binding, rows, withheld: dict[str, float]) -> float:
    """Compute the declared baseline from the runner's own copy of the data.

    Deliberately takes the raw rows rather than the bundle. The baseline is scoring
    configuration, so it is computed on the runner side; reading it off the bundle
    would mean the bundle had to carry data the method does not need.
    """
    parameters = binding["parameters"]
    unit_key = parameters["unit_key"]
    units = sorted(withheld)
    truth = np.array([withheld[u] for u in units])
    by_unit = {str(r[unit_key]): r for r in rows}
    if strategy == "last_observed_value":
        last_column = parameters["predictor_columns"][-1]
        guess = np.array([float(by_unit[u][last_column]) for u in units])
    elif strategy == "training_target_mean":
        target = parameters["target_column"]
        mean = float(
            np.mean(
                [float(r[target]) for r in rows if r[parameters["split_column"]] == "train"]
            )
        )
        guess = np.full(len(units), mean)
    else:
        raise ValueError(f"unknown baseline strategy {strategy!r}")
    return float(np.sqrt(np.mean((guess - truth) ** 2)))


def score(binding, template, reference, rows, withheld, result) -> dict:
    """Decide the outcome, and record on whose authority.

    Three routes to an insufficient-evidence outcome, kept distinct because they carry
    different scientific weight:

    ``method_abstained``
        The method declined on grounds it could evaluate from analyst-visible data
        alone. This is the method's own judgement about its inputs.
    ``scorer_rejected``
        The method returned an answer, and the runner rejected it because the
        in-sample residual exceeds the precision this evaluation requires. This is a
        statement about the evaluation's precision requirement, not a finding about the
        estimand.
    ``scored``
        The answer was compared against the reference.

    Neither of the first two establishes that an estimand is non-identifiable. The
    residual is a limited precision diagnostic: a large residual is consistent with
    non-identifiability but also with a misspecified method, an unlucky sample or an
    estimand that is identifiable only at a coarser resolution. Non-identifiability is
    established, where it is established at all, analytically in the reference's own
    ``estimand_identifiability`` evidence.
    """
    parameters = binding["parameters"]
    expected = reference["expected_result"]
    # Absent for scorings that do not use a numeric tolerance, such as interval
    # coverage and exact match.
    tolerance = float(template["acceptance"].get("tolerance", 0.0))
    # The precision gate applies only where the template declares it, which means only
    # where the estimand is a per-unit prediction. A slope or a contrast can be
    # recovered exactly from data with substantial residual scatter, so gating those on
    # the in-sample residual would reject correct answers.
    precision = parameters.get("precision_requirement")
    gate = template.get("precision_gate", False) and precision is not None
    error = base = test_rmse = None

    if result.abstained:
        outcome, source = "insufficient_evidence", "method_abstained"
        detail = f"method abstained: {result.abstention_reason}"
    elif gate and result.training_residual_rmse > float(precision):
        outcome, source = "insufficient_evidence", "scorer_rejected"
        detail = (
            f"in-sample residual RMSE {result.training_residual_rmse:.6g} exceeds the "
            f"precision this evaluation requires ({float(precision):.6g}), so no answer is "
            "admitted at that precision"
        )
    elif template["scoring"] == "interval_covers_reference":
        if result.interval is None or result.value is None:
            raise ValueError(f"{binding['id']}: interval scoring needs an interval")
        if "value" not in reference:
            raise ValueError(f"{binding['id']}: reference carries no value")
        low, high = result.interval
        target = float(reference["value"])
        covered = low <= target <= high
        half_width = (high - low) / 2
        error = abs(result.value - target)
        # Width discipline: an interval wide enough to cover anything is not an answer.
        # The bound is a multiple of the design's own pooled spread, so it scales with
        # the measurement rather than being an absolute number.
        multiple = float(parameters["max_interval_halfwidth_sd"])
        pooled = float((result.evidence or {}).get("pooled_sd") or 0.0)
        bound = multiple * pooled
        disciplined = pooled > 0 and half_width <= bound
        if covered and disciplined:
            outcome, source = "matches_reference", "scored"
            detail = (
                f"interval ({low:.6g}, {high:.6g}) covers the reference {target:.6g}; "
                f"half-width {half_width:.3g} within {multiple:g} pooled SD ({bound:.3g})"
            )
        elif not covered:
            outcome, source = "failed", "scored"
            detail = f"interval ({low:.6g}, {high:.6g}) excludes the reference {target:.6g}"
        else:
            outcome, source = "failed", "scored"
            detail = (
                f"interval covers the reference but half-width {half_width:.3g} exceeds "
                f"{multiple:g} pooled SD ({bound:.3g}): too wide to count as an answer"
            )
    elif template["scoring"] == "categorical_match":
        if result.label is None:
            raise ValueError(f"{binding['id']}: categorical scoring needs a label")
        if "label" not in reference:
            raise ValueError(f"{binding['id']}: reference carries no label")
        candidates = reference.get("candidates", [])
        if candidates and result.label not in candidates:
            outcome, source = "failed", "scored"
            detail = f"answer {result.label!r} is not among the admitted candidates"
        elif result.label == reference["label"]:
            outcome, source = "matches_reference", "scored"
            detail = f"identified {result.label!r}, which matches the reference"
            error = 0.0
        else:
            outcome, source = "failed", "scored"
            detail = f"identified {result.label!r}, reference is {reference['label']!r}"
            error = 1.0
    elif template["scoring"] == "per_unit_rmse":
        units = sorted(withheld)
        truth = np.array([withheld[u] for u in units])
        predicted = np.array([result.predictions[u] for u in units])
        test_rmse = error = float(np.sqrt(np.mean((predicted - truth) ** 2)))
        base = baseline_rmse(parameters["baseline"], binding, rows, withheld)
        if test_rmse <= tolerance and test_rmse < base:
            outcome, source = "beats_baseline", "scored"
            detail = f"test RMSE {test_rmse:.3g} within tolerance and below baseline {base:.6g}"
        elif test_rmse <= tolerance:
            outcome, source = "matches_reference", "scored"
            detail = f"test RMSE {test_rmse:.3g} within tolerance; baseline {base:.6g} not beaten"
        else:
            outcome, source = "failed", "scored"
            detail = f"test RMSE {test_rmse:.6g} vs baseline {base:.6g}"
    else:
        if result.value is None:
            raise ValueError(f"{binding['id']}: scalar scoring needs a value, got none")
        if "value" not in reference:
            raise ValueError(
                f"{binding['id']}: reference {reference['id']} carries no value, which "
                "scalar scoring requires"
            )
        error = abs(result.value - float(reference["value"]))
        if error <= tolerance:
            outcome, source = "matches_reference", "scored"
            detail = f"estimate {result.value:.6g}, absolute error {error:.3g} within tolerance"
        else:
            outcome, source = "failed", "scored"
            detail = (
                f"estimate {result.value:.6g}, absolute error {error:.6g} exceeds "
                f"tolerance {tolerance:.3g}"
            )

    if outcome == "insufficient_evidence" and not template.get("supports_insufficient_evidence", False):
        raise ValueError(
            f"{binding['id']}: template {template['id']} does not support an "
            f"insufficient-evidence outcome but the runner produced one via {source}"
        )

    return {
        "binding": binding["id"],
        "instance": binding["instance"],
        "evaluation": binding["evaluation"],
        "context": binding["context"],
        "template": f"{binding['template']}@{binding['template_version']}",
        "reference": reference["id"],
        "outcome": outcome,
        "outcome_source": source,
        "expected": expected,
        "passed": outcome == expected,
        "scoring": template["scoring"],
        "estimate": result.value,
        "interval": list(result.interval) if result.interval else None,
        "label": result.label,
        "method_evidence": result.evidence,
        "error": error,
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
        retained, _ = withhold_rows(binding, rows)
        bundle, withheld = build_analyst_bundle(binding, template, retained)
        result = method(bundle)
        results.append(score(binding, template, reference, rows, withheld, result))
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
