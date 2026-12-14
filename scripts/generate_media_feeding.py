"""Generate linked #206 study cohorts with the #205 core (run from repository root)."""
from __future__ import annotations

from argparse import ArgumentParser
from collections import defaultdict
from dataclasses import asdict
from hashlib import sha256
import json
from math import exp, fsum
from pathlib import Path
from random import Random
from statistics import mean

import core_culture as core
from media_feeding_design import (DESIGN_SHA, FEATURES, HARVEST, SAMPLE_HOURS, STUDIES,
                                   VIABILITY_FLOOR, make_design, recipe_coupling)
from media_feeding_reference import block_estimate, contrast, mixture_reference
from validate_multimodal_entities import EXAMPLE, load_yaml, validate_entities

ROOT = Path(__file__).resolve().parents[1]
MECHANISMS = ROOT / "benchmarks/synthetic/mechanism-design/parameters.yaml"
STEP_HOURS = 0.25
CORE_CONFIG = ROOT / "benchmarks/synthetic/core-culture/config.yaml"
VARIATION = load_yaml(CORE_CONFIG)
ASSAY_LOG_SD = VARIATION["log_assay_sd"]
RUN_LOG_SD = VARIATION["log_run_sd"]
WEIGHTS = {
    "factorial": {"by": 1, "bx": -1, "ay": -1, "ax": 1},
    "schedule": {"early": 1, "late": -1},
    "sham": {"sham-a": 1, "sham-b": -1},
}
LIMITATIONS = {
    "factorial": "Intact illustrative basal and feed formulations, one clone and mock product.",
    "dose": "One abstract basal amino acid. Toy nonmonotone qP response, finite dose support.",
    "mixture": "Finite closed grid, illustrative amino acids, cost and viability constraint. No charge assay.",
    "schedule": "Short synthetic regime potentially glucose-limited. Timing may act through limitation.",
    "sham": "Identical recipe and executed schedule. Zero structural effect; realized differences sample variability.",
    "dilution": "Lactate exchange disabled by design. A carrier bolus dilutes an inert lactate inventory.",
}
COVERAGE = {
    "SQI-0285": ["factorial", "compatible design candidate"],
    "SQI-0252": ["dose", "partial: blocked shape estimates; no locked monotone comparator"],
    "SQI-0255": ["mixture", "compatible design candidate"],
    "SQI-0099": ["schedule", "underpowered at eight blocks, descriptive only"],
    "SQI-0264": ["dilution", "negative control only"],
    "SQI-0221": ["mixture", "partial: demonstrates Pareto calculation using titer and cost; no charge endpoint"],
}


def seeded(seed, *names):
    return Random(int.from_bytes(sha256(json.dumps([seed, *names]).encode()).digest(), "big"))


def key(seed, prefix, *values):
    return f"{prefix}-{seeded(seed, prefix, *values).getrandbits(80):020x}"


def measurements(inventory):
    volume = inventory.volume_l
    live = inventory.viable_billion
    return dict(volume=volume, vcd=live / volume,
                viability=live / (live + inventory.dead_billion),
                glucose=inventory.glucose_mmol / volume, lactate=inventory.lactate_mmol / volume,
                titer=inventory.product_g / volume)


def endpoint(reads, withdrawals):
    """Production-phase qP from titer mass changes and trapezoidal cell exposure."""
    hours = sorted(hour for hour in reads if hour >= 24)
    phase = [reads[h] for h in hours]
    integral = fsum((end - start) * (left["vcd"] * (left["volume"] - withdrawals.get(start, 0))
                                    + right["vcd"] * right["volume"]) / 2
                    for start, end, left, right in zip(hours, hours[1:], phase, phase[1:]))
    # The h24 opening reading precedes its withdrawal, which is included in this window.
    net_mass = (phase[-1]["titer"] * phase[-1]["volume"] - phase[0]["titer"] * phase[0]["volume"]
                + fsum(reads[h]["titer"] * vol for h, vol in withdrawals.items() if h >= 24))
    return {**phase[-1], "qp": 24_000 * net_mass / integral}


