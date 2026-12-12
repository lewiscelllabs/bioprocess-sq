#!/usr/bin/env python3
"""Validate the joint evaluation and reference contract (#49 and #203).

Checks the invariants the contract exists to protect, not only schema shape:

- the two documents agree on the V1 pin, and the catalog still matches that pin by
  content digest rather than by record count alone;
- every binding resolves to a template, a reference, a catalog SQI and its evaluation,
  and supplies the required inputs with the declared types;
- a template's required reference properties are actually supported by the reference
  that scores its bindings, with the deliberate exception of a non-identifiable case;
- a deliberately non-identifiable case expects insufficient evidence and binds a
  template that can express it;
- splits are disjoint, non-empty and declare which leakage routes they close;
- coverage counts distinct instances, never evaluation contexts;
- the public projection carries no oracle material, tested against the manifest's own
  withheld fields rather than against a hand-written list of strings.

Usage:
    python scripts/validate_evaluation_contract.py
    python scripts/validate_evaluation_contract.py --directory benchmarks/evaluation
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

from evaluation_contract import (
    PUBLIC_PROPERTY_FIELDS,
    PUBLIC_REFERENCE_FIELDS,
    PUBLIC_SPLIT_FIELDS,
    EVALUATION_DIR,
    PIN_PATH,
    ROOT,
    coverage_summary,
    compare_to_pin,
    index_by_id,
    load_contracts,
    load_yaml,
    portfolio_digests,
    public_projection,
    schema_errors,
)
from evaluation_templates import IMPLEMENTATIONS

PIN_FIELDS = ("commit", "catalog_tree", "catalog_version", "questions", "instances",
              "evaluations", "patterns")

TYPE_CHECKS = {
    "number": lambda v: isinstance(v, (int, float)) and not isinstance(v, bool),
    "time": lambda v: isinstance(v, (int, float)) and not isinstance(v, bool),
    "string": lambda v: isinstance(v, str),
    "boolean": lambda v: isinstance(v, bool),
    "column": lambda v: isinstance(v, str),
    "column_list": lambda v: isinstance(v, list) and all(isinstance(x, str) for x in v),
    "entity_set": lambda v: isinstance(v, list),
}


def check_pin(documents, errors: list[str]) -> None:
    pins = {rel: doc.get("catalog_pin") for rel, doc in documents.items()}
    declared = [(rel, pin) for rel, pin in pins.items() if pin]
    if not declared:
        errors.append("no contract declares a catalog pin")
        return
    reference_rel, reference_pin = declared[0]
    for rel, pin in declared[1:]:
        for field in PIN_FIELDS:
            if pin.get(field) != reference_pin.get(field):
                errors.append(
                    f"{rel}: catalog_pin.{field} {pin.get(field)!r} disagrees with "
                    f"{reference_rel} {reference_pin.get(field)!r}"
                )

    if not PIN_PATH.exists():
        errors.append(
            f"{PIN_PATH.relative_to(ROOT)}: missing; run scripts/generate_portfolio_pin.py"
        )
        return
    stored = json.loads(PIN_PATH.read_text(encoding="utf-8"))
    if stored["commit"] != reference_pin.get("commit"):
        errors.append(
            f"{PIN_PATH.relative_to(ROOT)}: commit {stored['commit']} disagrees with the "
            f"contract pin {reference_pin.get('commit')}"
        )
    errors.extend(compare_to_pin(stored, portfolio_digests()))


def check_status(documents, errors: list[str]) -> None:
    """An approved contract needs every binding reviewed by a human.

    The #212 stub validator rejected `approved` unconditionally, which left no route
    out of provisional status. The condition here is the thing that actually matters:
    #49 requires a recorded human judgement that the template, dataset, split, metric
    and pass criteria fit the question.
    """
    templates_doc = documents["templates.yaml"]
    if templates_doc["status"] != "approved":
        return
    unreviewed = [b["id"] for b in templates_doc["bindings"] if "human_review" not in b]
    if unreviewed:
        errors.append(
            "templates.yaml: status is approved but these bindings carry no recorded "
            f"human review: {', '.join(unreviewed)}"
        )
    not_fit = [
        b["id"] for b in templates_doc["bindings"]
        if b.get("human_review", {}).get("decision") == "not_fit"
    ]
    if not_fit:
        errors.append(
            "templates.yaml: status is approved but a reviewer judged these bindings "
            f"not fit for their question: {', '.join(not_fit)}"
        )


def check_zones(documents, errors: list[str]) -> None:
    if documents["templates.yaml"]["zone"] != "runner":
        errors.append("templates.yaml: bindings name the scoring reference, so zone must be runner")
    if documents["references.yaml"]["zone"] != "oracle":
        errors.append("references.yaml: zone must be oracle")


def check_cross_references(documents, errors: list[str]) -> None:
    templates_doc = documents["templates.yaml"]
    references_doc = documents["references.yaml"]
    templates = index_by_id(templates_doc["templates"])
    references = index_by_id(references_doc["references"])
    families = {f["id"] for f in references_doc["families"]}

    instances = {i["id"]: i for i in load_yaml(ROOT / "catalog/instances.yaml")["instances"]}
    evaluations = {e["id"]: e for e in load_yaml(ROOT / "catalog/evaluations.yaml")["evaluations"]}

    for reference in references_doc["references"]:
        if reference["family"] not in families:
            errors.append(f"{reference['id']}: unknown family {reference['family']}")
        for instance_id in reference["instances"]:
            if instance_id not in instances:
                errors.append(f"{reference['id']}: unknown instance {instance_id}")
        # A deliberately non-identifiable reference may not claim supported
        # identifiability; the schema enforces that directly, so there is no
        # cross-check for it here.

    seen_contexts: set[tuple[str, str]] = set()
    for binding in templates_doc["bindings"]:
        bid = binding["id"]
        key = (binding["instance"], binding["context"])
        if key in seen_contexts:
            errors.append(f"{bid}: duplicate context {binding['context']} for {binding['instance']}")
        seen_contexts.add(key)

        template = templates.get(binding["template"])
        if template is None:
            errors.append(f"{bid}: unknown template {binding['template']}")
            continue
        if template["version"] != binding["template_version"]:
            errors.append(
                f"{bid}: template {template['id']} is version {template['version']}, "
                f"binding requests {binding['template_version']}"
            )

        reference = references.get(binding["reference"])
        if reference is None:
            errors.append(f"{bid}: unknown reference {binding['reference']}")
            continue
        if binding["instance"] not in reference["instances"]:
            errors.append(
                f"{bid}: reference {reference['id']} does not list {binding['instance']} "
                "among the instances it can score"
            )

        instance = instances.get(binding["instance"])
        if instance is None:
            errors.append(f"{bid}: unknown catalog instance {binding['instance']}")
        elif instance.get("evaluation_id") != binding["evaluation"]:
            errors.append(
                f"{bid}: {binding['instance']} is linked to "
                f"{instance.get('evaluation_id')}, not {binding['evaluation']}"
            )
        if binding["evaluation"] not in evaluations:
            errors.append(f"{bid}: unknown catalog evaluation {binding['evaluation']}")

        check_binding_inputs(binding, template, errors)
        check_required_properties(binding, template, reference, errors)
        check_split(reference, errors)

        if "implementation" in template and template["implementation"] not in IMPLEMENTATIONS:
            errors.append(
                f"{template['id']}: declares implementation {template['implementation']} "
                "which is not registered in scripts/evaluation_templates.py"
            )


def check_binding_inputs(binding, template, errors: list[str]) -> None:
    """#49: validate required inputs, dataset references and parameter types."""
    bid = binding["id"]
    parameters = binding["parameters"]
    header: list[str] = []

    if binding.get("dataset_ref"):
        path = ROOT / binding["dataset_ref"]
        if not path.exists():
            errors.append(f"{bid}: dataset_ref {binding['dataset_ref']} does not exist")
        else:
            with path.open(newline="", encoding="utf-8") as handle:
                header = next(csv.reader(handle), [])
    elif binding["design_status"] != "protocol-only":
        errors.append(f"{bid}: design_status {binding['design_status']} requires a dataset_ref")

    declared = {i["name"]: i for i in template["inputs"]}
    for name, spec in declared.items():
        if spec["type"] == "table":
            continue
        if name not in parameters:
            if spec["required"]:
                errors.append(f"{bid}: missing required input {name}")
            continue
        value = parameters[name]
        checker = TYPE_CHECKS.get(spec["type"])
        if checker and not checker(value):
            errors.append(f"{bid}: input {name} should be {spec['type']}, got {value!r}")
            continue
        if header and spec["type"] == "column" and value not in header:
            errors.append(f"{bid}: input {name}={value!r} is not a column of the dataset")
        if header and spec["type"] == "column_list":
            missing = [c for c in value if c not in header]
            if missing:
                errors.append(f"{bid}: input {name} names columns absent from the dataset: {missing}")

    unknown = sorted(set(parameters) - set(declared))
    if unknown:
        errors.append(f"{bid}: parameters not declared by template {template['id']}: {unknown}")


