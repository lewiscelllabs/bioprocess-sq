"""Generate or check the summary in the authoritative catalog README."""

import argparse
from collections import Counter, defaultdict
import csv
import io
import json
import hashlib
from pathlib import Path
import re
import sys
from statistics import median

import yaml

if __package__:
    from .catalog_yaml import safe_load
else:
    from catalog_yaml import safe_load


CATALOG = Path(__file__).resolve().parents[1] / "catalog"
BEGIN = "<!-- BEGIN GENERATED CATALOG SUMMARY -->"
END = "<!-- END GENERATED CATALOG SUMMARY -->"
COLLECTIONS = {
    "objectives": "Objectives",
    "domains": "Domains",
    "patterns": "Question patterns (SQPs)",
    "questions": "Canonical scientific questions (SQs)",
    "instances": "Question instances (SQIs)",
    "evaluations": "Evaluation plans",
    "supporting": "Supporting records (excluded from canonical SQs)",
}


def required_string(row, key, location):
    value = row.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{location}: expected a nonempty string for {key}")
    return value


def load_catalog(catalog):
    collections = {}
    metadata = {}
    seen = {}
    for key in COLLECTIONS:
        path = catalog / f"{key}.yaml"
        try:
            document = safe_load(path.read_text(encoding="utf-8"))
        except yaml.YAMLError as exc:
            raise ValueError(f"{path.name}: invalid YAML: {exc}") from exc
        if not isinstance(document, dict) or not isinstance(document.get(key), list):
            raise ValueError(f"{path.name}: expected a top-level {key} array")
        for field in ("schema_version", "catalog_version", "status"):
            value = required_string(document, field, path.name)
            if metadata.setdefault(field, value) != value:
                raise ValueError(f"{path.name}: inconsistent {field} ({value!r}; expected {metadata[field]!r})")

        rows = {}
        for index, row in enumerate(document[key], start=1):
            location = f"{path.name} record {index}"
            if not isinstance(row, dict):
                raise ValueError(f"{location}: expected a mapping")
            record_id = required_string(row, "id", location)
            if record_id in seen:
                raise ValueError(f"{location}: duplicate ID {record_id!r} (also in {seen[record_id]})")
            seen[record_id] = location
            rows[record_id] = row
        collections[key] = rows
    return collections, metadata


def build_summary(catalog):
    collections, metadata = load_catalog(catalog)
    questions = collections["questions"]
    scopes = Counter(
        required_string(row, "scope", f"questions.yaml {record_id}")
        for record_id, row in questions.items()
    )
    statuses = Counter(
        required_string(row, "execution_status", f"evaluations.yaml {record_id}")
        for record_id, row in collections["evaluations"].items()
    )
    children = group_instances(collections)
    counts = [len(children[question_id]) for question_id in questions]
    buckets = Counter(
        "1" if count == 1 else "2–5" if count <= 5 else "6–10" if count <= 10 else ">10"
        for count in counts if count
    )
    distribution = ", ".join(f"{label} ({buckets[label]})" for label in ("1", "2–5", "6–10", ">10"))
    covered = sum(count > 0 for count in counts)
    lines = [
        "## Catalog summary",
        "",
        f"Catalog version: `{metadata['catalog_version']}` · "
        f"Schema version: `{metadata['schema_version']}` · Status: `{metadata['status']}`",
        "",
        "| Record type | Source | Count |",
        "| --- | --- | ---: |",
    ]
    for key, label in COLLECTIONS.items():
        lines.append(f"| {label} | [{key}.yaml]({key}.yaml) | {len(collections[key])} |")

    def breakdown(counts):
        return ", ".join(f"`{key}` ({count})" for key, count in sorted(counts.items())) or "None"

    lines.extend([
        "",
        f"- **Canonical SQs by scope:** {breakdown(scopes)}.",
        f"- **Canonical SQs with at least one linked instance:** {covered} / {len(questions)}.",
        f"- **Canonical SQs by number of instances:** {distribution}; 0 ({counts.count(0)}).",
        f"- **SQIs per canonical SQ (min / median / max):** "
        f"{min(counts, default=0)} / {median(counts) if counts else 0:g} / {max(counts, default=0)}.",
        f"- **Evaluation plans by execution status:** {breakdown(statuses)}.",
    ])
    return "\n".join(lines)


