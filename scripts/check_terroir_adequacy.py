#!/usr/bin/env python3
"""#38 local preservation probes, NOT a TERROIR mapping or conformance test.

Use only pinned public synthetic inputs. A disposable typed cell transport
separates row identity, field identity, scalar values and fixture metadata.
Existing #35 methods see the reconstructed analyst fixture, not the reference.
"""
import argparse
from collections import Counter
from contextlib import closing
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import re
import shutil
import sqlite3
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory

from jsonschema import ValidationError

from assess_miaybe_methodology import compare_examples, normalize_source
from check_analytical_fixtures import matches, run_control
from evaluation_contract import ROOT, load_yaml
from generate_requirement_registry import candidate_slots

DIRECTORY = ROOT / "review/terroir-adequacy"
PLAN = DIRECTORY / "review-plan.yaml"
OUTPUT = DIRECTORY / "results.json"


def read_json(path):
    return json.loads((ROOT / path).read_bytes())


def encode(value):
    return json.dumps(value, sort_keys=True, allow_nan=False)


def transport(columns, rows, metadata, *, mutate=None):
    """Local storage/query witness: no invented mappings to a production CDM.

    Ordinals denote source records only, never experimental independence.
    Each cell is separately keyed and typed, and metadata stays out of rows.
    Missing keys vs null and repeated rows are not coalesced.
    """
    with closing(sqlite3.connect(":memory:")) as db:
        db.executescript("""
            PRAGMA foreign_keys = ON;
            CREATE TABLE fields (ordinal INTEGER UNIQUE, name TEXT PRIMARY KEY);
            CREATE TABLE records (ordinal INTEGER PRIMARY KEY);
            CREATE TABLE cells (record INTEGER REFERENCES records(ordinal),
                field TEXT REFERENCES fields(name), value TEXT NOT NULL,
                PRIMARY KEY (record, field));
            CREATE TABLE metadata (name TEXT PRIMARY KEY, value TEXT NOT NULL);
        """)
        db.executemany("INSERT INTO fields VALUES (?,?)", enumerate(columns))
        for i, row in enumerate(rows):
            db.execute("INSERT INTO records VALUES (?)", (i,))
            db.executemany("INSERT INTO cells VALUES (?,?,?)",
                           ((i, name, encode(v)) for name, v in zip(columns, row, strict=True)))
        db.executemany("INSERT INTO metadata VALUES (?,?)",
                       ((name, encode(v)) for name, v in metadata.items()))
        if mutate:
            mutate(db)
        fields = [r[0] for r in db.execute("SELECT name FROM fields ORDER BY ordinal")]
        restored = []
        for (i,) in db.execute("SELECT ordinal FROM records ORDER BY ordinal"):
            values = dict(db.execute("SELECT field,value FROM cells WHERE record=?", (i,)))
            if set(values) != set(fields):
                raise ValueError("incomplete row or failed field join")
            restored.append([json.loads(values[f]) for f in fields])
        meta = {k: json.loads(v) for k, v in db.execute("SELECT name,value FROM metadata")}
    return fields, restored, meta


def fixture_transport(fixture, *, mutate=None):
    # Preserve assumptions, clocks and routes as separate fixture-level metadata.
    meta = {k: v for k, v in fixture.items() if k not in {"rows", "columns"}}
    columns, rows, meta = transport(fixture["columns"], fixture["rows"], meta, mutate=mutate)
    return {**meta, "columns": columns, "rows": rows}


def control_result(fid, fixture, ref, control, tolerance):
    expected = ref["controls"][control]
    value, reason = run_control(fid, fixture, expected)
    compare_to = expected.get("compare_to")
    target = ref["controls"][compare_to]["value"] if compare_to else expected.get("value")
    if reason is None and target is not None and not matches(value, target, tolerance):
        reason = "outside-tolerance"
    status = "tested-insufficient" if reason else "tested-sufficient"
    return {"observed": value, "reason": reason, "status": status,
            "matches_reference": (status == expected["status"] and reason == expected.get("reason")
                                  and matches(value, expected.get("value"), tolerance))}


