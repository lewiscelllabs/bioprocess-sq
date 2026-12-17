#!/usr/bin/env python3
"""Operator-only #275 replay of the accepted reference-complete SQI-0001 context.

Strictly verify the whole freeze, pass only the bounded analyst projection to
TERROIR, then use the existing #211 independent scorer on its retrieved inputs.
Print safe aggregates only; never emit row values, IDs, or controlled paths.
"""
import argparse
from contextlib import closing
from copy import deepcopy
from hashlib import sha256
from importlib.metadata import version
import json
from pathlib import Path
import platform

from assemble_corpus import read_records
from run_v1_corpus import (verify_bundle, frozen_records, qualification, projected,
                           run_context, core, read)
from terroir_cdm import new_database, ContractError, ENGINE_VERSION, assert_valid
from terroir_analytical import ProjectionError
from terroir_corpus import (ROOT, BINDINGS, binding, digest, TABLES, GRID, FEATURE, CONTRACT,
                            SourceError, load_analyst, retrieve, analytical_rows)


def check(condition, message):
    if not condition:
        raise ValueError(message)


def checked_context(bundle):
    """Gate all controlled operations on exact #210 verification and #199/#211 pins."""
    spec = binding()
    for path, expected in spec["pins"].items():
        check(sha256((ROOT / path).read_bytes()).hexdigest() == expected, f"Accepted pin changed: {path}")
    manifest, inputs = verify_bundle(bundle)  # portable AND strict; no fallback
    check(inputs["freeze_sha256"] == spec["freeze_manifest_sha256"], "Wrong freeze")
    frozen = frozen_records(inputs["catalog"])
    decisions, inputs["qualification"] = qualification(inputs, frozen)
    context = spec["context"]
    tasks = [t for t in read(bundle / "runner/tasks.json") if t["sqi"] == context["sqi"]]
    check(len(tasks) == 1, "Expected one frozen task")
    task = tasks[0]
    keys = ("sqi", "evaluation", "context", "view")
    decision = decisions[context["sqi"]]
    check(all(task[k] == context[k] == decision[k] for k in keys) and decision["decision"] == "eligible",
          "Task and accepted qualification do not reconcile")
    ledger = read(bundle / "runner/coverage.json")
    pair = next(r for r in ledger["pairs"] if r["sqi"] == context["sqi"])
    check(pair["evaluation"] == task["evaluation"] and task["context"] in pair["generated_contexts"],
          "Task absent from accepted coverage ledger")
    accepted = read(ROOT / "benchmarks/synthetic/execution/summary.json")
    prior = next(r for r in accepted["records"] if all(r[k] == context[k] for k in keys))
    evaluation = frozen["evaluations"][task["evaluation"]]
    check(prior["status"] == "matched" and prior["qualification"] == "eligible"
          and prior["metrics"]["tolerance"] == evaluation["tolerance"] == 1e-9,
          "Accepted #211 result or tolerance mismatch")
    return manifest, inputs, task, evaluation, prior


