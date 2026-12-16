#!/usr/bin/env python3
"""Semantic profile demonstration and frozen #97/#98 sensitivity for #37.

No new biological evidence, scoring model, portfolio engine or production CDM.
The representative source formats are fictional; transformations use local,
reviewable concept definitions and exact rational scale factors.
"""
import argparse
from collections import Counter
from copy import deepcopy
from fractions import Fraction
from math import fsum, sqrt
from pathlib import Path
from statistics import mean, pstdev
import json

from analyze_companion_figures import analyze, portfolios, priority_scenarios
from assess_miaybe_proposal import (
    PROPOSAL, read_json, load_proposal, verified_input, assess, validate_json,
)

PRIORITY_PINS = {
    "scores": {
        "commit": "c09903c4cd7f3171d6dea326c2578216ef8f359b",
        "path": "review/priorities/v0.2/handoff-v0.2.1/evidence.json",
        "sha256": "063be03cc7b0d8e1ceadae03d83e352215b29f8374769087b88abdad3dc8ef07",
    },
    "weights": {
        "commit": "c09903c4cd7f3171d6dea326c2578216ef8f359b",
        "path": "review/priorities/v0.2/handoff-v0.2.1/weights.json",
        "sha256": "678b9133ef169998ff8c8dffb5e514cee04ae4eed758b9a6be80884c1f7bb764",
    },
}


def validate_profile(profile, spec, registry):
    if (profile["registry_pin"] != spec["source_pins"]["registry"]
            or profile["version"] != spec["semantic_profile"]["version"]
            or spec["semantic_profile"]["file"] != "semantic-profile.json"):
        raise ValueError("Profile and proposed specification must share immutable registry pin")
    if set(profile["role_bindings"]) != set(registry["elements"]):
        raise ValueError("All independent roles need a logical disposition")
    logical = set(profile["entities"])
    concrete = {e["role"]: e for e in spec["elements"]}
    by_id = {b["proposal_id"]: b for b in profile["reporting_semantic_bindings"]}
    if len(by_id) != len(profile["reporting_semantic_bindings"]) or len(by_id) != len(concrete):
        raise ValueError("Every proposed role needs one semantic binding")
    for role, row in profile["role_bindings"].items():
        if row["logical_entity"] not in logical or row["burden_kind"] != registry["elements"][role]["burden_kind"]:
            raise ValueError("Invalid logical entity or burden disposition")
        if role in concrete:
            e = concrete[role]
            b = by_id[e["id"]]
            if (row["proposal_id"] != e["id"] or row["disposition"] != "proposed-semantic-binding"
                    or b["registry_role"] != role or b["logical_entity"] != row["logical_entity"]
                    or not b["semantic_contract"] or not b["validation_and_limits"]
                    or e["semantic_binding"] != {"profile": "semantic-profile.json", "proposal_id": e["id"],
                                                  "logical_entity": row["logical_entity"]}):
                raise ValueError("Unlinked semantic definition")
        elif row["proposal_id"] is not None or row["disposition"] == "proposed-semantic-binding":
            raise ValueError("A baseline or deferred role cannot become a mandatory proposed field")
    for rel in profile["relationships"]:
        if not {rel["source"], rel["target"]} <= logical or not rel["relation"] or not rel["cardinality"]:
            raise ValueError("Invalid logical relationship")
    for key, q in profile["quantity_definitions"].items():
        units = q["unit_scale_to_canonical"]
        if (q["id"] != key or q["type"] != "number" or not q["basis"] or not q["analyte"]
                or Fraction(units[q["canonical_unit"]]) != 1
                or any(Fraction(scale) <= 0 for scale in units.values())):
            raise ValueError("Invalid controlled quantity or unit transformation")


def defined(value):
    return isinstance(value, str) and bool(value.strip())


def unique_rows(rows, key):
    ids = [r[key] for r in rows]
    if not all(map(defined, ids)) or len(set(ids)) != len(ids):
        raise ValueError(f"Duplicate or missing {key}")
    return dict(zip(ids, rows))


