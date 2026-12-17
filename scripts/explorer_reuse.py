"""#287: bounded scientific reuse projection and local source execution.

No controlled bundle access. Published examples are the two existing public
SQI-0001 layouts, executed at build time, not browser-generated answers.
"""
from collections import Counter
from hashlib import sha256
import json

from run_miaybe_demo import run
from explorer_disclosure import public_fixtures

EVIDENCE = "review/terroir/miaybe-portfolio-evidence.json"
EVIDENCE_SHA = "872b986d9ba838eeab7cddd5fc28dd1a715e02fbefe528565e68a72bc6ce9a88"
ACCEPTED = "8b98bfab110e31e664c00c290953e72defa4cb25"
ASSESSMENT = "review/miaybe-proposal/assessment.json"
METHOD = "review/miaybe-proposal/methodology-assessment.json"
MAPPING = "synthetic/miaybe-demo/source-mappings.json"


def digest(root, name):
    return sha256((root / name).read_bytes()).hexdigest()


def read(root, name):
    return json.loads((root / name).read_text(encoding="utf-8"))


def verified_portfolio(root):
    """Authenticate the accepted immutable manifest and its exact inputs."""
    if digest(root, EVIDENCE) != EVIDENCE_SHA:
        raise ValueError("MIAYBE portfolio evidence drift; review before projection")
    data = read(root, EVIDENCE)
    for path, expected in {**data["pins"], **data["implementation_sha256"],
                           "review/terroir/miaybe-portfolio-bindings.json": data["mapping_sha256"]}.items():
        if digest(root, path) != expected:
            raise ValueError(f"MIAYBE evidence input drift: {path}")
    for record in data["records"]:
        if digest(root, record["fixture"]) != record["fixture_sha256"]:
            raise ValueError("MIAYBE evidence fixture drift")
    return data


def public_record(record):
    """Deliberate aggregate allowlist; never expose controlled rows or oracle."""
    reporting = record["reporting"]
    verification = record["verification"]
    matched = (record["status"] == "answered" and verification["status"] == "matched"
               and verification["evaluation"] == record["evaluation"] and record["result"] is not None)
    source_result = record.get("result") or {}
    public_answer = None
    if matched and record["evaluation"] in public_fixtures()[0] and isinstance(source_result.get("estimate"), (int, float)):
        public_answer = {"estimate": source_result["estimate"], "unit": source_result["unit"]}
    return {
        "sqi": record["sqi"], "evaluation": record["evaluation"],
        "status": record["status"], "matched": matched,
        "canonical": None if record["canonical"] is None else {
            k: record["canonical"][k] for k in ("rows", "query", "sha256")},
        "verification": verification["status"],
        "public_scalar_answer": public_answer,
        "role_dispositions": {role: {k: v for k, v in counts.items() if k not in
                                     ("existing", "automatic", "derived", "external", "manual")}
                              for role, counts in reporting["per_role"].items()},
        "pathways": reporting["pathway_counts"],
        "gaps": [{k: g[k] for k in ("code", "classification", "detail", "occurrences")}
                 for g in reporting["gaps"]],
    }


