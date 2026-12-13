"""Validate and freeze the finite #33 selection before any method starts."""
import csv
import hashlib
import json
import math

from benchmark_evidence import checksum
from catalog_yaml import safe_load
from evaluation_contract import ROOT, PIN_PATH, load_contracts, schema_errors, index_by_id
from evaluation_fixtures import fixtures
from run_template_pilot import build_analyst_bundle, withhold_rows
from transfer_reference import scale_interaction
import validate_evaluation_contract as contract

DIRECTORY = ROOT / "benchmarks/execution"
LOCK = DIRECTORY / "inputs.json"
REPORT = DIRECTORY / "execution.json"
CODE = ("execution_plan", "execution_worker", "execution_methods", "evaluation_contract",
        "evaluation_templates", "evaluation_fixtures", "transfer_reference", "run_template_pilot",
        "validate_evaluation_contract", "run_evaluations", "benchmark_evidence", "catalog_yaml", "benchmark_qualification")
# #221 bindings selected for this replay. The joint catalog also drives the
# separate #204 prototype. New upstream bindings need explicit admission here.
SHARED_BINDINGS = {
    "BIND-0001-primary", "BIND-0002-primary", "BIND-0003-primary", "BIND-0004-primary",
    "BIND-0005-primary", "BIND-0008-primary", "BIND-0008-censored-origin",
    "BIND-0009-primary", "BIND-0013-primary",
}

# Explicit design times (sample, available), days for forecasts, stages for screening.
CLOCKS = {
    "SQI-0008": {"day0_lactate": (0, 0), "day3_lactate": (3, 3), "day5_lactate": (5, 5)},
    "SQI-0009": {"day5_lactate": (5, 5), "harvest_high_mannose": (10, 10)},
    "SQI-0013": {"day0_vcd": (0, 0), "day5_vcd": (5, 5), "day10_vcd": (10, 10)},
    "SQI-0122": {"early_vcd": (0, 0), "early_qp": (0, 0), "harvest_qp": (1, 1)},
}


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, allow_nan=False).encode()).hexdigest()


def catalog(key):
    return index_by_id(safe_load((ROOT / f"catalog/{key}.yaml").read_bytes())[key])


def selection():
    base = load_contracts()
    extra = load_contracts(DIRECTORY)
    for docs in (base, extra):
        errors = schema_errors(docs)
        if errors:
            raise ValueError(errors)
    shared = base["templates.yaml"]["bindings"]
    selected = [b for b in shared if b["id"] in SHARED_BINDINGS]
    if {b["id"] for b in selected} != SHARED_BINDINGS:
        raise ValueError("Missing shared execution binding")
    base["templates.yaml"]["bindings"] = selected
    for name, groups in (("templates.yaml", ("templates", "bindings")),
                         ("references.yaml", ("references", "families"))):
        for key in groups:
            rows = base[name][key]
            rows.extend(extra[name][key])
            if len(index_by_id(rows)) != len(rows):
                raise ValueError(f"Duplicate {key} id")
    return base


def registered_fixtures():
    """Fixture paths a binding may name, with the manifests that declare them.

    Purpose-built control fixtures live under benchmarks/evaluation/fixtures and
    declare their own files, versions and checksums in a manifest (#235), rather
    than encoding a version in the path. Registering them through the manifest puts
    the manifest itself under the lock, so editing one invalidates the frozen inputs
    exactly as editing a fixture does.
    """
    declared_by = {path: None for path in
                   ("benchmarks/execution/clones.csv", "benchmarks/execution/lots.csv")}
    fixture_root = ROOT / "benchmarks/evaluation/fixtures"
    for manifest_path in sorted(fixture_root.glob("*/manifest.yaml")):
        manifest = safe_load(manifest_path.read_text())
        for entry in manifest["files"]:
            declared_by[entry["path"]] = str(manifest_path.relative_to(ROOT))
    return declared_by


def source_files(docs):
    paths = ["benchmarks/evaluation/v1-portfolio-pin.json", "scripts/evaluation_fixtures.py",
             "scripts/transfer_reference.py"]
    paths += [f"benchmarks/{folder}/{name}" for folder in ("evaluation", "execution") for name in docs]
    declared_by = registered_fixtures()
    for binding in docs["templates.yaml"]["bindings"]:
        if binding["design_status"] == "protocol-only":
            continue
        path = binding["dataset_ref"]
        if path == f"synthetic/generated/{binding['instance']}.csv":
            paths.append(path)
            continue
        if path not in declared_by:
            raise ValueError(f"Unregistered fixture: {path}")
        paths.append(path)
        # Lock the declaring manifest too, so a change to the fixture's recorded
        # version, seed or checksum invalidates the frozen inputs.
        if declared_by[path]:
            paths.append(declared_by[path])
    return {name: checksum(ROOT / name) for name in sorted(set(paths))}


