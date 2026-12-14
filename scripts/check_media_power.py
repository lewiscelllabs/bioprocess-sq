"""Repeated synthetic trials of #206, independent of the displayed fixture seed."""
from concurrent.futures import ProcessPoolExecutor
from math import sqrt
from statistics import mean, stdev

from generate_media_feeding import (WEIGHTS, entity_document, key, kinetic_parameters,
                                    make_design, record_observations, simulated_block)

# Two-sided t(.975, n-1) for independent preparation-block differences.
CRITICAL = {8: 2.364624, 24: 2.068658, 48: 2.011741}
TRIALS = range(10000, 10128)


def trial(seed):
    recipes, design = make_design()
    kinetics = kinetic_parameters()
    tables = entity_document()["tables"]
    result = {}
    for cohort in ("schedule", "sham"):
        differences = []
        for i in range(max(CRITICAL)):
            block = key(seed, "PB", cohort, i)
            difference = 0
            for arm, run, _, _, _, _, trace in simulated_block(
                    seed, cohort, block, design[cohort], recipes, kinetics):
                reads, *_ = record_observations(tables, run, f"{cohort}-{arm.name}", block, trace, seed)
                difference += WEIGHTS[cohort][arm.name] * reads[max(reads)]["titer"]
            differences.append(difference)
            n = len(differences)
            if n in CRITICAL:
                t = mean(differences) * sqrt(n) / stdev(differences)
                result[cohort, n] = (abs(t) if cohort == "sham" else t) > CRITICAL[n]
    return result


if __name__ == "__main__":
    with ProcessPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(trial, TRIALS))
    for key_pair in results[0]:
        print(*key_pair, sum(row[key_pair] for row in results), "of", len(results))
