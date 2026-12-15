"""Build the provisional #34 registry from pinned catalog intent."""
import argparse
import csv
import hashlib
import json
import re
from collections import defaultdict
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "review/requirements"
SOURCE_FILES = (
    "alternatives.yaml", "audit-comparison.tsv", "audit.tsv", "elements.tsv",
    "modifiers.yaml", "refinements.yaml", "registry.schema.json", "templates.tsv",
)
PINNED_LAYERS = ("questions", "instances", "evaluations", "patterns", "objectives")
EVIDENCE = {
    "analytically-derived": "Reasoned from the declared scientific intent and design.",
    "computationally-verified": "The cited requirement claim was checked by a scoped computational test.",
    "synthetic-ablation-supported": "A cited controlled intervention tested this information under declared conditions.",
    "mechanism-represented": "An archetype represents the mechanism; transfer to this claim is inferred.",
}
# Field-scale candidates can be counted directly. The other entries are
# scientific roles that still need concrete bindings before field mapping.
FIELD_PROXIES = {
    "measurement-unit", "sample-time", "time-origin", "method-id", "comparison-group",
    "clone-id", "material-lot-id", "recipe-id", "site-id", "culture-mode", "scale",
    "unit-id", "release-time", "event-status", "follow-up-time", "condition-id",
}


def read_yaml(path):
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def read_table(name, key):
    with (DATA / name).open(encoding="utf-8", newline="") as stream:
        return index(csv.DictReader(stream, delimiter="\t"), key)


def index(rows, key="id"):
    indexed = {}
    for row in rows:
        identifier = row[key]
        if not identifier or identifier in indexed:
            raise ValueError(f"Invalid or duplicate {key}: {identifier}")
        indexed[identifier] = row
    return indexed


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_catalog(root, pin):
    required_paths = {f"catalog/{layer}.yaml" for layer in PINNED_LAYERS}
    if set(pin["sha256"]) != required_paths | {"review/pair_assessments.yaml"}:
        raise ValueError("Incomplete or unexpected frozen input boundary")
    for path, checksum in pin["sha256"].items():
        if digest(root / path) != checksum:
            raise ValueError(f"Frozen input changed: {path}. Use the pinned checkout.")
    layers = {
        layer: index(read_yaml(root / f"catalog/{layer}.yaml")[layer])
        for layer in PINNED_LAYERS
    }
    if {name: len(rows) for name, rows in layers.items()} != pin["counts"]:
        raise ValueError("Frozen catalog denominator changed")
    return layers


def source_text(question, instance, evaluation):
    texts = {"SQ.question": question["question"], "SQI.question": instance["question"]}
    for key, value in question["signature"].items():
        if value is not None and key != "signature_status":
            texts[f"SQ.signature.{key}"] = str(value)
    for key, value in instance["bindings"].items():
        texts[f"SQI.bindings.{key}"] = str(value)
    for key in ("eligibility", "analysis_plan", "expected_output", "metric",
                "acceptance_criterion", "split_policy"):
        value = evaluation[key]
        if key == "acceptance_criterion" and evaluation["execution_status"] == "executed-synthetic":
            # Literal fixture answers are irrelevant to what information is needed.
            continue
        if not isinstance(value, str):
            continue
        if key == "metric" and value.startswith("Task-specific criterion below"):
            continue
        if key == "expected_output":
            value = value.split("with units, eligible denominator")[0]
        texts[f"EVAL.{key}"] = value.split(
            "Not applicable unless the stated analysis involves learned parameters;"
        )[0]
    return texts


def sample_ids(instances, questions, evaluations):
    strata = defaultdict(list)
    for row in instances.values():
        objective = questions[row["question_id"]]["objective_id"]
        strata[objective].append(row)
    selected = []
    for rows in strata.values():
        ordered = sorted(rows, key=lambda row: hashlib.sha256(
            f"issue-34-v1/{row['id']}".encode()
        ).hexdigest())
        chosen = []
        fixture = next((row for row in ordered
                        if evaluations[row["evaluation_id"]]["execution_status"] == "executed-synthetic"), None)
        if fixture:
            chosen.append(fixture)
        patterns = {tuple(row["pattern_ids"]) for row in chosen}
        for row in ordered:
            pattern = tuple(row["pattern_ids"])
            if pattern not in patterns and len(chosen) < 4:
                chosen.append(row)
                patterns.add(pattern)
        for row in ordered:
            if len(chosen) < 4 and row["question_id"] not in {item["question_id"] for item in chosen}:
                chosen.append(row)
        if len(chosen) != 4:
            raise ValueError("Could not select four SQIs for an objective")
        selected.extend(row["id"] for row in chosen)
    return set(selected)


