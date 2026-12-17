#!/usr/bin/env python3
"""Audit the resolved provisional MIAYBE V1 package against accepted evidence.

No new corpus replay, external linkage, CDM mappings or portfolio calculation.
Keep #269/#271 inputs and P4 regression suite unchanged. The examples exercise
candidate evidence dispositions, not the truth of their fictional assertions.
"""
from copy import deepcopy
from hashlib import sha256

from jsonschema import Draft202012Validator

from assess_miaybe_proposal import PROPOSAL, ROOT, read_json, validate_json
from check_miaybe_interface import assess_claim, load_interface

SPEC = PROPOSAL / "provisional-specification.json"
SCHEMA = PROPOSAL / "provisional-specification.schema.json"
ACCEPTED = "0da8dccb66098724014f8b0345c24ec0b95a33ed"
INPUTS = {
    "review/miaybe-proposal/" + name for name in (
        "specification.json", "specification.schema.json", "semantic-profile.json",
        "reporting-interface.json", "reporting-interface.schema.json", "legacy-review.json",
        "assessment.json", "methodology-assessment.json")
} | {"review/terroir/" + name for name in (
    "core-contract.json", "semantic-mapping.json", "integrated-feedback.json",
    "integrated-results.json", "final-assessment.json", "corpus-binding.json",
    "analytical-bindings.yaml")} | {"docs/terroir-final-assessment.md"}

EXTRA = {"acceptance_checks", "external_link_condition", "v1_assessment"}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def verify_pins(spec):
    require(set(spec["source_pins"]) == INPUTS, "Incomplete accepted input pins")
    for path, pin in spec["source_pins"].items():
        require(pin["path"] == path and pin["commit"] == ACCEPTED,
                "Input path or accepted revision changed: " + path)
        require(sha256((ROOT / path).read_bytes()).hexdigest() == pin["sha256"],
                "Pinned input changed: " + path)


def resolved_contract(spec, original, interface):
    """Use original typed values, applicability and common/pathway gates.

    Replace the role-specific checks with the V1 refined set. Scope/grain and
    stable proposal IDs remain unchanged. Consumers use the effective contract
    for new claims; historical #271 examples replay against their old contract.
    """
    contract, definitions = deepcopy(interface), deepcopy(original)
    definitions["version"] = spec["version"]
    definitions["elements"] = [
        {k: v for k, v in e.items() if k not in EXTRA} for e in spec["elements"]
    ]
    by_id = {e["id"]: e for e in spec["elements"]}
    for row in contract["elements"]:
        row["role_checks"] = by_id[row["proposal_id"]]["acceptance_checks"]
    return contract, definitions


