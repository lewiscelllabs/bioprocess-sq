"""Generate local, linked #207 analyst data, controlled references, and review plots."""
from __future__ import annotations

import argparse
from collections import Counter
from dataclasses import fields
import platform
from hashlib import sha256
import json
import math
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

import generate_core_culture as core
from catalog_yaml import safe_load
from lineage_genetics import GENOTYPE_FEATURES, core_callback, passage_states, plan_founder, rng_for
from lineage_reference import analytical_reference
from validate_multimodal_entities import validate_entities


ROOT = Path(__file__).resolve().parents[1]
DESIGN_COMMIT = "e240132fb1ff9dd7eaad03a8b2c8ac8fad6bbd40"
DATA = ROOT / "benchmarks/synthetic"
CONFIG = DATA / "lineage/config.yaml"
DICTIONARY = DATA / "entity-design/dictionary.yaml"
PORTFOLIO = DATA / "entity-design/design-manifest.yaml"
PARTITIONS = ("train", "validation", "test")


def load_config(path=CONFIG):
    return parse_config(path.read_bytes())


def parse_config(content):
    config = safe_load(content)
    passages = config["passages"]
    retention = config["retention_per_passage"]
    if config["schema_version"] != "0.1.0":
        raise ValueError("Unsupported lineage configuration")
    if (len(passages) < 2 or passages[0] < 1 or any(type(p) is not int for p in passages)
            or passages != sorted(set(passages))):
        raise ValueError("Passages must be strictly increasing positive integers")
    if len(retention) != 2 or not 0 < retention[0] <= retention[1] <= 1:
        raise ValueError("Retention bounds must be ordered and in (0, 1]")
    for key in ("seed", "preview_seed", "genotype_sample_cells", "reference_sample_cells"):
        if type(config[key]) is not int or config[key] < 1:
            raise ValueError(f"{key} must be a positive integer")
    if config["preview_seed"] == config["seed"]:
        raise ValueError("Preview and benchmark seeds must be distinct")
    for key in ("copy_half_saturation", "qp_ceiling_pg_cell_h", "assay_log_sd"):
        if not math.isfinite(config[key]) or config[key] <= 0:
            raise ValueError(f"{key} must be finite and positive")
    if not 0 < config["qp_loss_fraction"] < 1:
        raise ValueError("qP loss threshold must be in (0, 1)")
    for profile in config["profiles"].values():
        if any(type(profile[k]) is not int or profile[k] < 2 for k in ("founders", "runs_per_passage")):
            raise ValueError("Profile counts must be integers with at least two nested runs")
        if profile["founders"] < 6:
            raise ValueError("Profiles need at least two founders per partition")
    return config


def add_read(tables, run, modality, hour, release, batch, values):
    key = f"{run}-{modality}"
    tables["events"][key] = dict(run=run, kind="sample", phase="executed",
                                  at=hour, available_at=hour, volume_l=None)
    tables["samples"][key] = dict(run=run, event=key, compartment="culture", sampled_at=hour)
    tables["aliquots"][key] = dict(sample=key, preparation=f"prep-{modality}")
    tables["assays"][key] = dict(aliquot=key, modality=modality, method=f"assay-{modality}",
                                  batch=f"batch-{modality}-{batch}", available_at=release)
    for index, (feature, value) in enumerate(values.items()):
        tables["measurements"][f"{key}-{index}"] = dict(
            assay=key, feature=feature, value=value, state="observed", limit=None,
        )


def culture_inputs():
    """Use #205's early bolus and kinetic variation, stopping at the design's 72 h endpoint."""
    protocol = core.read_yaml(core.CONFIG)
    parameters = core.design.parameters()
    volume = parameters["initial_volume"]
    initial = core.Inventory(volume, *(volume * parameters[name] for name in (
        "initial_vcd", "initial_dead_density", "initial_glucose", "initial_lactate",
    )))
    kinetics = core.Kinetics(**{field.name: parameters[field.name] for field in fields(core.Kinetics)})
    protocol.update(harvest_hour=parameters["final_hour"], sample_hours=[])
    return protocol, parameters, initial, kinetics


def simulate_vessel(inputs, state, run, seed):
    protocol, parameters, initial, kinetics = inputs
    return core.simulate(
        initial, kinetics, core.make_events(protocol, parameters, run, "early"),
        harvest_hour=protocol["harvest_hour"], run_id=run, seed=seed,
        step_hours=parameters["step_hours"], log_sd=protocol["log_run_sd"],
        coupling=core_callback(state),
    )