def validate_partition(rows, params, split, clock):
    key, assignment = params["unit_key"], params["split_column"]
    if split["group_by"] != key or split["assignment_column"] != assignment:
        raise ValueError("Partition must use the declared independent unit")
    partitions = split["partitions"]
    if set(partitions) != {"train", "test"} or {r[assignment] for r in rows} != set(partitions):
        raise ValueError("Expected exactly two populated partitions")
    if len({r[key] for r in rows}) != len(rows):
        raise ValueError("Duplicate independent unit")
    for name, members in partitions.items():
        if sorted(r[key] for r in rows if r[assignment] == name) != sorted(members):
            raise ValueError("Frozen partition mismatch")
    origin = split.get("forecast_origin", 0)
    target = params["target_column"]
    if target not in clock or not origin < clock[target][0] == split.get("horizon", 1):
        raise ValueError("Target timing mismatch")
    for column in params["predictor_columns"]:
        if column not in clock or not clock[column][0] <= clock[column][1] <= origin:
            raise ValueError("Unknown, late or unavailable predictor")


def prepare(binding, template, reference):
    params = binding["parameters"]
    with (ROOT / binding["dataset_ref"]).open(newline="") as stream:
        reader = csv.DictReader(stream, strict=True)
        header = reader.fieldnames
        rows = list(reader)
    if not rows or len(set(header)) != len(header) or any(
            None in r or not all(v and v.strip() for v in r.values()) for r in rows):
        raise ValueError("Malformed or incomplete fixture")
    key = params["unit_key"]
    for row in rows:
        for k, v in row.items():
            if k not in {key, "split", "harvest", "lot"} and not math.isfinite(float(v)):
                raise ValueError("Nonfinite observation")
    if template["id"] == "run-profile-summary":
        if {r[key] for r in rows} != {"R01"} or sorted(int(r["day"]) for r in rows) != list(range(6)):
            raise ValueError("Incomplete profile")
    elif len({r[key] for r in rows}) != len(rows):
        raise ValueError("Repeated unit")
    if template["scoring"] == "per_unit_rmse":
        validate_partition(rows, params, reference["split"], CLOCKS[binding["instance"]])
    elif reference["split"]["kind"] != "none" or "split_column" in params:
        raise ValueError("Unexpected scalar partition")
    if reference["kind"] == "separate_implementation":
        if reference["id"] != "REF-transfer" or not math.isclose(
                scale_interaction(rows), reference["value"], abs_tol=1e-12, rel_tol=0):
            raise ValueError("Independent reference mismatch")
    # Withheld populations are removed before projection, never filtered after it.
    retained, _ = withhold_rows(binding, rows)
    bundle, withheld = build_analyst_bundle(binding, template, retained)
    if template["scoring"] == "per_unit_rmse" and (
            not withheld or set(bundle.test_columns) != {key, *params["predictor_columns"]}
            or any(set(row) != set(bundle.test_columns) for row in bundle.test)):
        raise ValueError("Unsafe projection")
    return rows, bundle, withheld


def plan():
    docs = selection()
    files = source_files(docs)
    if files != json.loads(LOCK.read_text()):
        raise ValueError("Frozen inputs changed. Review the design before replacing the lock.")
    for name, content in fixtures():
        if (DIRECTORY / name).read_bytes() != content:
            raise ValueError("Fixture reconstruction failed")
    errors = []
    for check in (contract.check_pin, contract.check_zones, contract.check_status,
                  contract.check_cross_references, contract.check_template_split_kinds,
                  contract.check_isolation, contract.check_coverage):
        check(docs, errors)
    if errors:
        raise ValueError(errors)
    templates = index_by_id(docs["templates.yaml"]["templates"])
    references = index_by_id(docs["references.yaml"]["references"])
    cases = []
    instances, evaluations, questions = map(catalog, ("instances", "evaluations", "questions"))
    pin = json.loads(PIN_PATH.read_text())
    for b in docs["templates.yaml"]["bindings"]:
        if b["design_status"] == "protocol-only":
            continue
        t, ref = templates[b["template"]], references[b["reference"]]
        sqi, evaluation = instances[b["instance"]], evaluations[b["evaluation"]]
        sq = questions[sqi["question_id"]]
        if sqi["id"] not in pin["records"]["instances"] or evaluation["instance_id"] != sqi["id"]:
            raise ValueError("Unpinned or nonreciprocal evaluation")
        cases.append((b, t, ref, sq, sqi, evaluation, *prepare(b, t, ref)))
    files.update({f"scripts/{name}.py": checksum(ROOT / f"scripts/{name}.py") for name in CODE})
    files["benchmarks/execution/inputs.json"] = checksum(LOCK)
    files["schemas/execution.schema.json"] = checksum(ROOT / "schemas/execution.schema.json")
    return files, cases
