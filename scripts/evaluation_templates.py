"""Template implementations: the methods under evaluation.

Each function here is the method, not the scorer. It receives an
:class:`~evaluation_contract.AnalystBundle` and nothing else, so it cannot read the
binding, the acceptance threshold, the reference value or the withheld targets. The
separation is structural: there is no parameter through which scoring information
could arrive.

A method reports its own training-fit diagnostic but does not decide whether the
result is admissible. The runner compares that diagnostic against the scorer-only
precision requirement and decides between a point answer and an insufficient-evidence
outcome. Keeping the threshold out of the method is what stops a method from tuning to
the acceptance criterion.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from evaluation_contract import AnalystBundle


@dataclass(frozen=True)
class MethodResult:
    """What a method returns.

    predictions: one value per test unit, keyed by unit id.
    training_residual_rmse: the method's own in-sample residual RMSE, computed from
        analyst-visible training data only. It is a statement about how well the
        permitted predictors determine the target, which the runner then judges
        against the precision the evaluation requires.
    """

    predictions: dict[str, float]
    training_residual_rmse: float
    note: str = ""


def _design(rows, columns, unit_key) -> tuple[np.ndarray, list[str]]:
    units = [str(row[unit_key]) for row in rows]
    matrix = np.column_stack(
        [np.ones(len(rows))] + [np.array([float(row[c]) for row in rows]) for c in columns]
    )
    return matrix, units


def linear_forecast(bundle: AnalystBundle) -> MethodResult:
    """Ordinary least squares from permitted origin-time observations to the target.

    Fits on training units only and scores the test units. The in-sample residual RMSE
    is reported so the runner can tell an exactly determined target from one the
    permitted predictors leave undetermined.
    """
    training = bundle.training_rows()
    if not training:
        raise ValueError(f"{bundle.instance}/{bundle.context}: no training rows")

    train_x, _ = _design(training, bundle.predictor_columns, bundle.unit_key)
    train_y = np.array([float(row[bundle.target_column]) for row in training])
    coefficients, *_ = np.linalg.lstsq(train_x, train_y, rcond=None)

    fitted = train_x @ coefficients
    training_residual_rmse = float(np.sqrt(np.mean((fitted - train_y) ** 2)))

    test_rows = bundle.test_features()
    if not test_rows:
        raise ValueError(f"{bundle.instance}/{bundle.context}: no test rows")
    test_x, test_units = _design(test_rows, bundle.predictor_columns, bundle.unit_key)
    predicted = test_x @ coefficients

    return MethodResult(
        predictions={unit: float(value) for unit, value in zip(test_units, predicted)},
        training_residual_rmse=training_residual_rmse,
        note=f"OLS on {len(bundle.predictor_columns)} predictor(s) over {len(training)} training units",
    )


IMPLEMENTATIONS = {
    "scripts.evaluation_templates.linear_forecast": linear_forecast,
}