def build_v1_summary(root):
    """Describe live records and accepted evidence without recomputing science."""
    collections, metadata = load_catalog(root / "catalog")

    def read(path):
        return json.loads((root / path).read_text(encoding="utf-8"))

    evidence = read("review/terroir/reuse-assessment.json")
    for path, digest in evidence["pins"].items():
        if hashlib.sha256((root / path).read_bytes()).hexdigest() != digest:
            raise ValueError(f"Accepted reuse evidence pin mismatch: {path}")
    summary = evidence["summary"]
    elbow = next(row for row in evidence["portfolios"]
                 if row["portfolio"] == "#98 uniform 7-role portfolio")
    projection = elbow["projection"]
    mis = read("review/miaybe-proposal/provisional-specification.json")
    cdm = read("review/terroir/core-contract.json")
    interface = read("review/miaybe-proposal/reporting-interface.json")
    registry = read("review/requirements/registry.json")
    fixture_results = [row for path in ("benchmarks/results.json",
                                       "benchmarks/characterization_results.json")
                       for row in read(path)]
    scopes = Counter(row["scope"] for row in collections["questions"].values())
    statuses = Counter(row["execution_status"] for row in collections["evaluations"].values())
    return "\n".join([
        "## Current catalog and V1 evidence",
        "",
        f"**Live catalog:** `{metadata['catalog_version']}` (schema `{metadata['schema_version']}`; "
        f"`{metadata['status']}`). {len(collections['questions'])} canonical SQs "
        f"({', '.join(f'{n} {scope}' for scope, n in sorted(scopes.items()))}), "
        f"{len(collections['instances'])} SQIs, {len(collections['evaluations'])} evaluation plans, "
        f"{len(collections['patterns'])} patterns, {len(collections['objectives'])} objectives "
        f"and {len(collections['domains'])} domains. Evaluation status: "
        f"{', '.join(f'{n} {status}' for status, n in sorted(statuses.items()))}. "
        "See the [catalog summary](catalog/README.md).",
        "",
        f"**Contracts:** independent requirements registry `{registry['version']}` "
        f"({len(registry['elements'])} candidate roles); MIAYBE `{mis['version']}` "
        f"({len(mis['elements'])} conditional roles, not mandatory manual fields); "
        f"reporting interface `{interface['version']}`; TERROIR `{cdm['version']}`.",
        "",
        f"**Historical fixture execution:** {sum(row['passed'] is True for row in fixture_results)}"
        f"/{len(fixture_results)} recorded passes in the "
        "[legacy results](benchmarks/results.json) and "
        "[characterization results](benchmarks/characterization_results.json). "
        "These are not MIAYBE-first matches.",
        "",
        f"**Accepted V1 reuse snapshot:** [assessment `{evidence['version']}`](review/terroir/reuse-assessment.json), "
        f"input commit [`{evidence['accepted_commit'][:7]}`](https://github.com/lewiscelllabs/bioprocess-sq/commit/{evidence['accepted_commit']}). "
        f"Of {summary['attempted']} selected distinct SQIs, {summary['matched']} independently matched "
        f"and {summary['abstained']} justified abstentions; {summary['untested']}/{summary['sqi']} "
        "snapshot SQIs were untested in this pathway. "
        f"Demonstrated any-instance SQ coverage: {summary['matched_any_sq']}/{summary['sq']}; "
        f"all-instance: {summary['matched_all_sq']}/{summary['sq']}. "
        f"Biological view pairs: {summary['biological_matched']}/{summary['biological_pairs']} matched "
        "(overlapping SQIs, not additional distinct answers).",
        "",
        f"**Conditional projection:** the {elbow['role_count']}-role candidate elbow projects "
        f"{projection['any_sq']}/{projection['eligible_sq']} any-instance SQs, "
        f"{projection['all_catalog_sq']}/{summary['sq']} all-instance SQs and "
        f"{projection['sqis']}/{projection['eligible_sqi']} SQIs. "
        f"Of the observed matches, {elbow['projected_and_matched']}/{summary['matched']} "
        "agree with the projection and "
        f"{elbow['matched_with_observed_used_roles_contained']}/{summary['matched']} "
        "have observed satisfied role sets contained in the portfolio. "
        "This is not experimentally verified reduced-budget answerability or minimum reporting burden. "
        "Snapshot denominators do not change with catalog admissions.",
    ]) + "\n"


