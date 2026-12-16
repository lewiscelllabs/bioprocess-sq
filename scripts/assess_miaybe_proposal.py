#!/usr/bin/env python3
"""Validate #37 proposal and assess conditional role coverage and illustrative burden.

No new evaluation engine or biological inference. In a full checkout, read pinned
Git objects. --evidence-root supports a verified-byte offline evidence snapshot.
"""
import argparse
from datetime import datetime
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path

import yaml
from jsonschema import Draft202012Validator, FormatChecker

from analyze_companion_figures import (
    analyze, coverage, pinned_bytes, priority_scenarios,
    verified_routes,
)

ROOT = Path(__file__).resolve().parents[1]
PROPOSAL = ROOT / "review/miaybe-proposal"
SCOPES_WITH_UNIT = {"observation", "material-use", "culture-phase"}


def read_json(path):
    return json.loads(path.read_bytes())


def validate_json(value, schema):
    Draft202012Validator(schema, format_checker=FormatChecker()).validate(value)


def load_proposal(path=PROPOSAL):
    spec = read_json(path / "specification.json")
    examples = read_json(path / "examples.json")
    legacy = read_json(path / "legacy-review.json")
    validate_json(spec, read_json(path / "specification.schema.json"))
    validate_json(examples, read_json(path / "examples.schema.json"))
    elements = spec["elements"]
    ids = {e["id"] for e in elements}
    roles = {e["role"] for e in elements}
    if len(ids) != len(elements) or len(roles) != len(elements):
        raise ValueError("Duplicate proposed ID or registry role")
    if len([e for e in elements if e["tier"] == "shortlist"]) != 5:
        raise ValueError("Expect exactly five review-priority roles, not five universal fields")
    for e in elements:
        Draft202012Validator.check_schema(e["value_schema"])
    mappings = legacy["mappings"]
    if ({m["proposal_id"] for m in mappings} != ids or len(mappings) != len(ids)
            or any(m["status"] not in {"partial", "composite/partial", "ambiguous/missing", "deferred"}
                   or not m["rationale"] or (m["status"] == "deferred") != (not m["legacy_ids"])
                   for m in mappings)):
        raise ValueError("Every proposed element requires a comparison disposition")
    return spec, examples["examples"], legacy


