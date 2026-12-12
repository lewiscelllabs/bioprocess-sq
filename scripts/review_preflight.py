"""Read-only findings for scoped, distributable scientific review packets."""

import json
import re

from jsonschema import Draft202012Validator

from propose_question import CandidateIndex
from sqi_comparison import RULES as SQI_RULES, sibling_comparisons, unspecified


TOOL = {"name": "scientific-review-preflight", "version": 1}
MODEL_OBJECTIVES = {"prediction", "forecasting", "transfer"}
COMPARATIVE_OBJECTIVES = {"comparison", "explanation"}
BIOLOGICAL_UNITS = r"(?:run|batch|clone|lot|donor|site|reactor|study|campaign)s?"
GROUP_SPLIT = rf"\b(?:group(?:ed)?|disjoint|leave[- ]one[- ]{BIOLOGICAL_UNITS}[- ]out)\b"
ROW_SPLIT = r"\b(?:row[- ]level|random(?:ly)? (?:split )?(?:rows|time[ -]?points|measurements))\b"
CUTOFF = r"\b(?:cutoff|cut-off|forecast origin|declared origin|as of|available at (?:the )?origin)\b"
POST_ORIGIN_INPUT = r"\b(?:features?|inputs?) (?:include|use|from) (?:post[- ]origin|future|all time points)\b"


def normalized(value):
    return "".join(str(value).casefold().split()).replace("μ", "µ").replace("−", "-")


def finding(queue_id, record_id, rule, category, evidence, action, uncertainty="review-required"):
    return {
        "id": queue_id, "record_id": record_id, "rule": rule, "category": category,
        "severity": {"structural": "error", "scientific": "review", "execution": "warning"}[category],
        "evidence": evidence, "uncertainty": uncertainty, "suggested_action": action, "tool": TOOL,
    }


def schema_findings(emit, record, validator):
    for error in validator.iter_errors(record):
        # Error messages can echo complete records. Export only schema locations and keywords.
        emit("catalog-schema", "structural",
             {"field": ".".join(map(str, error.absolute_path)), "keyword": error.validator},
             "Correct the record against the catalog schema.", "deterministic")


def question_findings(emit, question, related, candidates, excluded):
    signature = question["signature"]
    if signature.get("objective_id") != question["objective_id"]:
        emit("signature-objective", "structural", {"fields": ["objective_id", "signature.objective_id"]},
             "Reconcile the classified objective and signature.", "deterministic")
    if unspecified(signature.get("target_or_estimand")):
        emit("signature-target", "scientific", {"field": "signature.target_or_estimand"},
             "Specify the endpoint or estimand.")
    recorded_ids = set()
    for item in related:
        other = item["question"]["id"]
        recorded_ids.add(other)
        assessment = item["assessment"]
        human = assessment.get("human_decision")
        unresolved = isinstance(human, dict) and human.get("relation") in {"deferred", "disputed"}
        if unresolved or (assessment["relation"] != "distinct" and not human):
            emit("recorded-overlap", "scientific", {"candidate_id": other, "relation": assessment["relation"],
                 "field": "related_questions"}, "Compare the pinned signatures and adjudicate the relation.")
    for other, score in candidates.rank(question["question"], limit=3,
                                         exclude=excluded | recorded_ids | {question["id"]}):
        # Cross-objective matches can still overlap. Require the same target or
        # strong lexical similarity; retrieval alone cannot establish equivalence.
        same_target = normalized(signature.get("target_or_estimand")) == normalized(
            other["signature"].get("target_or_estimand")
        )
        if score >= 0.85 or (same_target and score >= 0.55):
            emit("similar-question", "scientific", {"candidate_id": other["id"], "score": round(score, 4),
                 "same_normalized_target": same_target}, "Compare the estimand, unit, timing and evidence standard.",
                 "lexical-candidate")


