"""Count distinct frozen SQs and SQIs, separately from execution contexts."""
import csv
import json
import sys

from evaluation_contract import ROOT, PIN_PATH
from generate_benchmark_index import build_benchmark_index
from generate_catalog_explorer import build_index


def coverage():
    frozen = json.loads(PIN_PATH.read_bytes())["records"]
    questions = build_index()["questions"]
    index = build_benchmark_index(ROOT, questions)
    pilot = index["execution_pilot"]
    if pilot["state"] != "ready":
        raise ValueError("Execution evidence unavailable: " + pilot.get("reason", pilot["state"]))
    assessments = index["qualification"]["by_instance"]
    rows = []
    for row in index["evaluations"]:
        sqi, sq = row["instance_id"], row["question_id"]
        if sqi not in frozen["instances"]:
            continue
        contexts = pilot["by_evaluation"].get(row["evaluation"]["id"], [])
        legacy = (row["result"] or {}).get("status") in {"verified-pass", "verified-fail"}
        reviewed = [a for a in assessments.get(sqi, []) if a["evidence_status"] == "current"
                    and a["dataset"]["id"] == row["dataset_id"]]
        scoped = any(a["assessment"] in {"qualified-for-stated-scope", "qualified-with-limitations"}
                     for a in reviewed)
        rows.append(dict(sq=sq, sqi=sqi, contexts=len(contexts), pilot=bool(contexts),
                         legacy=legacy, executed=legacy or bool(contexts), scoped=scoped,
                         objective=row["objective_id"], domains=row["domain_ids"],
                         dataset_type="synthetic" if contexts or legacy else "unexecuted",
                         reference=bool(contexts) or (legacy and row["result"]["recorded_reference"] is not None)))
    if {r["sqi"] for r in rows} != set(frozen["instances"]) or {r["sq"] for r in rows} != set(frozen["questions"]):
        raise ValueError("Missing V1 portfolio records")
    groups = [("portfolio", "V1", rows)]
    for field in ("objective", "domains", "dataset_type"):
        def labels(row):
            return row[field] if field == "domains" else [row[field]]
        for label in sorted({label for row in rows for label in labels(row)}):
            groups.append((field, label, [r for r in rows if label in labels(r)]))
    for dimension, label, group in groups:
        output = dict(dimension=dimension, label=label, contexts=sum(r["contexts"] for r in group))
        for level in ("sq", "sqi"):
            ids = {row[level] for row in group}
            output[level] = len(ids)
            for flag in ("pilot", "legacy", "executed", "reference", "scoped"):
                seen = {r[level] for r in group if r[flag]}
                output[f"{flag}_{level}"] = len(seen)
                if flag in {"executed", "reference", "scoped"}:
                    output[f"without_{flag}_{level}"] = len(ids - seen)
        yield output


if __name__ == "__main__":
    rows = list(coverage())
    writer = csv.DictWriter(sys.stdout, fieldnames=rows[0], lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
