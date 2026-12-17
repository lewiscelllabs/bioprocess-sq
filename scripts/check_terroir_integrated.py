#!/usr/bin/env python3
"""P4 operator-only validation; aggregate evidence, never analyst or reference rows."""
import argparse
from collections import Counter
from contextlib import closing
from hashlib import sha256
import json
import re
from pathlib import Path
import subprocess
import sys

import check_terroir_corpus as p2
import check_terroir_fixtures as p1
from evaluation_contract import load_yaml
from terroir_cdm import ROOT, VERSION, load_contract, new_database
from terroir_semantic import project, load_mapping
import terroir_analytical as a
import terroir_corpus as b

BASE = "6a6280f31ddf7ffb7c6ed88fde2ce2b94563b1e7"
P3 = "8b0371e7609e10e0de3d89cfb7025349940bde6f"
P3_PINS = {
    "scripts/terroir_semantic.py": "3f0b99de8d4d0eab62105ef13fe0f5ba0fd97d9df2fa6ed37ebf84d3fe375dfa",
    "review/terroir/semantic-mapping.json": "72f670e7317643e342820223cbbb6b2894ae1923dfad7f69b069d4c278820807",
    "tests/test_terroir_semantic.py": "cf07b0989f43957c1332520cb5abf915aee1abb795a65aa0c6d08a98ea86327f",
}
FEEDBACK = ROOT / "review/terroir/integrated-feedback.json"


def require(condition, label):
    if not condition:
        raise ValueError(label)


def digest(path):
    return sha256((ROOT / path).read_bytes()).hexdigest()


def read(path):
    return json.loads((ROOT / path).read_text())


def compare(db, sql, rows, label):
    expected = Counter(db.execute(sql).fetchall())
    require(expected == Counter(rows), f"Semantic query mismatch: {label}")
    return sum(expected.values())