def event_stream(run, arm, stock, sample_hours):
    feeds = [core.StreamEvent(f"{run}-f{i}", h, "feed", arm.volume_l, stock.glucose, stock.lactate)
             for i, h in enumerate(arm.hours)]
    samples = [core.StreamEvent(f"{run}-s{i}", h, "sample", 0.02 if h in (24, 48) else 0.0)
               for i, h in enumerate(sample_hours[:-1])]
    return feeds + samples + [core.StreamEvent(f"{run}-harvest", HARVEST, "harvest")]


def entity_document():
    dictionary = load_yaml(EXAMPLE / "dictionary.yaml")
    pin = load_yaml(ROOT / "benchmarks/synthetic/prototype/manifest.yaml")["catalog_pin"]
    tables = {table: {} for table in dictionary["tables"]}
    tables["hosts"]["MF-host"] = {"background": "synthetic CHO"}
    tables["constructs"]["MF-construct"] = {"product": "mock-antibody", "revision": "abstract"}
    tables["lineages"]["MF-lineage"] = dict(host="MF-host", parent=None, passage=0, bank="MF-bank")
    tables["clones"]["MF-clone"] = dict(host="MF-host", construct="MF-construct", lineage="MF-lineage")
    tables["studies"].update({
        study: dict(protocol="media-feeding", time_origin="inoculation", experimental_unit="vessel")
        for study in set(STUDIES.values())
    })
    tables["features"].update({
        name: dict(modality="product" if name == "titer" else "process", unit=unit, datatype="number", representation="scalar")
        for name, unit in FEATURES.items()
    })
    return dict(schema_version=dictionary["schema_version"], status="provisional-design",
                catalog_pin=pin, corpus_id="media-feeding", configuration="media-feeding", tables=tables)


def record_observations(tables, run, arm_id, block, trace, seed):
    tables["runs"][run] = dict(arm=arm_id, clone="MF-clone", lineage="MF-lineage", site="MF-site",
                              campaign=block, block=block, unit=run, scale_l=1.0)
    tables["reporting"][run] = dict(run=run, interval="h0-h72", stream_model="all-executed-streams",
                                   loss_model="assumed-full-recovery")
    reads, clean, withdrawals = {}, {}, {}
    interventions, audit = {}, []
    for result in trace.events:
        event = result.event
        hour, event_id = event.hour, event.event_id
        tables["events"][event_id] = dict(run=run, kind=event.kind, phase="executed", at=hour,
                                         available_at=hour, volume_l=result.transfer.volume_l or None)
        if event.kind == "feed":
            interventions[event_id] = dict(volume_l=event.volume_l,
                                           glucose_mmol_l=event.glucose_mmol_l,
                                           lactate_mmol_l=event.lactate_mmol_l,
                                           glucose_mmol=result.transfer.glucose_mmol,
                                           lactate_mmol=result.transfer.lactate_mmol)
            audit.append({
                "hour": hour,
                "before": asdict(result.before), "after": asdict(result.after),
                "transfer": asdict(result.transfer),
            })
            continue

        sample, assay = f"{event_id}-broth", f"{event_id}-assay"
        tables["samples"][sample] = dict(run=run, event=event_id, compartment="broth", sampled_at=hour)
        tables["aliquots"][assay] = dict(sample=sample, preparation="digital")
        # The process and harvest endpoints share a sample, with a separate assay clock.
        titer_assay = f"{event_id}-titer"
        tables["aliquots"][titer_assay] = dict(sample=sample, preparation="digital")
        tables["assays"][titer_assay] = dict(aliquot=titer_assay, modality="product",
                                            method="mock-titer", batch=block, available_at=hour + 12)
        if event.kind == "harvest":
            tables["harvests"][run] = dict(sample=sample, fraction="whole-broth",
                                            recovered_l=result.transfer.volume_l)
            tables["outcomes"][run] = dict(harvest=run, measurement=f"{titer_assay}-titer")
        else:
            withdrawals[hour] = result.transfer.volume_l
        tables["assays"][assay] = dict(aliquot=assay, modality="process", method="mock-process-read",
                                      batch=block, available_at=hour + 2)
        clean[hour] = measurements(result.before)
        reads[hour] = {}
        for feature, value in clean[hour].items():
            noise = 0 if feature == "volume" else seeded(seed, event_id, feature).gauss(0, ASSAY_LOG_SD)
            observed = value * exp(noise)
            if feature == "viability":
                observed = min(1.0, observed)
            reads[hour][feature] = observed
            source = titer_assay if feature == "titer" else assay
            tables["measurements"][f"{source}-{feature}"] = dict(
                assay=source, feature=feature, value=observed, state="observed", limit=None)
    return reads, clean, withdrawals, interventions, audit


