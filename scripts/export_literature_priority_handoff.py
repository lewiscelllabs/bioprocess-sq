"""Export the provisional #173 handoff from the archived run and reconciled ledger."""

import argparse
from collections import Counter
from hashlib import sha256
import json
from math import fsum, isclose
from pathlib import Path

from export_literature_priority_scores import PROTOCOL_DIR, ROOT, SCORE_DIR, read_yaml
from literature_priorities import load_catalog, summarize


RUN = PROTOCOL_DIR / "run"
LEDGER = PROTOCOL_DIR / "ledger-v0.2.1" / "study-ledger.json"
OUTPUT = PROTOCOL_DIR / "handoff-v0.2.1"
FILES = {
    "protocol": PROTOCOL_DIR / "protocol.yaml",
    "manifest": RUN / "manifest.json",
    "model_scores": RUN / "priority-reviews.json",
    "ledger": LEDGER,
    "feasibility": SCORE_DIR / "assessments.yaml",
}
FEASIBILITY_FIELDS = (
    "measurement_availability", "annotation_availability", "collection_burden",
    "experimental_capability", "analytical_capability",
)


def archived_dimensions(archive, revision, questions, dimensions):
    rows = {row["sq_id"]: row for row in archive["rows"]}
    if rows.keys() != questions.keys() or len(rows) != len(archive["rows"]):
        raise ValueError("The archived run must contain each pinned question exactly once")
    scores = {}
    statuses = Counter()
    for sq, row in rows.items():
        if row["catalog_commit"] != revision or set(row["scores"]) != set(dimensions):
            raise ValueError(f"Wrong catalog pin or dimension set for {sq}")
        scores[sq] = {}
        for dimension, entry in row["scores"].items():
            value = entry["value"]
            invalid = entry.get("status") == "invalid_model_output"
            if value is None:
                if entry["pmids"]:
                    raise ValueError(f"Unexpected scored evidence for blank {sq}/{dimension}")
                status = "invalid_model_output" if invalid else "unknown"
            else:
                if (invalid or type(value) is not int or not 0 <= value <= 5
                        or not entry["pmids"] or not set(entry["pmids"]) <= set(row["candidate_pmids"])):
                    raise ValueError(f"Invalid numeric entry for {sq}/{dimension}")
                status = "numeric"
            bounds = entry.get("bounds", [value, value] if value is not None else [0, 5])
            if value is not None and not 0 <= bounds[0] <= value <= bounds[1] <= 5:
                raise ValueError(f"Invalid score bounds for {sq}/{dimension}")
            scores[sq][dimension] = dict(entry, status=status, bounds=bounds)
            statuses[status] += 1
    if (len(rows), statuses["numeric"]) != (archive["questions_reviewed"], archive["dimensions_scored"]):
        raise ValueError("Archived summary counts disagree with the dimension rows")
    return scores, {status: statuses[status] for status in ("numeric", "unknown", "invalid_model_output")}


def eligible_siblings(questions, instances, evaluations):
    siblings = {sq: [] for sq in questions}
    for sqi, instance in sorted(instances.items()):
        assessment = evaluations.get(instance.get("evaluation_id"), {})
        if (instance["question_id"] in siblings and instance["status"] == "specified"
                and assessment.get("instance_id") == sqi):
            siblings[instance["question_id"]].append(sqi)
    return siblings


def top_three(ranking):
    ordered = [(key, value) for key, value in ranking.items() if value > 0]
    if not ordered:
        return []
    cutoff = ordered[min(2, len(ordered) - 1)][1]
    return [key for key, value in ordered if isclose(value, cutoff) or value > cutoff]


def ranked(values):
    return dict(sorted(values.items(), key=lambda item: (-item[1], item[0])))


def allocation(raw, by_objective, siblings):
    denominator = fsum(raw.values())
    if denominator == 0:
        return {"score_sum": denominator, "weights": None, "top_objectives": []}
    sq = ranked({key: score / denominator for key, score in raw.items()})
    objective = ranked({key: fsum(sq[parent] for parent in parents) for key, parents in by_objective.items()})
    sqi = {child: sq[parent] / len(children) for parent, children in siblings.items() for child in children}
    unallocated = {parent: sq[parent] for parent, children in siblings.items() if not children}
    return {
        "score_sum": denominator,
        "weights": {"sq": sq, "objective": objective, "sqi": sqi, "unallocated_by_sq": unallocated},
        "top_objectives": top_three(objective),
    }