def build_coverage(root, index, data):
    """Full catalog denominator; nested SQ aggregation uses distinct IDs."""
    for p, expected in {ASSESSMENT: "410e278f392bdb13141a3b0f9569efd14c488cf3a6cb6e5115705469a8b3025b",
                        METHOD: "57782cbdc041d24e6afce2c7716cc0d615992ef0d71fddb41ba6fd19f62c6b34"}.items():
        if digest(root, p) != expected:
            raise ValueError("Historical projection drift; review before projection")
    assessment = read(root, ASSESSMENT)
    portfolios = assessment["portfolios"]
    roles = {e["id"]: e["role"] for e in read(root, "review/miaybe-proposal/provisional-specification.json")["elements"]}
    attempted = {r["sqi"]: public_record(r) for r in data["records"]}
    if len(attempted) != 25 or len(data["records"]) != 25:
        raise ValueError("Expected 25 unique portfolio SQIs")
    matches = {sqi for sqi, r in attempted.items() if r["matched"]}
    if len(matches) != data["summary"]["distinct_matched"]:
        raise ValueError("Portfolio distinct recovery mismatch")
    biology = [{"sqi": r["sqi"], "view": r["view"], "status": r["status"],
                "matched": r["status"] == "answered" and r["verification"]["status"] == "matched"
                and r["verification"]["evaluation"] == r["evaluation"]}
               for r in data["biological"]["records"]]
    if not {r["sqi"] for r in biology if r["matched"]} <= matches:
        raise ValueError("Biological coverage must not be double-counted")
    designs = {r["sqi_id"]: r for r in index["benchmark"]["shared_study_plan"]["mappings"]}
    entries = {e["instance_id"]: e for e in index["benchmark"]["evaluations"]}
    projected = [set(p["uncovered_sqi"]) for p in portfolios]
    questions = []
    for q in index["questions"]:
        children = []
        for instance in q["instances"]:
            sqi = instance["id"]
            e = entries[sqi]
            r = attempted.get(sqi)
            if r and (e["evaluation"]["id"] != r["evaluation"] or e["question_id"] != q["id"]):
                raise ValueError("Portfolio catalog association drift")
            dataset = index["benchmark"]["datasets"].get(e["dataset_id"]) or {}
            children.append({
                "id": sqi, "evaluation": e["evaluation"]["id"],
                "projected": [sqi not in uncovered for uncovered in projected],
                "design": designs.get(sqi, {}).get("mapping_status", "untested"),
                "public_dataset": bool(dataset.get("available") and dataset.get("distribution") == "public"),
                "submitted": ("eligible" if r["matched"] else "blocked") if r else "untested",
                "terroir": ("queried" if r["canonical"] else "not-reached") if r else "untested",
                "recovery": ("matched" if r["matched"] else r["status"]) if r else "untested",
                "evidence": r,
            })
        questions.append({"id": q["id"], "instances": children})
    flat = [i for q in questions for i in q["instances"]]
    if len(questions) != 221 or len(flat) != 286 or set(attempted) - {i["id"] for i in flat}:
        raise ValueError("Catalog coverage denominator drift")
    curves = []
    for n, p in enumerate(portfolios):
        projected_ids = {i["id"] for i in flat if i["projected"][n]}
        # Intersection of accepted projections with the current matched set,
        # NOT a rerun under this reduced portfolio or proof of sufficiency.
        used_roles = {r["sqi"] for r in data["records"] if r["sqi"] in matches and
                      {roles[k] for k, v in r["reporting"]["per_role"].items()
                       if v.get("candidate-satisfied")} <= set(p["roles"])}
        curves.append({"portfolio": p["portfolio"], "role_count": p["role_count"],
                       "burden": p["illustrative_role_burden"], "projection": p["candidate_projection"],
                       "projected_and_matched": len(projected_ids & matches),
                       "matched_with_observed_used_roles_contained": len(used_roles)})
    counts = Counter()
    per_role = {}
    gap_codes = Counter()
    for record in data["records"]:
        counts.update(record["reporting"]["pathway_counts"])
        gap_codes.update({g["code"] for g in record["reporting"]["gaps"]})
        for role, disp in record["reporting"]["per_role"].items():
            per_role.setdefault(role, Counter()).update(disp)
    controls = [dict(sqi=c["sqi"], control=c["control"], outcome=c["outcome"],
                     pathways=c.get("pathway_counts", {}), gap_codes=c["gap_codes"]) for c in data["controls"]]
    return {
        "version": "0.1.0", "accepted_commit": ACCEPTED,
        "pins": {p: digest(root, p) for p in (EVIDENCE, ASSESSMENT, METHOD, MAPPING)},
        "summary": {"sq": len(questions), "sqi": len(flat), "attempted": len(attempted),
                    "matched": len(matches), "abstained": sum(r["status"] == "abstained" for r in attempted.values()),
                    "untested": len(flat) - len(attempted),
                    "matched_any_sq": sum(any(i["recovery"] == "matched" for i in q["instances"]) for q in questions),
                    "matched_all_sq": sum(all(i["recovery"] == "matched" for i in q["instances"]) for q in questions),
                    "attempted_sq": sum(any(i["evidence"] for i in q["instances"]) for q in questions),
                    "biological_pairs": len(biology), "biological_matched": sum(r["matched"] for r in biology)},
        "questions": questions, "portfolios": curves, "biological": biology,
        "structural_roles": read(root, "review/miaybe-proposal/provisional-specification.json")["evidence"]["structural"],
        "pathway_occurrences": dict(counts), "per_role": per_role, "gap_sqi_counts": dict(gap_codes), "controls": controls,
    }


