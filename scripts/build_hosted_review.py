"""Build the public review queue for an exact Git commit."""

import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from catalog_yaml import safe_load
from generate_benchmark_index import load_datasets
from generate_review_packets import ROOT, browser_payload, build_review, git, hosted_bundle, snapshot


def latest_public_decisions(repo, sha, ids):
    """Read committed audit records in newest-first catalog history order."""
    paths = git(repo, "log", "--first-parent", "--format=", "--name-only", "-z", sha,
                "--", "review/decisions/").decode().split("\0")
    tracked = set(git(repo, "ls-tree", "-r", "--name-only", "-z", sha,
                      "--", "review/decisions/").decode().split("\0"))
    decisions = {}
    for path in dict.fromkeys(path.strip() for path in paths):
        if path not in tracked or not path.endswith(".md"):
            continue
        content = git(repo, "show", f"{sha}:{path}").decode()
        _, fence, body = content.partition("```json\n")
        if not fence or not content.startswith("# Scientific review decision record\n"):
            continue
        audit = json.loads(body.split("\n```", 1)[0])
        for row in audit["decisions"]:
            key = row["record_id"]
            if key in ids:
                decisions.setdefault(key, {"id": key, **{
                    field: row[field] for field in ("reviewer", "decision", "rationale")
                }})
    return [decisions[key] for key in sorted(decisions)]


def public_manifest(repo, sha, reviewer="GitHub reviewer", name="Current catalog", *, legacy=False):
    with TemporaryDirectory(prefix="public-review-") as directory:
        root = Path(directory)
        snapshot(repo, root, sha)
        datasets, refs = load_datasets(root)
        questions, instances, evaluations = [
            safe_load((root / f"catalog/{kind}.yaml").read_text(encoding="utf-8"))
            for kind in ("questions", "instances", "evaluations")
        ]
    withheld = {
        row["instance_id"] for row in evaluations["evaluations"]
        if (ref := row.get("dataset_ref")) and datasets.get(refs.get(ref), {}).get("distribution") != "public"
    }
    included = {row["id"] for row in questions["questions"] + instances["instances"]
                if not legacy or row["review_status"] == "pending"} - withheld
    scope_rationale = "Pending record in the public catalog." if legacy else "Record in the public catalog."
    return {
        "schema_version": 1, "name": name, "catalog_version": questions["catalog_version"],
        "source_sha": sha, "reviewers": [reviewer], "prior_decisions": [] if legacy else latest_public_decisions(repo, sha, included),
        "scope": {
            "include": [{"id": key, "rationale": scope_rationale} for key in sorted(included)],
            "exclude": [{"id": key, "rationale": "Evidence outside the public review scope."}
                        for key in sorted(withheld)],
        },
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    parser.add_argument("--source", default="HEAD")
    args = parser.parse_args()
    sha = git(ROOT, "rev-parse", "--verify", "--end-of-options", f"{args.source}^{{commit}}").decode().strip()
    manifest = public_manifest(ROOT, sha)
    args.destination.mkdir(parents=True, exist_ok=False)
    if not manifest["scope"]["include"]:
        return
    files = hosted_bundle(build_review(ROOT, manifest, sha, preflight=True))
    (args.destination / "manifest.yml").write_bytes(browser_payload(manifest))  # JSON is valid YAML.
    for name, payload in files.items():
        (args.destination / name).write_bytes(payload)


if __name__ == "__main__":
    main()