def check_required_properties(binding, template, reference, errors: list[str]) -> None:
    """A template may not be scored by a reference that lacks the properties it needs.

    The exception is a deliberately non-identifiable case: there the missing property
    is the point, so the template must instead be able to express insufficient
    evidence and the reference must expect it.
    """
    bid = binding["id"]
    non_identifiable = bool(reference.get("deliberately_non_identifiable"))
    for required in template["requires_reference_properties"]:
        status = reference["properties"][required]["status"]
        if status in {"supported", "partially_supported"}:
            continue
        if required == "estimand_identifiability" and non_identifiable:
            if not template.get("supports_insufficient_evidence", False):
                errors.append(
                    f"{bid}: reference {reference['id']} is deliberately non-identifiable "
                    f"but template {template['id']} cannot express insufficient evidence"
                )
            if reference["expected_result"] != "insufficient_evidence":
                errors.append(
                    f"{bid}: reference {reference['id']} is deliberately non-identifiable "
                    f"but expects {reference['expected_result']}"
                )
            continue
        errors.append(
            f"{bid}: template {template['id']} requires {required}, but reference "
            f"{reference['id']} records it as {status}"
        )


def check_split(reference, errors: list[str]) -> None:
    split = reference["split"]
    partitions = split.get("partitions") or {}
    members: dict[str, set[str]] = {k: set(v) for k, v in partitions.items()}
    for name, units in members.items():
        if not units:
            errors.append(f"{reference['id']}: partition {name} is empty")
    names = sorted(members)
    for i, left in enumerate(names):
        for right in names[i + 1:]:
            overlap = sorted(members[left] & members[right])
            if overlap:
                errors.append(
                    f"{reference['id']}: partitions {left} and {right} share units {overlap}"
                )
    if split["kind"] != "none" and not partitions and split.get("assignment_column") is None:
        errors.append(
            f"{reference['id']}: split kind {split['kind']} declares neither partitions "
            "nor an assignment column"
        )


