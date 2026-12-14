"""Read versioned qualification records and project public diagnostic evidence."""
import argparse
import csv
from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path

from jsonschema import Draft202012Validator, FormatChecker

from benchmark_evidence import checksum
from catalog_yaml import safe_load
from qualification_diagnostics import diagnose

ROOT = Path(__file__).resolve().parents[1]
RECORDS = "benchmarks/qualifications.yaml"
SCHEMA = "schemas/qualification.schema.json"
ENTITIES = "benchmarks/synthetic/interface-v0/analyst/entities.yaml"
FEED_ID = "stub-FEED"
FROZEN_SUMMARY = "benchmarks/synthetic/assembly/qualification-summary.json"
FROZEN_SUMMARY_SHA = "39799bf56588b9f069aaac94bc791fb8a09cf394fbe3fd5d134d5a2e365a5862"
QUALIFICATION_FILES = {FROZEN_SUMMARY, RECORDS, SCHEMA, ENTITIES, "scripts/benchmark_qualification.py",
                       "scripts/qualification_diagnostics.py"}


def read_yaml(path):
    return safe_load(path.read_text(encoding="utf-8"))


def scientific_hash(record):
    """Hash scientific content independently from catalog admission status."""
    payload = {key: value for key, value in record.items() if key not in {"review_status", "evaluation"}}
    return sha256(json.dumps(payload, sort_keys=True, allow_nan=False).encode()).hexdigest()



def load_frozen_qualification(root, questions):
    """Read only the reviewed aggregate. Keep historic checkouts optional."""
    path = root / FROZEN_SUMMARY
    if not path.is_file():
        return None
    with path.open("rb") as stream:
        raw = stream.read(32 * 1024 + 1)
    if sha256(raw).hexdigest() != FROZEN_SUMMARY_SHA:
        raise ValueError("Unrecognized frozen qualification projection")
    summary = json.loads(raw)
    instances = {instance["id"]: instance for sq in questions for instance in sq["instances"]}
    contexts = []
    for row in summary["contexts"]:
        instance = instances.get(row["sqi"], {})
        evaluation = instance.get("evaluation") or {}
        current = (scientific_hash(instance) == row["sqi_sha256"]
                   and scientific_hash(evaluation) == row["evaluation_sha256"])
        contexts.append({**row, "evidence_status": "current"} if current else {
            "sqi": row["sqi"], "evaluation": row["evaluation"], "context": row["context"],
            "evidence_status": "stale",
        })
    return {**summary, "contexts": contexts}

def feed_observations(document):
    """Explicit adapter for the provisional #212 analyst stub."""
    entities = document["entities"]
    rows = []
    for observation in entities["observations"]:
        if observation["view"] != "analyst":
            continue
        sample = observation["sample"]
        run = entities["samples"][sample]["parents"]["run"]
        parents = entities["runs"][run]["parents"]
        rows.append({
            "run": run, "sample": sample, "campaign": parents["campaign"], "arm": parents["arm"],
            "sampled_at": observation["sampled_at"], "available_at": observation["available_at"],
            "variable": observation["variable"], observation["variable"]: observation["value"],
        })
    return rows


def csv_rows(path):
    with path.open(newline="", encoding="utf-8") as stream:
        return [{key: value.strip() for key, value in row.items()}
                for row in csv.DictReader(stream, strict=True)]


