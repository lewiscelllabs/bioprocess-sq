#!/usr/bin/env python3
"""Independently derived references for the #204 prototype.

#203 asks for references that independently operationalise the same estimand, and is
explicit that neither a different author nor an analytic solution guarantees
correctness. What this module can honestly claim is **computational independence by
construction**: it reaches the FEED contrast by a different route from the generator,
reads none of the evaluated method's output, and shares no code path with
``scripts/evaluation_templates.py``.

What it cannot claim: independence of *author*. The generator, the evaluated method and
this derivation were all written in the same session by the same agent, so a conceptual
error about the estimand could appear in all three at once. That is recorded as a
limitation on the reference rather than papered over, and it is the main reason #203's
manual checkpoint still needs a human reviewer who did not write any of it.

Two derivations:

``mass_balance_contrast``
    The FEED arm contrast reached through the derived-reconstruction pathway
    ``PW-harvest-titer``: product mass over recovered volume, integrated from the
    specific-productivity trajectory, rather than read from the generator's titer
    output. A different quantity is integrated, so an error in the generator's titer
    bookkeeping would show up as a disagreement.

``stratified_contrast``
    The same contrast computed as a lineage-stratified average of within-stratum arm
    differences, rather than a difference of marginal arm means. Under the balanced
    randomization these estimate the same thing; they diverge if the design is
    unbalanced on lineage, so the pair doubles as a design check.

Usage:
    python scripts/independent_reference.py
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

import numpy as np
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))

from check_corpus_mechanisms import parameters, read_design  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
PROTOTYPE = ROOT / "benchmarks/synthetic/prototype-v1"


def load_protocol() -> dict:
    return yaml.safe_load((PROTOTYPE / "protocol.yaml").read_text(encoding="utf-8"))


def mass_balance_titer(*, feed_hour: float, stress_floor: float, qp_scale: float) -> float:
    """Harvest titer via the derived-reconstruction pathway.

    Integrates secreted product mass and recovered volume independently of the
    generator's own titer accumulator, stepping the same balance equations. The route
    is the one PW-harvest-titer describes: mass over volume, not a titer read.

    Deliberately re-derived here rather than imported: calling the generator's own
    titer output would make this a copy, not an independent derivation.
    """
    p = parameters()
    p["qp_ceiling"] = p["qp_ceiling"] * qp_scale
    step = p["step_hours"]
    volume = p["initial_volume"]
    viable = volume * p["initial_vcd"]
    dead = volume * p["initial_dead_density"]
    glucose = volume * p["initial_glucose"]
    lactate = volume * p["initial_lactate"]
    rna, protein = p["initial_rna"], p["initial_protein"]
    gene_capacity = p["copy_mean"] / (p["copy_mean"] + p["copy_half_saturation"])
    product_mass = 0.0

    for k in range(round(p["final_hour"] / step) + 1):
        if k == round(feed_hour / step):
            volume += p["feed_volume"]
            glucose += p["feed_volume"] * p["glucose_feed_level"]
        if k == round(p["sample_hour"] / step):
            fraction = p["sample_volume"] / volume
            volume -= p["sample_volume"]
            viable -= viable * fraction
            dead -= dead * fraction
            glucose -= glucose * fraction
            lactate -= lactate * fraction
            product_mass -= product_mass * fraction
        if k == round(p["final_hour"] / step):
            break

        concentration = glucose / volume
        availability = concentration / (p["glucose_half_saturation"] + concentration)
        stress = max(stress_floor, 1 - availability)
        viable_time = viable * step
        used = min(glucose, p["glucose_use"] * availability * viable_time)
        if concentration >= p["flux_switch"]:
            lactate += p["lactate_yield"] * used
        else:
            lactate -= min(lactate, p["lactate_use"] * viable_time)
        glucose -= used
        births = p["growth_max"] * availability * (1 - stress) * viable_time
        deaths = min(viable, (p["death_base"] + p["death_stress"] * stress) * viable_time)
        viable += births - deaths
        dead += deaths
        qp = p["qp_ceiling"] * protein * (1 - 0.5 * stress)
        product_mass += 0.001 * qp * viable_time
        protein += (rna - protein) * (1 - np.exp(-step / p["protein_tau"]))
        rna += (gene_capacity * (1 - 0.5 * stress) - rna) * (1 - np.exp(-step / p["rna_tau"]))

    return product_mass / volume


def mass_balance_contrast(protocol: dict) -> dict:
    """The FEED average treatment effect, by the mass-balance route."""
    study = protocol["studies"]["FEED"]
    links = protocol["links"]["lineage"]
    with (PROTOTYPE / "analyst/feed-runs.csv").open(newline="", encoding="utf-8") as handle:
        runs = list(csv.DictReader(handle))

    effects = []
    for run in runs:
        qp_scale = links["lineages"][run["lineage"]]["qp_scale"]
        under = {
            arm: mass_balance_titer(
                feed_hour=settings["feed_hour"], stress_floor=0.0, qp_scale=qp_scale
            )
            for arm, settings in study["arms"].items()
        }
        effects.append(under["early"] - under["late"])
    return {
        "estimand": "Early-minus-late average treatment effect on harvest titer.",
        "route": "derived_reconstruction via PW-harvest-titer (mass over volume)",
        "value": float(np.mean(effects)),
        "spread": float(np.std(effects)),
        "units": len(effects),
    }


def stratified_contrast() -> dict:
    """The same contrast as a lineage-stratified average of within-stratum differences."""
    with (PROTOTYPE / "analyst/feed-runs.csv").open(newline="", encoding="utf-8") as handle:
        runs = list(csv.DictReader(handle))

    strata: dict[str, dict[str, list[float]]] = {}
    for run in runs:
        strata.setdefault(run["lineage"], {}).setdefault(run["arm"], []).append(
            float(run["titer_hplc"])
        )
    differences, weights = [], []
    for lineage, arms in sorted(strata.items()):
        if {"early", "late"} <= set(arms):
            differences.append(np.mean(arms["early"]) - np.mean(arms["late"]))
            weights.append(len(arms["early"]) + len(arms["late"]))
    value = float(np.average(differences, weights=weights))
    return {
        "estimand": "Early-minus-late average treatment effect on harvest titer.",
        "route": "lineage-stratified average of within-stratum arm differences",
        "value": value,
        "strata": {lineage: sorted(arms) for lineage, arms in sorted(strata.items())},
        "note": (
            "Computed from the noisy analyst reads, so it carries measurement error "
            "that the mass-balance derivation does not. It is a design check on "
            "lineage balance, not a second noiseless oracle."
        ),
    }


def report() -> dict:
    protocol = load_protocol()
    balance = mass_balance_contrast(protocol)
    stratified = stratified_contrast()
    planted = yaml.safe_load(
        (PROTOTYPE / "oracle/planted-truth.yaml").read_text(encoding="utf-8")
    )["planted"]["feed_effect"]["average_treatment_effect_g_l"]
    return {
        "mass_balance": balance,
        "stratified": stratified,
        "generator_counterfactual": planted,
        "agreement": {
            "mass_balance_minus_generator": balance["value"] - planted,
            "stratified_minus_generator": stratified["value"] - planted,
        },
        "independence": {
            "computational": (
                "Supported by construction: a different integrated quantity, no shared "
                "code path with the evaluated method, and no read of its output."
            ),
            "authorship": (
                "Not supported. The generator, the method and this derivation were "
                "written in one session by one agent, so a shared conceptual error "
                "about the estimand would not be caught by their agreement."
            ),
        },
        "sources": {
            key: value for key, value in read_design("parameters.yaml")["sources"].items()
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    payload = report()
    if args.json:
        print(json.dumps(payload, indent=2))
        return 0
    balance, stratified = payload["mass_balance"], payload["stratified"]
    print("Independent reference derivations for the FEED contrast")
    print(f"  generator counterfactual : {payload['generator_counterfactual']:+.8f} g/L")
    print(f"  mass-balance route       : {balance['value']:+.8f} g/L "
          f"(delta {payload['agreement']['mass_balance_minus_generator']:+.2e})")
    print(f"  lineage-stratified route : {stratified['value']:+.8f} g/L "
          f"(delta {payload['agreement']['stratified_minus_generator']:+.2e})")
    print()
    print("  computational independence: supported by construction")
    print("  authorship independence   : NOT supported, see module docstring")
    return 0


if __name__ == "__main__":
    sys.exit(main())