def assess_example(case, spec):
    """Check a representative transport of effective information claims.

    Explicit gaps are structurally valid but not satisfied requirements.
    Applicability flags are study/design assertions requiring human review,
    not automatically inferred from the presence/absence of a value.
    """
    by_scope = defaultdict(list)
    elements = {e["id"]: e for e in spec["elements"]}
    for e in elements.values():
        by_scope[e["entity"]].append(e)
    records = {r["id"]: r for r in case["records"]}
    if len(records) != len(case["records"]):
        raise ValueError("Duplicate record ID")
    unit_keys, clocks = set(), {}
    gaps, costs = [], Counter()
    for r in records.values():
        entity, key = r["entity"], r["id"]
        if entity in SCOPES_WITH_UNIT:
            if records.get(r.get("unit_ref"), {}).get("entity") != "experimental-unit":
                raise ValueError(f"{key}: unresolved experimental unit reference")
        elif "unit_ref" in r:
            raise ValueError(f"{key}: inappropriate unit_ref")
        applicable_definitions = by_scope[entity]
        valid_ids = {e["id"] for e in applicable_definitions}
        if not r["elements"].keys() <= valid_ids:
            raise ValueError(f"{key}: element attached at wrong grain or unknown ID")
        flags = {e["required_when"]["flag"] for e in applicable_definitions
                 if "flag" in e["required_when"]}
        if r["context"].keys() != flags:
            raise ValueError(f"{key}: explicit true/false/null required for all applicability flags")
        for e in applicable_definitions:
            id_ = e["id"]
            flag = e["required_when"].get("flag")
            applies = True if flag is None else r["context"][flag]
            item = r["elements"].get(id_)
            if e["role"] == "release-time" and applies is not True:
                # Optional availability evidence may be retained for any observed
                # value; the intended analysis does not change what was recorded.
                # Do not charge a prospective reporting occurrence to retrospective use.
                if item and item["status"] == "provided":
                    validate_json(item["value"], e["value_schema"])
                if applies is False:
                    costs["not_applicable"] += 1
                else:
                    gaps.append({"record": key, "role": e["role"], "reason": "unknown applicability"})
                    costs["unresolved_applicability"] += 1
                continue
            if applies is False:
                if item and item["status"] != "not-applicable":
                    raise ValueError(f"{key}/{id_}: values not permitted for inapplicable condition")
                costs["not_applicable"] += 1
                continue
            if applies is None:
                if item and item["status"] in {"provided", "not-applicable"}:
                    raise ValueError(f"{key}/{id_}: adjudicate unknown applicability first")
                gaps.append({"record": key, "role": e["role"], "reason": "unknown applicability"})
                costs["unresolved_applicability"] += 1
                continue
            costs["applicable_information_occurrences"] += 1
            if item is None and e["role"] == "release-time":
                costs["unmet_information_occurrences"] += 1
                gaps.append({"record": key, "role": e["role"], "reason": "release metadata absent"})
                continue
            if item is None or item["status"] == "not-applicable":
                raise ValueError(f"{key}/{id_}: applicable information needs value or explicit gap")
            if item["status"] != "provided":
                costs["unmet_information_occurrences"] += 1
                gaps.append({"record": key, "role": e["role"], "reason": item["status"]})
                continue
            v = item["value"]
            validate_json(v, e["value_schema"])
            costs[item["provenance"]["mode"]] += 1
            if e["role"] == "unit-id":
                ident = (v["namespace"], v["id"])
                if ident in unit_keys:
                    raise ValueError("Duplicate experimental unit identity")
                unit_keys.add(ident)
            elif e["role"] == "time-origin":
                if v["clock_id"] != key:
                    raise ValueError("Clock record ID must match its resolvable clock ID")
                if v["clock_id"] in clocks:
                    raise ValueError("Duplicate clock ID")
                if v["scope"] == "experimental-unit":
                    if records.get(v.get("unit_ref"), {}).get("entity") != "experimental-unit":
                        raise ValueError("Unit-specific clock needs a valid unit reference")
                elif "unit_ref" in v:
                    raise ValueError("A study-level clock cannot specify an individual unit")
                clocks[v["clock_id"]] = v
            elif e["role"] == "comparison-group":
                if len({g["comparison_id"] for g in v}) != len(v):
                    raise ValueError("Repeated contrast membership for one unit")
            elif e["role"] == "culture-mode" and v["mode"] == "other" and "local_definition" not in v:
                raise ValueError("Other process mode needs a definition")
    # A link to a missing identity/clock is not an established information pathway.
    for r in records.values():
        if r["entity"] in SCOPES_WITH_UNIT:
            parent = records[r["unit_ref"]]
            if parent["elements"]["MIAYBE-P001"]["status"] != "provided":
                gaps.append({"record": r["id"], "role": "unit-id", "reason": "unresolved unit identity"})
        for id_ in ("MIAYBE-P003", "MIAYBE-P007"):
            item = r["elements"].get(id_)
            if not item or item["status"] != "provided":
                continue
            v = item["value"]
            if "clock_id" not in v:
                continue
            origin = clocks.get(v["clock_id"])
            if origin is None:
                # Clock record ID is deliberately the clock's resolvable key in examples.
                if records.get(v["clock_id"], {}).get("entity") != "clock":
                    raise ValueError("Elapsed time references nonexistent clock record")
                gaps.append({"record": r["id"], "role": elements[id_]["role"],
                             "reason": "clock origin unresolved"})
            elif origin["scope"] == "experimental-unit" and origin["unit_ref"] != r.get("unit_ref"):
                raise ValueError("Elapsed time references another unit's clock")
        sample = r["elements"].get("MIAYBE-P003", {})
        release = r["elements"].get("MIAYBE-P007", {})
        if sample.get("status") == release.get("status") == "provided":
            a, b = sample["value"], release["value"]
            if "timestamp" in a and "timestamp" in b:
                if datetime.fromisoformat(b["timestamp"]) < datetime.fromisoformat(a["timestamp"]):
                    raise ValueError("Release time precedes sample time")
            elif "elapsed" in a and "elapsed" in b and a["clock_id"] == b["clock_id"]:
                seconds = {"s": 1, "min": 60, "h": 3600, "d": 86400}
                if b["elapsed"] * seconds[b["unit"]] < a["elapsed"] * seconds[a["unit"]]:
                    raise ValueError("Release time precedes sample time on shared clock")
            elif r["context"].get("prospective_use") is True:
                gaps.append({"record": r["id"], "role": "release-time",
                             "reason": "sample and release clocks need alignment"})
    for mode in ("existing", "automatic", "derived", "manual", "applicable_information_occurrences",
                 "unmet_information_occurrences", "unresolved_applicability", "not_applicable"):
        costs.setdefault(mode, 0)
    # These count effective claims, not minutes, clicks, distinct fields, or measurements.
    costs["all_manual_if_every_provided_occurrence_reentered"] = sum(
        costs[k] for k in ("automatic", "existing", "derived", "manual"))
    return {"id": case["id"], "review": "gaps" if gaps else "complete",
            "gaps": gaps, "claim_counts": dict(costs)}


