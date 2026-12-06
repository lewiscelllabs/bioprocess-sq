"""Report local, advisory SQI sibling comparisons for a catalog or candidate batch."""

import argparse
import json
from pathlib import Path

from jsonschema import Draft202012Validator
import yaml

from generate_review_packets import ROOT, json_text, load_yaml, unique_index
from review_preflight import finding
from sqi_comparison import RULES, sibling_comparisons


def read_collection(directory, name):
    path = directory / f"{name}.yaml"
    document = load_yaml(path)
    schema = json.loads((ROOT / "schemas" / f"{name}.schema.json").read_text(encoding="utf-8"))
    error = next(Draft202012Validator(schema).iter_errors(document), None)
    if error:
        field = ".".join(map(str, error.absolute_path)) or name
        raise ValueError(f"{path}: invalid {field} ({error.validator})")
    return unique_index(document[name], name)


def report(catalog_dir, batch_dir=None):
    instances = read_collection(catalog_dir, "instances")
    evaluations = read_collection(catalog_dir, "evaluations")
    candidate_ids = None
    if batch_dir is not None:
        candidates = read_collection(batch_dir, "instances")
        plans = read_collection(batch_dir, "evaluations")
        for existing, proposed in ((instances, candidates), (evaluations, plans)):
            collisions = existing.keys() & proposed.keys()
            if collisions:
                raise ValueError(f"Batch IDs already in the catalog: {', '.join(sorted(collisions))}")

        questions = read_collection(catalog_dir, "questions")
        for instance in candidates.values():
            if instance["question_id"] not in questions:
                raise ValueError(f"{instance['id']}: unknown parent {instance['question_id']}")
        for evaluation in plans.values():
            instance = candidates.get(evaluation["instance_id"])
            if instance is None or instance["evaluation_id"] != evaluation["id"]:
                raise ValueError(f"{evaluation['id']}: no reciprocal batch SQI reference")
        instances.update(candidates)
        evaluations.update(plans)
        candidate_ids = candidates.keys()

    findings = []
    differences = []
    for subject, rule, evidence in sibling_comparisons(instances.values(), evaluations, candidate_ids):
        if rule == "sqi-binding-differences":
            differences.append({"record_id": subject, **evidence})
        else:
            findings.append(finding(subject, subject, rule, "scientific", evidence, RULES[rule]))
    return {"pairs_compared": len(findings) + len(differences), "findings": findings, "binding_differences": differences}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--catalog-dir", type=Path, default=ROOT / "catalog", help="baseline catalog directory")
    parser.add_argument("--batch-dir", type=Path, help="directory with candidate instances.yaml and evaluations.yaml")
    args = parser.parse_args()
    try:
        print(json_text(report(args.catalog_dir, args.batch_dir)))
    except (OSError, ValueError, yaml.YAMLError) as error:
        parser.exit(2, f"{error}\n")


if __name__ == "__main__":
    main()