def numeric(value):
    if type(value) not in (int, float):
        raise ValueError("Expected typed numeric observation")
    return Fraction(str(value))


def normalize_time(time, clock, profile):
    scale = profile["controlled_values"]["time_unit_scale_to_hours"]
    if time["clock_ref"] != clock["id"] or time["unit"] not in scale:
        raise ValueError("Unresolved clock or time unit")
    return numeric(time["value"]) * Fraction(scale[time["unit"]])


def qvalue(n):
    return int(n) if n.denominator == 1 else float(n)


def numeric_retrospective_candidate(observation):
    """Value is usable for retrospective numerical evaluation *if* other requirements hold.

    This is a local value-preservation gate, not a scientific validity certificate.
    Censored observations retain their limit for methods that support censoring.
    """
    return observation["status"] == "provided" and observation["canonical_value"] is not None


def prospective_timing_eligible(observation, *, decision_clock, decision_hours):
    """Timing-only eligibility for an existing value at an explicit decision cutoff.

    This example compares only the same scoped clock; other clock alignments are
    not implemented. The caller must still establish scientific and split eligibility.
    """
    sample, release = observation["sample_clock"], observation["release_clock"]
    if (not numeric_retrospective_candidate(observation) or release["status"] != "provided"
            or release["hours"] is None or release["alignment"] is None
            or sample["identity"] != decision_clock or release["identity"] != decision_clock):
        return False
    cutoff = numeric(decision_hours)
    # Compare exact source numbers/scales instead of rounded display hours.
    sample_hours = numeric(sample["original"]["value"]) * Fraction(sample["scale_to_hours"])
    release_hours = numeric(release["original"]["value"]) * Fraction(release["alignment"]["scale_to_hours"])
    return sample_hours <= release_hours <= cutoff


def normalize_release(o, clock, collection, identity, profile):
    raw = o.get("release_time")
    if raw is None:
        # Omission preserves the observation without manufacturing a timestamp
        # or requiring an additional manual reporting field.
        return {"status": "unknown", "original": None, "hours": None, "identity": None,
                "source": None, "reason": "Release metadata absent from source", "alignment": None}
    status = raw["status"]
    if status not in profile["controlled_values"]["release_status"] or not defined(raw["source"]):
        raise ValueError("Unresolved release status or provenance")
    if status != "provided":
        if not defined(raw["reason"]):
            raise ValueError("Unresolved release needs a reason")
        return {"status": status, "original": raw, "hours": None, "identity": None,
                "source": raw["source"], "reason": raw["reason"], "alignment": None}
    release = normalize_time(raw, clock, profile)
    if release < collection:
        raise ValueError("Release precedes actual sample acquisition")
    return {"status": "provided", "original": raw, "hours": qvalue(release),
            "identity": identity, "source": raw["source"], "reason": None,
            "alignment": {"kind": "same-declared-unit-clock", "origin_source": clock["source"],
                          "scale_to_hours": profile["controlled_values"]["time_unit_scale_to_hours"][raw["unit"]],
                          "profile_revision": profile["version"]}}