def example_transport(source):
    """Transport normalized individual observation fields and source context.
    This tests the already existing #37 logical normalization, not CDM tables.
    """
    observations = list(source["observations"].items())
    fields = list(observations[0][1])
    columns = ["observation_key", *fields]
    rows = [[key, *(row[f] for f in fields)] for key, row in observations]
    columns, rows, meta = transport(columns, rows,
                                    {k: v for k, v in source.items() if k != "observations"})
    meta["observations"] = {r[0]: dict(zip(columns[1:], r[1:], strict=True)) for r in rows}
    return meta


def semantic_probes(demo, profile):
    applicable = compare_examples(demo, profile)
    sources = applicable["normalized_sources"]
    out = []
    for source in sources:
        actual = example_transport(source)
        out.append({"test": "normalized-source-preservation", "study": source["study"],
                    "observations": len(actual["observations"]),
                    "passed": encode(actual) == encode(source),
                    "scope": "local normalized observation transport"})
    # Existing #37 positive uses distinct units, equal canonical values, and different release times.
    for key, expected in (("release_times_preserved", [25, 30]),
                          ("matched_quantities", demo["expected_equivalent_quantities"])):
        out.append({"test": key, "observed": applicable[key], "passed": applicable[key] == expected})
    # Negative controls are authored mutations, not observed TERROIR failures.
    def reject(name, edit, why, *, compare=False):
        bad = deepcopy(demo if compare else demo["sources"][0])
        edit(bad)
        try:
            compare_examples(bad, profile) if compare else normalize_source(bad, profile)
        except (ValidationError, ValueError):
            out.append({"test": name, "gap_class": why, "passed": True})
        else:
            out.append({"test": name, "gap_class": why, "passed": False})

    reject("same-unit-different-analyte",
           lambda s: s["observations"][0].update(analyte="total-cells"), "semantic-mapping")
    reject("unknown-mass-molar-binding",
           lambda s: s["mappings"][2].update(source_unit="mmol/L"), "semantic-mapping")
    reject("wrong-sample-join",
           lambda s: s["observations"][0].update(sample_ref="not-the-sample"), "transformation")
    reject("unbound-clock",
           lambda s: s["sample"]["collection_time"].update(clock_ref="wrong-clock"), "semantic-mapping")
    reject("actual-vs-assigned-mismatch",
           lambda d: d["sources"][1]["contrast"].update(basis="actual"), "semantic-mapping", compare=True)
    reject("different-method-revision",
           lambda d: d["sources"][1]["methods"][0].update(revision="not-1"),
           "scientific-adequacy", compare=True)
    reject("missing-recipe-revision",
           lambda s: next(r for r in s["references"] if r["entity_type"] == "recipe").pop("revision"),
           "source-reporting")
    reject("numeric-unknown",
           lambda s: s["observations"][0].update(status="unknown", reason="not available"),
           "semantic-mapping")
    # Known limitation of the shared example schema: unknown release cannot be represented.
    reject("unknown-release-blocks-example-not-retrospective-value",
           lambda s: s["observations"][0].pop("release_time"), "representation")
    for status in ("unknown", "not-applicable", "withheld", "unavailable"):
        source = deepcopy(demo["sources"][0])
        obs = source["observations"][0]
        obs.pop("value")
        obs.update(status=status, reason="test explicit status")
        normalized = normalize_source(source, profile)
        restored = example_transport(normalized)["observations"][obs["id"]]
        out.append({"test": "status-" + status, "passed": restored["status"] == status
                    and restored["canonical_value"] is None
                    and restored["original"]["reason"] == obs["reason"]})
    source = deepcopy(demo["sources"][0])
    obs = source["observations"][0]
    obs.pop("value")
    obs.update(status="censored", reason="below detection", censor_limit={"value": 100, "qualifier": "<"})
    restored = example_transport(normalize_source(source, profile))["observations"][obs["id"]]
    out.append({"test": "status-censored", "passed": restored["status"] == "censored"
                and restored["canonical_value"] is None
                and restored["original"]["censor_limit"] == obs["censor_limit"]})
    # A single observation can be repeated at the same sample/quantity without
    # merging its identity. The sample-level metadata is shared, not duplicated.
    source = deepcopy(demo["sources"][0])
    repeat = deepcopy(source["observations"][0])
    repeat["id"] += "-repeat"
    source["observations"].append(repeat)
    normalized = normalize_source(source, profile)
    restored = example_transport(normalized)
    out.append({"test": "repeat-same-sample-quantity", "passed": restored == normalized
                and len(restored["observations"]) == len(source["observations"])})
    return out


