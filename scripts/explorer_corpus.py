"""Bounded public display adapter for the #212 example. No oracle files are inputs."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess

from catalog_yaml import safe_load
from evaluation_contract import analyst_inputs
from frozen_portfolio import frozen_records, git_text

# A publication decision covers these exact stub bytes only. A new manifest in
# the working tree cannot grant clearance to new data or runner configuration.
# #221 migrated the illustrative bindings to the zoned 0.3.0 template schema.
PILOT = "722cd85a43c190a1d5ab54ef81e25770edbcbac7"
DIRECTORY = Path("benchmarks/synthetic/interface-v0")
MAX_BYTES = 32 * 1024
MAX_ROWS = 25
ASSEMBLY_SUMMARY = Path("benchmarks/synthetic/assembly/explorer-summary.json")
# This allowlist covers aggregate smoke output. It grants no access to the
# local assembly manifest, which contains controlled paths and provenance.
ASSEMBLY_SUMMARY_SHA = "0fa4e25a45340b0158a1b998df0fd955ee814e8ab2778b385a8e18e48cfe6e62"


INTEGRATED_REVIEW_SHA = "13825ca91123decb8045a19abeac7e198f50ed24fef0b51c9c76d04b263f4702"


def integrated_assembly_review(path, pin):
    with path.open("rb") as stream:
        raw = stream.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES or sha256(raw).hexdigest() != INTEGRATED_REVIEW_SHA:
        raise ValueError("Unrecognized integrated assembly review projection")
    summary = json.loads(raw)
    if summary["catalog_pin"] != pin:
        raise ValueError("Integrated assembly review uses a different V1 catalog pin")
    return summary


V1_EXECUTION = Path("benchmarks/synthetic/execution/summary.json")
MAX_EXECUTION_SOURCE_BYTES = 64 * 1024


def v1_execution_review(root, corpus):
    """Read the committed aggregate only, never a runner report or an oracle."""
    path = root / V1_EXECUTION
    if not path.is_file():
        return None
    with path.open("rb") as stream:
        raw = stream.read(MAX_EXECUTION_SOURCE_BYTES + 1)
    if len(raw) > MAX_EXECUTION_SOURCE_BYTES:
        raise ValueError("V1 execution aggregate exceeds the source budget")
    document = json.loads(raw)
    receipt = json.loads((root / ASSEMBLY_SUMMARY.parent / "freeze-receipt.json").read_bytes())
    inputs = document["inputs"]
    records = document["records"]
    if (document["version"] != "1.0.0"
            or document["state"] != "advisory-review-pending"
            or inputs["freeze_sha256"] != receipt["manifest"]["sha256"]
            or inputs["catalog"] != corpus["pin"]
            or len(records) != receipt["coverage"]["generated_contexts"] * len(corpus["assembly"]["views"])):
        raise ValueError("Unrecognized V1 execution aggregate")
    columns = {"compared", "matched", "max_absolute_error", "mean_observed", "last_required_result_hour",
               "clone_passages", "founders", "mean_absolute_error_to_verification",
               "intervals_containing_model_fraction", "observed_readback_error", "model_step_halving_change",
               "interval_contains_model_reference", "unresolved", "discordant"}
    rows = []
    for record in records:
        metrics = {key: value for key, value in record["metrics"].items() if key in columns}
        if (not all(type(value) in {bool, float, int, type(None)} for value in metrics.values())
                or record["status"] not in {"matched", "diagnostic", "failed", "abstained", "inapplicable", "error"}):
            raise ValueError("Invalid V1 execution aggregate row")
        block = record["metrics"].get("all_blocks")
        if block:
            metrics.update(estimate=block["estimate"], lower_95=block["interval_95"][0],
                           upper_95=block["interval_95"][1], blocks=block["blocks"])
        row = {key: record[key] for key in ("sq", "sqi", "context", "evaluation", "view",
                                           "runs", "status", "limitation", "qualification", "view_effect")}
        control = record.get("negative_control")
        if control:
            row["negative_control"] = {key: control[key] for key in ("condition", "outcome", "qualification")}
        rows.append({**row, "metrics": metrics})
    projection = {"state": document["state"], "records": rows, "aggregate_sha256": sha256(raw).hexdigest(),
                  "qualification_commit": inputs["qualification"]["commit"]}
    if len(json.dumps(projection, allow_nan=False).encode()) > MAX_BYTES:
        raise ValueError("V1 execution projection exceeds the display budget")
    return projection

def assembly_summary(root, pin):
    path = root / ASSEMBLY_SUMMARY
    if not path.is_file() or path.stat().st_size > MAX_BYTES:
        return None
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != ASSEMBLY_SUMMARY_SHA:
        return None
    summary = json.loads(raw)
    return summary if summary["catalog_pin"] == pin else None


def scientific(record):
    # Review and operational readiness may evolve without changing the design.
    return {k: v for k, v in record.items() if k not in {
        "review_status", "review_note", "pattern_review_status", "design_status", "status", "instances", "evaluation",
    }}


def compare_portfolio(catalog, frozen):
    """Compare complete records by ID, not their order, label, or population size."""
    live_sq = {sq["id"]: sq for sq in catalog["questions"]}
    live_sqi = {child["id"]: child for sq in live_sq.values() for child in sq["instances"]}
    changed = {key for key, row in frozen["questions"].items()
               if scientific(live_sq.get(key, {})) != scientific(row)
               or any(catalog["patterns"].get(p) != frozen["patterns"][p] for p in row["pattern_ids"])}
    mismatches = {key for key, row in frozen["instances"].items()
                  if row["question_id"] in changed or scientific(live_sqi.get(key, {})) != scientific(row)}
    return {
        "added_sq": len(live_sq.keys() - frozen["questions"].keys()),
        "added_sqi": len(live_sqi.keys() - frozen["instances"].keys()),
        "changed_sq": len(changed), "changed_sqi": len(mismatches),
    }, mismatches, live_sqi


def study_preview(entities):
    """Resolve each public observation through its sample, run and study."""
    rows = []
    runs = entities["runs"]
    for observation in entities["observations"]:
        sample = observation["sample"]
        run = entities["samples"][sample]["parents"]["run"]
        parents = runs[run]["parents"]
        study, arm, assay = parents["study"], parents["arm"], observation["assay"]
        if (entities["arms"][arm]["parents"]["study"] != study or
                any(row["view"] != "analyst" for row in (
                    observation, entities["assays"][assay], entities["samples"][sample],
                    runs[run], entities["arms"][arm], entities["studies"][study]))):
            raise ValueError("Invalid or non-analyst study join")
        if len(rows) < MAX_ROWS:
            rows.append({
                "study": study, "cohort": parents.get("campaign"), "arm": arm, "run": run,
                "sample": sample, **{k: observation[k] for k in
                                      ("assay", "variable", "unit", "value", "sampled_at", "available_at")},
            })
    return {"rows": rows, "total": len(entities["observations"])}


def contexts(config, entities, frozen, live, mismatches):
    if config["schema_version"] != "0.3.0" or config["status"] != "provisional-stub":
        raise ValueError("Expected provisional 0.3.0 evaluation templates")
    templates = {(t["id"], t["version"]): t for t in config["templates"]}
    rows = []
    for binding in config["bindings"]:
        key, plan = binding["instance"], binding["evaluation"]
        instance = frozen["instances"][key]
        evaluation = frozen["evaluations"][plan]
        if instance["evaluation_id"] != plan or evaluation["instance_id"] != key:
            raise ValueError("Binding does not resolve to a reciprocal frozen evaluation")
        template = templates[binding["template"], binding["template_version"]]
        if binding["design_status"] != "protocol-only" or binding["dataset_ref"] is not None:
            raise ValueError("Stub adapter cannot attest to execution or dataset availability")
        # Only the assignment arms explicitly name a study. Never infer a
        # forecast cohort from a matching analyte or a shared SQI.
        visible = analyst_inputs(template)
        parameters = binding["parameters"]
        studies = {entities["arms"][parameters[name]]["parents"]["study"]
                   for name in ("test_arm", "comparator_arm") if name in visible and name in parameters}
        current = live.get(key, {}).get("evaluation") or {}
        link = ("mismatch" if key in mismatches or current.get("id") != plan or
                current.get("instance_id") != key else "current" if current == evaluation else "revised")
        rows.append({
            # Opaque public fragment. Raw binding IDs can reveal case labels.
            "id": sha256(binding["id"].encode()).hexdigest()[:16],
            "sq": instance["question_id"], "sqi": key, "evaluation": plan, "link": link,
            "studies": sorted(studies), "template": template["id"], "version": template["version"],
            "inputs": [p["name"] for p in template["inputs"] if p["required"] and p["name"] in visible],
            "reference": {"requires": template["requires_reference_properties"]},
            "mapping": "proposed", "available": False,
            "qualification": {"status": "pending"}, "execution": {"status": "planned"},
        })
    if len(rows) > MAX_ROWS or len({row["id"] for row in rows}) != len(rows):
        raise ValueError("Duplicate or oversized context preview")
    return rows


def coverage(rows):
    """Distinct pilot associations. Multiple contexts never inflate coverage."""
    return {kind: {key: len({row[key] for row in rows if predicate(row)}) for key in ("sq", "sqi")}
            for kind, predicate in (
                ("proposed", lambda row: row["mapping"] == "proposed"),
                ("available", lambda row: row["available"]),
                ("executed", lambda row: row["execution"]["status"] in {"verified-pass", "verified-fail"}),
                ("qualified", lambda row: row["qualification"]["status"] == "qualified"),
            )}


def build_corpus(root, catalog):
    empty = {"version": 1, "state": "unavailable"}
    try:
        manifest = safe_load(git_text(root, "show", f"{PILOT}:{DIRECTORY}/corpus-manifest.yaml"))
        pin = manifest["catalog_pin"]
        frozen = frozen_records(pin, root)
    except subprocess.CalledProcessError:
        # Shallow and exported checkouts still support the legacy explorer.
        return empty
    if safe_load((root / DIRECTORY / "corpus-manifest.yaml").read_bytes())["catalog_pin"] != pin:
        raise ValueError("Local V1 pin differs from the original interface manifest")
    comparison, mismatches, live = compare_portfolio(catalog, frozen)
    result = {"version": 1, "state": "ready", "pin": pin, "comparison": comparison,
              "source": PILOT, "schema": manifest["schema_version"]}
    sources = {}
    for name, filename in (("entities", "analyst/entities.yaml"), ("evaluation_templates", "evaluation-templates.yaml")):
        path = root / DIRECTORY / filename
        if not path.is_file():
            return empty
        source = path.read_bytes()
        if sha256(source).hexdigest() != manifest["contracts"][name]["sha256"]:
            return {**result, "state": "stale"}
        sources[name] = safe_load(source)
    entities = sources["entities"]["entities"]
    rows = contexts(sources["evaluation_templates"], entities, frozen, live, mismatches)
    result.update(preview=study_preview(entities), contexts=rows, coverage=coverage(rows),
                  assembly=assembly_summary(root, pin))
    if len(json.dumps(result, allow_nan=False).encode()) > MAX_BYTES:
        raise ValueError("Public study projection exceeds 32 KiB")
    return result
