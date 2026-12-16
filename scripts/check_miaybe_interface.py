#!/usr/bin/env python3
"""Check candidate acquisition evidence conditions, not TERROIR or MIS compliance.

The example declarations are synthetic assertions, not verified source records.
The pinned specification and semantic profile remain authoritative. No physical
CDM schema, source ingestion, transforms, external retrieval or SQ evaluation.
"""
from hashlib import sha256

from jsonschema import Draft202012Validator

from assess_miaybe_proposal import PROPOSAL, ROOT, read_json, validate_json

INTERFACE = PROPOSAL / "reporting-interface.json"
SCHEMA = PROPOSAL / "reporting-interface.schema.json"
NONMANUAL = {"existing", "automatic", "derived", "external"}


def load_interface():
    contract, schema = read_json(INTERFACE), read_json(SCHEMA)
    Draft202012Validator.check_schema(schema)
    validate_json(contract, schema)
    for name, pin in contract["pins"].items():
        path = PROPOSAL / name
        if pin["path"] != str(path.relative_to(ROOT)):
            raise ValueError("Unexpected interface pin path")
        if sha256(path.read_bytes()).hexdigest() != pin["sha256"]:
            raise ValueError("Reviewed input changed: " + name)
    spec = read_json(PROPOSAL / "specification.json")
    profile = read_json(PROPOSAL / "semantic-profile.json")
    validate_contract(contract, spec, profile)
    return contract, spec


def validate_contract(contract, spec, profile):
    """Require consistent IDs, grains, conditions and disjoint evidence gates."""
    rows = {r["proposal_id"]: r for r in contract["elements"]}
    proposed = {e["id"]: e for e in spec["elements"]}
    bindings = profile["role_bindings"]
    if len(rows) != len(contract["elements"]) or rows.keys() != proposed.keys():
        raise ValueError("Interface must reference all and only the eleven proposed roles")
    if len(bindings) != 66:
        raise ValueError("Independent logical role population changed")
    required = set(contract["common_checks"])
    for id_, e in proposed.items():
        row = rows[id_]
        if (row["registry_role"] != e["role"] or row["entity"] != e["entity"]
                or row["required_when"] != e["required_when"]
                or bindings[e["role"]]["proposal_id"] != id_
                or row["logical_entity"] != bindings[e["role"]]["logical_entity"]):
            raise ValueError("Interface inconsistent with pinned proposal/profile: " + id_)
        role = set(row["role_checks"])
        for name, path in contract["pathways"].items():
            if name == "external":
                if path["specification_path"] is not None:
                    raise ValueError("External linkage supplements existing specification paths")
            elif path["specification_path"] != name or name not in e["acquisition_paths"]:
                raise ValueError("Unknown acquisition path")
            mode = set(path["checks"])
            if required & role or required & mode or role & mode:
                raise ValueError("Duplicate evidence condition identifier")
    ids = [x["id"] for x in contract["examples"]]
    if len(ids) != len(set(ids)):
        raise ValueError("Duplicate interface example ID")


def assess_claim(claim, contract, spec):
    """Return candidate reporting disposition for one scoped role occurrence.

    Not a validation of the evidence bearing the supplied reference. In #38,
    actual binding/transform checks must resolve and evaluate those references
    independently. The returned status never marks a role mandatory or an SQ
    answered. Manual pathway failure is not invalidation of the reported fact.
    """
    # Validate individual records, including mutated negative examples.
    schema = read_json(SCHEMA)
    validate_json(claim, {"$defs": schema["$defs"], "$ref": "#/$defs/claim"})
    row = next((r for r in contract["elements"] if r["proposal_id"] == claim["proposal_id"]), None)
    if row is None:
        raise ValueError("Unknown proposed role")
    element = next(e for e in spec["elements"] if e["id"] == row["proposal_id"])
    if claim["target"]["entity"] != element["entity"]:
        raise ValueError("Evidence attached at wrong grain")
    flag = element["required_when"].get("flag")
    if set(claim["context"]) != ({flag} if flag else set()):
        raise ValueError("Use exactly the pinned applicability condition")
    applies = claim["context"][flag] if flag else True

    # Validate any supplied information even when not needed by this use.
    # Do not discard actual observations (notably unknown release for retrospective use).
    if claim["status"] == "provided":
        validate_json(claim["value"], element["value_schema"])
        mode = claim["pathway"]
        checks = (set(contract["common_checks"]) | set(row["role_checks"])
                  | set(contract["pathways"][mode]["checks"]))
        if set(claim["checks"]) != checks:
            raise ValueError("Must assess exactly the common, role and pathway checks")
    if applies is None:
        return "unresolved-applicability"
    if applies is False:
        return "not-applicable"
    if claim["status"] != "provided":
        return "unresolved-value"
    states = {x["state"] for x in claim["checks"].values()}
    if "contradicted" in states:
        return "rejected-evidence"
    if "unresolved" in states:
        return "unresolved-evidence"
    if mode == "manual":
        alternatives = claim["alternatives"]
        if set(alternatives) != NONMANUAL:
            raise ValueError("Review all nonmanual pathways")
        states = {x["state"] for x in alternatives.values()}
        if "available-qualified" in states:
            return "manual-fallback-unjustified"
        if "unresolved" in states:
            return "unresolved-alternatives"
    return "candidate-satisfied"


def main():
    contract, spec = load_interface()
    for example in contract["examples"]:
        actual = assess_claim(example, contract, spec)
        if actual != example["expected"]:
            raise ValueError(f"{example['id']}: expected {example['expected']}, got {actual}")
    print(f"Validated {len(contract['elements'])} proposed roles and "
          f"{len(contract['examples'])} illustrative acquisition cases; TERROIR validation pending.")


if __name__ == "__main__":
    main()
