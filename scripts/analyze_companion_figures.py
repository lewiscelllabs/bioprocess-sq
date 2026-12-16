#!/usr/bin/env python3
"""Build provisional inputs and plots for the three #98 companion figures."""

import argparse
from collections import defaultdict
from functools import cache
from hashlib import sha256
from itertools import combinations
import json
from math import fsum, isclose
from pathlib import Path
import subprocess

import yaml

from generate_requirement_registry import candidate_slots
from plot_companion_figures import plot

ROOT = Path(__file__).resolve().parents[1]
REGISTRY = {
    "commit": "4fbd58941797e56223f29efae4e420098db9f7e1",
    "path": "review/requirements/registry.json",
    "sha256": "6e1798938c24d2a934a4aafd7bfe8eeea813193add7398796b9cf9f4d96a4f0e",
}
PRIORITIES = {
    "commit": "c09903c4cd7f3171d6dea326c2578216ef8f359b",
    "path": "review/priorities/v0.2/handoff-v0.2.1/weights.json",
    "sha256": "678b9133ef169998ff8c8dffb5e514cee04ae4eed758b9a6be80884c1f7bb764",
}
FIXTURES = {
    "commit": "e4ea5b8b5b4a158535c3fd0c21368fbb9058f073",
    "path": "benchmarks/analytical-fixtures/registry-links.yaml",
    "sha256": "af6009d2679d9e850d353154344eb264f41e5751aeda72297c0729056d3d8ef0",
}
ABLATION = {
    "commit": "387c0e5b9e6ce055f72cd699ae778194caf18be5",
    "path": "benchmarks/ablation/results.json",
    "sha256": "268ae599d18bacd0d42293d40694a8aebbef89e6f2edb7cba312d9b2d82193a8",
}
FIXTURE_CLOSEOUT = {
    "commit": "fa21263255215af5ec9f0ad767031b2dd5ee5897",
    "path": FIXTURES["path"],
    "sha256": "741a5a1abc8b2060c71c247fe3062833b00c8338b94c9d306eea9c76f364d0fd",
}
VERIFIED = {"computationally-verified", "synthetic-ablation-supported"}


def pinned_bytes(pin, root=ROOT):
    commit, path = pin["commit"], pin["path"]
    if len(commit) != 40 or any(c not in "0123456789abcdef" for c in commit):
        raise ValueError("Evidence needs an immutable full Git commit")
    result = subprocess.run(["git", "show", f"{commit}:{path}"], cwd=root,
                            capture_output=True, check=True)
    if sha256(result.stdout).hexdigest() != pin["sha256"]:
        raise ValueError(f"Digest mismatch for {path}")
    return result.stdout


def candidate_routes(row, rules):
    refinement = row.get("refinement", {})
    fixed = set(row["core"]) | set(refinement.get("add", ()))
    removed = set(refinement.get("remove", ()))
    indicated = set()
    unresolved = set(refinement.get("conditional", ()))
    for key, decision in row["conditions"].items():
        target = indicated if decision["status"] == "indicated" else unresolved
        target.update(rules[key]["slots"])
    fixed = (fixed | indicated) - removed
    unresolved -= fixed | removed
    alternatives = row.get("alternatives", {}).get("routes") or [{"id": "core", "requires": []}]
    routes = []
    for route in alternatives:
        required = (fixed | set(route["requires"])) - removed
        for slot, dependencies in route.get("dependencies", {}).items():
            if slot in required:
                if removed.intersection(dependencies):
                    raise ValueError(f"Removed dependency in {row['id']}/{route['id']}")
                required.update(dependencies)
        routes.append({"id": route["id"], "elements": sorted(required), "when": route.get("when")})
    return routes, sorted(unresolved)


def verified_routes(evidence, registry):
    """Admit complete scoped routes from the reviewed projection of upstream evidence."""
    accepted = []
    seen = set()
    for row in evidence:
        sqi = row["sqi"]
        key = (sqi, row["evaluation"], row["context"], row["view"], row["route"])
        if key in seen or registry["instances"][sqi]["eval_id"] != row["evaluation"]:
            raise ValueError(f"Duplicate route or mismatched evaluation for {key}")
        seen.add(key)
        if (row["evidence"] not in VERIFIED or row["outcome"] != "tested-sufficient"
                or row["applicability"] != "applicable"):
            continue
        fields = set(row["fields"])
        required = set(row["requires_baseline"])
        if fields & required:
            raise ValueError(f"Reporting fields cannot also be free baseline inputs for {key}")
        if not required <= set(row["available_baseline"]):
            continue
        if not row["source_record"] or not row["conditions"]:
            raise ValueError(f"Complete route needs test trace and scope for {key}")
        count = row.get("semantic_count")
        if count is not None and (type(count) is not int or count < 1):
            raise ValueError(f"Invalid semantic information count for {key}")
        if row.get("exhaustive_minimum") and count is None:
            raise ValueError(f"Minimum needs a semantic count for {key}")
        accepted.append(row)
    return accepted


