"""Integrity and portable replay policy for the frozen M3 execution pilot."""
from hashlib import sha256
from importlib.metadata import PackageNotFoundError, version
import json
import math
import platform

from benchmark_evidence import checksum

# The exact artifact pin authorizes publication and protects runtime provenance.
# The scientific pin covers inputs, manifests and results at full precision.
REPORT_SHA = "05264e61fd566a2be3b81e580cfdf8ae7ffa49ece948dc0a0a41e64656e0906d"
SCIENCE_SHA = "6976a518ff2c7240f5355143e27e17eb2cb7d7c7b8724682bbedebd10983c514"
REPORT = "benchmarks/execution/execution.json"

# #238 translates only the six path-dependent entries from the exact report
# above. All other entries still require their original path and checksum.
MIGRATED_INPUTS = {
    "benchmarks/evaluation/references.yaml": (
        "benchmarks/evaluation/references.yaml",
        "b7daf1ee1fd4104496df8a39c6b08a69a3f95f9e2a45dd6f10cfcc9886e3f3b6",
    ),
    "benchmarks/evaluation/templates.yaml": (
        "benchmarks/evaluation/templates.yaml",
        "2b218cfbc3676f1a413d33a8f7052015eb6394cd4372ba70129cdd3d23107d3a",
    ),
    "benchmarks/evaluation/v1-portfolio-pin.json": (
        "benchmarks/evaluation/portfolio-pin.json",
        "b1deafb0fadc2d768a125eed4895488245b9909f0d95ed4b6bce1791f01214b3",
    ),
    "benchmarks/execution/inputs.json": (
        "benchmarks/execution/inputs.json",
        "605f620be58593934c0d0ac2e23c8f03e44ea9558cd996529a4cb7b9ed12fb1e",
    ),
    "scripts/evaluation_contract.py": (
        "scripts/evaluation_contract.py",
        "d173405fd7af124532f0a52ffa323cded1af92a1cfdcd85641428163c6c72ec9",
    ),
    "scripts/execution_plan.py": (
        "scripts/execution_plan.py",
        "08a72df8c5d377d8f2a9a43a550c569e6c5322ad29bfdc42ca93db3412ac58bb",
    ),
}


def current_inputs(reviewed):
    return dict(MIGRATED_INPUTS.get(path, (path, digest)) for path, digest in reviewed.items())


def inputs_match(root, reviewed):
    return all((root / path).is_file() and checksum(root / path) == digest
               for path, digest in current_inputs(reviewed).items())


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