def project_analyst(bundle, manifest, task):
    """Read only needed analyst tables, preserving exact shard/row locators.

    The operator uses the existing baseline projection; no controlled field
    from the task survives this function. Neither reference file is read here.
    """
    tables = {name: {} for name in (*TABLES, "arms", "cohorts", "matrices")}
    locator = {}
    for entry in manifest["artifacts"]:
        table = entry.get("table")
        if entry["role"] != "analyst" or table not in tables:
            continue
        check(entry["path"].startswith(f"analyst/tables/{table}/"), "Unexpected analyst shard")
        for row in read_records(bundle, [entry]):
            key = row.pop("id")
            check(key not in tables[table], "Duplicate source record")
            tables[table][key] = row
            locator[table, key] = {"path": entry["path"], "sha256": entry["sha256"], "id": key}
    baseline = projected(tables, task, manifest["views"][task["view"]], manifest["seed"])
    check(len(baseline) == 72 and len(task["runs"]) == len(set(task["runs"])) == 12,
          "Unexpected frozen analyst population")
    measurements = {}
    for mid, row in tables["measurements"].items():
        if row["feature"] == FEATURE:
            check(row["assay"] not in measurements, "Duplicate feature/assay")
            measurements[row["assay"]] = mid
    result = []
    for row in baseline:
        assay, run, study, feature = (row[k] for k in ("assay", "run", "study", "feature"))
        aliquot = tables["assays"][assay]["aliquot"]
        sample = tables["aliquots"][aliquot]["sample"]
        measurement = measurements[assay]
        source = tables["measurements"][measurement]
        study_row = tables["studies"][study]
        check(study_row["experimental_unit"] == "vessel" and study_row["time_origin"] == "inoculation"
              and tables["samples"][sample]["run"] == run
              and tables["features"][feature]["representation"] == "native"
              and tables["features"][feature]["datatype"] == "number"
              and source["value"] == row["value"] and source["state"] == row["state"] == "observed"
              and source["limit"] is None and row["limit"] is None,
              "Unqualified source basis, grain or view")
        identities = dict(studies=study, runs=run, samples=sample, aliquots=aliquot,
                          assays=assay, features=feature, measurements=measurement)
        result.append(dict(study=study, run=run, unit=tables["runs"][run]["unit"], sample=sample,
                           aliquot=aliquot, assay=assay, measurement=measurement, feature=feature,
                           method=row["method"], modality=row["modality"], unit_of_measure=row["unit"],
                           sampled_at=row["sampled_at"], available_at=row["available_at"], state=row["state"],
                           value=row["value"], source_lexeme=json.dumps(source["value"], allow_nan=False),
                           sources={name: locator[name, key] for name, key in identities.items()}))
    check(len({r["study"] for r in result}) == 1 and {r["run"] for r in result} == set(task["runs"])
          and len({r["unit"] for r in result}) == 12, "Wrong source study/experimental unit population")
    check(all(sorted(r["sampled_at"] for r in result if r["run"] == run) == list(GRID)
              for run in task["runs"]), "Missing source grid observation")
    return result, baseline


def check_roundtrip(source, canonical, baseline):
    """Independently compare every source row and its reconstructed analytical input."""
    by_id = {r["measurement"]: r for r in source}
    check(len(by_id) == len(source) == len(canonical), "Lost or duplicate observation")
    for r in canonical:
        s = by_id.pop(r["observation_id"])
        expected = (s["study"], s["run"], s["unit"], s["sample"], s["assay"], s["feature"], s["value"],
                    s["source_lexeme"], s["unit_of_measure"], s["measurement"], s["sources"]["measurements"]["path"],
                    s["sources"]["measurements"]["sha256"], s["sampled_at"], s["available_at"])
        actual = (r["study_id"], r["run"], r["unit_id"], r["sample_id"], r["assay_id"], r["quantity_id"],
                  r["canonical_numeric"], r["source_lexeme"], r["canonical_unit"], r["measurement_locator"],
                  r["measurement_path"], r["measurement_sha256"], r["sampled_us"]/3_600_000_000,
                  r["released_us"]/3_600_000_000)
        check(actual == expected, "Source-to-canonical preservation failed")
        for column, table in (("source_id", "measurements"), ("record_id", "measurements"),
                              ("run_source_id", "runs"), ("sample_source_id", "samples"),
                              ("collection_source_id", "samples"), ("assay_source_id", "assays"),
                              ("release_source_id", "assays"), ("release_clock_source_id", "assays"),
                              ("feature_source_id", "features"), ("study_source_id", "studies")):
            check(r[column] == f"{table}/{s['sources'][table]['id']}", "Incorrect source provenance join")
        check(r["acquisition_time_id"] is None and r["release_reported"],
              "Invented acquisition time or lost reported release")
    check(not by_id and sorted(analytical_rows(canonical), key=lambda x: x["assay"])
          == sorted(baseline, key=lambda x: x["assay"]), "Existing #211 analytical projection changed")


