"""Verify a private-intake proposal against its public audit and summarize it."""

from collections import defaultdict
from hashlib import sha256
from html import unescape
import re
import stat
from string import punctuation
from urllib.parse import unquote

from catalog_yaml import safe_load
from generate_catalog_summary import build_instance_index, build_summary, replace_summary
from generate_review_packets import git
from preview_review_decisions import INSTANCES, PAIRS, QUESTIONS, audit_path, edit_yaml, load_json
from submit_hosted_review import REPOSITORY, SubmissionError, encoded

COLLECTIONS = {QUESTIONS: "questions", INSTANCES: "instances", PAIRS: "assessments"}
GENERATED = {"catalog/README.md", "docs/instance_index.tsv"}
OUTCOMES = ("approved", "reviewed", "deferred", "rejected", "pending")
MAX_DETAILS = 20
TEXT_LIMIT = 200


def verify_patch(repo, base, export):
    """Return the audit only if the complete applied proposal matches its scope."""
    audit = audit_path(export["review_name"])
    changed = set(git(repo, "diff", "--name-only", "-z", base).decode().split("\0")[:-1])
    changed.update(git(repo, "ls-files", "--others", "--exclude-standard", "-z").decode().split("\0")[:-1])
    if unexpected := changed - (COLLECTIONS.keys() | GENERATED | {audit}):
        raise SubmissionError(f"Proposal has changes outside the review scope ({len(unexpected)} unexpected paths).")
    for path in changed:
        target = repo / path
        if not target.exists() or target.is_symlink() or not target.is_file() or target.stat().st_mode & stat.S_IXUSR:
            raise SubmissionError(f"Proposal contains an unexpected deletion, file type or mode in {path}.")
    raw = (repo / audit).read_text(encoding="utf-8") if audit in changed else ""
    match = re.fullmatch(r"[^\x60]*\x60\x60\x60json\n(.+)\n\x60\x60\x60\n", raw, re.DOTALL)
    if not match:
        raise SubmissionError("Proposal is missing its validated decision audit.")
    record = load_json(match[1])
    rows = record["decisions"]
    submitted = [{k: v for k, v in row.items() if k not in {"status_before", "proposed_status"}} for row in rows]
    if (submitted != export["decisions"] or record["comparison_sha"] != base
            or record["export_sha256"] != sha256(encoded(export)).hexdigest()
            or record["review_name"] != export["review_name"]
            or record["source_sha"] != export["source_sha"]
            or record["source_version"] != export["catalog_version"]
            or [row["id"] for row in record["scope"]["include"]] != export["scope_ids"]
            or record["scope"]["exclude"] or record["no_decision_submitted"]):
        raise SubmissionError("Proposal audit differs from the validated submission.")
    if ("submission_issue" in record
            or "bioprocess-sq-review-intake" in unquote(unescape(match[1])).casefold()
            or "bioprocess-sq-review-intake" in unquote(unescape(str(rows))).casefold()):
        raise SubmissionError("Remove private intake references before submitting public review content.")

    sources = {path: git(repo, "show", f"{base}:{path}").decode() for path in COLLECTIONS}
    base_rows = {path: {row["id"]: row for row in safe_load(sources[path])[collection]}
                 for path, collection in COLLECTIONS.items() if path != PAIRS}
    pairs = {(row["left_id"], row["right_id"]): row for row in safe_load(sources[PAIRS])["assessments"]}
    edits = defaultdict(dict)
    for row in rows:
        record_id = row["record_id"]
        path = QUESTIONS if row["record_type"] == "SQ" else INSTANCES
        before = base_rows[path][record_id]["review_status"]
        expected = row["decision"]
        if "status_policy_version" not in record and expected in {"pending", "deferred"}:
            expected = before
        if (row["status_before"], row["proposed_status"]) != (before, expected):
            raise SubmissionError(f"Proposal audit has a status mismatch for {record_id}.")
        if before != expected:
            edits[path][record_id] = {"review_status": expected}
            if path == QUESTIONS:
                edits[path][record_id]["review_note"] = f"Human decision and rationale recorded in {audit}."
        for pair in row["equivalence"]:
            key = (record_id, pair["candidate_id"])
            if key not in pairs:
                key = key[::-1]
            previous = pairs[key].get("human_decision")
            assessment = {**pair, "subject_id": record_id, "reviewer": row["reviewer"],
                          "date": row["date"], "decision_record": audit}
            if previous:
                assessment["previous_decision_record"] = previous["decision_record"]
            edits[PAIRS][key] = {"human_decision": assessment}

    for path, collection in COLLECTIONS.items():
        source = sources[path]
        expected = edit_yaml(source, collection, edits[path]) if edits[path] else source
        if (repo / path).read_bytes() != expected.encode():
            raise SubmissionError(f"Proposal changes {path} outside the audited decisions or omits an audited edit.")
    if changed & GENERATED:
        catalog = repo / "catalog"
        readme = git(repo, "show", f"{base}:catalog/README.md").decode()
        expected = {"catalog/README.md": replace_summary(readme, build_summary(catalog)),
                    "docs/instance_index.tsv": build_instance_index(catalog)}
        for path in changed & GENERATED:
            if (repo / path).read_bytes() != expected[path].encode():
                raise SubmissionError(f"Proposal contains unexpected generated content in {path}.")
    return record