def instantiate(question, instance, evaluation, templates, rules, alternatives, refinements):
    patterns = instance["pattern_ids"]
    core = set().union(*(templates[pid]["core_slots"] for pid in patterns))
    texts = source_text(question, instance, evaluation)
    applicability = {}
    gaps = ["Confirm exact quantities, method compatibility and completeness against the cited scientific intent."]
    for rule in rules.values():
        applicable_patterns = rule.get("patterns")
        if applicable_patterns and not (set(patterns) & set(applicable_patterns)):
            continue
        matches = [path for path, value in texts.items() if rule["cue_regex"].search(value)]
        if matches:
            applicability[rule["id"]] = {"status": "indicated", "sources": matches}
        elif applicable_patterns:
            applicability[rule["id"]] = {"status": "unknown", "sources": []}
    unbound_signature = sorted(
        key for key, value in question["signature"].items() if value is None
    )
    candidate = {
        "id": instance["id"], "sq_id": question["id"], "eval_id": evaluation["id"],
        "pattern_ids": patterns, "evidence": "analytically-derived", "human_review": "pending",
        "status": "provisional",
        "intent_refs": ["SQ.signature", "SQI.bindings", "EVAL.eligibility",
                        "EVAL.analysis_plan", "EVAL.split_policy"],
        "unbound_canonical_signature": unbound_signature,
        "core": sorted(core), "conditions": applicability, "gaps": gaps,
    }
    if alternatives:
        if alternatives["replaces"] not in core:
            raise ValueError(f"{instance['id']} has an alternative with no core slot to replace")
        candidate["alternatives"] = alternatives
        core.remove(alternatives["replaces"])
    candidate["core"] = sorted(core)
    if refinements:
        path = f"EVAL.{refinements['source']}"
        if path not in texts:
            raise ValueError(f"Unknown refinement source: {instance['id']} {path}")
        candidate["refinement"] = {**refinements, "source": path}
        if "gap" in refinements:
            gaps.append(refinements["gap"])
    return candidate


def candidate_slots(row, rules):
    """Expand the union of indicated candidate roles for auditing or incidence."""
    refinement = row.get("refinement", {})
    slots = set(row["core"]) | set(refinement.get("add", ()))
    slots.update(refinement.get("conditional", ()))
    for rule_id, decision in row["conditions"].items():
        if decision["status"] == "indicated":
            slots.update(rules[rule_id]["slots"])
    # Includes roles present in a candidate route, without treating the union
    # of those roles as a single set of requirements.
    for route in row.get("alternatives", {}).get("routes", ()):
        slots.update(route["requires"])
        for dependencies in route.get("dependencies", {}).values():
            slots.update(dependencies)
    return slots - set(refinement.get("remove", ()))


def audit_registry(audit, comparison, baseline, revised, rules, questions):
    cases = []
    for identity, original in audit.items():
        checkpoints = set(comparison[identity]["check_slots"].split())
        before = checkpoints - candidate_slots(baseline[identity], rules)
        after = checkpoints - candidate_slots(revised[identity], rules)
        cases.append({
            "sqi_id": identity,
            "objective_id": questions[revised[identity]["sq_id"]]["objective_id"],
            "checkpoints": sorted(checkpoints),
            "missing_before": sorted(before),
            "missing_after": sorted(after),
            "independent_derivation": original["independent_derivation"],
            "discrepancy_or_uncertainty": comparison[identity]["discrepancy_or_uncertainty"],
        })
    return {
        "scope": "Four SQIs per objective; one legacy fixture where available, then distinct patterns, then distinct SQs.",
        "limitations": "Same agent, separate direct derivation pass; purposive and used for revision. Agreement on selected slots is descriptive and does not measure validation or population accuracy.",
        "cases": cases,
        "cases_all_checkpoints_found_before": sum(not case["missing_before"] for case in cases),
        "cases_all_checkpoints_found_after": sum(not case["missing_after"] for case in cases),
        "checkpoints_total": sum(len(case["checkpoints"]) for case in cases),
        "checkpoints_found_before": sum(len(case["checkpoints"]) - len(case["missing_before"]) for case in cases),
        "checkpoints_found_after": sum(len(case["checkpoints"]) - len(case["missing_after"]) for case in cases),
    }


