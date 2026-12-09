"""Validate a complete decision export and print a Git patch without writing files."""

import argparse
from collections import defaultdict
from difflib import unified_diff
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
import unicodedata

from jsonschema import Draft202012Validator, FormatChecker
import yaml

from catalog_yaml import safe_load
from generate_review_packets import PAIRS, ROOT, build_review, git

QUESTIONS = "catalog/questions.yaml"
INSTANCES = "catalog/instances.yaml"
MAX_BYTES = 5 * 1024 * 1024


def read_input(path):
    with path.open("rb") as stream:
        data = stream.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise ValueError(f"{path.name}: input exceeds 5 MiB")
    return data


def unique_mapping(entries):
    result = {}
    for key, value in entries:
        if key in result:
            raise ValueError("Duplicate input mapping key")
        result[key] = value
    return result


class ManifestLoader(yaml.SafeLoader):
    def construct_mapping(self, node, deep=False):
        return unique_mapping(self.construct_pairs(node, deep=deep))


def load_json(data):
    return json.loads(data, object_pairs_hook=unique_mapping)


def validate_export(export):
    schema = json.loads((ROOT / "schemas/review-decisions.schema.json").read_text())
    validator = Draft202012Validator(schema, format_checker=FormatChecker())
    error = next(validator.iter_errors(export), None)
    if error:
        location = ".".join(map(str, error.absolute_path)) or "export"
        raise ValueError(f"{location}: invalid or incomplete decision export ({error.validator})")


def audit_path(name):
    normalized = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode()
    slug = re.sub(r"[^a-z0-9]+", "-", normalized.lower()).strip("-")[:100].rstrip("-")
    if not slug:
        raise ValueError("Review name needs a letter or digit usable in the audit filename")
    return f"review/decisions/{slug}.md"


def proposed_changes(export, review, audit, *, legacy=False):
    queue = {row["id"]: row for row in review["queue"]}
    session = review["session"]
    if (export["scope_ids"] != sorted(queue)
            or export["review_name"] != session["name"]
            or export["source_sha"] != session["source_sha"]
            or export["catalog_version"] != session["catalog_version"]):
        raise ValueError("Export identity or scope differs from the full pinned manifest")
    edits = defaultdict(dict)
    seen = set()
    notes = []
    for decision in sorted(export["decisions"], key=lambda row: row["record_id"]):
        record_id = decision["record_id"]
        row = queue.get(record_id)
        if row is None or record_id in seen:
            raise ValueError(f"Duplicate or out-of-scope decision: {record_id}")
        seen.add(record_id)
        if decision["reviewer"] not in session["reviewers"]:
            raise ValueError(f"Reviewer is not assigned in the manifest for {record_id}")
        if row["kind"] != decision["record_type"]:
            raise ValueError(f"Record type mismatch for {record_id}")
        records = review["packets"][record_id]["catalog_records"]
        if any(item["instance"]["id"] == record_id and item["execution"]["status"] == "withheld"
               for item in records["instances"]):
            raise ValueError(f"Evidence is withheld for {record_id}; use authorized human review")

        old = row["review_status"]
        requested = decision["decision"]
        new = old if legacy and requested in {"pending", "deferred"} else requested
        if old == "approved" and new != old:
            raise ValueError(f"Prior approval on {record_id} requires separate human adjudication")
        if new != old:
            fields = {"review_status": new}
            if row["kind"] == "SQ":
                fields["review_note"] = f"Human decision and rationale recorded in {audit}."
            edits[QUESTIONS if row["kind"] == "SQ" else INSTANCES][record_id] = fields

        candidates = {item["question"]["id"]: item["assessment"] for item in records["related_questions"]}
        for pair in decision["equivalence"]:
            candidate = candidates.get(pair["candidate_id"])
            if candidate is None:
                raise ValueError(f"Pair is excluded or absent from pinned evidence for {record_id}")
            key = (candidate["left_id"], candidate["right_id"])
            reverse = key[::-1]
            previous = candidate.get("human_decision")
            unresolved = isinstance(previous, dict) and previous.get("relation") in {"deferred", "disputed"}
            if key in edits[PAIRS] or reverse in edits[PAIRS] or (previous is not None and not unresolved):
                raise ValueError(f"Duplicate, conflicting or previously adjudicated pair: {key}")
            assessment = {
                **pair, "subject_id": record_id, "reviewer": decision["reviewer"],
                "date": decision["date"], "decision_record": audit,
            }
            if unresolved:
                assessment["previous_decision_record"] = previous["decision_record"]
            edits[PAIRS][key] = {"human_decision": assessment}
        notes.append({**decision, "status_before": old, "proposed_status": new})
    return edits, notes, sorted(queue.keys() - seen)


