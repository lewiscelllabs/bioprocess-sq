#!/usr/bin/env python3
"""Assemble a local #210 candidate from independently supplied linked tables."""

from collections import Counter
import argparse
import gzip
from hashlib import file_digest
import json
from pathlib import Path
import platform
import resource
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import time
import zlib

if __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parent))

import corpus_tranches
from corpus_views import observations, validate_views
from frozen_portfolio import frozen_records, git_text
from prototype_contract import PARAMETERS, PILOT, audit, evidence
from shared_study_coverage import DESIGN, MAPPING, load_design
from validate_corpus_interfaces import ROOT, load_yaml
from validate_multimodal_entities import EXAMPLE, LOCAL_ID, validate_entities, validate_register

DIRECTORY = ROOT / "benchmarks/synthetic/assembly"
DESIGN_REVISION = "e240132fb1ff9dd7eaad03a8b2c8ac8fad6bbd40"
POLICY = EXAMPLE / "budget.yaml"
DICTIONARY = EXAMPLE / "dictionary.yaml"
REGISTER = EXAMPLE / "derivation-register.yaml"
ORACLE_INPUT = PILOT / "oracle/planted-truth.yaml"
VERSION = "0.1.0"


def canonical(obj):
    return (json.dumps(obj, sort_keys=True, allow_nan=False, separators=(",", ":")) + "\n").encode()


