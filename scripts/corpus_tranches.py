"""Adapters for the accepted synthetic inputs currently on main."""
import csv
from hashlib import sha256
import json
import math
from pathlib import Path
import subprocess
import sys

import numpy as np

import generate_core_culture as core
import generate_media_feeding as media
import generate_lineage as lineage
import generate_quality_studies as quality
from generate_linked_omics import STATE_NAMES
from validate_multimodal_entities import assay_sample
from validate_corpus_interfaces import build_registry, validator_for
from validate_evaluation_contract import check_authoritative_properties

# Repository merge revisions. Source bytes of the actual generators are also
# pinned by their emitted manifests, including any #210 reference correction.
ACCEPTED = {
    205: "6299c7774c1c3e9e72347ea16ae7940bcf26b9a8",
    206: "45e12c043f9dc0413e01ab74fd3722c8c6107d65",
    207: "6b9ce68062c125a78634e612a24370f1719a9f54",
    208: "fa70a8342f69a8d601113ca90f6318f5d3ee9d69",
    209: "ac0d33df685a49d64dcffc2d287931739ad1e76c",
}
ROOT = Path(__file__).resolve().parents[1]
SHARED_LINEAGE = {"hosts", "constructs", "clones", "lineages"}


def validate_core_references(refs):
    validator_for("reference-manifest.schema.json", build_registry()).validate(refs)
    errors = []
    check_authoritative_properties({"references.yaml": refs}, errors)
    for ref in refs["references"]:
        if any(" ".join(p["basis"].split()) == " ".join(p["evidence"].split())
               for p in ref["properties"].values()):
            errors.append(f'{ref["id"]}: basis repeats controlled evidence')
        if any(row["kind"] == "independent_corroboration" for row in ref["corroboration"]):
            errors.append(f'{ref["id"]}: #205 uses a single primary readback route')
    if errors:
        raise ValueError("\n".join(errors))


def namespace(document, prefix, dictionary):
    """Keep source identity and transform dictionary-declared foreign keys together."""
    tables = document["tables"]
    # Preserve short readable keys; truncate long IDs with a stable digest.
    def qualify(key, namespace=prefix):
        qualified = f"{namespace}-{key}"
        return qualified if len(qualified) <= 64 else f"{namespace}-{sha256(key.encode()).hexdigest()}"[:64]

    ids = {table: {key: qualify(key, "lineage" if table in SHARED_LINEAGE and prefix == "omics" else prefix)
                   for key in rows} for table, rows in tables.items()}
    if any(len(set(mapping.values())) != len(mapping) for mapping in ids.values()):
        raise ValueError("namespaced corpus ID collision")
    remapped = {}
    for table, rows in tables.items():
        columns = dictionary["tables"][table]["columns"]
        remapped[table] = {}
        for identity, row in rows.items():
            mapped = {}
            for column, value in row.items():
                kind = columns[column].rstrip("?")
                foreign_table = kind.removesuffix("[]")
                if foreign_table in ids and value is not None:
                    lookup = ids[foreign_table]
                    value = [lookup[key] for key in value] if kind.endswith("[]") else lookup[value]
                elif (table == "runs" and column in {"site", "block", "campaign", "unit"}
                      or table == "assays" and column == "batch"):
                    value = qualify(value)
                mapped[column] = value
            remapped[table][ids[table][identity]] = mapped
    return dict(document, tables=remapped), ids


def read(root, name):
    return json.loads((root / name).read_bytes())


def artifact_inventory(manifest):
    for key in ("artifacts", "files", "sha256", "artifact_sha256"):
        if key in manifest:
            return manifest[key]
    raise ValueError("Missing tranche artifact inventory")


def verify_tranche(source, manifest):
    for name, item in artifact_inventory(manifest).items():
        expected = item["sha256"] if isinstance(item, dict) else item
        if sha256((source / name).read_bytes()).hexdigest() != expected:
            raise ValueError(f"Tranche payload differs from source manifest: {source.name}/{name}")


