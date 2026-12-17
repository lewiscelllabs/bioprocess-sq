"""Read-only projection of advisory compositions; no analysis or new registry."""
from hashlib import sha256
import json
import re

MAPPING = "review/compositions/use-cases.json"
REGISTRY = "review/requirements/registry.json"
SPEC = "review/miaybe-proposal/provisional-specification.json"
PROBE = "papers/VALIDATION.md"
CASES = ("R1", "R2", "R3", "C1", "C2", "C3")
PROPOSALS = {180, *range(182, 194)}


def load(root, path):
    return json.loads((root / path).read_text(encoding="utf-8"))


def digest(root, path):
    return sha256((root / path).read_bytes()).hexdigest()


def requirements(row, registry, roles):
    """Project the registry, keeping alternate routes disjunctive."""
    refinement = row.get("refinement", {})
    slots = {key: "core" for key in (*row["core"], *refinement.get("add", []))}
    for key in refinement.get("conditional", {}):
        slots.setdefault(key, "conditional")
    for rule, condition in row["conditions"].items():
        for key in registry["condition_rules"][rule]["slots"]:
            if condition["status"] == "indicated":
                if slots.get(key) != "core":
                    slots[key] = "conditional"
            else:
                slots.setdefault(key, "unknown-applicability")
    for key in refinement.get("remove", []):
        slots.pop(key, None)
    return [
        {"role": role, "kind": kind, "grain": registry["elements"][role]["grain"],
         "miaybe": roles.get(role), "information": "unknown"}
        for role, kind in sorted(slots.items())
    ]


def project_result(envelope, sqi, evaluation):
    """Only consume #284 result envelopes supplied by the trusted #287 adapter.

    Not a validator of caller claims, nor a file importer. No reference values,
    canonical rows, predictor/target values, free-form gap prose or source IDs.
    #287 must authenticate provenance and apply its disclosure policy first.
    """
    if (envelope.get("contract_version") != "0.1.0" or envelope.get("sqi") != sqi
            or envelope.get("stage") not in ("validation", "execution")):
        raise ValueError("Incompatible MIAYBE result envelope")
    stage, status = envelope["stage"], envelope.get("status")
    if status not in (("ready", "abstained", "rejected") if stage == "validation"
                      else ("answered", "abstained", "rejected")):
        raise ValueError("Incompatible MIAYBE result status")
    verification = envelope.get("verification", {})
    matched = (stage == "execution" and status == "answered"
               and verification.get("status") == "matched"
               and verification.get("evaluation") == evaluation
               and envelope.get("result") is not None)
    dispositions = {}
    reported = {}
    for item in envelope.get("validation", {}).get("claims", []):
        if item.get("evidence") not in ("source-binding-checked", "unresolved-source",
                                        "registered-use-context"):
            continue
        role = item.get("claim", {}).get("proposal_id")
        disp = item.get("disposition")
        if role and disp in ("candidate-satisfied", "unresolved-value", "unresolved-evidence",
                             "unresolved-applicability", "not-applicable", "rejected-evidence",
                             "invalid", "manual-fallback-unjustified", "unresolved-alternatives"):
            counts = dispositions.setdefault(role, {})
            counts[disp] = counts.get(disp, 0) + 1
            state = item["claim"].get("status")
            if state in ("provided", "unknown", "unavailable", "withheld", "not-applicable"):
                states = reported.setdefault(role, {})
                states[state] = states.get(state, 0) + 1
    allowed = {"missing-information", "missing-measurement", "semantic-or-structural",
               "scientific-eligibility", "scientific-verification"}
    return {"stage": stage, "status": status, "independent_recovery": matched,
            "role_dispositions": dispositions, "reported_states": reported,
            "gap_classes": sorted({g["classification"] for g in envelope.get("validation", {}).get("gaps", [])
                                   if g.get("classification") in allowed})}


