#!/usr/bin/env python3
"""Attack a non-identifiability claim instead of asserting it.

#233 found that the censored-origin control was recoverable from the permitted
observation alone to 2.8e-16, via a train-only lookup: the day-0 level was an injective
function of the run index and the accumulation rate was periodic in the same index, so
the rate was a deterministic function of day 0. The control had never been a control,
and nothing in the contract would have noticed, because the claim was asserted in prose
and checked by no one.

This module tries to break the claim. A context is certified non-identifiable only if
every attack fails to beat the irreducible spread by a declared margin. The attacks are
train-only, use solely the permitted analyst columns, and are deliberately crude --
crudeness is the point, since the defect #233 found was recoverable by a lookup table:

* constant and training-mean predictors, as the floor;
* ordinary least squares on the permitted columns;
* polynomial fits up to degree five, for smooth structure;
* nearest neighbour on the permitted columns, for memorisation;
* periodic lookups on the quantised permitted column for every modulus from 2 to 12,
  which is the attack that broke the previous control;
* lookups keyed on the run identifier's trailing digits, in case the identifier itself
  carries the answer.

Usage:
    python scripts/certify_non_identifiability.py
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]

# An attack must leave a test RMSE at least this share of the irreducible spread for the
# claim to stand. A smaller number would let a near-perfect predictor pass.
MARGIN = 0.5


def load(path: Path) -> list[dict]:
    with (ROOT / path).open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def rmse(predicted: np.ndarray, truth: np.ndarray) -> float:
    return float(np.sqrt(np.mean((predicted - truth) ** 2)))


def attacks(train: list[dict], test: list[dict], permitted: list[str], target: str,
            unit_key: str) -> dict[str, float]:
    train_y = np.array([float(r[target]) for r in train])
    test_y = np.array([float(r[target]) for r in test])
    train_x = np.array([[float(r[c]) for c in permitted] for r in train])
    test_x = np.array([[float(r[c]) for c in permitted] for r in test])

    results: dict[str, float] = {}
    results["training_mean"] = rmse(np.full(len(test_y), train_y.mean()), test_y)

    design = np.column_stack([np.ones(len(train_x)), train_x])
    coefficients, *_ = np.linalg.lstsq(design, train_y, rcond=None)
    results["ols"] = rmse(
        np.column_stack([np.ones(len(test_x)), test_x]) @ coefficients, test_y
    )

    # Polynomial structure in the first permitted column.
    for degree in range(2, 6):
        try:
            fit = np.polyfit(train_x[:, 0], train_y, degree)
        except Exception:  # pragma: no cover - degenerate design
            continue
        results[f"poly{degree}"] = rmse(np.polyval(fit, test_x[:, 0]), test_y)

    # Nearest neighbour: pure memorisation of the permitted columns.
    distances = np.linalg.norm(test_x[:, None, :] - train_x[None, :, :], axis=2)
    results["nearest_neighbour"] = rmse(train_y[np.argmin(distances, axis=1)], test_y)

    # Periodic lookup on the quantised permitted column. This is the attack that broke
    # the previous control, so it is tried across many moduli and quantisation steps.
    for step in (0.1, 0.05, 1.0):
        quantised_train = np.round(train_x[:, 0] / step).astype(int)
        quantised_test = np.round(test_x[:, 0] / step).astype(int)
        for modulus in range(2, 13):
            table: dict[int, list[float]] = {}
            for key, value in zip(quantised_train % modulus, train_y - train_x[:, 0]):
                table.setdefault(int(key), []).append(float(value))
            means = {k: float(np.mean(v)) for k, v in table.items()}
            if len(means) < 2:
                continue
            fallback = float(np.mean(list(means.values())))
            predicted = np.array([
                base + means.get(int(key), fallback)
                for base, key in zip(test_x[:, 0], quantised_test % modulus)
            ])
            results[f"periodic_step{step}_mod{modulus}"] = rmse(predicted, test_y)

    # Lookup keyed on the identifier itself.
    for digits in (1, 2):
        table = {}
        for row, value in zip(train, train_y):
            key = str(row[unit_key])[-digits:]
            table.setdefault(key, []).append(float(value))
        means = {k: float(np.mean(v)) for k, v in table.items()}
        if len(means) >= 2:
            fallback = float(np.mean(list(means.values())))
            predicted = np.array([
                means.get(str(row[unit_key])[-digits:], fallback) for row in test
            ])
            results[f"identifier_lookup_{digits}"] = rmse(predicted, test_y)
    return results


def certify(path: str, permitted: list[str], target: str, unit_key: str = "run",
            split_column: str = "split", irreducible: float | None = None) -> dict:
    """Certify, or refuse to certify, a non-identifiability claim.

    The floor is the spread of the target **conditional on the permitted columns**, not
    its marginal spread. Comparing against the marginal spread would certify a context
    where the permitted data already explains most of the variation, which is the
    opposite of the property being claimed. The fixture's manifest declares the floor,
    since the generator knows the construction and the certificate must not infer it
    from the same data it is attacking.
    """
    rows = load(Path(path))
    train = [r for r in rows if r[split_column] == "train"]
    test = [r for r in rows if r[split_column] == "test"]
    if irreducible is None:
        irreducible = float(np.std([float(r[target]) for r in test]))

    results = attacks(train, test, permitted, target, unit_key)
    best_name = min(results, key=results.get)
    best = results[best_name]
    threshold = MARGIN * irreducible
    return {
        "dataset": path,
        "permitted_columns": permitted,
        "target": target,
        "irreducible_spread": irreducible,
        "threshold": threshold,
        "best_attack": best_name,
        "best_attack_rmse": best,
        "certified_non_identifiable": best >= threshold,
        "attacks": results,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()

    import yaml
    fixture = ROOT / "benchmarks/evaluation/fixtures/censored-forecast"
    contexts = yaml.safe_load((fixture / "manifest.yaml").read_text())["contexts"]
    runs = "benchmarks/evaluation/fixtures/censored-forecast/runs.csv"
    cases = [
        # The replacement control: day 0 alone must not determine day 5.
        (runs, contexts["censored_origin"]["permitted_columns"], "day5_lactate",
         contexts["censored_origin"]["irreducible_spread"]),
        # Positive control on the certificate: with day 3 also permitted the same
        # fixture is identifiable, so a certificate that passed this would be worthless.
        (runs, contexts["identifiable"]["permitted_columns"], "day5_lactate", None),
        # The fixture #233 broke, kept as a regression witness. Its declared floor is
        # the marginal spread, which is generous to the attacker and still broken.
        ("synthetic/generated/SQI-0008.csv", ["day0_lactate"], "day5_lactate", None),
    ]
    reports = [
        certify(path, permitted, target, irreducible=floor)
        for path, permitted, target, floor in cases
    ]
    if args.json:
        print(json.dumps(reports, indent=2))
        return 0

    for report in reports:
        verdict = "NOT IDENTIFIABLE" if report["certified_non_identifiable"] else "identifiable"
        print(f"{report['dataset']}")
        print(f"  permitted: {report['permitted_columns']} -> {report['target']}")
        print(f"  irreducible spread {report['irreducible_spread']:.4f}; "
              f"threshold {report['threshold']:.4f}")
        print(f"  best attack: {report['best_attack']} at RMSE "
              f"{report['best_attack_rmse']:.3e}")
        print(f"  verdict: {verdict}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
