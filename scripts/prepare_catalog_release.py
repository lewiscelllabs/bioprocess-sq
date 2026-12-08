"""Build a scoped release candidate in a disposable checkout and write inspection artifacts."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory

import yaml

from catalog_yaml import safe_load
from generate_catalog_summary import COLLECTIONS, load_catalog
from generate_review_packets import ROOT, git
from preview_review_decisions import ManifestLoader, audit_path, preview, read_input

VERSION = re.compile(r"(?:0|[1-9]\d*)\.(?:0|[1-9]\d*)\.(?:0|[1-9]\d*)(?:-[0-9A-Za-z]+(?:[.-][0-9A-Za-z]+)*)?", re.ASCII)
STATUS = re.compile(r"[a-z][a-z0-9-]*", re.ASCII)
COMPONENTS = {
    "review_packets": "scripts/generate_review_packets.py",
    "preflight": "scripts/review_preflight.py",
    "review_workspace": "explorer/review.js",
    "decision_preview": "scripts/preview_review_decisions.py",
}


def check(repo, report, label, command, data=None):
    run = subprocess.run(command, cwd=repo, input=data, capture_output=True)
    report["checks"][label] = {
        "command": command,
        "exit_code": run.returncode,
        "output": (run.stdout + run.stderr).decode(errors="replace").strip(),
    }
    if run.returncode:
        raise ValueError(f"{label} failed. Inspect checks.{label}.output in readiness.json.")


def update_metadata(catalog, version, status):
    for collection in COLLECTIONS:
        path = catalog / f"{collection}.yaml"
        original = path.read_text(encoding="utf-8")
        expected = safe_load(original)
        updated = original
        for key, value in (("catalog_version", version), ("status", status)):
            updated, count = re.subn(rf"^{key}: [^\n]*$", f'{key}: "{value}"', updated, flags=re.M)
            if count != 1:
                raise ValueError(f"{path.name}: expected exactly one top-level {key}")
            expected[key] = value
        if safe_load(updated) != expected:
            raise ValueError(f"{path.name}: metadata update changed other values")
        path.write_text(updated, encoding="utf-8")


def verify_explorer(path, collections, metadata, provenance):
    html = path.read_text(encoding="utf-8")
    index = json.loads(html.split('type="application/json">', 1)[1].split("</script>", 1)[0])
    if any(index[key] != value for key, value in metadata.items()):
        raise ValueError("Explorer metadata differs from the candidate catalog")
    if index["build_provenance"] != provenance:
        raise ValueError("Explorer build provenance differs from the expected source and patch")
    questions = index["questions"]
    for name, rows in (("questions", questions),
                       ("instances", [row for sq in questions for row in sq["instances"]])):
        expected = {key: row["review_status"] for key, row in collections[name].items()}
        if {row["id"]: row["review_status"] for row in rows} != expected:
            raise ValueError(f"Explorer differs from candidate {name} review statuses")
    if "docs/catalog-review.md" not in html or "#release-checklist" not in html:
        raise ValueError("Explorer is missing catalog release guidance")


def check_release_identity(repo, approved_sha, version, tag, *, before_tag=False):
    if not re.fullmatch(r"[0-9a-f]{40}", approved_sha):
        raise ValueError("Provide the full approved merged commit SHA")
    if git(repo, "rev-parse", "HEAD").decode().strip() != approved_sha:
        raise ValueError("Checkout HEAD differs from the expected SHA")
    _, metadata = load_catalog(repo / "catalog")
    if metadata["catalog_version"] != version:
        raise ValueError("Declared catalog version differs from the expected version")
    if not VERSION.fullmatch(version) or tag != f"v{version}":
        raise ValueError("Tag must match the declared version with a v prefix")
    ref = f"refs/tags/{tag}"
    if not git(repo, "tag", "--list", tag):
        if not before_tag:
            raise ValueError(f"Annotated tag {tag} is missing. Fetch tags and verify again.")
        return
    if before_tag:
        raise ValueError(f"Tag {tag} already exists")
    if (git(repo, "cat-file", "-t", ref).strip() != b"tag"
            or git(repo, "rev-parse", f"{ref}^{{commit}}").decode().strip() != approved_sha):
        raise ValueError(f"Tag {tag} must be annotated and point at the expected commit")


def notes_for(report, audit, *, prefix=""):
    decisions = report["decisions"]
    lines = [
        f"## {report['version']} ({report['status']})",
        "",
        "Draft scoped release notes. Consult individual record statuses and the decision audit.",
        "",
        f"- Decision audit and evidence links in [{audit}]({prefix}{audit}).",
        f"- Pinned scientific evidence commit `{report['evidence_sha']}`.",
        f"- Candidate base and workflow checkout `{report['base_sha']}`.",
        f"- Target tag `{report['tag']}`. Verify the approved merged commit before tagging.",
        f"- Newly approved IDs in this candidate: {', '.join(report['newly_approved_ids']) or 'None'}.",
        f"- Previously approved IDs retained: {', '.join(report['prior_approved_ids']) or 'None'}.",
        f"- Explicitly excluded IDs: {', '.join(report['excluded_ids']) or 'None'}.",
    ]
    for component, revision in report["component_revisions"].items():
        lines.append(f"- {component.replace('_', ' ').capitalize()} revision `{revision}`.")
    for disposition in ("reviewed", "rejected", "deferred", "pending", "omitted"):
        ids = decisions.get(disposition, [])
        lines.append(f"- In-scope {disposition} IDs: {', '.join(ids) or 'None'}.")
    lines += ["", "The audit records exclusion rationales and unresolved pair decisions.",
              "IDs outside scope retain their existing statuses.", ""]
    return "\n".join(lines)


def prepare(repo, output, manifest_bytes, export_bytes, version, status, tag, assessments_bytes=None):
    report = {
        "version": version, "status": status, "tag": tag, "checks": {}, "artifacts": {},
        "technical_checks_passed": False,
        "release_blockers": [
            "Record authorized scientific adjudication and inspect the exact release diff.",
            "Complete maintainer pilot on existing SQs and SQIs and record acceptance for #13.",
            "Obtain rights and publication clearance under #14 before publication.",
            "Merge the approved change and verify the annotated tag against the exact merged SHA.",
            "Verify the authorized Pages build after tagging if Pages is enabled.",
        ],
    }
    try:
        if not VERSION.fullmatch(version) or not STATUS.fullmatch(status) or tag != f"v{version}":
            raise ValueError("Use a catalog version such as 0.4.0, a lowercase status slug, and tag vVERSION")
        if git(repo, "status", "--porcelain"):
            raise ValueError("Commit the workflow changes or start from a clean checkout")
        base = git(repo, "rev-parse", "HEAD").decode().strip()
        if git(repo, "tag", "--list", tag):
            raise ValueError(f"Target tag {tag} already exists. Choose an unused candidate version.")
        report["component_revisions"] = {
            name: git(repo, "log", "-1", "--format=%H", base, "--", path).decode().strip()
            for name, path in COMPONENTS.items()
        }
        manifest = yaml.load(manifest_bytes, Loader=ManifestLoader)
        report.update(base_sha=base, evidence_sha=manifest["source_sha"],
                      excluded_ids=sorted(row["id"] for row in manifest["scope"]["exclude"]))
        patch = preview(repo, manifest_bytes, export_bytes, base, assessments_bytes).encode()
        audit = audit_path(manifest["name"])
        with TemporaryDirectory(prefix="catalog-release-") as directory:
            candidate = Path(directory) / "checkout"
            git(repo, "clone", "--quiet", "--shared", "--no-checkout", str(repo), str(candidate))
            git(candidate, "checkout", "--quiet", "--detach", base)
            before, previous = load_catalog(candidate / "catalog")
            if previous["catalog_version"] == version:
                raise ValueError("Choose a new declared catalog version for the release candidate")
            check(candidate, report, "apply_review", ["git", "apply", "--index", "-"], patch)
            update_metadata(candidate / "catalog", version, status)
            after, metadata = load_catalog(candidate / "catalog")
            report["schema_version"] = metadata["schema_version"]
            audit_data = json.loads((candidate / audit).read_text(encoding="utf-8").split("```json\n", 1)[1].split("\n```", 1)[0])
            dispositions = {"omitted": audit_data["no_decision_submitted"]}
            for row in audit_data["decisions"]:
                dispositions.setdefault(row["decision"], []).append(row["record_id"])
            report["decisions"] = dispositions
            prior = {key for name in ("questions", "instances") for key, row in before[name].items()
                     if row["review_status"] == "approved"}
            approved = {key for name in ("questions", "instances") for key, row in after[name].items()
                        if row["review_status"] == "approved"}
            report.update(prior_approved_ids=sorted(prior), newly_approved_ids=sorted(approved - prior))
            notes = notes_for(report, audit)
            changelog = candidate / "CHANGELOG.md"
            text = changelog.read_text(encoding="utf-8")
            heading = "## Unreleased\n"
            if text.count(heading) != 1:
                raise ValueError("Expected one Unreleased section in CHANGELOG.md")
            next_section = text.find("\n## ", text.index(heading) + len(heading))
            end = next_section if next_section != -1 else len(text)
            sections = [text[:end].rstrip(), notes.rstrip(), text[end:].strip()]
            changelog.write_text("\n\n".join(filter(None, sections)) + "\n", encoding="utf-8")
            for label, args in (
                ("summary", ["scripts/generate_catalog_summary.py"]),
                ("summary_check", ["scripts/generate_catalog_summary.py", "--check"]),
                ("validate", ["scripts/validate_catalog.py"]),
                ("regression", ["-m", "unittest", "discover", "-s", "tests"]),
                ("baseline", ["scripts/run_benchmarks.py"]),
                ("characterization", ["scripts/run_characterization_benchmarks.py"]),
            ):
                check(candidate, report, label, [sys.executable, *args])
            git(candidate, "add", "-A")
            git(candidate, "diff", "--cached", "--check", base)
            patch = git(candidate, "diff", "--cached", "--binary", "--no-ext-diff", "--no-renames", base)
            digest = sha256(patch).hexdigest()
            (output / "release.patch").write_bytes(patch)
            (output / "release-notes.md").write_text(notes, encoding="utf-8")
            explorer = output / "index.html"
            check(candidate, report, "explorer",
                  [sys.executable, "scripts/generate_catalog_explorer.py", "--output", str(explorer),
                   "--candidate-patch-sha256", digest])
            verify_explorer(explorer, after, metadata, {
                "sha": base, "release_tag": None, "at_release": False, "candidate_patch_sha256": digest,
            })
            check(candidate, report, "explorer_tests", ["node", "tests/catalog_explorer.cjs", str(explorer)])
            git(candidate, "reset", "--hard", base)
            check(candidate, report, "apply_release", ["git", "apply", "--check", "--index", "-"], patch)
        report["technical_checks_passed"] = True
    except (ValueError, OSError, KeyError, TypeError, RecursionError, yaml.YAMLError) as error:
        report["technical_blocker"] = str(error)
    for name in ("release.patch", "release-notes.md", "index.html"):
        path = output / name
        if path.is_file():
            report["artifacts"][name] = sha256(path.read_bytes()).hexdigest()
    (output / "readiness.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest="mode", required=True)
    dry_run = modes.add_parser("dry-run")
    dry_run.add_argument("manifest", type=Path)
    dry_run.add_argument("decisions", type=Path)
    dry_run.add_argument("--assessments", type=Path)
    dry_run.add_argument("--status", required=True)
    dry_run.add_argument("--output", type=Path, required=True, help="New directory outside the repository")
    verify = modes.add_parser("verify-tag", help="Read-only identity check after a maintainer creates the tag")
    verify.add_argument("--approved-sha", required=True)
    verify.add_argument("--before-tag", action="store_true", help="Require the intended tag to be unused")
    for command in (dry_run, verify):
        command.add_argument("--version", required=True)
        command.add_argument("--tag", required=True)
    args = parser.parse_args()
    try:
        if args.mode == "verify-tag":
            if git(ROOT, "status", "--porcelain"):
                raise ValueError("Verify the tag from a clean checkout")
            check_release_identity(ROOT, args.approved_sha, args.version, args.tag, before_tag=args.before_tag)
            print(f"Verified {args.tag} for {args.approved_sha}")
            return
        output = args.output.resolve()
        if output == ROOT or ROOT in output.parents:
            raise ValueError("Place inspection artifacts outside the repository")
        manifest = read_input(args.manifest)
        decisions = read_input(args.decisions)
        assessments = read_input(args.assessments) if args.assessments else None
        output.mkdir()
        report = prepare(ROOT, output, manifest, decisions, args.version, args.status, args.tag, assessments)
        print(output / "readiness.json")
        if not report["technical_checks_passed"]:
            raise ValueError(report["technical_blocker"])
    except (ValueError, OSError) as error:
        parser.exit(1, f"Release preparation: {error}\n")


if __name__ == "__main__":
    main()
