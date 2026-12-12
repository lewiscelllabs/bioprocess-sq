"""Bounded public adapter. New evidence requires explicit publication review."""
from collections import defaultdict
from hashlib import sha256
import json

from benchmark_evidence import checksum
from catalog_yaml import safe_load
from benchmark_qualification import scientific_hash
from explorer_prototype import REFERENCES, related_qualification

# Authorize only this reviewed synthetic report, not arbitrary future scores.
REPORT_SHA = "c5d9d4b93a237a73af86fc10fe40c4bd67446a36199b40b73ec9f21ffe4b491f"
REPORT = "benchmarks/execution/execution.json"


def projection(root, questions, datasets, qualification=None):
    path = root / REPORT
    if not path.is_file():
        return {"version": 1, "state": "missing"}
    stale = {"version": 1, "state": "stale"}
    data = path.read_bytes()
    if sha256(data).hexdigest() != REPORT_SHA:
        return stale
    report = json.loads(data)
    # Verify the report and all its inputs before reading any public citation.
    if any(not (root / p).is_file() or checksum(root / p) != h for p, h in report["files"].items()):
        return stale
    live = {i["id"]: (q, i) for q in questions for i in q["instances"]}
    public = {d.get("path") for d in datasets.values() if d["distribution"] == "public" and d["available"]}
    # These two aggregate-only fixtures have no browsable dataset entry.
    # A later restriction in the registry takes precedence over this clearance.
    public.update({"benchmarks/execution/clones.csv", "benchmarks/execution/lots.csv"})
    registry = safe_load((root / "benchmarks/datasets.yaml").read_bytes())["datasets"]
    public.difference_update(d.get("path") for d in registry if d["distribution"] != "public")
    references = {r["id"]: r for r in safe_load((root / REFERENCES).read_bytes())["references"]}
    contexts = defaultdict(list)
    for record in report["records"]:
        manifest, result = record["manifest"], record["result"]
        key = manifest["sqi"]
        if key not in live:
            continue
        sq, instance = live[key]
        plan = instance.get("evaluation") or {}
        if (sq["id"] != manifest["sq"] or scientific_hash(instance) != manifest["revisions"]["sqi"]
                or scientific_hash(plan) != manifest["revisions"]["evaluation"]):
            return stale
        if manifest["dataset"]["id"] not in public or (
                plan.get("dataset_ref") and plan["dataset_ref"] not in public):
            continue
        # No free-form method output, thresholds, case labels, raw IDs, target
        # rows, partitions, source paths, property evidence or oracle values.
        metrics = {name: result[name] for name in ("test_rmse", "baseline_rmse", "spearman",
                   "estimate") if isinstance(result.get(name), (int, float))}
        # Never pair a scalar with its distance to hidden truth or emit labels.
        reference = references.get(manifest["reference"], {})
        if reference and reference["properties"] != manifest["properties"]:
            return stale
        related = related_qualification(qualification, reference,
                                        {"instance": key, "evaluation": plan["id"]},
                                        manifest["dataset"]["sha256"])
        # #226 refutes the recorded non-identifiability rationale for this
        # exact control. Keep the observed abstention and flag the dispute.
        disputed = manifest["binding"] == "BIND-0008-censored-origin"
        if "uncertainty" in result:
            metrics["bounds"] = result["uncertainty"]["bounds"]
        contexts[manifest["evaluation"]].append({
            "id": record["fingerprint"][:16], "template": manifest["template"],
            "version": manifest["version"], "kind": manifest["kind"],
            "dataset": manifest["dataset"]["sha256"], "related": related,
            "disputed": disputed,
            "basis": {} if disputed else {k: v["basis"] for k, v in manifest["properties"].items() if "basis" in v},
            "unit_conflict": manifest.get("unit_conflict"),
            "split": manifest["split"]["kind"], "metrics": metrics,
            "unit": manifest["metric"].get("unit") or manifest["estimand"].get("unit"),
            "properties": {k: v["status"] for k, v in manifest["properties"].items()},
            "limitations": None if disputed or "REF-" in manifest["limitations"] else manifest["limitations"],
            "source": result["outcome_source"],
            "status": "verified-pass" if result["computational_pass"] else "verified-fail",
            "qualification": manifest["qualification"],
        })
    view = {"version": 1, "state": "ready", "by_evaluation": dict(contexts)}
    if len(json.dumps(view).encode()) > 32768 or sum(map(len, contexts.values())) > 25:
        raise ValueError("Execution preview exceeds the M3 display budget")
    return view
