"""Build a distribution-safe benchmark index for the standalone explorer."""
from collections import defaultdict
import csv
from hashlib import sha256
from itertools import chain
import json
import math
from pathlib import Path
import re

from catalog_yaml import safe_load
from explorer_disclosure import cleared_result, public_plan
from explorer_messages import load_messages

from benchmark_evidence import checksum, evidence
from benchmark_qualification import load_qualification
from frozen_qualification import load_frozen_qualification
from explorer_execution import projection as execution_projection

PREVIEW_LIMIT = 100
HISTOGRAM_BINS = 8
TRAJECTORY_SERIES = 12
TRAJECTORY_POINTS = 24
PRIVATE_ROLES = {"latent-truth", "hidden-oracle"}
DESIGN_LIMIT = 1000
RUNNERS = {
    "baseline": ("scripts/run_benchmarks.py", "benchmarks/results.json"),
    "characterization": (
        "scripts/run_characterization_benchmarks.py",
        "benchmarks/characterization_results.json",
    ),
}


def number(value):
    try:
        candidate = float(value)
    except ValueError:
        return None
    return candidate if math.isfinite(candidate) else None


def summarize(path, manifest):
    """Compute full-file descriptive statistics with bounded retained rows."""
    preview = []
    groups = defaultdict(lambda: {"rows": 0, "units": set()})
    units = set()
    schedule = set()
    series_counts = {}
    unit_key = manifest.get("unit_key")
    time_key = manifest.get("time_key")
    group_keys = manifest.get("group_keys", [])
    variables = manifest.get("variables", {})
    row_count = missing_units = 0
    with path.open(newline="", encoding="utf-8") as stream:
        reader = csv.reader(stream, strict=True)
        headers = next(reader, [])
        if not headers or not all(header.strip() for header in headers) or len(set(headers)) != len(headers):
            raise ValueError(f"{path}: expected unique, nonempty CSV headers")
        for key in chain(filter(None, (unit_key, time_key)), group_keys, manifest.get("variables", {})):
            if key not in headers:
                raise ValueError(f"{path}: unknown manifest column {key!r}")
        raw_headers = headers
        headers = [key for key in raw_headers if variables.get(key, {}).get("role") not in PRIVATE_ROLES]
        if set(filter(None, (unit_key, time_key, *group_keys))) - set(headers):
            raise ValueError(f"{path}: design keys must be visible")
        columns = {key: {"missing": 0, "numeric": 0, "min": None, "max": None,
                         "mean": None, "m2": 0.0} for key in headers}
        for row_count, values in enumerate(reader, 1):
            if len(values) != len(raw_headers):
                raise ValueError(f"{path}: incorrect column count on CSV line {reader.line_num}")
            row = dict(zip(raw_headers, values))
            if row_count <= PREVIEW_LIMIT:
                preview.append([row[key] for key in headers])
            unit = row.get(unit_key, "").strip()
            if unit_key and not unit:
                missing_units += 1
            if unit and len(units) <= DESIGN_LIMIT:
                units.add(unit)
            if time_key and row[time_key].strip():
                if len(schedule) <= DESIGN_LIMIT:
                    schedule.add(row[time_key])
                series = unit if unit_key else ""
                if series in series_counts or len(series_counts) < TRAJECTORY_SERIES:
                    series_counts[series] = series_counts.get(series, 0) + 1
            if group_keys:
                key = tuple(row[k] for k in group_keys)
                if key in groups or len(groups) <= DESIGN_LIMIT:
                    group = groups[key]
                    group["rows"] += 1
                    if unit and len(group["units"]) <= DESIGN_LIMIT:
                        group["units"].add(unit)
            for key in headers:
                value = row[key]
                summary = columns[key]
                if not value.strip():
                    summary["missing"] += 1
                    continue
                numeric = number(value)
                if numeric is not None:
                    summary["numeric"] += 1
                    if summary["mean"] is None:
                        summary["mean"] = numeric
                    else:
                        delta = numeric - summary["mean"]
                        summary["mean"] += delta / summary["numeric"]
                        summary["m2"] += delta * (numeric - summary["mean"])
                    summary["min"] = numeric if summary["min"] is None else min(summary["min"], numeric)
                    summary["max"] = numeric if summary["max"] is None else max(summary["max"], numeric)
    for key, summary in columns.items():
        summary["quantitative"] = (
            summary["numeric"] > 0 and summary["numeric"] + summary["missing"] == row_count
            and key not in {unit_key, time_key, *group_keys}
            and variables.get(key, {}).get("role", "quantitative") in {"quantitative", "reference-outcome", "prediction"}
        )
        m2 = summary.pop("m2")
        n = summary["numeric"]
        mean = summary["mean"]
        summary["mean"] = mean if summary["quantitative"] and math.isfinite(mean) else None
        summary["variance"] = max(0.0, m2 / (n - 1)) if summary["quantitative"] and n > 1 and math.isfinite(m2) else None
    histogram_columns = {key: columns[key] for key in headers
                         if columns[key]["quantitative"] and columns[key]["numeric"] >= 3}
    trajectory_counts = series_counts if time_key and row_count > PREVIEW_LIMIT else {}
    chart_rows = chart_summaries(path, histogram_columns, headers, unit_key, time_key, trajectory_counts)
    return {
        "chart_rows": chart_rows,
        "columns": columns, "headers": headers, "preview": preview, "row_count": row_count,
        "unit_count": len(units) if unit_key and len(units) <= DESIGN_LIMIT and not missing_units else None,
        "missing_unit_rows": missing_units,
        "schedule": sorted(schedule, key=lambda value: (number(value) is None, number(value) or 0, value))
        if time_key and len(schedule) <= DESIGN_LIMIT else None,
        "groups": [
            [list(key), tally["rows"], len(tally["units"])
             if unit_key and not missing_units and len(tally["units"]) <= DESIGN_LIMIT else None]
            for key, tally in sorted(groups.items())
        ] if len(groups) <= DESIGN_LIMIT else None,
    }