def resolved_endpoint(trace, reads):
    """Held-back reference from core amount increments and exact step exposure."""
    production_steps = [step for step in trace.steps if step.start_h >= 24]
    exposure = fsum(step.viable_billion_h for step in production_steps)
    produced = fsum(step.product_secreted_g for step in production_steps)
    return {**reads[HARVEST], "qp": produced * 24_000 / exposure}


def kinetic_parameters():
    config = load_yaml(MECHANISMS)["diagnostic_parameters"]
    return {field: config[field]["value"] for field in (
        "growth_max", "glucose_half_saturation", "death_base", "death_stress", "glucose_use",
        "lactate_yield", "lactate_use", "flux_switch", "qp_ceiling")}


def simulated_block(seed, cohort, block, arms, recipes, kinetics):
    """Replay the same independent vessel draws in generation and power checks."""
    block_scale = exp(seeded(seed, cohort, block).gauss(0, 0.04))
    order = list(arms)
    seeded(seed, block, "assignment").shuffle(order)
    for position, arm in enumerate(order):
        run = key(seed, "MF", block, position)
        basal, stock = recipes[arm.basal], recipes[arm.feed]
        runs_kinetics = core.Kinetics(**(kinetics | (
            {"lactate_use": 0.0, "lactate_yield": 0.0} if cohort == "dilution" else {})))
        inoculum = 0.8 * exp(seeded(seed, run, "inoculum").gauss(0, 0.025))
        initial = core.Inventory(1.0, inoculum, 0.02, basal.glucose, basal.lactate)
        hours = tuple(sorted((*SAMPLE_HOURS, 29.75, 30))) if cohort == "dilution" else SAMPLE_HOURS
        events = event_stream(run, arm, stock, hours)
        treatment = recipe_coupling(core, cohort, arm, block_scale)
        args = dict(harvest_hour=HARVEST, run_id=run, seed=seed, coupling=treatment, log_sd=RUN_LOG_SD)
        trace = core.simulate(initial, runs_kinetics, events, step_hours=STEP_HOURS, **args)
        yield arm, run, initial, runs_kinetics, events, args, trace