def validate_roles(spec, base, interface, integrated, feedback, core):
    old = {e["id"]: e for e in base["elements"]}
    role_checks = {r["proposal_id"]: r for r in interface["elements"]}
    new = {e["id"]: e for e in spec["elements"]}
    require(len(new) == len(spec["elements"]) == 11 and new.keys() == old.keys(),
            "Must retain exactly the eleven proposed IDs")
    old_item = read_json(PROPOSAL / "specification.schema.json")["properties"]["elements"]["items"]
    require(integrated["feedback"]["occurrences"] == feedback["occurrences"],
            "Occurrence ledger does not agree with integrated report")
    for id_, e in new.items():
        previous = old[id_]
        validate_json({k: v for k, v in e.items() if k not in EXTRA}, old_item)
        for key in ("id", "role", "tier", "entity", "required_when", "value_schema",
                    "semantic_binding", "new_experimental_measurement_required"):
            require(e[key] == previous[key], f"Role definition drift: {id_}/{key}")
        prior = role_checks[id_]
        require(all(e["acceptance_checks"].get(k) == v for k, v in prior["role_checks"].items())
                and len(e["acceptance_checks"]) == len(prior["role_checks"]) + 1
                and e["external_link_condition"] == prior["external_link_condition"],
                "Role acceptance gates lost or changed: " + id_)
        for path in interface["pathways"].values():
            require(not set(e["acceptance_checks"]) & (set(path["checks"]) | set(interface["common_checks"])),
                    "Duplicate acquisition gate: " + id_)
        role = e["role"]
        assessment = e["v1_assessment"]
        row = integrated["feedback"]["roles"][role]
        indexes = [i for i, x in enumerate(feedback["occurrences"]) if x["proposal_id_or_registry_role"] == id_]
        occurrences = [feedback["occurrences"][i] for i in indexes]
        supplied = [x for x in occurrences if x["preservation_outcome"] == "pass"]
        require(assessment["direct_feedback_occurrence_indexes"] == indexes
                and assessment["role_preservation_occurrence_indexes"] == row["occurrence_indexes"]
                and assessment["scope_status"] == row["scope_status"]
                and assessment["structural_disposition"] == row["structural_disposition"] == core["roles"][role]["disposition"],
                "Role evidence attribution drift: " + id_)
        modes = sorted({m for x in supplied for m in x["acquisition_pathway"]})
        require(assessment["observed_acquisition_pathways"] == modes
                and not {"external", "manual"} & set(modes)
                and not assessment["manual_necessity_demonstrated"],
                "Unverified acquisition claim: " + id_)
        bio = [x for x in supplied if x["fixture_or_sqi"] == "SQI-0001/reference-complete"]
        outcome = ("route-component-supported" if any(x["scientific_outcome"] == "reference-match" for x in bio)
                   else "preserved-only" if bio else "not-demonstrated")
        require(assessment["biological_evidence"] == outcome,
                "Biological evidence overstated: " + id_)
    require(spec["baseline_and_deferred"]["deferred_field_roles"] == base["deferred_field_roles"]
            and spec["baseline_and_deferred"]["deferred_other_roles"] == base["deferred_other_roles"],
            "Deferred role disposition changed")