def normalize_source(source, profile):
    """Normalize only the explicitly supported demonstration transport.

    A structurally valid mapping is not a certificate of biological or
    cross-assay equivalence. Missing values are preserved, never imputed.
    """
    validate_json(source, read_json(PROPOSAL / "harmonization-examples.schema.json")["properties"]["sources"]["items"])
    cvs = profile["controlled_values"]
    study, unit, sample, clock = source["study_id"], source["unit"], source["sample"], source["clock"]
    if (not all(defined(v) for v in (study, unit["id"], sample["id"], clock["id"], unit["source"],
                                     sample["source"], clock["source"], unit["independence_definition"]))
            or unit["type"] not in cvs["experimental_unit_type"]):
        raise ValueError("Unresolved study/experimental unit identity or grain")
    if sample["unit_ref"] != unit["id"] or clock["scope"] != "experimental-unit" or clock["unit_ref"] != unit["id"]:
        raise ValueError("Sample or clock linked to wrong experimental unit")
    if clock["origin_event"] not in cvs["clock_origin_event"]:
        raise ValueError("Unknown clock origin event")
    collection = normalize_time(sample["collection_time"], clock, profile)
    clock_identity = {"namespace": study, "experimental_unit": unit["id"], "clock": clock["id"]}
    methods = unique_rows(source["methods"], "id")
    if any(not all(defined(m[k]) for k in ("namespace", "revision", "source")) for m in methods.values()):
        raise ValueError("Unresolved method provenance or revision")
    aliases = unique_rows(source["mappings"], "local_name")
    quantities = profile["quantity_definitions"]
    for m in aliases.values():
        q = quantities.get(m["quantity_id"])
        if (q is None or (m["analyte"], m["basis"]) != (q["analyte"], q["basis"])
                or m["source_unit"] not in q["unit_scale_to_canonical"]
                or not defined(m["mapping_revision"]) or not defined(m["mapping_provenance"])):
            raise ValueError("Unknown quantity or incompatible analyte, basis, unit or mapping provenance")
        if q["id"] == "product-mass-concentration":
            raise ValueError("Product requires an explicit target binding beyond example profile")
    contrast = source["contrast"]
    factor = cvs["factor_definition"].get(contrast["factor_id"])
    if (not factor or not all(defined(contrast[k]) for k in ("id", "group", "source"))
            or contrast["unit_ref"] != unit["id"] or contrast["clock_ref"] != clock["id"]
            or factor["allowed_time_origin"] != clock["origin_event"]
            or contrast["basis"] not in cvs["membership_basis"] or contrast["unit"] != factor["unit"]):
        raise ValueError("Unresolved comparison factor/level, membership or clock")
    factor_level = qvalue(numeric(contrast["level"]))
    refs = unique_rows(source["references"], "id")
    for ref in refs.values():
        if not all(defined(ref[k]) for k in ("namespace", "external_id", "source")):
            raise ValueError("Unresolvable typed reference")
    material, phase = source["material_use"], source["culture_phase"]
    for id_, typ in ((source["clone_ref"], "clone"), (material["recipe_ref"], "recipe"),
                     (material["lot_ref"], "material-lot")):
        if refs.get(id_, {}).get("entity_type") != typ:
            raise ValueError("Missing or wrong-grain clone/recipe/lot reference")
        if typ == "recipe" and not defined(refs[id_].get("revision")):
            raise ValueError("Recipe revision missing")
    if (material["unit_ref"] != unit["id"] or phase["unit_ref"] != unit["id"]
            or not all(defined(v) for v in (material["id"], material["material"], phase["id"],
                                            material["source"], phase["source"]))
            or phase["mode"] not in cvs["culture_mode"]
            or (phase["mode"] == "other" and not defined(phase.get("local_definition")))):
        raise ValueError("Unresolved material use or culture phase")
    canonical = {}
    for id_, o in unique_rows(source["observations"], "id").items():
        m = aliases.get(o["local_name"])
        if (m is None or o["sample_ref"] != sample["id"] or o["method_ref"] not in methods
                or not defined(o["provenance"]["source"])
                or o["provenance"]["mode"] not in cvs["acquisition_mode"]):
            raise ValueError("Unresolved observation/sample/method/source link or explicit mapping")
        if (o["quantity_id"], o["analyte"], o["basis"], o["unit"]) != (
            m["quantity_id"], m["analyte"], m["basis"], m["source_unit"]
        ):
            raise ValueError("Observation does not match declared quantity/analyte/basis/unit mapping")
        q = quantities[m["quantity_id"]]
        release = normalize_release(o, clock, collection, clock_identity, profile)
        status = o["status"]
        if status not in cvs["status"]:
            raise ValueError("Unknown observation status")
        factor_scale = Fraction(q["unit_scale_to_canonical"][o["unit"]])
        if status == "provided":
            result = qvalue(numeric(o["value"]) * factor_scale)
        else:
            if "value" in o or not defined(o.get("reason")):
                raise ValueError("Missing/censored status must not be treated as a numeric value")
            result = None
        method = methods[o["method_ref"]]
        canonical[id_] = {
            "identity": {"namespace": study, "experimental_unit": unit["id"], "sample": sample["id"], "observation": id_},
            "quantity": q["id"], "analyte": q["analyte"], "basis": q["basis"], "status": status,
            "original": {"local_name": o["local_name"], "value": o.get("value"), "unit": o["unit"], "reason": o.get("reason"),
                         "censor_limit": o.get("censor_limit")},
            "canonical_value": result, "canonical_unit": q["canonical_unit"],
            "transform": {"scale": str(factor_scale), "profile_revision": profile["version"],
                          "mapping_revision": m["mapping_revision"], "mapping_provenance": m["mapping_provenance"]},
            "sample_clock": {"identity": clock_identity, "origin_event": clock["origin_event"],
                             "original": sample["collection_time"], "hours": qvalue(collection),
                             "scale_to_hours": cvs["time_unit_scale_to_hours"][sample["collection_time"]["unit"]],
                             "profile_revision": profile["version"],
                             "origin_source": clock["source"], "sample_source": sample["source"]},
            "release_clock": release,
            "method": {k: method[k] for k in ("namespace", "id", "revision", "source")},
            "source": o["provenance"],
        }
    return {"study": study, "unit": unit, "observations": canonical, "contrast": {
            "local_id": contrast["id"], "local_group": contrast["group"], "factor": contrast["factor_id"],
            "level": factor_level, "unit": contrast["unit"], "basis": contrast["basis"],
            "clock_event": clock["origin_event"], "source": contrast["source"]},
            "references": source["references"], "clone_ref": source["clone_ref"],
            "material_use": material, "culture_phase": phase}


