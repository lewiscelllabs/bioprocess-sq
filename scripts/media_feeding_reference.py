"""Reference calculations for #206. This module does not run an evaluated method."""
from collections import defaultdict
from itertools import product
from math import isclose
from random import Random
from statistics import mean, quantiles

from media_feeding_design import VIABILITY_FLOOR, feasible_mixture


def block_estimate(values, *, seed):
    """Percentile interval resampling complete independent blocks."""
    samples = Random(seed)
    draws = [mean(samples.choices(values, k=len(values))) for _ in range(2000)]
    lo, hi = quantiles(draws, n=40, method="inclusive")[0::38]
    return {"estimate": mean(values), "interval_95": [lo, hi], "independent_blocks": len(values)}


def contrast(outcomes, cohort, weights, seed, *, feature="titer"):
    by_block = defaultdict(dict)
    for row in outcomes:
        if row["cohort"] == cohort:
            by_block[row["block"]][row["arm"]] = row
    effects = [sum(weight * rows[arm][feature] for arm, weight in weights.items())
               for rows in by_block.values()]
    return block_estimate(effects, seed=seed)


def finite_grid(rows, arms, minimum=VIABILITY_FLOOR):
    """Exhaustively enumerate feasible candidates, co-optima and a titer/cost frontier."""
    candidates = {}
    for name, arm in arms.items():
        estimates = [row for row in rows if row["arm"] == name]
        if not estimates or not feasible_mixture(arm.mixture):
            continue
        # The cost is synthetic, with a fixed basis across all blocks.
        a, b, c = arm.mixture
        candidates[name] = {
            "cost_index": a + 2 * b + 3 * c,
            **{key: mean(row[key] for row in estimates) for key in ("titer", "qp", "viability")},
            "independent_blocks": len(estimates),
        }
    feasible = {key: x for key, x in candidates.items() if x["viability"] >= minimum}
    best = max((x["qp"] for x in feasible.values()), default=None)
    winners = [key for key, x in feasible.items() if isclose(x["qp"], best, abs_tol=1e-9, rel_tol=0)]
    dominated = set()
    for (_, left), (b, right) in product(feasible.items(), repeat=2):
        if (left["cost_index"] <= right["cost_index"] and left["titer"] >= right["titer"]
                and (left["cost_index"] < right["cost_index"] or left["titer"] > right["titer"])):
            dominated.add(b)
    return {"candidates": candidates, "feasible": sorted(feasible), "best_qp": winners,
            "titer_cost_pareto": sorted(feasible.keys() - dominated),
            "disposition": "feasible" if feasible else "no_feasible_candidate"}


def mixture_reference(observed, clean, arms, seed):
    development = [row for row in observed if row["split"] == "development"]
    confirmed = [row for row in observed if row["split"] == "confirmation"]
    target_rows = [row for row in clean if row["split"] == "confirmation"]
    selection = finite_grid(development, arms)
    incumbent = "mix-2-3"
    shortlist = sorted({incumbent, *selection["best_qp"], *selection["titer_cost_pareto"]})
    confirmation = finite_grid(confirmed, {arm: arms[arm] for arm in shortlist})
    incumbent_qp = {r["block"]: r["qp"] for r in confirmed if r["arm"] == incumbent}
    uncertainty = {
        key: {
            **{endpoint: block_estimate([r[endpoint] for r in confirmed if r["arm"] == key], seed=seed)
               for endpoint in ("titer", "qp", "viability")},
            "qp_minus_incumbent": block_estimate(
                [r["qp"] - incumbent_qp[r["block"]] for r in confirmed if r["arm"] == key], seed=seed),
        }
        for key in confirmation["candidates"]
    }
    return {"incumbent": incumbent, "shortlist": shortlist, "selection": selection, "confirmation": confirmation,
            "confirmation_uncertainty": uncertainty,
            "simulated_confirmation_grid": finite_grid(target_rows, arms)}
