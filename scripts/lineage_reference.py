"""Model-conditional analytical consistency route for #207. Consumes plans, never the simulated trajectories or analyst assays."""
from __future__ import annotations

from collections import Counter
from math import sqrt

if __package__:
    from .lineage_genetics import ClonePlan, rng_for
else:
    from lineage_genetics import ClonePlan, rng_for


def wilson(successes: int, count: int) -> list[float]:
    """Marginal nominal 95% interval for a single genotype fraction."""
    proportion = successes / count
    z = 1.959963984540054
    correction = z**2 / count
    middle = (proportion + correction / 2) / (1 + correction)
    radius = z * sqrt(proportion * (1 - proportion) / count + correction / (4 * count)) / (1 + correction)
    return [max(0.0, middle - radius), min(1.0, middle + radius)]


def analytical_reference(plan: ClonePlan, passages: list[int], config: dict, seed: int) -> dict:
    original, *descendants = plan.genotypes
    result = {}
    for passage in passages:
        elapsed = passage - passages[0]
        ancestral_weight = (1 - plan.initial_replacement) * plan.retention**elapsed
        replacement_weight = 1.0 - ancestral_weight
        dosage = ancestral_weight * original.copies_per_cell
        half = config["copy_half_saturation"]
        responses = {g.feature_id: 1.0 - half / (half + g.copies_per_cell) for g in plan.genotypes}
        expression = ancestral_weight * responses[original.feature_id]
        weights = {original.feature_id: ancestral_weight}
        if descendants:
            dosage += replacement_weight * sum(g.copies_per_cell for g in descendants) / len(descendants)
            expression += replacement_weight * sum(responses[g.feature_id] for g in descendants) / len(descendants)
            weights.update({g.feature_id: replacement_weight / len(descendants) for g in descendants})
        sample_size = config["reference_sample_cells"]
        counts = Counter(rng_for(seed, plan.clone_id, str(passage), "verification-count").choices(
            list(weights), weights=list(weights.values()), k=sample_size,
        ))
        capacity = plan.efficiency * expression
        result[passage] = {
            "fractions": weights, "bulk_copies_per_cell": dosage, "expression_capacity": capacity,
            "qp_pg_cell_h": config["qp_ceiling_pg_cell_h"] * capacity,
            "verification_sample": {
                "cells": sample_size, "counts": {key: counts[key] for key in weights},
                "fraction_intervals": {key: wilson(counts[key], sample_size) for key in weights},
            },
        }
    early, late = result[passages[0]], result[passages[-1]]
    relative_loss = 1 - late["qp_pg_cell_h"] / early["qp_pg_cell_h"]
    return {
        "target": "standardized capacity-derived qP loss",
        "qp_loss_fraction": relative_loss,
        "decline_label": relative_loss >= config["qp_loss_fraction"],
        "regime": plan.regime, "transition": "bank-serial-expansion",
        "genotype_copies": {g.feature_id: g.copies_per_cell for g in plan.genotypes},
        "by_passage": result,
        "late_minus_early": {
            key: late[key] - early[key]
            for key in ("bulk_copies_per_cell", "expression_capacity", "qp_pg_cell_h")
        },
    }
