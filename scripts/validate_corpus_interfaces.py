#!/usr/bin/env python3
"""Validate the provisional shared corpus interface contracts (#55 stubs).

Checks schema conformance plus the cross-cutting invariants the stubs exist to
protect: the catalog pin agrees across contracts and with the catalog itself,
cross-references resolve, analyst records never reach oracle artifacts, and the
register's two closure relations stay distinct.

These contracts are provisional. #200-#203 and #49 revise them before the #55
design gate; this validator exists so that revision breaks loudly.

Usage:
    python scripts/validate_corpus_interfaces.py
    python scripts/validate_corpus_interfaces.py --root benchmarks/synthetic/interface-v0
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

import yaml
from jsonschema import Draft202012Validator
from referencing import Registry, Resource

ROOT = Path(__file__).resolve().parents[1]
SCHEMA_DIR = ROOT / "schemas/corpus"
DEFAULT_ROOT = ROOT / "benchmarks/synthetic/interface-v0"

CONTRACTS = {
    "analyst/entities.yaml": "entities.schema.json",
    "analyst/derivation-register.yaml": "derivation-register.schema.json",
    "evaluation-templates.yaml": "evaluation-template.schema.json",
    "oracle/reference-manifest.yaml": "reference-manifest.schema.json",
    "corpus-manifest.yaml": "corpus-manifest.schema.json",
}


def load_yaml(path: Path):
    return yaml.safe_load(path.read_text())


def build_registry() -> Registry:
    resources = []
    for schema_path in sorted(SCHEMA_DIR.glob("*.schema.json")):
        schema = json.loads(schema_path.read_text())
        resources.append((schema_path.name, Resource.from_contents(schema)))
    return Registry().with_resources(resources)


def validator_for(name: str, registry: Registry) -> Draft202012Validator:
    schema = json.loads((SCHEMA_DIR / name).read_text())
    return Draft202012Validator(schema, registry=registry)


def check_schemas(root: Path, registry: Registry, errors: list[str]) -> dict:
    docs = {}
    for rel, schema_name in CONTRACTS.items():
        path = root / rel
        if not path.exists():
            errors.append(f"{rel}: missing")
            continue
        doc = load_yaml(path)
        docs[rel] = doc
        validator = validator_for(schema_name, registry)
        for err in sorted(validator.iter_errors(doc), key=lambda e: list(e.path)):
            loc = "/".join(str(p) for p in err.path) or "<root>"
            errors.append(f"{rel}: {loc}: {err.message}")
    return docs


def check_pin_agreement(docs: dict, errors: list[str]) -> None:
    pins = {rel: doc.get("catalog_pin") for rel, doc in docs.items() if "catalog_pin" in doc}
    distinct = {json.dumps(pin, sort_keys=True) for pin in pins.values()}
    if len(distinct) > 1:
        errors.append(f"catalog pin disagrees across contracts: {sorted(pins)}")


def check_pin_matches_catalog(docs: dict, errors: list[str]) -> None:
    """The pinned counts must match the catalog actually present in the tree."""
    pin = next((doc["catalog_pin"] for doc in docs.values() if "catalog_pin" in doc), None)
    if pin is None:
        return
    actual = {}
    for key, filename in (("questions", "questions"), ("instances", "instances"),
                          ("evaluations", "evaluations"), ("patterns", "patterns")):
        path = ROOT / "catalog" / f"{filename}.yaml"
        if not path.exists():
            return
        data = load_yaml(path)
        actual[key] = len(data.get(filename, []))
    for key, count in actual.items():
        if pin.get(key) != count:
            errors.append(f"catalog pin {key}={pin.get(key)} but catalog/{key}.yaml holds {count}")


def check_cross_references(docs: dict, errors: list[str]) -> None:
    entities = docs.get("analyst/entities.yaml", {}).get("entities", {})
    register = docs.get("analyst/derivation-register.yaml", {})
    templates = docs.get("evaluation-templates.yaml", {})
    refs = docs.get("oracle/reference-manifest.yaml", {})

    sample_ids = set(entities.get("samples", {}))
    run_ids = set(entities.get("runs", {}))
    pathway_ids = {p["id"] for p in register.get("pathways", [])}
    reference_ids = {r["id"] for r in refs.get("references", [])}
    template_ids = {(t["id"], t["version"]) for t in templates.get("templates", [])}

    for obs in entities.get("observations", []):
        if obs["sample"] not in sample_ids:
            errors.append(f"observation references unknown sample {obs['sample']}")
        if "pathway" in obs and obs["pathway"] not in pathway_ids:
            errors.append(f"observation references unknown pathway {obs['pathway']}")

    for name, record_map in entities.items():
        if not isinstance(record_map, dict):
            continue
        for key, record in record_map.items():
            for parent_type, parent_id in (record.get("parents") or {}).items():
                pool = entities.get(f"{parent_type}s", {})
                if pool and parent_id not in pool:
                    errors.append(f"{name}/{key}: parent {parent_type}={parent_id} not found")

    for binding in templates.get("bindings", []):
        key = (binding["template"], binding["template_version"])
        if key not in template_ids:
            errors.append(f"{binding['id']}: unknown template {key}")
        if binding["reference"] not in reference_ids:
            errors.append(f"{binding['id']}: unknown reference {binding['reference']}")

    for reference in refs.get("references", []):
        for partition, members in (reference["split"].get("partitions") or {}).items():
            overlap = [m for m in members if m in run_ids]
            if reference["split"].get("group_by") is None and not overlap:
                errors.append(f"{reference['id']}: partition {partition} names no known run")

    for reference in refs.get("references", []):
        if reference.get("deliberately_non_identifiable"):
            identifiability = reference["properties"]["estimand_identifiability"]["status"]
            if identifiability == "supported":
                errors.append(
                    f"{reference['id']}: marked deliberately non-identifiable but "
                    "estimand_identifiability is recorded as supported")


def check_split_disjoint(docs: dict, errors: list[str]) -> None:
    for reference in docs.get("oracle/reference-manifest.yaml", {}).get("references", []):
        seen: dict[str, str] = {}
        for name, members in (reference["split"].get("partitions") or {}).items():
            for member in members:
                if member in seen:
                    errors.append(
                        f"{reference['id']}: {member} appears in both {seen[member]} and {name}")
                seen[member] = name


def check_view_separation(root: Path, docs: dict, errors: list[str]) -> None:
    """Analyst-view artifacts must not name oracle paths or oracle-only records."""
    oracle_ids = {r["id"] for r in docs.get("oracle/reference-manifest.yaml", {}).get("references", [])}
    for rel in CONTRACTS:
        if not rel.startswith("analyst/"):
            continue
        path = root / rel
        if not path.exists():
            continue
        text = path.read_text()
        if "oracle/" in text:
            errors.append(f"{rel}: analyst artifact names an oracle path")
        for oracle_id in oracle_ids:
            if oracle_id in text:
                errors.append(f"{rel}: analyst artifact names oracle reference {oracle_id}")

    entities = docs.get("analyst/entities.yaml", {}).get("entities", {})
    for obs in entities.get("observations", []):
        if obs.get("view") != "analyst":
            errors.append(f"analyst entities contain a {obs.get('view')} observation")


def check_register_closures(docs: dict, errors: list[str]) -> None:
    """Semantic and reporting-field closure are distinct relations (#36 amendment)."""
    for pathway in docs.get("analyst/derivation-register.yaml", {}).get("pathways", []):
        closure = pathway["closure"]
        semantic = set(closure["semantic_closure"])
        reporting = set(closure["reporting_field_closure"])
        if not semantic:
            errors.append(f"{pathway['id']}: empty semantic closure")
        if reporting and not reporting <= semantic:
            errors.append(
                f"{pathway['id']}: reporting-field closure {sorted(reporting - semantic)} "
                "is not contained in the semantic closure")
        if pathway["kind"] == "equivalent_representation" and len(semantic) < 2:
            errors.append(
                f"{pathway['id']}: an alias must close over at least two elements, "
                "or removing one leaves the same information behind")


def check_manifest_digests(root: Path, docs: dict, errors: list[str]) -> None:
    manifest = docs.get("corpus-manifest.yaml")
    if not manifest:
        return
    artifacts = list(manifest["contracts"].values())
    for group in manifest["views"].values():
        artifacts.extend(group)
    for artifact in artifacts:
        path = ROOT / artifact["path"]
        if not path.exists():
            errors.append(f"manifest names missing artifact {artifact['path']}")
            continue
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        if digest != artifact["sha256"]:
            errors.append(f"manifest digest stale for {artifact['path']}")
    for variant in manifest["availability_variants"]:
        known = {p["id"] for p in docs.get("analyst/derivation-register.yaml", {}).get("pathways", [])}
        for pathway in variant["withheld_pathways"]:
            if pathway not in known:
                errors.append(f"variant {variant['id']} withholds unknown pathway {pathway}")


def check_provisional(docs: dict, errors: list[str]) -> None:
    for rel, doc in docs.items():
        if doc.get("status") == "approved":
            errors.append(f"{rel}: marked approved, but the #55 design gate has not accepted these contracts")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default=str(DEFAULT_ROOT))
    args = parser.parse_args()
    root = Path(args.root)
    if not root.is_absolute():
        root = ROOT / root

    errors: list[str] = []
    registry = build_registry()
    docs = check_schemas(root, registry, errors)
    if docs:
        check_pin_agreement(docs, errors)
        check_pin_matches_catalog(docs, errors)
        check_cross_references(docs, errors)
        check_split_disjoint(docs, errors)
        check_view_separation(root, docs, errors)
        check_register_closures(docs, errors)
        check_manifest_digests(root, docs, errors)
        check_provisional(docs, errors)

    if errors:
        print(f"Corpus interface validation FAILED with {len(errors)} problem(s):")
        for error in errors:
            print(f"  - {error}")
        return 1

    register = docs.get("analyst/derivation-register.yaml", {})
    refs = docs.get("oracle/reference-manifest.yaml", {})
    templates = docs.get("evaluation-templates.yaml", {})
    pin = next((d["catalog_pin"] for d in docs.values() if "catalog_pin" in d), {})
    print("Corpus interface validation passed (provisional stubs).")
    print(f"  catalog pin: {pin.get('commit', '?')[:7]} "
          f"({pin.get('questions')} SQs, {pin.get('instances')} SQIs, {pin.get('patterns')} SQPs)")
    print(f"  pathways: {len(register.get('pathways', []))} "
          f"({', '.join(sorted({p['kind'] for p in register.get('pathways', [])}))})")
    print(f"  references: {len(refs.get('references', []))}, "
          f"non-identifiable cases: "
          f"{sum(1 for r in refs.get('references', []) if r.get('deliberately_non_identifiable'))}, "
          f"unsupported combinations: {len(refs.get('unsupported', []))}")
    print(f"  templates: {len(templates.get('templates', []))}, "
          f"bindings: {len(templates.get('bindings', []))}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
