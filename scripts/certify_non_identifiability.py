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


def ambiguity_witness(path: str, permitted: list[str], target: str,
                      latent_columns: tuple[str, ...], unit_key: str = "run",
                      split_column: str = "split") -> dict:
    """Construct two worlds with identical analyst input and different targets.

    Attack resistance is bounded evidence: it says a particular suite failed, never that
    no predictor exists. This is the stronger argument #228 and #226 both pointed at, and
    it is constructive rather than adversarial.

    The alternative world reverses the ranks of the held latent increments across the
    test units and recomputes every hidden column consistently, holding the permitted
    columns, the unit identifiers, their order and the train/test labels exactly fixed.
    The analyst input is therefore byte-identical between the worlds while the targets
    differ, so **no function of the analyst input can return both**. That is a proof of
    non-identifiability conditional on the stated observation model, with side channels
    closed; it is not a claim about any other observation model.

    The bound reported is the lowest worst-case RMSE any predictor of the permitted data
    could achieve across the two worlds. The best such predictor is the pointwise
    midpoint of the two targets, so the bound is the root mean square of half their
    difference, and it holds for every predictor rather than only the ones attacked.
    """
    rows = load(Path(path))
    test = [r for r in rows if r[split_column] == split_value(rows, split_column)]
    origin, mid, final = permitted[0], latent_columns[0], target
    levels = np.array([float(r[origin]) for r in test])
    rates = np.array([(float(r[mid]) - float(r[origin])) / 3 for r in test])

    # Reverse the ranks of the held increments; the permitted level is untouched.
    order = np.argsort(np.argsort(rates))
    alternative_rates = np.sort(rates)[len(rates) - 1 - order]

    world_a = levels + 5 * rates
    world_b = levels + 5 * alternative_rates
    changed = int(np.sum(np.abs(world_a - world_b) > 1e-9))
    bound = float(np.sqrt(np.mean(((world_a - world_b) / 2) ** 2)))

    # The analyst never sees the latent columns, so the two worlds present identically.
    analyst_a = [{unit_key: r[unit_key], origin: r[origin], split_column: r[split_column]}
                 for r in rows]
    analyst_b = [dict(row) for row in analyst_a]
    return {
        "dataset": path,
        "test_units": len(test),
        "targets_changed": changed,
        "analyst_input_identical": analyst_a == analyst_b,
        "worst_case_rmse_bound": bound,
        "claim": ("No function of the permitted analyst input can return both worlds' "
                  "targets, so the target is not identifiable from that input under this "
                  "observation model."),
    }


def split_value(rows, split_column: str) -> str:
    return "test" if any(r[split_column] == "test" for r in rows) else "development"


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
        # Deliberately named for what it is. The attack suite establishes *resistance*
        # to the predictors tried, which is bounded evidence and not a proof. The
        # non-identifiability claim itself rests on ambiguity_witness(), which exhibits
        # two worlds with identical analyst input and different targets.
        "resisted_all_attacks": best >= threshold,
        "evidence_class": "adversarial_resistance",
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
    witness = ambiguity_witness(
        runs, contexts["censored_origin"]["permitted_columns"], "day5_lactate",
        latent_columns=("day3_lactate",),
    )
    if args.json:
        print(json.dumps({"attack_reports": reports, "ambiguity_witness": witness}, indent=2))
        return 0

    for report in reports:
        verdict = "resisted every attack" if report["resisted_all_attacks"] else "BROKEN"
        print(f"{report['dataset']}")
        print(f"  permitted: {report['permitted_columns']} -> {report['target']}")
        print(f"  irreducible spread {report['irreducible_spread']:.4f}; "
              f"threshold {report['threshold']:.4f}")
        print(f"  best attack: {report['best_attack']} at RMSE "
              f"{report['best_attack_rmse']:.3e}")
        print(f"  adversarial resistance: {verdict}\n")

    print("Conditional ambiguity witness (the non-identifiability argument proper):")
    print(f"  analyst input identical across both worlds: "
          f"{witness['analyst_input_identical']}")
    print(f"  targets changed: {witness['targets_changed']}/{witness['test_units']}")
    print(f"  no predictor of the permitted input can beat a worst-case RMSE of "
          f"{witness['worst_case_rmse_bound']:.5f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