def value_scenario(scores, dimensions, coefficients, fills, by_objective, siblings, *, include_details=True):
    if len(coefficients) != len(dimensions) or min(coefficients) < 0 or not isclose(fsum(coefficients), 1):
        raise ValueError("Invalid dimension coefficients")

    def score(row, select):
        return 20 * fsum(weight * select(row[dim]) for dim, weight in zip(dimensions, coefficients))

    imputed = {
        str(fill): allocation(
            {sq: score(row, lambda entry: fill if entry["value"] is None else entry["value"])
             for sq, row in scores.items()}, by_objective, siblings
        )
        for fill in fills
    }
    result = {
        "coefficients": dict(zip(dimensions, coefficients)),
        "unknown_score_sensitivity": imputed,
    }
    if not include_details:
        return result

    complete = ranked({
        sq: score(row, lambda entry: entry["value"]) for sq, row in scores.items()
        if all(entry["value"] is not None for entry in row.values())
    })
    bounds = {
        sq: [score(row, lambda entry: entry["bounds"][end]) for end in (0, 1)]
        for sq, row in scores.items()
    }
    return {
        **result,
        "complete_scores": complete,
        "score_bounds": bounds,
        "objective_mean_score_bounds": {
            objective: [fsum(bounds[sq][end] for sq in parents) / len(parents) for end in (0, 1)]
            if parents else None
            for objective, parents in by_objective.items()
        },
        "supported_range_sensitivity": {
            name: allocation({sq: ends[end] for sq, ends in bounds.items()}, by_objective, siblings)
            for end, name in enumerate(("all_lower", "all_upper"))
        },
    }


def prevalence_views(ledger, protocol, questions, instances, objectives, domains):
    studies = ledger["studies"]
    args = (questions, instances, objectives, domains)
    intents = {key: row["intents"] for key, row in studies.items()}
    primary = summarize(intents, *args)
    demand = ledger["demand"]
    if (primary["included_studies"], primary["study_counts"]) != (demand["included_studies"], demand["study_counts"]):
        raise ValueError("Study counts or denominator disagree with the reconciled ledger")
    for sq, count in primary["study_counts"]["sq"].items():
        study_ids = {key for key, rows in intents.items()
                     if any(row["status"] == "matched" and row["sq"] == sq for row in rows)}
        if count != len(study_ids) or sorted(study_ids) != demand["reconciliation_by_sq"][sq]["eligible_matched_study_ids"]:
            raise ValueError(f"Study IDs do not reconcile for {sq}")

    plausible = {
        key: [dict(row, candidates=[row["sq"]]) if row["status"] == "ambiguous" else row for row in rows]
        for key, rows in intents.items()
    }
    recent_year = protocol["time_windows"]["recent"][0][:4]
    recent = {key: intents[key] for key, row in studies.items() if row["earliest_year"] >= recent_year}
    unresolved = {key: [] for key, row in ledger["publications"].items() if row["eligibility"] == "unresolved"}
    views = {
        "primary": primary,
        "recent_only": summarize(recent, *args),
        "plausible_ambiguous_parent": summarize(plausible, *args, include_ambiguous=True),
        "possible_campaign_overlap": demand["possible_overlap_sensitivity"],
        "unresolved_eligibility_denominator_only": summarize({**intents, **unresolved}, *args),
    }
    for interface in protocol["databases"]:
        source = {key: intents[key] for key, row in studies.items()
                  if any(cell.split("|")[0] == interface for cell in row["source_cells"])}
        views[f"{interface}_only"] = summarize(source, *args)
    for view in views.values():
        # Rank from counts so overlap starts from the same tie rule.
        view["top_objectives_up_to_three_places_with_ties"] = top_three(ranked(view["study_counts"]["objective"]))
    return views


def feasibility_profiles(questions, assessments, ledger):
    included_pmids = {
        row["identifiers"]["pmid"] for row in ledger["publications"].values() if row["eligibility"] == "included"
    }
    profiles = {}
    for sq in sorted(questions):
        existing = assessments.get(sq, {}).get("feasibility")
        if existing:
            *values, rationale, pmids = existing
        else:
            values = ["unknown"] * len(FEASIBILITY_FIELDS)
            rationale, pmids = "No feasibility profile in the interim assessment.", []
        profiles[sq] = {
            **dict(zip(FEASIBILITY_FIELDS, values)), "rationale": rationale, "pmids": pmids,
            "cited_pmids_outside_eligible_ledger": [pmid for pmid in pmids if str(pmid) not in included_pmids],
            "source": "interim_v0.2_assessments" if existing else None,
        }
    return profiles


