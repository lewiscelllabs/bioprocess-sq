#!/usr/bin/env python3
"""Build or validate the local, pre-clearance #245 V1 dataset candidate."""

import argparse
from collections import Counter
import gzip
from hashlib import file_digest, sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

try:
    from . import verify_portable_corpus as portable
except ImportError:
    import verify_portable_corpus as portable


ROOT = Path(__file__).resolve().parents[1]
RELEASE = "manifests/release.json"
CHECKSUMS = "SHA256SUMS"
CARD = "docs/hugging-face-dataset-card.md"
DICTIONARY = "benchmarks/synthetic/entity-design/dictionary.yaml"
EXECUTION = "benchmarks/synthetic/execution/summary.json"
QUALIFICATION = "benchmarks/synthetic/assembly/qualification-summary.json"

# Read only these merged revisions of the public inputs. Digests also guard
# against dirty checkouts or a later revision at the same maintained path.
SOURCE_PINS = {
    "freeze_receipt": (
        portable.RECEIPT.relative_to(ROOT).as_posix(), "1f30786268616947a6d8056e4255ae6f5c421eaa",
        "ec92342245794cd3796263b5d3aa648b51c91f3ca9987d9428450a7c24cfb645",
    ),
    "portable_content": (
        portable.MANIFEST.relative_to(ROOT).as_posix(), "1f30786268616947a6d8056e4255ae6f5c421eaa",
        "03cbc9d62258bd45fc86b7602efef52acd6063a754e8ec3b0ce66b9bcf53713e",
    ),
    "dictionary": (
        DICTIONARY, "91e70c24071ef6e3a910bb7de5a650929426c605",
        "3cca4cf9dbd7f9adaea25d0c481081d750aa6aead02785ad35e008efcecde433",
    ),
    "qualification": (
        QUALIFICATION, "d26dd441710a11b300e2da7f372854d15584b620",
        "39799bf56588b9f069aaac94bc791fb8a09cf394fbe3fd5d134d5a2e365a5862",
    ),
    "execution": (
        EXECUTION, "2124910db2261cd7464c3a0b7471689a4ce1c824",
        "6d374efcf91162e3e82177b704f7cfa9de1000c7a8d9633a395aecf3b62c05ff",
    ),
}

# These are the #211 baseline analyst input rules. Neither the original
# runner bindings nor the alternative view configurations are exported.
TASK_INPUTS = {
    "SQI-0001": ("core", None, ("core-vcd",), None),
    "SQI-0002": ("core", None, ("core-titer",), None),
    "SQI-0003": ("core", None, ("core-viability",), None),
    "SQI-0017": ("core", None, ("core-vcd",), None),
    "SQI-0285": ("media", "media-factorial", ("media-titer",), None),
    "SQI-0270": ("lineage", None, (
        "lineage-genotype-low-dosage", "lineage-genotype-cells", "lineage-bulk-copy-number",
    ), None),
    "SQI-0243": ("quality", "quality-investigation", ("quality-aggregate_sec",), 96),
}
EVIDENCE_FIELDS = (
    "sq", "sqi", "evaluation", "context", "view", "runs", "view_effect",
    "qualification", "status", "reference_kind", "reference_properties",
)
ACCEPTANCE = "https://github.com/lewiscelllabs/bioprocess-sq/issues/257#issuecomment-7779809178"