def plain_text(value):
    text = " ".join(str(value).split())
    if len(text) > TEXT_LIMIT:
        text = text[:TEXT_LIMIT].rstrip() + "…"
    # Character references keep Markdown, mentions, issue references and bare URLs inert.
    return "".join(f"&#{ord(char)};" if char in punctuation else char for char in text)


def summarize(record, export, login, commit):
    audit = audit_path(export["review_name"])
    url = f"https://github.com/{REPOSITORY}/blob/{commit}/{audit}"
    lines = [
        f"Submitted by @{login} from catalog commit `{export['source_sha']}`.",
        f"[Full decision audit]({url}). Maintainer review is required.",
        "",
        "### Decisions",
        "",
    ]
    groups = defaultdict(list)
    for row in record["decisions"]:
        groups[row["decision"]].append(row)
    per_group = MAX_DETAILS // len(groups)
    shown = 0
    for outcome in OUTCOMES:
        rows = groups[outcome]
        if not rows:
            continue
        audit_only = sum(row["status_before"] == row["proposed_status"] and not row["equivalence"] for row in rows)
        lines.append(f"- **{outcome.title()}** ({len(rows)})" + (f", {audit_only} audit-only" if audit_only else ""))
    for outcome in OUTCOMES:
        rows = groups[outcome]
        if not rows:
            continue
        visible = rows[:per_group]
        shown += len(visible)
        lines.extend(["", "<details>", f"<summary>{outcome.title()} details ({len(visible)} of {len(rows)})</summary>", ""])
        for row in visible:
            before, after = row["status_before"], row["proposed_status"]
            pair_count = len(row["equivalence"])
            if pair_count:
                detail = f" · {pair_count} pair decision(s)"
            else:
                detail = " · audit-only" if before == after else ""
            lines.append(f"- **{row['record_id']}** · `{before}` → `{after}`{detail}")
            lines.append(f"  - Rationale — {plain_text(row['rationale'])}")
            lines.append(f"  - Evidence — {plain_text(row['evidence'])}")
        lines.extend(["", "</details>"])
    if shown < len(record["decisions"]):
        lines.extend(["", "Additional decisions appear in the full audit."])
    findings = record["preflight"]["findings"] + record["advisory_findings"]
    lines.extend(["", "### Validation", "", "Applied patch passed scope and catalog validation."])
    if findings:
        lines.extend(["", f"Preflight and advisory findings ({len(findings)}). See the audit for evidence and suggested actions."])
        for row in findings[:5]:
            lines.append(f"- {plain_text(row['severity'])} · {plain_text(row['record_id'])} · {plain_text(row['rule'])}")
    return "\n".join(lines) + "\n"