def check_template_split_kinds(documents, errors: list[str]) -> None:
    templates = index_by_id(documents["templates.yaml"]["templates"])
    references = index_by_id(documents["references.yaml"]["references"])
    for binding in documents["templates.yaml"]["bindings"]:
        template = templates.get(binding["template"])
        reference = references.get(binding["reference"])
        if not template or not reference:
            continue
        kind = reference["split"]["kind"]
        if kind not in template["split_kinds"]:
            errors.append(
                f"{binding['id']}: reference uses split kind {kind}, which template "
                f"{template['id']} does not support ({template['split_kinds']})"
            )


def check_coverage(documents, errors: list[str]) -> None:
    summary = coverage_summary(documents["templates.yaml"])
    if summary["distinct_instances"] > summary["evaluation_contexts"]:
        errors.append("coverage: distinct instances exceed evaluation contexts")
    bindings = documents["templates.yaml"]["bindings"]
    instances = {b["instance"] for b in bindings}
    if summary["distinct_instances"] != len(instances):
        errors.append("coverage: distinct instance count does not match the bindings")
    if len(bindings) > len(instances) and summary["distinct_instances"] == len(bindings):
        errors.append(
            "coverage: an instance carries several contexts but coverage counts them "
            "separately, which would inflate the denominator"
        )