def mutation_probes(fixtures, refs, tolerance):
    out = []
    # Source absence: A1's pre-existing negative masks a key before analysis.
    result = control_result("A1", fixture_transport(fixtures["A1"]), refs["A1"], "no-run", tolerance)
    out.append({"test": "source-missing-key", "gap_class": "source-reporting",
                "observed": result, "passed": result["matches_reference"]})
    # Representational loss: a storage model drops a required repeated record.
    def drop_replicate(db):
        db.execute("DELETE FROM cells WHERE record=5")
        db.execute("DELETE FROM records WHERE ordinal=5")
    restored = fixture_transport(fixtures["A7"], mutate=drop_replicate)
    result = control_result("A7", restored, refs["A7"], "complete", tolerance)
    out.append({"test": "lost-failing-replicate", "gap_class": "representation",
                "observed": result, "passed": restored != fixtures["A7"] and result["observed"] == 5
                and not result["matches_reference"]})
    # ETL misjoin: swap a run key while keeping all cells; numerical result changes.
    def wrong_join(db):
        db.execute("UPDATE cells SET value=? WHERE record=1 AND field='run'", (encode("R1"),))
    result = control_result("A1", fixture_transport(fixtures["A1"], mutate=wrong_join),
                            refs["A1"], "complete", tolerance)
    out.append({"test": "misjoined-run", "gap_class": "transformation", "observed": result,
                "passed": result["observed"] == 9 and not result["matches_reference"]})
    def wrong_scale(db):
        db.execute("UPDATE cells SET value=? WHERE record=2 AND field='vcd'", (encode(4000),))
    result = control_result("A1", fixture_transport(fixtures["A1"], mutate=wrong_scale),
                            refs["A1"], "complete", tolerance)
    out.append({"test": "wrong-numeric-scale", "gap_class": "transformation", "observed": result,
                "passed": result["observed"] == 4000 and not result["matches_reference"]})
    def broken_join(db):
        db.execute("DELETE FROM cells WHERE record=0 AND field='run'")
    try:
        fixture_transport(fixtures["A1"], mutate=broken_join)
    except ValueError:
        out.append({"test": "failed-join", "gap_class": "access-query", "passed": True})
    else:
        out.append({"test": "failed-join", "gap_class": "access-query", "passed": False})
    # Intact transport cannot repair the wrong estimand or a model's insufficiency.
    for fid, case in (("A3", "crude"), ("A6", "imperfect-proxy"), ("A4", "late-release")):
        restored = fixture_transport(fixtures[fid])
        result = control_result(fid, restored, refs[fid], case, tolerance)
        out.append({"test": fid + "-" + case, "gap_class": "scientific-adequacy", "observed": result,
                    "passed": restored == fixtures[fid] and result["matches_reference"]
                    and result["status"] == "tested-insufficient"})
    return out


def mapping_review(plan, registry, profile, spec, assessment, links):
    props = {e["role"]: e for e in spec["elements"]}
    counts = {e["role"]: e for e in assessment["field_role_dispositions"]}
    role_reviews = plan["review_roles"]
    if not set(props) <= set(role_reviews) <= set(registry["elements"]):
        raise ValueError("Review scope must include 11 proposal roles and known baseline roles only")
    if set(profile["role_bindings"]) != set(registry["elements"]):
        raise ValueError("Profile and independent registry disagree")
    required = {r for f in links["fixtures"].values() for a in f["anchors"].values()
                for rr in a.values() for r in rr}
    if not required <= set(role_reviews):
        raise ValueError("Missing anchored baseline role")
    result = []
    for role, design in role_reviews.items():
        binding = profile["role_bindings"][role]
        anchors = sorted({sqi for f in links["fixtures"].values() for sqi, cols in f["anchors"].items()
                          if any(role in roles for roles in cols.values())})
        affected = sorted(sqi for sqi, row in registry["instances"].items()
                          if role in candidate_slots(row, registry["condition_rules"]))
        sq_count = len({registry["instances"][sqi]["sq_id"] for sqi in affected})
        if role in counts and (sq_count, len(affected)) != (
                counts[role]["candidate_sq"], counts[role]["candidate_sqi"]):
            raise ValueError("Candidate incidence drift: " + role)
        e = props.get(role, {})
        result.append({
            "registry_role": role, "proposal_id": binding["proposal_id"],
            "logical_entity": binding["logical_entity"], **design,
            "CDM_path": None, "semantic_mapping_status": "untested",
            "evidence_scope": "design-review only; TERROIR version unavailable",
            "gap_class": "unresolved", "affected_sqi": affected, "candidate_sq_count": sq_count,
            "candidate_sqi_count": len(affected), "mechanism_anchors": anchors,
            "acquisition_path": e.get("acquisition_paths", {
                "burden_kind": registry["elements"][role]["burden_kind"],
                "guidance": design["remediation"]}),
            "registry_definition": registry["elements"][role]["definition"],
        })
    return result


