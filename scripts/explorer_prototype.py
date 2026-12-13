"""Read-only, revision-bound review view of the four #204 smoke checks."""
import csv
from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path
import subprocess

from benchmark_evidence import checksum
from catalog_yaml import safe_load
from evaluation_contract import public_projection
from explorer_corpus import MAX_BYTES, compare_portfolio
from frozen_portfolio import frozen_records

BASE = Path("benchmarks/synthetic/prototype")
TEMPLATES = "benchmarks/evaluation/templates.yaml"
REFERENCES = "benchmarks/evaluation/references.yaml"
RESULTS = "benchmarks/template_pilot_results.json"
# Reviewed together. A new manifest or an individually valid report from
# another revision cannot authorize a new combination of files.
REVISIONS = {
    # Same reviewed inputs with only the wide_tables partition docstring corrected (#232).
    "c31c030abd5cba190e9d370e5940daa3a8833c89addb4e7b47b63e9e2c18163e": "original",
    "da31c15333b0fa70a2e9439cbeaf1f0e8dae9c1eff93a0bf42d623ec50519033": "corrected",
    "6ad4fd6426d00f6ce174ca5a6d36f9fe8b0389835b9d14753c2f303e2a751585": "original",
    "c88fabe4effb14fd4c5ccdc6daf4eafddbf69cac320e96d5d4a409adfb9edb33": "corrected",
    # Added by the #203 blocker-resolution PR, which changes templates.yaml,
    # references.yaml, evaluation_templates.py and the pilot results: the
    # replacement censored-origin control and the rebuilt SQI-0152 rubric. It
    # carries the corrected references, so it is publishable on the same terms,
    # hence the same label. This allowlist belongs to #227; the entry is recorded
    # so the view is not left stale and is flagged on #227 for the owner to
    # confirm or replace, not a claim that #227 has reviewed this combination.
    # The #228/#226 follow-up, merged with #239, #233 and #240: the corrective cohort is
    # removed before projection, the RCA pair binds one source case, the censored
    # control's claim rests on a two-world witness rather than attack resistance, and
    # share_of_estimand is withheld from the public uncertainty. Superseded branch-only
    # digests are not left allowlisted. Reported to #226/#228/#232 with the lock and
    # report hashes. #227 owns this allowlist and the Explorer-side disclosure work.
    "6459686b2e3fccf34cd1501a9761eb4151494490cc485ca2983e5d65ca63b296": "corrected",
}
# Exact #238 path-only successor of the #241 input set. Keep the reviewed
# revision in the projection so existing evidence links retain their identity.
MIGRATED_REVISION = "9062cbafd6ef37ec306311ce4c50035884164d0703cefa7657d11a3a80a08d5f"
REVIEWED_REVISION = "6459686b2e3fccf34cd1501a9761eb4151494490cc485ca2983e5d65ca63b296"
FILES = (BASE / "manifest.yaml", BASE / "protocol.yaml", TEMPLATES, REFERENCES, RESULTS,
         "scripts/evaluation_contract.py", "scripts/evaluation_templates.py",
         "scripts/evaluation_fixtures.py", "scripts/run_template_pilot.py",
         "scripts/generate_prototype.py", "scripts/check_corpus_mechanisms.py",
         "benchmarks/synthetic/mechanism-design/parameters.yaml")
COHORTS = {"feed-runs.csv": "FEED", "feed-obs-runs.csv": "FEED_OBS", "media-runs.csv": "MEDIA"}


def revision(root):
    return sha256("".join(checksum(root / path) for path in FILES).encode()).hexdigest()


def observations(path):
    """Replot measurements without any run IDs, labels, splits or embedded SVG."""
    titers, profiles = defaultdict(list), defaultdict(list)
    timing = set()
    with path.open(newline="", encoding="utf-8") as stream:
        for row in csv.DictReader(stream):
            study, assay = row["study"], row["assay"]
            if study == "FEED" and assay in ("vcd_counter", "lactate_probe"):
                profiles[assay, row["arm"], row["run"]].append(
                    [float(row["sampled_at"]), float(row["value"])])
            if study in ("FEED", "MEDIA") and assay == "titer_hplc":
                titers[row["arm"] or row["preparation_block"]].append(float(row["value"]))
                timing.add((float(row["sampled_at"]), float(row["available_at"])))
    harvest, = timing
    return {"titers": dict(titers), "timing": list(harvest),
            "profiles": [[assay, arm, sorted(points)] for (assay, arm, _), points in profiles.items()]}


