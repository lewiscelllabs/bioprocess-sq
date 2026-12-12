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
import execution_methods


@dataclass(frozen=True)
class MethodResult:
    """What a method returns.

    predictions
        One value per test unit, keyed by unit id. Used by per-unit scoring; empty for
        a scalar estimand and when the method abstains.
    value
        A single estimate of a scalar estimand, such as a contrast, a slope or a
        summary statistic. Used by scalar scoring.
    interval
        A (low, high) interval estimate accompanying ``value``. Used by interval
        scoring, which also requires the interval to satisfy a width discipline so a
        trivially wide interval cannot pass.
    label
        A named answer for a categorical estimand, such as the root cause a diagnosis
        selects. Used by categorical scoring.
    evidence
        Analyst-visible intermediate quantities the method wants recorded, so a
        reviewer can see why it answered as it did. Never scored.
    training_residual_rmse
        The method's in-sample residual RMSE, from analyst-visible training data only.
        A **limited precision diagnostic**, not a test of identifiability: a large
        residual is consistent with a target the permitted predictors do not determine,
        but equally with a misspecified method or an estimand that is recoverable only
        at a coarser resolution. It supports no claim about the estimand on its own.
    abstained
        True when the method declines to answer on grounds it can evaluate from its own
        inputs. Distinct from the runner rejecting an answer for insufficient
        precision: abstention is the method's judgement, rejection is the evaluation's.
    """

    predictions: dict[str, float]
    training_residual_rmse: float
    value: float | None = None
    interval: tuple[float, float] | None = None
    label: str | None = None
    evidence: dict | None = None
    abstained: bool = False
    abstention_reason: str = ""
    note: str = ""
    coefficients: list[float] | None = None


def _design(rows, columns, unit_key) -> tuple[np.ndarray, list[str]]:
    units = [str(row[unit_key]) for row in rows]
    matrix = np.column_stack(
        [np.ones(len(rows))] + [np.array([float(row[c]) for row in rows]) for c in columns]
    )
    return matrix, units


# Share of the target's own spread that the in-sample residual may reach before the
# method declines to answer. Scale-free and computed from analyst-visible data only, so
# it is the method's own standard and not the evaluation's precision requirement.
ABSTENTION_RESIDUAL_SHARE = 0.25


def linear_forecast(bundle: AnalystBundle) -> MethodResult:
    """Ordinary least squares from permitted origin-time observations to the target.

    Fits on training units only and predicts the test units. Abstains when the
    in-sample residual is a large share of the target's own spread, which is a
    judgement the method can make from its own inputs: it says the permitted
    predictors account for little of the variation the question asks about. It is not a
    claim that the estimand is non-identifiable, and the method has no access to the
    precision the evaluation requires.
    """
    training = bundle.training_rows()
    if not training:
        raise ValueError(f"{bundle.instance}/{bundle.context}: no training rows")

    train_x, _ = _design(training, bundle.columns["predictor_columns"], bundle.unit_key)
    train_y = np.array([float(row[bundle.target_column]) for row in training])
    coefficients, *_ = np.linalg.lstsq(train_x, train_y, rcond=None)

    fitted = train_x @ coefficients
    training_residual_rmse = float(np.sqrt(np.mean((fitted - train_y) ** 2)))

    target_spread = float(np.std(train_y))
    if target_spread > 0 and training_residual_rmse > ABSTENTION_RESIDUAL_SHARE * target_spread:
        share = training_residual_rmse / target_spread
        return MethodResult(
            predictions={},
            training_residual_rmse=training_residual_rmse,
            abstained=True,
            abstention_reason=(
                f"in-sample residual is {share:.0%} of the target's own spread, so the "
                f"{len(bundle.columns['predictor_columns'])} permitted predictor(s) account for little "
                "of the variation this question asks about"
            ),
            note="abstained before predicting",
        )

    test_rows = bundle.test_features()
    if not test_rows:
        raise ValueError(f"{bundle.instance}/{bundle.context}: no test rows")
    test_x, test_units = _design(test_rows, bundle.columns["predictor_columns"], bundle.unit_key)
    predicted = test_x @ coefficients

    return MethodResult(
        predictions={unit: float(value) for unit, value in zip(test_units, predicted)},
        training_residual_rmse=training_residual_rmse,
        note=f"OLS on {len(bundle.columns['predictor_columns'])} predictor(s) over {len(training)} training units",
    )


