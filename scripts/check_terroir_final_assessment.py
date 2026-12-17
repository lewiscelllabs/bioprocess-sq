#!/usr/bin/env python3
"""Operator-only #38 acceptance cross-check of the already approved pilot.

No additional contexts, data generation, adapter/mapping changes, or raw
output. Replay P4 first; then compare its immutable report and independently
calculate the same observed-grid peak from the canonical SQL selection.
"""
import argparse
from collections import Counter
from contextlib import closing
from hashlib import sha256
import json
from pathlib import Path

from check_terroir_corpus import checked_context, project_analyst
from evaluation_contract import load_yaml
from terroir_cdm import ROOT, new_database, assert_valid
from terroir_corpus import CONTRACT, load_analyst

REPORT = ROOT / "review/terroir/integrated-results.json"
REPORT_SHA256 = "2ee77b02b1dcdb2f6faff9043076ac0032d5900d3efa48f0a3a3d641cc0f398c"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read(path):
    return json.loads(path.read_text())


def audit_report(replay):
    """Check exact P4 replay, denominators and authoritative control identities."""
    raw = replay.read_bytes()
    require(sha256(REPORT.read_bytes()).hexdigest() == REPORT_SHA256,
            "Accepted P4 report pin changed")
    require(raw == REPORT.read_bytes(), "Replay differs from accepted P4 report")
    result = json.loads(raw)
    refs = load_yaml(ROOT / "benchmarks/analytical-fixtures/references.yaml")
    expected = {(fid, name): (row["status"], row.get("reason"))
                for fid, fixture in refs["fixtures"].items()
                for name, row in fixture["controls"].items()}
    controls = result["p1"]["controls"]
    require(len(controls) == len(expected) == 33 and
            {(c["fixture"], c["control"]): (c["status"], c["reason"]) for c in controls} == expected
            and all(c["matches_reference"] for c in controls), "Control identity/disposition mismatch")
    preserved = result["p1"]["preservation"]
    require({r["fixture"] for r in preserved} == set(refs["fixtures"]) and len(preserved) == 7
            and all(r["matches_analyst_projection"] and r["source_rows"] == r["retrieved_rows"]
                    for r in preserved), "Missing or unequal fixture projections")
    summary = read(ROOT / "benchmarks/synthetic/execution/summary.json")
    eligible = {(r["sqi"], r["context"], r["view"]) for r in summary["records"]
                if r["qualification"] == "eligible"}
    scope = result["p2"]["context"]
    selected = tuple(scope[k] for k in ("sqi", "context", "view"))
    remaining = {(r["sqi"], r["context"], r["view"]) for r in result["remaining_eligible_context_views"]}
    require(len(eligible) == 12 and selected in eligible and len(remaining) == 11
            and eligible - {selected} == remaining, "Eligible pair denominator mismatch")
    registry = read(ROOT / "review/requirements/registry.json")["elements"]
    roles = result["feedback"]["roles"]
    require(len(registry) == 66 and set(roles) == set(registry), "Role denominator mismatch")
    return {"p4_replay_sha256": sha256(raw).hexdigest(),
            "fixture_controls": len(expected), "fixture_status_counts": dict(Counter(c["status"] for c in controls)),
            "fixture_projections": len(preserved), "eligible_pairs": len(eligible),
            "replayed_pairs": 1, "unreplayed_pairs": len(remaining),
            "role_structure_counts": dict(Counter(r["structural_disposition"] for r in roles.values())),
            "role_evidence_counts": dict(Counter(r["scope_status"] for r in roles.values()))}


def independent_peak(bundle):
    """Compute the same estimand via grouped SQL, not #211's worker/adapter retrieval."""
    manifest, _, task, evaluation, _ = checked_context(bundle)  # exact freeze, #199/#211 gate
    source, _ = project_analyst(bundle, manifest, task)
    grid = [hour * 3_600_000_000 for hour in (0, 24, 48, 72, 96, 120)]
    with closing(new_database()) as db:
        load_analyst(db, source)  # only allowed analyst projection enters the CDM
        assert_valid(db)
        selected = db.execute(
            "SELECT count(*) FROM terroir.analysis_observation WHERE contract_id=? AND usage='endpoint'",
            [CONTRACT]).fetchone()[0]
        rows = db.execute("""
            SELECT r.locator, count(*), count(DISTINCT t.normalized_us), max(v.canonical_numeric)
            FROM terroir.analysis_observation x
            JOIN terroir.v_observed_quantity v USING(study_id,observation_id,version_id)
            JOIN terroir.experimental_unit u ON v.study_id=u.study_id AND v.unit_id=u.unit_id
            JOIN terroir.source_record r ON u.source_id=r.record_id
            JOIN terroir.time_point t ON v.study_id=t.study_id AND v.collection_time_id=t.time_id
            JOIN terroir.clock c ON t.study_id=c.study_id AND t.clock_id=c.clock_id
            WHERE x.contract_id=? AND x.usage='endpoint' AND v.target_kind='assay'
              AND u.unit_kind='vessel' AND v.quantity_id='core-vcd'
              AND v.basis='viable cell count per liquid culture volume'
              AND v.value_state='provided' AND v.canonical_unit='cell/L'
              AND v.canonical_numeric IS NOT NULL AND c.origin_ref='inoculation'
              AND c.scope_unit_id=v.unit_id
              AND t.normalized_us IN (?, ?, ?, ?, ?, ?)
            GROUP BY v.study_id,v.unit_id,r.locator
            """, [CONTRACT, *grid]).fetchall()
        require(selected == 72 and len(rows) == 12 and all(n == unique == 6 for _, n, unique, _ in rows),
                "SQL selection is not the complete accepted observed grid")
        estimates = {run: value * 1e-9 for run, _, _, value in rows}
        require(len(estimates) == 12, "SQL run identities collided")
    # Controlled reference reads happen only in the operator after DB closure.
    oracle = read(bundle / task["reference"])
    names = read(bundle / f"runner/{task['tranche']}/identity-map.json")
    reference = {run: oracle[key][task["reference_field"]] for key, run in names["runs"].items()
                 if run in task["runs"]}
    require(set(estimates) == set(reference) == set(task["runs"]), "Reference population differs")
    errors = [abs(estimates[run] - reference[run]) for run in estimates]
    matched = sum(e <= evaluation["tolerance"] for e in errors)
    require(matched == 12, "Independent SQL peak failed existing reference")
    return {"matched": matched, "compared": len(errors), "max_absolute_error": max(errors),
            "tolerance": evaluation["tolerance"], "unit": "10^6 cells/mL"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bundle", type=Path)
    parser.add_argument("p4_replay", type=Path, help="Private, freshly reproduced P4 aggregate JSON")
    args = parser.parse_args()
    report = audit_report(args.p4_replay)
    report["independent_sql_peak"] = independent_peak(args.bundle)
    print(json.dumps(report, indent=2, sort_keys=True, allow_nan=False))


if __name__ == "__main__":
    main()