def evaluation_findings(emit, instance, evaluation, execution, row):
    bindings = instance.get("bindings") or {}
    objective = row["objective_id"]
    for field, expected in (("scientific_objective", objective), ("domain_ids", row["domain_ids"])):
        if field in bindings:
            actual = bindings[field]
            matches = (sorted(map(str, actual)) == sorted(expected)
                       if field == "domain_ids" and isinstance(actual, list) else actual == expected)
            if not matches:
                emit("binding-classification", "scientific", {"field": f"bindings.{field}"},
                     "Check the binding against the parent classification.")

    missing = [field for field in ("eligibility", "analysis_plan", "expected_output", "metric", "acceptance_criterion")
               if unspecified(evaluation.get(field))]
    if missing:
        emit("evaluation-gaps", "scientific", {"evaluation_id": evaluation["id"], "fields": missing},
             "State the eligibility, analysis, endpoint, metric and acceptance criterion as applicable.")

    inputs = ("target", "endpoint", "target_task")
    if all(unspecified(bindings.get(key)) for key in inputs):
        emit("endpoint-binding", "scientific", {"fields": [f"bindings.{key}" for key in inputs]},
             "Confirm where the endpoint is defined and bind it explicitly when needed.", "free-text-may-supply")
    unit_fields = ("unit", "endpoint_unit", "target_unit")
    explicit_unit = any(field in bindings for field in unit_fields)
    if explicit_unit and all(unspecified(bindings.get(field)) for field in unit_fields):
        emit("endpoint-unit", "scientific", {"fields": list(unit_fields)},
             "Confirm the endpoint unit or explicitly document a unitless endpoint.")
    if objective in COMPARATIVE_OBJECTIVES and "comparator" in bindings and unspecified(bindings["comparator"]):
        emit("comparator-binding", "scientific", {"field": "bindings.comparator"},
             "Define the baseline, control, or paired comparator.")
    for left, right, label in (("unit", "endpoint_unit", "unit"), ("unit", "target_unit", "unit"), ("target", "endpoint", "endpoint"),
                               ("origin", "information_cutoff", "timing"),
                               ("control", "comparator", "comparator")):
        values = [bindings.get(left), bindings.get(right)]
        if not any(unspecified(value) for value in values) and normalized(values[0]) != normalized(values[1]):
            emit(f"binding-{label}-consistency", "scientific", {"fields": [f"bindings.{left}", f"bindings.{right}"]},
                 f"Check whether the two {label} declarations refer to the same quantity or role.")

    if objective in MODEL_OBJECTIVES:
        split = str(evaluation.get("split_policy") or "")
        plan = str(evaluation.get("analysis_plan") or "")
        if unspecified(split) or re.search(ROW_SPLIT, split, re.I) or not re.search(GROUP_SPLIT, split + " " + plan, re.I):
            emit("independent-unit-split", "scientific", {"evaluation_id": evaluation["id"],
                 "fields": ["split_policy", "analysis_plan"]},
                 "Check held-out independent units and fit preprocessing and tuning on training units only.",
                 "possible-leakage")
        if objective == "forecasting" and (not re.search(CUTOFF, split + " " + plan, re.I)
                                             or re.search(POST_ORIGIN_INPUT, plan, re.I)):
            emit("forecast-cutoff", "scientific", {"evaluation_id": evaluation["id"],
                 "fields": ["split_policy", "analysis_plan"]},
                 "Declare the information cutoff and check that all features are available at that time.",
                 "possible-leakage")
        origin, horizon = bindings.get("origin_day"), bindings.get("target_day")
        if objective == "forecasting" and all(type(value) in (int, float) for value in (origin, horizon)) and horizon <= origin:
            emit("forecast-target-order", "scientific", {"fields": ["bindings.origin_day", "bindings.target_day"]},
                 "Check that the target day follows the forecast origin on the same time scale.")
    if objective in COMPARATIVE_OBJECTIVES and "comparator" not in bindings and all(
            unspecified(bindings.get(field)) for field in ("comparator", "control", "baseline")):
        emit("comparator-assumption", "scientific", {"evaluation_id": evaluation["id"],
             "fields": ["bindings", "eligibility", "analysis_plan"]},
             "Confirm the comparator and matching assumptions in the protocol.", "free-text-may-supply")

    if evaluation["execution_status"] == "executed-synthetic":
        fields = ("dataset_ref", "oracle", "tolerance", "acceptance_criterion", "runner")
        absent = [field for field in fields if unspecified(evaluation.get(field))]
        if absent:
            emit("synthetic-evidence-inputs", "execution", {"evaluation_id": evaluation["id"], "fields": absent},
                 "Check the fixture, independent reference answer, acceptance criterion and runner.")
    elif evaluation.get("oracle") is not None or evaluation.get("dataset_ref") is not None:
        emit("planned-evidence-conflict", "structural", {"evaluation_id": evaluation["id"],
             "fields": ["execution_status", "oracle", "dataset_ref"]},
             "Reconcile planned evidence fields with the catalog validator.", "deterministic")

    if execution in {"missing", "unverified", "verified-fail", "withheld"}:
        emit(f"execution-{execution}", "execution", {"evaluation_id": evaluation["id"], "status": execution},
             "Inspect fixture, reference answer, criterion and recorded runner provenance as authorized.",
             "verified-result-failure" if execution == "verified-fail" else "evidence-limited")


