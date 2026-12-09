"""Build a reproducible report from a frozen catalog and screened literature."""
import argparse
from collections import Counter, defaultdict
import json
from math import isclose
from pathlib import Path
import subprocess

import yaml

ROOT = Path(__file__).resolve().parents[1]
PILOT = ROOT / "review/priorities/v0.1"


def load_catalog(revision, name):
    source = subprocess.check_output(
        ["git", "show", f"{revision}:catalog/{name}.yaml"], cwd=ROOT, text=True
    )
    return {row["id"]: row for row in yaml.safe_load(source)[name]}


def summarize(studies, questions, instances, objectives, domains, include_ambiguous=False):
    counts = {category: Counter() for category in ("objective", "sq", "sqi")}
    for intents in studies.values():
        sqs = {intent["sq"] for intent in intents if intent["status"] == "matched"}
        if include_ambiguous:
            for intent in intents:
                if intent["status"] == "ambiguous":
                    sqs.update(intent["candidates"])
        counts["sq"].update(sqs)
        counts["objective"].update({questions[sq]["objective_id"] for sq in sqs})
        counts["sqi"].update({sqi for intent in intents for sqi in intent.get("sqis", [])})

    ranking = {}
    for category, ids in (("objective", objectives), ("sq", questions), ("sqi", instances)):
        ranking[category] = {
            item: counts[category][item]
            for item in sorted(ids, key=lambda item: (-counts[category][item], item))
        }
    observed = [(key, count) for key, count in ranking["objective"].items() if count]
    # Include ties at the third-place cutoff.
    cutoff = observed[min(2, len(observed) - 1)][1] if observed else 1
    return {
        "included_studies": len(studies),
        "study_counts": ranking,
        "top_objectives_up_to_three_places_with_ties": [
            key for key, count in observed if count >= cutoff
        ],
        "objective_domain_sq_coverage": {
            objective: {
                domain: sum(
                    sq in counts["sq"]
                    for sq, question in questions.items()
                    if question["objective_id"] == objective and domain in question["domain_ids"]
                )
                for domain in sorted(domains)
            }
            for objective in sorted(objectives)
        },
    }


def weight_report(scores, scenarios, dimensions, questions, instances):
    siblings = defaultdict(list)
    for sqi, instance in instances.items():
        siblings[instance["question_id"]].append(sqi)

    def weights(raw):
        total = sum(raw.values())
        if total == 0:
            return None
        sq_weights = {sq: value / total for sq, value in raw.items()}
        objective_weights = defaultdict(float)
        for sq, value in sq_weights.items():
            objective_weights[questions[sq]["objective_id"]] += value
        return {
            "sq": sq_weights,
            "sqi": {
                sqi: sq_weights[sq] / len(sqis)
                for sq, sqis in siblings.items() for sqi in sqis
            },
            "objective": dict(objective_weights),
        }

    report = {"uniform_sq": weights(dict.fromkeys(questions, 1))}
    for scenario, coefficients in scenarios.items():
        if (
            len(coefficients) != len(dimensions)
            or any(weight < 0 for weight in coefficients)
            or not isclose(sum(coefficients), 1)
        ):
            raise ValueError(f"Invalid dimension weights for {scenario}")

        def impute(fill):
            return {
                sq: 20 * sum(
                    weight * scores.get(sq, {}).get(dimension, {}).get("value", fill)
                    for dimension, weight in zip(dimensions, coefficients)
                )
                for sq in questions
            }

        low, mid, high = (impute(fill) for fill in (0, 2.5, 5))
        report[scenario] = {
            "score_bounds": {sq: [low[sq], high[sq]] for sq in questions},
            "complete_scores": {
                sq: low[sq] for sq in questions
                if all(dimension in scores.get(sq, {}) for dimension in dimensions)
            },
            "imputed_weights": {"low": weights(low), "mid": weights(mid), "high": weights(high)},
        }
    return report


def build_report(protocol, evidence):
    if evidence["protocol_version"] != protocol["version"]:
        raise ValueError("Evidence and protocol versions differ")
    revision = protocol["catalog_commit"]
    questions = load_catalog(revision, "questions")
    instances = load_catalog(revision, "instances")
    objectives = load_catalog(revision, "objectives")
    domains = load_catalog(revision, "domains")
    if set(evidence["screen"]) != set(protocol["queries"]):
        raise ValueError("Screen and protocol queries differ")
    screened = set()
    for results in evidence["screen"].values():
        if len(results) > protocol["sample_per_query"] or len(results) != len(set(results)):
            raise ValueError("Invalid search sample")
        screened.update(results)
    records = evidence["records"]
    if screened != set(records):
        raise ValueError("Screen and evidence inventory differ")
    studies = defaultdict(list)
    recent = defaultdict(list)
    statuses = Counter()
    start, end = protocol["years"]
    for pmid, record in records.items():
        if record.get("exclusion"):
            continue
        if record["type"] != "primary" or not start <= record["year"] <= end:
            raise ValueError(f"Ineligible study {pmid}")
        for intent in record["intents"]:
            status = intent["status"]
            if status not in {"matched", "ambiguous", "unmatched", "no-relevant-question"}:
                raise ValueError(f"Unknown mapping status for {pmid}")
            if any(sq not in questions for sq in intent.get("candidates", [])):
                raise ValueError(f"Unknown SQ candidate for {pmid}")
            sq = intent.get("sq")
            if (status == "matched" and sq not in questions) or (status != "matched" and sq):
                raise ValueError(f"Invalid SQ match for {pmid}")
            for sqi in intent.get("sqis", []):
                if sqi not in instances or instances[sqi]["question_id"] != sq:
                    raise ValueError(f"SQI {sqi} does not belong to {sq}")
            statuses[status] += 1
        studies[record["study"]].extend(record["intents"])
        if record["year"] >= end - 4:
            recent[record["study"]].extend(record["intents"])

    scores = evidence.get("scores", {})
    for sq, components in scores.items():
        if sq not in questions:
            raise ValueError(f"Unknown scored SQ {sq}")
        for dimension, component in components.items():
            if dimension not in protocol["dimensions"] or not 0 <= component["value"] <= 5:
                raise ValueError(f"Invalid {dimension} score for {sq}")
            if not component["evidence"] or any(
                pmid not in records for pmid in component["evidence"]
            ):
                raise ValueError(f"Missing score provenance for {sq}")

    args = (questions, instances, objectives, domains)
    return {
        "protocol_version": protocol["version"],
        "catalog_commit": revision,
        "evidence": evidence,
        "mapping_status_counts": dict(statuses),
        "prevalence": {
            "primary": summarize(studies, *args),
            "recent_five_years": summarize(recent, *args),
            "inclusive_ambiguous_upper_sensitivity": summarize(studies, *args, include_ambiguous=True),
        },
        "weights": weight_report(scores, protocol["scenarios"], protocol["dimensions"], questions, instances),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evidence-dir", type=Path, default=PILOT)
    args = parser.parse_args()
    protocol = yaml.safe_load((args.evidence_dir / "protocol.yaml").read_text())
    evidence = yaml.safe_load((args.evidence_dir / "evidence.yaml").read_text())
    print(json.dumps(build_report(protocol, evidence), indent=2))


if __name__ == "__main__":
    main()
