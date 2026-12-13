"""Read-only #226 diagnostics. Run from the pinned evidence checkout.

The historical counterexamples are findings, not test expectations. This
report describes each check independently and cannot approve a new revision.
No generation, writes, raw labels, reference answers or decision cutoffs.
"""
from collections import defaultdict
from copy import deepcopy
from dataclasses import replace
from decimal import Decimal
from itertools import combinations
from math import sqrt
from statistics import mean, pstdev, variance
import json
import re
from pathlib import Path
import sys
from unittest.mock import patch

ROOT = Path.cwd()
sys.path.insert(0, str(ROOT / "scripts"))

from evaluation_contract import load_contracts, public_projection
from evaluation_templates import IMPLEMENTATIONS
from run_template_pilot import build_analyst_bundle, read_rows, withhold_rows
from validate_prototype import public_summary


def forecast(binding, template):
    rows = read_rows(binding["dataset_ref"])
    bundle, targets = build_analyst_bundle(binding, template, withhold_rows(binding, rows)[0])
    key, target = bundle.unit_key, bundle.target_column
    if not targets or len(targets) != len(bundle.test) or any(target in r for r in bundle.test):
        raise ValueError("Check held-out labels and unit IDs")
    groups = defaultdict(list)
    for row in bundle.test:
        # Exclude the linkage key only for matching. Keep it in the swap test.
        history = tuple(sorted((k, v) for k, v in row.items() if k != key))
        groups[history].append(str(row[key]))
    tol = binding["parameters"]["precision_requirement"]
    pairs = [(i, j) for group in groups.values() for i, j in combinations(group, 2)
             if abs(targets[i] - targets[j]) > 2 * tol]
    for i, j in pairs:
        changed = deepcopy(rows)
        by_id = {str(r[key]): r for r in changed}
        by_id[i][target], by_id[j][target] = by_id[j][target], by_id[i][target]
        swapped, truth = build_analyst_bundle(binding, template, withhold_rows(binding, changed)[0])
        if swapped != bundle or truth[i] != targets[j] or truth[j] != targets[i]:
            raise ValueError("Label swap changed inputs or failed to exchange outcomes")
    # Positive counts still require checking that both label allocations
    # are possible by design, independent of keys, ordering and other views.
    report = {"test_units": len(targets), "distinct_histories": len(groups),
            "ambiguous_pairs_with_invariant_bundle": len(pairs)}

    if binding["dataset_ref"].endswith("censored-forecast/runs.csv"):
        report.update(permutation_check(binding, template, rows, bundle, targets))
    return report


def permutation_check(binding, template, rows, bundle, targets):
    """Reassign only held increments, conditional on their observed multiset."""
    key, target = bundle.unit_key, bundle.target_column
    origin, middle = "day0_lactate", "day3_lactate"
    offsets = defaultdict(list)
    for row in bundle.train:
        x = float(row[origin])
        offsets[round(10*x) % 7].append(float(row[target]) - x)
    errors = []
    for row in bundle.test:
        x = float(row[origin])
        errors.append(x + mean(offsets[round(10*x) % 7]) - targets[row[key]])

    changed = deepcopy(rows)
    held = [r for r in changed if r[key] in targets]
    increments = {}
    for r in held:
        x = Decimal(r[origin])
        rate = (Decimal(r[target]) - x) / 5
        if x + 3 * rate != Decimal(r[middle]) or not Decimal(".2") <= rate <= Decimal(".5"):
            raise ValueError("Incompatible trajectory or increment support")
        increments[r[key]] = rate
    ordered = sorted(held, key=lambda row: increments[row[key]])
    for row, donor in zip(ordered, reversed(ordered)):
        for day, field in ((3, middle), (5, target)):
            row[field] = str(Decimal(row[origin]) + day * increments[donor[key]])
    alternative, truth = build_analyst_bundle(binding, template, withhold_rows(binding, changed)[0])
    if alternative != bundle or truth.keys() != targets.keys():
        raise ValueError("Reassignment changed method inputs or test population")
    delta = [truth[k] - targets[k] for k in targets]
    return {
        "invariant_bundle_changed_targets": sum(d != 0 for d in delta),
        "two_world_rmse_lower_bound": sqrt(mean(d*d for d in delta)) / 2,
        "empirical_increment_sd": pstdev(5*float(v) for v in increments.values()),
        "legacy_periodic_rmse": sqrt(mean(e*e for e in errors)),
    }


