#!/usr/bin/env python3
"""Validate the #201 design fixture and build a bounded browse projection."""
from __future__ import annotations

import hashlib
import json
import math
import re

try:
    from .validate_corpus_interfaces import ROOT, build_registry, load_yaml, validator_for
except ImportError:  # Direct script invocation
    from validate_corpus_interfaces import ROOT, build_registry, load_yaml, validator_for

EXAMPLE = ROOT / "benchmarks/synthetic/entity-design-v1"
LOCAL_ID = re.compile(r"[A-Za-z][A-Za-z0-9._-]{0,63}")
RESTRICTED = re.compile(r"(?i)oracle[/\\]|\b(?:ref|bind)-[a-z0-9]")
BROWSE_TABLES = ("studies", "cohorts", "arms", "runs", "samples", "aliquots", "assays", "matrices")
BROWSE_LIMIT = 25
BROWSE_BYTES = 32768
MATRIX_ASSAY_LINKS = 4


def number(value):
    return type(value) in (int, float) and math.isfinite(value)


def column_ok(value, kind, tables, enums):
    if kind.endswith("?"):
        return value is None or column_ok(value, kind[:-1], tables, enums)
    if kind.endswith("[]"):
        return (
            isinstance(value, list) and bool(value)
            and all(column_ok(item, kind[:-2], tables, enums) for item in value)
            and len(set(value)) == len(value)
        )
    if kind in tables:
        return isinstance(value, str) and value in tables[kind]
    if kind in enums:
        return value in enums[kind]
    if kind == "id":
        return isinstance(value, str) and LOCAL_ID.fullmatch(value) is not None
    if kind == "text":
        return isinstance(value, str) and bool(value)
    if kind == "integer":
        return type(value) is int and value >= 0
    if kind == "positive":
        return number(value) and value > 0
    if kind == "hour":
        return number(value) and value >= 0
    if kind == "number":
        return number(value)
    if kind == "scalar":
        return number(value) or isinstance(value, str)
    if kind == "inoculation":
        return value == "inoculation"
    return kind == "cells" and isinstance(value, list)


def assay_sample(tables, assay_id):
    aliquot = tables["assays"][assay_id]["aliquot"]
    return tables["aliquots"][aliquot]["sample"]


def available_assays(doc, run, origin):
    tables = doc["tables"]
    for assay_id, assay in tables["assays"].items():
        sample = tables["samples"][assay_sample(tables, assay_id)]
        if sample["run"] == run and max(sample["sampled_at"], assay["available_at"]) <= origin:
            yield assay_id


def validate_cell(cell, feature):
    if not isinstance(cell, dict) or set(cell) != {"value", "state", "limit"}:
        return False
    state, value, limit = cell["state"], cell["value"], cell["limit"]
    if state == "observed":
        return limit is None and column_ok(value, feature["datatype"], {}, {})
    if state in ("below_limit", "above_limit"):
        return value is None and number(limit) and feature["datatype"] != "text"
    return state in ("unknown", "not_measured", "not_applicable", "failed_qc") and value is None and limit is None