def changed_pins(root, plan):
    return [path for path, digest in plan["pins"].items()
            if not (root / path).is_file()
            or sha256((root / path).read_bytes()).hexdigest() != digest]


def replay_pinned_inputs(plan):
    """Run the same review against its immutable inputs, never the new #37 contract.

    The input commit predates the #38 review itself. Overlay only the review
    runner and plan, validate every pin before running, and keep generated
    output in the temporary tree. No checkout, network access or in-place
    restoration of main's corrected contracts is required.
    """
    commit = plan["input_commit"]
    if not re.fullmatch(r"[0-9a-f]{40}", commit):
        raise ValueError("Historical replay requires a full input commit SHA")
    with TemporaryDirectory(prefix="terroir-review-") as work:
        root = Path(work) / "inputs"
        root.mkdir()
        archive = Path(work) / "inputs.tar"
        try:
            subprocess.run(["git", "archive", "--format=tar",
                            f"--output={archive}", commit],
                           cwd=ROOT, check=True, capture_output=True)
        except subprocess.CalledProcessError as exc:
            raise ValueError(f"Cannot archive pinned input commit {commit}; "
                             "use a full Git checkout") from exc
        with tarfile.open(archive) as bundle:
            bundle.extractall(root, filter="data")
        drift = changed_pins(root, plan)
        if drift:
            raise ValueError("Historical commit does not match pinned evidence: "
                             + ", ".join(drift))
        runner = root / "scripts/check_terroir_adequacy.py"
        historical_plan = root / PLAN.relative_to(ROOT)
        historical_plan.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(Path(__file__).resolve(), runner)
        shutil.copy2(PLAN, historical_plan)
        # The child imports the pinned version of every scientific method
        # from its own tree. With all pins verified, it runs directly rather
        # than recursing into this historical replay path.
        subprocess.run([sys.executable, str(runner)], cwd=root, check=True)
        return json.loads((root / OUTPUT.relative_to(ROOT)).read_bytes())


