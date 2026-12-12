"""Validate and summarize the frozen V1 shared-study plan; publish only a display projection."""

import argparse
from collections import Counter, defaultdict
import csv
import json
from pathlib import Path
import re
import subprocess

from catalog_yaml import safe_load

ROOT = Path(__file__).resolve().parents[1]
DESIGN = Path("benchmarks/synthetic/coverage-v1")
HANDOFF = Path("review/priorities/v0.2/handoff-v0.2.1")
MAPPING = "sqi-study-coverage.csv"
STATUSES = ("planned", "partial", "unsupported")
PROPERTIES = ("correctness", "independence", "identifiability", "unsupported_if")
EVIDENCE = ("protocol_only", "standalone_executable_fixture", "shared_study_smoke_only")


def load_design(root):
    path = root / DESIGN
    if not path.exists():
        return None
    studies = safe_load((path / "studies.yaml").read_text(encoding="utf-8"))
    pin = safe_load((root / studies["catalog_pin_source"]).read_text(encoding="utf-8"))["catalog_pin"]
    with (path / MAPPING).open(encoding="utf-8", newline="") as source:
        rows = list(csv.DictReader(source))
    return studies, pin, rows


def at_revision(root, spec, subcommand="show"):
    return subprocess.check_output(["git", subcommand, spec], cwd=root, encoding="utf-8").strip()


def pinned_catalog(root, revision):
    records, locations = {}, {}
    for name in ("questions", "instances", "evaluations", "patterns"):
        source = at_revision(root, f"{revision}:catalog/{name}.yaml")
        records[name] = {r["id"]: r for r in safe_load(source)[name]}
        locations[name] = {
            match.group(1): f"{name}.yaml#L{line_number}"
            for line_number, line in enumerate(source.splitlines(), 1)
            if (match := re.fullmatch(r"- id: (\S+)", line))
        }
    return records, locations


def validate(root, design):
    studies, pin, rows = design
    catalog, locations = pinned_catalog(root, pin["commit"])
    if at_revision(root, pin["commit"] + ":catalog", "rev-parse") != pin["catalog_tree"]:
        raise ValueError("V1 catalog tree mismatch")
    for name, records in catalog.items():
        if len(records) != pin[name]:
            raise ValueError(f"V1 denominator mismatch for {name}")
    old_catalog, _ = pinned_catalog(root, studies["recovered_from"]["catalog_commit"])
    study_index = studies["studies"]
    strategies = studies["reference_requirements"]
    if any(any(not strategy.get(k) for k in PROPERTIES) for strategy in strategies.values()):
        raise ValueError("Reference strategy lacks an independent assessment requirement")
    for key, study in study_index.items():
        if not all(study.get(k) for k in ("title", "core_data", "independent_units", "panels")) or (
            study["joins"].keys() - study_index.keys()
        ):
            raise ValueError(f"Invalid study definition or bridge: {key}")

    controls = studies["control_cases"]
    if len({case["id"] for case in controls}) != len(controls) or any(
        case["sqi"] not in catalog["instances"]
        or not case.get("condition")
        or not case.get("expected")
        or case["kind"] not in {"null", "negative", "non_identifiable"}
        or (case["kind"] == "non_identifiable") != (case["expected"] == "insufficient_evidence")
        for case in controls
    ):
        raise ValueError("Invalid control or insufficient-evidence disposition")

    primary = set()
    for row in rows:
        sqi_id = row["sqi_id"]
        if sqi_id in primary:
            raise ValueError(f"Duplicate primary mapping for {sqi_id}")
        primary.add(sqi_id)
        sqi = catalog["instances"].get(sqi_id)
        if not sqi or row["sq_id"] != sqi["question_id"] or row["eval_id"] != sqi["evaluation_id"]:
            raise ValueError(f"Broken frozen SQ/SQI/EVAL link: {sqi_id}")
        sq = catalog["questions"][row["sq_id"]]
        evaluation = catalog["evaluations"][row["eval_id"]]
        if (
            evaluation["instance_id"] != sqi_id
            or row["objective"] != sq["objective_id"]
            or row["domains"].split(";") != sq["domain_ids"]
            or row["sqi_source"] != locations["instances"][sqi_id]
            or row["eval_source"] != locations["evaluations"][evaluation["id"]]
            or row["split_and_timing"] != evaluation["split_policy"]
            or row["result_type"] != evaluation["expected_output"]
        ):
            raise ValueError(f"Stale pinned metadata: {sqi_id}")
        if (
            row["panel"] not in study_index.get(row["study"], {}).get("panels", {})
            or row["mapping_status"] not in STATUSES
            or row["current_evidence"] not in EVIDENCE
            or row["reference_kind"] not in strategies
            or (row["reference_kind"] == "deferred") != (row["mapping_status"] == "unsupported")
            or any(not row[k].strip() for k in (
                "unit", "design_condition", "reference_answer_proposal", "unsupported_condition"
            ))
            or (row["additional_measurements"] == "true") != bool(row["measurement_additions"])
        ):
            raise ValueError(f"Incomplete study, evidence or reference design: {sqi_id}")
        is_executed = evaluation["execution_status"] == "executed-synthetic"
        if is_executed != (row["current_evidence"] == "standalone_executable_fixture"):
            raise ValueError(f"Incorrect standalone fixture designation: {sqi_id}")

        if sqi_id in old_catalog["instances"]:
            changed = any(old_catalog[k].get(r["id"]) != r for k, r in (
                ("questions", sq), ("instances", sqi), ("evaluations", evaluation)
            ))
            expected_origin = "redesigned" if changed else "revalidated"
        else:
            expected_origin = "new_to_v1"
        if row["origin"] != expected_origin:
            raise ValueError(f"Prototype provenance mismatch: {sqi_id}")
    if primary != catalog["instances"].keys():
        raise ValueError("Coverage does not account for every frozen SQI")
    for key, name in (("sq_id", "questions"), ("eval_id", "evaluations")):
        if {r[key] for r in rows} != catalog[name].keys():
            raise ValueError(f"Coverage does not account for every frozen {key}")