def semantic_checks(db):
    """Compare SQL multisets to mapped properties and independently traverse joins."""
    g = project(db)
    v = g.value
    require(g.to_json() == project(db).to_json(), "Non-deterministic mapping")
    require(all(x["target_term"] is None for x in g.metadata["unresolved_external_mappings"]),
            "Unsupported external equivalence")
    direct = {}
    for term, entry in load_mapping()["mappings"].items():
        cols = [col for col, _, _ in entry["properties"]]
        quoted = ", ".join(f'"{c}"' for c in cols)
        direct[term] = compare(db, f'SELECT {quoted} FROM {entry["source"]}',
                               [tuple(v(n, c) for c in cols) for n in g.select(term)], term)
    # Independent traversals: use linked quantity, source record/artifact, times,
    # and physical unit (optional); do not reconstruct joins from label strings.
    def val(node, col):
        return None if node is None else v(node, col)

    def ref(n, link, col):
        return val(g.follow(n, link), col)

    obs = []
    for n in g.select("ObservationVersion"):
        q = g.follow(n, "quantityRef")
        r = g.follow(n, "record_idRef")
        obs.append((*n["key"], ref(n, "unitRef", "unit_id"), v(q, "basis"),
                    v(n, "original_numeric"), v(n, "original_unit"), v(n, "canonical_numeric"),
                    v(n, "canonical_unit"), v(n, "value_state"), v(n, "release_state"),
                    ref(n, "collection_time_idRef", "normalized_us"),
                    ref(n, "acquisition_time_idRef", "normalized_us"),
                    ref(n, "release_time_idRef", "normalized_us"),
                    v(r, "locator"), ref(r, "artifactRef", "sha256")))
    joins = {"observation-provenance": compare(db, """
        SELECT o.study_id,o.observation_id,o.version_id,u.unit_id,o.basis,
          o.original_numeric,o.original_unit,o.canonical_numeric,o.canonical_unit,
          o.value_state,o.release_state,c.normalized_us,t.normalized_us,l.normalized_us,r.locator,a.sha256
        FROM terroir.v_observed_quantity o
        LEFT JOIN terroir.experimental_unit u USING(study_id,unit_id)
        LEFT JOIN terroir.time_point c ON c.study_id=o.study_id AND c.time_id=o.collection_time_id
        LEFT JOIN terroir.time_point t ON t.study_id=o.study_id AND t.time_id=o.acquisition_time_id
        LEFT JOIN terroir.time_point l ON l.study_id=o.study_id AND l.time_id=o.release_time_id
        JOIN terroir.source_record r ON o.record_id=r.record_id
        JOIN terroir.source_artifact a USING(artifact_id)""", obs, "observation-provenance")}
    retro = [tuple(n["key"]) for n in g.select("ObservationVersion")
             if v(n,"value_state") == "provided" and g.follow(n,"unitRef") is not None
             and v(n,"canonical_numeric") is not None]
    joins["retrospective-gate"] = compare(db, "SELECT study_id,observation_id,version_id FROM terroir.v_retro_observation",
                                          retro, "retrospective-gate")
    prospective = []
    for s in g.select("AnalysisSelection"):
        if v(s,"usage") != "predictor":
            continue
        o = g.follow(s,"observationVersionRef")
        c = g.follow(s,"contractRef")
        cut = g.follow(c,"cutoff_time_idRef")
        unit = g.follow(o,"unitRef")
        if (unit is None or cut is None or v(cut,"time_state") != "provided"
                or v(o,"value_state") != "provided" or v(o,"release_state") != "provided"):
            continue
        clock = g.follow(cut,"clockRef")
        scope = g.follow(clock,"scopeUnitRef")
        if scope is not None and scope["id"] != unit["id"]:
            continue
        def aligned(link):
            time = g.follow(o,link)
            return None if time is None else val(g.get("AlignedTime", *time["key"], clock["key"][1]),"aligned_us")
        ac, rel, col = (aligned(link) for link in ("acquisition_time_idRef","release_time_idRef","collection_time_idRef"))
        cutoff = v(cut,"normalized_us")
        if None in (ac,rel,cutoff) or not ac <= rel <= cutoff:
            continue
        if v(o,"target_kind") != "unit" and (col is None or col > ac):
            continue
        prospective.append((*s["key"],ac,rel,cutoff))
    joins["prospective-gate"] = compare(db, """SELECT study_id,contract_id,observation_id,version_id,
        acquisition_us,release_us,cutoff_us FROM terroir.v_asof_observation""", prospective,"prospective-gate")
    joins["group-partition"] = compare(db, """SELECT study_id,contract_id,member_kind,member_id,unit_id,partition_name
        FROM terroir.v_group_partition""",
        [(*n["key"],ref(n,"memberRef","partition_name")) for n in g.select("Partition")],"group-partition")
    routes = []
    for n in g.select("Pathway"):
        req = [r for r in g.select("PathwayRequirement") if g.follow(r,"pathwayRef")["id"] == n["id"]]
        count = sum(v(r,"fulfillment_state") == "satisfied" for r in req)
        complete = v(n,"applicability_state") == "applicable" and v(n,"qualification") == "qualified" and bool(req) and count == len(req)
        routes.append((*n["key"],len(req),count,complete))
    joins["route-conjunction"] = compare(db, """SELECT study_id,contract_id,pathway_id,requirement_count,
        satisfied_count,declared_complete FROM terroir.v_route_evidence""", routes,"route-conjunction")
    joins["design"] = compare(db, """SELECT study_id,cell_id,design_id,observed_count,design_kind,assignment_mechanism
        FROM terroir.v_design_cells""", [(*n["key"],v(n,"design_id"),v(n,"observed_count"),
        ref(n,"designRef","design_kind"),ref(n,"designRef","assignment_mechanism")) for n in g.select("DesignCell")],"design")
    joins["replicate"] = compare(db, """SELECT study_id,contract_id,candidate_id,replicate_id,observation_id,version_id,
        unit_id,value_state,original_numeric FROM terroir.v_candidate_replicates""", [
        (*n["key"][:4],ref(n,"observationVersionRef","observation_id"),ref(n,"observationVersionRef","version_id"),
         ref(n,"unitRef","unit_id"),ref(n,"observationVersionRef","value_state"),
         ref(n,"observationVersionRef","original_numeric")) for n in g.select("CandidateReplicate")],"replicate")
    return {"class_row_counts": direct, "traversal_row_counts": joins,
            "unresolved_record_counts": dict(sorted(Counter(r["code"] for r in g.unresolved).items())),
            "unresolved_external_count": len(g.metadata["unresolved_external_mappings"]),
            "deterministic": True}


def semantic_snapshots(bundle):
    a_src = a.analyst_projection(load_yaml(ROOT/a.INPUT))
    result = {}
    for label, source, omits in (("seven-fixtures", a_src, {}), ("A4-unknown-release", {"A4":a_src["A4"]}, {"omit_release":"timely"})):
        with closing(new_database()) as db:
            a.load_analyst(db,source,**omits)
            result[label] = semantic_checks(db)
    require(result["seven-fixtures"]["traversal_row_counts"]["prospective-gate"] > 0 and
            result["A4-unknown-release"]["traversal_row_counts"]["prospective-gate"] == 0,
            "Unknown release failed to exclude prospective predictor")
    manifest, _, task, _, _ = p2.checked_context(bundle)
    source, baseline = p2.project_analyst(bundle,manifest,task)
    with closing(new_database()) as db:
        b.load_analyst(db,source)
        p2.check_roundtrip(source,b.retrieve(db),baseline)
        result["SQI-0001"] = semantic_checks(db)
    require(result["SQI-0001"]["traversal_row_counts"]["observation-provenance"] == 72,
            "Incomplete corpus mapping")
    return result


