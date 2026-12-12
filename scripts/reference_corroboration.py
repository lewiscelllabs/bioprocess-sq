#!/usr/bin/env python3
"""Corroboration checks for the #204 prototype references.

#203 asks for references that independently operationalise the same estimand. An
earlier revision of this module claimed to provide that and cited an agreement of
2.3e-11 g/L as the evidence. **Both halves of that claim were wrong**, which is why the
module is now named for what it actually does.

The mass-balance route re-implements the *same recurrence* as the generator: the same
Monod availability, the same stress term, the same birth, death and productivity
expressions, with the same parameters. It differs only in accumulating secreted product
mass and dividing by recovered volume instead of reading the generator's titer
accumulator. So:

* at a matched integration step the two agree **bit-identically**, not to 2.3e-11; the
  2.3e-11 was float summation order in the per-run averaging;
* the figure was meaningless as corroboration anyway, because the reference's own
  discretisation uncertainty is 1.86e-05 g/L -- larger by a factor of about 8e5.

What this module provides, named honestly:

``mass_balance_contrast``
    A **mathematical consistency check**. Bounds arithmetic and bookkeeping error in
    the product balance. It cannot detect an error in the equations, because it shares
    them.

``stratified_contrast``
    A **statistical cross-check** on the committed analyst reads: the contrast as a
    lineage-stratified average of within-stratum differences rather than a difference
    of marginal means. Under balanced randomization these estimate the same quantity,
    and they diverge if the design is unbalanced on lineage, so it is a useful check on
    the design. It is **not** a second noiseless oracle: it carries measurement error
    that the generator's counterfactual does not.

``discretisation_uncertainty``
    The reference value recomputed under step halving, which is the uncertainty that
    should be quoted alongside it and that the earlier revision omitted entirely.

No function here provides independent corroboration in the sense
``evaluation-common.schema.json`` defines: nothing determines the estimand without the
generating model's equations. Authorship independence is also absent -- generator,
method and checks were written in one session by one agent -- so a shared conceptual
error would survive all of them. Both facts are recorded on the reference itself.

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

from check_corpus_mechanisms import diagnostic as _diagnostic  # noqa: E402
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
    """The FEED contrast by the mass-balance route: a consistency check, not a second oracle."""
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
        "corroboration_kind": "mathematical_consistency_check",
        "shares_generating_equations": True,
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
        "corroboration_kind": "statistical_cross_check",
        "shares_generating_equations": False,
        "value": value,
        "strata": {lineage: sorted(arms) for lineage, arms in sorted(strata.items())},
        "note": (
            "Computed from the noisy analyst reads, so it carries measurement error "
            "that the generator's counterfactual does not. A statistical cross-check on "
            "lineage balance, not a second noiseless oracle, and not a determination "
            "independent of the generating model."
        ),
    }


def discretisation_uncertainty(steps: tuple[int, ...] = (1, 2, 4, 8)) -> dict:
    """Recompute the reference contrast under step halving.

    This is the uncertainty that belongs next to the reference value and that the
    earlier revision omitted. If the two routes agreed only because they share one
    recurrence, then the spread across integration steps is the honest statement of how
    well the value is determined -- and it is far larger than any cross-route agreement.
    """
    protocol = load_protocol()
    values = {}
    for divisor in steps:
        effects = []
        for run in csv.DictReader(
            (PROTOTYPE / "analyst/feed-runs.csv").open(newline="", encoding="utf-8")
        ):
            scale = protocol["links"]["lineage"]["lineages"][run["lineage"]]["qp_scale"]
            under = {}
            for arm, settings in protocol["studies"]["FEED"]["arms"].items():
                p = parameters()
                p["step_hours"] = p["step_hours"] / divisor
                p["qp_ceiling"] = p["qp_ceiling"] * scale
                under[arm] = _diagnostic(p, feed_hour=settings["feed_hour"], stress_floor=0.0)[
                    "harvest_titer_g_l"
                ]
            effects.append(under["early"] - under["late"])
        values[round(protocol_step(protocol) / divisor, 6)] = float(np.mean(effects))

    ordered = [values[k] for k in sorted(values, reverse=True)]
    magnitude = abs(ordered[0] - ordered[-1])
    return {
        "values_by_step_hours": values,
        "magnitude": magnitude,
        "units": "g/L",
        "method": "step halving over the generator's integration step",
        "note": (
            "The value has not converged at the step the fixture uses, so digits beyond "
            "this magnitude are not meaningful."
        ),
    }


def protocol_step(protocol: dict) -> float:
    return float(parameters()["step_hours"])


def report() -> dict:
    protocol = load_protocol()
    balance = mass_balance_contrast(protocol)
    stratified = stratified_contrast()
    planted = yaml.safe_load(
        (PROTOTYPE / "oracle/planted-truth.yaml").read_text(encoding="utf-8")
    )["planted"]["feed_effect"]["average_treatment_effect_g_l"]
    numerical = discretisation_uncertainty()
    return {
        "mass_balance": balance,
        "stratified": stratified,
        "discretisation_uncertainty": numerical,
        "generator_counterfactual": planted,
        "agreement": {
            "mass_balance_minus_generator": balance["value"] - planted,
            "stratified_minus_generator": stratified["value"] - planted,
        },
        "independence": {
            "computational": (
                "Supported for the comparison against the evaluated method: no shared "
                "code path with it and no read of its output."
            ),
            "from_generating_model": (
                "Not supported. The mass-balance route re-expresses the generator's own "
                "recurrence, so it agrees bit-identically at matched step and cannot "
                "detect an error in the equations. It is a mathematical consistency "
                "check, not independent corroboration."
            ),
            "authorship": (
                "Not supported. The generator, the method and these checks were written "
                "in one session by one agent, so a shared conceptual error about the "
                "estimand would survive all of them."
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
    print("Corroboration checks for the FEED contrast reference")
    print(f"  generator counterfactual : {payload['generator_counterfactual']:+.8f} g/L")
    print(f"  mass-balance route       : {balance['value']:+.8f} g/L "
          f"(delta {payload['agreement']['mass_balance_minus_generator']:+.2e}, which is "
          "rounding in the recorded value and summation order, not corroboration)")
    print(f"  lineage-stratified route : {stratified['value']:+.8f} g/L "
          f"(delta {payload['agreement']['stratified_minus_generator']:+.2e}, measurement error)")
    print()
    numerical = payload["discretisation_uncertainty"]
    print(f"  discretisation uncertainty : {numerical['magnitude']:.2e} g/L "
          f"({100 * numerical['magnitude'] / payload['generator_counterfactual']:.1f}% of the effect)")
    for step in sorted(numerical["values_by_step_hours"], reverse=True):
        print(f"    step {step:>7} h -> {numerical['values_by_step_hours'][step]:+.8f}")
    print()
    print("  mass-balance route      : mathematical consistency check (shares the equations)")
    print("  lineage-stratified route: statistical cross-check on the analyst reads")
    print("  independent corroboration: NONE -- see the module docstring")
    return 0


if __name__ == "__main__":
    sys.exit(main())
