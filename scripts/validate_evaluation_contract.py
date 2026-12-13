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
import re
import sys
from pathlib import Path

from evaluation_contract import (
    PUBLIC_CORROBORATION_FIELDS,
    PUBLIC_PROPERTY_FIELDS,
    PUBLIC_REFERENCE_FIELDS,
    PUBLIC_SPLIT_FIELDS,
    PUBLIC_UNCERTAINTY_FIELDS,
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
    problems, admissions = compare_to_pin(stored, portfolio_digests())
    errors.extend(problems)
    if admissions:
        # Not an error: V2 admission continues while V1 stays frozen.
        print(
            f"note: {len(admissions)} record(s) admitted after the V1 pin and outside the "
            f"frozen denominator: {', '.join(admissions[:5])}"
            + (" ..." if len(admissions) > 5 else "")
        )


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
    affirmative = {"fit", "fit_with_reservations"}
    missing = [b["id"] for b in templates_doc["bindings"] if "human_review" not in b]
    if missing:
        errors.append(
            "templates.yaml: status is approved but these bindings carry no recorded "
            f"human review: {', '.join(missing)}"
        )
    # Require an affirmative decision rather than merely the absence of a negative one,
    # so a new decision value cannot be approved by default.
    negative = [
        b["id"] for b in templates_doc["bindings"]
        if "human_review" in b and b["human_review"].get("decision") not in affirmative
    ]
    if negative:
        errors.append(
            "templates.yaml: status is approved but these bindings lack an affirmative "
            f"review decision ({' or '.join(sorted(affirmative))}): {', '.join(negative)}"
        )


AUTHORITATIVE_REQUIRED = ("basis",)


def check_authoritative_properties(documents, errors: list[str]) -> None:
    """The authoritative reference set must be complete and honestly supported.

    `basis` and `corroboration` are optional in the shared schema so that additive
    fixture contracts authored before this revision stay valid. They are required here,
    because this is the set that is authoritative for the three reference properties
    and the set a qualification record cites.
    """
    for reference in documents["references.yaml"]["references"]:
        for name, prop in reference["properties"].items():
            for field in AUTHORITATIVE_REQUIRED:
                if field not in prop:
                    errors.append(
                        f"{reference['id']}.{name}: missing {field}, which the "
                        "authoritative set requires so a public projection has something "
                        "safe to show"
                    )
        corroboration = reference.get("corroboration")
        if not corroboration:
            errors.append(
                f"{reference['id']}: no corroboration recorded; generator-held truth, a "
                "mathematical consistency check and independent corroboration must be "
                "distinguished rather than conflated"
            )
            continue
        independent = [
            entry for entry in corroboration
            if entry["kind"] == "independent_corroboration"
        ]
        for entry in independent:
            if entry["shares_generating_equations"]:
                errors.append(
                    f"{reference['id']}: an independent corroboration cannot share the "
                    "generating equations"
                )
        # Correctness may only be fully supported where something does not share the
        # generating model. Everything else is consistency checking.
        status = reference["properties"]["reference_correctness"]["status"]
        if status == "supported" and not independent:
            errors.append(
                f"{reference['id']}: reference_correctness is recorded as supported, but "
                "every corroboration shares the generating equations; without an "
                "independent determination this can be at most partially_supported"
            )


def check_units_against_catalog(documents, errors: list[str]) -> None:
    """A reference's estimand unit must agree with the frozen SQI binding.

    Raised by #33 on #203: SQI-0005 specifies uM while this manifest specified mg/L,
    and the historical CSV carries no unit metadata. The frozen record wins, and the
    disagreement is now a validation failure rather than a comment.
    """
    instances = {i["id"]: i for i in load_yaml(ROOT / "catalog/instances.yaml")["instances"]}
    for reference in documents["references.yaml"]["references"]:
        unit = reference["estimand"].get("unit")
        if not unit:
            continue
        for instance_id in reference["instances"]:
            bindings = instances.get(instance_id, {}).get("bindings") or {}
            frozen = bindings.get("unit")
            if not frozen:
                continue
            # A rate estimand legitimately composes units, so require containment
            # rather than equality: "g/L per uM" is consistent with a uM binding.
            if frozen not in unit:
                errors.append(
                    f"{reference['id']}: estimand unit {unit!r} disagrees with the frozen "
                    f"{instance_id} binding unit {frozen!r}; the catalog record is "
                    "authoritative"
                )


def check_qualification_linkage(documents, errors: list[str]) -> None:
    """Keep #32's qualification records in step with the authoritative properties.

    references.yaml is authoritative for the three reference properties; a #32 record is
    authoritative for the qualification decision and cites them. The two files key
    differently -- #32 by SQI and evaluation, this manifest by reference -- so the link
    runs through the bindings, which name instance, evaluation and reference together.

    Where both describe the same reference, their recorded statuses must agree. Read-only
    on #32's file: this reports a disagreement, it does not edit their record.
    """
    path = ROOT / "benchmarks/qualifications.yaml"
    if not path.exists():
        return
    records = (load_yaml(path) or {}).get("records") or []

    # (instance, evaluation) -> reference, from the bindings.
    reference_for: dict[tuple[str, str], set[str]] = {}
    for binding in documents["templates.yaml"]["bindings"]:
        reference_for.setdefault(
            (binding["instance"], binding["evaluation"]), set()
        ).add(binding["reference"])
    references = index_by_id(documents["references.yaml"]["references"])

    # Permissiveness ranking. A qualification record assesses a whole evaluation
    # context, including dataset and runner factors, so it may legitimately be more
    # conservative than the reference property it cites. What it may not be is more
    # permissive: that is drift, or an unjustified upgrade.
    rank = {"supported": 3, "partially_supported": 2, "not_supported": 1,
            "not_applicable": 0, "not_assessed": 0, "unknown": 0}

    shared = 0
    drift: list[str] = []
    ambiguous: set[str] = set()
    for record in records:
        key = (
            (record.get("sqi") or {}).get("id"),
            (record.get("evaluation") or {}).get("id"),
        )
        candidates = reference_for.get(key)
        if not candidates:
            continue
        declared = {
            rid for rid in candidates
            if references.get(rid, {}).get("qualification_ref") == record.get("id")
        }
        resolved = sorted(declared) if declared else sorted(
            c for c in candidates
            if c in references and "qualification_ref" not in references[c]
        ) or sorted(c for c in candidates if c in references)
        if not resolved:
            continue
        if len(resolved) > 1:
            # One SQI and evaluation can carry several contexts with deliberately
            # different identifiability, and the record names no context, so the
            # comparison is made against the most permissive candidate only.
            ambiguous.add(str(record.get("id")))
        criteria = record.get("criteria") or {}
        for name in ("reference_correctness", "computational_independence",
                     "estimand_identifiability"):
            recorded = criteria.get(name)
            if not isinstance(recorded, dict) or "status" not in recorded:
                continue
            statuses = [
                references[r]["properties"][name]["status"] for r in resolved
                if name in references[r]["properties"]
            ]
            if not statuses:
                continue
            shared += 1
            ceiling = max(statuses, key=lambda s: rank.get(s, 0))
            if rank.get(recorded["status"], 0) > rank.get(ceiling, 0):
                # Advisory, not a build failure. The qualification record belongs to
                # #32 and may legitimately assess a different proposition under the
                # same criterion name; failing here would block their workstream on a
                # change made in this one. Surfaced loudly and reported to them.
                drift.append(
                    f"{record.get('id')} / {name}: the qualification record records "
                    f"{recorded['status']!r}, which is more permissive than the "
                    f"authoritative reference ({ceiling!r}) for "
                    f"{', '.join(resolved)}. references.yaml is authoritative for the "
                    "three reference properties; a qualification may be more "
                    "conservative but not less"
                )
    for line in drift:
        print(f"warning: {line}")
    if ambiguous:
        print(
            f"note: {len(ambiguous)} qualification record(s) match more than one "
            "reference context and name none, so their drift check is bounded by the "
            "most permissive candidate: " + ", ".join(sorted(ambiguous))
            + ". A binding or reference identifier on the #32 record would make this exact."
        )
    if records and not shared:
        errors.append(
            "qualification linkage: no qualification record could be matched to an "
            "authoritative reference, so the drift check is inert. Check that #32's "
            "records still carry sqi and evaluation identifiers"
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


def check_isolation(documents, errors: list[str]) -> None:
    """Build every executable binding's analyst bundle and verify what it exposes.

    The validator does this rather than leaving it to the tests, so a binding that
    would hand a method an unpermitted column fails the contract itself. The check is
    on in-memory interface isolation only; it says nothing about filesystem or process
    isolation, which this contract does not provide.
    """
    import run_template_pilot

    templates = index_by_id(documents["templates.yaml"]["templates"])
    for binding in documents["templates.yaml"]["bindings"]:
        template = templates.get(binding["template"])
        if template is None or "implementation" not in template:
            continue
        if not binding.get("dataset_ref"):
            continue
        path = ROOT / binding["dataset_ref"]
        if not path.exists():
            continue
        try:
            rows = run_template_pilot.read_rows(binding["dataset_ref"])
            retained, _ = run_template_pilot.withhold_rows(binding, rows)
            bundle, withheld = run_template_pilot.build_analyst_bundle(
                binding, template, retained)
        except ValueError as error:
            errors.append(f"{binding['id']}: {error}")
            continue

        target = binding["parameters"].get("target_column")
        permitted_train = set(bundle.train_columns)
        permitted_test = set(bundle.test_columns)
        for row in bundle.train:
            extra = sorted(set(row) - permitted_train)
            if extra:
                errors.append(f"{binding['id']}: training row exposes {extra}")
                break
        for row in bundle.test:
            extra = sorted(set(row) - permitted_test)
            if extra:
                errors.append(f"{binding['id']}: test row exposes {extra}")
                break
        if withheld and target is not None:
            if target in permitted_test:
                errors.append(
                    f"{binding['id']}: the withheld target {target} is a permitted test "
                    "column, so the answer is visible to the method"
                )
            leaked = sorted(
                str(row[bundle.unit_key]) for row in bundle.train
                if str(row[bundle.unit_key]) in withheld
            )
            if leaked:
                errors.append(
                    f"{binding['id']}: training rows include held-out unit(s) {leaked}"
                )
        split_column = binding["parameters"].get("split_column")
        if split_column and (split_column in permitted_train or split_column in permitted_test):
            errors.append(
                f"{binding['id']}: the split assignment {split_column} is a permitted "
                "analyst column"
            )


def check_unsupported_linkage(documents, errors: list[str]) -> None:
    """Keep the unsupported records in step with #200's coverage matrix.

    The two record different things: this manifest records whether an admissible
    reference exists for an estimand-and-design pairing, while #200's matrix records a
    per-SQI portfolio disposition. Both can be right at once, which is exactly why the
    relationship has to be stated and checked rather than inferred.
    """
    references_doc = documents["references.yaml"]
    unsupported = references_doc.get("unsupported", [])
    authority = references_doc.get("unsupported_authority")
    if unsupported and not authority:
        errors.append(
            "references.yaml: unsupported combinations are recorded without an "
            "unsupported_authority block saying how they relate to the coverage matrix"
        )
        return
    if not authority:
        return

    matrix_path = ROOT / authority["coverage_matrix_path"]
    if not matrix_path.exists():
        errors.append(
            f"references.yaml: coverage_matrix_path {authority['coverage_matrix_path']} "
            "does not exist"
        )
        return
    with matrix_path.open(newline="", encoding="utf-8") as handle:
        matrix = {row["sqi_id"]: row for row in csv.DictReader(handle)}

    for entry in unsupported:
        label = f"unsupported[{entry['estimand'][:40]}...]"
        instances = entry["related_instances"]
        statuses = set()
        for instance_id in instances:
            row = matrix.get(instance_id)
            if row is None:
                statuses.add("not_in_matrix")
            else:
                statuses.add(row.get("mapping_status", "not_in_matrix"))
        if not instances:
            actual = "not_in_matrix"
        elif len(statuses) == 1:
            actual = statuses.pop()
        else:
            actual = "mixed"
        if entry["coverage_status"] != actual:
            errors.append(
                f"{label}: records coverage_status {entry['coverage_status']!r} but the "
                f"coverage matrix says {actual!r} for {', '.join(instances) or 'no instances'}"
            )
        if entry["relationship"] == "agrees" and actual != "unsupported":
            errors.append(
                f"{label}: claims to agree with the coverage matrix, which records "
                f"{actual!r} rather than 'unsupported'"
            )
        if entry["relationship"] == "escalates" and actual == "unsupported":
            errors.append(
                f"{label}: claims to escalate beyond the coverage matrix, which already "
                "records the instances as unsupported"
            )


# Phrases that state what the right answer is, rather than what the evaluation does.
# Projected prose may describe mechanics and limits; it may not tell an analyst the
# outcome. Raised by #233, which found several of these passing through.
ANSWER_BEARING = (
    "the correct outcome",
    "the correct answer",
    "correct answer is",
    "expected abstention",
    "should identify",
    "the cause is ",
    "points to the",
)


def check_recoverable_ratios(documents, errors: list[str]) -> None:
    """Reject public prose that pairs a magnitude with its share of a reference value.

    Removing the structured `share_of_estimand` key was not sufficient. #226 found the
    same ratio in the uncertainty prose: a magnitude of 1.86e-05 g/L described as 0.5
    percent of the effect recovers the hidden effect to within 1.85 percent, because the
    magnitude divided by the share *is* the estimand.

    Every percentage in a public string is therefore divided into every magnitude the
    same projection publishes, and the quotient is compared against the reference values.
    This catches the pairing wherever it appears, rather than relying on a key whitelist
    or on spotting the phrase.
    """
    references = documents["references.yaml"]["references"]
    values = {r["id"]: float(r["value"]) for r in references if "value" in r}
    if not values:
        return

    percentages = re.compile(r"([0-9]+(?:\.[0-9]+)?)\s*(?:percent|per cent|%)")

    def strings(node, path):
        if isinstance(node, dict):
            for key, value in node.items():
                yield from strings(value, f"{path}.{key}")
        elif isinstance(node, list):
            for index, value in enumerate(node):
                yield from strings(value, f"{path}[{index}]")
        elif isinstance(node, str):
            yield path, node

    def magnitudes_in(node):
        """Every published magnitude, wherever it sits in the object."""
        if isinstance(node, dict):
            for key, value in node.items():
                if key == "magnitude" and isinstance(value, (int, float)):
                    yield float(value)
                else:
                    yield from magnitudes_in(value)
        elif isinstance(node, list):
            for value in node:
                yield from magnitudes_in(value)

    def audit(projection, label):
        magnitudes = sorted(set(magnitudes_in(projection)))
        if not magnitudes:
            return
        for path, text in strings(projection, label):
            for share in percentages.findall(text):
                fraction = float(share) / 100.0
                if not fraction:
                    continue
                for magnitude in magnitudes:
                    implied = magnitude / fraction
                    for name, value in values.items():
                        if value and abs(implied - value) <= 0.05 * abs(value):
                            errors.append(
                                f"{label}: {path} states {share} percent, which with a "
                                f"published magnitude of {magnitude:g} recovers "
                                f"{name}'s value to within "
                                f"{abs(implied - value) / abs(value):.1%}; keep a share "
                                "of the estimand in restricted evidence only"
                            )

    audit(public_projection(documents["templates.yaml"], documents["references.yaml"]),
          "public projection")
    # #226 asked for the complete serialized objects, so the prototype's public summary
    # is audited on the same terms rather than only the contract projection.
    try:
        import validate_prototype

        audit(validate_prototype.public_summary(), "prototype public summary")
    except Exception:  # pragma: no cover - the prototype validator reports its own faults
        pass


def check_withheld_rows(documents, errors: list[str]) -> None:
    """Each declared row withholding must describe the dataset it is bound to.

    `withhold_rows` is deliberately tolerant at runtime, because a caller may pass rows
    from which the population has already been removed. The declaration is therefore
    checked here, once, against the bound dataset: a mistyped column or value would
    otherwise withhold nothing and the context would silently carry the population it
    claims to withhold, which is the defect #228 found.
    """
    for binding in documents["templates.yaml"]["bindings"]:
        declaration = binding.get("withheld_rows")
        if not declaration:
            continue
        if binding["design_status"] == "protocol-only":
            continue
        import run_template_pilot as pilot

        rows = pilot.read_rows(binding["dataset_ref"])
        column, values = declaration["column"], set(declaration["values"])
        if any(column not in row for row in rows):
            errors.append(
                f"{binding['id']}: withheld_rows names column {column!r}, which the "
                "bound dataset does not have"
            )
            continue
        withheld = [row for row in rows if row[column] in values]
        if not withheld:
            errors.append(
                f"{binding['id']}: withheld_rows on {column!r} matches no row of the "
                f"bound dataset, so nothing is withheld; values are {sorted(values)}"
            )
        if len(withheld) == len(rows):
            errors.append(
                f"{binding['id']}: withheld_rows on {column!r} matches every row"
            )
        # The rationale is projected, so it must not give the answer away.
        reference = index_by_id(documents["references.yaml"]["references"]).get(
            binding["reference"], {})
        label = reference.get("label")
        if label and label in declaration["rationale"]:
            errors.append(
                f"{binding['id']}: withheld_rows rationale names the reference answer"
            )


def check_projection_prose(documents, errors: list[str]) -> None:
    """Scan every projected string for content that gives the answer away.

    Three classes, because withholding the `evidence` and `agreement` keys is not
    sufficient on its own:

    * a reference value rendered into prose at any reasonable precision;
    * a categorical answer appearing outside the admitted candidate set;
    * a phrase that states the expected outcome of a context.

    Also checks that a candidate set is ordered independently of the answer. The answer
    being the first element every time is a positional tell, which no amount of
    withholding elsewhere repairs.
    """
    projection = public_projection(documents["templates.yaml"], documents["references.yaml"])
    references = documents["references.yaml"]["references"]

    def walk(node, path="projection"):
        if isinstance(node, dict):
            for key, value in node.items():
                yield from walk(value, f"{path}.{key}")
        elif isinstance(node, list):
            for index, value in enumerate(node):
                yield from walk(value, f"{path}[{index}]")
        elif isinstance(node, str):
            yield path, node

    strings = list(walk(projection))

    for path, text in strings:
        lowered = " ".join(text.lower().split())
        for phrase in ANSWER_BEARING:
            if phrase in lowered:
                errors.append(
                    f"public projection: {path} states the expected outcome "
                    f"({phrase!r}); projected prose may describe mechanics and limits, "
                    "not the answer"
                )
                break

    for reference in references:
        if "value" in reference:
            renderings = {
                f"{reference['value']:g}", f"{reference['value']}",
                f"{reference['value']:.6g}",
            }
            for rendering in renderings:
                if len(rendering) < 3:
                    continue
                for path, text in strings:
                    # The catalog version string is not a disclosure.
                    if path.endswith("catalog_version"):
                        continue
                    if rendering in text:
                        errors.append(
                            f"public projection: {path} contains {reference['id']}'s "
                            f"reference value {rendering!r}"
                        )
                        break
        if "label" in reference:
            label = reference["label"]
            for path, text in strings:
                if label in text and ".candidates[" not in path:
                    errors.append(
                        f"public projection: {path} names {reference['id']}'s answer "
                        f"{label!r} outside the admitted candidate set"
                    )
                    break
            candidates = reference.get("candidates") or []
            if candidates and list(candidates) != sorted(candidates):
                errors.append(
                    f"{reference['id']}: candidates are not in a canonical order, so "
                    "their position can reveal the answer"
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

    allowed_reference_keys = set(PUBLIC_REFERENCE_FIELDS) | {
        "properties", "split_policy", "corroboration", "numerical_uncertainty"
    }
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
        for item in entry.get("corroboration", []):
            extra_corr = sorted(set(item) - set(PUBLIC_CORROBORATION_FIELDS))
            if extra_corr:
                errors.append(
                    f"public projection: {entry['id']} corroboration carries "
                    f"non-whitelisted field(s) {extra_corr}"
                )
        extra_unc = sorted(
            set(entry.get("numerical_uncertainty", {})) - set(PUBLIC_UNCERTAINTY_FIELDS)
        )
        if extra_unc:
            errors.append(
                f"public projection: {entry['id']} numerical uncertainty carries "
                f"non-whitelisted field(s) {extra_unc}"
            )
        split_extra = sorted(set(entry["split_policy"]) - set(PUBLIC_SPLIT_FIELDS))
        if split_extra:
            errors.append(
                f"public projection: {entry['id']} split policy carries non-whitelisted "
                f"field(s) {split_extra}"
            )

    # basis is published, so a basis that merely restates evidence would make the
    # public/restricted distinction vacuous. Enforced rather than left to authoring care.
    for reference in documents["references.yaml"]["references"]:
        for name, prop in reference["properties"].items():
            if "basis" not in prop:
                continue
            if " ".join(prop["basis"].split()) == " ".join(prop["evidence"].split()):
                errors.append(
                    f"{reference['id']}.{name}: basis restates evidence verbatim, which "
                    "defeats the public-safe/restricted distinction"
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
        check_authoritative_properties(documents, errors)
        check_units_against_catalog(documents, errors)
        check_qualification_linkage(documents, errors)
        check_zones(documents, errors)
        check_cross_references(documents, errors)
        check_template_split_kinds(documents, errors)
        check_isolation(documents, errors)
        check_unsupported_linkage(documents, errors)
        check_coverage(documents, errors)
        check_public_projection(documents, errors)
        check_projection_prose(documents, errors)
        check_withheld_rows(documents, errors)
        check_recoverable_ratios(documents, errors)

    if errors:
        print(f"{len(errors)} problem(s) in the joint evaluation contract:")
        for problem in errors:
            print(f"  - {problem}")
        return 1

    templates_doc = documents["templates.yaml"]
    references_doc = documents["references.yaml"]
    summary = coverage_summary(templates_doc)
    executable = sum(1 for t in templates_doc["templates"] if "implementation" in t)
    # Counted by kind. Folding a rubric refusal into the non-identifiable total reports
    # the stronger claim for a case that does not make it (#226).
    non_identifiable = sum(
        1 for r in references_doc["references"]
        if r.get("insufficiency_kind") == "non_identifiable"
    )
    rubric_insufficient = sum(
        1 for r in references_doc["references"]
        if r.get("insufficiency_kind") == "rubric_insufficient"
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
        f"{len(references_doc['families'])} families; not identifiable from "
        f"permitted data: "
        f"{non_identifiable}; refused by the declared rubric: {rubric_insufficient}; "
        f"unsupported combinations: {len(references_doc.get('unsupported', []))}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