def compare_examples(demo, profile):
    validate_json(demo, read_json(PROPOSAL / "harmonization-examples.schema.json"))
    if demo["version"] != profile["version"] or demo["status"] != "illustrative-not-experimental":
        raise ValueError("Wrong example profile revision/scope")
    sources = [normalize_source(s, profile) for s in demo["sources"]]
    if len({s["study"] for s in sources}) != len(sources):
        raise ValueError("Source study namespace must be distinct")
    a, b = sources
    def by_quantity(s):
        return unique_rows(list(s["observations"].values()), "quantity")
    aa, bb = by_quantity(a), by_quantity(b)
    for q in demo["expected_equivalent_quantities"]:
        x, y = aa[q], bb[q]
        # Restricted example: same controlled measurand, basis and demonstration
        # procedure ID/revision. This is not proof of biological comparability.
        for k in ("quantity", "analyte", "basis", "canonical_value", "canonical_unit", "status", "method"):
            if x[k] != y[k] or x["status"] != "provided":
                raise ValueError("Example observations not semantically matched")
        for z, expected_release in zip((x, y), demo["expected_normalized_release_hours"]):
            if (z["sample_clock"]["hours"] != demo["expected_normalized_collection_hours"]
                    or z["release_clock"]["hours"] != expected_release
                    or z["sample_clock"]["origin_event"] != demo["sources"][0]["clock"]["origin_event"]):
                raise ValueError("Time normalization mismatch")
    for c in (a["contrast"], b["contrast"]):
        if c["factor"] != demo["expected_group_factor"] or c["level"] != demo["expected_group_level"]:
            raise ValueError("Group factors not matched by explicit levels")
    for k in ("factor", "level", "unit", "basis", "clock_event"):
        if a["contrast"][k] != b["contrast"][k]:
            raise ValueError("Comparison semantic mismatch")
    # Concrete, reproducible examples of retaining values without claiming
    # prospective eligibility. These are not new biological fixtures.
    unknown_source = deepcopy(demo["sources"][0])
    unknown_source["observations"][0]["release_time"] = {
        "status": "unknown", "reason": "No exact-version release record available",
        "source": "illustrative source inventory",
    }
    unknown = normalize_source(unknown_source, profile)["observations"]["o1"]
    timely = aa[demo["expected_equivalent_quantities"][0]]
    delayed = bb[demo["expected_equivalent_quantities"][0]]
    def at_cutoff(obs, hours):
        return prospective_timing_eligible(obs, decision_clock=obs["sample_clock"]["identity"],
                                           decision_hours=hours)
    cutoff = demo["expected_normalized_release_hours"][0]
    availability = {"decision_cutoff_hours": cutoff,
                    "known_timely": at_cutoff(timely, cutoff),
                    "known_delayed": at_cutoff(delayed, cutoff),
                    "unknown_release": {"observation": unknown,
                                        "retrospective_numeric_candidate": numeric_retrospective_candidate(unknown),
                                        "prospective_timing_eligible": at_cutoff(unknown, cutoff)}}
    if (not availability["known_timely"] or availability["known_delayed"]
            or not availability["unknown_release"]["retrospective_numeric_candidate"]
            or availability["unknown_release"]["prospective_timing_eligible"]):
        raise ValueError("Availability discrimination failed")
    return {"status": "example-only-semantic-conformance",
            "scope": "Fictional representations normalized with explicit mappings; not a tested SQI or evidence of biological equivalence.",
            "normalized_sources": sources, "matched_quantities": demo["expected_equivalent_quantities"],
            "matched_factor_level": demo["expected_group_level"], "release_times_preserved": demo["expected_normalized_release_hours"],
            "availability_examples": availability}


