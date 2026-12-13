"""Bounded public adapter. New evidence requires explicit publication review."""
from collections import defaultdict
from hashlib import sha256
import json

from benchmark_evidence import checksum
from catalog_yaml import safe_load
from benchmark_qualification import scientific_hash
from execution_evidence import (
    REPORT, REPORT_SHA, SCIENCE_SHA, environment_changed, runtime_stamp, science_checksum,
)
from explorer_prototype import REFERENCES, related_qualification

# The binding ID survived replacement of the data. Only this revision
# supports the historical #226 counterexample.
DISPUTED_ORIGIN_SHA = "b446116111d15af2820ae191f3922cd3ef78c0f7ce00e899f4671e3aac92ff52"


def projection(root, questions, datasets, qualification=None):
    path = root / REPORT
    if not path.is_file():
        return {"version": 1, "state": "missing"}
    stale_inputs = {"version": 1, "state": "stale", "reason": "inputs-changed"}
    data = path.read_bytes()
    if sha256(data).hexdigest() != REPORT_SHA:
        return {"version": 1, "state": "stale", "reason": "artifact-unverified"}
    report = json.loads(data)
    if science_checksum(report) != SCIENCE_SHA:
        return {"version": 1, "state": "stale", "reason": "artifact-unverified"}
    # Verify the report and all its inputs before reading any public citation.
    if any(not (root / p).is_file() or checksum(root / p) != h for p, h in report["files"].items()):
        return stale_inputs
    live = {i["id"]: (q, i) for q in questions for i in q["instances"]}
    public = {d.get("path") for d in datasets.values() if d["distribution"] == "public" and d["available"]}
    # These two aggregate-only fixtures have no browsable dataset entry.
    # A later restriction in the registry takes precedence over this clearance.
    public.update({"benchmarks/execution/clones.csv", "benchmarks/execution/lots.csv"})
    registry = safe_load((root / "benchmarks/datasets.yaml").read_bytes())["datasets"]
    for entry in registry:
        dataset = datasets.get(entry["id"], {})
        source = entry.get("path")
        if (entry["distribution"] == "public" and dataset.get("distribution") == "aggregate-only"
                and dataset.get("available") and report["files"].get(source) == dataset["sha256"]):
            public.add(source)
    public.difference_update(d.get("path") for d in registry if d["distribution"] != "public")
    references = {r["id"]: r for r in safe_load((root / REFERENCES).read_bytes())["references"]}
    contexts = defaultdict(list)
    for record in report["records"]:
        manifest, result = record["manifest"], record["result"]
        key = manifest["sqi"]
        if key not in live:
            return stale_inputs
        sq, instance = live[key]
        plan = instance.get("evaluation") or {}
        if (sq["id"] != manifest["sq"] or sq["objective_id"] != manifest["catalog_objective"]
                or scientific_hash(instance) != manifest["revisions"]["sqi"]
                or scientific_hash(plan) != manifest["revisions"]["evaluation"]):
            return stale_inputs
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
            return stale_inputs
        related = related_qualification(qualification, reference,
                                        {"instance": key, "evaluation": plan["id"]},
                                        manifest["dataset"]["sha256"])
        origin = manifest["binding"] == "BIND-0008-censored-origin"
        disputed = origin and manifest["dataset"]["sha256"] == DISPUTED_ORIGIN_SHA
        if "uncertainty" in result:
            metrics["bounds"] = result["uncertainty"]["bounds"]
        contexts[manifest["evaluation"]].append({
            "id": record["fingerprint"][:16], "template": manifest["template"],
            "version": manifest["version"], "kind": manifest["kind"],
            "dataset": manifest["dataset"]["sha256"], "related": related,
            "disputed": disputed, "provisional": origin and not disputed,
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
    if environment_changed(report["environment"], runtime_stamp()):
        view["environment"] = "changed"
    if len(json.dumps(view).encode()) > 32768 or sum(map(len, contexts.values())) > 25:
        raise ValueError("Execution preview exceeds the M3 display budget")
    return view