def replay(bundle):
    manifest, inputs, task, evaluation, prior = checked_context(bundle)
    source, baseline = project_analyst(bundle, manifest, task)
    # No reference or controlled task object enters load_analyst/retrieve.
    with closing(new_database()) as db:
        load_analyst(db, source)
        canonical = retrieve(db)
        check_roundtrip(source, canonical, baseline)
        counts = {table: db.execute(f"SELECT count(*) FROM terroir.{table}").fetchone()[0]
                  for table in ("study", "experimental_unit", "sample", "assay", "observation", "observation_version")}
        check(counts == dict(study=1, experimental_unit=12, sample=72, assay=72, observation=72, observation_version=72),
              "Wrong canonical population")
        paths = db.execute("SELECT source_namespace,access_class FROM terroir.source_artifact").fetchall()
        check(all(p.startswith("analyst/tables/") or p in (str(BINDINGS.relative_to(ROOT)),
                  "SQI-0001/reference-complete/analyst-projection") for p, _ in paths), "Non-analyst artifact admitted")
        # Exact row-level provenance for each supporting source record.
        stored = set(db.execute("""SELECT a.source_namespace,a.sha256,r.locator
            FROM terroir.source_record r JOIN terroir.source_artifact a USING(artifact_id)""").fetchall())
        expected = {(s["path"], s["sha256"], s["id"]) for r in source for s in r["sources"].values()}
        check(expected <= stored, "Supporting source provenance lost")
        controls, wrong, no_grid = negative_controls(db, source, task)
    # Existing core() calls the isolated #211 worker with just values; the
    # existing run_context comparator sees the reference only on the operator
    # side, after querying/closing the CDM. It scores the canonical inputs.
    public_task = {k: task[k] for k in ("sqi", "context")}
    estimates, _ = core(public_task, analytical_rows(canonical), {})
    status, scores, scored = run_context(bundle, task, analytical_rows(canonical), {}, evaluation)
    check(estimates == scored and status == "matched" and scores["matched"] == scores["compared"] == 12,
          "Canonical outputs failed independent scorer")
    wrong_status, wrong_metrics, _ = run_context(bundle, task, wrong, {}, evaluation)
    check(wrong_status == "failed" and wrong_metrics["matched"] == 11 and wrong_metrics["compared"] == 12,
          "Independent scorer did not detect analytical scale error")
    controls["incorrect-analytical-scale"] = {"layer": "analytical", "outcome": "failed", "matched": 11, "compared": 12}
    abstain_status, abstain_metrics, _ = run_context(bundle, task, no_grid, {}, evaluation)
    check(abstain_status == "abstained" and abstain_metrics["compared"] == 0,
          "Independent scorer did not recognize complete-window abstention")
    controls["all-final-endpoints-missing"] = {"layer": "source", "outcome": "abstained", "compared": 0,
                                               "expected_units": 12}
    check(all(scores[k] == prior["metrics"][k] for k in ("compared", "matched", "tolerance", "unit",
              "last_required_result_hour", "max_absolute_error")), "Accepted aggregate changed")
    return {"binding_version": binding()["version"], "binding_sha256": sha256(BINDINGS.read_bytes()).hexdigest(),
            "context": binding()["context"], "inputs": inputs, "core_commit": binding()["source_commit"],
            "duckdb": ENGINE_VERSION, "platform": platform.platform(),
            "generator_runtime_packages": {name: version(name) for name in ("numpy", "matplotlib", "PyYAML", "threadpoolctl")},
            "counts": counts,
            "source_projection_sha256": digest(source), "source_observations_preserved": len(source),
            "supporting_source_records_verified": len(expected), "status": status,
            "metrics": {k: scores[k] for k in ("matched", "compared", "max_absolute_error", "tolerance", "unit",
                                               "last_required_result_hour")},
            "controls": controls, "reference_properties": prior["reference_properties"],
            "code_sha256": {name: sha256((ROOT / "scripts" / name).read_bytes()).hexdigest()
                            for name in ("terroir_corpus.py", "check_terroir_corpus.py")}}