def build_report():
    plan = load_yaml(PLAN)
    if changed_pins(ROOT, plan):
        return replay_pinned_inputs(plan)
    profile = read_json("review/miaybe-proposal/semantic-profile.json")
    spec = read_json("review/miaybe-proposal/specification.json")
    assessment = read_json("review/miaybe-proposal/assessment.json")
    methodology = read_json("review/miaybe-proposal/methodology-assessment.json")
    registry = read_json("review/requirements/registry.json")
    inputs = load_yaml(ROOT / "benchmarks/analytical-fixtures/inputs.yaml")
    reference = load_yaml(ROOT / "benchmarks/analytical-fixtures/references.yaml")
    links = load_yaml(ROOT / "benchmarks/analytical-fixtures/registry-links.yaml")
    fixtures, refs, tolerance = inputs["fixtures"], reference["fixtures"], reference["absolute_tolerance"]
    ablation = read_json("benchmarks/ablation/results.json")
    results = {}
    for fid, fixture in fixtures.items():
        restored = fixture_transport(fixture)
        controls = {key: control_result(fid, restored, refs[fid], key, tolerance)
                    for key in refs[fid]["controls"]}
        # Accepted original results are separate evidence; compare both the input and control outputs.
        original = {c["control"]: c for c in ablation["analytical"][fid]["controls"]}
        if set(original) != set(controls):
            raise ValueError("Accepted control drift")
        agrees = all(matches(c["observed"], original[k]["observed"], tolerance)
                     and c["reason"] == original[k]["reason"] and c["status"] == original[k]["status"]
                     for k, c in controls.items())
        results[fid] = {"source_preserved": encode(restored) == encode(fixture),
                        "rows": len(fixture["rows"]), "anchors": fixture["anchors"],
                        "controls": controls, "agrees_with_accepted_controls": agrees,
                        "named_sets": links["fixtures"][fid]["sets"],
                        "terroir_status": "blocked"}
    mappings = mapping_review(plan, registry, profile, spec, assessment, links)
    reviewed = {r["registry_role"] for r in mappings}
    remaining = {k: v for k, v in profile["role_bindings"].items() if k not in reviewed}
    summary = read_json("benchmarks/synthetic/execution/summary.json")
    context = [r for r in summary["records"] if r["context"] == "core-peak_observed_vcd"
               and r["view"] == "reference-complete"]
    if len(context) != 1 or context[0]["qualification"] != "eligible":
        raise ValueError("Selected context no longer eligible")
    return {
        "version": plan["version"], "input_commit": plan["input_commit"], "pins": plan["pins"],
        "resources": plan["resources"], "gate": plan["gate"],
        "scope": "local fixture transport and #37 semantic review only; actual TERROIR mapping/round-trip blocked",
        "denominators": {"registry_roles": len(registry["elements"]), "reviewed_design_roles": len(mappings),
                         "remaining_logical_roles": len(remaining), "catalog_sq": len(registry["canonical_index"]),
                         "catalog_sqi": len(registry["instances"]), "actual_cdm_mappings": 0,
                         "actual_cdm_roundtrips": 0, "verified_harmonizable_sq": None,
                         "verified_harmonizable_sqi": None, "verified_sufficient_set_coverage": None},
        "mapping_review": mappings, "remaining_role_dispositions": remaining,
        "profile_dispositions": dict(Counter(x["disposition"] for x in profile["role_bindings"].values())),
        "fixture_roundtrips": results, "registry_alternatives": links["registry_alternatives"],
        "negative_probes": mutation_probes(fixtures, refs, tolerance),
        "semantic_probes": semantic_probes(read_json("review/miaybe-proposal/harmonization-examples.json"), profile),
        "selected_corpus_context": {"status": "blocked-no-frozen-payload-or-authorized-CDM",
                                    "accepted_baseline_not_reexecuted": context[0],
                                    "freeze_sha256": links["corpus"]["freeze_sha256"]},
        "priority_basis": {"uniform_primary": True, "stakeholder_sensitivity": "inherited #97/#98/#266; no rescoring",
                           "score_diagnostics": methodology["priority_diagnostics"],
                           "shortlist_projection": assessment["portfolios"][1]["candidate_projection"],
                           "baseline_unavailable_sensitivity": assessment["unavailable_baseline_sensitivity"]},
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--check", action="store_true", help="Check deterministic report against tracked results")
    args = p.parse_args()
    report = build_report()
    fixtures = report["fixture_roundtrips"]
    passed = (all(x["source_preserved"] and x["agrees_with_accepted_controls"]
                  and all(c["matches_reference"] for c in x["controls"].values()) for x in fixtures.values())
              and all(x["passed"] for x in report["negative_probes"] + report["semantic_probes"]))
    if not passed:
        raise SystemExit("One or more local preservation or discrimination probes failed")
    rendered = json.dumps(report, indent=2, sort_keys=True, allow_nan=False) + "\n"
    if args.check:
        if OUTPUT.read_text() != rendered:
            raise SystemExit("Tracked report differs from replay")
    else:
        OUTPUT.write_text(rendered)
    print(f"{len(fixtures)} fixture transports, {sum(len(x['controls']) for x in fixtures.values())} controls; "
          f"{len(report['negative_probes'])} mutation probes and {len(report['semantic_probes'])} semantic probes. "
          "Actual TERROIR mapping and conformance BLOCKED.")


if __name__ == "__main__":
    main()