def validate_fixture_closeout(original, closeout):
    expected = {**original, "shared_harness": {"issue": 36, "status": "replayed", **ABLATION}}
    if closeout != expected:
        raise ValueError("Fixture closeout differs from the frozen crosswalk or merged ablation pin")


def link_ablation(results, registry, fixtures):
    """Join #36 dispositions to the catalog without promoting advisory results."""
    if (results["version"] != 1 or results["inputs"]["registry"]["sha256"] != REGISTRY["sha256"]
            or results["inputs"]["links"] != FIXTURES):
        raise ValueError("Ablation results target a different interface or evidence revision")

    def validate_link(sqi, sq, evaluation):
        row = registry["instances"][sqi]
        if (row["sq_id"], row["eval_id"]) != (sq, evaluation):
            raise ValueError(f"Ablation join mismatch for {sqi}")

    by_instance = defaultdict(lambda: {"mechanism_fixtures": [], "corpus_contexts": []})
    for fixture, record in results["analytical"].items():
        anchors = fixtures["fixtures"][fixture]["anchors"]
        if (record["evidence_scope"] != "mechanism-only"
                or set(record["anchors"]) != anchors.keys()
                or record["registry_links"].keys() != anchors.keys()):
            raise ValueError(f"Unexpected fixture evidence or anchors for {fixture}")
        for sqi, link in record["registry_links"].items():
            validate_link(sqi, link["sq"], link["evaluation"])
            by_instance[sqi]["mechanism_fixtures"].append(fixture)
    for sqi, record in results["biological"]["contexts"].items():
        validate_link(sqi, record["sq"], record["evaluation"])
        by_instance[sqi]["corpus_contexts"].append(record["context"])
    return dict(by_instance)


def priority_scenarios(export, canonical):
    uniform = {sq: 1 / len(canonical) for sq in canonical}
    scenarios = {"uniform": uniform}
    if export is not None:
        if export["uniform_sq"]["weights"]["sq"].keys() != uniform.keys():
            raise ValueError("The frozen priority and registry populations differ")
        for name in ("scientific", "commercial", "balanced"):
            for fill in ("0", "2.5", "5"):
                run = export["scenarios"][name]["unknown_score_sensitivity"][fill]
                weights = run["weights"]["sq"]
                if (weights.keys() != uniform.keys() or not isclose(fsum(weights.values()), 1)
                        or any(value < 0 for value in weights.values())):
                    raise ValueError(f"Incomplete or invalid priority weights for {name}/{fill}")
                scenarios[f"{name}/{fill}"] = weights
    return scenarios


def coverage(portfolio, routes, canonical, weights):
    covered = {sqi for sqi, choices in routes.items() if any(route <= portfolio for route in choices)}
    fractions = {sq: len(covered.intersection(instances)) / len(instances)
                 for sq, instances in canonical.items()}
    any_sq = [sq for sq, value in fractions.items() if value > 0]
    all_sq = [sq for sq, value in fractions.items() if value == 1]
    eligible = [sq for sq, instances in canonical.items() if set(instances).intersection(routes)]
    all_eligible = [sq for sq in eligible if set(canonical[sq]).intersection(routes) <= covered]
    covered = sorted(covered)
    return {"sqis": covered, "any_sq": any_sq, "all_catalog_sq": all_sq,
            "all_eligible_sq": all_eligible, "eligible_sq": len(eligible),
            "eligible_sqi": len(routes), "weighted_any": fsum(weights[sq] for sq in any_sq),
            "weighted_fractional": fsum(weights[sq] * fractions[sq] for sq in fractions)}