def check_alternatives(alternatives, elements):
    routes = index(alternatives["routes"])
    if len(routes) < 2 or not alternatives["rationale"]:
        raise ValueError("An alternative group needs a rationale and two or more routes")
    for route in routes.values():
        required = route["requires"]
        dependency = route.get("dependencies", {})
        if (not required or len(required) != len(set(required)) or set(required) - elements.keys()
                or not route["when"] or dependency.keys() - set(required)):
            raise ValueError(f"Invalid route {route['id']}")
        for key, parents in dependency.items():
            # V1 keeps route dependencies one level deep.
            if not parents or set(parents) - elements.keys() or set(parents) & dependency.keys():
                raise ValueError(f"Invalid dependency for {key}")


def build_registry(root=ROOT):
    pin = json.loads((DATA / "input-pin.json").read_text(encoding="utf-8"))
    layers = load_catalog(root, pin)
    questions, instances, evaluations = (layers[layer] for layer in ("questions", "instances", "evaluations"))
    elements = read_table("elements.tsv", "id")
    for key, element in elements.items():
        element["figure_role"] = "reporting-field-candidate" if key in FIELD_PROXIES else "information-role"
        element["burden_kind"] = {
            "measurement": "data-generation", "context": "reporting",
            "linkage": "linkage", "derived": "computation",
        }[element["kind"]]
        if element["origin"] == "external":
            element["burden_kind"] = "external-acquisition"
    templates = read_table("templates.tsv", "pattern_id")
    if templates.keys() != layers["patterns"].keys():
        raise ValueError("Template denominator differs from catalog patterns")
    for template in templates.values():
        template["core_slots"] = template["core_slots"].split()
    rules = index(read_yaml(DATA / "modifiers.yaml")["rules"])
    for rule in rules.values():
        rule["cue_regex"] = re.compile(rule["cue"])
        if set(rule.get("patterns", ())) - templates.keys():
            raise ValueError(f"Unknown pattern scope: {rule['id']}")
    alternatives = read_yaml(DATA / "alternatives.yaml")
    changes = read_yaml(DATA / "refinements.yaml")
    if (alternatives.keys() | changes["instances"].keys()) - instances.keys():
        raise ValueError("Case override targets an unknown SQI")
    if changes["pattern_additions"].keys() - templates.keys():
        raise ValueError("Review references unknown patterns")
    for alternative in alternatives.values():
        check_alternatives(alternative, elements)
    for slots in [*(r["slots"] for r in rules.values()), *(t["core_slots"] for t in templates.values()),
                  *changes["pattern_additions"].values()]:
        if not slots or len(slots) != len(set(slots)) or set(slots) - elements.keys():
            raise ValueError(f"Invalid or unknown slots: {slots}")
    revised_templates = {
        key: {**template, "core_slots": sorted(set(template["core_slots"]) |
                                              set(changes["pattern_additions"].get(key, ())))}
        for key, template in templates.items()
    }
    baseline, revised = {}, {}
    sq_index = defaultdict(list)
    for identity, instance in sorted(instances.items()):
        question = questions[instance["question_id"]]
        evaluation = evaluations[instance["evaluation_id"]]
        if evaluation["instance_id"] != identity or not instance["pattern_ids"]:
            raise ValueError(f"Invalid catalog join: {identity}")
        for pattern in instance["pattern_ids"]:
            if layers["patterns"][pattern]["objective_id"] != question["objective_id"]:
                raise ValueError(f"Pattern objective differs: {identity}")
        refinement = changes["instances"].get(identity)
        if refinement:
            affected = set(refinement.get("add", ())) | set(refinement.get("remove", ())) | set(
                refinement.get("conditional", ())
            )
            if affected - elements.keys():
                raise ValueError(f"Unknown refinement slots: {identity}")
        baseline[identity] = instantiate(question, instance, evaluation, templates, rules,
                                         alternatives.get(identity), None)
        revised[identity] = instantiate(question, instance, evaluation, revised_templates, rules,
                                        alternatives.get(identity), refinement)
        sq_index[question["id"]].append(identity)
    if set(sq_index) != questions.keys() or set(row["eval_id"] for row in revised.values()) != evaluations.keys():
        raise ValueError("Registry omitted a frozen SQ or EVAL")
    audit = read_table("audit.tsv", "sqi_id")
    comparison = read_table("audit-comparison.tsv", "sqi_id")
    if audit.keys() != comparison.keys() or audit.keys() != sample_ids(instances, questions, evaluations):
        raise ValueError("Audit differs from frozen stratified selection")
    audit_result = audit_registry(audit, comparison, baseline, revised, rules, questions)
    if any(set(case["checkpoints"]) - elements.keys() for case in audit_result["cases"]):
        raise ValueError("Audit checkpoint refers to an unknown slot")
    public_rules = {key: {k: v for k, v in rule.items() if k != "cue_regex"} for key, rule in rules.items()}
    return {
        "version": "0.1.0", "status": "provisional-candidate", "input_pin": pin,
        "source_sha256": {name: digest(DATA / name) for name in SOURCE_FILES},
        "evidence_classes": EVIDENCE,
        "elements": elements, "templates": revised_templates, "condition_rules": public_rules,
        "canonical_index": dict(sorted(sq_index.items())), "instances": revised,
        "audit": audit_result,
    }