def diagnostics(evidence, weights):
    dimensions = ("demand", "actionability", "generalizability", "unmet_need", "economic_value")
    rows = evidence["sq"]
    if len(rows) != 221 or len({d for r in rows.values() for d in r["dimensions"]}) != len(dimensions):
        raise ValueError("Unexpected priority evidence population")
    counts = Counter()
    stats = {}
    for d in dimensions:
        scores = [r["dimensions"][d]["value"] for r in rows.values()
                  if r["dimensions"][d]["status"] == "numeric"]
        freq = Counter(scores)
        if not set(freq) <= set(range(6)):
            raise ValueError("Unregistered dimension score")
        counts.update(freq)
        stats[d] = {"known": len(scores), "unknown": len(rows) - len(scores),
                    "mean": mean(scores), "population_sd": pstdev(scores),
                    "frequencies": {str(i): freq[i] for i in range(6)}}
    ids = sorted(rows)
    def scores(name):
        q = weights["scenarios"][name]["unknown_score_sensitivity"]["2.5"]
        return [q["weights"]["sq"][id_] * q["score_sum"] for id_ in ids]
    a, b = scores("scientific"), scores("commercial")
    ma, mb = mean(a), mean(b)
    corr = fsum((x - ma) * (y - mb) for x, y in zip(a, b)) / (
        sqrt(fsum((x - ma)**2 for x in a) * fsum((y - mb)**2 for y in b)))
    return {"known": sum(counts.values()), "unknown": len(rows)*5 - sum(counts.values()),
            "complete_sqs": sum(all(c["status"] == "numeric" for c in r["dimensions"].values()) for r in rows.values()),
            "score_frequencies": {str(i): counts[i] for i in range(6)},
            "four_or_five": counts[4]+counts[5], "dimensions": stats,
            "midpoint_composite_pearson_scientific_commercial": corr,
            "midpoint_composite_stats": {s: {"mean": mean(scores(s)), "population_sd": pstdev(scores(s)),
                                            "min": min(scores(s)), "max": max(scores(s))}
                                       for s in ("scientific", "commercial", "balanced", "equal_dimension")},
            "interpretation": "Score compression, selection and missingness may explain apparent stakeholder stability; #174 owns independent review. No re-scoring."}