def feedback():
    """Validate scoped reviewed feedback against #271 keys and exact 66-role register."""
    contract = read("review/miaybe-proposal/reporting-interface.json")
    core = load_contract()
    data = json.loads(FEEDBACK.read_text())
    elements = {e["proposal_id"]:e["registry_role"] for e in contract["elements"]}
    known = set(core["roles"]) | set(elements)
    schema = contract["feedback_contract"]
    fixture_routes = load_yaml(ROOT/"benchmarks/analytical-fixtures/registry-links.yaml")["fixtures"]
    for record in data["occurrences"]:
        require(set(schema["required_keys"]) <= set(record), "Incomplete #271 feedback")
        require(record["proposal_id_or_registry_role"] in known, "Unknown role")
        case = record["fixture_or_sqi"]
        if case in fixture_routes:
            require(set(record["scientific_route_ids"]) <= set(fixture_routes[case]["sets"]),
                    f"Unknown fixture route: {case}")
        for key in ("mapping_status","preservation_outcome","scientific_outcome","gap_class"):
            require(record[key] in schema[key], f"Invalid {key}")
    require(set(elements) <= {r["proposal_id_or_registry_role"] for r in data["occurrences"]},
            "Missing MIAYBE obligation feedback")
    roles = {}
    for role, prior in core["roles"].items():
        indexes = [i for i,r in enumerate(data["occurrences"])
                   if elements.get(r["proposal_id_or_registry_role"],r["proposal_id_or_registry_role"]) == role
                   and r["preservation_outcome"] == "pass"]
        roles[role] = {"structural_disposition":prior["disposition"], "relations":prior["relations"],
                       "scope_status":"scoped-evidence-only" if indexes else "untested",
                       "occurrence_indexes":indexes}
    require(len(roles)==66,"Role denominator changed")
    return {"roles":roles, **data}


def run(bundle):
    core = load_contract(verify_evidence=True)
    for path, expected in P3_PINS.items():
        require(digest(path)==expected, f"P3 dependency changed: {path}")
    one = p1.replay()
    require(len(one["preservation"])==7 and all(r["matches_analyst_projection"] for r in one["preservation"]), "Fixture preservation failed")
    require(len(one["controls"])==33 and all(r["matches_reference"] for r in one["controls"]), "Reference controls failed")
    two = p2.replay(bundle)
    semantic = semantic_snapshots(bundle)
    # Existing test suites exercise additional injected structural, access, and
    # isolation controls. P2 private replay was executed above; no opt-in skip here.
    patterns = ["test_terroir_cdm.py","test_terroir_analytical.py","test_terroir_semantic.py","test_miaybe*.py","test_terroir_integrated.py"]
    tests = {}
    for pattern in patterns:
        proc = subprocess.run([sys.executable,"-m","unittest","discover","-s","tests","-p",pattern],
                              cwd=ROOT,capture_output=True,text=True)
        require(proc.returncode==0, f"Regression failure: {pattern}: {proc.stderr}")
        match = re.search(r"Ran (\d+) tests?",proc.stderr)
        require(match and "skipped=" not in proc.stderr, f"Incomplete regression: {pattern}")
        tests[pattern] = int(match[1])
    ref = load_yaml(ROOT/p1.REFERENCES)
    controls = [{**{k:v for k,v in c.items() if k!="observed"},
                 "expected_status":ref["fixtures"][c["fixture"]]["controls"][c["control"]]["status"],
                 "expected_reason":ref["fixtures"][c["fixture"]]["controls"][c["control"]].get("reason")}
                for c in one["controls"]]
    rest = [dict(sqi=r["sqi"],context=r["context"],view=r["view"],status="not-replayed")
            for r in read("benchmarks/synthetic/execution/summary.json")["records"]
            if r["qualification"]=="eligible" and not (r["sqi"]=="SQI-0001" and r["view"]=="reference-complete")]
    return {"version":"0.1.0-pilot","scope":"bounded local synthetic evidence; no production or external equivalence",
            "pins":{"p0_p1_p2_main":BASE,"p3_review_head":P3,"p3_files":P3_PINS,
                    "core_evidence":core["pins"],"p1_inputs":one["input_sha256"],"p1_adapter":one["adapter_sha256"],
                    "p2_binding":two["binding_sha256"],"p2_code":two["code_sha256"],
                    "feedback":digest(FEEDBACK.relative_to(ROOT)),"runner":digest("scripts/check_terroir_integrated.py")},
            "environment":one["environment"],"core_version":VERSION,"p1":{"preservation":one["preservation"],
                "controls":controls,"tolerance":one["tolerance"],"declared_routes":one["declared_fixture_routes"],
                "verified_sqis":[]},
            "p2":two,"semantic":semantic,"regression_tests":tests,"feedback":feedback(),
            "remaining_eligible_context_views":rest,
            "demonstrated_scientific_answerability":{"mechanism_fixture_controls":33,
                "fixture_sufficient":sum(c["status"]=="tested-sufficient" for c in controls),
                "fixture_insufficient":sum(c["status"]=="tested-insufficient" for c in controls),
                "biological_sqi_view_pairs":1,"qualified_biological_substitutions":0,
                "whole_portfolio_answerability":"not-established","human_scientific_acceptance":"pending"}}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bundle",type=Path)
    args=parser.parse_args()
    print(json.dumps(run(args.bundle),sort_keys=True,indent=2,allow_nan=False))


if __name__=="__main__":
    main()