def support_rows(registry):
    """Count provisional participation; conditional and OR contributions stay labeled."""
    sq_support = defaultdict(set)
    sqi_support = defaultdict(set)
    for sqi, row in registry["instances"].items():
        refinement = row.get("refinement", {})
        removed = set(refinement.get("remove", ()))
        base = set(row["core"]) | set(refinement.get("add", ()))
        candidates = candidate_slots(row, registry["condition_rules"])
        for key in candidates:
            if registry["elements"][key]["figure_role"] != "reporting-field-candidate":
                continue
            role = "core" if key in base - removed else "conditional-or-alternative"
            sq_support[key, role].add(row["sq_id"])
            sqi_support[key, role].add(sqi)
    rows = []
    for key in sorted(FIELD_PROXIES):
        core_sq = sq_support[key, "core"]
        conditional_sq = sq_support[key, "conditional-or-alternative"]
        all_sqis = sqi_support[key, "core"] | sqi_support[key, "conditional-or-alternative"]
        rows.append((key, len(core_sq | conditional_sq), len(all_sqis), len(core_sq), len(conditional_sq)))
    return sorted(rows, key=lambda row: (-row[1], row[0]))


def registry_json(registry):
    lines = ["{"]
    for key, value in registry.items():
        if key == "instances":
            lines.append('  "instances": {')
            entries = [f"    {json.dumps(k)}: {json.dumps(v, ensure_ascii=False)}" for k, v in value.items()]
            lines.extend([",\n".join(entries), "  },"])
        else:
            rendered = json.dumps(value, ensure_ascii=False, indent=2).replace("\n", "\n  ")
            lines.append(f"  {json.dumps(key)}: {rendered},")
    lines[-1] = lines[-1][:-1]
    return "\n".join([*lines, "}", ""])


def instance_index(registry):
    explorer = "https://lewiscelllabs.github.io/bioprocess-sq/"
    lines = [
        "# Candidate requirement instances", "",
        "Generated from the frozen catalog and #34 registry inputs.",
        "The counts are provisional slot counts. They include one SQI at a time.",
        "Conditional and alternative slots may overlap, and human review is pending.", "",
        "| SQI | SQ | EVAL | Pattern | Core roles | Added conditional or route roles | Unknown rules |",
        "| --- | --- | --- | --- | ---: | ---: | ---: |",
    ]
    for identity, row in registry["instances"].items():
        refinement = row.get("refinement", {})
        core = (set(row["core"]) | set(refinement.get("add", ()))) - set(refinement.get("remove", ()))
        possible = candidate_slots(row, registry["condition_rules"]) - core
        unknown = sum(applicability["status"] == "unknown" for applicability in row["conditions"].values())
        sq, evaluation = row["sq_id"], row["eval_id"]
        lines.append(
            f"| [{identity}]({explorer}#{identity}) | [{sq}]({explorer}#{sq}) | "
            f"[{evaluation}]({explorer}#benchmark-{evaluation}) | {', '.join(row['pattern_ids'])} | "
            f"{len(core)} | {len(possible)} | {unknown} |"
        )
    return "\n".join([*lines, ""])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    registry = build_registry()
    args.output.mkdir(parents=True, exist_ok=True)
    (args.output / "registry.json").write_text(
        registry_json(registry), encoding="utf-8"
    )
    with (args.output / "candidate-field-support.tsv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream, delimiter="\t", lineterminator="\n")
        writer.writerow(["element_id", "distinct_sq", "sqi_count", "core_sq", "conditional_or_alternative_sq"])
        writer.writerows(support_rows(registry))
    (args.output / "instance-index.md").write_text(instance_index(registry), encoding="utf-8")
    print(f"Generated {len(registry['templates'])} SQP templates, "
          f"{len(registry['canonical_index'])} SQs and {len(registry['instances'])} SQIs "
          f"with {len(registry['audit']['cases'])} direct audit cases.")


if __name__ == "__main__":
    main()