def check_public_projection(documents, errors: list[str]) -> None:
    """The projection must not carry oracle material.

    Checked two ways, because neither alone is sound. Structurally, each projected
    reference entry's keys must stay inside the whitelist, so a new oracle field is
    withheld by default rather than needing a new rule here. Textually, the manifest's
    own long free-text fields must not appear in the projection, which catches a field
    copied through under a different name. Short enum tokens are deliberately not
    substring-matched: values such as ``beats_baseline`` legitimately occur elsewhere
    in the projection, and matching them reports collisions rather than leaks.
    """
    projection = public_projection(documents["templates.yaml"], documents["references.yaml"])
    flat = json.dumps(projection, sort_keys=True, default=str)

    allowed_reference_keys = set(PUBLIC_REFERENCE_FIELDS) | {"properties", "split_policy"}
    for entry in projection["references"]:
        extra = sorted(set(entry) - allowed_reference_keys)
        if extra:
            errors.append(
                f"public projection: reference {entry['id']} carries non-whitelisted "
                f"field(s) {extra}; oracle fields must be withheld by default"
            )
        for name, prop in entry["properties"].items():
            prop_extra = sorted(set(prop) - set(PUBLIC_PROPERTY_FIELDS))
            if prop_extra:
                errors.append(
                    f"public projection: {entry['id']}.{name} carries non-whitelisted "
                    f"field(s) {prop_extra}"
                )
        split_extra = sorted(set(entry["split_policy"]) - set(PUBLIC_SPLIT_FIELDS))
        if split_extra:
            errors.append(
                f"public projection: {entry['id']} split policy carries non-whitelisted "
                f"field(s) {split_extra}"
            )

    for reference in documents["references.yaml"]["references"]:
        long_text = {"value_source": reference["value_source"]}
        for name, prop in reference["properties"].items():
            long_text[f"{name}.evidence"] = prop["evidence"]
        for field, value in long_text.items():
            stripped = " ".join(value.split())
            if len(stripped) > 40 and stripped in " ".join(flat.split()):
                errors.append(
                    f"public projection leaks {reference['id']}.{field}, which can describe "
                    "how the reference value is derived"
                )
        for partition, units in (reference["split"].get("partitions") or {}).items():
            if units and json.dumps(sorted(units)) in flat:
                errors.append(
                    f"public projection leaks {reference['id']} split partition "
                    f"{partition}, which discloses the test assignment"
                )

    for template in documents["templates.yaml"]["templates"]:
        tolerance = template["acceptance"].get("tolerance")
        if tolerance is not None and f'"tolerance": {tolerance}' in flat:
            errors.append(
                f"public projection carries template {template['id']} acceptance tolerance, "
                "which is scorer-only configuration"
            )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--directory", type=Path, default=EVALUATION_DIR)
    args = parser.parse_args()

    documents = load_contracts(args.directory)
    errors = schema_errors(documents)
    if not errors:
        check_pin(documents, errors)
        check_status(documents, errors)
        check_zones(documents, errors)
        check_cross_references(documents, errors)
        check_template_split_kinds(documents, errors)
        check_coverage(documents, errors)
        check_public_projection(documents, errors)

    if errors:
        print(f"{len(errors)} problem(s) in the joint evaluation contract:")
        for problem in errors:
            print(f"  - {problem}")
        return 1

    templates_doc = documents["templates.yaml"]
    references_doc = documents["references.yaml"]
    summary = coverage_summary(templates_doc)
    executable = sum(1 for t in templates_doc["templates"] if "implementation" in t)
    non_identifiable = sum(
        1 for r in references_doc["references"] if r.get("deliberately_non_identifiable")
    )
    print("joint evaluation contract OK")
    print(
        f"  templates: {len(templates_doc['templates'])} "
        f"({executable} executable); bindings: {len(templates_doc['bindings'])}"
    )
    print(
        f"  coverage: {summary['distinct_instances']} distinct instances across "
        f"{summary['evaluation_contexts']} evaluation contexts"
    )
    print(
        f"  references: {len(references_doc['references'])} in "
        f"{len(references_doc['families'])} families; non-identifiable cases: "
        f"{non_identifiable}; unsupported combinations: {len(references_doc.get('unsupported', []))}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