def composition_results(coverage):
    """Accepted aggregate evidence, not invented #284 envelope claims."""
    return {i["id"]: [{"stage": "execution", "status": i["evidence"]["status"],
                       "independent_recovery": i["evidence"]["matched"],
                       "role_dispositions": i["evidence"]["role_dispositions"], "reported_states": {},
                       "gap_classes": sorted({g["classification"] for g in i["evidence"]["gaps"]})}]
            for q in coverage["questions"] for i in q["instances"] if i["evidence"]}


def execute_source(payload):
    """Allowlisted public synthetic route only. Returns actual #284 result."""
    if not isinstance(payload, dict) or payload.get("sqi") != "SQI-0001":
        raise ValueError("Only registered synthetic SQI-0001 supports interactive source capture")
    source = payload.get("source", {})
    if not isinstance(source, dict) or not isinstance(source.get("csv"), str) or len(source["csv"].encode()) > 128000:
        raise ValueError("Expected bounded synthetic CSV")
    if source.get("mapping_id") not in ("sqi-0001-long", "sqi-0001-wide") or not isinstance(source.get("metadata"), dict):
        raise ValueError("Expected one of the two registered source layouts and metadata")
    if payload.get("claims"):
        raise ValueError("Capture workflow accepts source declarations only; use the existing CLI for claim previews")
    # The builder is not an importer of arbitrary result files.
    return run(payload)


def build_reuse(root, index, local_input=None):
    data = verified_portfolio(root)
    coverage = build_coverage(root, index, data)
    examples = []
    for name in ("long", "wide"):
        path = f"synthetic/miaybe-demo/{name}.json"
        payload = read(root, path)
        result = execute_source(payload)
        if result["status"] != "answered" or result["verification"]["status"] != "matched":
            raise ValueError(f"Accepted public example failed: {name}")
        examples.append({"id": name, "input": payload, "result": result, "sha256": digest(root, path)})
    return {"coverage": coverage, "examples": examples,
            "mappings": read(root, MAPPING)["mappings"],
            "local": None if local_input is None else
            {"input": local_input, "result": execute_source(local_input)}}


def assessment_summary(coverage):
    """New versioned evidence-constrained assessment, not a replacement curve."""
    return {k: v for k, v in coverage.items() if k != "questions"}


def main():
    import argparse
    from pathlib import Path
    from generate_catalog_explorer import build_index
    from generate_benchmark_index import build_benchmark_index
    from shared_study_coverage import public_projection
    root = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    index = build_index()
    index["benchmark"] = build_benchmark_index(root, index["questions"])
    index["benchmark"]["shared_study_plan"] = public_projection(root)
    coverage = build_coverage(root, index, verified_portfolio(root))
    report = json.dumps(assessment_summary(coverage), sort_keys=True, indent=2, allow_nan=False) + "\n"
    if args.output:
        args.output.write_text(report, encoding="utf-8")
    if args.check and report != (root / "review/terroir/reuse-assessment.json").read_text(encoding="utf-8"):
        raise SystemExit("Scientific reuse assessment drift")
    print(json.dumps(coverage["summary"], indent=2))


if __name__ == "__main__":
    main()