def group_instances(collections):
    children = defaultdict(list)
    for instance_id, row in collections["instances"].items():
        location = f"instances.yaml {instance_id}"
        question_id = required_string(row, "question_id", location)
        if question_id not in collections["questions"]:
            raise ValueError(f"{location}: unknown canonical question {question_id!r}")
        children[question_id].append(row)
    return children


def build_instance_index(catalog):
    collections, _ = load_catalog(catalog)
    children = group_instances(collections)
    output = io.StringIO(newline="")
    writer = csv.writer(output, delimiter="\t")
    writer.writerow(["SQ", "Objective", "Domain", "Canonical question", "SQI", "Instance",
                     "Evaluation", "Design status", "Review status", "Evaluation execution status"])
    for question_id, question in sorted(collections["questions"].items()):
        parent = [question_id, question["objective_id"], ", ".join(question["domain_ids"]),
                  question["question"]]
        for instance in sorted(children[question_id], key=lambda row: row["id"]):
            evaluation_id = instance["evaluation_id"]
            evaluation = collections["evaluations"].get(evaluation_id)
            if evaluation_id and (evaluation is None or evaluation["instance_id"] != instance["id"]):
                raise ValueError(f"{instance['id']}: broken evaluation link {evaluation_id!r}")
            writer.writerow(parent + [
                instance["id"], instance["question"], evaluation_id,
                instance["design_status"], instance["review_status"],
                evaluation["execution_status"] if evaluation else "",
            ])
        if not children[question_id]:
            writer.writerow(parent + [""] * 6)
    return output.getvalue()


def replace_summary(readme, summary):
    marker = re.compile(r"^(?:" + re.escape(BEGIN) + "|" + re.escape(END) + r")\r?$", re.MULTILINE)
    matches = list(marker.finditer(readme))
    if [match.group().rstrip("\r") for match in matches] != [BEGIN, END]:
        raise ValueError("catalog/README.md: expected exactly one ordered pair of summary markers")
    start, finish = matches
    newline = "\r\n" if start.group().endswith("\r") else "\n"
    return readme[:start.end()] + "\n" + summary.replace("\n", newline) + newline + readme[finish.start():]


def main(argv=None, *, catalog=CATALOG, index_path=None, v1=False):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="verify the committed summary without editing it")
    args = parser.parse_args(argv)
    path = catalog / "README.md"
    try:
        original = path.read_bytes().decode("utf-8")
        generated = replace_summary(original, build_summary(catalog))
        outputs = {path: generated.encode("utf-8")}
        if index_path is not None:
            outputs[index_path] = build_instance_index(catalog).encode("utf-8")
        if v1:
            root = catalog.parent
            readme = root / "README.md"
            outputs[readme] = replace_summary(readme.read_text(encoding="utf-8"),
                                               build_v1_summary(root)).encode("utf-8")
        for target, contents in outputs.items():
            previous = target.read_bytes() if target.exists() else None
            if previous == contents:
                continue
            if args.check:
                label = "Catalog summary" if target == path else str(target)
                print(f"{label} is stale. Run python scripts/generate_catalog_summary.py.", file=sys.stderr)
                return 1
            target.write_bytes(contents)
    except (OSError, ValueError, KeyError, StopIteration, TypeError) as exc:
        print(f"Catalog summary: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(index_path=CATALOG.parent / "docs" / "instance_index.tsv", v1=True))