def read_omics(root, doc):
    """Decode native numeric matrices into the common cell/state representation."""
    tables = doc["tables"]
    index = read(root, "analyst/matrix-index.json")
    if tuple(index["states"]) != STATE_NAMES:
        raise ValueError("Unknown #208 measurement states")
    all_assays = set()
    for modality, panel in index["blocks"].items():
        features = panel["feature_ids"]
        assays, rows = [], []
        for shard in panel["shards"]:
            shard_assays = shard["assay_ids"]
            with np.load(root / "analyst" / shard["file"], allow_pickle=False) as arrays:
                values, states, limits = (arrays[key] for key in ("values", "states", "limits"))
                expected = (len(shard_assays), len(features))
                if any(a.shape != expected for a in (values, states, limits)):
                    raise ValueError(f"{modality} matrix axes differ from declared shape")
                if (states.dtype.kind not in "ui" or np.any(states >= len(STATE_NAMES))
                        or np.any(states < 0) or values.dtype.kind not in "iuf"
                        or (modality == "rna" and values.dtype.kind not in "iu")):
                    raise ValueError(f"Invalid {modality} dtype or measurement state")
                assays.extend(shard_assays)
                for val, state, limit in zip(values.tolist(), states.tolist(), limits.tolist(), strict=True):
                    rows.append([dict(state=STATE_NAMES[s], value=v if s == 0 else None,
                                      limit=l if s == 1 else None)
                                 for v, s, l in zip(val, state, limit, strict=True)])
        if [len(assays), len(features)] != panel["shape"] or len(assays) != len(set(assays)):
            raise ValueError(f"Invalid {modality} axes")
        if all_assays.intersection(assays):
            raise ValueError("Assay appears in more than one modality block")
        all_assays.update(assays)
        tables["matrices"][modality] = dict(modality=modality, assay_ids=assays, feature_ids=features, cells=rows)
    sample_axes = {
        modality: [assay_sample(tables, assay) for assay in row["assay_ids"]]
        for modality, row in tables["matrices"].items()
    }
    if set(sample_axes) != {"rna", "protein", "metabolite"} or any(
            axis != sample_axes["rna"] for axis in sample_axes.values()):
        raise ValueError("The molecular assay axes do not share the same ordered samples")
    offsets = read(root, "analyst/rna-offsets.json")
    if set(offsets) != set(tables["matrices"]["rna"]["assay_ids"]) or any(
            type(depth) not in (int, float) or not math.isfinite(depth) or depth <= 0 for depth in offsets.values()):
        raise ValueError("RNA offsets do not match the RNA assay axis")
    return offsets


def seal_scalar_outcomes(tables, selected, *, cutoff=None):
    """Remove parallel endpoint routes and, for a forecast, future metadata."""
    future_events = {key for key, row in tables["events"].items() if cutoff is not None
                     and row["run"] in selected and (row["at"] > cutoff or row["available_at"] > cutoff)}
    future_samples = {key for key, row in tables["samples"].items() if cutoff is not None
                      and row["run"] in selected
                      and (row["sampled_at"] > cutoff or row["event"] in future_events)}
    future_aliquots = {key for key, row in tables["aliquots"].items() if row["sample"] in future_samples}
    future_assays = {key for key, row in tables["assays"].items()
                     if row["aliquot"] in future_aliquots or (
                         cutoff is not None and row["available_at"] > cutoff
                         and tables["samples"][assay_sample(tables, key)]["run"] in selected)}
    future_harvests = {key for key, row in tables["harvests"].items() if row["sample"] in future_samples}
    endpoints = {row["measurement"] for row in tables["outcomes"].values()
                 if tables["samples"][tables["harvests"][row["harvest"]]["sample"]]["run"] in selected}
    hidden = endpoints | {key for key, row in tables["measurements"].items() if row["assay"] in future_assays}
    outcomes = {key for key, row in tables["outcomes"].items() if row["measurement"] in hidden}
    # The quality source is scalar. Refuse to orphan a future matrix if that changes.
    if any(future_assays.intersection(row["assay_ids"]) for row in tables["matrices"].values()):
        raise ValueError("A forecast cut requires matrix-axis projection")
    omitted = dict(events=future_events, samples=future_samples, aliquots=future_aliquots,
                   assays=future_assays, measurements=hidden, harvests=future_harvests, outcomes=outcomes)
    removed = {name: {key: tables[name].pop(key) for key in sorted(keys)} for name, keys in omitted.items()}
    return removed