def assemble(seed, blocks):
    if type(seed) is not int or seed < 0 or type(blocks) is not int or blocks < 4:
        raise ValueError("Use a nonnegative integer seed and at least four blocks per cohort")
    if not callable(getattr(core, "simulate", None)):
        raise ValueError("The implemented #205 core is required on this checkout")
    recipes, design = make_design()
    kinetics = kinetic_parameters()
    entities = entity_document()
    tables = entities["tables"]
    preparations, interventions, assignments, partitions = {}, {}, {}, {}
    observed, clean, refined, budgets = [], [], [], []
    confirmation_count = blocks // 2
    for cohort, arms in design.items():
        tables["cohorts"][cohort] = dict(study=STUDIES[cohort], label=cohort)
        for arm in arms:
            tables["arms"][f"{cohort}-{arm.name}"] = dict(
                cohort=cohort, assignment="fixed-control" if cohort == "dilution" else "randomized-within-block")
        for i in range(blocks):
            block = key(seed, "PB", cohort, i)
            split = "confirmation" if i >= blocks - confirmation_count else "development"
            partitions[block] = split
            for arm, run, initial, runs_kinetics, events, args, trace in simulated_block(
                    seed, cohort, block, arms, recipes, kinetics):
                arm_id = f"{cohort}-{arm.name}"
                reads, true, withdrawals, feeds, audit = record_observations(
                    tables, run, arm_id, block, trace, seed)
                basal_prep = key(seed, "PREP", block, "basal", arm.basal)
                feed_prep = key(seed, "PREP", block, "feed", arm.feed)
                for prep, recipe, purpose in ((basal_prep, arm.basal, "basal"), (feed_prep, arm.feed, "feed")):
                    preparations[prep] = dict(recipe=recipe, block=block, purpose=purpose,
                                              basis="synthetic-nominal")
                assignments[run] = dict(basal_preparation=basal_prep, feed_preparation=feed_prep)
                interventions.update({k: {**v, "preparation": feed_prep} for k, v in feeds.items()})
                meta = dict(run=run, cohort=cohort, arm=arm.name, block=block, split=split)
                observed.append({**meta, **endpoint(reads, withdrawals), "series": reads})
                clean.append({**meta, **resolved_endpoint(trace, true)})
                fine = core.simulate(initial, runs_kinetics, events, step_hours=STEP_HOURS / 2, **args)
                fine_reads = {r.event.hour: measurements(r.before) for r in fine.events
                              if r.event.kind != "feed"}
                refined.append({**meta, **resolved_endpoint(fine, fine_reads)})
                fed = fsum(f["glucose_mmol"] for f in feeds.values())
                final = next(r.transfer for r in trace.events if r.event.kind == "harvest")
                sampled = fsum(r.transfer.glucose_mmol for r in trace.events if r.event.kind == "sample")
                used = fsum(step.glucose_used_mmol for step in trace.steps)
                residual = initial.glucose_mmol + fed - final.glucose_mmol - sampled - used
                budgets.append({**meta, "feed_l": fsum(f["volume_l"] for f in feeds.values()),
                                "feed_glucose_mmol": fed, "feed_lactate_mmol": fsum(
                                    f["lactate_mmol"] for f in feeds.values()), "glucose_used_mmol": used,
                                "initial_glucose_mmol": initial.glucose_mmol,
                                "glucose_balance_residual_mmol": residual,
                                "volume_balance_residual_l": initial.volume_l + fsum(
                                    f["volume_l"] for f in feeds.values()) - fsum(withdrawals.values())
                                - final.volume_l,
                                "minimum_glucose_mmol_l": min(measurements(p.inventory)["glucose"]
                                                              for p in trace.points),
                                "harvest_glucose_mmol": final.glucose_mmol,
                                "sampled_glucose_mmol": sampled,
                                "harvest_l": final.volume_l,
                                "dilution_witness": audit if cohort == "dilution" else []})
    errors = validate_entities(entities, load_yaml(EXAMPLE / "dictionary.yaml"))
    if errors:
        raise ValueError("\n".join(errors))
    provenance = dict(recipes={k: asdict(v) for k, v in recipes.items()},
                      recipe_units={"glucose": "mmol/L", "lactate": "mmol/L", "amino_acids": "mmol/L"},
                      preparations=preparations, assignments=assignments, feed_executions=interventions)
    return (entities, provenance, partitions, observed, clean, refined, budgets, design)


