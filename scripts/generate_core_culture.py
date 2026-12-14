#!/usr/bin/env python3
"""Generate a review fixture for #205 in a new output directory."""

from __future__ import annotations

import argparse
from collections import defaultdict
from dataclasses import asdict, fields
from hashlib import sha256
import json
from math import isclose, ulp
from pathlib import Path
import platform
import subprocess
import sys
import tempfile

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))

import check_corpus_mechanisms as design
from core_culture import Coupling, Inventory, Kinetics, StreamEvent, seeded_rng, simulate
from core_culture_reference import MAPPINGS, UNSUPPORTED, balance_readback, observed_references
from validate_corpus_interfaces import build_registry, validator_for
from validate_multimodal_entities import EXAMPLE, validate_entities

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "benchmarks/synthetic/core-culture/config.yaml"
DESIGN_SHA = "e240132fb1ff9dd7eaad03a8b2c8ac8fad6bbd40"
ARM_NAMES = ("early", "late", "sham")
FEATURE_GROUPS = {
    "process": ("viable-count", 0, {"vcd": "cell/L", "viability": "fraction", "volume": "L"}),
    "metabolite": ("broth-analyzer", 2, {"glucose": "mmol/L", "lactate": "mmol/L"}),
    "product": ("mock-chromatography", 6, {"titer": "g/L"}),
}


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


def digest(data):
    return sha256(data).hexdigest()


def read_yaml(path):
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def entity_id(dataset, table, *key):
    identity = canonical([1, dataset, table, key])
    return f"{table}-{digest(identity.encode())[:20]}"


def make_entities(dataset, profile):
    dictionary = read_yaml(EXAMPLE / "dictionary.yaml")
    pin = read_yaml(EXAMPLE / "analyst/entities.yaml")["catalog_pin"]
    tables = {name: {} for name in dictionary["tables"]}
    doc = dict(schema_version=dictionary["schema_version"], status="provisional-design",
               catalog_pin=pin, corpus_id=dataset, configuration=f"{dataset}-{profile}", tables=tables)
    tables["hosts"]["host-cho"] = {"background": "CHO"}
    tables["constructs"]["construct-mock"] = {"product": "mock-igg", "revision": "abstract"}
    tables["lineages"]["lineage-core"] = dict(host="host-cho", parent=None, passage=0, bank="bank-core")
    tables["clones"]["clone-core"] = dict(host="host-cho", construct="construct-mock", lineage="lineage-core")
    tables["studies"]["FEED"] = dict(protocol="core-bolus-feed", time_origin="inoculation", experimental_unit="vessel")
    tables["cohorts"]["core-feed"] = dict(study="FEED", label="Independent vessels with assigned bolus timing")
    tables["arms"].update({arm: dict(cohort="core-feed", assignment="randomized") for arm in ARM_NAMES})
    for modality, (_, _, features) in FEATURE_GROUPS.items():
        for feature, unit in features.items():
            tables["features"][feature] = dict(modality=modality, unit=unit, datatype="number",
                                              representation="native")
    return doc, dictionary


def collect_run(doc, config, run_id, block, seed, arm, trajectory):
    tables = doc["tables"]
    key = lambda table, *parts: entity_id(doc["corpus_id"], table, run_id, *parts)
    tables["runs"][run_id] = dict(
        arm=arm, clone="clone-core", lineage="lineage-core", site="site-synthetic",
        campaign=block, block=block, unit=run_id, scale_l=trajectory.points[0].inventory.volume_l,
    )
    for result in trajectory.events:
        event = result.event
        hour = event.hour
        event_id = event.event_id
        tables["events"][event_id] = dict(run=run_id, kind=event.kind, phase="executed", at=hour,
                                         available_at=hour, volume_l=result.transfer.volume_l or None)
        if event.kind == "feed":
            continue
        harvest = event.kind == "harvest"
        sample_id, aliquot_id = key("sample", event_id), key("aliquot", event_id)
        tables["samples"][sample_id] = dict(run=run_id, event=event_id, sampled_at=hour,
                                            compartment="harvest" if harvest else "broth")
        tables["aliquots"][aliquot_id] = dict(sample=sample_id, preparation="mock-assay")
        state = result.before
        viable_share = state.viable_billion / (state.viable_billion + state.dead_billion)
        values = {
            "vcd": 1e9 * state.viable_billion / state.volume_l, "viability": viable_share,
            "volume": state.volume_l, "glucose": state.glucose_mmol / state.volume_l,
            "lactate": state.lactate_mmol / state.volume_l, "titer": state.product_g / state.volume_l,
        }
        for modality, (method, lag, features) in FEATURE_GROUPS.items():
            if modality == "product" and not harvest:
                continue
            assay_id = key("assay", event_id, modality)
            tables["assays"][assay_id] = dict(aliquot=aliquot_id, modality=modality, method=method,
                                             batch=block, available_at=hour + lag)
            for feature in features:
                noise = seeded_rng(seed, run_id, f"assay/{event_id}/{feature}")
                multiplier = noise.lognormvariate(0, config["log_assay_sd"])
                value = values[feature] * multiplier
                if feature == "viability":
                    value = 1 - min(1, (1 - values[feature]) * multiplier)
                measurement_id = key("measurement", event_id, feature)
                tables["measurements"][measurement_id] = dict(assay=assay_id, feature=feature,
                                                              state="observed", value=value, limit=None)
                if feature == "titer":
                    harvest_id = key("harvest", event_id)
                    tables["harvests"][harvest_id] = dict(sample=sample_id, fraction="whole-broth",
                                                          recovered_l=result.transfer.volume_l)
                    tables["outcomes"][key("outcome", event_id)] = dict(harvest=harvest_id,
                                                                         measurement=measurement_id)
    tables["reporting"][key("reporting")] = dict(
        run=run_id, interval="inoculation-to-harvest", stream_model="executed-bolus-and-withdrawal",
        loss_model="no-product-degradation",
    )


