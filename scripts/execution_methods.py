"""Analyst-side methods. Only the projected bundle crosses the worker boundary."""
from collections import defaultdict

import numpy as np


def paired_interval(bundle):
    from evaluation_templates import MethodResult

    left, right = bundle.columns["paired_columns"]
    differences = np.array([float(r[left]) - float(r[right]) for r in bundle.train])
    rng = np.random.default_rng(bundle.options["seed"])
    draws = rng.choice(differences, (bundle.options["draws"], len(differences))).mean(axis=1)
    bounds = np.quantile(draws, [0.025, 0.975])
    return MethodResult({}, 0.0, float(differences.mean()), interval=tuple(bounds.tolist()))


def enriched_group(bundle):
    from evaluation_templates import MethodResult

    group, endpoint = bundle.columns["group_endpoint"]
    failures = defaultdict(list)
    for row in bundle.train:
        failures[row[group]].append(float(row[endpoint]) > bundle.options["cutoff"])
    labels = sorted(failures)
    # The 0.3.0 scalar oracle encodes the category by lexical position.
    winner = max(labels, key=lambda label: np.mean(failures[label]))
    return MethodResult({}, 0.0, labels.index(winner), note=winner)


def constrained_maximum(bundle):
    from evaluation_templates import MethodResult

    dose, *outcomes = bundle.columns["decision_columns"]
    upper, *lower = bundle.options["limits"]
    eligible = defaultdict(list)
    for row in bundle.train:
        values = [float(row[key]) for key in outcomes]
        eligible[float(row[dose])].append(
            values[0] <= upper and all(x >= y for x, y in zip(values[1:], lower, strict=True))
        )
    feasible = [x for x, flags in eligible.items() if all(flags)]
    if not feasible:
        return MethodResult({}, 0.0, abstained=True, abstention_reason="No feasible tested level")
    return MethodResult({}, 0.0, max(feasible))


def transfer_contrast(bundle):
    from evaluation_templates import MethodResult

    stratum, arm, endpoint = bundle.columns["contrast_columns"]
    cells = defaultdict(list)
    for row in bundle.train:
        cells[row[stratum], row[arm]].append(float(row[endpoint]))
    source, target = bundle.options["strata"]
    control, treated = bundle.options["arms"]

    def contrast(scale):
        return np.mean(cells[scale, treated]) - np.mean(cells[scale, control])

    return MethodResult({}, 0.0, float(contrast(target) - contrast(source)))


def ridge_prediction(bundle):
    from evaluation_templates import MethodResult

    def features(rows):
        return np.array([[float(r[c]) for c in bundle.columns["predictor_columns"]] for r in rows])

    x = features(bundle.train)
    y = np.array([float(r[bundle.target_column]) for r in bundle.train])
    center, spread = x.mean(axis=0), x.std(axis=0)
    if (spread == 0).any():
        return MethodResult({}, 0.0, abstained=True, abstention_reason="Constant predictor")
    z = (x - center) / spread
    penalty = bundle.options["penalty"] * np.eye(z.shape[1])
    weights = np.linalg.solve(z.T @ z + penalty, z.T @ (y - y.mean()))
    predictions = (features(bundle.test) - center) / spread @ weights + y.mean()
    residual = np.sqrt(np.mean((z @ weights + y.mean() - y) ** 2))
    return MethodResult(
        {row[bundle.unit_key]: float(v) for row, v in zip(bundle.test, predictions, strict=True)},
        float(residual), coefficients=weights.tolist(),
    )