def load_qualification(root, datasets, questions):
    """Publish only checked-in public assessments and aggregate observations."""
    source = root / RECORDS
    if not source.is_file():
        return None
    document = read_yaml(source)
    schema = json.loads((root / SCHEMA).read_text(encoding="utf-8"))
    error = next(Draft202012Validator(schema, format_checker=FormatChecker()).iter_errors(document), None)
    if error:
        raise ValueError(f"{RECORDS} {error.json_path}: invalid record ({error.validator})")

    public_refs = {ref for dataset in datasets.values() if dataset["distribution"] == "public"
                   for ref in (dataset["id"], dataset.get("path")) if ref}
    instances = {instance["id"]: (sq, instance) for sq in questions for instance in sq["instances"]}
    records = defaultdict(list)
    rows_by_dataset = {}
    seen = set()
    stub = None
    pin = document["catalog_pin"]
    for record in document["records"]:
        key = (record["id"], record["revision"])
        if key in seen:
            raise ValueError(f"Duplicate qualification revision: {key}")
        seen.add(key)
        dataset_ref = record["dataset"]
        dataset_id = dataset_ref["id"]
        dataset = datasets.get(dataset_id, {})
        if record["distribution"] != "public" or (dataset_id != FEED_ID and dataset.get("distribution") != "public"):
            continue
        instance_id = record["sqi"]["id"]
        if instance_id not in instances:
            raise ValueError(f"{record['id']}: missing SQI {instance_id}")
        sq, instance = instances[instance_id]
        evaluation = instance.get("evaluation") or {}
        if evaluation.get("dataset_ref") and evaluation["dataset_ref"] not in public_refs:
            continue
        if dataset_id == FEED_ID:
            if stub is None and (root / ENTITIES).is_file():
                stub = read_yaml(root / ENTITIES)
                if any(stub["catalog_pin"][key] != value for key, value in pin.items()):
                    raise ValueError(f"{RECORDS}: catalog pin differs from the interface stub")
                rows_by_dataset[FEED_ID] = feed_observations(stub)
            digest = checksum(root / ENTITIES) if stub is not None else None
            dataset_type = "synthetic"
        else:
            digest = dataset.get("sha256")
            dataset_type = dataset["source_type"]

        current = (digest == dataset_ref["sha256"] and dataset_type == dataset_ref["source_type"]
                   and scientific_hash(instance) == record["sqi"]["sha256"]
                   and evaluation.get("id") == record["evaluation"]["id"]
                   and scientific_hash(evaluation) == record["evaluation"]["sha256"])
        # Keep historical version identity visible, withhold the historical
        # decision and evidence when shown alongside changed inputs.
        view = {name: record[name] for name in ("id", "revision", "dataset", "sqi", "evaluation", "scope")}
        view["evidence_status"] = "current" if current else "stale"
        if current:
            if dataset_id not in rows_by_dataset:
                rows_by_dataset[dataset_id] = csv_rows(root / dataset["path"])
            policy = record["diagnostic_policy"]
            rows = rows_by_dataset[dataset_id]
            if dataset_id == FEED_ID:
                # Long observations are separate rows. Timing is checked on
                # the features used, and balance on the endpoint rows.
                variable = "phosphate" if record["scope"] == "synthetic-forecast" else "titer"
                rows = [row for row in rows if row["variable"] == variable]
            view.update({name: record[name] for name in (
                "estimand", "expected_result", "assessment", "rationale", "limitations", "criteria", "evidence_sources",
            )})
            view["human_review"] = {name: record["human_review"][name] for name in ("status", "decision", "date")}
            view["diagnostics"] = diagnose(rows, policy)
            view["diagnostic_constraints"] = {name: policy[name] for name in (
                "required_times", "min_arms", "min_units_per_arm", "forecast_origin", "ranges",
            ) if name in policy}
        records[instance_id].append(view)

    totals = defaultdict(lambda: {"sq": set(), "sqi": set()})
    for instance_id, views in sorted(records.items()):
        sq, _ = instances[instance_id]
        for view in views:
            if view["evidence_status"] != "current":
                continue
            objective = sq["objective_id"]
            strata = {(None, None), (objective, None)}
            for domain in sq["domain_ids"]:
                strata.update(((None, domain), (objective, domain)))
            for objective_id, domain_id in strata:
                for scope in (None, view["scope"]):
                    counts = totals[objective_id, domain_id, scope]
                    counts["sq"].add(sq["id"])
                    counts["sqi"].add(instance_id)
    coverage = [
        {"objective": objective, "domain": domain, "scope": scope,
         **{key: len(ids) for key, ids in totals[objective, domain, scope].items()}}
        for objective, domain, scope in sorted(totals, key=lambda key: tuple(value or "" for value in key))
    ]
    return {"schema_version": document["schema_version"], "catalog_pin": pin,
            "by_instance": dict(records), "coverage": coverage}


def main():
    from generate_benchmark_index import load_datasets
    from generate_catalog_explorer import build_index

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--summary", action="store_true", help="Emit only pin and coverage counts")
    args = parser.parse_args()
    datasets, _ = load_datasets(ROOT)
    result = load_qualification(ROOT, datasets, build_index()["questions"])
    if args.summary:
        result = {key: result[key] for key in ("schema_version", "catalog_pin", "coverage")}
    print(json.dumps(result, indent=2, sort_keys=True, allow_nan=False))


if __name__ == "__main__":
    main()
