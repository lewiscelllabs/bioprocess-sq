#!/usr/bin/env python3
"""Validate the #204 integrated prototype.

Checks the properties the prototype exists to demonstrate, not only that its files
parse:

- the compact analyst envelope and a separate typed FEED slice pass their respective checks;
- the compact register declares four kinds and two resolve to typed, observed routes;
- the lineage and molecular links #204's amendment requires are present and actually
  joined, rather than declared and unused;
- no analyst file carries a planted parameter, a latent confounder or an oracle value,
  checked against the oracle view's own content rather than a word list;
- availability never precedes sampling, and a holdout keeps whole groups together;
- the #202 conservation residuals are zero, so the balance the references rest on
  closes;
- the manifest digests are current, so a stale artifact cannot pass review.

Usage:
    python scripts/validate_prototype.py
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import sys
from pathlib import Path

try:
    from .prototype_contract import audit
    from .validate_corpus_interfaces import ROOT, build_registry, load_yaml, validator_for
except ImportError:  # Direct script invocation
    from prototype_contract import audit
    from validate_corpus_interfaces import ROOT, build_registry, load_yaml, validator_for

PROTOTYPE = ROOT / "benchmarks/synthetic/prototype-v1"
REQUIRED_PATHWAY_KINDS = {
    "equivalent_representation",
    "independent_measurement",
    "derived_reconstruction",
    "imperfect_proxy",
}
# Columns that must never reach an analyst file. These are mechanism parameters and
# latent assignment drivers, not merely sensitive names.
FORBIDDEN_ANALYST_COLUMNS = {
    "stress_floor", "qp_scale", "calibration_offset", "operator_preference",
    "noiseless_harvest_titer_g_l", "noiseless_aggregate_fraction", "mean_qp_pg_cell_h",
}


def analyst_files() -> list[Path]:
    return sorted((PROTOTYPE / "analyst").glob("*"))


def oracle_files() -> list[Path]:
    return sorted((PROTOTYPE / "oracle").glob("*"))


def check_entities(errors: list[str]) -> None:
    registry = build_registry()
    document = load_yaml(PROTOTYPE / "analyst/entities.yaml")
    validator = validator_for("multimodal-entities.schema.json", registry)
    for error in sorted(validator.iter_errors(document), key=lambda e: list(e.path)):
        location = "/".join(str(part) for part in error.path) or "<root>"
        errors.append(f"analyst/entities.yaml:{location}: {error.message}")

    tables = document.get("tables", {})
    for required in ("hosts", "constructs", "clones", "lineages", "studies", "runs",
                     "features", "assays"):
        if required not in tables:
            errors.append(f"analyst/entities.yaml: missing table {required}")

    # Lineage link: every run's clone and lineage must resolve, and both lineages used.
    lineages, clones, runs = (tables.get(name, {}) for name in ("lineages", "clones", "runs"))
    used = set()
    for run_id, run in runs.items():
        if run.get("clone") not in clones:
            errors.append(f"run {run_id}: clone {run.get('clone')} is not in the clones table")
        if run.get("lineage") not in lineages:
            errors.append(f"run {run_id}: lineage {run.get('lineage')} is not in the lineages table")
        else:
            used.add(run["lineage"])
        declared = clones.get(run.get("clone"), {}).get("lineage")
        if declared and declared != run.get("lineage"):
            errors.append(
                f"run {run_id}: lineage {run.get('lineage')} disagrees with its clone's "
                f"lineage {declared}"
            )
    unused = sorted(set(lineages) - used)
    if unused:
        errors.append(f"lineage link declared but unused by any run: {unused}")
    if len(used) < 2:
        errors.append("the lineage link needs at least two lineages in use to be a grouping")

    # Molecular link: the transcript feature must exist and be measured.
    protocol = load_yaml(PROTOTYPE / "protocol.yaml")
    feature = protocol["links"]["molecular"]["feature"]
    if feature not in tables.get("features", {}):
        errors.append(f"molecular link feature {feature} is absent from the features table")
    with (PROTOTYPE / "analyst/measurements.csv").open(newline="", encoding="utf-8") as handle:
        measured = {row["feature"] for row in csv.DictReader(handle)}
    if feature not in measured:
        errors.append(f"molecular link feature {feature} is declared but never measured")

    # Assignment mechanism must be analyst-visible, since identifiability turns on it.
    for name, study in tables.get("studies", {}).items():
        if "assignment_mechanism" not in study:
            errors.append(f"study {name}: assignment_mechanism is not recorded")


def check_register(errors: list[str]) -> None:
    document = load_yaml(PROTOTYPE / "analyst/derivation-register.yaml")
    pathways = document.get("pathways", [])
    kinds = {pathway["kind"] for pathway in pathways}
    missing = sorted(REQUIRED_PATHWAY_KINDS - kinds)
    if missing:
        errors.append(f"derivation register does not declare pathway kind(s) {missing}")

    aliases = [p for p in pathways if p["kind"] == "equivalent_representation"]
    if not aliases:
        errors.append("#204 requires at least one alias pathway")
    for pathway in pathways:
        closure = pathway.get("closure", {})
        semantic = set(closure.get("semantic_closure", []))
        reporting = set(closure.get("reporting_field_closure", []))
        if not semantic:
            errors.append(f"{pathway['id']}: no semantic closure recorded")
        if not reporting <= semantic:
            errors.append(
                f"{pathway['id']}: reporting-field closure {sorted(reporting - semantic)} "
                "is outside the semantic closure"
            )
        if pathway["kind"] == "equivalent_representation" and len(semantic) < 2:
            errors.append(
                f"{pathway['id']}: an alias needs at least two elements in its semantic "
                "closure, or it is not an alias"
            )


def check_view_separation(errors: list[str]) -> None:
    """No analyst file may carry a forbidden column or an oracle value.

    Numeric leakage is checked against the oracle's own planted values rather than a
    hand-written list, so a new planted quantity is caught without updating this check.
    """
    for path in analyst_files():
        text = path.read_text(encoding="utf-8")
        if path.suffix == ".csv":
            with path.open(newline="", encoding="utf-8") as handle:
                header = next(csv.reader(handle), [])
            leaked = sorted(set(header) & FORBIDDEN_ANALYST_COLUMNS)
            if leaked:
                errors.append(f"{path.name}: analyst view exposes {leaked}")
        else:
            for column in sorted(FORBIDDEN_ANALYST_COLUMNS):
                if column in text:
                    errors.append(f"{path.name}: analyst view mentions {column}")
        if "oracle/" in text or "planted" in text.lower():
            errors.append(f"{path.name}: analyst view references the oracle view")

    truth = load_yaml(PROTOTYPE / "oracle/planted-truth.yaml")
    planted = truth["planted"]
    values = {
        f"{planted['feed_effect']['average_treatment_effect_g_l']:.10f}",
        *(f"{value:.10f}" for value in planted["lineage_qp_scale"].values()),
    }
    combined = "\n".join(path.read_text(encoding="utf-8") for path in analyst_files())
    for value in values:
        trimmed = value.rstrip("0").rstrip(".")
        if len(trimmed) >= 6 and trimmed in combined:
            errors.append(f"analyst view contains the planted value {trimmed}")


def check_availability(errors: list[str]) -> None:
    with (PROTOTYPE / "analyst/measurements.csv").open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    for row in rows:
        if float(row["available_at"]) < float(row["sampled_at"]):
            errors.append(
                f"{row['run']}/{row['assay']}: available_at precedes sampled_at"
            )
            break
    if not any(float(r["available_at"]) > float(r["sampled_at"]) for r in rows):
        errors.append(
            "no measurement carries an availability lag, so the cutoff convention is "
            "declared but never exercised"
        )


def check_holdout(errors: list[str]) -> None:
    """FEED holds out a campaign of whole runs. Both clones recur by design."""
    with (PROTOTYPE / "analyst/feed-runs.csv").open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    expected = {"FC1": "development", "FC2": "confirmation"}
    clones = {campaign: set() for campaign in expected}
    seen = set()
    for row in rows:
        run, campaign = row["run"], row["campaign"]
        if not run or run in seen:
            errors.append(f"feed-runs.csv: duplicate or empty run {run}")
        seen.add(run)
        if campaign not in expected or row["split"] != expected[campaign]:
            errors.append(f"feed-runs.csv: {run} violates campaign partition {campaign}")
            continue
        clones[campaign].add(row["clone"])
    for campaign, members in clones.items():
        if members != {"CL-A", "CL-B"}:
            errors.append(f"{campaign}: expected both FEED clones, found {sorted(members)}")


def check_conservation(errors: list[str]) -> None:
    manifest = load_yaml(PROTOTYPE / "manifest.yaml")
    for name, value in manifest["conservation_checks"].items():
        if abs(float(value)) > 1e-9:
            errors.append(f"conservation check {name} is {value}, above 1e-9")


def check_manifest(errors: list[str]) -> None:
    manifest = load_yaml(PROTOTYPE / "manifest.yaml")
    for view, entries in manifest["views"].items():
        for entry in entries:
            path = ROOT / entry["path"]
            if not path.exists():
                errors.append(f"manifest lists missing {view} artifact {entry['path']}")
                continue
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            if digest != entry["sha256"]:
                errors.append(
                    f"manifest digest stale for {entry['path']}; regenerate with "
                    "scripts/generate_prototype.py"
                )
    for relative in manifest["plots"]:
        if not (ROOT / relative).exists():
            errors.append(f"manifest lists missing plot {relative}")
    if not manifest["plots"]:
        errors.append("#204 requires rendered plots; the manifest lists none")


def public_summary() -> dict:
    """A redaction-tested projection of the prototype for review and #213.

    Carries design structure, availability, pathway kinds and the public-safe parts of
    each reference: kind, estimand, split policy, the three property assessments and
    limitations. Withholds every reference value, label, value source, property
    evidence and planted parameter. Printed rather than committed, so it cannot go
    stale; #213 owns rendering it.
    """
    sys.path.insert(0, str(ROOT / "scripts"))
    from evaluation_contract import load_contracts, public_projection

    manifest = load_yaml(PROTOTYPE / "manifest.yaml")
    protocol = load_yaml(PROTOTYPE / "protocol.yaml")
    register = load_yaml(PROTOTYPE / "analyst/derivation-register.yaml")
    entities = load_yaml(PROTOTYPE / "analyst/entities.yaml")
    documents = load_contracts()
    projection = public_projection(documents["templates.yaml"], documents["references.yaml"])

    prototype_instances = sorted({
        binding["instance"] for binding in documents["templates.yaml"]["bindings"]
        if str(binding.get("dataset_ref", "")).startswith("benchmarks/synthetic/prototype-v1")
    })
    return {
        "projection_version": "0.1.0",
        "status": protocol["status"],
        "corpus_id": protocol["corpus_id"],
        "catalog_pin": protocol["catalog_pin"],
        "counts": manifest["counts"],
        "studies": {
            name: {
                "summary": study["summary"],
                "assignment_mechanism": study.get("assignment", "unspecified"),
                "instances": study.get("instances", []),
            }
            for name, study in protocol["studies"].items()
        },
        "assignment_mechanisms": {
            name: study.get("assignment_mechanism")
            for name, study in entities["tables"]["studies"].items()
        },
        "pathways": [
            {"id": p["id"], "kind": p["kind"], "target": p["target"],
             "information_categories": p.get("information_categories", [])}
            for p in register["pathways"]
        ],
        "availability": protocol["availability"],
        "prototype_instances": prototype_instances,
        "references": [
            entry for entry in projection["references"]
            if any(instance in prototype_instances for instance in entry["instances"])
        ],
        "limits": protocol["limits"],
        "plots": manifest["plots"],
        "conservation_checks": manifest["conservation_checks"],
        "review_status": {
            "ai_assisted_critique": "performed",
            "maintainer_design_acceptance": "outstanding",
            "human_sme_adjudication": "deferred to V2",
            "note": (
                "AI-assisted critique is not human approval. Nothing in this prototype "
                "has been scientifically accepted."
            ),
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--public-summary", action="store_true",
                        help="print the redaction-tested public projection and exit")
    args = parser.parse_args()
    if args.public_summary:
        import json
        print(json.dumps(public_summary(), indent=2, default=str))
        return 0
    errors: list[str] = []
    check_entities(errors)
    check_register(errors)
    check_view_separation(errors)
    check_availability(errors)
    check_holdout(errors)
    try:
        audit(PROTOTYPE)
    except (KeyError, ValueError, TypeError) as exc:
        errors.append(f"FEED contract: {exc}")
    check_conservation(errors)
    check_manifest(errors)

    if errors:
        print(f"{len(errors)} problem(s) in the #204 prototype:")
        for problem in errors:
            print(f"  - {problem}")
        return 1

    manifest = load_yaml(PROTOTYPE / "manifest.yaml")
    counts = manifest["counts"]
    register = load_yaml(PROTOTYPE / "analyst/derivation-register.yaml")
    print("prototype-v1 OK")
    print("  typed FEED slice: 2 runs, 2 resolved routes (VCD alias and paired titer)")
    print(
        f"  runs: {counts['runs']} ({counts['feed_runs']} FEED, "
        f"{counts['feed_obs_runs']} FEED_OBS, {counts['media_runs']} MEDIA); "
        f"measurements: {counts['measurements']}"
    )
    print(
        f"  declared pathways: {len(register['pathways'])} "
        f"({', '.join(sorted({p['kind'] for p in register['pathways']}))})"
    )
    print(f"  plots: {len(manifest['plots'])}; conservation residuals all below 1e-9")
    return 0


if __name__ == "__main__":
    sys.exit(main())