def validate_evidence(spec, audit, integrated, feedback, projected, method):
    evidence = spec["evidence"]
    p = evidence["projected"]
    require(p["portfolio_summary"] == [
        {"role_count": x["role_count"], "illustrative_role_burden": x["illustrative_role_burden"],
         **{k: x["candidate_projection"][k] for k in ("any_sq", "all_catalog_sq", "sqis")}}
        for x in projected["portfolios"]], "Frozen portfolio projection changed")
    den = projected["denominators"]
    require((p["catalog_sq"], p["catalog_sqi"], p["portfolio_verified_coverage"]) ==
            (den["catalog_sq"], den["catalog_sqi"], den["verified_only_coverage"])
            and p["priority_eligible_sqi"] == method["denominators"]["priority_eligible_sqi"],
            "Projected denominator or verified stratum changed")
    knees = method["descriptive_knees_on_accepted_curves"]
    require([p["field_count_knee"]] == knees["field-count"]["uniform"]["any_instance"]["candidate_budgets"]
            and [p["illustrative_burden_knee"]] == knees["reporting-burden"]["uniform"]["any_instance"]["candidate_budgets"],
            "PI elbow changed")
    priority = method["priority_diagnostics"]
    expected = {k: priority[k] for k in ("known", "unknown", "four_or_five", "complete_sqs")}
    expected.update(exactly_four=priority["score_frequencies"]["4"],
                    economic_unknown=priority["dimensions"]["economic_value"]["unknown"],
                    midpoint_academic_commercial_correlation=priority["midpoint_composite_pearson_scientific_commercial"])
    require(p["priority_diagnostics"] == expected, "Priority score diagnostics changed")
    require(audit["p4_replay_sha256"] == sha256((ROOT / "review/terroir/integrated-results.json").read_bytes()).hexdigest(),
            "Accepted P4 report does not match final audit")
    struct = evidence["structural"]
    require(struct["role_count"] == len(integrated["feedback"]["roles"]) == 66
            and struct["dispositions"] == audit["role_structure_counts"]
            and struct["scoped_preservation"] == audit["role_evidence_counts"]
            and struct["feedback_occurrences"] == len(feedback["occurrences"])
            and all(len(s["class_row_counts"]) == struct["local_mapped_classes"]
                    and s["unresolved_external_count"] == struct["unresolved_external_terms_per_snapshot"]
                    for s in integrated["semantic"].values())
            and struct["traversal_comparisons"] == sum(len(s["traversal_row_counts"]) for s in integrated["semantic"].values()),
            "Structural/semantic denominators changed")
    fixture = evidence["fixtures"]
    require(fixture["projections"] == audit["fixture_projections"] == len(integrated["p1"]["preservation"])
            and fixture["source_rows"] == sum(r["source_rows"] for r in integrated["p1"]["preservation"])
            and fixture["controls"] == audit["fixture_controls"] == len(integrated["p1"]["controls"])
            and fixture["control_dispositions"] == audit["fixture_status_counts"]
            and fixture["verified_catalog_sqis"] == integrated["p1"]["verified_sqis"] == [],
            "Fixture evidence is not verified catalog answerability")
    b, p2 = evidence["biological"], integrated["p2"]
    for k in ("eligible_pairs", "replayed_pairs", "unreplayed_pairs", "independent_sql_peak"):
        require(b[k] == audit[k], "Biological denominator/independent audit drift: " + k)
    require(b["replayed_pairs"] == 1 and b["unreplayed_pairs"] == len(integrated["remaining_eligible_context_views"])
            and b["context"] == p2["context"] and b["metrics"] == p2["metrics"]
            and b["source_observations_preserved"] == p2["source_observations_preserved"]
            and b["supporting_source_records_verified"] == p2["supporting_source_records_verified"]
            and b["units"] == p2["counts"]["experimental_unit"]
            and b["negative_controls"] == len(p2["controls"])
            and b["qualified_biological_substitutions"] == integrated["demonstrated_scientific_answerability"]["qualified_biological_substitutions"] == 0,
            "Biological scoped evidence changed")
    require(evidence["acquisition_conclusions"] == feedback["acquisition_conclusions"],
            "Acquisition evidence changed")
    handoff = spec["reference_server_handoff"]["supported_biological_route"]
    require(all(handoff[k] == p2["context"][k] for k in ("sqi", "evaluation", "context", "view"))
            and handoff["freeze_sha256"] == p2["inputs"]["freeze_sha256"],
            "Server route exceeds evidenced case")


def load_provisional():
    spec, schema = read_json(SPEC), read_json(SCHEMA)
    Draft202012Validator.check_schema(schema)
    validate_json(spec, schema)
    verify_pins(spec)
    interface, base = load_interface()
    d = ROOT / "review/terroir"
    integrated, feedback, core, audit = (read_json(d / f) for f in (
        "integrated-results.json", "integrated-feedback.json", "core-contract.json", "final-assessment.json"))
    require(spec["reference_server_handoff"]["canonical_contract"]["version"] == core["version"],
            "Server contract version drift")
    validate_roles(spec, base, interface, integrated, feedback, core)
    validate_evidence(spec, audit, integrated, feedback,
                      read_json(PROPOSAL / "assessment.json"), read_json(PROPOSAL / "methodology-assessment.json"))
    contract, definitions = resolved_contract(spec, base, interface)
    examples = read_json(PROPOSAL / spec["examples_file"])
    require(examples["version"] == spec["version"] and examples["status"] == "illustrative-not-experimental",
            "Example version/scope mismatch")
    require(len({x["id"] for x in examples["examples"]}) == len(examples["examples"]), "Duplicate example IDs")
    return spec, contract, definitions, examples["examples"]


def main():
    spec, contract, definitions, examples = load_provisional()
    for example in examples:
        require(assess_claim(example, contract, definitions) == example["expected"],
                "Unexpected example disposition: " + example["id"])
    print(f"Verified {len(spec['elements'])} retained provisional roles, {len(examples)} illustrative cases "
          "and immutable #38/#98 evidence; no universal minimum or deployment claim.")


if __name__ == "__main__":
    main()
