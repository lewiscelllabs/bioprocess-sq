"""Generate a reproducible large review fixture from a pinned pending catalog."""

import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from generate_review_packets import (  # noqa: E402
    ROOT, build_review, git, hosted_bundle, json_text, offline_batches,
)

import yaml

from review_fixture import SOURCE_SHA


def main(directory):
    sha = SOURCE_SHA
    names = ("questions", "instances")
    catalog = {name: yaml.safe_load(git(ROOT, "show", f"{sha}:catalog/{name}.yaml")) for name in names}
    ids = sorted(record["id"] for name, collection in catalog.items()
                 for record in collection[name] if record["review_status"] == "pending")
    manifest = {
        "schema_version": 1, "name": "Full pending catalog review", "source_sha": sha,
        "catalog_version": catalog["questions"]["catalog_version"], "reviewers": ["Example reviewer"],
        "scope": {"include": [{"id": record_id, "rationale": "Review the pending catalog record."}
                              for record_id in ids], "exclude": []},
        "prior_decisions": [],
    }
    review = build_review(ROOT, manifest, sha, preflight=True)
    print(f"Pending catalog ({len(ids)} SQ/SQI records) with preflight: {len(json_text(review).encode()) + 1:,} bytes")
    full_draft = {
        "schema_version": 1, "review_name": manifest["name"], "source_sha": sha,
        "catalog_version": manifest["catalog_version"], "scope_ids": ids,
        "decisions": [
            {"record_id": record_id, "record_type": "SQI" if record_id.startswith("SQI-") else "SQ",
             "reviewer": "Example reviewer", "date": "2026-12-06", "decision": "deferred",
             "rationale": "The target and eligibility were reviewed. Additional validation is needed.",
             "evidence": f"{record_id} review packet, target and eligibility.",
             "exclusions": "", "objections": "", "equivalence": []}
            for record_id in ids
        ],
    }
    print(f"Full-scope example decision JSON: {len(json.dumps(full_draft, indent=2).encode()) + 1:,} bytes")

    # Real record evidence plus substantial prior-review notes forces the legacy
    # packet over the byte limit without changing the pinned catalog or decisions.
    manifest["prior_decisions"] = [
        {"id": record_id, "reviewer": "Example reviewer", "decision": "deferred",
         "rationale": "Historical review observations are preserved with the selected record. " * 60}
        for record_id in ids
    ]
    review = build_review(ROOT, manifest, sha, preflight=True)
    (directory / "large-manifest.json").write_text(json_text(manifest), encoding="utf-8")
    (directory / "large-packet.json").write_text(json_text(review), encoding="utf-8")
    bundle = hosted_bundle(review)
    (directory / "review").mkdir()
    for name, payload in bundle.items():
        (directory / "review" / name).write_bytes(payload)
    batches = dict(offline_batches(review, manifest))
    (directory / "batches").mkdir()
    replayed = []
    for name, payload in batches.items():
        (directory / "batches" / name).write_bytes(payload)
        if name.endswith("-manifest.json"):
            batch = build_review(ROOT, json.loads(payload), sha, preflight=True)
            assert batch == json.loads(batches[name.replace("-manifest.json", "-packet.json")])
            assert all(packet == review["packets"][key] for key, packet in batch["packets"].items())
            replayed.extend(batch["packets"])
    assert sorted(replayed) == ids
    print(f"Stress packet: {(directory / 'large-packet.json').stat().st_size:,} bytes, "
          f"index: {len(bundle['index.json']):,} bytes, "
          f"largest chunk: {max(len(payload) for name, payload in bundle.items() if name != 'index.json'):,} bytes, "
          f"offline packets: {[len(payload) for name, payload in batches.items() if name.endswith('-packet.json')]}")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
