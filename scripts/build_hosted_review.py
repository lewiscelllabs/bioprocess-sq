"""Build the public pending review queue for an exact Git commit."""

import argparse
from pathlib import Path
from tempfile import TemporaryDirectory

import yaml

from generate_benchmark_index import load_datasets
from generate_review_packets import ROOT, browser_payload, build_review, git, hosted_bundle, snapshot


def public_manifest(repo, sha, reviewer="GitHub reviewer", name="Current catalog"):
    with TemporaryDirectory(prefix="public-review-") as directory:
        root = Path(directory)
        snapshot(repo, root, sha)
        datasets, refs = load_datasets(root)
        questions, instances, evaluations = [
            yaml.safe_load((root / f"catalog/{kind}.yaml").read_text(encoding="utf-8"))
            for kind in ("questions", "instances", "evaluations")
        ]
    withheld = {
        row["instance_id"] for row in evaluations["evaluations"]
        if (ref := row.get("dataset_ref")) and datasets.get(refs.get(ref), {}).get("distribution") != "public"
    }
    pending = sorted(row["id"] for row in questions["questions"] + instances["instances"]
                     if row["review_status"] == "pending" and row["id"] not in withheld)
    return {
        "schema_version": 1, "name": name, "catalog_version": questions["catalog_version"],
        "source_sha": sha, "reviewers": [reviewer], "prior_decisions": [],
        "scope": {
            "include": [{"id": key, "rationale": "Pending record in the public catalog."} for key in pending],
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