def build_exports():
    protocol = read_yaml(FILES["protocol"])
    manifest, archive, ledger = (json.loads(FILES[key].read_bytes()) for key in ("manifest", "model_scores", "ledger"))
    revision = protocol["catalog_commit"]
    if (manifest["catalog_commit"] != revision or ledger["catalog_commit"] != revision
            or ledger["protocol_commit"] != manifest["protocol_commit"]):
        raise ValueError("The ledger and archived run must use the registered catalog and protocol pins")
    questions, instances, evaluations, objectives, domains = (
        load_catalog(revision, name) for name in ("questions", "instances", "evaluations", "objectives", "domains")
    )
    dimensions = protocol["dimensions"]
    scores, statuses = archived_dimensions(archive, revision, questions, dimensions)
    siblings = eligible_siblings(questions, instances, evaluations)
    by_objective = {obj: [] for obj in objectives}
    for sq, question in sorted(questions.items()):
        by_objective[question["objective_id"]].append(sq)

    views = prevalence_views(ledger, protocol, questions, instances, objectives, domains)
    strict = views["primary"]
    known_counts = {sq: sum(entry["value"] is not None for entry in row.values()) for sq, row in scores.items()}
    coverage = {
        "canonical_sqs": len(questions),
        "pinned_sqis": len(instances),
        "eligible_sqis": sum(map(len, siblings.values())),
        "dimensions": statuses,
        "complete_sqs": sum(count == len(dimensions) for count in known_counts.values()),
        "by_objective": {
            obj: {
                "pinned_sqs": len(parents),
                "strictly_observed_sqs": sum(strict["study_counts"]["sq"][sq] > 0 for sq in parents),
                "complete_scores": sum(known_counts[sq] == len(dimensions) for sq in parents),
                "partial_scores": sum(0 < known_counts[sq] < len(dimensions) for sq in parents),
                "no_numeric_scores": sum(known_counts[sq] == 0 for sq in parents),
            }
            for obj, parents in by_objective.items()
        },
        "objective_domain_cells": {
            obj: {domain: {"observed_sqs": strict["objective_domain_sq_coverage"][obj][domain],
                           "pinned_sqs": sum(domain in questions[sq]["domain_ids"] for sq in parents)}
                  for domain in sorted(domains)}
            for obj, parents in by_objective.items()
        },
        "any_eligible_instance_observed_sqs": sum(
            any(strict["study_counts"]["sqi"][sqi] for sqi in children) for children in siblings.values()
        ),
        "all_eligible_instances_observed_sqs": sum(
            bool(children) and all(strict["study_counts"]["sqi"][sqi] for sqi in children)
            for children in siblings.values()
        ),
    }
    scenarios = protocol["scenarios"]
    fills = protocol["unknown_score_sensitivity"]
    args = (fills, by_objective, siblings)
    named = {name: value_scenario(scores, dimensions, coefficients, *args) for name, coefficients in scenarios.items()}
    interpolation = {
        target: {
            str(fraction): value_scenario(
                scores, dimensions,
                [start + fraction * (end - start) for start, end in zip(scenarios["balanced"], scenarios[target])],
                *args, include_details=False,
            )
            for fraction in protocol["weight_interpolation_fractions"]
        }
        for target in ("scientific", "commercial")
    }
    demand_flags = ledger["demand"]["ineligible_archived_demand_sources"]
    flagged_demand_unknown = {
        sq: dict(row, demand=dict(row["demand"], value=None, bounds=[0, 5])) if sq in demand_flags else row
        for sq, row in scores.items()
    }
    metadata = {
        "version": "0.2.1", "status": "provisional_pending_independent_audit",
        "catalog_commit": revision, "protocol_commit": ledger["protocol_commit"],
    }
    return {
        "evidence.json": {
            **metadata,
            "inputs": {key: {"path": str(path.relative_to(ROOT)), "sha256": sha256(path.read_bytes()).hexdigest()}
                       for key, path in FILES.items()},
            "corpus": {key: ledger[key] for key in ("recent_end", "selected_slots", "complete_cells",
                                                    "publication_dispositions", "eligible_intent_dispositions",
                                                    "coverage_by_cell", "campaign_evidence")},
            "coverage": coverage,
            "prevalence": views,
            "sq": {
                sq: {"objective": questions[sq]["objective_id"], "eligible_sqis": siblings[sq],
                     "dimensions": row, "observed_studies": strict["study_counts"]["sq"][sq],
                     "demand_reconciliation": ledger["demand"]["reconciliation_by_sq"][sq],
                     "ineligible_archived_demand_sources": demand_flags.get(sq, {})}
                for sq, row in scores.items()
            },
        },
        "weights.json": {
            **metadata,
            "uniform_sq": allocation(dict.fromkeys(questions, 1), by_objective, siblings),
            "scenarios": named,
            "stakeholder_interpolation": interpolation,
            "flagged_demand_as_unknown_sensitivity": {
                name: value_scenario(flagged_demand_unknown, dimensions, coefficients, *args, include_details=False)
                for name, coefficients in scenarios.items()
            },
        },
        "feasibility.json": {
            **metadata,
            "sq": feasibility_profiles(questions, read_yaml(FILES["feasibility"])["assessments"], ledger),
        },
    }


def render_exports():
    return {name: json.dumps(value, ensure_ascii=False, indent=2) + "\n"
            for name, value in build_exports().items()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Verify that the committed exports reproduce exactly.")
    parser.add_argument("--output-dir", type=Path, default=OUTPUT)
    args = parser.parse_args()
    for name, data in render_exports().items():
        path = args.output_dir / name
        if args.check:
            if not path.is_file() or path.read_bytes() != data.encode("utf-8"):
                parser.exit(1, f"{path} is stale. Regenerate it without --check.\n")
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data.encode("utf-8"))


if __name__ == "__main__":
    main()