def chart_summaries(path, columns, headers, unit_key, time_key, series_counts):
    """Second streaming pass for exact bins and even file-order samples within series."""
    if not columns and not series_counts:
        return []
    samples = []
    positions = dict.fromkeys(series_counts, 0)
    selected = {key: {i * (count - 1) // max(1, min(TRAJECTORY_POINTS, count) - 1)
                      for i in range(min(TRAJECTORY_POINTS, count))}
                for key, count in series_counts.items()}
    for summary in columns.values():
        summary["bins"] = [0] * (1 if summary["min"] == summary["max"] else HISTOGRAM_BINS)
        summary["beyond_three_sd"] = 0 if summary["variance"] is not None else None
    with path.open(newline="", encoding="utf-8") as stream:
        for row in csv.DictReader(stream, strict=True):
            series = row.get(unit_key, "").strip()
            if series in positions and row[time_key].strip():
                if positions[series] in selected[series]:
                    samples.append([row[key] for key in headers])
                positions[series] += 1
            for key, summary in columns.items():
                value = number(row[key])
                if value is None:
                    continue
                low, high = summary["min"], summary["max"]
                span = high - low
                position = 0 if span == 0 else ((value - low) / span if math.isfinite(span)
                                                else (value / 2 - low / 2) / (high / 2 - low / 2))
                bins = summary["bins"]
                bins[min(len(bins) - 1, int(position * len(bins)))] += 1
                if summary["beyond_three_sd"] is not None:
                    summary["beyond_three_sd"] += abs(value - summary["mean"]) > 3 * math.sqrt(summary["variance"])
    return samples


# Public source access does not authorize distribution of evaluation inputs.
# Catch aliases of the reviewed replacement, including copies outside its directory.
CONTROL_SHA = "3e248186e13a34dacb717715c3ad3960737d948b0ac589d4ab5852989fcf54b0"
AGGREGATE_KEYS = ("benchmark.aggregate-title", "benchmark.aggregate-description", "benchmark.aggregate-family")