def rca(full, reduced, templates):
    def prepare(b):
        t = templates[b["template"]]
        result, _ = build_analyst_bundle(b, t, withhold_rows(b, read_rows(b["dataset_ref"]))[0])
        return result, IMPLEMENTATIONS[t["implementation"]]

    a, method = prepare(full)
    b, other = prepare(reduced)
    if a.test or b.test or a.unit_key != b.unit_key:
        raise ValueError("Review the new RCA partition and unit mapping")
    # Reconstruct a one-factor control using the full decision function.
    # A variant can omit evidence fields but cannot substitute a new read.
    def keyed(bundle):
        rows = {r[bundle.unit_key]: r for r in bundle.train}
        if not rows or len(rows) != len(bundle.train):
            raise ValueError("RCA needs an explicit unique linkage key")
        return rows

    left, right = keyed(a), keyed(b)
    subset = right.keys() <= left.keys() and all(
        right[k].items() <= left[k].items() for k in right)
    routes = set(a.columns.get("corroboration_columns", []))
    removed = routes - set(b.columns.get("corroboration_columns", []))
    rows = tuple({k: v for k, v in r.items() if k not in removed} for r in a.train)
    columns = deepcopy(a.columns)
    if removed:
        columns.pop("corroboration_columns")
        if routes - removed:
            columns["corroboration_columns"] = sorted(routes - removed)
    fixed = replace(a, train=rows, columns=columns,
                    predictor_columns=tuple(c for c in a.predictor_columns if c not in removed))
    # Keep the implementation, options, endpoint, row order and context unchanged.
    before, after = method(a), method(fixed)
    report = {"same_implementation": method is other, "same_options": a.options == b.options,
            "same_endpoint": a.columns.get("outcome_column") == b.columns.get("outcome_column"),
            "same_units": left.keys() == right.keys(), "reduced_rows_are_subsets": subset,
            "removed_route_fields": len(removed),
            "full_answered": before.label is not None and not before.abstained,
            "recorded_reduced_abstained": other(b).abstained,
            "fixed_rule_abstained": after.abstained,
            "fixed_rule_repeats_full_answer": before.label is not None and before.label == after.label}

    if "corrective_cohort" in a.options:
        report.update(trial_checks(full, reduced, templates, a, b, method))
    return report


def trial_checks(full, reduced, templates, a, b, method):
    """Hold the full decision rule and context fixed across evidence challenges."""
    raw, second = (read_rows(x["dataset_ref"]) for x in (full, reduced))
    key, endpoint = a.unit_key, a.columns["outcome_column"]
    action = a.columns["corrective_action_column"]
    selector = a.columns["cohort_column"]
    group = a.options["corrective_cohort"]
    incident = [r for r in raw if r[selector] != group]
    trial = [r for r in raw if r[selector] == group]
    other = {r[key]: r for r in second}
    values = [float(r[endpoint]) for r in trial]
    treated = [i for i, r in enumerate(trial) if r[action] == "True"]

    def groups(indices):
        return [[v for i, v in enumerate(values) if (i in indices) == flag]
                for flag in (True, False)]

    def difference(indices):
        positive, negative = groups(indices)
        return mean(positive) - mean(negative)

    observed = difference(treated)
    null = [difference(g) for g in combinations(range(len(trial)), len(treated))]

    def replay(rows, scope=full):
        view, _ = build_analyst_bundle(
            scope, templates[scope["template"]], withhold_rows(scope, rows)[0])
        # Keep full options including the cohort selector even on reduced views.
        return method(replace(a, train=view.train, columns=view.columns,
                              predictor_columns=view.predictor_columns))

    effects = {}
    for name in ("late", "agree", "null", "reverse"):
        data = deepcopy(raw)
        for r in data:
            if name == "late" and r[key] == "F01":
                r["feed_deviation_hour"] = r["excursion_onset_hour"]
            if name == "agree":
                r["lactate_probe"] = r["lactate_ref"]
            if r[selector] == group:
                if name == "null":
                    r[endpoint] = str(mean(values))
                if name == "reverse":
                    r[action] = str(r[action] != "True")
        effects[name] = replay(data).abstained
    return {
        "decision_options_equal": {k: v for k, v in a.options.items()
                                   if k != "corrective_cohort"} == b.options,
        "changed_assignment_count": sum(r[action] != other[r[key]][action] for r in trial
                                        if r[key] in other and action in other[r[key]]),
        "changed_endpoint_count": sum(r[endpoint] != other[r[key]][endpoint] for r in raw
                                      if r[key] in other),
        "trial_rows_retained": len({r[key] for r in trial} & {r[key] for r in b.train}),
        "trial_effect": observed,
        "trial_se": sqrt(sum(variance(g)/len(g) for g in groups(treated))),
        "exact_two_sided_p": sum(abs(d) >= abs(observed) for d in null) / len(null),
        "perturbation_abstentions": effects,
        "trial_only_removed_abstained": replay(incident).abstained,
        "strict_removal_abstained": replay(incident, reduced).abstained,
        "full_reduced_abstentions": [[replay(rows, scope).abstained
                                      for scope in (full, reduced)] for rows in (raw, second)],
    }


