"""Integrity and portable replay policy for the frozen M3 execution pilot."""
from hashlib import sha256
from importlib.metadata import PackageNotFoundError, version
import json
import math
import platform

# The exact artifact pin authorizes publication and protects runtime provenance.
# The scientific pin covers inputs, manifests and results at full precision.
REPORT_SHA = "05264e61fd566a2be3b81e580cfdf8ae7ffa49ece948dc0a0a41e64656e0906d"
SCIENCE_SHA = "6976a518ff2c7240f5355143e27e17eb2cb7d7c7b8724682bbedebd10983c514"
REPORT = "benchmarks/execution/execution.json"


def science_content(report):
    return {
        **{key: value for key, value in report.items() if key != "environment"},
        "records": [
            {key: value for key, value in record.items()
             if key not in {"fingerprint", "evidence_sha256"}}
            for record in report["records"]
        ],
    }


def science_checksum(report):
    data = json.dumps(science_content(report), sort_keys=True, allow_nan=False).encode()
    return sha256(data).hexdigest()


def runtime_stamp():
    packages = {}
    for name in ("numpy", "PyYAML", "jsonschema", "referencing"):
        try:
            packages[name] = version(name)
        except PackageNotFoundError:
            packages[name] = None
    return {"python": platform.python_version(), "system": platform.system(),
            "machine": platform.machine(), "packages": packages}


def environment_changed(recorded, current):
    return any(recorded[key] != current[key] for key in ("python", "system", "machine", "packages"))


def results_match(saved, fresh):
    """Use the existing numerical replay tolerance, with exact discrete outcomes."""
    if isinstance(saved, float) and isinstance(fresh, float):
        return math.isfinite(fresh) and abs(fresh - saved) <= 1e-12 + 1e-7 * abs(saved)
    if type(saved) is not type(fresh):
        return False
    if isinstance(saved, dict):
        return saved.keys() == fresh.keys() and all(results_match(saved[key], fresh[key]) for key in saved)
    if isinstance(saved, list):
        return len(saved) == len(fresh) and all(results_match(a, b) for a, b in zip(saved, fresh))
    return saved == fresh