def edit_yaml(source, collection, changes):
    """Replace only the values named by changes, preserving neighboring YAML."""
    document = dict((key.value, value) for key, value in yaml.compose(source).value)
    offsets = []
    remaining = set(changes)
    for node in document[collection].value:
        fields = {key.value: value for key, value in node.value}
        key = ((fields["left_id"].value, fields["right_id"].value)
               if collection == "assessments" else fields["id"].value)
        if key not in changes:
            continue
        remaining.remove(key)
        for field, value in changes[key].items():
            value_node = fields[field]
            replacement = value if field == "review_status" else yaml.safe_dump(
                value, default_flow_style=True, default_style='"', width=sys.maxsize,
            ).splitlines()[0]
            end = value_node.end_mark.index
            if source[end - 1:end] == "\n":
                replacement += "\n"
            offsets.append((value_node.start_mark.index, end, replacement))
    if remaining:
        raise ValueError("Patch rows differ from pinned evidence")
    result = source
    for start, end, replacement in sorted(offsets, reverse=True):
        result = result[:start] + replacement + result[end:]

    # Confirm that formatting-aware edits changed exactly the requested values.
    expected = safe_load(source)
    for row in expected[collection]:
        key = (row["left_id"], row["right_id"]) if collection == "assessments" else row["id"]
        row.update(changes.get(key, {}))
    if safe_load(result) != expected:
        raise ValueError("YAML patch would change fields outside the decision; inspect manually")
    return result


def file_patch(path, old, new):
    if old == new:
        return ""
    original = "/dev/null" if old is None else f"a/{path}"
    header = f"diff --git a/{path} b/{path}\n"
    if old is None:
        header += "new file mode 100644\n"
    return header + "".join(unified_diff(
        (old or "").splitlines(keepends=True), new.splitlines(keepends=True),
        fromfile=original, tofile=f"b/{path}",
    ))


def preview(repo, manifest_bytes, export_bytes, compare_to="HEAD", assessments_bytes=None, *, submission_issue=None, legacy=False):
    manifest = yaml.load(manifest_bytes, Loader=ManifestLoader)
    export = load_json(export_bytes)
    validate_export(export)
    assessments = load_json(assessments_bytes) if assessments_bytes is not None else None
    review = build_review(repo, manifest, compare_to, preflight=True, assessments=assessments)
    comparison = review["revision"]["comparison_sha"]
    git(repo, "merge-base", "--is-ancestor", manifest["source_sha"], comparison)
    if review["revision"]["status"] == "evidence-drift":
        paths = git(repo, "diff", "--name-only", manifest["source_sha"], comparison, "--",
                    "catalog", PAIRS, "review/decisions").decode().strip()
        detail = f" Changed paths: {paths.replace(chr(10), ', ')}." if paths else ""
        raise ValueError("Pinned review evidence is stale. Re-review changed evidence and adjudicate "
                         f"material meaning, ID, or supersession changes through question admission.{detail}")
    audit = audit_path(manifest["name"])
    if git(repo, "ls-tree", comparison, "--", audit):
        raise ValueError(f"Decision record already exists: {audit}. Use a new named review.")
    edits, notes, omitted = proposed_changes(export, review, audit, legacy=legacy)
    audit_data = {
        "review_name": manifest["name"],
        "source_version": manifest["catalog_version"],
        "source_sha": manifest["source_sha"],
        "comparison_sha": comparison,
        "decision_schema_version": export["schema_version"],
        "manifest_sha256": sha256(manifest_bytes).hexdigest(),
        "export_sha256": sha256(export_bytes).hexdigest(),
        "assessments_sha256": sha256(assessments_bytes).hexdigest() if assessments_bytes is not None else None,
        "scope": review["session"]["scope"],
        "prior_decisions": review["session"]["prior_decisions"],
        "no_decision_submitted": omitted,
        "decisions": notes,
        "advisory_findings": review["advisory_findings"],
        "preflight": review["preflight"],
    }
    if not legacy:
        audit_data["status_policy_version"] = 2
    if submission_issue is not None:
        audit_data["submission_issue"] = submission_issue
    # JSON inside a Markdown code block keeps reviewer text inert.
    content = "# Scientific review decision record\n\n"
    content += "Use the associated GitHub pull request to verify reviewer identity and authorization.\n\n"
    content += "```json\n" + json.dumps(audit_data, indent=2, sort_keys=True).replace("`", "\\u0060") + "\n```\n"
    patches = []
    collections = {QUESTIONS: "questions", INSTANCES: "instances", PAIRS: "assessments"}
    for path, changes in sorted(edits.items()):
        old = git(repo, "show", f"{comparison}:{path}").decode()
        patches.append(file_patch(path, old, edit_yaml(old, collections[path], changes)))
    patches.append(file_patch(audit, None, content))
    return "".join(patches)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("decisions", type=Path)
    parser.add_argument("--compare-to", default="HEAD", help="Committed application base (default HEAD)")
    parser.add_argument("--assessments", type=Path, help="Optional local proposer/critic JSON used in preflight")
    args = parser.parse_args()
    try:
        patch = preview(ROOT, read_input(args.manifest), read_input(args.decisions),
                        args.compare_to, read_input(args.assessments) if args.assessments else None)
    except (OSError, ValueError, KeyError, TypeError, RecursionError, yaml.YAMLError) as error:
        parser.exit(1, f"Review preview failed: {error}\n")
    sys.stdout.write(patch)


if __name__ == "__main__":
    main()