def checksum(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def merge_entities(documents, configuration, dictionary):
    """Merge by stable IDs. Shared identities must be byte-equivalent after decoding."""
    first, *rest = documents
    pin = first["catalog_pin"]
    tables = {name: {} for name in dictionary["tables"]}
    for document in (first, *rest):
        if document["catalog_pin"] != pin or document["schema_version"] != dictionary["schema_version"]:
            raise ValueError("entity pins differ across inputs")
        if set(document["tables"]) != set(tables):
            raise ValueError("entity inventory differs from the dictionary")
        for name, rows in document["tables"].items():
            merged = tables[name]
            for identity, row in rows.items():
                current = merged.setdefault(identity, row)
                if current != row:
                    raise ValueError(f"conflicting shared {name}/{identity}")
    return dict(first, tables=tables, configuration=configuration)


def grouped_partitions(tables, keys, partitions, population):
    """Validate an explicit partition over complete groups within its task population."""
    assigned = {}
    groups = {}
    if not keys or set(keys) - {"unit", "clone", "founder", "lineage", "site", "campaign", "block"}:
        raise ValueError("invalid grouped split grain")
    for part, ids in partitions.items():
        if not ids:
            raise ValueError("empty partition")
        for rid in ids:
            if rid not in population or rid in assigned:
                raise ValueError(f"duplicate or out-of-population run {rid}")
            run = tables["runs"][rid]
            assigned[rid] = part
            for key in keys:
                group = run[key] if key != "founder" else founder(tables, run["lineage"])
                if groups.setdefault((key, group), part) != part:
                    raise ValueError(f"cross-partition leakage for {key} {group}")
    if assigned.keys() != population:
        raise ValueError("split does not cover the task population")


def founder(tables, lineage):
    parent = tables["lineages"][lineage]["parent"]
    while parent is not None:
        lineage = parent
        parent = tables["lineages"][lineage]["parent"]
    return lineage


def coverage_accounting(rows, frozen, contexts):
    """Keep every pinned pair and count generated contexts only from explicit bindings."""
    indexed = {}
    for row in rows:
        sqi, sq, evaluation = (row[key] for key in ("sqi_id", "sq_id", "eval_id"))
        if (sqi in indexed or frozen["instances"][sqi]["question_id"] != sq
                or frozen["instances"][sqi]["evaluation_id"] != evaluation
                or frozen["evaluations"][evaluation]["instance_id"] != sqi):
            raise ValueError(f"coverage pin mismatch for {sqi}")
        status = row["mapping_status"]
        indexed[sqi] = {"sq": sq, "sqi": sqi, "evaluation": evaluation,
                        "design_study": row["study"], "design_panel": row["panel"],
                        "design_status": status, "design_limit": row["unsupported_condition"],
                        "generated_contexts": [], "generation_status": (
                            "unsupported" if status == "unsupported" else "pending")}
    if indexed.keys() != frozen["instances"].keys():
        raise ValueError("coverage rows differ from the pinned V1 denominator")

    seen = set()
    for binding in contexts:
        sqi, context = binding["sqi"], binding["context"]
        row = indexed[sqi]
        if ((sqi, context) in seen or row["generation_status"] == "unsupported"
                or binding["evaluation"] != row["evaluation"]):
            raise ValueError(f"duplicate or ineligible generated context {sqi}/{context}")
        seen.add((sqi, context))
        row["generated_contexts"].append(context)
        row["generation_status"] = "generated"
    return {
        "design": dict(Counter(row["design_status"] for row in indexed.values())),
        "generation": dict(Counter(row["generation_status"] for row in indexed.values())),
        "generated_sq": len({row["sq"] for row in indexed.values() if row["generated_contexts"]}),
        "generated_contexts": len(seen),
        "pairs": [indexed[key] for key in sorted(indexed)],
    }


class Inventory:
    """Write independent gzip shards with typed JSON records and content hashes."""

    def __init__(self, root, shard_limit):
        self.root = root
        self.shard_limit = shard_limit
        self.files = []

    def record(self, path, role, format_, **metadata):
        item = self.root / path
        self.files.append({"path": str(path), "role": role, "bytes": item.stat().st_size,
                           "sha256": checksum(item), "format": format_, **metadata})

    def document(self, path, content, role):
        item = self.root / path
        item.parent.mkdir(parents=True, exist_ok=True)
        item.write_bytes(canonical(content))
        self.record(path, role, "json")

    def copy(self, path, origin, role):
        item = self.root / path
        item.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(origin, item)
        self.record(path, role, origin.suffix.lstrip("."))

    def shards(self, directory, rows, **metadata):
        # Count and byte bound the inflated buffer. Check the written physical
        # length independently because incompressible bytes can grow.
        cap = min(8 * 1024 * 1024, self.shard_limit // 2)
        items, size, index = [], 0, 0
        for row in rows:
            line = canonical(row)
            if len(line) > cap:
                raise ValueError(f"{directory}: record exceeds shard buffer; split the feature axis")
            if size + len(line) > cap:
                self.write_shard(directory, items, index, size, metadata)
                items, size, index = [], 0, index + 1
            items.append(line)
            size += len(line)
        if items:
            self.write_shard(directory, items, index, size, metadata)

    def write_shard(self, directory, items, index, size, metadata):
        path = Path(directory) / f"part-{index:05d}.jsonl.gz"
        item = self.root / path
        item.parent.mkdir(parents=True, exist_ok=True)
        with item.open("wb") as raw, gzip.GzipFile(filename="", fileobj=raw, mode="wb", mtime=0) as stream:
            stream.writelines(items)
        self.record(path, "analyst", "jsonl+gzip", rows=len(items), inflated_bytes=size, **metadata)


def write_tables(writer, tables, dictionary):
    for name, rows in sorted(tables.items()):
        if name == "matrices":
            continue
        writer.shards(f"analyst/tables/{name}", (dict(id=i, **row) for i, row in sorted(rows.items())),
                      table=name, grain=dictionary["tables"][name]["grain"])
    for mid, matrix in sorted(tables["matrices"].items()):
        directory = f"analyst/modalities/{matrix['modality']}/{mid}"
        assays, features = matrix["assay_ids"], matrix["feature_ids"]
        writer.document(f"{directory}/axes.json",
                        {"assay_ids": assays, "features": [dict(id=f, **tables["features"][f]) for f in features],
                         "shape": [len(assays), len(features)]}, "analyst")
        writer.shards(directory, ({"assay": aid, "cells": cells}
                                 for aid, cells in zip(assays, matrix["cells"], strict=True)),
                      matrix=mid, axes=f"{directory}/axes.json", columns=len(features))


def read_records(root, artifacts):
    for entry in artifacts:
        with gzip.open(root / entry["path"], "rt", encoding="utf-8") as stream:
            for line in stream:
                yield json.loads(line)


def verify_candidate(root, expected_digest):
    """Check an exact staging inventory before consuming any artifact."""
    manifest_path = root / "candidate-manifest.json"
    if manifest_path.is_symlink() or checksum(manifest_path) != expected_digest:
        raise ValueError("candidate manifest digest mismatch")
    manifest = json.loads(manifest_path.read_bytes())
    actual = set()
    for path in root.rglob("*"):
        if path.is_symlink():
            raise ValueError("symlink in candidate inventory")
        if path.is_file():
            actual.add(path.relative_to(root).as_posix())
    expected = {"candidate-manifest.json", "candidate-manifest.sha256", "resources.json"}
    roles = {"analyst": "analyst", "oracle": "oracle", "runner": "runner", "projection-review": "runner"}
    for item in manifest["artifacts"]:
        rel = Path(item["path"])
        if (str(rel) != item["path"] or rel.is_absolute() or ".." in rel.parts or str(rel) in expected
                or not rel.parts or rel.parts[0] != roles.get(item["role"])):
            raise ValueError("invalid or duplicate candidate path or role")
        path = root / rel
        if not path.is_file() or path.stat().st_size != item["bytes"] or checksum(path) != item["sha256"]:
            raise ValueError(f"candidate artifact mismatch: {rel}")
        expected.add(str(rel))
    if actual != expected:
        raise ValueError("unexpected or missing candidate files")
    if (root / "candidate-manifest.sha256").read_text(encoding="utf-8") != (
        f"{expected_digest}  candidate-manifest.json\n"
    ):
        raise ValueError("candidate checksum sidecar mismatch")
    return manifest


def summarize(tables, views, cuts, coverage, pin, seed):
    variants = []
    cutoff = 36
    for vid, view in sorted(views.items()):
        counts = Counter()
        assays = set()
        maximum_lag = 0
        by_cutoff = 0
        for row in observations(tables, view, seed, cuts=cuts[vid]):
            counts[row["state"]] += 1
            assays.add(row["assay"])
            by_cutoff += max(row["sampled_at"], row["available_at"]) <= cutoff
            maximum_lag = max(maximum_lag, row["available_at"] - row["sampled_at"])
        variants.append({"id": vid, "version": view["version"], "assays": len(assays),
                         "observations": dict(counts), "maximum_release_lag_hours": maximum_lag,
                         "released_by_cutoff": by_cutoff})
    return {
        "version": VERSION, "status": "assembly-smoke", "catalog_pin": pin,
        "counts": {name: len(rows) for name, rows in tables.items()},
        "matrix_shapes": [{"modality": m["modality"], "assays": len(m["assay_ids"]),
                           "features": len(m["feature_ids"])} for _, m in sorted(tables["matrices"].items())],
        "coverage": {key: value for key, value in coverage.items() if key != "pairs"},
        "views": variants, "cutoff_hours": cutoff,
    }


def enforce_budgets(inventory, report, budget):
    for cap, actual in report.items():
        if cap in budget["caps"] and actual > budget["caps"][cap]:
            raise ValueError(f"#201 budget exceeded: {cap}={actual} > {budget['caps'][cap]}")
    if any(item["bytes"] > budget["caps"]["max_shard_bytes"] for item in inventory):
        raise ValueError("#201 physical shard limit exceeded")


def build(config_path, output, *, integrated=False):
    start = time.perf_counter()
    cpu_start = time.process_time()
    output = output.resolve()
    if output.exists():
        raise FileExistsError(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    config = load_yaml(config_path)
    if (set(config) != {"version", "id", "design_commit", "seed", "views"}
            or config["version"] != VERSION or not LOCAL_ID.fullmatch(config["id"])
            or config["design_commit"] != DESIGN_REVISION or type(config["seed"]) is not int or config["seed"] < 0):
        raise ValueError("invalid assembly configuration")
    views = config["views"]
    if (any(not LOCAL_ID.fullmatch(key) for key in views)
            or views["reference-complete"] != {"version": VERSION, "rules": [], "pathway_cuts": {}}):
        raise ValueError("expected unchanged reference-complete view and stable view IDs")
    budget = load_yaml(POLICY)
    dictionary = load_yaml(DICTIONARY)
    # Keep the contract smoke profile for CI and generate merged tranches
    # independently for inspection. Neither profile can emit a freeze.
    with TemporaryDirectory(prefix="tranche-inputs-") as source_dir:
        sources = ()
        if integrated:
            for revision in corpus_tranches.ACCEPTED.values():
                git_text(ROOT, "merge-base", "--is-ancestor", revision, "HEAD")
            documents, sources = corpus_tranches.generate(Path(source_dir), dictionary, config["seed"])
            register, pilot_register = {"pathways": []}, None
        else:
            register, entities = load_yaml(REGISTER), load_yaml(EXAMPLE / "analyst/entities.yaml")
            pilot, pilot_register, _ = audit()
            documents = [entities, pilot]
        document = merge_entities(documents, config["id"], dictionary)
        errors = validate_entities(document, dictionary)
        if not integrated:
            errors += validate_register(register, document, dictionary)
            errors += validate_register(pilot_register, pilot, dictionary)
        if errors:
            raise ValueError("\n".join(errors))
        return package(config_path, output, config, document, dictionary, register, pilot_register,
                       sources, budget, start, cpu_start)


def stage_tranches(writer, tables, sources):
    for name, source, manifest, ids in sources:
        writer.copy(f"runner/{name}/source-manifest.json", source / "manifest.json", "runner")
        writer.document(f"runner/{name}/identity-map.json", ids, "runner")
        for path, expected in manifest["artifacts"].items():
            item = source / path
            if checksum(item) != (expected["sha256"] if isinstance(expected, dict) else expected):
                raise ValueError(f"{name} payload differs from generator manifest: {path}")
            if path == "analyst/entities.json":
                continue
            # Original-ID metadata and aggregate inputs are controlled until
            # task-specific release review. No references enter analyst shards.
            role = "oracle" if path.startswith("oracle/") else "runner"
            writer.copy(f"{role}/{name}/{item.name}", item, role)
        if name == "media":
            assignments = corpus_tranches.read(source, "runner/preparation-partitions.json")
            partitions = {"development": [], "confirmation": []}
            for rid in sorted(ids["runs"].values()):
                block = tables["runs"][rid]["block"].removeprefix("media-")
                partitions[assignments[block]].append(rid)
            grain = ["block", "unit"]
            grouped_partitions(tables, grain, partitions, set(ids["runs"].values()))
            writer.document("runner/media/assembled-partitions.json",
                            {"group_keys": grain, "partitions": partitions}, "runner")


def package(config_path, output, config, document, dictionary, register, pilot_register, tranche_sources,
            budget, start, cpu_start):
    integrated = bool(tranche_sources)
    views = config["views"]
    tables, pin = document["tables"], document["catalog_pin"]
    cuts = validate_views(views, tables, register)
    _, design_pin, assignments = load_design(ROOT)
    if pin != design_pin:
        raise ValueError("coverage pin differs from the linked source pin")
    coverage = coverage_accounting(assignments, frozen_records(pin, ROOT), ())
    if integrated:
        linked = {row["sqi"]: row for row in coverage["pairs"]}
        for tranche, _, manifest, _ in tranche_sources:
            for sqi, finding in manifest.get("bindings", manifest.get("coverage", {})).items():
                linked[sqi].setdefault("tranche_candidates", {})[tranche] = finding
    summary = summarize(tables, views, cuts, coverage, pin, config["seed"])
    if integrated:
        summary["status"] = "integrated-candidate"
        summary["tranches"] = [205, 206]

    with TemporaryDirectory(dir=output.parent, prefix=".corpus-assembly-") as stage:
        root = Path(stage)
        writer = Inventory(root, budget["caps"]["max_shard_bytes"])
        write_tables(writer, tables, dictionary)
        writer.copy("runner/dictionary.yaml", DICTIONARY, "runner")
        writer.copy("runner/budget.yaml", POLICY, "runner")
        if integrated:
            stage_tranches(writer, tables, tranche_sources)
        else:
            writer.copy("runner/derivation-register.yaml", REGISTER, "runner")
            writer.copy("oracle/prototype-truth.yaml", ORACLE_INPUT, "oracle")
            writer.document("runner/feed-control-register.json", pilot_register, "runner")
            smoke_ids = set(tables["runs"])
            smoke_groups = {"train": ["FC1-R01", "FC2-R06"], "test": ["R1"]}
            group_keys = ["unit", "clone", "founder", "campaign", "site"]
            grouped_partitions(tables, group_keys, smoke_groups, smoke_ids)
            writer.document("runner/smoke-split.json", {"group_keys": group_keys, "partitions": smoke_groups,
                                                        "status": "structural-example"}, "runner")
        writer.document("runner/config.json", config, "runner")
        writer.document("runner/coverage.json", coverage, "runner")
        writer.document("runner/explorer-summary.json", summary, "projection-review")
        writer.document("runner/tasks.json", [], "runner")
        inventory = writer.files
        head = git_text(ROOT, "rev-parse", "HEAD").strip()
        tracked_inputs = (EXAMPLE / "analyst/entities.yaml", DICTIONARY, POLICY, REGISTER, PARAMETERS,
                          ROOT / DESIGN / MAPPING, ROOT / DESIGN / "studies.yaml",
                          *[ROOT / "scripts" / name for name in (
                              "assemble_corpus.py", "corpus_tranches.py", "corpus_views.py", "prototype_contract.py",
                              "validate_multimodal_entities.py", "frozen_portfolio.py", "shared_study_coverage.py")])
        sources = {**({} if integrated else evidence()["source_sha256"]),
                   **{str(path.relative_to(ROOT)): checksum(path) for path in tracked_inputs}}
        manifest = {
            "schema_version": VERSION, "status": summary["status"], "id": config["id"],
            "design_commit": DESIGN_REVISION, "catalog_pin": pin,
            "entity_schema": document["schema_version"], "generator_checkout": head,
            "sources": sources, "config_sha256": checksum(config_path), "seed": config["seed"],
            "toolchain": {"python": platform.python_version(), "zlib": zlib.ZLIB_RUNTIME_VERSION,
                          "writer": "canonical-jsonl+gzip/0.1.0"},
            "shared_base_studies": sorted(tables["studies"]), "views": views,
            "reference_status": ("tranche candidate references; no production task bindings" if integrated else
                                 "prototype truth retained; no production references or task bindings"),
            "integrated_tranches": corpus_tranches.ACCEPTED if integrated else {},
            "missing_acceptance": [207, 208, 209] if integrated else [205, 206, 207, 208, 209], "artifacts": inventory,
        }
        (root / "candidate-manifest.json").write_bytes(canonical(manifest))
        digest = checksum(root / "candidate-manifest.json")
        (root / "candidate-manifest.sha256").write_text(f"{digest}  candidate-manifest.json\n", encoding="utf-8")

        # Measure inflated bytes by streaming an actual readback.
        inflated = 0
        for entry in inventory:
            if entry["format"] == "jsonl+gzip":
                with gzip.open(root / entry["path"], "rb") as stream:
                    length = sum(len(line) for line in stream)
                if length != entry["inflated_bytes"]:
                    raise ValueError("shard inflation size mismatch")
                inflated += length
            elif entry["role"] == "analyst":
                inflated += entry["bytes"]
        accounting = {
            "max_analyst_compressed_bytes": sum(a["bytes"] for a in inventory if a["role"] == "analyst"),
            "max_oracle_compressed_bytes": sum(a["bytes"] for a in inventory if a["role"] == "oracle"),
            "max_inflated_analyst_bytes": inflated,
            "max_local_disk_bytes": sum(p.stat().st_size for folder in (
                root, *(source for _, source, _, _ in tranche_sources)
            ) for p in folder.rglob("*") if p.is_file()),
            "max_wall_seconds": time.perf_counter() - start,
            "max_cpu_threads": 1,
            "max_peak_rss_bytes": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * (
                1 if sys.platform == "darwin" else 1024),
            "max_public_projection_bytes": len(canonical(summary)),
        }
        enforce_budgets(inventory, accounting, budget)
        (root / "resources.json").write_bytes(canonical({"measurement": summary["status"],
            "platform": platform.platform(), "cpu_seconds": time.process_time() - cpu_start, "actuals": accounting}))
        verify_candidate(root, digest)
        root.rename(output)
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--integrated", action="store_true", help="assemble accepted upstream tranches")
    parser.add_argument("--config", type=Path)
    args = parser.parse_args()
    try:
        profile = "integrated" if args.integrated else "smoke"
        build(args.config or DIRECTORY / f"{profile}.yaml", args.output, integrated=args.integrated)
    except (ValueError, OSError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"{error}\n")