def load_datasets(root, *, messages=None):
    document = safe_load((root / "benchmarks/datasets.yaml").read_text(encoding="utf-8"))
    if not isinstance(document, dict) or document.get("version") != 1 or not isinstance(document.get("datasets"), list):
        raise ValueError("benchmarks/datasets.yaml: expected version 1 and a dataset list")
    datasets, refs = {}, {}
    for entry in document["datasets"]:
        if not isinstance(entry, dict):
            raise ValueError("Each benchmark dataset must be a mapping")
        dataset_id = entry.get("id")
        if not isinstance(dataset_id, str) or not re.fullmatch(r"[A-Za-z0-9_-]+", dataset_id) or dataset_id in datasets:
            raise ValueError(f"Invalid or duplicate dataset ID: {dataset_id!r}")
        if entry.get("source_type") not in {"synthetic", "experimental"}:
            raise ValueError(f"{dataset_id}: invalid source_type")
        if entry.get("distribution") not in {"public", "restricted"}:
            raise ValueError(f"{dataset_id}: declare public or restricted distribution")
        path_ref = entry.get("path")
        if path_ref is not None and not isinstance(path_ref, str):
            raise ValueError(f"{dataset_id}: path must be a string")
        if entry["distribution"] == "public":
            for name in ("unit_key", "time_key"):
                if name in entry and not isinstance(entry[name], str):
                    raise ValueError(f"{dataset_id}: {name} must be a column name")
            keys = entry.get("group_keys", [])
            if not isinstance(keys, list) or not all(isinstance(key, str) for key in keys):
                raise ValueError(f"{dataset_id}: group_keys must be a list of column names")
            for name in ("title", "description", "design", "featured_variable"):
                if name in entry and (not isinstance(entry[name], str) or not entry[name].strip()):
                    raise ValueError(f"{dataset_id}: {name} must be nonempty text")
            families = entry.get("families", [])
            if not isinstance(families, list) or not all(isinstance(name, str) and name.strip() for name in families):
                raise ValueError(f"{dataset_id}: families must be a list of names")
            allowed_types = ({"computational-fixture", "synthetic-simulation"} if entry["source_type"] == "synthetic"
                             else {"experimental-dataset"})
            if "dataset_type" in entry and entry["dataset_type"] not in allowed_types:
                raise ValueError(f"{dataset_id}: dataset_type must agree with source_type")
            variables = entry.get("variables", {})
            if not isinstance(variables, dict) or not all(isinstance(value, dict) for value in variables.values()):
                raise ValueError(f"{dataset_id}: variables must map column names to metadata")
        for ref in dict.fromkeys(filter(None, (dataset_id, path_ref))):
            if ref in refs:
                raise ValueError(f"Duplicate dataset reference: {ref}")
            refs[ref] = dataset_id
        dataset = {"id": dataset_id, "source_type": entry["source_type"],
                   "distribution": entry["distribution"], "available": False}
        datasets[dataset_id] = dataset
        if entry["distribution"] != "public":
            continue
        digest = None
        if path_ref:
            path = (root / path_ref).resolve()
            if Path(path_ref).is_absolute() or not path.is_relative_to(root.resolve()) or path.suffix != ".csv":
                raise ValueError(f"{dataset_id}: expected a repository-relative CSV path")
            digest = checksum(path) if path.is_file() else None
            # Apply the effective Explorer distribution before copying free text,
            # sampling rows, computing statistics or authorizing diagnostics.
            if (dataset_id == "fixture-censored-forecast" or digest == CONTROL_SHA
                    or path.relative_to(root.resolve()).parts[:2] in {
                        ("benchmarks", "evaluation"), ("benchmarks", "execution")}):
                dataset["distribution"] = "aggregate-only"
                if digest:
                    if messages is None:
                        messages = load_messages(Path(__file__).resolve().parents[1] / "explorer/messages.yaml")
                    title, description, family = (messages[key] for key in AGGREGATE_KEYS)
                    dataset.update(available=True, sha256=digest, title=title, description=description,
                                   families=[family], dataset_type=entry.get("dataset_type"),
                                   columns={}, unit_count=None)
                continue
        dataset.update({key: entry[key] for key in (
            "path", "source_ref", "access_conditions", "generation_method", "seed", "design",
            "variables", "time_key", "unit_key", "group_keys", "assumptions",
            "limitations", "qualification_status", "title", "description", "families", "dataset_type",
            "featured_variable", "intended_use",
        ) if key in entry})
        dataset["variables"] = {
            key: {field: value[field] for field in ("description", "unit", "role") if field in value}
            for key, value in variables.items() if value.get("role") not in PRIVATE_ROLES
        }
        if dataset.get("featured_variable") in set(variables) - set(dataset["variables"]):
            raise ValueError(f"{dataset_id}: featured_variable must be visible")
        if digest:
            dataset.update(available=True, sha256=digest, **summarize(path, entry))
            if "featured_variable" in dataset and dataset["featured_variable"] not in dataset["columns"]:
                raise ValueError(f"{dataset_id}: featured_variable must identify a CSV column")
    return datasets, refs


