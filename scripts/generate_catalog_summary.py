"""Generate or check the summary in the authoritative catalog README."""

import argparse
from collections import Counter
from pathlib import Path
import re
import sys

import yaml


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
            document = yaml.safe_load(path.read_text(encoding="utf-8"))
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
    covered = set()
    for record_id, row in collections["instances"].items():
        location = f"instances.yaml {record_id}"
        question_id = required_string(row, "question_id", location)
        if question_id not in questions:
            raise ValueError(f"{location}: unknown canonical question {question_id!r}")
        covered.add(question_id)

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
        f"- **Canonical SQs with at least one linked instance:** {len(covered)} / {len(questions)}.",
        f"- **Evaluation plans by execution status:** {breakdown(statuses)}.",
    ])
    return "\n".join(lines)


def replace_summary(readme, summary):
    marker = re.compile(r"^(?:" + re.escape(BEGIN) + "|" + re.escape(END) + r")\r?$", re.MULTILINE)
    matches = list(marker.finditer(readme))
    if [match.group().rstrip("\r") for match in matches] != [BEGIN, END]:
        raise ValueError("catalog/README.md: expected exactly one ordered pair of summary markers")
    start, finish = matches
    newline = "\r\n" if start.group().endswith("\r") else "\n"
    return readme[:start.end()] + "\n" + summary.replace("\n", newline) + newline + readme[finish.start():]


def main(argv=None, *, catalog=CATALOG):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="verify the committed summary without editing it")
    args = parser.parse_args(argv)
    path = catalog / "README.md"
    try:
        original = path.read_bytes().decode("utf-8")
        generated = replace_summary(original, build_summary(catalog))
        if original != generated:
            if args.check:
                print("Catalog summary is stale. Run python scripts/generate_catalog_summary.py.", file=sys.stderr)
                return 1
            path.write_bytes(generated.encode("utf-8"))
    except (OSError, ValueError) as exc:
        print(f"Catalog summary: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