def portfolios(routes, canonical, weights, costs, field_sq):
    fields = sorted(costs)
    if not routes:
        return {}

    def prefixes(order):
        return [frozenset(order[:size]) for size in range(len(order) + 1)]

    def weighted_support(field):
        return fsum(weights[sq] for sq in field_sq[field])

    def burden(choice):
        return sum(costs[field] for field in choice)

    parents = {sqi: sq for sq, sqis in canonical.items() for sqi in sqis}

    @cache
    def value(choice):
        covered = {parents[sqi] for sqi, options in routes.items()
                   if any(option <= choice for option in options)}
        return fsum(weights[sq] for sq in sorted(covered))

    frequency = prefixes(sorted(fields, key=lambda f: (-len(field_sq[f]), f)))
    weighted = prefixes(sorted(fields, key=lambda f: (-weighted_support(f), f)))
    # At each budget compare whole-route additions so complements can be added together.
    bundles = {choice for options in routes.values() for choice in options}
    if len(fields) <= 8:
        candidates = [frozenset(choice) for size in range(len(fields) + 1)
                      for choice in combinations(fields, size)]
        strategy = "exact"
    else:
        candidates = []
        strategy = "bundle-heuristic"

    def rank(choice):
        return (-value(choice), burden(choice), tuple(sorted(choice)))

    best = []
    for budget in range(sum(costs.values()) + 1):
        if strategy == "exact":
            winner = min((choice for choice in candidates if burden(choice) <= budget), key=rank)
        else:
            starting = {p for p in frequency + weighted if burden(p) <= budget}
            starting.add(best[-1] if best else frozenset())
            winner = min(starting, key=rank)
            while True:
                additions = {winner | bundle for bundle in bundles}
                choice = min((p for p in additions | {winner} if burden(p) <= budget), key=rank)
                if choice == winner:
                    break
                winner = choice
        best.append(winner)

    def curve(choices, budgeted=False):
        points = []
        for i, choice in enumerate(choices):
            result = coverage(choice, routes, canonical, weights)
            counts = {key: len(result.pop(key))
                      for key in ("sqis", "any_sq", "all_catalog_sq", "all_eligible_sq")}
            points.append({"budget": i if budgeted else burden(choice), "burden": burden(choice),
                           "fields": sorted(choice), **counts, **result})
        return points

    return {"frequency": curve(frequency), "priority-weighted": curve(weighted),
            strategy: curve(best, budgeted=True)}