def read_results(root, runner, evaluations):
    script, filename = RUNNERS[runner]
    path = root / filename
    sidecar = path.with_suffix(".evidence.json")
    if not path.is_file():
        return {}
    records = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(records, list):
        raise ValueError(f"{filename}: expected a list of results")
    saved = json.loads(sidecar.read_text(encoding="utf-8")) if sidecar.is_file() else {}
    if not isinstance(saved, dict) or not isinstance(saved.get("inputs", {}), dict):
        raise ValueError(f"{sidecar}: invalid evidence record")
    current = evidence(root, script, path, evaluations)
    verified_batch = all(saved.get(k) == current[k] for k in (
        "version", "runner", "runner_sha256", "evidence_writer_sha256", "results_sha256",
    ))
    output = {}
    plans = {plan["instance_id"]: plan for plan in evaluations}
    instances = None
    for record in records:
        if not isinstance(record, dict) or not isinstance(record.get("instance_id"), str):
            raise ValueError(f"{filename}: each result needs an instance ID")
        key = record["instance_id"]
        if key in output or type(record.get("passed")) is not bool or "actual" not in record or "expected" not in record:
            raise ValueError(f"{filename}: invalid or duplicate result for {key}")
        recorded = saved.get("inputs", {}).get(key)
        inputs = current["inputs"].get(key)
        verified = verified_batch and inputs is not None and inputs == recorded
        if (not verified and verified_batch and inputs and isinstance(recorded, dict) and
                {**recorded, "instance_sha256": inputs["instance_sha256"]} == inputs):
            # Existing sidecars hash the whole instance. Accept an exact match
            # under its former review status while retaining every other digest.
            if instances is None:
                catalog = safe_load((root / "catalog/instances.yaml").read_text(encoding="utf-8"))
                instances = {row["id"]: row for row in catalog["instances"]}
            instance = instances[key]
            verified = any(
                sha256(json.dumps({**instance, "review_status": status},
                                  sort_keys=True, allow_nan=False).encode()).hexdigest()
                == recorded.get("instance_sha256")
                for status in ("pending", "reviewed", "deferred", "approved", "rejected")
            )
        cleared = verified and cleared_result(record, plans.get(key))
        output[key] = {
            "status": ("verified-pass" if record["passed"] else "verified-fail")
            if verified else "unverified",
            "observed": record["actual"] if cleared else None,
            "recorded_reference": record["expected"] if cleared else None,
            "baseline_rmse": record.get("baseline_rmse") if cleared else None,
            "provenance": {k: saved[k] for k in (
                "runner", "runner_sha256", "results_sha256", "python", "numpy",
            ) if k in saved} if verified else None,
        }
    return output


REDACTED_QUESTION_KEY = "validation.instance-withheld"