def make_events(config, parameters, run_id, arm):
    key = lambda kind, ordinal: entity_id(config["dataset"], "event", run_id, kind, ordinal)
    feed = StreamEvent(key("feed", 0), config["feed_hours"][arm], "feed",
                       parameters["feed_volume"], parameters["glucose_feed_level"])
    samples = [StreamEvent(key("sample", i), hour, "sample", config["withdrawal_l"] if hour else 0)
               for i, hour in enumerate(config["sample_hours"])]
    harvest = StreamEvent(key("harvest", 0), config["harvest_hour"], "harvest")
    return [feed, *samples, harvest]


def simulate_run(config, params, initial, kinetics, profile, run_id, arm, seed, *, late_qp=1, step=None):
    def coupling(hour, _):
        return Coupling(qp_scale=config["baseline_qp_scale"] * (late_qp if hour >= 96 else 1))

    return simulate(initial, kinetics, make_events(config, params, run_id, arm),
                    harvest_hour=config["harvest_hour"], run_id=run_id, seed=seed,
                    step_hours=profile["step_hours"] if step is None else step, log_sd=config["log_run_sd"],
                    coupling=coupling)


def reference_manifest(doc, values):
    family = dict(id="core-observed-profile", summary="Observed daily trajectories and linked harvest assays.",
                  estimand=dict(statement="A declared summary of one observed culture trajectory.", scale="absolute",
                                unit="Declared per estimand."),
                  eligible_designs=["single_run_profile"],
                  acceptance_strategy="Compare to the recorded observed-profile estimand for the same run.")
    references = []
    for sqi, (_, field, unit, statement) in MAPPINGS.items():
        scenarios = {
            "reference_correctness": (
                "Observed-profile calculation checked within this synthetic fixture.",
                "The Decimal readback joins each assay through its sample and checks the complete daily clock "
                "and a unique linked harvest. This is the primary reference calculation.",
                "partially_supported",
            ),
            "computational_independence": (
                "The reference is computed separately from the evaluated method.",
                "The Decimal readback uses the serialized observations without simulator internals "
                "or method predictions.",
                "supported",
            ),
            "estimand_identifiability": (
                "The sampling design determines this observed summary.",
                "The complete six-point daily grid and unique linked harvest determine the recorded-data "
                "estimand, with no extrapolation to latent trajectories.",
                "supported",
            ),
        }
        properties = {
            name: dict(status=status, basis=basis, evidence=evidence,
                       assumptions=["Observed-data estimand under the documented complete sampling design."],
                       uncertainty="No sampling uncertainty for the recorded profile; assay error remains.")
            for name, (basis, evidence, status) in scenarios.items()
        }
        references.append(dict(
            id=f"REF-core-{sqi.lower()}", family=family["id"], instances=[sqi],
            kind="separate_implementation", design="single_run_profile",
            estimand=dict(statement=statement, scale="absolute", unit=unit),
            value_source=f"Select {field} by vessel identity in observed-estimands.json.",
            expected_result="matches_reference", properties=properties,
            separate_implementation=dict(distinct_author=False, distinct_specification=True,
                                         shares_generating_equations=False,
                                         note="Readback joins serialized observations and performs arithmetic "
                                              "on the observed profile without using dynamic equations."),
            corroboration=[dict(kind="mathematical_consistency_check", shares_generating_equations=False,
                                statement="Observed-profile arithmetic and join checks accompany primary readback.",
                                limits="Same serialized observations and primary readback route. No independent determination.")],
            numerical_uncertainty=dict(magnitude=max(ulp(row[field]) for row in values.values()),
                                       units=unit, method="One binary64 ULP after decimal readback."),
            split=dict(kind="none", group_by=None, leakage_controls=["none_required"]),
            oracle_artifact="oracle/observed-estimands.json",
            limitations="Observed-profile smoke fixture. No inference or forecast qualification.",
        ))
    return dict(schema_version="0.3.0", status="provisional-design", zone="oracle",
                catalog_pin=doc["catalog_pin"], families=[family], references=references)