def references(observed, clean, refined, budgets, design, seed):
    contrasts = {}
    for cohort, weights in WEIGHTS.items():
        nominal = contrast(clean, cohort, weights, seed)
        fine = contrast(refined, cohort, weights, seed)
        contrasts[cohort] = {
            "estimand": "equal-block mean of the signed arm contrast in harvest titer",
            "units": "g/L", "weights": weights,
            "simulated": fine, "observed": contrast(observed, cohort, weights, seed),
            "step_halving_abs_change": abs(fine["estimate"] - nominal["estimate"]),
            "identifiability": "Randomized complete blocks with one independently inoculated run per arm.",
            "independence": "Shared simulator without assay noise. Separate from scoring, no independent biological validation.",
        }
    contrasts["sham"]["structural_effect_g_l"] = 0.0
    schedule = [r for r in observed if r["cohort"] == "schedule"]
    schedule_series = {
        endpoint_name: [
            {"hour": hour, **contrast(
                [{**r, endpoint_name: r["series"][hour][endpoint_name]} for r in schedule],
                "schedule", WEIGHTS["schedule"], seed, feature=endpoint_name)}
            for hour in SAMPLE_HOURS
        ]
        for endpoint_name in ("titer", "glucose", "vcd")
    }
    dose = {}
    for arm in design["dose"]:
        dose[arm.name] = {
            split: block_estimate([r["titer"] for r in observed
                                  if r["cohort"] == "dose" and r["arm"] == arm.name and r["split"] == split],
                                 seed=seed)
            for split in ("development", "confirmation")
        }
    dose_assessment = {}
    for split in ("development", "confirmation"):
        partition = [r for r in observed if r["split"] == split]
        dose_assessment[split] = {
            "mid_minus_zero_g_l": contrast(partition, "dose", {"dose-2": 1, "dose-0": -1}, seed),
            "mid_minus_high_g_l": contrast(partition, "dose", {"dose-2": 1, "dose-4": -1}, seed),
        }
    mix = mixture_reference([r for r in observed if r["cohort"] == "mixture"],
                            [r for r in refined if r["cohort"] == "mixture"],
                            {a.name: a for a in design["mixture"]}, seed)
    coarse = {r["run"]: r for r in clean if r["cohort"] == "mixture"}
    mix["step_halving_max_abs_change_pg_cell_day"] = max(
        abs(r["qp"] - coarse[r["run"]]["qp"]) for r in refined if r["cohort"] == "mixture")
    dilution = [r for r in budgets if r["cohort"] == "dilution"]
    witness = []
    for row in dilution:
        event, = row["dilution_witness"]
        before, after, transfer = (event[name] for name in ("before", "after", "transfer"))
        witness.append({"run": row["run"],
                        "lactate_inventory_change_mmol": after["lactate_mmol"] - before["lactate_mmol"]
                        - transfer["lactate_mmol"],
                        "raw_change_mmol_l": after["lactate_mmol"] / after["volume_l"]
                        - before["lactate_mmol"] / before["volume_l"]})
    return {"schema_version": "0.1.0", "regime": LIMITATIONS, "contrasts": contrasts,
            "schedule_pointwise_contrasts": {"units": {k: FEATURES[k] for k in schedule_series},
                                             "series": schedule_series},
            "dose": dose, "dose_shape_contrasts": dose_assessment,
            "mixture": mix, "viability_floor": VIABILITY_FLOOR,
            "dilution": {"expected": "no_reversal", "witness": witness},
            "glucose_and_volume_budgets": budgets}


def public_summary(observed, design):
    """Project development observations only, with no IDs or reference results."""
    groups = defaultdict(list)
    for row in observed:
        if row["split"] == "development":
            groups[row["cohort"], row["arm"]].append(row)

    def rows(cohort, arm):
        return groups[cohort, arm.name]

    def titer(cohort, arm):
        return mean(r["titer"] for r in rows(cohort, arm))

    return {
        "version": 1,
        "factorial": [[i, titer("factorial", a)] for i, a in enumerate(design["factorial"])],
        "dose": [[a.dose, titer("dose", a)] for a in design["dose"]],
        "mixture": [[sum((i + 1) * v for i, v in enumerate(a.mixture)), titer("mixture", a)]
                    for a in design["mixture"]],
        "schedule": [[[h, mean(r["series"][h]["glucose"] for r in rows("schedule", arm))]
                      for h in SAMPLE_HOURS] for arm in design["schedule"]],
    }