def add_run(tables, state, replicate, stage, seed, config, inputs):
    run = f"v-{state.lineage_id}-{replicate}"
    trajectory = simulate_vessel(inputs, state, run, seed)
    feed = trajectory.events[0].event
    tables["events"][feed.event_id] = dict(
        run=run, kind="feed", phase="executed", at=feed.hour, available_at=feed.hour, volume_l=feed.volume_l,
    )
    campaign = f"campaign-{stage}-{replicate}"
    tables["runs"][run] = {
        "arm": f"arm-{stage}", "clone": state.clone_id, "lineage": state.lineage_id,
        "site": "site-synthetic", "campaign": campaign, "block": state.founder_id,
        "unit": state.clone_id, "scale_l": inputs[2].volume_l,
    }
    noise = config["assay_log_sd"]

    def measured(feature, value):
        return value * rng_for(seed, run, feature).lognormvariate(-noise**2 / 2, noise)

    cells = config["genotype_sample_cells"]
    genotypes = [c.genotype.feature_id for c in state.components]
    counts = Counter(rng_for(seed, run, "genotype-assay").choices(
        genotypes, weights=[c.fraction for c in state.components], k=cells,
    ))
    add_read(tables, run, "genotype", 0, 6, replicate,
             {**{g: counts[g] for g in GENOTYPE_FEATURES}, "genotype-cells": cells})
    add_read(tables, run, "dosage", 0, 4, replicate,
             {"bulk-copy-number": measured("bulk-copy-number", state.mean_copies)})
    add_read(tables, run, "expression", 24, 36, replicate,
             {"expression-capacity": measured("expression-capacity", state.expression_capacity)})
    terminal = trajectory.points[-1]
    add_read(tables, run, "productivity", terminal.hour, terminal.hour + 24, replicate,
             {"specific-productivity": measured("specific-productivity", terminal.qp_pg_cell_h)})
    inventory = terminal.inventory
    add_read(tables, run, "process", terminal.hour, terminal.hour, replicate, {
        "vcd": measured("vcd", 1e9 * inventory.viable_billion / inventory.volume_l),
        "viability": inventory.viable_billion / (inventory.viable_billion + inventory.dead_billion),
    })
    return run