def build_compositions(root, capture, index, *, results=None, accepted_aggregates=None):
    """Join existing safe Explorer evidence; optional trusted #287 envelopes by SQI.

    This branch contains no #286 result artifact. Absent evidence remains absent;
    even a recovered child never establishes a composite answer.
    """
    mapping = load(root, MAPPING)
    probe = (root / PROBE).read_text(encoding="utf-8")
    if mapping["source"]["sha256"] != digest(root, PROBE):
        raise ValueError("Composition probe revision changed; review mapping")
    if mapping["version"] != "0.1.0" or mapping["status"] != "advisory-curated-not-exhaustive":
        raise ValueError("Unknown composition version/status")
    if tuple(c["id"] for c in mapping["use_cases"]) != CASES:
        raise ValueError("Expected exactly six probe compositions")
    original_ids = set(re.findall(r"SQ-\d{4}", probe.split("### 4.3")[1].split("### 4.4")[0]))
    registry = load(root, REGISTRY)
    roles = {e["role"]: e["id"] for e in capture["elements"]}
    questions = {q["id"]: q for q in index["questions"]}
    benchmarks = index["benchmark"]
    entries = {e["instance_id"]: e for e in benchmarks["evaluations"]}
    designs = {d["sqi_id"]: d for d in (benchmarks.get("shared_study_plan") or {}).get("mappings", [])}
    results = results or {}
    accepted_aggregates = accepted_aggregates or {}
    proposal_ids = set()
    for case in mapping["use_cases"]:
        expected = re.search(r"\*\*" + case["id"] + r"\.\*\* (.*?)(?=\n\n)", probe, re.S)
        if not expected or case["question"] != " ".join(expected.group(1).split()):
            raise ValueError("Composition question does not match probe")
        ids = [c["sq"] for c in case["constituents"]]
        if not ids or len(set(ids)) != len(ids) or not set(ids) <= original_ids:
            raise ValueError("Invalid or duplicate constituent SQ")
        for link in case["constituents"]:
            sq, sqi = link["sq"], link["sqi"]
            q, b, r = questions[sq], entries[sqi], registry["instances"][sqi]
            evaluation = b["evaluation"]["id"]
            if b["question_id"] != sq or r["sq_id"] != sq or r["eval_id"] != evaluation or not link["scope"]:
                raise ValueError("SQ/SQI/EVAL mapping mismatch")
            historical = (b.get("result") or {}).get("status")
            dataset = benchmarks["datasets"].get(b["dataset_id"]) or {}
            # Status only; links drill into the existing allowlisted benchmark view.
            pilot = (benchmarks.get("execution_pilot") or {}).get("by_evaluation", {}).get(evaluation, [])
            actual = [project_result(e, sqi, evaluation) for e in results.get(sqi, [])]
            actual += accepted_aggregates.get(sqi, [])
            design = designs.get(sqi, {})
            link.update({
                "question": q["question"], "patterns": q["pattern_ids"], "evaluation": evaluation,
                "instance": b["question"], "requirements": requirements(r, registry, roles),
                "alternatives": r.get("alternatives"), "registry_gaps": r["gaps"],
                "evidence": {"dataset_available": bool(dataset.get("available") and dataset.get("distribution") == "public"),
                             "historical_status": historical, "plan_status": b["evaluation"]["execution_status"],
                             "pilot_statuses": sorted({p["status"] for p in pilot}),
                             "design_status": design.get("mapping_status"), "design_gap": design.get("unsupported_condition"),
                             "miaybe_results": actual},
            })
        for edge in case["dependencies"]:
            if edge["from"] not in ids or edge["to"] not in ids or edge["from"] == edge["to"] or not edge["reason"]:
                raise ValueError("Invalid scientific dependency")
        issues = {gap["issue"] for gap in case["proposals"]}
        if len(issues) != len(case["proposals"]):
            raise ValueError("Duplicate proposal")
        for edge in case["proposal_dependencies"]:
            if edge["from"] not in issues or edge["to"] not in issues or not edge["reason"]:
                raise ValueError("Invalid proposal dependency")
        for gap in case["proposals"]:
            proposal_ids.add(gap["issue"])
            expected_kind = {192: "proposed-sqi", 193: "pattern-feedback"}.get(gap["issue"], "proposed-sq")
            if gap["kind"] != expected_kind:
                raise ValueError("Invalid proposal kind")
            if gap["pattern"] not in index["patterns"] or not gap["gap"]:
                raise ValueError("Invalid proposal link")
    if proposal_ids != PROPOSALS:
        raise ValueError("Missing or unknown proposal link")
    mapping["pins"] = {p: digest(root, p) for p in (MAPPING, PROBE, REGISTRY, SPEC,
                        "catalog/questions.yaml", "catalog/instances.yaml", "catalog/evaluations.yaml")}
    return mapping