def run_profile_summary(bundle: AnalystBundle) -> MethodResult:
    """A single scalar summary of one run's observed profile.

    Characterization. The statistic and the column come from configuration, so the same
    implementation answers a peak, a harvest-time value or a mean without code changes.
    There is no held-out unit and nothing is withheld, so no precision gate applies:
    the estimand is a property of the observed profile itself.
    """
    rows = bundle.training_rows()
    column = bundle.columns["summary_column"]
    statistic = bundle.options["statistic"]
    values = [float(row[column]) for row in rows]

    if statistic == "max":
        value = max(values)
    elif statistic == "min":
        value = min(values)
    elif statistic == "mean":
        value = float(np.mean(values))
    elif statistic == "value_at_flag":
        flag = bundle.columns["flag_column"]
        flagged = [row for row in rows if str(row[flag]).strip().lower() == "true"]
        if len(flagged) != 1:
            return MethodResult(
                predictions={},
                training_residual_rmse=0.0,
                abstained=True,
                abstention_reason=(
                    f"{len(flagged)} rows carry {flag}=true, so the row the question "
                    "refers to is not uniquely determined"
                ),
            )
        value = float(flagged[0][column])
    else:
        raise ValueError(f"unknown statistic {statistic!r}")

    return MethodResult(
        predictions={},
        value=value,
        training_residual_rmse=0.0,
        note=f"{statistic} of {column} over {len(rows)} observations",
    )


def paired_mean_bias(bundle: AnalystBundle) -> MethodResult:
    """Mean within-pair difference between two measurement routes.

    Comparison on paired units. The pairing is the unit of analysis, so the two columns
    are differenced within a row before averaging; averaging each column separately and
    subtracting would discard the pairing and misstate the uncertainty.
    """
    rows = bundle.training_rows()
    test_column, reference_column = bundle.columns["paired_columns"]
    differences = [float(row[test_column]) - float(row[reference_column]) for row in rows]
    return MethodResult(
        predictions={},
        value=float(np.mean(differences)),
        training_residual_rmse=float(np.std(differences)),
        note=f"mean of {len(differences)} within-pair differences "
             f"({test_column} minus {reference_column})",
    )


def dose_response_slope(bundle: AnalystBundle) -> MethodResult:
    """Ordinary least squares slope of a response on a controlled dose.

    Association. The estimand is the slope over all units, not a prediction for any
    one of them, so replicate scatter at each dose level does not bear on whether the
    slope is recovered: this template declares no precision gate.
    """
    rows = bundle.training_rows()
    dose_column, response_column = bundle.columns["dose_response_columns"]
    dose = np.array([float(row[dose_column]) for row in rows])
    response = np.array([float(row[response_column]) for row in rows])
    design = np.column_stack([np.ones(len(rows)), dose])
    coefficients, *_ = np.linalg.lstsq(design, response, rcond=None)
    residual = response - design @ coefficients
    return MethodResult(
        predictions={},
        value=float(coefficients[1]),
        training_residual_rmse=float(np.sqrt(np.mean(residual**2))),
        note=f"OLS slope of {response_column} on {dose_column} over {len(rows)} units",
    )


# Student t two-sided 97.5% quantiles by degrees of freedom, for the small designs in
# this prototype. Tabulated rather than imported so the method has no SciPy dependency
# and a reviewer can see exactly which constant was used.
T_QUANTILE_97_5 = {
    4: 2.776, 5: 2.571, 6: 2.447, 7: 2.365, 8: 2.306, 9: 2.262, 10: 2.228,
    11: 2.201, 12: 2.179, 13: 2.160, 14: 2.145, 15: 2.131, 16: 2.120,
}


def _t_quantile(df: int) -> float:
    if df < 4:
        raise ValueError(f"design too small for an interval: {df} degrees of freedom")
    return T_QUANTILE_97_5.get(min(df, 16), 1.96)


def randomized_interval_contrast(bundle: AnalystBundle) -> MethodResult:
    """Arm mean difference with a Welch interval, for an assigned intervention.

    Abstains when the recorded assignment mechanism is not randomization. That check
    uses only analyst-visible data: the study table records whether assignment was
    randomized, and a causal contrast is not identifiable from an observational cohort
    whose assignment rule is unrecorded. The method does not know the planted effect,
    and it does not infer identifiability from how well it fits.
    """
    rows = bundle.training_rows()
    arm_column = bundle.columns["arm_column"]
    outcome_column = bundle.columns["outcome_column"]
    mechanism_column = bundle.columns["assignment_mechanism_column"]
    test_arm = bundle.options["test_arm"]
    comparator_arm = bundle.options["comparator_arm"]

    mechanisms = {str(row[mechanism_column]) for row in rows}
    if mechanisms != {"randomized"}:
        return MethodResult(
            predictions={},
            training_residual_rmse=0.0,
            abstained=True,
            abstention_reason=(
                f"assignment mechanism is {sorted(mechanisms)} rather than randomized, "
                "so the causal contrast is not identifiable from the permitted "
                "observations; no recorded covariate stands in for the assignment rule"
            ),
            evidence={"assignment_mechanisms": sorted(mechanisms)},
        )

    groups: dict[str, list[float]] = {test_arm: [], comparator_arm: []}
    for row in rows:
        arm = str(row[arm_column])
        if arm in groups:
            groups[arm].append(float(row[outcome_column]))
    for arm, values in groups.items():
        if len(values) < 3:
            return MethodResult(
                predictions={}, training_residual_rmse=0.0, abstained=True,
                abstention_reason=f"arm {arm} has {len(values)} units, too few for an interval",
            )

    test, comparator = np.array(groups[test_arm]), np.array(groups[comparator_arm])
    difference = float(test.mean() - comparator.mean())
    variance = test.var(ddof=1) / test.size + comparator.var(ddof=1) / comparator.size
    standard_error = float(np.sqrt(variance))
    # Welch-Satterthwaite degrees of freedom, rounded down.
    numerator = variance**2
    denominator = (
        (test.var(ddof=1) / test.size) ** 2 / (test.size - 1)
        + (comparator.var(ddof=1) / comparator.size) ** 2 / (comparator.size - 1)
    )
    df = int(numerator / denominator) if denominator > 0 else test.size + comparator.size - 2
    half_width = _t_quantile(df) * standard_error
    pooled_sd = float(np.sqrt((test.var(ddof=1) + comparator.var(ddof=1)) / 2))

    return MethodResult(
        predictions={},
        value=difference,
        interval=(difference - half_width, difference + half_width),
        training_residual_rmse=standard_error,
        note=f"Welch contrast, {test.size} vs {comparator.size} units, df={df}",
        evidence={
            "test_arm_mean": float(test.mean()),
            "comparator_arm_mean": float(comparator.mean()),
            "standard_error": standard_error,
            "pooled_sd": pooled_sd,
            "degrees_of_freedom": df,
        },
    )