def seal_confirmation(entities, partitions):
    """Withhold post-inoculation dose/mixture outcomes from the selection view."""
    source = entities["tables"]
    tables = {name: rows.copy() for name, rows in source.items()}
    heldout = {
        run for run, row in tables["runs"].items()
        if partitions[row["block"]] == "confirmation"
        and tables["arms"][row["arm"]]["cohort"] in ("dose", "mixture")
    }
    heldout_samples = {k for k, row in tables["samples"].items()
                       if row["run"] in heldout and row["sampled_at"] > 0}
    assays = {k for k, row in tables["assays"].items()
              if tables["aliquots"][row["aliquot"]]["sample"] in heldout_samples}
    sealed = {
        "measurements": {k: tables["measurements"].pop(k)
                         for k, row in source["measurements"].items() if row["assay"] in assays},
        "outcomes": {k: tables["outcomes"].pop(k) for k in heldout},
    }
    return {**entities, "tables": tables}, sealed


def json_bytes(value):
    return (json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n").encode()


def generate(directory, seed, blocks):
    entities, provenance, partitions, observed, clean, refined, budgets, design = assemble(seed, blocks)
    analyst, sealed = seal_confirmation(entities, partitions)
    errors = validate_entities(analyst, load_yaml(EXAMPLE / "dictionary.yaml"))
    if errors:
        raise ValueError("\n".join(errors))
    artifacts = {
        "analyst/entities.json": analyst,
        "analyst/recipe-provenance.json": provenance,
        "runner/preparation-partitions.json": partitions,
        "oracle/confirmation-observations.json": sealed,
        "oracle/reference-answers.json": references(observed, clean, refined, budgets, design, seed),
        "explorer-summary.json": public_summary(observed, design),
    }
    source_paths = [Path(__file__), Path(core.__file__), Path(__file__).with_name("media_feeding_design.py"),
                    Path(__file__).with_name("media_feeding_reference.py"), MECHANISMS, CORE_CONFIG,
                    EXAMPLE / "dictionary.yaml"]
    coverage = dict(COVERAGE)
    if blocks != 8:
        coverage["SQI-0099"] = ["schedule", "outside frozen eight-run design"]
    manifest = {
        "schema_version": "0.1.0", "status": "candidate-fixture",
        "design_version": "0.6.0", "design_commit": DESIGN_SHA, "configuration": "media-feeding",
        "catalog_pin": entities["catalog_pin"], "seed": seed, "blocks_per_cohort": blocks,
        "run_count": len(observed), "step_hours": STEP_HOURS,
        "log_run_sd": RUN_LOG_SD, "assay_log_sd": ASSAY_LOG_SD, "coverage": coverage, "limitations": LIMITATIONS,
        "generation": f"python scripts/generate_media_feeding.py --seed {seed} --blocks {blocks}",
        "sources": {str(p.resolve().relative_to(ROOT)): sha256(p.read_bytes()).hexdigest()
                    for p in source_paths},
        "artifacts": {name: sha256(json_bytes(data)).hexdigest() for name, data in artifacts.items()},
    }
    for name, data in (artifacts | {"manifest.json": manifest}).items():
        target = directory / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(json_bytes(data))
    return manifest


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=206)
    parser.add_argument("--blocks", type=int, default=8, help="use eight for the frozen SQI-0099 context")
    parser.add_argument("--output", type=Path, required=True)
    options = parser.parse_args()
    manifest = generate(options.output, options.seed, options.blocks)
    print(f"{manifest['run_count']} independent runs in {options.output}")


if __name__ == "__main__":
    main()
