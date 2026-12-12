"""Disclosure rules shared by the standalone index and hosted review chunks."""
from functools import cache
import json
import subprocess

from catalog_yaml import safe_load
from frozen_portfolio import ROOT, V1, git_text


@cache
def public_fixtures():
    """The original public fixture answers remain inspectable. New scores need clearance."""
    try:
        plans = safe_load(git_text(ROOT, "show", V1 + ":catalog/evaluations.yaml"))["evaluations"]
        answers = {}
        for name in ("results", "characterization_results"):
            for row in json.loads(git_text(ROOT, "show", f"{V1}:benchmarks/{name}.json")):
                answers[row["instance_id"]] = row
    except subprocess.CalledProcessError:
        return {}, {}
    return {row["id"]: row for row in plans}, answers


def public_plan(plan):
    fields = {"id", "instance_id", "eligibility", "analysis_plan", "expected_output",
              "execution_status", "split_policy", "runner", "dataset_ref"}
    if public_fixtures()[0].get(plan["id"]) == plan:
        fields.update(("metric", "acceptance_criterion", "oracle", "oracle_status", "tolerance"))
    elif plan["execution_status"] == "planned" and plan.get("oracle") is None:
        # Protocol text in the public catalog has no runner answer.
        fields.update(("metric", "acceptance_criterion"))
    return {key: value for key, value in plan.items() if key in fields}


def cleared_result(row, plan):
    plans, answers = public_fixtures()
    return plan is not None and plans.get(plan["id"]) == plan and answers.get(row["instance_id"]) == row