def generate(config, profile_name):
    profile = config["profiles"][profile_name]
    seeds = profile["seeds"]
    per_arm = profile["runs_per_arm_per_seed"]
    if (not seeds or len(set(seeds)) != len(seeds) or type(per_arm) is not int or per_arm < 1):
        raise ValueError("Profiles require distinct seeds and positive integer replicates per arm")
    if config["sample_hours"] != [0, 24, 48, 72, 96] or config["harvest_hour"] != 120:
        raise ValueError("This fixture requires the daily day-0 to day-5 characterization grid")
    if config["feed_hours"]["early"] != config["feed_hours"]["sham"]:
        raise ValueError("The sham must share the executed early schedule")
    params = design.parameters()
    initial = Inventory(params["initial_volume"], params["initial_volume"] * params["initial_vcd"],
                        params["initial_volume"] * params["initial_dead_density"],
                        params["initial_volume"] * params["initial_glucose"],
                        params["initial_volume"] * params["initial_lactate"])
    kinetics = Kinetics(**{f.name: params[f.name] for f in fields(Kinetics)})
    doc, dictionary = make_entities(config["dataset"], profile_name)
    audit, latent, variation = {}, {}, defaultdict(list)
    control_witness = None
    for index, seed in enumerate(seeds, 1):
        block = entity_id(config["dataset"], "block", index)
        for replicate in range(per_arm):
            assignments = list(ARM_NAMES)
            seeded_rng(seed, block, f"assignment/{replicate}").shuffle(assignments)
            for position, arm in enumerate(assignments):
                run_id = entity_id(config["dataset"], "run", index, replicate, position)
                def run(condition, **changes):
                    return simulate_run(config, params, initial, kinetics, profile, run_id, condition,
                                        seed, **changes)
                trajectory = run(arm)
                collect_run(doc, config, run_id, block, seed, arm, trajectory)
                fine = run(arm, step=profile["step_hours"] / 2)
                balance = balance_readback(initial, trajectory)
                balance["step_halving_abs_harvest_titer_g_l"] = abs(
                    balance["latent_harvest_titer_g_l"] - balance_readback(initial, fine)["latent_harvest_titer_g_l"]
                )
                audit[run_id] = balance
                latent[run_id] = {
                    "initial": asdict(initial),
                    "events": [asdict(event) for event in trajectory.events],
                    "steps": [asdict(step) for step in trajectory.steps],
                    "points": [asdict(point) for point in trajectory.points],
                }
                if replicate == 0:
                    contrasts = {name: balance_readback(initial, run(name))["latent_harvest_titer_g_l"]
                                 for name in ARM_NAMES}
                    variation[index].append(dict(early_minus_late=contrasts["early"] - contrasts["late"],
                                                 early_minus_sham=contrasts["early"] - contrasts["sham"]))
                if control_witness is None:
                    control_witness = withholding_witness(config, run_id, block, seed, arm,
                                                          trajectory, run(arm, late_qp=1.8))
    errors = validate_entities(doc, dictionary)
    if errors:
        raise ValueError("\n".join(errors[:10]))
    # Reopen the serialized number representation before computing references from it.
    values = observed_references(json.loads(canonical(doc)))
    refs = reference_manifest(doc, values)
    validator_for("reference-manifest.schema.json", build_registry()).validate(refs)
    return {
        "analyst/entities.json": doc,
        "oracle/observed-estimands.json": values,
        "oracle/references.json": refs,
        "oracle/trajectories.json": latent,
        "oracle/checks.json": {
            "regime": config["regime"], "runs": audit, "paired_controls_by_block": variation,
            "withholding_witness": control_witness, "analytic_control": analytic_control(),
        },
    }