def related_qualification(qualifications, reference, binding, digest):
    """A property citation does not transfer a decision across datasets."""
    citation = reference.get("qualification_ref")
    if not citation or not qualifications:
        return None
    candidates = [q for q in qualifications["by_instance"].get(binding["instance"], [])
                  if q["id"] == citation and q["evaluation"]["id"] == binding["evaluation"]
                  and q["evidence_status"] == "current"]
    if len(candidates) != 1:
        return None
    record, = candidates
    return {"id": citation, "revision": record["revision"], "dataset": record["dataset"]["id"],
            "same_data": record["dataset"]["sha256"] == digest}


def build_prototype(root, catalog):
    stale = {"version": 1, "state": "stale"}
    try:
        digest = revision(root)
        if digest == MIGRATED_REVISION:
            digest = REVIEWED_REVISION
        if digest not in REVISIONS:
            return stale
        manifest = safe_load((root / BASE / "manifest.yaml").read_bytes())
        pin = manifest["catalog_pin"]
        frozen = frozen_records(pin, root)
        files = {item["path"]: item["sha256"] for view in manifest["views"].values() for item in view}
        registry = safe_load((root / "benchmarks/datasets.yaml").read_bytes())
        if any(d["distribution"] != "public" and d.get("path") in files for d in registry["datasets"]):
            return stale
        if any(checksum(root / path) != expected for path, expected in files.items()):
            return stale
    except (FileNotFoundError, subprocess.CalledProcessError):
        return {"version": 1, "state": "missing"}

    _, mismatches, live = compare_portfolio(catalog, frozen)
    templates = safe_load((root / TEMPLATES).read_bytes())
    references = safe_load((root / REFERENCES).read_bytes())
    projected = public_projection(templates, references)
    public = {r["id"]: r for r in projected["references"]}
    sources = {r["id"]: r for r in references["references"]}
    results = {r["binding"]: r for r in json.loads((root / RESULTS).read_bytes())}
    rows = []
    for binding in templates["bindings"]:
        path = Path(binding["dataset_ref"])
        if path.parent != BASE / "analyst":
            continue
        key, plan = binding["instance"], binding["evaluation"]
        ref = binding["reference"]
        result = results[binding["id"]]
        if (key in mismatches or live[key]["evaluation"] != frozen["evaluations"][plan]
                or frozen["instances"][key]["evaluation_id"] != plan
                or key not in public[ref]["instances"]
                or (result["instance"], result["evaluation"], result["context"], result["reference"],
                    result["template"]) != (key, plan, binding["context"], ref,
                                             binding["template"] + "@" + binding["template_version"])):
            return stale
        cohort = COHORTS[path.name]
        dataset = files[str(path)]
        row = {
            "id": sha256(binding["id"].encode()).hexdigest()[:16],
            "sq": live[key]["question_id"], "sqi": key, "evaluation": plan,
            "cohort": cohort, "dataset": dataset, "template": result["template"],
            "status": "matched" if result["passed"] else "failed",
            "abstained": result["outcome_source"] == "method_abstained",
            "scope": "unsupported" if cohort == "MEDIA" else "limited",
            "related": related_qualification(catalog["benchmark"].get("qualification"),
                                             sources[ref], binding, dataset),
        }
        if cohort == "MEDIA":
            row["route"] = binding["context"] == "full-evidence"
        if cohort == "FEED":
            row.update(estimate=result["estimate"], interval=result["interval"])
        # The earlier independence claim is disputed. Do not publish it or
        # backport an assessment from a different reference revision.
        if REVISIONS[digest] == "corrected":
            reference = public[ref]
            # A percentage alongside the magnitude would reveal the hidden effect.
            uncertainty = reference.get("numerical_uncertainty")
            row["reference"] = {
                "kind": reference["kind"], "split": reference["split_policy"]["kind"],
                "properties": {k: {"status": p["status"], "basis": p["basis"]}
                               for k, p in reference["properties"].items()},
                "numerical": ({key: uncertainty[key] for key in ("magnitude", "units")}
                              if uncertainty else None),
            }
        rows.append(row)
    view = {"version": 1, "state": "ready", "pin": pin, "revision": digest,
            "counts": manifest["counts"], "contexts": rows,
            "plots": observations(root / BASE / "analyst/measurements.csv")}
    # Two contexts, not four, since the #203 blocker-resolution PR moved the
    # SQI-0152 root-cause walkthrough off the prototype's MEDIA rows: SQI-0152
    # requires temporal evidence and a randomized corrective trial, which those
    # rows do not carry. The MEDIA branches above are left in place so #227 can
    # rebind a prototype RCA context if it disagrees with that move.
    if not rows or len(rows) > 4 or len(json.dumps(view, allow_nan=False).encode()) > MAX_BYTES:
        raise ValueError("Unexpected prototype projection size")
    return view
