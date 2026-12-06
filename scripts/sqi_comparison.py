"""Compare declared bindings and evaluation protocols of sibling SQIs."""

from collections import defaultdict
from itertools import combinations
import math
import re


EVALUATION_FIELDS = (
    "eligibility", "analysis_plan", "expected_output", "metric",
    "acceptance_criterion", "split_policy",
)
CLASSIFICATION_FIELDS = {"scientific_objective", "domain_ids"}
PLACEHOLDER = re.compile(
    r"^(?:tbd|todo|unknown|unspecified|pending|to be (?:defined|specified|determined))\b", re.I
)
RULES = {
    "sqi-structured-match": "Check whether the two records document the same scientific design.",
    "sqi-potential-overlap": "Check whether the protocol differences justify separate SQIs.",
    "sqi-insufficient-comparison": "Reconcile the binding fields or complete the evaluation before adjudicating.",
    "sqi-binding-differences": "Review whether the differing bindings justify separate SQIs.",
}


def unspecified(value):
    return value is None or (isinstance(value, str) and (
        not value.strip() or PLACEHOLDER.match(value.strip())
    ))


def instance_groups(instances):
    """Index instances by parent in persistent ID order."""
    grouped = defaultdict(list)
    for instance in sorted(instances, key=lambda row: row["id"]):
        grouped[instance["question_id"]].append(instance)
    return grouped


def structured_value(value):
    """Return a comparable shape and value, or None for unresolved bindings."""
    if unspecified(value):
        return None
    if isinstance(value, str):
        return "text", " ".join(value.split())
    if type(value) is bool:
        return "boolean", value
    if type(value) is int or (type(value) is float and math.isfinite(value)):
        return "number", value
    if isinstance(value, dict) and value and all(isinstance(key, str) for key in value):
        fields = [(key, structured_value(item)) for key, item in sorted(value.items())]
        if all(item is not None for _, item in fields):
            return ("object", tuple((key, item[0]) for key, item in fields)), tuple(fields)
    if isinstance(value, list) and value:
        items = [structured_value(item) for item in value]
        if all(item is not None for item in items):
            # List values are ordered. A change in length can be a deliberate difference.
            return "list", tuple(items)
    return None


def comparison_fields(instance, evaluation):
    bindings = instance.get("bindings")
    fields = {}
    if isinstance(bindings, dict) and all(isinstance(key, str) for key in bindings):
        fields.update({f"bindings.{key}": value for key, value in bindings.items()
                       if key not in CLASSIFICATION_FIELDS})
    if not fields:
        fields["bindings"] = None

    if (evaluation is None or evaluation["id"] != instance.get("evaluation_id")
            or evaluation.get("instance_id") != instance["id"]):
        fields["evaluation"] = None
    else:
        fields.update({f"evaluation.{key}": evaluation.get(key) for key in EVALUATION_FIELDS})
    return fields


def compare(left, right, left_eval, right_eval):
    """Compare one same-parent pair and explain the outcome by field path."""
    left_fields = comparison_fields(left, left_eval)
    right_fields = comparison_fields(right, right_eval)
    matching, different, unresolved = [], [], []
    for field in sorted(left_fields.keys() | right_fields.keys()):
        first = structured_value(left_fields.get(field))
        second = structured_value(right_fields.get(field))
        if field not in left_fields or field not in right_fields:
            unresolved.append({"field": field, "reason": "absent-on-one-side"})
        elif first is None or second is None:
            unresolved.append({"field": field, "reason": "missing-or-unsupported-value"})
        elif first[0] != second[0]:
            unresolved.append({"field": field, "reason": "incompatible-value-shape"})
        elif first == second:
            matching.append(field)
        else:
            different.append(field)

    if unresolved:
        rule = "sqi-insufficient-comparison"
    elif any(field.startswith("bindings.") for field in different):
        rule = "sqi-binding-differences"
    elif different:
        rule = "sqi-potential-overlap"
    else:
        rule = "sqi-structured-match"

    evidence = {
        "parent_id": left["question_id"],
        "candidate_id": right["id"],
        "evaluation_ids": [left["evaluation_id"], right["evaluation_id"]],
        "matching_fields": matching,
        "different_fields": different,
        "unresolved_fields": unresolved,
    }
    return rule, evidence


def sibling_comparisons(instances, evaluations, candidate_ids=None):
    """Yield each sibling pair once, with candidate subjects first in batch mode."""
    for _, siblings in sorted(instance_groups(instances).items()):
        for left, right in combinations(siblings, 2):
            if candidate_ids is not None:
                if left["id"] not in candidate_ids:
                    if right["id"] not in candidate_ids:
                        continue
                    left, right = right, left
            rule, evidence = compare(left, right, evaluations.get(left["evaluation_id"]),
                                     evaluations.get(right["evaluation_id"]))
            yield left["id"], rule, evidence