def analytic_control():
    # A unit-volume culture with two billion viable cells, constant 9 mM glucose,
    # no cell turnover or exchange, availability 0.9 and qP ceiling 2 pg/cell/h.
    initial = Inventory(1, 2, 0, 9, 0)
    result = simulate(initial, Kinetics(0, 0, 0, 1, 0, 0, 0, 3, 2),
                      [StreamEvent("harvest", 10, "harvest")], harvest_hour=10, run_id="analytic", seed=0)
    # Independently specified closed-form amount, in g: 2e9 * 1.9 * 10 * 1e-12.
    expected = 0.038
    observed = result.harvest.transfer.product_g
    if not isclose(observed, expected, rel_tol=0, abs_tol=1e-13):
        raise ValueError("Failed independent constant-cell secretion control")
    return dict(expected_g=expected, observed_g=observed, abs_error_g=abs(expected - observed))


def withholding_witness(config, run_id, block, seed, arm, trajectory, changed):
    worlds = []
    for member in (trajectory, changed):
        world, _ = make_entities(config["dataset"], "witness")
        collect_run(world, config, run_id, block, seed, arm, member)
        worlds.append(world)
    restored = [observed_references(world)[run_id]["observed_harvest_titer"] for world in worlds]
    for world in worlds:
        tables = world["tables"]
        # Remove the only assay measuring titer, including its linked outcome.
        for outcome in tables["outcomes"].values():
            measurement = tables["measurements"].pop(outcome["measurement"])
            tables["assays"].pop(measurement["assay"])
        tables["outcomes"].clear()
    if worlds[0] != worlds[1] or abs(restored[0] - restored[1]) <= 1e-8:
        raise ValueError("Withholding control requires identical admissible bundles and different targets")
    return dict(expected_result="insufficient_evidence", permitted_bundle_sha256=digest(canonical(worlds[0]).encode()),
                restored_titer_g_l=restored, point_error_lower_bound_g_l=abs(restored[0] - restored[1]) / 2,
                scope="Demonstration of a product-assay cut; no evaluation binding or released variant.")


def write_fixture(output, config_path, profile):
    if output.exists():
        raise FileExistsError(output)
    config = read_yaml(config_path)
    payloads = generate(config, profile)
    inputs = [Path(__file__), ROOT / "scripts/core_culture.py", ROOT / "scripts/core_culture_reference.py",
              Path(design.__file__), design.DESIGN / "parameters.yaml", EXAMPLE / "dictionary.yaml",
              EXAMPLE / "analyst/entities.yaml",
              *(ROOT / "schemas/corpus" / name for name in (
                  "multimodal-entities.schema.json", "reference-manifest.schema.json",
                  "entities.schema.json", "common.schema.json", "evaluation-common.schema.json",
              ))]
    files = {name: (canonical(payload) + "\n").encode() for name, payload in payloads.items()}
    manifest = dict(
        version="0.1.0", kind="core-tranche-review", design_revision=DESIGN_SHA,
        dataset=f'{config["dataset"]}-{profile}', profile=profile,
        catalog_pin=payloads["analyst/entities.json"]["catalog_pin"],
        source_revision=subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
        mechanism_inputs={str(path.relative_to(ROOT)): digest(path.read_bytes()) for path in inputs},
        python=platform.python_version(), pyyaml=yaml.__version__, config_sha256=digest(config_path.read_bytes()),
        profile_parameters=config["profiles"][profile], regime=config["regime"],
        bindings={sqi: {"evaluation": row[0], "status": "candidate-smoke"} for sqi, row in MAPPINGS.items()},
        unsupported=UNSUPPORTED, qualification="pending",
        counts={key: len(table) for key, table in payloads["analyst/entities.json"]["tables"].items()},
        artifacts={name: {"bytes": len(body), "sha256": digest(body)} for name, body in files.items()},
    )
    files["manifest.json"] = (canonical(manifest) + "\n").encode()
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as scratch:
        staged = Path(scratch) / "fixture"
        for name, body in files.items():
            path = staged / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(body)
        staged.rename(output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path, help="new output directory")
    parser.add_argument("--config", default=CONFIG, type=Path)
    parser.add_argument("--profile", choices=("ci", "expanded"), default="ci")
    args = parser.parse_args()
    if args.output.exists():
        parser.error("output directory already exists")
    write_fixture(args.output, args.config, args.profile)


if __name__ == "__main__":
    main()
