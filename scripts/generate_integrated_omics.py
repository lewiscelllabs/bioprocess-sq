#!/usr/bin/env python3
"""Exercise the actual #205 and #207 generation handoffs in pinned checkouts."""

import argparse
from dataclasses import fields
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import time

from threadpoolctl import threadpool_limits
import yaml

from generate_linked_omics import CONFIG, ROOT, RunInput, generate
from linked_omics import LineageInput, rng_for


CORE_FILES = ("scripts/check_corpus_mechanisms.py", "scripts/core_culture.py", "scripts/generate_core_culture.py",
              "benchmarks/synthetic/core-culture/config.yaml",
              "benchmarks/synthetic/mechanism-design/parameters.yaml")
LINEAGE_FILES = ("scripts/lineage_genetics.py", "scripts/generate_lineage.py",
                 "scripts/lineage_reference.py", "benchmarks/synthetic/lineage/config.yaml")


def source_metadata(root, files):
    revision = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root, text=True).strip()
    hashes = {}
    for path in files:
        body = (root / path).read_bytes()
        committed = subprocess.check_output(["git", "show", f"{revision}:{path}"], cwd=root)
        if body != committed:
            raise ValueError(f"Source differs from {revision}: {path}")
        hashes[path] = sha256(body).hexdigest()
    return revision, hashes


def paired_runs(config, core, state_api, states, tables):
    upstream = core.read_yaml(core.CONFIG)
    upstream.update(sample_hours=config["sample_hours"], harvest_hour=config["harvest_hour"])
    params = core.design.parameters()
    initial = core.Inventory(params["initial_volume"], params["initial_volume"] * params["initial_vcd"],
                             params["initial_volume"] * params["initial_dead_density"],
                             params["initial_volume"] * params["initial_glucose"],
                             params["initial_volume"] * params["initial_lactate"])
    kinetics = core.Kinetics(**{field.name: params[field.name] for field in fields(core.Kinetics)})
    vessels = {}
    for entity_id, row in sorted(tables["runs"].items()):
        vessels.setdefault(row["lineage"], []).append(entity_id)
    for lineage_id, replicates in sorted(vessels.items()):
        state = states[lineage_id]
        arms = ["early", "late"]
        if len(replicates) != len(arms):
            raise ValueError("The linked fixture expects two independent vessels per passage")
        rng_for(config["seed"], "paired feed assignment", lineage_id).shuffle(arms)
        for replicate, arm in zip(replicates, arms):
            run_id = f"OM-{replicate}"
            events = core.make_events(upstream, params, run_id, arm)
            trajectory = core.simulate(
                initial, kinetics, events, harvest_hour=upstream["harvest_hour"], run_id=run_id,
                seed=config["seed"], step_hours=upstream["profiles"]["ci"]["step_hours"],
                log_sd=upstream["log_run_sd"], coupling=state_api.core_callback(state, core.Coupling),
            )
            # One campaign per founder keeps siblings, passages and all vessels together.
            yield RunInput.from_core(run_id, state.founder_id, arm, LineageInput.from_state(state),
                                     trajectory, passage=state.passage)


def main():
    started = time.perf_counter()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--core-checkout", default=ROOT, type=Path)
    parser.add_argument("--lineage-checkout", default=ROOT, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    core_revision, core_hashes = source_metadata(args.core_checkout, CORE_FILES)
    lineage_revision, lineage_hashes = source_metadata(args.lineage_checkout, LINEAGE_FILES)
    sys.path[:0] = [str(args.core_checkout.resolve() / "scripts"),
                    str(args.lineage_checkout.resolve() / "scripts")]
    import generate_core_culture as core
    import generate_lineage as lineage
    import lineage_genetics as state_api

    source = CONFIG.read_bytes()
    config = yaml.safe_load(source)
    if core.DESIGN_SHA != config["design_revision"] or lineage.DESIGN_COMMIT != config["design_revision"]:
        raise ValueError("Upstream modules must reference the accepted design revision")
    config_lineage = lineage.load_config()
    analyst, states, upstream_splits, _ = lineage.build(config_lineage, "fixture", include_reference=False)
    founder_splits = {}
    for key, row in analyst["tables"]["runs"].items():
        state = states[row["lineage"]]
        assignment = upstream_splits[key]
        if (assignment["founder"], assignment["clone"], assignment["lineage"]) != (
                state.founder_id, state.clone_id, state.lineage_id):
            raise ValueError("Inconsistent #207 vessel and split identity")
        split = assignment["founder_split"]
        if founder_splits.setdefault(state.founder_id, split) != split:
            raise ValueError("Inconsistent #207 founder assignment")
    runs = paired_runs(config, core, state_api, states, analyst["tables"])
    provenance = dict(process="#205", source_revision=core_revision, source_sha256=core_hashes,
                      lineage="#207", lineage_revision=lineage_revision, lineage_sha256=lineage_hashes,
                      process_regime=core.read_yaml(core.CONFIG)["regime"],
                      lineage_seed=config_lineage["seed"], config_sha256=sha256(source).hexdigest(),
                      generator_sha256=sha256(Path(__file__).with_name("generate_linked_omics.py").read_bytes()).hexdigest(),
                      model_sha256=sha256(Path(__file__).with_name("linked_omics.py").read_bytes()).hexdigest(),
                      bridge_sha256=sha256(Path(__file__).read_bytes()).hexdigest())
    with threadpool_limits(limits=1):
        result = generate(config, config["profiles"]["fixture"], runs, args.output,
                          provenance=provenance, lineage_tables=analyst["tables"],
                          founder_splits=founder_splits, started=started)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