def collect(review, catalog, schema_dir):
    """Evaluate only queue subjects and context that the packet may disclose."""
    validators = {}
    for name in ("questions", "instances", "evaluations"):
        schema = json.loads((schema_dir / f"{name}.schema.json").read_text(encoding="utf-8"))
        validators[name] = Draft202012Validator(schema["properties"][name]["items"])
    candidates = CandidateIndex(catalog["questions"].values())
    excluded = {item["id"] for item in review["session"]["scope"]["exclude"]}
    findings = []
    for row in review["queue"]:
        queue_id = row["id"]
        packet = review["packets"][queue_id]["catalog_records"]
        question = packet["question"]

        def emit(record_id, rule, category, evidence, action, uncertainty="review-required"):
            findings.append(finding(queue_id, record_id, rule, category, evidence, action, uncertainty))

        if row["kind"] == "SQ":
            def emit_question(*args):
                emit(queue_id, *args)

            schema_findings(emit_question, question, validators["questions"])
            question_findings(emit_question, question, packet["related_questions"], candidates, excluded)
            for pattern in packet["patterns"]:
                if pattern["objective_id"] != row["objective_id"]:
                    emit_question("pattern-objective", "structural", {"pattern_id": pattern["id"]},
                                  "Reconcile the pattern and classified objective.", "deterministic")
        visible = [item for item in packet["instances"] if item["execution"]["status"] != "withheld"]
        visible_evaluations = {item["evaluation"]["id"]: catalog["evaluations"][item["evaluation"]["id"]]
                               for item in visible}
        for record_id, rule, evidence in sibling_comparisons(
                (item["instance"] for item in visible), visible_evaluations):
            if rule != "sqi-binding-differences":
                emit(record_id, rule, "scientific", evidence, SQI_RULES[rule])

        for item in packet["instances"]:
            instance = item["instance"]
            status = item["execution"]["status"]

            def emit_instance(*args):
                emit(instance["id"], *args)

            if status == "withheld":
                emit_instance("execution-withheld", "execution", {"status": status},
                              "Consult the evidence only within its authorized access boundary.", "evidence-limited")
                continue
            evaluation = catalog["evaluations"][item["evaluation"]["id"]]
            schema_findings(emit_instance, instance, validators["instances"])
            schema_findings(emit_instance, evaluation, validators["evaluations"])
            parent = catalog["questions"][row["question_id"]]
            if set(instance["pattern_ids"]) - set(parent["pattern_ids"]):
                emit_instance("binding-parent-pattern", "structural", {"field": "pattern_ids"},
                              "Use a pattern linked to the parent or review the parent assignment.", "deterministic")
            if (instance["design_status"] == "executable-fixture") != (evaluation["execution_status"] == "executed-synthetic"):
                emit_instance("execution-design-status", "structural", {"fields": ["design_status", "execution_status"]},
                              "Reconcile the instance design with the documented evaluation execution.", "deterministic")
            evaluation_findings(emit_instance, instance, evaluation, status, row)
    return findings


def packet_value(packet, pointer):
    """Resolve an evidence pointer only within the already redacted packet."""
    value = packet
    for component in pointer.split("/")[1:]:
        key = component.replace("~1", "/").replace("~0", "~")
        if isinstance(value, dict):
            value = value[key]
        elif isinstance(value, list) and key.isascii() and key.isdecimal():
            value = value[int(key)]
        else:
            raise KeyError(key)
    return value


def import_assessments(review, document, schema_dir):
    schema = json.loads((schema_dir / "review-assessments.schema.json").read_text(encoding="utf-8"))
    error = next(Draft202012Validator(schema).iter_errors(document), None)
    if error:
        location = ".".join(map(str, error.absolute_path)) or "assessments"
        raise ValueError(f"{location}: invalid advisory input ({error.validator})")
    if document["source_sha"] != review["session"]["source_sha"]:
        raise ValueError("Advisory input is stale for this review source SHA")

    seen = set()
    findings = []
    for assessment in document["assessments"]:
        record_id = assessment["record_id"]
        packet = review["packets"].get(record_id)
        if packet is None or any(item["execution"]["status"] == "withheld"
                                 for item in packet["catalog_records"]["instances"]):
            raise ValueError(f"{record_id}: advisory subject outside distributable review scope")
        identity = (record_id, assessment["role"], assessment["model"], assessment.get("candidate_id"))
        if identity in seen:
            raise ValueError(f"{record_id}: duplicate advisory assessment")
        seen.add(identity)
        candidate_id = assessment.get("candidate_id")
        if candidate_id and (not record_id.startswith("SQ-") or candidate_id not in {
            item["question"]["id"] for item in packet["catalog_records"]["related_questions"]
        }):
            raise ValueError(f"{record_id}: advisory candidate absent from the pinned pair context")
        try:
            for pointer in assessment["evidence_fields"]:
                if packet_value(packet, pointer) is None:
                    raise KeyError(pointer)
        except (KeyError, IndexError):
            raise ValueError(f"{record_id}: advisory evidence field unavailable in the packet") from None
        evidence = {"fields": assessment["evidence_fields"], "rationale": assessment["rationale"]}
        if candidate_id:
            evidence.update(candidate_id=candidate_id, relation=assessment["relation"])
        row = finding(record_id, record_id, "imported-advisory", "scientific", evidence,
                      assessment["suggested_action"], assessment["uncertainty"])
        row["assessment"] = {key: assessment[key] for key in ("role", "model", "limitations")}
        findings.append(row)
    return findings
