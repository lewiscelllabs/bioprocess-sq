"""Record the inputs and output of an executed benchmark batch."""
import hashlib
import json
import platform

import numpy
import yaml


def checksum(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def evidence(root, runner, results_path, evaluations):
    instances = {row["id"]: row for row in yaml.safe_load(
        (root / "catalog/instances.yaml").read_text(encoding="utf-8")
    )["instances"]}
    return {
        "version": 1,
        "runner": runner,
        "runner_sha256": checksum(root / runner),
        "evidence_writer_sha256": checksum(root / "scripts/benchmark_evidence.py"),
        "results_sha256": checksum(results_path),
        "python": platform.python_version(),
        "numpy": numpy.__version__,
        "inputs": {
            row["instance_id"]: {
                "evaluation_sha256": hashlib.sha256(
                    json.dumps(row, sort_keys=True, allow_nan=False).encode()
                ).hexdigest(),
                "instance_sha256": hashlib.sha256(
                    json.dumps(instances[row["instance_id"]], sort_keys=True, allow_nan=False).encode()
                ).hexdigest(),
                "dataset_sha256": checksum(root / row["dataset_ref"]),
            }
            for row in evaluations
        },
    }


def write_evidence(root, runner, results_path, evaluations):
    record = evidence(root, runner, results_path, evaluations)
    results_path.with_suffix(".evidence.json").write_text(
        json.dumps(record, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