def build(config, profile, *, seed=None, include_reference=True):
    """Return typed analyst tables, generation state, two distinct splits and scoring reference."""
    inputs = culture_inputs()
    settings = config["profiles"][profile]
    seed = config["seed"] if seed is None else seed
    passages = config["passages"]
    dictionary = safe_load(DICTIONARY.read_bytes())
    pin = safe_load(PORTFOLIO.read_bytes())["catalog_pin"]
    tables = {name: {} for name in dictionary["tables"]}
    tables["studies"]["LINEAGE"] = dict(
        protocol="serial-bank-expansion", time_origin="inoculation", experimental_unit="clone",
    )
    for stage in ("screen", "followup"):
        tables["cohorts"][stage] = dict(study="LINEAGE", label=stage)
        tables["arms"][f"arm-{stage}"] = dict(cohort=stage, assignment="standard-expansion")
    for feature, modality, unit, datatype in (
        ("vcd", "process", "cell/L", "number"),
        ("viability", "process", "fraction", "number"),
        ("genotype-cells", "genotype", "cell", "integer"),
        ("bulk-copy-number", "dosage", "copy/cell", "number"),
        ("expression-capacity", "expression", "relative", "number"),
        ("specific-productivity", "productivity", "pg/cell/h", "number"),
    ):
        tables["features"][feature] = dict(modality=modality, unit=unit, datatype=datatype,
                                          representation="scalar")
    for feature in GENOTYPE_FEATURES:
        tables["features"][feature] = dict(
            modality="genotype", unit="cell", datatype="integer", representation="abstract-state-count",
        )
    states, references, partitions = {}, {}, {}
    for index in range(settings["founders"]):
        plans = plan_founder(seed, index, config["retention_per_passage"])
        founder = plans[0].founder_id
        host, construct = plans[0].host_id, plans[0].construct_id
        tables["hosts"][host] = dict(background=f"synthetic-{host}")
        tables["constructs"][construct] = dict(product="surrogate-product", revision=construct)
        tables["lineages"][founder] = dict(host=host, parent=None, passage=0, bank=founder)
        founder_partition = PARTITIONS[(index // 2 + index % 2) % len(PARTITIONS)]
        for slot, plan in enumerate(plans):
            clone = plan.clone_id
            chain = passage_states(plan, passages, config["copy_half_saturation"])
            tables["clones"][clone] = dict(host=host, construct=construct, lineage=chain[0].lineage_id)
            if include_reference:
                references[clone] = analytical_reference(plan, passages, config, seed)
            for state in chain:
                states[state.lineage_id] = state
                tables["lineages"][state.lineage_id] = dict(
                    host=host, parent=state.parent_id, passage=state.passage, bank=founder,
                )
                stage = "screen" if state.passage == passages[0] else "followup"
                for replicate in range(1, settings["runs_per_passage"] + 1):
                    run = add_run(tables, state, replicate, stage, seed, config, inputs)
                    partitions[run] = dict(
                        founder=founder, clone=clone, lineage=state.lineage_id, passage=state.passage,
                        founder_split=founder_partition,
                        clone_split=PARTITIONS[(slot + index) % len(PARTITIONS)],
                    )
    analyst = dict(schema_version=dictionary["schema_version"], status="provisional-design",
                   catalog_pin=pin, corpus_id="lineage-study", configuration=profile, tables=tables)
    return analyst, states, partitions, references


def screen_measurements(analyst, clone_ids, origin_hour):
    """Project early released assay data for eligible clones; exclude all follow-up vessels."""
    tables = analyst["tables"]
    allowed = {"genotype", "dosage", "expression", "productivity"}
    assay_ids = set()
    for assay_id, assay in tables["assays"].items():
        sample = tables["samples"][tables["aliquots"][assay["aliquot"]]["sample"]]
        run = tables["runs"][sample["run"]]
        if (assay["modality"] in allowed and run["arm"] == "arm-screen" and run["clone"] in clone_ids
                and max(sample["sampled_at"], assay["available_at"]) <= origin_hour):
            assay_ids.add(assay_id)
    features = {*GENOTYPE_FEATURES, "genotype-cells", "bulk-copy-number",
                "expression-capacity", "specific-productivity"}
    return {
        key: {field: row[field] for field in ("assay", "feature", "value", "state", "limit")}
        for key, row in tables["measurements"].items()
        if row["assay"] in assay_ids and row["feature"] in features
    }


def artifact_payloads(config, profile):
    analyst, _, partitions, references = build(config, profile)
    errors = validate_entities(analyst, safe_load(DICTIONARY.read_bytes()))
    if errors:
        raise ValueError("\n".join(errors))
    return {
        "analyst/entities.json": analyst,
        "controlled/partitions.json": partitions,
        "controlled/lineage-reference.json": references,
    }


def digest(data):
    return sha256(data).hexdigest()


def dump(value):
    return (json.dumps(value, indent=2, allow_nan=False) + "\n").encode()


def write_dataset(config_path, profile, output):
    if output.exists():
        raise FileExistsError(f"Choose a new output directory: {output}")
    config_bytes = config_path.read_bytes()
    config = parse_config(config_bytes)
    artifacts = artifact_payloads(config, profile)
    artifact_bytes = {name: dump(value) for name, value in artifacts.items()}
    sources = [
        Path(__file__), ROOT / "scripts/lineage_genetics.py", ROOT / "scripts/lineage_reference.py",
        DICTIONARY, PORTFOLIO, core.CONFIG, core.design.DESIGN / "parameters.yaml",
        ROOT / "scripts/core_culture.py", ROOT / "scripts/generate_core_culture.py",
        ROOT / "scripts/check_corpus_mechanisms.py", DATA / "lineage/sqi-coverage.csv",
    ]
    revision = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    manifest = dict(
        schema_version="0.1.0", design_commit=DESIGN_COMMIT, design_version="0.6.0",
        core_merge="6299c7774c1c3e9e72347ea16ae7940bcf26b9a8",
        python=platform.python_version(), regime="glucose-limited-72h-early-bolus",
        applicability="Synthetic passage comparisons only. Physiological calibration deferred to #229.",
        reference_scope="Standardized capacity-derived qP. Vessel qP includes stress and run variation.",
        verification="mathematical_consistency_check", qualification="pending",
        generator_revision=revision, profile=profile, seed=config["seed"],
        configuration_sha256=digest(config_bytes),
        source_sha256={str(path.relative_to(ROOT)): digest(path.read_bytes()) for path in sources},
        files={name: digest(payload) for name, payload in artifact_bytes.items()},
    )
    artifact_bytes["configuration.yaml"] = config_bytes
    artifact_bytes["manifest.json"] = dump(manifest)
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix=".lineage-", dir=output.parent) as temporary:
        staging = Path(temporary) / "study"
        for name, content in artifact_bytes.items():
            path = staging / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(content)
        staging.rename(output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=CONFIG)
    parser.add_argument("--profile", choices=("fixture", "expanded"), default="fixture")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    write_dataset(args.config, args.profile, args.output)


if __name__ == "__main__":
    main()
