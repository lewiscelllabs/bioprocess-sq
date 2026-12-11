"""Validate and export the interim v0.2 literature scores for the pinned catalog."""
import argparse
import csv
import io
from pathlib import Path

import yaml

from literature_priorities import load_catalog, weight_report


ROOT = Path(__file__).resolve().parents[1]
PROTOCOL_DIR = ROOT / "review/priorities/v0.2"
SCORE_DIR = ROOT / "catalog/priorities/v0.2"
CONFIDENCE = {"low", "medium", "high"}


def read_yaml(path):
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def validated_scores(assessments, questions, dimensions, selected_pmids):
    scores = {}
    for sq, assessment in assessments.items():
        if sq not in questions:
            raise ValueError(f"Unknown SQ {sq}")
        mappings = assessment["mappings"]
        for pmid, mapping in mappings.items():
            if (
                pmid not in selected_pmids
                or mapping["status"] not in {"matched", "ambiguous"}
                or not all(mapping[field] for field in ("intent", "locator", "critic"))
            ):
                raise ValueError(f"Invalid evidence mapping for {sq} and PMID {pmid}")
        eligible = {pmid for pmid, mapping in mappings.items() if mapping["status"] == "matched"}
        components = scores[sq] = {}
        for dimension, (value, confidence, pmids, rationale) in assessment["scores"].items():
            if (
                dimension not in dimensions
                or type(value) is not int
                or not 0 <= value <= 5
                or confidence not in CONFIDENCE
                or not pmids
                or not set(pmids) <= eligible
                or not rationale
            ):
                raise ValueError(f"Invalid {dimension} score for {sq}")
            components[dimension] = {"value": value}
        measurement, annotation, burden, experimental, analytical, rationale, pmids = assessment["feasibility"]
        availability = {"available", "partial", "unavailable", "unknown"}
        if (
            any(value not in availability for value in (measurement, annotation, experimental, analytical))
            or burden not in CONFIDENCE | {"unknown"}
            or not rationale
            or (not pmids and (eligible or any(value != "unknown" for value in (measurement, annotation, burden, experimental, analytical))))
            or not set(pmids) <= eligible
        ):
            raise ValueError(f"Invalid feasibility profile for {sq}")
    return scores


def export(protocol, assessments, selected_pmids):
    revision = protocol["catalog_commit"]
    questions = load_catalog(revision, "questions")
    instances = load_catalog(revision, "instances")
    dimensions = protocol["dimensions"]
    scores = validated_scores(assessments, questions, dimensions, selected_pmids)
    weights = weight_report(scores, protocol["scenarios"], dimensions, questions, instances)
    output = io.StringIO()
    writer = csv.writer(output, delimiter="\t", lineterminator="\n")
    scenario_columns = [
        f"{name}_{metric}"
        for name in protocol["scenarios"]
        for metric in ("point", "lower", "upper")
    ]
    writer.writerow(["sq_id", "objective_id", "status", *dimensions, *scenario_columns, "uniform_sq"])
    for sq, question in sorted(questions.items()):
        row = scores.get(sq, {})
        if len(row) == len(dimensions):
            status = "complete_provisional"
        elif row:
            status = "partial"
        elif sq in assessments:
            status = "ambiguous_evidence"
        else:
            status = "unconfirmed"
        cells = [sq, question["objective_id"], status]
        cells.extend(row.get(dimension, {}).get("value", "") for dimension in dimensions)
        for name in protocol["scenarios"]:
            scenario = weights[name]
            point = scenario["complete_scores"].get(sq)
            lower, upper = scenario["score_bounds"][sq]
            cells.extend(("" if point is None else round(point, 6), round(lower, 6), round(upper, 6)))
        cells.append(f"{weights['uniform_sq']['sq'][sq]:.12f}")
        writer.writerow(cells)
    return output.getvalue()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    protocol = read_yaml(PROTOCOL_DIR / "protocol.yaml")
    with (PROTOCOL_DIR / "run/screening.tsv").open(encoding="utf-8", newline="") as source:
        selected_pmids = {
            int(row["pmid"])
            for row in csv.DictReader(source, delimiter="\t")
            if row["pmid"] and row["disposition"] in {"included_preliminary", "needs_full_text"}
        }
    assessments = read_yaml(SCORE_DIR / "assessments.yaml")["assessments"]
    output = export(protocol, assessments, selected_pmids)
    path = SCORE_DIR / "sq-scores.tsv"
    if args.check:
        if path.read_text(encoding="utf-8") != output:
            parser.exit(1, "The catalog score export is stale. Regenerate it without --check.\n")
    else:
        path.write_text(output, encoding="utf-8")


if __name__ == "__main__":
    main()