def negative_controls(db, source, task):
    """Injected failures on separate/rolled-back state, never new biological data."""
    outcomes = {}

    def expect_error(name, layer, error_type, fn):
        try:
            fn()
        except error_type:
            outcomes[name] = {"layer": layer, "outcome": "rejected"}
        else:
            raise ValueError(f"Negative control unexpectedly accepted: {name}")

    for name, field, bad in (("wrong-source-unit", "unit_of_measure", "cell/mL"),
                             ("wrong-source-window", "sampled_at", 121),
                             ("wrong-source-grain", "unit", None)):
        changed = deepcopy(source)
        if name == "wrong-source-grain":
            bad = next(r["unit"] for r in source if r["run"] != changed[0]["run"])
        changed[0][field] = bad
        with closing(new_database()) as other:
            expect_error(name, "source/semantic", SourceError, lambda: load_analyst(other, changed))
    # A deliberately false canonical unit is structurally invalid even though
    # the unchanged raw number was valid. Never alter the accepted binding.
    with closing(new_database()) as other:
        load_analyst(other, source)
        # DuckDB cannot update a version referenced by a selection FK. This
        # disposable representation-only probe removes selections first.
        other.execute("DELETE FROM terroir.analysis_observation")
        other.execute("UPDATE terroir.observation_version SET canonical_unit='cell/mL'")
        expect_error("wrong-canonical-unit", "representation", ContractError, lambda: assert_valid(other))
    public_task = {k: task[k] for k in ("sqi", "context")}
    target = next(r for r in source if r["sampled_at"] == 120)
    with closing(new_database()) as other:
        load_analyst(other, [r for r in source if r["measurement"] != target["measurement"]])
        incomplete = analytical_rows(retrieve(other))
        estimates, _ = core(public_task, incomplete, {})
        check(len(estimates) == 11 and target["run"] not in estimates, "Missing source endpoint did not abstain")
        outcomes["missing-source-endpoint"] = {"layer": "source", "outcome": "one-unit-abstained", "answered": 11}
    # Same missing analytical row caused instead by selection failure; the CDM
    # retains the observation and the existing method still abstains.
    db.execute("BEGIN TRANSACTION")
    try:
        db.execute("DELETE FROM terroir.analysis_observation WHERE observation_id=?", [target["measurement"]])
        incomplete = analytical_rows(retrieve(db))
        check(db.execute("SELECT count(*) FROM terroir.observation").fetchone()[0] == 72,
              "Query control deleted source evidence")
        estimates, _ = core(public_task, incomplete, {})
        check(len(estimates) == 11 and target["run"] not in estimates, "Missing query endpoint did not abstain")
        outcomes["missing-selected-endpoint"] = {"layer": "transformation/query", "outcome": "one-unit-abstained", "answered": 11}
    finally:
        db.execute("ROLLBACK")
    rows = analytical_rows(retrieve(db))
    # Simulate a broken numerical transformation, with all grid points still
    # present: existing independent scorer, not the CDM gate, detects error.
    wrong = [dict(r, value=r["value"] * 1e-3) if r["run"] == target["run"] else r for r in rows]
    with closing(new_database()) as other:
        load_analyst(other, [r for r in source if r["sampled_at"] != 120])
        no_grid = analytical_rows(retrieve(other))
    return outcomes, wrong, no_grid


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bundle", type=Path)
    args = parser.parse_args()
    print(json.dumps(replay(args.bundle), indent=2, sort_keys=True, allow_nan=False))


if __name__ == "__main__":
    main()