def coverage_rows(path):
    with path.open(newline="", encoding="utf-8") as stream:
        return {row["sqi_id"]: row for row in csv.DictReader(stream)}


def generate(root, dictionary, seed):
    paths = {name: root / name for name in ("core", "media", "lineage", "omics", "quality")}
    core.write_fixture(paths["core"], core.CONFIG, "ci")
    media.generate(paths["media"], seed, 8)
    lineage.write_dataset(lineage.CONFIG, "fixture", paths["lineage"])
    subprocess.run([sys.executable, str(ROOT / "scripts/generate_integrated_omics.py"),
                    "--output", str(paths["omics"])], cwd=ROOT, check=True, stdout=subprocess.DEVNULL)
    quality.generate(paths["quality"], quality.SOURCE / "config.yaml", "linked")
    manifests = {name: read(path, "manifest.json") for name, path in paths.items()}
    for name, path in paths.items():
        verify_tranche(path, manifests[name])
    validate_core_references(read(paths["core"], "oracle/references.json"))
    docs = {name: read(path, "analyst/entities.json") for name, path in paths.items()}
    offsets = read_omics(paths["omics"], docs["omics"])
    parent = docs["lineage"]["tables"]
    child = docs["omics"]["tables"]
    if any(parent[table] != child[table] for table in SHARED_LINEAGE):
        raise ValueError("The molecular linkage differs from the accepted lineage identities")
    lineage_splits = read(paths["lineage"], "controlled/partitions.json")
    omics_splits = read(paths["omics"], "controlled/partitions.json")
    for run, row in child["runs"].items():
        upstream = lineage_splits[run.removeprefix("OM-")]
        if (row["clone"], row["lineage"], row["campaign"], omics_splits[run]) != (
                upstream["clone"], upstream["lineage"], upstream["founder"], upstream["founder_split"]):
            raise ValueError("Molecular vessel identity or founder partition drifted")
    omics_hidden = seal_scalar_outcomes(child, {run for run, split in omics_splits.items() if split == "test"})
    quality_split = read(paths["quality"], "oracle/split.json")
    quality_hidden = seal_scalar_outcomes(docs["quality"]["tables"], set(quality_split["test"]),
                                         cutoff=manifests["quality"]["config"]["clock_hours"]["forecast"])
    remapped = {name: namespace(doc, name, dictionary) for name, doc in docs.items()}
    sealed = read(paths["media"], "oracle/confirmation-observations.json")
    for table, restricted in sealed.items():
        if restricted.keys() & remapped["media"][1][table].keys():
            raise ValueError(f"Sealed #206 {table} found in analyst input")
    original_register = read(paths["omics"], "analyst/derivation-register.json")
    for pathway in original_register["pathways"]:
        def remap(element):
            if element.startswith("feature."):
                return "feature." + remapped["omics"][1]["features"][element.removeprefix("feature.")]
            return element
        pathway["route"] = [remap(e) for e in pathway["route"]]
        pathway["target"] = remap(pathway["target"])
        pathway["closure"] = {key: [remap(e) for e in values] for key, values in pathway["closure"].items()}
    extra = dict(
        offsets={remapped["omics"][1]["assays"][a]: n for a, n in offsets.items()},
        sealed={"omics": omics_hidden, "quality": quality_hidden},
        register=original_register,
        coverage={
            "core": manifests["core"]["bindings"],
            "media": manifests["media"]["coverage"],
            "lineage": coverage_rows(lineage.DATA / "lineage/sqi-coverage.csv"),
            "omics": coverage_rows(lineage.DATA / "linked-omics/coverage.csv"),
            "quality": {row["sqi_id"]: row for row in quality.coverage()},
        },
    )
    sources = [(name, path, manifests[name], remapped[name][1]) for name, path in paths.items()]
    return [doc for doc, _ in remapped.values()], sources, extra