def validate_entities(doc, dictionary):
    schema = validator_for("multimodal-entities.schema.json", build_registry())
    errors = [error.message for error in schema.iter_errors(doc)]
    if RESTRICTED.search(json.dumps(doc)):
        errors.append("analyst artifact names a restricted path or identifier")
    if errors:
        return errors
    tables = doc["tables"]
    definitions = dictionary["tables"]
    if set(tables) != set(definitions) or doc["schema_version"] != dictionary["schema_version"]:
        return ["entity tables or version disagree with the data dictionary"]
    for name, definition in definitions.items():
        columns = definition["columns"]
        unique = definition.get("unique", [])
        seen = set()
        for row_id, row in tables[name].items():
            label = f"{name}/{row_id}"
            if set(row) != set(columns):
                errors.append(f"{label}: record columns or cardinality differ")
                continue
            for col, kind in columns.items():
                if not column_ok(row[col], kind, tables, dictionary["types"]):
                    errors.append(f"{label}: invalid {col} ({kind})")
            if unique and all(isinstance(row[col], str) for col in unique):
                key = tuple(row[col] for col in unique)
                if key in seen:
                    errors.append(f"{label}: duplicate observation grain {key}")
                seen.add(key)
    if errors:
        return errors

    ancestors = {}
    for key, row in tables["lineages"].items():
        parent_id = row["parent"]
        if parent_id is not None:
            parent = tables["lineages"][parent_id]
            if parent["host"] != row["host"] or parent["passage"] >= row["passage"]:
                errors.append(f"lineages/{key}: host or passage order inconsistent")
    if errors:  # Strict passage order also rules out cycles.
        return errors
    for key in tables["lineages"]:
        chain = set()
        parent_id = key
        while parent_id is not None:
            chain.add(parent_id)
            parent_id = tables["lineages"][parent_id]["parent"]
        ancestors[key] = chain
    for key, clone in tables["clones"].items():
        if tables["lineages"][clone["lineage"]]["host"] != clone["host"]:
            errors.append(f"clones/{key}: host differs from lineage")
    for key, run in tables["runs"].items():
        if tables["clones"][run["clone"]]["lineage"] not in ancestors[run["lineage"]]:
            errors.append(f"runs/{key}: passage outside clone lineage")
    for key, event in tables["events"].items():
        if event["phase"] == "executed" and event["available_at"] < event["at"]:
            errors.append(f"events/{key}: execution reported before occurrence")
    for key, sample in tables["samples"].items():
        if sample["event"] is not None:
            event = tables["events"][sample["event"]]
            if (event["run"], event["at"], event["phase"]) != (sample["run"], sample["sampled_at"], "executed"):
                errors.append(f"samples/{key}: linked event is not the matching execution")
    for key, assay in tables["assays"].items():
        if assay["available_at"] < tables["samples"][assay_sample(tables, key)]["sampled_at"]:
            errors.append(f"assays/{key}: result available before sampling")

    seen = set()

    def check_value(label, assay_id, feature_id, cell):
        assay, feature = tables["assays"][assay_id], tables["features"][feature_id]
        if (assay_id, feature_id) in seen:
            errors.append(f"{label}: duplicate assay/feature across observations")
        seen.add((assay_id, feature_id))
        if assay["modality"] != feature["modality"] or not validate_cell(cell, feature):
            errors.append(f"{label}: invalid modality or measurement value/state")
        if isinstance(cell, dict) and feature["unit"] == "fraction" and cell.get("state") == "observed":
            if not number(cell.get("value")) or not 0 <= cell["value"] <= 1:
                errors.append(f"{label}: fraction outside [0, 1]")

    for key, row in tables["measurements"].items():
        cell = {name: row[name] for name in ("value", "state", "limit")}
        check_value(key, row["assay"], row["feature"], cell)
    for key, matrix in tables["matrices"].items():
        assays, features, cells = matrix["assay_ids"], matrix["feature_ids"], matrix["cells"]
        if len(cells) != len(assays) or any(not isinstance(row, list) or len(row) != len(features) for row in cells):
            errors.append(f"matrices/{key}: shape does not match axes")
            continue
        for assay, cells_row in zip(assays, cells):
            if tables["assays"][assay]["modality"] != matrix["modality"]:
                errors.append(f"matrices/{key}: assay modality differs from block")
            for feature, cell in zip(features, cells_row):
                check_value(key, assay, feature, cell)
    for key, harvest in tables["harvests"].items():
        sample = tables["samples"][harvest["sample"]]
        if tables["events"].get(sample["event"], {}).get("kind") != "harvest":
            errors.append(f"harvests/{key}: expected a harvest event")
    for key, outcome in tables["outcomes"].items():
        obs = tables["measurements"][outcome["measurement"]]
        sample = tables["harvests"][outcome["harvest"]]["sample"]
        if assay_sample(tables, obs["assay"]) != sample or tables["features"][obs["feature"]]["modality"] != "product":
            errors.append(f"outcomes/{key}: measurement is not from the linked product sample")
    return errors