def verify_recovery(root, design):
    """Cross-check the preserved matrix and smoke cases when prototype refs are available."""
    studies, _, rows = design
    recovered = studies["recovered_from"]
    csv_path = "benchmarks/synthetic/coverage-v0.1/sqi-study-coverage.csv"
    previous = list(csv.DictReader(at_revision(root, f"{recovered['coverage_commit']}:{csv_path}").splitlines()))
    mapped = {r["sqi_id"]: r for r in rows if r["origin"] == "revalidated"}
    preserved = ("sq_id", "eval_id", "study", "panel", "reference_kind", "reference_work",
                 "design_condition", "measurement_additions", "reference_answer_proposal", "current_evidence")
    if mapped.keys() != {r["sqi_id"] for r in previous} or any(
        any(r[key] != mapped[r["sqi_id"]][key] for key in preserved) for r in previous
    ):
        raise ValueError("Recovered rows differ from the recorded prototype at preserved fields")
    pilot_path = "benchmarks/synthetic/corpus-pilot/protocol.yaml"
    pilot = safe_load(at_revision(root, f"{recovered['pilot_commit']}:{pilot_path}"))
    if {(r["sqi"], r["eval"], r["study"]) for r in pilot["scenarios"]} != {
        (r["sqi_id"], r["eval_id"], r["study"]) for r in rows if r["current_evidence"] == "shared_study_smoke_only"
    }:
        raise ValueError("Historical pilot smoke cases disagree with the matrix")


def distinct(rows, key):
    return len({r[key] for r in rows})


def counts(rows):
    by_sq = defaultdict(set)
    for row in rows:
        by_sq[row["sq_id"]].add(row["mapping_status"])
    return {
        "sqs": len(by_sq),
        "sqis": distinct(rows, "sqi_id"),
        "mapping_status": dict(Counter(r["mapping_status"] for r in rows)),
        "sqs_with_any_planned": sum("planned" in statuses for statuses in by_sq.values()),
        "sqs_with_only_planned_in_scope": sum(statuses == {"planned"} for statuses in by_sq.values()),
        "baseline_evidence": dict(Counter(r["current_evidence"] for r in rows)),
    }


def sequence(rows, primary_weights, secondary_weights):
    """Draft panels from the FEED/MEDIA smoke anchors, then cover new canonical SQs first."""
    panels = defaultdict(set)
    for row in rows:
        if row["mapping_status"] == "planned":
            panels[f"{row['study']}/{row['panel']}"].add(row["sq_id"])
    covered = set()
    order = []
    for anchor in ("FEED/core", "MEDIA/core"):
        if anchor in panels:
            covered.update(panels.pop(anchor))
            order.append(anchor)
    while panels:
        def sort_key(panel):
            new_sqs = sorted(panels[panel] - covered)
            return (-sum(primary_weights[sq] for sq in new_sqs),
                    -sum(secondary_weights[sq] for sq in new_sqs), panel)

        panel = min(panels, key=sort_key)
        order.append(panel)
        covered.update(panels.pop(panel))
    return order


