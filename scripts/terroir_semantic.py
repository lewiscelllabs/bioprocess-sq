#!/usr/bin/env python3
"""P3: bounded local semantic projection of validated P0 analyst data.

This is a typed node/edge interchange, not RDF, SPARQL, ontology reasoning,
source ingestion or a live VKG. No references or external endpoints are read.
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass
from hashlib import sha256
import json
from pathlib import Path
import re
from urllib.parse import quote

import duckdb
from terroir_cdm import MANIFEST as CORE_MANIFEST, VERSION as CORE_VERSION, assert_valid, schema_names

MANIFEST = Path(__file__).resolve().parents[1] / "review/terroir/semantic-mapping.json"
VERSION = "0.1.0-pilot"
NAMESPACE = "urn:terroir:pilot:semantic:0.1:"
REQUIRED_VIEWS = {
    "v_observed_quantity", "v_retro_observation", "v_asof_observation",
    "v_time_alignment", "v_group_partition", "v_design_cells",
    "v_candidate_replicates", "v_route_evidence",
}
IDENTIFIER = re.compile(r"[A-Za-z][A-Za-z0-9_]*\Z")
TYPES = {"VARCHAR": str, "DOUBLE": float, "BIGINT": int, "HUGEINT": int, "BOOLEAN": bool}


class MappingError(ValueError):
    """Projection/contract failure, not scientific insufficiency."""


def require(condition, message):
    if not condition:
        raise MappingError(message)


def subject(term, key):
    """Stable, injective identifier for a local class and ordered key.

    Null components are allowed only for declared outer-join row identities,
    never for edge targets. UTF-8, JSON framing and percent escaping avoid
    concatenation collisions for arbitrary source IDs.
    """
    require(bool(IDENTIFIER.fullmatch(term)), f"Invalid class: {term}")
    require(all(value is None or isinstance(value, str) for value in key),
            "Subject key components must be text or declared null")
    return NAMESPACE + term + ":" + quote(json.dumps(list(key), separators=(",", ":"),
                                                       ensure_ascii=False), safe="")


def load_mapping():
    return json.loads(MANIFEST.read_text())


def validate_mapping(db, manifest):
    """Check admitted source relation, field types, scope, keys and local terms.

    This validates structure/compatibility, not the scientific authority of
    a proposed external map. A changed core hash requires explicit review.
    """
    require(manifest["version"] == VERSION and manifest["namespace"] == NAMESPACE
            and manifest["status"] == "local-provisional-not-official", "Mapping revision drift")
    require(manifest["provenance"]["core_version"] == CORE_VERSION
            and manifest["provenance"]["core_contract_sha256"] == sha256(CORE_MANIFEST.read_bytes()).hexdigest(),
            "Mapping not pinned to this core contract")
    mappings = manifest["mappings"]
    allowed = schema_names("TABLE") | schema_names("VIEW")
    seen = set()
    classes = {}
    properties = set()
    for term, entry in mappings.items():
        require(bool(IDENTIFIER.fullmatch(term)), f"Invalid local class {term}")
        source = entry["source"].split(".")
        require(len(source) == 2 and source[0] == "terroir" and source[1] in allowed
                and source[1] not in {"contract_version", "registry_role"}
                and source[1] not in seen, f"Invalid or duplicate logical source {source}")
        seen.add(source[1])
        # The source is a validated P0 identifier from its locked DDL.
        actual = {r[0]: r[1] for r in db.execute(f"DESCRIBE terroir.{source[1]}").fetchall()}
        fields = {}
        for column, predicate, datatype in entry["properties"]:
            require(column not in fields and predicate == f"{term}.{column}"
                    and datatype in TYPES and actual.get(column) == datatype,
                    f"Property term/type/source mismatch {term}.{column}")
            fields[column] = datatype
            properties.add(predicate)
        key = entry["subject_key"]
        require(key and len(set(key)) == len(key) and all(fields.get(c) == "VARCHAR" for c in key)
                and set(entry["nullable_key"]) <= set(key)
                and ("study_id" not in actual or key[0] == "study_id")
                and "study_id" not in entry["nullable_key"], f"Invalid subject key: {term}")
        classes[term] = fields
    require(REQUIRED_VIEWS <= seen, "Missing a public P0 analyst view")
    for term, entry in mappings.items():
        links = set()
        for link in entry["relations"]:
            predicate, target, columns = link["term"], link["target"], link["source_columns"]
            nullable = link["nullable_columns"]
            require(predicate.startswith(f"{term}.") and bool(IDENTIFIER.fullmatch(predicate.split(".")[-1]))
                    and predicate.count(".") == 1 and predicate not in links and predicate not in properties
                    and target in mappings and all(classes[term].get(c) == "VARCHAR" for c in columns),
                    f"Invalid local relation: {predicate}")
            links.add(predicate)
            target_key = mappings[target]["subject_key"]
            require(len(columns) == len(target_key) and not mappings[target]["nullable_key"]
                    and ("study_id" not in target_key or columns[0] == "study_id")
                    and len(set(columns)) == len(columns) and set(nullable) <= set(columns)
                    and "study_id" not in nullable and type(link["optional"]) is bool
                    and bool(nullable) == link["optional"],
                    f"Incomplete or cross-study relation key: {predicate}")
    for item in manifest["unresolved_external_mappings"]:
        target_terms = properties | {r["term"] for m in mappings.values() for r in m["relations"]}
        require(item["source_term"] in target_terms and item["target_term"] is None
                and item["status"] in {"unresolved", "ambiguous"} and bool(item["reason"]),
                "External equivalence is not admitted in this pilot")
    codes = set()
    for rule in manifest["unresolved_record_rules"]:
        term, code = rule["source_class"], rule["code"]
        require(term in classes and code not in codes and rule["when"], "Invalid unresolved rule")
        codes.add(code)
        for column, op, operand in rule["when"]:
            require(column in classes[term] and op in {"eq", "ne", "is-null"}
                    and (op != "is-null" or operand is None), "Invalid unresolved condition")
    return manifest


@dataclass(frozen=True)
class Projection:
    """Local typed graph records. No query methods access the database."""

    nodes: dict
    unresolved: tuple
    metadata: dict

    def select(self, term):
        return tuple(node for node in self.nodes.values() if node["class"] == term)

    def get(self, term, *key):
        return self.nodes.get(subject(term, key))

    def follow(self, node, relation):
        target_id = node["relations"][f'{node["class"]}.{relation}']
        return self.nodes[target_id] if target_id is not None else None

    @staticmethod
    def value(node, column):
        return node["properties"][f'{node["class"]}.{column}']

    def as_dict(self):
        return {"metadata": self.metadata, "nodes": list(self.nodes.values()),
                "unresolved_records": list(self.unresolved)}

    def to_json(self):
        return json.dumps(self.as_dict(), ensure_ascii=False, sort_keys=True,
                          allow_nan=False, separators=(",", ":")) + "\n"


def matches(row, condition):
    column, op, operand = condition
    value = row[column]
    if op == "is-null":
        return value is None
    return value == operand if op == "eq" else value != operand


def project(db):
    """Validate P0, then project local data using the canonical manifest.

    The caller owns a consistent read snapshot/transaction and must provide
    only analyst-side data; P0 validation is not an access-control sandbox.
    No writes, source binding, conversion, clock inference, or oracle loading.
    """
    assert_valid(db)
    manifest = validate_mapping(db, load_mapping())
    nodes, unresolved = {}, []
    for term, entry in manifest["mappings"].items():
        fields = [column for column, _, _ in entry["properties"]]
        sql_fields = ", ".join(f'"{column}"' for column in fields)
        for record in db.execute(f'SELECT {sql_fields} FROM {entry["source"]}').fetchall():
            row = dict(zip(fields, record, strict=True))
            key = [row[c] for c in entry["subject_key"]]
            require(all(row[c] is not None or c in entry["nullable_key"] for c in entry["subject_key"]),
                    f"Null required subject key {term}")
            sid = subject(term, key)
            require(sid not in nodes, f"Nonunique mapped subject {sid}")
            props = {}
            for column, predicate, datatype in entry["properties"]:
                value = row[column]
                require(value is None or type(value) is TYPES[datatype],
                        f"Literal type mismatch {predicate}")
                props[predicate] = value
            relations = {}
            for link in entry["relations"]:
                columns = link["source_columns"]
                values = [row[c] for c in columns]
                nulls = {c for c in columns if row[c] is None}
                if nulls:
                    require(link["optional"] and nulls == set(link["nullable_columns"]),
                            f"Partial/missing required link {sid} {link['term']}")
                    target = None
                else:
                    target = subject(link["target"], values)
                relations[link["term"]] = target
            nodes[sid] = {"id": sid, "class": term, "key": key,
                          "properties": props, "relations": relations}
            for rule in manifest["unresolved_record_rules"]:
                if rule["source_class"] == term and all(matches(row, c) for c in rule["when"]):
                    unresolved.append({"subject": sid, "code": rule["code"], "reason": rule["reason"]})
    for node in nodes.values():
        for predicate, target in node["relations"].items():
            require(target is None or target in nodes,
                    f"Dangling semantic link {node['id']} {predicate}")
    return Projection(dict(sorted(nodes.items())),
                      tuple(sorted(unresolved, key=lambda r: (r["subject"], r["code"]))),
                      {"version": VERSION, "namespace": NAMESPACE, "status": manifest["status"],
                       "mapping_sha256": sha256(MANIFEST.read_bytes()).hexdigest(),
                       "provenance": manifest["provenance"],
                       "unresolved_external_mappings": manifest["unresolved_external_mappings"]})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("database", help="Existing validated analyst-side TERROIR DuckDB database")
    args = parser.parse_args()
    with duckdb.connect(args.database, read_only=True) as db:
        db.execute("BEGIN TRANSACTION")
        result = project(db)
        db.execute("COMMIT")
    print(result.to_json(), end="")


if __name__ == "__main__":
    main()