def build_benchmark_index(root, questions, *, messages=None):
    datasets, refs = load_datasets(root, messages=messages)
    qualification = load_qualification(root, datasets, questions)
    entries = []
    runner_inputs = defaultdict(list)
    for question in questions:
        for instance in question["instances"]:
            evaluation = instance["evaluation"]
            if evaluation is None:
                continue
            dataset_ref = evaluation.get("dataset_ref")
            dataset_id = refs.get(dataset_ref)
            dataset = datasets.get(dataset_id)
            approved = dataset is not None and dataset.get("distribution") == "public"
            redacted = bool(dataset_ref) and not approved
            evaluation_view = public_plan(evaluation)
            evaluation_view.pop("dataset_ref", None)
            if redacted:
                if messages is None:
                    messages = load_messages(Path(__file__).resolve().parents[1] / "explorer" / "messages.yaml")
                evaluation_view = {"id": evaluation["id"], "execution_status": evaluation["execution_status"]}
                withheld = messages.get(REDACTED_QUESTION_KEY)
                if not isinstance(withheld, str):
                    raise ValueError(f"Expected plain explorer message {REDACTED_QUESTION_KEY!r}")
                # The companion SQ view uses these same records.
                instance["evaluation"] = evaluation_view
                instance["bindings"] = {}
                instance["binding_notes"] = None
                instance["question"] = withheld
            runner = evaluation.get("runner")
            if approved and dataset["available"] and runner in RUNNERS and dataset_ref == dataset["path"]:
                runner_inputs[runner].append(evaluation)
            entries.append({
                "question_id": question["id"], "instance_id": instance["id"], "dataset_id": dataset_id,
                "objective_id": question["objective_id"], "domain_ids": question["domain_ids"],
                "question": instance.get("question"), "canonical_question": question.get("question"),
                "bindings": None if redacted else instance.get("bindings"),
                "review_status": instance.get("review_status"), "evaluation": evaluation_view,
                "result": None,
            })
    results = {key: read_results(root, key, rows) for key, rows in runner_inputs.items()}
    for entry in entries:
        evaluation = entry["evaluation"]
        if evaluation["execution_status"] == "executed-synthetic":
            entry["result"] = results.get(evaluation.get("runner"), {}).get(entry["instance_id"])
    return {
        "version": 2, "datasets": datasets, "evaluations": entries,
        "qualification": qualification,
        "frozen_qualification": load_frozen_qualification(root, questions),
        "execution_pilot": execution_projection(root, questions, datasets, qualification),
        "coverage": coverage_index(questions, datasets, entries),
        "counts": {
            "Datasets": len(datasets),
            "Browsable datasets": sum(row["available"] for row in datasets.values()),
            "Linked SQIs with datasets": len({row["instance_id"] for row in entries if row["dataset_id"]}),
            "Planned evaluations": sum(row["evaluation"]["execution_status"] == "planned" for row in entries),
            "Synthetic executions listed": sum(row["evaluation"]["execution_status"] == "executed-synthetic" for row in entries),
            "Recorded synthetic passes": sum((row["result"] or {}).get("status") == "verified-pass" for row in entries),
        },
    }


def coverage_index(questions, datasets, entries):
    """Distinct catalog members and available dataset links by objective and domain."""
    available = [row for row in entries if datasets.get(row["dataset_id"], {}).get("available")]
    covered_sqs = {row["question_id"] for row in available}
    covered_sqis = {row["instance_id"] for row in available}
    cells = {}
    for question in questions:
        objective = cells.setdefault(question["objective_id"], {})
        for domain in sorted(set(question["domain_ids"])):
            cell = objective.setdefault(domain, {kind: [set(), set()] for kind in ("sq", "sqi")})
            cell["sq"][1].add(question["id"])
            if question["id"] in covered_sqs:
                cell["sq"][0].add(question["id"])
            ids = {instance["id"] for instance in question["instances"]}
            cell["sqi"][1].update(ids)
            cell["sqi"][0].update(ids & covered_sqis)
    return {
        "sq": [len(covered_sqs), len({question["id"] for question in questions})],
        "sqi": [len(covered_sqis), len({instance["id"] for question in questions for instance in question["instances"]})],
        "cells": {objective: {domain: {kind: list(map(len, sets)) for kind, sets in cell.items()}
                              for domain, cell in domains.items()} for objective, domains in cells.items()},
    }