def check_forecast_publication(datasets):
    """Require the protected control's aggregate entry without inspecting any rows."""
    entry = datasets.get("fixture-censored-forecast")
    if not entry or not entry.get("available") or entry.get("distribution") != "aggregate-only":
        raise ValueError("Expected aggregate-only forecast evidence")
    # Reject even empty previews and any new, unreviewed publication fields.
    metadata = {"id", "source_type", "distribution", "available", "sha256", "title",
                "description", "families", "dataset_type", "columns", "unit_count"}
    if set(entry) - metadata or entry.get("columns", {}) != {} or entry.get("unit_count") is not None:
        raise ValueError("Unexpected data in protected forecast publication")


def scale_in_prose(reference):
    """Check for the previously exposed ratio even when its key is absent."""
    if "magnitude" not in reference.get("numerical_uncertainty", {}):
        return False
    prose = json.dumps(reference.get("properties", {}))
    return bool(re.search(r"\d\s*(?:%|percent)\s+of\s+(?:the\s+)?(?:effect|estimand)\b",
                          prose, re.IGNORECASE))


def disclosure(t, r):
    view = public_projection(t, r)
    summary = public_summary()
    result = {}
    for name, data in (("projection", view), ("summary", summary)):
        text = json.dumps(data)
        result[name] = {
            "old_answer_cue": "The rubric should identify" in text or "drives a titer excursion" in text,
            "paired_scale_prose": any(scale_in_prose(ref) for ref in data["references"]),
            "paired_scale_fields": "share_of_estimand" in text and "magnitude" in text,
        }
    if not (ROOT / "scripts/explorer_prototype.py").is_file():
        return result

    import explorer_prototype as adapter
    from generate_benchmark_index import build_benchmark_index
    from generate_catalog_explorer import build_index

    index = build_index()
    index["benchmark"] = build_benchmark_index(ROOT, index["questions"])
    check_forecast_publication(index["benchmark"]["datasets"])
    result["forecast_publication"] = "aggregate-only"
    actual = adapter.build_prototype(ROOT, index)
    result["adapter_state"] = actual["state"]
    if actual["state"] != "ready":
        return result

    # Exercise the display boundary after source checksum verification.
    probe = deepcopy(view)
    for item in probe["bindings"]:
        item["context_rationale"] = "REVIEW_SENTINEL"
    for item in probe["references"]:
        for prop in item["properties"].values():
            prop["uncertainty"] = prop["evidence"] = "REVIEW_SENTINEL"
        for entry in item.get("corroboration", []):
            entry["statement"] = entry["agreement"] = "REVIEW_SENTINEL"
    with patch.object(adapter, "public_projection", return_value=probe):
        challenged = adapter.build_prototype(ROOT, index)
    if challenged != actual:
        raise ValueError("Unreviewed answer-bearing fields changed the adapter output")

    registry = index["benchmark"]["qualification"]
    candidates = registry["by_instance"]["SQI-0099"]
    for scenario in ("ambiguous", "stale", "wrong_evaluation"):
        saved = deepcopy(candidates)
        if scenario == "ambiguous":
            candidates.extend(deepcopy(saved))
        else:
            for entry in candidates:
                if scenario == "stale":
                    entry["evidence_status"] = "stale"
                else:
                    entry["evaluation"]["id"] = "EVAL-0001"
        rows = adapter.build_prototype(ROOT, index)["contexts"]
        if any(row.get("related") for row in rows if row["sqi"] == "SQI-0099"):
            raise ValueError(f"Invalid citation survived {scenario}")
        candidates[:] = saved

    links = [row["related"] for row in actual["contexts"] if row.get("related")]
    result.update(citation_challenges="passed", free_text_challenge="passed",
                  cross_dataset_links=sum(not link["same_data"] for link in links),
                  inherited_decision=any("assessment" in link for link in links),
                  adapter_fraction="share_of_estimand" in json.dumps(actual))
    return result


def main():
    docs = load_contracts()
    t, r = docs["templates.yaml"], docs["references.yaml"]
    bindings = {b["id"]: b for b in t["bindings"]}
    templates = {x["id"]: x for x in t["templates"]}
    control = bindings["BIND-0008-censored-origin"]
    report = {
        "forecast": forecast(control, templates[control["template"]]),
        "rca": rca(bindings["BIND-0152-full-evidence"],
                   bindings["BIND-0152-evidence-removed"], templates),
        "disclosure": disclosure(t, r),
    }
    print(json.dumps(report, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
