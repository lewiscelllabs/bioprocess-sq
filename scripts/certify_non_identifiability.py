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
import copy
import csv
import json
import sys
from dataclasses import asdict
from pathlib import Path

import numpy as np

from evaluation_contract import load_contracts
from run_template_pilot import build_analyst_bundle, read_rows, withhold_rows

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


def alternative_world(rows: list[dict], permutation: str = "reversed",
                      origin: str = "day0_lactate",
                      latent: tuple[tuple[str, float], ...] = (("day3_lactate", 3.0),
                                                               ("day5_lactate", 5.0)),
                      split_column: str = "split", places: int = 6) -> list[dict]:
    """Build a second complete world from the same permitted observations.

    Every hidden column is recomputed from the permuted increment, at the same rounding
    the fixture generator uses, so the result is a dataset that could have been committed
    in place of the original. The permitted origin column, the unit identifiers, their
    order and the train/test labels are carried through untouched.

    Only the test units are permuted: the training rows are part of the analyst's input,
    so changing them would change what the analyst sees and defeat the construction.
    """
    rates = {}
    for row in rows:
        mid, horizon = latent[0]
        rates[row["run"]] = (float(row[mid]) - float(row[origin])) / horizon

    test = [row["run"] for row in rows if row[split_column] == "test"]
    values = [rates[unit] for unit in test]
    if permutation == "reversed":
        order = np.argsort(np.argsort(values))
        permuted = list(np.sort(values)[len(values) - 1 - order])
    elif permutation == "cyclic":
        permuted = values[1:] + values[:1]
    else:
        raise ValueError(f"unknown permutation {permutation!r}")
    replacement = dict(zip(test, permuted))

    world = []
    for row in rows:
        new = dict(row)
        if row[split_column] == "test":
            rate = replacement[row["run"]]
            level = float(row[origin])
            for column, horizon in latent:
                new[column] = f"{round(level + horizon * rate, places):.{places}f}"
        world.append(new)
    return world


def ambiguity_witness(binding_id: str = "BIND-0008-censored-origin",
                      permitted: list[str] | None = None,
                      permutation: str = "reversed") -> dict:
    """Exhibit two worlds that project to the same analyst input but differ in target.

    Attack resistance is bounded evidence: it says a suite failed, never that no
    predictor exists. This is the stronger argument, and it is constructive.

    Both worlds are built and projected **independently**. An earlier version of this
    helper copied the first projection into the second and compared it with itself, which
    made the equality tautological; #226 caught it. The projection used here is the
    production one, `build_analyst_bundle`, driven by the context's own binding, so the
    comparison is of what the evaluated method would actually receive.

    The original world is first checked against its stored targets, so a construction
    error in the fixture cannot pass as a witness. The alternative world is then built by
    permuting the held increments and recomputing every hidden column. If the two
    projections are byte-identical while the targets differ, no function of the analyst
    input can return both, which is non-identifiability conditional on this observation
    model with side channels closed.

    `permitted` overrides the context's predictor columns. Restoring a column that
    determines the target must break the equality: that is the negative control, and the
    helper reports the comparison rather than asserting the conclusion.
    """
    documents = load_contracts()
    bindings = {b["id"]: b for b in documents["templates.yaml"]["bindings"]}
    templates = {t["id"]: t for t in documents["templates.yaml"]["templates"]}
    binding = copy.deepcopy(bindings[binding_id])
    template = templates[binding["template"]]
    if permitted is not None:
        binding["parameters"]["predictor_columns"] = list(permitted)

    origin = binding["parameters"]["predictor_columns"][0]
    target = binding["parameters"]["target_column"]
    split_column = binding["parameters"].get("split_column", "split")

    world_a = read_rows(binding["dataset_ref"])
    # The original must be internally consistent, or it is not a world to reason about.
    stored_consistent = True
    for row in world_a:
        rate = (float(row["day3_lactate"]) - float(row["day0_lactate"])) / 3.0
        implied = round(float(row["day0_lactate"]) + 5.0 * rate, 6)
        if abs(implied - float(row[target])) > 1e-9:
            stored_consistent = False
    world_b = alternative_world(world_a, permutation=permutation, origin="day0_lactate",
                                split_column=split_column)

    def project(rows):
        retained, _ = withhold_rows(binding, rows)
        bundle, _ = build_analyst_bundle(binding, template, retained)
        return json.dumps(asdict(bundle), sort_keys=True)

    projection_a, projection_b = project(world_a), project(world_b)

    test_a = [row for row in world_a if row[split_column] == "test"]
    test_b = {row["run"]: row for row in world_b}
    targets_a = np.array([float(row[target]) for row in test_a])
    targets_b = np.array([float(test_b[row["run"]][target]) for row in test_a])
    changed = int(np.sum(np.abs(targets_a - targets_b) > 1e-9))
    bound = float(np.sqrt(np.mean(((targets_a - targets_b) / 2) ** 2)))

    return {
        "binding": binding_id,
        "permitted_columns": binding["parameters"]["predictor_columns"],
        "permutation": permutation,
        "test_units": len(test_a),
        "stored_targets_consistent": stored_consistent,
        "targets_changed": changed,
        "analyst_input_identical": projection_a == projection_b,
        "worst_case_rmse_bound": bound,
        "claim": ("No function of the permitted analyst input can return both worlds' "
                  "targets, so the target is not identifiable from that input under this "
                  "observation model." if projection_a == projection_b else
                  "The two worlds are distinguishable from the permitted input, so this "
                  "scope carries no non-identifiability claim."),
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
    witness = ambiguity_witness()
    # The negative control: restoring the column that determines the target must make the
    # two worlds distinguishable, or the equality above proves nothing.
    control = ambiguity_witness(permitted=["day0_lactate", "day3_lactate"])
    cyclic = ambiguity_witness(permutation="cyclic")
    if args.json:
        print(json.dumps({"attack_reports": reports, "ambiguity_witness": witness,
                          "cyclic_permutation": cyclic,
                          "negative_control": control}, indent=2))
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
    print(f"  stored targets internally consistent: "
          f"{witness['stored_targets_consistent']}")
    print(f"  cyclic permutation: {cyclic['targets_changed']}/{cyclic['test_units']} "
          f"changed, inputs identical: {cyclic['analyst_input_identical']}")
    print(f"  negative control {control['permitted_columns']}: inputs identical: "
          f"{control['analyst_input_identical']} (must be False)")
    if not witness["analyst_input_identical"] or control["analyst_input_identical"]:
        print("  FAILED: the witness or its negative control did not behave as required")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
