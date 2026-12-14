"""Materialize linked product, RCA and transfer fixtures for #209."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

import yaml

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
# Existing validators and runner utilities use flat script imports.
sys.path.insert(0, str(Path(__file__).resolve().parent))

from scripts.quality_study_inputs import (
    CoreInputs, FixtureInputs, LinkedInputs, RunPlan, project, random_stream, stable_key, validate_inputs,
)
from scripts.validate_multimodal_entities import validate_entities

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "benchmarks/synthetic/quality-rca-transfer"
DICTIONARY = ROOT / "benchmarks/synthetic/entity-design/dictionary.yaml"
PIN = ROOT / "benchmarks/synthetic/entity-design/design-manifest.yaml"
COVERAGE = ROOT / "benchmarks/synthetic/coverage/sqi-study-coverage.csv"
FEATURES = {
    "glucose_probe": ("process", "mmol/L"),
    "glucose_orthogonal": ("process", "mmol/L"),
    "vcd": ("process", "10^6 cells/mL"),
    "viability": ("process", "fraction"),
    "stress_protein": ("protein", "relative"),
    "aggregate_sec": ("product", "fraction"),
    "glycan_main": ("product", "fraction"),
    "titer": ("product", "g/L"),
}


def load_yaml(path):
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def validate_config(config):
    c = config["clock_hours"]
    clocks = [c[k] for k in ("baseline", "planned_feed", "early_read", "late_feed",
                             "late_read", "harvest", "late_handling", "investigation")]
    q = config["quality"]
    t = config["transfer"]
    p = config["process"]
    if (any(type(h) is not int or h <= 0 for h in clocks)
            or any(a >= b for a, b in zip(clocks, clocks[1:]))
            or c["forecast"] != c["late_feed"]
            or not type(config["seed"]) is int or config["seed"] < 0
            or not type(config["replicates_per_cell"]) is int or config["replicates_per_cell"] < 4
            or len(config["scales_l"]) != 2 or not 0 < config["scales_l"][0] < config["scales_l"][1]
            or not 0 < t["abort_fraction"] < 0.5
            or not 0 <= t["target_site_shift"] < 0.5 or not 0 <= t["pilot_shift"] < 0.5
            or not 0 < p["bolus_fraction"] < 0.5
            or not 0 < p["initial_glucose_mmol_l"] < p["bolus_glucose_mmol_l"]
            or not 0 < q["max_read_error"] < q["departure_limit"] < q["handling_increment"] < 0.1
            or not q["max_read_error"] < q["aggregate_fraction"] < 0.1
            or not 0.3 < q["glycan_fraction"] < 0.9):
        raise ValueError("Invalid quality study configuration")


def designs(config):
    """Study ordinals are assigned before treatment and concealed reference draws."""
    seed = config["seed"]
    n = config["replicates_per_cell"]
    bench, pilot = config["scales_l"]
    for panel, count in (("investigation", 2), ("correction", 2), ("transfer", 6)):
        for batch in range(count):
            campaign = stable_key("campaign", panel, batch)
            site = ("source" if batch < 4 else "target") if panel == "transfer" else "development"
            founder = stable_key("founder", campaign)
            if panel == "investigation":
                cells = [(bench, feed, artifact) for feed in (False, True)
                         for artifact in (False, True)]
            elif panel == "correction":
                cells = [(bench, feed, False) for feed in (False, True)]
            else:
                cells = [(s, feed, False) for s in (bench, pilot) for feed in (False, True)]
            assignments = [cell for cell in cells for _ in range(n)]
            random_stream(seed, campaign, "randomize").shuffle(assignments)
            for ordinal, (scale, late, artifact) in enumerate(assignments):
                key = stable_key("run", campaign, ordinal)
                u = random_stream(seed, key, "competing-event").random()
                abort = panel == "transfer" and u < config["transfer"]["abort_fraction"]
                yield panel, campaign, site, founder, key, scale, late, artifact, abort


def observe(t, sample, method, feature, value, hour, batch, preparation, *, limit=None):
    key = stable_key("read", sample, method, preparation)
    aliquot = stable_key("aliquot", sample, preparation, method)
    t["aliquots"][aliquot] = dict(sample=sample, preparation=preparation)
    t["assays"][key] = dict(aliquot=aliquot, modality=FEATURES[feature][0], method=method,
                            batch=batch, available_at=hour)
    state = "below_limit" if limit is not None else "not_measured" if value is None else "observed"
    t["measurements"][key] = dict(assay=key, feature=feature, value=value, state=state, limit=limit)
    return key


def event(t, run, kind, at, release, phase="executed", volume=None):
    key = stable_key("event", run, kind, phase)
    t["events"][key] = dict(run=run, kind=kind, phase=phase, at=at,
                            available_at=release, volume_l=volume)
    return key


def add_lineage(t, lineage):
    t["hosts"][lineage.host] = dict(background=f"synthetic-{lineage.host}")
    t["constructs"][lineage.construct] = dict(product="surrogate-product", revision=lineage.construct)
    parent = None
    chain = ((lineage.founder, 0), *lineage.earlier_passages, (lineage.lineage, lineage.passage))
    for node, passage in chain:
        t["lineages"][node] = dict(host=lineage.host, parent=parent, passage=passage, bank=lineage.founder)
        parent = node
    t["clones"][lineage.clone] = dict(host=lineage.host, construct=lineage.construct, lineage=chain[1][0])


def add_run(doc, reference, assignment, config, inputs):
    t = doc["tables"]
    panel, campaign, site, founder, run, scale, late, artifact, abort = assignment
    seed, c = config["seed"], config["clock_hours"]
    lineage = inputs.lineage(founder, seed)
    add_lineage(t, lineage)
    feed = c["late_feed"] if late else c["planned_feed"]
    end = c["late_read"] if abort else c["harvest"]
    plan = RunPlan(run, site, scale, campaign, lineage.lineage, feed, end)
    history = inputs.process(plan, lineage, config)
    molecular = inputs.molecular(plan, history, lineage, config)
    validate_inputs(plan, lineage, history, molecular, c)
    study = "SCALE" if panel == "transfer" else "RCA"
    t["studies"][study] = dict(protocol="quality-study-fixture", time_origin="inoculation", experimental_unit="run")
    t["cohorts"][panel] = dict(study=study, label=panel)
    policy = ("usual" if late else "corrective") if panel == "correction" else "standard"
    arm = f"{panel}-{policy}"
    t["arms"][arm] = dict(cohort=panel, assignment=policy)
    t["runs"][run] = dict(arm=arm, site=site, campaign=campaign, block=campaign, unit=run,
                          clone=lineage.clone, lineage=lineage.lineage, scale_l=scale)
    event(t, run, "feed", c["planned_feed"], 0, "planned", scale * config["process"]["bolus_fraction"])
    event(t, run, "feed", feed, feed + 1, volume=scale * config["process"]["bolus_fraction"])
    # This unrelated candidate is recorded after the process excursion.
    if panel == "investigation":
        event(t, run, "handling-log", c["late_handling"], c["late_handling"] + 1)
    if abort:
        event(t, run, "abort", end, end + 1)
    else:
        harvest = event(t, run, "harvest", end, end + 1, volume=history.recovered_l)
    for read in history.reads:
        sample = stable_key("sample", run, read.hour)
        at_harvest = not abort and read.hour == end
        if at_harvest:
            anchor = harvest
        else:
            anchor = stable_key("sampling-event", run, int(read.hour))
            t["events"][anchor] = dict(run=run, kind="sample", phase="executed", at=read.hour,
                                        available_at=read.hour, volume_l=None)
        t["samples"][sample] = dict(run=run, event=anchor, compartment="broth", sampled_at=read.hour)
        error = random_stream(seed, sample, "probe").uniform(-0.04, 0.04)
        independent = random_stream(seed, sample, "bench").uniform(-0.04, 0.04)
        bias = -2.0 if artifact and read.hour == c["early_read"] else 0
        observe(t, sample, "probe", "glucose_probe", max(0, read.glucose_mmol_l + bias + error),
                read.hour, campaign, "in-vessel")
        observe(t, sample, "bench-assay", "glucose_orthogonal",
                max(0, read.glucose_mmol_l + independent), read.hour + 3, campaign, "prompt")
        cell_error = random_stream(seed, sample, "cell-counter").uniform(-0.018, 0.018)
        observe(t, sample, "cell-counter", "vcd", read.viable_billion_l * (1 + cell_error),
                read.hour + 1, campaign, "prompt")
        observe(t, sample, "cell-count-stain", "viability",
                min(1, max(0, read.viability + cell_error / 3)),
                read.hour + 1, campaign, "prompt")
        if read.hour == molecular.sampled_at:
            observe(t, sample, molecular.method, "stress_protein", molecular.relative_abundance,
                    molecular.available_at, campaign, "cell-pellet", limit=molecular.limit)
    reference[run] = dict(followup_at=end, status="competing_abort" if abort else "scheduled_harvest")
    if not abort:
        add_product(t, reference[run], run, campaign, sample, history, config)


def add_product(t, truth, run, campaign, sample, history, config):
    seed, c, q = config["seed"], config["clock_hours"], config["quality"]
    t["harvests"][run] = dict(sample=sample, fraction="whole-broth", recovered_l=history.recovered_l)
    stress = history.reads[1].stress
    # The upstream perturbation acts through measured glucose availability at h36.
    aggregate = q["aggregate_fraction"] + 0.075 * max(0, stress - 0.12)
    glycan = q["glycan_fraction"] - 0.19 * stress
    titer = history.product_g / history.recovered_l

    def assay(feature, method, prep, hour, value, error):
        reported = value + random_stream(seed, run, method + "/" + prep).uniform(-error, error)
        key = observe(t, sample, method, feature, reported, hour, campaign, prep)
        t["outcomes"][key] = dict(harvest=run, measurement=key)

    error = q["max_read_error"]
    assay("glycan_main", "glycan-panel", "prompt", c["harvest"] + 8, glycan, error)
    assay("titer", "titer-optical", "prompt", c["harvest"] + 4, titer, min(error, titer / 4))
    for prep, delta, at in (("prompt", 0, c["harvest"]), ("delayed", q["handling_increment"], c["late_handling"]),
                            ("protected", 0, c["late_handling"])):
        assay("aggregate_sec", "sec", prep, at + 2, aggregate + delta, error)
        truth["aggregate_" + prep] = aggregate + delta + random_stream(
            seed, run, "orthogonal-aggregate/" + prep).uniform(-error, error)
    truth["titer_reference"] = titer * (1 + random_stream(seed, run, "titer-reference").uniform(-0.01, 0.01))
    truth["titer_available_at"] = c["harvest"] + 16


def build(config, inputs):
    validate_config(config)
    doc = {k: v for k, v in load_yaml(PIN).items() if k in ("schema_version", "status", "catalog_pin")}
    doc.update(corpus_id="quality-rca-transfer", configuration="quality-study-fixture")
    t = doc["tables"] = {name: {} for name in load_yaml(DICTIONARY)["tables"]}
    t["features"].update({f: dict(modality=m, unit=u, datatype="number", representation="direct")
                          for f, (m, u) in FEATURES.items()})
    reference = {}
    founder_by_run = {}
    for assignment in designs(config):
        add_run(doc, reference, assignment, config, inputs)
        run = assignment[4]
        founder_by_run[run] = t["lineages"][t["runs"][run]["lineage"]]["bank"]
    errors = validate_entities(doc, load_yaml(DICTIONARY))
    if errors:
        raise ValueError("\n".join(errors))
    partition = {name: [] for name in ("train", "test")}
    for key, row in t["runs"].items():
        if row["site"] in ("source", "target"):
            partition["test" if row["site"] == "target" else "train"].append(key)
    for getter in (lambda k: founder_by_run[k], *(lambda k, fld=f: t["runs"][k][fld]
                                                  for f in ("unit", "clone", "campaign", "site"))):
        if {getter(k) for k in partition["train"]} & {getter(k) for k in partition["test"]}:
            raise ValueError("Transfer groups overlap")
    return doc, reference, partition


def write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, sort_keys=True, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def coverage():
    bindings = {
        "SQI-0143": ("partial", "Eligible recorded feed and handling events. Failure window needs a #210 binding."),
        "SQI-0152": ("partial", "Reviewed #203 control replay and linked correction cohorts. Expanded rubric binding pending."),
        "SQI-0243": ("implemented-fixture", "Prompt, delayed and protected sibling aliquots with separate blinded readout."),
        "SQI-0054": ("partial", "Independent bench/pilot cultures on a shared clock. Integrated VCD difference binding pending."),
        "SQI-0130": ("partial", "Group-disjoint site and scale transfer fixture. Dedicated clone/recipe pairs pending."),
        "SQI-0188": ("partial", "Site shift with harmonized assays. Same-clone site comparison pending."),
        "SQI-0201": ("partial", "Matched delayed/protected handling and baseline. Exact storage design pending."),
    }
    with COVERAGE.open(newline="", encoding="utf-8") as stream:
        source = csv.DictReader(stream)
        return [dict(sqi_id=r["sqi_id"], eval_id=r["eval_id"], study=r["study"], panel=r["panel"],
                     design_status=r["mapping_status"], fixture_status=bindings[r["sqi_id"]][0],
                     scope=bindings[r["sqi_id"]][1]) for r in source if r["sqi_id"] in bindings]


def generate(output, config_file, backend):
    from scripts.quality_study_evidence import reference_manifest, report

    config = load_yaml(config_file)
    if backend == "linked":
        inputs = LinkedInputs(config)
    else:
        inputs = CoreInputs() if backend == "core" else FixtureInputs()
    doc, references, split = build(config, inputs)
    t = doc["tables"]
    clock = config["clock_hours"]
    write_json(output / "analyst" / "entities.json", doc)
    train = project(t, split["train"], clock["forecast"])
    historical = project(t, split["train"], clock["investigation"])
    train["outcomes"] = {
        "scheduled_titer": {r["run"]: r["value"] for r in historical["measurements"]
                            if r["feature"] == "titer"},
        "competing_abort": [r["run"] for r in historical["events"] if r["kind"] == "abort"],
    }
    write_json(output / "runner" / "transfer-train.json", train)
    write_json(output / "runner" / "transfer-test.json", project(t, split["test"], clock["forecast"]))
    write_json(output / "oracle" / "references.json", references)
    write_json(output / "oracle" / "split.json", split)
    write_json(output / "oracle" / "reference-manifest.json", reference_manifest(doc, config))
    write_json(output / "coverage.json", coverage())
    summary = report(output, doc, references, split, config)
    write_json(output / "summary.json", summary)
    files = ("analyst/entities.json", "runner/transfer-train.json", "runner/transfer-test.json",
             "oracle/references.json", "oracle/split.json", "oracle/reference-manifest.json", "coverage.json", "summary.json",
             "plots/deviation.svg", "plots/handling.svg", "plots/transfer.svg")
    write_json(output / "manifest.json", {
        "version": config["version"], "design_commit": config["design_commit"], "backend": backend,
        "config": config, "counts": {name: len(rows) for name, rows in t.items()},
        "coverage_counts": dict(Counter(row["fixture_status"] for row in coverage())),
        "input_sha256": {name: hashlib.sha256((ROOT / name).read_bytes()).hexdigest() for name in (
            "scripts/generate_quality_studies.py", "scripts/quality_study_inputs.py",
            "scripts/quality_study_evidence.py", DICTIONARY.relative_to(ROOT).as_posix(),
            COVERAGE.relative_to(ROOT).as_posix(),
            "benchmarks/evaluation/fixtures/rca-investigation/investigation.csv",
            "benchmarks/evaluation/fixtures/censored-forecast/runs.csv",
            *(["scripts/core_culture.py", "scripts/check_corpus_mechanisms.py",
               "benchmarks/synthetic/mechanism-design/parameters.yaml"] if backend != "fixture" else []),
            *(["scripts/linked_omics.py", "scripts/lineage_genetics.py"] if backend == "linked" else []),
        )},
        "artifact_sha256": {name: hashlib.sha256((output / name).read_bytes()).hexdigest() for name in files},
        "scope": "tranche fixture, pending integrated qualification",
    })


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=SOURCE / "config.yaml")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--backend", choices=("fixture", "core", "linked"), default="fixture")
    args = parser.parse_args()
    generate(args.output, args.config, args.backend)