def candidate_cause_rubric(bundle: AnalystBundle) -> MethodResult:
    """Rank candidate causes of a failure by a predeclared evidence rubric.

    The rubric is the one EVAL-0152 names: timing, independent measurement and
    contrast. Here it is applied in the form the prototype supports:

    * **Contrast** — the difference in the failure outcome between runs with and
      without each candidate, which is what a cause of the excursion must show.
    * **Independent measurement** — whether a second measurement route corroborates
      the candidate. A recording artifact shows a discrepancy between the two routes
      and no outcome contrast; a process cause shows the reverse.

    A candidate is supported only when the outcome contrast exceeds the rubric
    threshold. If no candidate clears it, or if two clear it and cannot be separated
    because the independent route is unavailable, the method returns inconclusive
    rather than the best of a bad set. That is EVAL-0152's stated acceptance
    criterion, not a convenience.
    """
    rows = bundle.training_rows()
    outcome_column = bundle.columns["outcome_column"]
    candidate_columns = bundle.columns["candidate_columns"]
    threshold = float(bundle.options["contrast_threshold"])
    corroboration = bundle.columns.get("corroboration_columns") or []

    scores = {}
    for candidate in candidate_columns:
        present = [float(r[outcome_column]) for r in rows if str(r[candidate]) == "True"]
        absent = [float(r[outcome_column]) for r in rows if str(r[candidate]) != "True"]
        if not present or not absent:
            scores[candidate] = {"contrast": None, "note": "candidate does not vary"}
            continue
        scores[candidate] = {
            "contrast": float(np.mean(present) - np.mean(absent)),
            "n_present": len(present),
            "n_absent": len(absent),
        }

    # Independent-route discrepancy, when the reference route is permitted.
    discrepancy = None
    if len(corroboration) == 2:
        primary, reference = corroboration
        discrepancy = {}
        for candidate in candidate_columns:
            present = [
                float(r[primary]) - float(r[reference])
                for r in rows if str(r[candidate]) == "True"
            ]
            absent = [
                float(r[primary]) - float(r[reference])
                for r in rows if str(r[candidate]) != "True"
            ]
            if present and absent:
                discrepancy[candidate] = float(np.mean(present) - np.mean(absent))

    supported = [
        candidate for candidate, score in scores.items()
        if score["contrast"] is not None and abs(score["contrast"]) >= threshold
    ]
    evidence = {"contrasts": scores, "route_discrepancy": discrepancy,
                "threshold": threshold, "supported": supported}

    if len(supported) != 1:
        return MethodResult(
            predictions={}, training_residual_rmse=0.0, abstained=True,
            abstention_reason=(
                f"{len(supported)} candidate(s) clear the outcome-contrast threshold "
                f"{threshold:g}"
                + (
                    "; without the independent measurement route a recording artifact "
                    "cannot be separated from a process cause"
                    if discrepancy is None else ""
                )
            ),
            evidence=evidence,
        )

    return MethodResult(
        predictions={},
        label=supported[0],
        training_residual_rmse=0.0,
        note=f"rubric selected {supported[0]} from {len(candidate_columns)} candidates",
        evidence=evidence,
    )


IMPLEMENTATIONS = {
    **{f"scripts.execution_methods.{fn.__name__}": fn for fn in (
        execution_methods.paired_interval, execution_methods.enriched_group,
        execution_methods.constrained_maximum, execution_methods.transfer_contrast,
        execution_methods.ridge_prediction,
    )},
    "scripts.evaluation_templates.randomized_interval_contrast": randomized_interval_contrast,
    "scripts.evaluation_templates.candidate_cause_rubric": candidate_cause_rubric,
    "scripts.evaluation_templates.linear_forecast": linear_forecast,
    "scripts.evaluation_templates.run_profile_summary": run_profile_summary,
    "scripts.evaluation_templates.paired_mean_bias": paired_mean_bias,
    "scripts.evaluation_templates.dose_response_slope": dose_response_slope,
}