def summarize(root, design):
    studies, pin, rows = design
    weights = json.loads((root / HANDOFF / "weights.json").read_text(encoding="utf-8"))
    evidence = json.loads((root / HANDOFF / "evidence.json").read_text(encoding="utf-8"))
    uniform = weights["uniform_sq"]["weights"]["sq"]
    if uniform.keys() != {r["sq_id"] for r in rows} or len(set(uniform.values())) != 1:
        raise ValueError("#97 uniform control does not match the V1 SQ portfolio")
    balanced_midpoint = weights["scenarios"]["balanced"]["unknown_score_sensitivity"]["2.5"]["weights"]["sq"]
    baseline = sequence(rows, uniform, balanced_midpoint)
    sensitivity = {}
    for name, scenario in weights["scenarios"].items():
        sensitivity[name] = {}
        for fill, shot in scenario["unknown_score_sensitivity"].items():
            value_weights = shot["weights"]["sq"]
            if value_weights.keys() != uniform.keys():
                raise ValueError(f"#97 parent weight scope mismatch: {name}/{fill}")
            sensitivity[name][fill] = sequence(rows, value_weights, uniform)

    n97 = {i for item in evidence["sq"].values() for i in item["eligible_sqis"]}
    v1 = {r["sqi_id"] for r in rows}
    unobserved = sorted(sq for sq, item in evidence["sq"].items() if not item["observed_studies"])
    panel_tiers = {}
    for r in rows:
        key = f"{r['study']}/{r['panel']}"
        panel_tiers[key] = (
            "pilot-contract" if key in baseline[:2] else
            "coverage-expansion" if key in baseline else
            "resolve-evidence"
        )
    tiers = {
        "pilot-contract": [r["sqi_id"] for r in rows if r["mapping_status"] == "planned"
                           and panel_tiers[f"{r['study']}/{r['panel']}"] == "pilot-contract"],
        "coverage-expansion": [r["sqi_id"] for r in rows if r["mapping_status"] == "planned"
                               and panel_tiers[f"{r['study']}/{r['panel']}"] == "coverage-expansion"],
        "resolve-evidence": [r["sqi_id"] for r in rows if r["mapping_status"] != "planned"],
    }
    return {
        "version": studies["version"], "catalog_pin": pin, "portfolio": counts(rows),
        "by_study": {k: counts([r for r in rows if r["study"] == k]) for k in studies["studies"]},
        "by_objective": {k: counts([r for r in rows if r["objective"] == k])
                         for k in sorted({r["objective"] for r in rows})},
        "by_domain": {k: counts([r for r in rows if k in r["domains"].split(";")])
                      for k in sorted({k for r in rows for k in r["domains"].split(";")})},
        "priority_handoff": {
            "version": weights["version"], "catalog_commit": weights["catalog_commit"],
            "v1_sqis_missing_from_priority_pin": sorted(v1 - n97),
            "priority_sqis_missing_from_v1": sorted(n97 - v1),
            "sqs_without_observed_studies": unobserved,
        },
        "priority_tiers": tiers, "uniform_sq_panel_order": baseline,
        "alternative_panel_orders": sensitivity,
    }


def public_projection(root):
    """Independent from live catalog membership and restricted to public design fields."""
    design = load_design(root)
    if design is None:
        return None
    studies, pin, rows = design
    fields = ("sqi_id", "sq_id", "eval_id", "objective", "study", "panel", "mapping_status",
              "current_evidence", "unsupported_condition", "sqi_source", "eval_source", "unit")
    return {
        "version": studies["version"],
        "catalog_pin": {key: pin[key] for key in ("commit", "questions", "instances", "evaluations")},
        "studies": {key: study["title"] for key, study in studies["studies"].items()},
        "mappings": [{**{key: row[key] for key in fields}, "domains": row["domains"].split(";")} for row in rows],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check-recovery", action="store_true", help="also compare the two closed PR prototypes")
    args = parser.parse_args()
    design = load_design(ROOT)
    validate(ROOT, design)
    if args.check_recovery:
        verify_recovery(ROOT, design)
    print(json.dumps(summarize(ROOT, design), indent=2))


if __name__ == "__main__":
    main()