def verified_input(pin, evidence_root):
    if evidence_root is None:
        return pinned_bytes(pin)
    content = (evidence_root / pin["path"]).read_bytes()
    if sha256(content).hexdigest() != pin["sha256"]:
        raise ValueError(f"Digest mismatch for {pin['path']}")
    return content


def summarize(result):
    return {**{k: len(result[k]) for k in ("sqis", "any_sq", "all_catalog_sq", "all_eligible_sq")},
            "eligible_sqi": result["eligible_sqi"], "eligible_sq": result["eligible_sq"],
            "weighted_fractional": result["weighted_fractional"]}


def assess(spec, examples, legacy, evidence_root=None):
    pins = spec["source_pins"]
    data = {key: verified_input(pin, evidence_root) for key, pin in pins.items()}
    # Do not silently use a changed coverage implementation.
    if sha256((ROOT / pins["figure_analysis"]["path"]).read_bytes()).hexdigest() != pins["figure_analysis"]["sha256"]:
        raise ValueError("Review and re-pin changed #98 analysis before calculating #37 projections")
    registry = json.loads(data["registry"])
    ablation = json.loads(data["ablation"])
    fixture = yaml.safe_load(data["fixture_closeout"])
    if (fixture["registry"]["sha256"] != pins["registry"]["sha256"]
            or fixture["shared_harness"] != {"issue": 36, "status": "replayed", **pins["ablation"]}
            or ablation["inputs"]["registry"]["sha256"] != pins["registry"]["sha256"]):
        raise ValueError("Inconsistent upstream evidence pins")
    canonical, instances = registry["canonical_index"], registry["instances"]
    fields = {k for k, v in registry["elements"].items()
              if v["figure_role"] == "reporting-field-candidate"}
    described = {e["role"] for e in spec["elements"]}
    shortlist = {e["role"] for e in spec["elements"] if e["tier"] == "shortlist"}
    if (described & set(spec["deferred_field_roles"])
            or described | set(spec["deferred_field_roles"]) != fields):
        raise ValueError("Every field-scale role needs one disposition")
    # Upstream accepted absence of admitted complete tested reporting routes.
    evidence = []
    assert not verified_routes(evidence, registry)
    weights = priority_scenarios(None, canonical)
    report = analyze(registry, weights, evidence)
    five = report["curves"]["candidate-projection"]["field-count"]["uniform"]["bundle-heuristic"][5]
    if set(five["fields"]) != shortlist or (five["any_sq"], five["all_catalog_sq"], five["sqis"]) != (138, 116, 150):
        raise ValueError("Shortlist differs from gate-accepted #98 conditional projection")
    route_map, conservative = {}, {}
    for sqi, row in report["instance_counts"].items():
        route_map[sqi] = [frozenset(r["fields"]) for r in row["candidate_routes"]]
        # Sensitivity, not lower statistical bound: withhold unresolved or route-conditional cases
        # (including unplotted conditions) instead of assuming their applicability.
        choices = [frozenset(r["fields"]) for r in row["candidate_routes"]
                   if not row["unresolved_elements"] and not r["when"]]
        if choices:
            conservative[sqi] = choices

    def project(name, portfolio):
        p = set(portfolio)
        result = coverage(p, route_map, canonical, weights["uniform"])
        strict = coverage(p, conservative, canonical, weights["uniform"])
        return {"portfolio": name, "roles": sorted(p), "role_count": len(p),
                "illustrative_role_burden": sum(2 if registry["elements"][k]["burden_kind"] == "linkage" else 1 for k in p),
                "candidate_projection": summarize(result),
                "withhold_unresolved_or_conditional_routes": summarize(strict),
                "uncovered_sqi": sorted(instances.keys() - set(result["sqis"]))}

    stages = [project("assumed baseline alone", set()), project("five-role shortlist", shortlist)]
    for budget in (6, 7, 8, 9, 10):
        point = report["curves"]["candidate-projection"]["field-count"]["uniform"]["bundle-heuristic"][budget]
        if not set(point["fields"]) <= described:
            raise ValueError("Extension not covered by concrete proposal")
        stages.append(project(f"#98 uniform {budget}-role portfolio", point["fields"]))
    stages += [project("all defined roles", described)]
    # A source/derivation is not assumed available merely because it is permitted.
    sensitivity = [project(f"shortlist without {role}", shortlist - {role}) for role in sorted(shortlist)]
    baseline_sensitivity = []
    for missing in ("endpoint-observation", "observation-link", "design-assignment"):
        restricted = {}
        for sqi, row in report["instance_counts"].items():
            choices = [frozenset(r["fields"]) for r in row["candidate_routes"]
                       if missing not in r["assumed_baseline"]]
            if choices:
                restricted[sqi] = choices
        baseline_sensitivity.append({"unavailable_baseline_role": missing,
                                     "shortlist": summarize(coverage(shortlist, restricted, canonical, weights["uniform"]))})
    cases = [assess_example(c, spec) for c in examples]
    for c, result in zip(examples, cases):
        if c["expected_review"] != result["review"]:
            raise ValueError(f"Unexpected review state for {c['id']}")
    named = Counter(x["status"] for f in ablation["analytical"].values() for x in f["named_sets"].values())
    mechanism = defaultdict(list)
    for fixture_id, fixture_row in fixture["fixtures"].items():
        for sqi, bindings in fixture_row["anchors"].items():
            for field in set().union(*map(set, bindings.values())):
                mechanism[field].append({"fixture": fixture_id, "sqi": sqi,
                                         "scope": "mechanism anchor only, not verified sufficiency"})
    support = [{"role": r["field"], "candidate_sq": len(r["candidate_sq"]),
                "candidate_sqi": len(r["candidate_sqi"]), "unknown_applicability_sqi": len(r["unknown_applicability_sqi"]),
                "mechanism_anchors": mechanism[r["field"]],
                "proposal_id": next((e["id"] for e in spec["elements"] if e["role"] == r["field"]), None)}
               for r in report["field_support"]]
    # Account for roles beyond the 16 field-scale proxies without defining them as fields.
    other = [{"role": k, "burden_kind": v["burden_kind"], "disposition": "unplotted-assumed-baseline-or-unresolved"}
             for k, v in sorted(registry["elements"].items()) if k not in fields]
    return {"version": spec["version"], "status": "conditional-projection-only",
            "input_pins": pins, "gate_acceptance": spec["gate_acceptance"],
            "denominators": {"catalog_sq": len(canonical), "catalog_sqi": len(instances),
                             "admitted_verified_complete_routes": 0, "verified_only_coverage": None,
                             "verified_count_unknown_sqi": len(instances)},
            "evidence": {"fixture_named_sets": dict(named), "fixture_scope": "mechanism only; zero newly verified catalog SQIs",
                         "corpus_context_count": len(ablation["biological"]["contexts"]),
                         "corpus_interventions": ablation["biological"]["intervention_counts"],
                         "corpus_availability": ablation["biological"]["availability_counts"],
                         "qualified_substitution": ablation["biological"]["corpus_substitution"],
                         "verified_only_interpretation": "No admitted complete tested reporting routes; not measured zero answerability."},
            "assumptions": ["Reuses #98 complete AND/OR route logic, all non-field roles (data, context, linkage, design) assumed available.",
                            "Unknown modifiers optimistically omitted and declared OR routes presumed feasible; actual applicability, availability and dependency closure must be checked.",
                            "Conservative sensitivity excludes routes in SQIs with unresolved modifiers and any route with an explicit condition. Non-field baseline is still assumed; not an empirical lower bound.",
                            "Role-level proxy costs: 1 reporting, 2 linkage, no data-generation or computation cost. They are not manual field counts or measured adoption costs.",
                            "Examples count effective information occurrences and acquisition modes, not measured effort. Shared definitions may be reused; source and provenance overhead not quantified."],
            "field_role_dispositions": support, "non_field_role_dispositions": other,
            "portfolios": stages, "unavailable_role_sensitivity": sensitivity,
            "unavailable_baseline_sensitivity": baseline_sensitivity,
            "examples": cases, "legacy_comparison": {"source": legacy["source"], "status": legacy["review_status"],
                                  "coverage": None, "reason": "No authorized, semantically validated complete legacy route mapping."}}