def validate_register(register, doc, dictionary):
    schema = validator_for("derivation-register.schema.json", build_registry())
    errors = [error.message for error in schema.iter_errors(register)]
    if errors:
        return errors
    if any(register.get(key) != doc[key] for key in ("corpus_id", "catalog_pin", "schema_version")):
        errors.append("register must match the entity design corpus, version and pin")
    identifiers = {f"feature.{name}" for name in doc["tables"]["features"]}
    identifiers.update(
        f"{table}.{column}"
        for table, definition in dictionary["tables"].items()
        for column in definition["columns"]
    )
    seen = set()
    target_closures = {}
    for pathway in register["pathways"]:
        label = pathway["id"]
        if label in seen:
            errors.append(f"{label}: duplicate pathway")
        seen.add(label)
        target = pathway["target"]
        closure = pathway["closure"]
        semantic = set(closure["semantic_closure"])
        reporting = set(closure["reporting_field_closure"])
        route = pathway["route"]
        if len(set(route)) != len(route) or target in route:
            errors.append(f"{label}: repeated or self-referential route input")
        unresolved = semantic | reporting | set(route) | {target}
        if unresolved - identifiers:
            errors.append(f"{label}: unknown corpus identifier {sorted(unresolved - identifiers)}")
        if semantic != target_closures.setdefault(target, semantic):
            errors.append(f"{label}: paths to the same target disagree on semantic closure")
        if target not in semantic or not reporting <= semantic:
            errors.append(f"{label}: invalid target or reporting closure")
        if any(len(set(values)) != len(values) for values in closure.values()):
            errors.append(f"{label}: repeated closure identifier")
        kind = pathway["kind"]
        if kind in ("equivalent_representation", "independent_measurement") and not set(route) <= semantic:
            errors.append(f"{label}: same-information route omitted from semantic closure")
        if kind == "derived_reconstruction" and not set(route) & semantic:
            errors.append(f"{label}: no reconstruction input is cut by semantic closure")
        rationale = pathway["rationale"]
        if rationale["basis"] == "literature_supported" and not rationale.get("citation"):
            errors.append(f"{label}: literature rationale needs a citation")
        sufficiency = pathway.get("sufficiency")
        if sufficiency and sufficiency["state"] != "assumed_untested" and not sufficiency.get("tested_by"):
            errors.append(f"{label}: tested sufficiency needs an EVAL reference")
    return errors


def browse_projection(doc):
    """Build from a validated, publicly cleared analyst source only."""
    tables = doc["tables"]
    rows = {}
    fields = {
        "cohorts": ("study",), "arms": ("cohort",), "runs": ("arm",),
        "samples": ("run",), "aliquots": ("sample",), "assays": ("aliquot", "modality"),
    }
    for table in BROWSE_TABLES:
        rows[table] = []
        for key, row in sorted(tables[table].items())[:BROWSE_LIMIT]:
            item = {"id": key, **{field: row[field] for field in fields.get(table, ())}}
            if table == "matrices":
                item.update(modality=row["modality"], assay_count=len(row["assay_ids"]),
                            feature_count=len(row["feature_ids"]),
                            assay_ids=row["assay_ids"][:MATRIX_ASSAY_LINKS])
            rows[table].append(item)
    result = {
        "projection_version": "0.1.0",
        "status": doc["status"],
        "catalog_pin": doc["catalog_pin"],
        "page_size": BROWSE_LIMIT,
        "counts": {table: len(tables[table]) for table in BROWSE_TABLES},
        "rows": rows,
    }
    while len(json.dumps(result).encode()) > BROWSE_BYTES:
        result["page_size"] -= 1
        for page in rows.values():
            del page[result["page_size"]:]
    return result


def validate_artifacts(example=EXAMPLE):
    doc = load_yaml(example / "analyst/entities.yaml")
    dictionary = load_yaml(example / "dictionary.yaml")
    errors = validate_entities(doc, dictionary)
    if errors:
        return errors
    register = load_yaml(example / "derivation-register.yaml")
    errors.extend(validate_register(register, doc, dictionary))
    budget = load_yaml(example / "budget.yaml")
    if budget["caps"]["max_public_projection_bytes"] != BROWSE_BYTES:
        errors.append("browse byte budget differs from the implementation")
    if budget["caps"]["max_public_records_per_table"] != BROWSE_LIMIT:
        errors.append("browse page budget differs from the implementation")
    manifest = load_yaml(example / "design-manifest.yaml")
    if any(manifest[key] != doc[key] for key in ("corpus_id", "catalog_pin", "schema_version", "configuration")):
        errors.append("design manifest version, pin, corpus or config mismatch")
    paths = {
        "entities": "analyst/entities.yaml", "dictionary": "dictionary.yaml",
        "derivation_register": "derivation-register.yaml", "budget": "budget.yaml",
    }
    for role, relpath in paths.items():
        artifact = manifest["artifacts"].get(role, {})
        if artifact.get("path") != relpath or artifact.get("sha256") != hashlib.sha256((example / relpath).read_bytes()).hexdigest():
            errors.append(f"design manifest artifact mismatch: {role}")
    return errors


if __name__ == "__main__":
    errors = validate_artifacts()
    if errors:
        raise SystemExit("\n".join(errors))
    print("Multimodal entity design validated (provisional, example only).")