def analyze(registry, priorities, evidence, cost_overrides=None):
    canonical = registry["canonical_index"]
    instances = registry["instances"]
    elements = registry["elements"]
    proxy_fields = {key for key, row in elements.items()
                    if row["figure_role"] == "reporting-field-candidate"}
    tested = verified_routes(evidence, registry)
    routes = {"candidate-projection": defaultdict(list),
              "verified-only": defaultdict(list)}
    incidence = defaultdict(lambda: defaultdict(set))
    field_sq = {"candidate-projection": defaultdict(set), "verified-only": defaultdict(set)}
    by_instance = {}
    for sqi, row in instances.items():
        alternatives, unresolved = candidate_routes(row, registry["condition_rules"])
        for route in alternatives:
            slots = set(route["elements"])
            fields = frozenset(slots & proxy_fields)
            route["fields"] = sorted(fields)
            route["assumed_baseline"] = sorted(slots - fields)
            routes["candidate-projection"][sqi].append(fields)
        for field in proxy_fields & candidate_slots(row, registry["condition_rules"]):
            incidence[field]["candidate_sqi"].add(sqi)
        for field in proxy_fields.intersection(unresolved):
            incidence[field]["unknown_applicability_sqi"].add(sqi)
        by_instance[sqi] = {"candidate_routes": alternatives, "unresolved_elements": unresolved,
                            "conditions": row["conditions"],
                            "gaps": row["gaps"],
                            "candidate_count": min(len(route["elements"]) for route in alternatives)}
    for row in tested:
        routes["verified-only"][row["sqi"]].append(frozenset(row["fields"]))
        for field in row["fields"]:
            incidence[field]["verified_sqi"].add(row["sqi"])
            field_sq["verified-only"][field].add(instances[row["sqi"]]["sq_id"])
    for sqi, choices in routes["candidate-projection"].items():
        for field in set().union(*choices):
            field_sq["candidate-projection"][field].add(instances[sqi]["sq_id"])
    for field in proxy_fields:
        incidence.setdefault(field, defaultdict(set))
    field_rows = []
    for field, links in incidence.items():
        row = {"field": field, "burden_kind": elements.get(field, {}).get("burden_kind", "unclassified")}
        for tier in ("candidate", "verified", "unknown_applicability"):
            sqis = sorted(links[f"{tier}_sqi"])
            row[f"{tier}_sqi"] = sqis
            row[f"{tier}_sq"] = sorted({instances[sqi]["sq_id"] for sqi in sqis})
        field_rows.append(row)
    field_rows.sort(key=lambda row: (-len(row["verified_sq"]), -len(row["candidate_sq"]), row["field"]))

    scoped_counts = defaultdict(list)
    for row in tested:
        if row.get("semantic_count") is not None:
            scoped_counts[row["sqi"]].append({key: row.get(key) for key in
                ("context", "view", "route", "semantic_count", "exhaustive_minimum")})
    by_question = []
    for sq, sqis in canonical.items():
        counts = [by_instance[sqi]["candidate_count"] for sqi in sqis]
        by_question.append({"sq": sq, "sqis": sqis, "candidate_min": min(counts),
                            "candidate_max_of_instance_mins": max(counts),
                            "candidate_conditional_sqi": [sqi for sqi in sqis if
                                by_instance[sqi]["unresolved_elements"] or
                                any(r["when"] for r in by_instance[sqi]["candidate_routes"])],
                            "verified_unknown_sqi": [sqi for sqi in sqis if not scoped_counts[sqi]],
                            "verified_scope_counts": {sqi: scoped_counts[sqi] for sqi in sqis
                                                      if scoped_counts[sqi]}})
    by_question.sort(key=lambda row: (-row["candidate_min"], row["sq"]))

    cost_overrides = cost_overrides or {}
    if (cost_overrides.keys() - incidence.keys() or
            any(type(cost) is not int or not 1 <= cost <= 10 for cost in cost_overrides.values())):
        raise ValueError("Reporting costs must name known fields and be integers from 1 to 10")
    curves = {}
    cost_profiles = {}
    for tier, route_map in routes.items():
        fields = proxy_fields if tier == "candidate-projection" else set(field_sq[tier])
        unit = dict.fromkeys(sorted(fields), 1)
        burden = {field: cost_overrides.get(field, 2 if elements.get(field, {}).get(
                  "burden_kind") == "linkage" else 1) for field in sorted(fields)}
        cost_profiles[tier] = {"field-count": unit, "reporting-burden": burden}
        curves[tier] = {metric: {name: portfolios(route_map, canonical, weights, costs, field_sq[tier])
                                 for name, weights in priorities.items()}
                        for metric, costs in cost_profiles[tier].items()}
    verified_sqis = sorted(routes["verified-only"])
    return {"catalog_sq": len(canonical), "catalog_sqi": len(instances),
            "verified_sqis": verified_sqis,
            "unresolved_verified_sqi": sorted(instances.keys() - set(verified_sqis)),
            "scoped_evidence": evidence, "question_counts": by_question, "instance_counts": by_instance,
            "field_support": field_rows, "cost_profiles": cost_profiles, "curves": curves}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--evidence", type=Path, help="Reviewed projection of pinned upstream results")
    parser.add_argument("--uniform-only", action="store_true")
    parser.add_argument("--costs", type=Path, help="JSON overrides for illustrative reporting costs")
    args = parser.parse_args()
    registry = json.loads(pinned_bytes(REGISTRY))
    fixtures = yaml.safe_load(pinned_bytes(FIXTURES))
    if fixtures["registry"]["sha256"] != REGISTRY["sha256"]:
        raise ValueError("Fixture crosswalk targets a different registry")
    closeout = yaml.safe_load(pinned_bytes(FIXTURE_CLOSEOUT))
    validate_fixture_closeout(fixtures, closeout)
    ablation = json.loads(pinned_bytes(ABLATION))
    ablation_links = link_ablation(ablation, registry, fixtures)
    export = None if args.uniform_only else json.loads(pinned_bytes(PRIORITIES))
    evidence_bytes = args.evidence.read_bytes() if args.evidence else None
    evidence = json.loads(evidence_bytes) if evidence_bytes is not None else {"sources": [], "routes": []}
    for pin in evidence["sources"]:
        pinned_bytes(pin)
    if args.evidence and (evidence["registry_sha256"] != REGISTRY["sha256"] or
                          any(row.get("source_index") not in range(len(evidence["sources"]))
                              for row in evidence["routes"])):
        raise ValueError("Evidence projection needs the pinned registry and a source for every row")
    weights = priority_scenarios(export, registry["canonical_index"])
    costs = json.loads(args.costs.read_bytes()) if args.costs else None
    revision = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    report = {"version": 1, "status": "scoped-methodology-accepted", "coverage_status": "conditional-projection", "analysis_commit": revision,
              "inputs": {"registry": REGISTRY, "priorities": PRIORITIES if export else None,
                         "fixture_crosswalk": FIXTURES, "fixture_closeout": FIXTURE_CLOSEOUT,
                         "ablation": ABLATION,
                         "scoped_sources": evidence["sources"],
                         "projection_sha256": sha256(evidence_bytes).hexdigest() if evidence_bytes else None},
              "weights": weights, "fixture_evidence": closeout, "ablation_evidence": ablation,
              "ablation_links_by_sqi": ablation_links,
              **analyze(registry, weights, evidence["routes"], costs)}
    field_curves = report["curves"]["candidate-projection"]["field-count"]
    shortlist_points = {
        scenario: methods["bundle-heuristic"][5] for scenario, methods in field_curves.items()
    }
    report["candidate_shortlist"] = {
        "purpose": "specification review",
        "budget": 5,
        "status": "conditional-projection",
        "fields": shortlist_points["uniform"]["fields"],
        "by_scenario": shortlist_points,
    }
    args.output.mkdir(parents=True, exist_ok=True)
    (args.output / "figure-data.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
    plot(report, args.output)


if __name__ == "__main__":
    main()
