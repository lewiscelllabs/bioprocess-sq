"""Read the reviewed public V1 qualification aggregate for Explorer builds."""
from hashlib import sha256
import json

from benchmark_qualification import scientific_hash

FROZEN_SUMMARY = "benchmarks/synthetic/assembly/qualification-summary.json"
FROZEN_SUMMARY_SHA = "39799bf56588b9f069aaac94bc791fb8a09cf394fbe3fd5d134d5a2e365a5862"


def load_frozen_qualification(root, questions):
    """Read only the reviewed aggregate. Keep historic checkouts optional."""
    path = root / FROZEN_SUMMARY
    if not path.is_file():
        return None
    with path.open("rb") as stream:
        raw = stream.read(32 * 1024 + 1)
    if sha256(raw).hexdigest() != FROZEN_SUMMARY_SHA:
        raise ValueError("Unrecognized frozen qualification projection")
    summary = json.loads(raw)
    instances = {instance["id"]: instance for sq in questions for instance in sq["instances"]}
    contexts = []
    for row in summary["contexts"]:
        instance = instances.get(row["sqi"], {})
        evaluation = instance.get("evaluation") or {}
        current = (scientific_hash(instance) == row["sqi_sha256"]
                   and scientific_hash(evaluation) == row["evaluation_sha256"])
        contexts.append({**row, "evidence_status": "current"} if current else {
            "sqi": row["sqi"], "evaluation": row["evaluation"], "context": row["context"],
            "evidence_status": "stale",
        })
    return {**summary, "contexts": contexts}