def check_legacy_source(path, legacy):
    """Optional local check only; never copy workbook contents into the repo."""
    if sha256(path.read_bytes()).hexdigest() != legacy["source"]["sha256"]:
        raise ValueError("Legacy comparison workbook digest mismatch")
    import openpyxl  # Optional; not needed for de novo coverage or CI.
    workbook = openpyxl.load_workbook(path, read_only=True, data_only=True)
    try:
        sheet = workbook["Field Guide"]
        ids = {row[0] for row in sheet.iter_rows(min_row=5, values_only=True)
               if isinstance(row[0], str) and row[0].startswith("V") and row[0][1:].isdigit()}
        mapped = {field for m in legacy["mappings"] for field in m["legacy_ids"]}
        if not mapped <= ids:
            raise ValueError("Legacy mapping refers to nonexistent Field Guide ID")
        return len(ids), len(mapped)
    finally:
        workbook.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--evidence-root", type=Path, help="Offline snapshot with exact pinned input bytes")
    parser.add_argument("--legacy-workbook", type=Path, help="Optional local comparison-source verification (requires openpyxl)")
    args = parser.parse_args()
    spec, examples, legacy = load_proposal()
    if args.legacy_workbook:
        fields, mapped = check_legacy_source(args.legacy_workbook, legacy)
        print(f"Verified legacy source checksum and {mapped} referenced IDs among {fields} guide IDs; no semantics certified.")
    result = assess(spec, examples, legacy, args.evidence_root)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    print(f"Validated {len(spec['elements'])} definitions; assessed {len(examples)} illustrative examples and {len(result['portfolios'])} portfolios.")


if __name__ == "__main__":
    main()
