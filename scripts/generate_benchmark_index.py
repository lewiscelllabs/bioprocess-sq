"""Build a distribution-safe benchmark index for the standalone explorer."""
from collections import defaultdict
import csv
from itertools import chain
import json
import math
from pathlib import Path
import re

import yaml

from benchmark_evidence import checksum, evidence

PREVIEW_LIMIT = 100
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
    """Read all rows once, retaining only bounded samples and design tallies."""
    preview = []
    columns = {}
    groups = defaultdict(lambda: {"rows": 0, "units": set()})
    units = set()
    schedule = set()
    unit_key = manifest.get("unit_key")
    time_key = manifest.get("time_key")
    group_keys = manifest.get("group_keys", [])
    row_count = missing_units = 0
    with path.open(newline="", encoding="utf-8") as stream:
        reader = csv.reader(stream, strict=True)
        headers = next(reader, [])
        if not headers or not all(header.strip() for header in headers) or len(set(headers)) != len(headers):
            raise ValueError(f"{path}: expected unique, nonempty CSV headers")
        for key in chain(filter(None, (unit_key, time_key)), group_keys, manifest.get("variables", {})):
            if key not in headers:
                raise ValueError(f"{path}: unknown manifest column {key!r}")
        columns = {key: {"missing": 0, "numeric": 0, "min": None, "max": None} for key in headers}
        for row_count, values in enumerate(reader, 1):
            if len(values) != len(headers):
                raise ValueError(f"{path}: incorrect column count on CSV line {reader.line_num}")
            row = dict(zip(headers, values))
            if row_count <= PREVIEW_LIMIT:
                preview.append(values)
            unit = row.get(unit_key, "").strip()
            if unit_key and not unit:
                missing_units += 1
            if unit and len(units) <= DESIGN_LIMIT:
                units.add(unit)
            if time_key and row[time_key].strip() and len(schedule) <= DESIGN_LIMIT:
                schedule.add(row[time_key])
            if group_keys:
                key = tuple(row[k] for k in group_keys)
                if key in groups or len(groups) <= DESIGN_LIMIT:
                    group = groups[key]
                    group["rows"] += 1
                    if unit and len(group["units"]) <= DESIGN_LIMIT:
                        group["units"].add(unit)
            for key, value in row.items():
                summary = columns[key]
                if not value.strip():
                    summary["missing"] += 1
                    continue
                numeric = number(value)
                if numeric is not None:
                    summary["numeric"] += 1
                    summary["min"] = numeric if summary["min"] is None else min(summary["min"], numeric)
                    summary["max"] = numeric if summary["max"] is None else max(summary["max"], numeric)
    for key, summary in columns.items():
        summary["quantitative"] = (
            summary["numeric"] > 0 and summary["numeric"] + summary["missing"] == row_count
            and key not in {unit_key, time_key, *group_keys}
            and manifest.get("variables", {}).get(key, {}).get("role", "quantitative") == "quantitative"
        )
    return {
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


def load_datasets(root):
    document = yaml.safe_load((root / "benchmarks/datasets.yaml").read_text(encoding="utf-8"))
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
        dataset.update({key: entry[key] for key in (
            "path", "source_ref", "access_conditions", "generation_method", "seed", "design",
            "variables", "time_key", "unit_key", "group_keys", "assumptions", "reference_truth",
            "limitations", "qualification_status",
        ) if key in entry})
        if path_ref:
            path = (root / path_ref).resolve()
            if Path(path_ref).is_absolute() or not path.is_relative_to(root.resolve()) or path.suffix != ".csv":
                raise ValueError(f"{dataset_id}: expected a repository-relative CSV path")
            if path.is_file():
                dataset.update(available=True, sha256=checksum(path), **summarize(path, entry))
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
    for record in records:
        if not isinstance(record, dict) or not isinstance(record.get("instance_id"), str):
            raise ValueError(f"{filename}: each result needs an instance ID")
        key = record["instance_id"]
        if key in output or type(record.get("passed")) is not bool or "actual" not in record or "expected" not in record:
            raise ValueError(f"{filename}: invalid or duplicate result for {key}")
        verified = verified_batch and key in current["inputs"] and (
            current["inputs"][key] == saved.get("inputs", {}).get(key)
        )
        output[key] = {
            "status": ("Synthetic test passed" if record["passed"] else "Synthetic test failed")
            if verified else "Stale or unverified result",
            "observed": record["actual"] if verified else None,
            "recorded_reference": record["expected"] if verified else None,
            "baseline_rmse": record.get("baseline_rmse") if verified else None,
            "provenance": {k: saved[k] for k in (
                "runner", "runner_sha256", "results_sha256", "python", "numpy",
            ) if k in saved} if verified else None,
        }
    return output


def build_benchmark_index(root, questions):
    datasets, refs = load_datasets(root)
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
            evaluation_view = dict(evaluation)
            evaluation_view.pop("dataset_ref", None)
            if redacted:
                evaluation_view = {"id": evaluation["id"], "execution_status": evaluation["execution_status"]}
                # The companion SQ view uses these same records.
                instance["evaluation"] = evaluation_view
                instance["bindings"] = {}
                instance["binding_notes"] = None
                instance["question"] = "Instance details withheld in this build."
            runner = evaluation.get("runner")
            if dataset and dataset["available"] and runner in RUNNERS and evaluation.get("dataset_ref") == dataset["path"]:
                runner_inputs[runner].append(evaluation)
            entries.append({
                "question_id": question["id"], "instance_id": instance["id"], "dataset_id": dataset_id,
                "objective_id": question["objective_id"], "domain_ids": question["domain_ids"],
                "question": instance.get("question"),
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
        "version": 1, "datasets": datasets, "evaluations": entries,
        "counts": {
            "Datasets": len(datasets),
            "Browsable datasets": sum(row["available"] for row in datasets.values()),
            "Linked SQIs with datasets": len({row["instance_id"] for row in entries if row["dataset_id"]}),
            "Planned evaluations": sum(row["evaluation"]["execution_status"] == "planned" for row in entries),
            "Synthetic executions listed": sum(row["evaluation"]["execution_status"] == "executed-synthetic" for row in entries),
            "Recorded synthetic passes": sum((row["result"] or {}).get("status") == "Synthetic test passed" for row in entries),
        },
    }