def knee(points, value_key):
    """Descriptive normalized positive distance to endpoint chord; no threshold/optimum."""
    start, end = points[0], points[-1]
    dx, dy = end["budget"]-start["budget"], end[value_key]-start[value_key]
    if dx <= 0 or dy <= 0:
        return {"candidate_budgets": [], "maximum_normalized_distance": None}
    distance = [((p[value_key]-start[value_key])/dy-(p["budget"]-start["budget"])/dx)/sqrt(2)
                for p in points]
    mx = max(distance)
    selected = [p for p, d in zip(points, distance) if mx > 1e-12 and abs(d-mx) <= 1e-12]
    return {"candidate_budgets": [p["budget"] for p in selected],
            "candidate_points": [{k: p[k] for k in ("budget", "fields", "burden", "any_sq", "all_catalog_sq", "sqis", "weighted_any", "weighted_fractional")} for p in selected],
            "maximum_normalized_distance": mx,
            "adjacent_marginal_gains": [{"budget": b["budget"], "gain": b[value_key]-a[value_key]}
                                        for a,b in zip(points,points[1:])]}


def methodology_assessment(evidence_root=None):
    spec, examples, legacy = load_proposal()
    base = assess(spec, examples, legacy, evidence_root)
    registry = json.loads(verified_input(spec["source_pins"]["registry"], evidence_root))
    profile = read_json(PROPOSAL / "semantic-profile.json")
    validate_profile(profile, spec, registry)
    demo = compare_examples(read_json(PROPOSAL / "harmonization-examples.json"), profile)
    evidence = json.loads(verified_input(PRIORITY_PINS["scores"], evidence_root))
    weights = json.loads(verified_input(PRIORITY_PINS["weights"], evidence_root))
    if evidence["catalog_commit"] != weights["catalog_commit"]:
        raise ValueError("Priority export catalog pins disagree")
    canonical = registry["canonical_index"]
    if set(evidence["sq"]) != set(canonical):
        raise ValueError("Priority and registry canonical populations differ")
    # Keep accepted #98 optimizer (weighted any-instance objective). Evaluate
    # fractional coverage of its selected portfolios, not a new optimization.
    scenarios = priority_scenarios(weights, canonical)
    report = analyze(registry, scenarios, [])
    curves = report["curves"]["candidate-projection"]
    knees = {}
    for metric, by_scenario in curves.items():
        knees[metric] = {}
        for name, strategies in by_scenario.items():
            ps = strategies["bundle-heuristic"]
            knees[metric][name] = {"any_instance": knee(ps, "weighted_any"),
                                    "fractional_evaluation": knee(ps, "weighted_fractional"),
                                    "budget_five_point": ps[5] if len(ps) > 5 else None}
    # Sensitivity to withholding unresolved candidate conditions and to a
    # missing baseline quantity. These are design scenarios, not harmonization tests.
    availability_knees = {}
    parents = {sqi: sq for sq, sqis in canonical.items() for sqi in sqis}
    fields = {k for k, r in registry["elements"].items() if r["figure_role"] == "reporting-field-candidate"}
    for label in ("withhold_unresolved_or_conditional", "endpoint_observation_unavailable"):
        route_map = {}
        support = {f: set() for f in fields}
        for sqi, row in report["instance_counts"].items():
            options = [frozenset(r["fields"]) for r in row["candidate_routes"]
                       if (not row["unresolved_elements"] and not r["when"])
                       ] if label == "withhold_unresolved_or_conditional" else [
                           frozenset(r["fields"]) for r in row["candidate_routes"]
                           if "endpoint-observation" not in r["assumed_baseline"]]
            if options:
                route_map[sqi] = options
                for role in set().union(*options):
                    support[role].add(parents[sqi])
        availability_knees[label] = {}
        for axis, costs in (
            ("field-count", dict.fromkeys(fields, 1)),
            ("reporting-burden", {f: 2 if registry["elements"][f]["burden_kind"] == "linkage" else 1 for f in fields}),
        ):
            p = portfolios(route_map, canonical, scenarios["uniform"], costs, support)
            if p:
                curve = p["bundle-heuristic"]
                availability_knees[label][axis] = {"any_instance": knee(curve, "weighted_any"),
                                                  "fractional_evaluation": knee(curve, "weighted_fractional"),
                                                  "endpoint": curve[-1]}
            else:
                availability_knees[label][axis] = {"candidate_budgets": [], "reason": "no candidate routes"}
    # Cross-evaluate the fixed #37 shortlist/extensions; no new coverage credit.
    fixed = []
    for p in base["portfolios"]:
        missing = set(p["uncovered_sqi"])
        metrics = {}
        for name, ws in scenarios.items():
            fractions = {sq: sum(i not in missing for i in ids)/len(ids) for sq, ids in canonical.items()}
            metrics[name] = {"weighted_any": fsum(ws[sq] for sq,f in fractions.items() if f>0),
                             "weighted_fractional": fsum(ws[sq]*f for sq,f in fractions.items()),
                             "weighted_all_catalog": fsum(ws[sq] for sq,f in fractions.items() if f==1)}
        fixed.append({"portfolio": p["portfolio"], "role_count": p["role_count"],
                      "role_burden_proxy": p["illustrative_role_burden"], "candidate_projection": metrics})
    return {"version":"0.2.0-methodology-review","status":"conditional-projections-and-illustrative-semantic-checks",
            "pins": {**spec["source_pins"], **PRIORITY_PINS},
            "conceptual_roles":len(profile["role_bindings"]),"concrete_bindings":len(profile["reporting_semantic_bindings"]),
            "denominators":{"catalog_sq":len(canonical),"catalog_sqi":len(registry["instances"]),
                            "priority_eligible_sqi":sum(len(r["eligible_sqis"]) for r in evidence["sq"].values()),
                            "admitted_verified_complete_routes":0,"verified_coverage":None},
            "priority_diagnostics":diagnostics(evidence,weights),
            "portfolio_interpretation":["Uniform canonical SQ primary; stakeholder and missing-score sensitivities use frozen #97 weights.",
              "Accepted #98 heuristic maximizes weighted any-instance. Fractional and all-instance scores evaluate those portfolios; fractional utility is a prospective objective, not reoptimized here.",
              "Each parent weight is split across all catalog SQIs for fractional coverage, not the 285 priority-eligible designs; 221 SQ/286 SQI denominators retained.",
              "Optimistic non-plotted baseline/alternative availability and unresolved condition omissions remain. No harmonization or complete-route empirical coverage is earned.",
              "Knee is descriptive normalized positive distance from the endpoint chord; adjacent gains and differences across budgets/scenarios are not confidence intervals or a mandatory threshold.",
              "Field-count is a role proxy. Burden uses #98 illustrative 1 reporting/2 linkage role cost. Actual acquisition, curation, data generation, computation and external effort not measured. No new optimizer or #98 figure overwrite."],
            "fixed_portfolio_cross_evaluation":fixed, "descriptive_knees_on_accepted_curves":knees,
            "descriptive_knees_under_availability_sensitivity":availability_knees,
            "harmonization_example":demo}


def stable_float_values(value):
    if isinstance(value, float):
        return round(value, 12)
    if isinstance(value, dict):
        return {k: stable_float_values(v) for k, v in value.items()}
    if isinstance(value, list):
        return [stable_float_values(v) for v in value]
    return value


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--evidence-root", type=Path)
    args=parser.parse_args()
    result=methodology_assessment(args.evidence_root)
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(stable_float_values(result),indent=2,sort_keys=True)+"\n")
    print("Validated conceptual profile, cross-source example and frozen priority/knee diagnostics.")


if __name__=="__main__":
    main()