def canonical(value):
    return (json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n").encode()


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def source_data():
    inputs = {}
    for name, (path, _, expected) in SOURCE_PINS.items():
        raw = (ROOT / path).read_bytes()
        if sha256(raw).hexdigest() != expected:
            raise ValueError(f"Changed pinned export input: {path}")
        inputs[name] = json.loads(raw) if path.endswith(".json") else raw
    receipt = inputs["freeze_receipt"]
    qualification, execution = inputs["qualification"], inputs["execution"]
    checks = {
        "freeze_sha256": receipt["manifest"]["sha256"],
        "portable_manifest_sha256": SOURCE_PINS["portable_content"][2],
        "coverage_sha256": receipt["coverage"]["sha256"],
        "catalog": receipt["catalog_pin"],
    }
    if any(execution["inputs"][key] != value for key, value in checks.items()):
        raise ValueError("Execution uses a different freeze, portable inventory or denominator")
    if (qualification["freeze_manifest_sha256"] != checks["freeze_sha256"]
            or qualification["portable_manifest_sha256"] != checks["portable_manifest_sha256"]
            or qualification["coverage_sha256"] != checks["coverage_sha256"]
            or qualification["catalog_pin"] != checks["catalog"]
            or execution["inputs"]["qualification"]["sha256"] != SOURCE_PINS["qualification"][2]):
        raise ValueError("Qualification does not reconcile with execution and freeze")
    return inputs


def release_path(source):
    return "data/" + source.removeprefix("analyst/").removesuffix(".gz")


def table(root, name):
    rows = {}
    for path in sorted((root / "data/tables" / name).glob("part-*.jsonl")):
        with path.open(encoding="utf-8") as stream:
            for line in stream:
                record = json.loads(line)
                if record["id"] in rows:
                    raise ValueError(f"Duplicate ID in {name}")
                rows[record["id"]] = record
    return rows


def task_records(root, execution, qualification):
    runs, arms, features = (table(root, name) for name in ("runs", "arms", "features"))
    reviews = {(r["sqi"], r["evaluation"], r["context"], r["view"]): r["decision"]
               for r in qualification["contexts"]}
    tasks = []
    for row in execution["records"]:
        if row["view"] != "reference-complete":
            continue
        key = tuple(row[k] for k in ("sqi", "evaluation", "context", "view"))
        prefix, cohort, allowed, cutoff = TASK_INPUTS[row["sqi"]]
        population = sorted(rid for rid, run in runs.items() if rid.startswith(prefix + "-")
                            and (cohort is None or arms[run["arm"]]["cohort"] == cohort))
        if (len(population) != row["runs"] or not set(allowed) <= features.keys()
                or reviews.pop(key) != row["qualification"]):
            raise ValueError(f"Task inputs or qualification differ from the handoff for {row['sqi']}")
        tasks.append(dict(zip(("sqi", "evaluation", "context", "view"), key), runs=population,
                          features=list(allowed), cutoff_hours=cutoff, split_policy="no_assigned_split"))
    if reviews or {r["sqi"] for r in tasks} != TASK_INPUTS.keys() or len(tasks) != len(TASK_INPUTS):
        raise ValueError("Incomplete task inventory")
    return sorted(tasks, key=lambda r: r["sqi"])


def projected_evidence(inputs):
    execution = inputs["execution"]
    records = [{field: row[field] for field in EVIDENCE_FIELDS} for row in execution["records"]]
    for record in records:
        # Only categorical assessments pass through, with no rationale or reference magnitudes.
        record["reference_properties"] = {
            field: record["reference_properties"][field]
            for field in ("reference_correctness", "computational_independence", "estimand_identifiability")
        }
    controls = [
        {key: row[key] for key in ("sqi", "context")} | {
            key: row["negative_control"][key] for key in ("outcome", "qualification")
        }
        for row in execution["records"]
        if row["view"] == "reference-complete" and "negative_control" in row
    ]
    baseline = [row for row in records if row["view"] == "reference-complete"]
    qualification = Counter(row["qualification"] for row in baseline)
    return {
        "version": execution["version"], "source_review_state": execution["state"],
        "maintainer_scoped_acceptance": ACCEPTANCE,
        "human_sme_adjudication": "pending",
        "coverage": {
            "catalog_sq": inputs["freeze_receipt"]["catalog_pin"]["questions"],
            "catalog_pairs": inputs["freeze_receipt"]["catalog_pin"]["instances"],
            "generation": inputs["freeze_receipt"]["coverage"]["generation"],
            "tested_sq": len({row["sq"] for row in baseline}),
            "tested_pairs": len({(row["sqi"], row["evaluation"]) for row in baseline}),
            "generated_contexts": inputs["freeze_receipt"]["coverage"]["generated_contexts"],
            "advisory_qualification": dict(qualification),
            "baseline_execution": dict(Counter(row["status"] for row in baseline)),
            "alternate_executions": sum(row["view"] != "reference-complete"
                                        and row["status"] != "inapplicable" for row in records),
            "inapplicable_combinations": sum(row["status"] == "inapplicable" for row in records),
        },
        "context_views": records,
        "negative_controls": controls,
    }


def local_metadata(root, inputs):
    tasks = task_records(root, inputs["execution"], inputs["qualification"])
    return {
        "README.md": (ROOT / CARD).read_bytes(),
        "schemas/dictionary.yaml": inputs["dictionary"],
        "manifests/tasks.jsonl": b"".join(canonical(task) for task in tasks),
        "evidence/summary.json": canonical(projected_evidence(inputs)),
    }


def payloads(inputs):
    entries = portable.check_manifest(inputs["portable_content"], inputs["freeze_receipt"])
    return entries, {release_path(path): entry for path, entry in entries.items()
                     if entry["role"] == "analyst"}


def verified_data_inventory(root, data):
    inventory = {}
    for path, entry in sorted(data.items()):
        exported = portable.regular_file(root, path)
        if (exported.stat().st_size != entry["inflated_bytes"]
                or digest(exported) != entry["content_sha256"]):
            raise ValueError(f"Exported content differs from the pinned freeze: {path}")
        inventory[path] = {"role": "analyst", "rows": entry["rows"],
                           "bytes": entry["inflated_bytes"], "sha256": entry["content_sha256"]}
    return inventory


def package_records(inputs, data_inventory, metadata):
    inventory = dict(data_inventory)
    for path, content in metadata.items():
        inventory[path] = {"role": "documentation" if path == "README.md" else "metadata",
                           "bytes": len(content), "sha256": sha256(content).hexdigest()}
    receipt = inputs["freeze_receipt"]
    release = canonical({
        "schema_version": "1.0.0", "status": "local-candidate", "dataset_version": "V1",
        "freeze_id": receipt["id"], "freeze_manifest_sha256": receipt["manifest"]["sha256"],
        "design_commit": receipt["design_commit"], "generator_commit": receipt["generator_commit"],
        "catalog": receipt["catalog_pin"],
        "exporter_sha256": digest(Path(__file__)),
        "sources": {name: dict(path=path, commit=commit, sha256=checksum)
                    for name, (path, commit, checksum) in SOURCE_PINS.items()},
        "files": inventory,
    })
    files = {path: entry["sha256"] for path, entry in inventory.items()}
    files[RELEASE] = sha256(release).hexdigest()
    checksums = "".join(f"{checksum}  {path}\n" for path, checksum in sorted(files.items())).encode()
    return {**metadata, RELEASE: release, CHECKSUMS: checksums}


def validate(root, inputs):
    if root.is_symlink() or not root.is_dir():
        raise ValueError("Expected a local candidate directory")
    _, data = payloads(inputs)
    expected = {*data, "README.md", "schemas/dictionary.yaml", "manifests/tasks.jsonl",
                "evidence/summary.json", RELEASE, CHECKSUMS}
    directories = {parent.as_posix() for name in expected for parent in Path(name).parents}
    for path in root.rglob("*"):
        relative = path.relative_to(root).as_posix()
        if (path.is_symlink() or (path.is_dir() and relative not in directories)
                or (not path.is_dir() and (relative not in expected or not path.is_file()))):
            raise ValueError(f"Unlisted or nonregular candidate path: {relative}")
    # Establish the exact canonical bytes before parsing any data from the candidate.
    inventory = verified_data_inventory(root, data)
    metadata = local_metadata(root, inputs)
    for path, content in package_records(inputs, inventory, metadata).items():
        candidate = portable.regular_file(root, path)
        if candidate.stat().st_size != len(content) or candidate.read_bytes() != content:
            raise ValueError(f"Candidate metadata differs from the allowlist or source pins: {path}")


def export(bundle, destination, inputs, *, dry_run=False):
    if bundle.is_symlink() or not bundle.is_dir():
        raise ValueError("Expected a local frozen bundle directory")
    if not dry_run and (destination.exists() or destination.is_symlink()
                        or destination.resolve().is_relative_to(bundle.resolve())):
        raise ValueError("Use a new output path outside the frozen bundle")
    entries, data = payloads(inputs)
    failures = [(path, error) for path, error in portable.verify(bundle, entries) if error]
    if failures:
        path, error = failures[0]
        raise ValueError(f"Portable verification failed for {path}: {error}")

    with TemporaryDirectory(dir=None if dry_run else destination.parent, prefix=".v1-export-") as temp:
        root = Path(temp) / "candidate"
        root.mkdir(mode=0o700)
        for path, entry in data.items():
            source = portable.regular_file(bundle, entry["path"])
            read = gzip.open if source.suffix == ".gz" else open
            with read(source, "rb") as stream:
                content = stream.read(entry["inflated_bytes"] + 1)
            if (len(content) != entry["inflated_bytes"]
                    or sha256(content).hexdigest() != entry["content_sha256"]):
                raise ValueError(f"Source changed during staging: {entry['path']}")
            output = root / path
            output.parent.mkdir(parents=True, exist_ok=True)
            output.write_bytes(content)
        inventory = verified_data_inventory(root, data)
        records = package_records(inputs, inventory, local_metadata(root, inputs))
        for path, content in records.items():
            output = root / path
            output.parent.mkdir(parents=True, exist_ok=True)
            output.write_bytes(content)
        validate(root, inputs)
        if dry_run:
            return records[RELEASE]
        destination.mkdir(mode=0o700)
        try:
            root.rename(destination)
        except OSError:
            destination.rmdir()
            raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    build = sub.add_parser("export")
    build.add_argument("bundle", type=Path)
    build.add_argument("output", type=Path)
    dry = sub.add_parser("dry-run")
    dry.add_argument("bundle", type=Path)
    check = sub.add_parser("validate")
    check.add_argument("candidate", type=Path)
    args = parser.parse_args()
    try:
        inputs = source_data()
        if args.command == "dry-run":
            sys.stdout.buffer.write(export(args.bundle, None, inputs, dry_run=True))
        elif args.command == "export":
            export(args.bundle, args.output, inputs)
            print(f"Validated local candidate: {args.output}")
        else:
            validate(args.candidate, inputs)
            print(f"Validated local candidate: {args.candidate}")
    except (OSError, EOFError, ValueError, KeyError, TypeError) as error:
        parser.exit(1, f"Export validation failed: {error}\n")


if __name__ == "__main__":
    main()
