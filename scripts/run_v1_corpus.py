"""Run the lean V1 study contexts from an independently verified #210 bundle."""

import argparse
from collections import Counter, defaultdict
import json
from hashlib import sha256
from importlib.metadata import version
from math import fsum, isclose
from pathlib import Path
import os
import platform
import subprocess
from statistics import mean
import zlib

from assemble_corpus import ROOT, checksum, founder, read_records, verify_candidate
from catalog_yaml import safe_load
from corpus_views import observations
from evaluation_contract import AnalystBundle
from execution_plan import digest
from benchmark_qualification import scientific_hash
from frozen_portfolio import frozen_records, git_text
from lineage_reference import wilson
from quality_study_evidence import handling_reference
from run_characterization_benchmarks import compute
from run_evaluations import RESAMPLING, invoke
from verify_portable_corpus import MANIFEST, RECEIPT, check_manifest, verify

OUTPUT = ROOT / "benchmarks/synthetic/execution"
QUALIFICATION_COMMIT = "9eeb5a8d094abd170de74890fe73d5c1f56541ad"
QUALIFICATION_PATH = "benchmarks/synthetic/assembly/qualification-summary.json"
QUALIFICATION_SHA256 = "39799bf56588b9f069aaac94bc791fb8a09cf394fbe3fd5d134d5a2e365a5862"
WEIGHTS = ROOT / "review/priorities/v0.2/handoff-v0.2.1/weights.json"
QUALITY_CONFIG = ROOT / "benchmarks/synthetic/quality-rca-transfer/config.yaml"
FEATURES = {
    "SQI-0001": {"core-vcd"},
    "SQI-0002": {"core-titer"},
    "SQI-0003": {"core-viability"},
    "SQI-0017": {"core-vcd"},
    "SQI-0285": {"media-titer"},
    "SQI-0270": {"lineage-genotype-low-dosage", "lineage-genotype-cells", "lineage-bulk-copy-number"},
    "SQI-0243": {"quality-aggregate_sec"},
}
LIMITATIONS = {
    "SQI-0001": "Maximum on the observed daily grid in the synthetic starvation profile.",
    "SQI-0002": "Recorded synthetic day-five harvest titer.",
    "SQI-0003": "Recorded synthetic day-five harvest viability under starvation.",
    "SQI-0017": "Area under the observed daily VCD profile with linear interpolation.",
    "SQI-0285": "Synthetic blocked whole-formulation interaction. No frozen practical margin for confirmatory interpretation.",
    "SQI-0270": "One predefined synthetic genotype. Separately drawn counts share planted probabilities. No selection claim.",
    "SQI-0243": "Matched synthetic aliquots and independent read errors. No blinded human adjudication or validated assay.",
}


def read(path):
    return json.loads(path.read_bytes())


def verify_bundle(bundle):
    receipt = read(RECEIPT)
    entries = check_manifest(read(MANIFEST), receipt)
    results = list(verify(bundle, entries))
    failures = [relative for relative, error in results if error is not None]
    if failures:
        raise ValueError(f"Portable verification failed: {', '.join(failures)}")
    manifest = verify_candidate(bundle, receipt["manifest"]["sha256"], freeze=True)
    if (len(manifest["artifacts"]) != receipt["payloads"]
            or manifest["generator_checkout"] != receipt["generator_commit"]):
        raise ValueError("Controlled freeze differs from the receipt")
    if checksum(bundle / "runner/coverage.json") != receipt["coverage"]["sha256"]:
        raise ValueError("Coverage ledger differs from the freeze receipt")
    return manifest, {
        "freeze_sha256": receipt["manifest"]["sha256"],
        "portable_manifest_sha256": checksum(MANIFEST),
        "coverage_sha256": receipt["coverage"]["sha256"],
        "catalog": receipt["catalog_pin"], "generator_commit": receipt["generator_commit"],
        "design_commit": receipt["design_commit"],
        "portable_verified": len(results), "controlled_inventory_verified": receipt["payloads"],
        "python": platform.python_version(), "zlib": zlib.ZLIB_RUNTIME_VERSION,
        "packages": {name: version(name) for name in ("numpy", "PyYAML", "jsonschema", "referencing")},
    }


def qualification(inputs, frozen):
    data = git_text(ROOT, "show", f"{QUALIFICATION_COMMIT}:{QUALIFICATION_PATH}").encode()
    if sha256(data).hexdigest() != QUALIFICATION_SHA256:
        raise ValueError("Pinned #199 decisions have changed")
    report = json.loads(data)
    expected = {
        "freeze_manifest_sha256": "freeze_sha256", "portable_manifest_sha256": "portable_manifest_sha256",
        "catalog_pin": "catalog", "coverage_sha256": "coverage_sha256", "generator_commit": "generator_commit",
    }
    if any(report[key] != inputs[source] for key, source in expected.items()):
        raise ValueError("#199 and #211 do not use the same verified freeze")
    decisions = {row["sqi"]: row for row in report["contexts"]}
    if len(report["contexts"]) != len(FEATURES) or set(decisions) != FEATURES.keys():
        raise ValueError("Incomplete #199 qualification decisions")
    for sqi, row in decisions.items():
        if (row["decision"] not in {"eligible", "limited", "unsuitable"}
                or row["sqi_sha256"] != scientific_hash(frozen["instances"][sqi])
                or row["evaluation_sha256"] != scientific_hash(frozen["evaluations"][row["evaluation"]])):
            raise ValueError(f"#199 qualification does not match frozen specifications: {sqi}")
    return decisions, {
        "commit": QUALIFICATION_COMMIT, "path": QUALIFICATION_PATH, "sha256": QUALIFICATION_SHA256,
        "rubric_sha256": report["rubric_sha256"], "reviewer": report["reviewer"],
    }


def analyst_tables(bundle, manifest):
    tables = defaultdict(dict, matrices={})
    for entry in manifest["artifacts"]:
        if "table" in entry and entry["role"] == "analyst":
            for row in read_records(bundle, [entry]):
                tables[entry["table"]][row.pop("id")] = row
    tables["harvest_samples"] = {
        tables["samples"][row["sample"]]["run"]: row["sample"] for row in tables["harvests"].values()
    }
    if len(tables["harvest_samples"]) != len(tables["harvests"]):
        raise ValueError("Multiple harvests share one run")
    return tables


def projected(tables, task, view, seed):
    """These seven declared contexts use scalar observations only."""
    features = FEATURES[task["sqi"]]
    cutoff = 96 if task["sqi"] == "SQI-0243" else None
    return [
        row for row in observations(tables, view, seed, runs=set(task["runs"]),
                                    origin=cutoff, cuts=view["pathway_cuts"].values())
        if row["feature"] in features
    ]


def worker(task, method, rows, columns, options):
    allowed = [key for column in columns.values()
               for key in ([column] if isinstance(column, str) else column)]
    inputs = tuple({"unit": str(i), **{key: row[key] for key in allowed}} for i, row in enumerate(rows))
    analyst = AnalystBundle(task["sqi"], task["context"], "unit", tuple(allowed), None,
                            inputs, (), options, columns)
    return invoke(method, analyst)


def by_run(rows):
    result = defaultdict(list)
    for row in rows:
        if row["state"] != "observed":
            continue
        result[row["run"]].append(row)
    return result


def metadata(tables, assay_id):
    return tables["aliquots"][tables["assays"][assay_id]["aliquot"]]


def core(task, rows, tables):
    sqi = task["sqi"]
    units = {"SQI-0001": "10^6 cells/mL", "SQI-0002": "g/L", "SQI-0003": "percent",
             "SQI-0017": "10^6 cell-days/mL"}
    estimates = {}
    followup = 0
    for rid, values in sorted(by_run(rows).items()):
        values.sort(key=lambda row: row["sampled_at"])
        harvest = sqi in {"SQI-0002", "SQI-0003"}
        if harvest:
            sample = tables["harvest_samples"][rid]
            values = [row for row in values if metadata(tables, row["assay"])["sample"] == sample]
        expected = [120] if harvest else list(range(0, 121, 24))
        if [row["sampled_at"] for row in values] != expected:
            continue
        followup = max(followup, max(row["available_at"] for row in values))
        scale = 100 if sqi == "SQI-0003" else 1e-9 if not harvest else 1
        if sqi == "SQI-0017":
            estimates[rid] = compute(4, [{"day": row["sampled_at"] / 24, "vcd": row["value"] * scale}
                                         for row in values])
        else:
            stat = "value_at_flag" if harvest else "max"
            columns = {"summary_column": "value"}
            if harvest:
                columns["flag_column"] = "harvest"
            result = worker(task, "scripts.evaluation_templates.run_profile_summary",
                            [{"value": row["value"] * scale, "harvest": True} for row in values],
                            columns, {"statistic": stat})
            if not result.abstained:
                estimates[rid] = result.value
    return estimates, {"unit": units[sqi], "last_required_result_hour": followup}


def media(task, rows, tables, partitions):
    cells = defaultdict(dict)
    for rid, values in by_run(rows).items():
        run = tables["runs"][rid]
        sample = tables["harvest_samples"][rid]
        terminal = [row for row in values if metadata(tables, row["assay"])["sample"] == sample]
        if len(terminal) != 1:
            raise ValueError("Expected a unique factorial harvest titer")
        cell = run["arm"].removeprefix("media-").removeprefix("factorial-")
        if cell in cells[run["block"]]:
            raise ValueError("Repeated factorial cell in preparation block")
        cells[run["block"]][cell] = (rid, terminal[0]["value"])

    def summarize(selected):
        effects = []
        arm_values = defaultdict(list)
        for block in selected:
            if set(block) != {"ax", "ay", "bx", "by"}:
                raise ValueError("Incomplete factorial preparation block")
            values = {cell: item[1] for cell, item in block.items()}
            for cell, value in values.items():
                arm_values[cell].append(value)
            effects.append({"candidate": values["by"] - values["bx"],
                            "comparator": values["ay"] - values["ax"]})
        if not effects:
            return {"blocks": 0}
        result = worker(task, "scripts.execution_methods.paired_interval", effects,
                        {"paired_columns": ["candidate", "comparator"]}, RESAMPLING)
        return {"blocks": len(effects), "estimate": result.value, "interval_95": result.interval,
                "arm_means": {cell: mean(values) for cell, values in sorted(arm_values.items())},
                "feed_contrasts": {name: mean(row[name] for row in effects)
                                   for name in ("candidate", "comparator")}}

    groups = defaultdict(list)
    for block in cells.values():
        split = {partitions[rid] for rid, _ in block.values()}
        if len(split) != 1:
            raise ValueError("Factorial preparation block crosses partitions")
        groups[split.pop()].append(block)
    return {"unit": "g/L", "all_blocks": summarize(cells.values()),
            "partitions": {name: summarize(blocks) for name, blocks in sorted(groups.items())}}


def lineage(rows, tables, partitions):
    groups = defaultdict(list)
    for rid, values in by_run(rows).items():
        run = tables["runs"][rid]
        passage = tables["lineages"][run["lineage"]]["passage"]
        root = founder(tables, run["lineage"])
        reads = {row["feature"].removeprefix("lineage-"): row["value"] for row in values}
        if len(reads) != 3 or len(values) != 3:
            continue
        groups[run["clone"], passage, root, partitions[rid]].append(reads)
    estimates = {}
    for (clone, passage, root, split), reads in sorted(groups.items()):
        count = sum(row["genotype-cells"] for row in reads)
        successes = sum(row["genotype-low-dosage"] for row in reads)
        if not 0 <= successes <= count or count <= 0:
            raise ValueError("Invalid eligible genotype count")
        estimates[clone, passage] = {
            "founder": root, "split": split, "value": successes / count,
            "interval_95": wilson(successes, count),
            "bulk_dosage": mean(row["bulk-copy-number"] for row in reads), "replicates": len(reads),
        }
    return estimates


def quality(task, rows, tables, config):
    clocks = config["clock_hours"]
    feed = {row["run"]: row["at"] for row in tables["events"].values()
            if row["run"] in task["runs"] and row["kind"] == "feed" and row["phase"] == "executed"
            and max(row["at"], row["available_at"]) <= clocks["investigation"]}
    analyst = defaultdict(dict)
    for rid, values in by_run(rows).items():
        for row in values:
            aliquot = metadata(tables, row["assay"])
            if aliquot["sample"] != tables["harvest_samples"][rid]:
                continue
            analyst[rid]["aggregate_" + aliquot["preparation"]] = row["value"]
    controls = sorted(rid for rid in analyst if feed.get(rid) == clocks["planned_feed"]
                      and "aggregate_prompt" in analyst[rid])
    cases = {rid: [other for other in controls if other != rid] for rid in sorted(analyst)
             if feed.get(rid) in {clocks["planned_feed"], clocks["late_feed"]}}
    complete = {rid: others for rid, others in cases.items() if others and set(analyst[rid]) == {
        "aggregate_prompt", "aggregate_delayed", "aggregate_protected"}}
    results = {rid: handling_reference(tables, analyst, rid, others, config)
               for rid, others in complete.items()}
    negative = next((rid for rid in results if feed[rid] == clocks["late_feed"]), None)
    if negative is None:
        raise ValueError("No eligible delayed-feed case for the existing missing-route control")
    # Missing-route inputs contain only the delayed value and normal prompt comparators.
    control = {rid: {"aggregate_prompt": analyst[rid]["aggregate_prompt"]} for rid in complete[negative]}
    control[negative] = {"aggregate_delayed": analyst[negative]["aggregate_delayed"]}
    masked = handling_reference(tables, control, negative, complete[negative], config, prompt_available=False)
    return results, complete, negative, masked


def partition_map(bundle, tranche):
    record = read(bundle / f"runner/{tranche}/assembled-partitions.json")
    return {rid: name for name, members in record["partitions"].items() for rid in members}


def run_context(bundle, task, rows, tables, evaluation):
    sqi = task["sqi"]
    reference = read(bundle / task["reference"])
    names = read(bundle / f"runner/{task['tranche']}/identity-map.json")
    if task["tranche"] == "core":
        estimates, summary = core(task, rows, tables)
        source = {v: reference[k][task["reference_field"]] for k, v in names["runs"].items()}
        tolerance = evaluation["tolerance"]
        errors = [abs(value - source[key]) for key, value in estimates.items()]
        matches = sum(error <= tolerance for error in errors)
        summary.update(compared=len(errors), matched=matches, max_absolute_error=max(errors, default=None),
                       tolerance=tolerance, mean_observed=mean(estimates.values()) if estimates else None)
        return ("abstained" if not errors else "matched" if matches == len(task["runs"]) else "failed",
                summary, estimates)
    if task["tranche"] == "media":
        result = media(task, rows, tables, partition_map(bundle, "media"))
        pinned = reference["contrasts"]["factorial"]
        overall = result["all_blocks"]
        result["observed_readback_error"] = abs(overall["estimate"] - pinned["observed"]["estimate"])
        result["interval_contains_model_reference"] = (
            overall["interval_95"][0] <= pinned["simulated"]["estimate"] <= overall["interval_95"][1])
        result["model_step_halving_change"] = pinned["step_halving_abs_change"]
        return "diagnostic", result, result
    if task["tranche"] == "lineage":
        estimates = lineage(rows, tables, partition_map(bundle, "lineage"))
        inverse = {v: k for k, v in names["clones"].items()}
        key = "genotype-low-dosage"
        errors, hits, samples = [], [], []
        for (clone, passage), result in estimates.items():
            truth = reference[inverse[clone]]["by_passage"][str(passage)]
            sample = truth["verification_sample"]
            fraction = truth["fractions"].get(key, 0)
            hits.append(result["interval_95"][0] <= fraction <= result["interval_95"][1])
            errors.append(abs(result["value"] - sample["counts"].get(key, 0) / sample["cells"]))
            samples.append({"clone": clone, "passage": passage, **result})
        trajectories = []
        for passage in sorted({row["passage"] for row in samples}):
            group = [row for row in samples if row["passage"] == passage]
            trajectories.append({"passage": passage, "mean_fraction": mean(row["value"] for row in group),
                                 "mean_bulk_dosage": mean(row["bulk_dosage"] for row in group)})
        restricted = lineage([row for row in rows if row["feature"] == "lineage-bulk-copy-number"],
                             tables, partition_map(bundle, "lineage"))
        changing = next(item["by_passage"] for item in reference.values() if item["regime"] == "masked-mixture")
        stable = next(item["by_passage"] for item in reference.values() if item["regime"] == "stable-mixture")
        equal_dosage = all(isclose(item["bulk_copies_per_cell"], stable[p]["bulk_copies_per_cell"])
                           for p, item in changing.items())
        if restricted or not equal_dosage or changing["30"]["fractions"] == stable["30"]["fractions"]:
            raise ValueError("Bulk-only ambiguity control failed")
        return "diagnostic", {
            "bulk_only_control": "insufficient_evidence", "clone_passages": len(samples), "founders": len({row["founder"] for row in samples}),
            "by_partition": dict(Counter(row["split"] for row in samples)),
            "mean_absolute_error_to_verification": mean(errors),
            "intervals_containing_model_fraction": sum(hits), "trajectories": trajectories,
        }, samples
    config = safe_load(QUALITY_CONFIG.read_text())
    estimates, cases, negative, masked = quality(task, rows, tables, config)
    ref = {v: reference[k] for k, v in names["runs"].items()}
    labels = {rid: handling_reference(tables, ref, rid, others, config)["result"]
              for rid, others in cases.items()}
    matches = sum(row["result"] == labels[rid] for rid, row in estimates.items())
    if (masked["result"] != "insufficient_evidence"
            or not isclose(sum(masked["source_only"]), sum(masked["handling_only"]), abs_tol=1e-12)):
        raise ValueError("Missing-route control returned a confident attribution")
    return "diagnostic", {
        "compared": len(estimates), "matched": matches, "unresolved": len(task["runs"]) - len(estimates),
        "discordant": len(estimates) - matches,
        "observed_labels": dict(Counter(row["result"] for row in estimates.values())),
        "negative_control": masked["result"],
    }, {"cases": estimates, "negative_case": negative, "control": masked}


def coverage_summary(ledger, records):
    weights = read(WEIGHTS)
    denominator = {key: {row[key] for row in ledger["pairs"]} for key in ("sq", "sqi")}
    scenarios = {"uniform_sq": weights["uniform_sq"], **{
        name: weights["scenarios"][name]["unknown_score_sensitivity"]["2.5"]
        for name in ("balanced", "scientific", "commercial")
    }}
    results = {}
    for status, included in {
        "tested": {"matched", "failed", "diagnostic", "abstained"},
        "matched": {"matched"},
        "advisory_eligible": {"matched"},
        "including_advisory_limited": {"matched", "diagnostic"},
    }.items():
        rows = [row for row in records if row["status"] in included
                and (not status.startswith("advisory") or row["qualification"] == "eligible")
                and (status != "including_advisory_limited" or row["qualification"] in {"eligible", "limited"})]
        sets = {key: {row[key] for row in rows} for key in denominator}
        weighted = {}
        for name, scenario in scenarios.items():
            weighted[name] = {}
            for key, identities in sets.items():
                values = scenario["weights"][key]
                weighted[name][key] = {
                    "covered_mass": fsum(values[identity] for identity in sorted(identities & values.keys())),
                    "pinned_mass": fsum(values[identity] for identity in sorted(denominator[key] & values.keys())),
                    "unweighted_ids": sorted(denominator[key] - values.keys()),
                }
        results[status] = {**{key: len(ids) for key, ids in sets.items()}, "weighted": weighted}
    return {"sq": len({row["sq"] for row in ledger["pairs"]}), "pairs": len(ledger["pairs"]),
            "generation": ledger["generation"], "execution": results,
            "priority_weights_sha256": checksum(WEIGHTS), "priority_status": weights["status"]}


def replay(bundle):
    manifest, inputs = verify_bundle(bundle)
    ledger = read(bundle / "runner/coverage.json")
    frozen = frozen_records(inputs["catalog"])
    evaluations = frozen["evaluations"]
    decisions, inputs["qualification"] = qualification(inputs, frozen)
    tasks = read(bundle / "runner/tasks.json")
    pairs = {row["sqi"]: row for row in ledger["pairs"]}
    if len(tasks) != len(FEATURES) or {task["sqi"] for task in tasks} != FEATURES.keys():
        raise ValueError("Unexpected #210 task roster")
    tables = analyst_tables(bundle, manifest)
    records, details = [], []
    for task in tasks:
        sqi = task["sqi"]
        pair = pairs[sqi]
        if (pair["evaluation"] != task["evaluation"] or task["context"] not in pair["generated_contexts"]
                or evaluations[task["evaluation"]]["instance_id"] != sqi):
            raise ValueError("Generated task and catalog do not reconcile")
        base = task["view"]
        views = {name: projected(tables, task, view, manifest["seed"])
                 for name, view in manifest["views"].items()}
        baseline = views[base]
        decision = decisions[sqi]
        if any(task[key] != decision[key] for key in ("sqi", "evaluation", "context", "view")):
            raise ValueError(f"#199 qualification key mismatch: {sqi}")
        if set(decision["views"]) != manifest["views"].keys() - {base}:
            raise ValueError(f"#199 qualification view mismatch: {sqi}")
        for view, rows in views.items():
            common = {key: task[key] for key in ("context", "sqi", "evaluation")}
            effect = "reference-complete" if view == base else decision["views"][view]["status"]
            row = {**common, "sq": pair["sq"], "view": view, "runs": len(task["runs"]),
                   "limitation": LIMITATIONS[sqi], "view_effect": effect,
                   "qualification": decision["decision"] if effect != "inapplicable" else "inapplicable",
                   "qualification_scope": decision["applicability"],
                   "reference_kind": decision["reference_kind"],
                   "reference_properties": {key: item["status"] for key, item in decision["properties"].items()}}
            if effect == "inapplicable":
                if rows != baseline:
                    raise ValueError(f"Inapplicable view changes analyst evidence: {sqi}/{view}")
                row.update(status="inapplicable", metrics={})
            else:
                if effect == "same_required_evidence" and rows != baseline:
                    raise ValueError(f"Expected identical analyst inputs: {sqi}/{view}")
                try:
                    status, summary, controlled = run_context(bundle, task, rows, tables,
                                                              evaluations[task["evaluation"]])
                except (ValueError, ArithmeticError, RuntimeError, subprocess.SubprocessError) as error:
                    status, summary = "error", {}
                    controlled = {"error_type": type(error).__name__, "reason": str(error)}
                row.update(status=status, metrics=summary)
                details.append({**common, "view": view, "analyst_sha256": digest(rows),
                                "reference_sha256": checksum(bundle / task["reference"]),
                                "controlled": controlled})
                if "negative_control" in summary or "bulk_only_control" in summary:
                    row["negative_control"] = {
                        "outcome": summary.get("negative_control", summary.get("bulk_only_control")),
                        "condition": decision["negative_control"]["condition"],
                        "qualification": decision["negative_control"]["decision"],
                    }
            records.append(row)
    scripts = ("run_v1_corpus", "run_evaluations", "execution_worker", "execution_methods",
               "evaluation_templates", "run_characterization_benchmarks", "corpus_views",
               "lineage_reference", "quality_study_evidence")
    inputs["code_sha256"] = {name: checksum(ROOT / "scripts" / f"{name}.py") for name in scripts}
    summary = {"version": "1.0.0", "state": "advisory-review-pending", "inputs": inputs,
               "coverage": coverage_summary(ledger, records), "records": records,
               "controlled_records_sha256": digest(details)}
    return summary, {"version": "1.0.0", "zone": "runner", "summary_sha256": digest(summary),
                     "inputs": inputs, "records": details}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bundle", type=Path)
    parser.add_argument("--check", action="store_true", help="Compare with the checked-in aggregate")
    parser.add_argument("--output", type=Path, help="Write safe aggregate JSON")
    parser.add_argument("--controlled-output", type=Path, help="Write local runner evidence outside the repository")
    args = parser.parse_args()
    if args.controlled_output and (args.controlled_output.resolve().is_relative_to(ROOT)
                                   or args.controlled_output.resolve().is_relative_to(args.bundle.resolve())):
        parser.error("Controlled output must be outside the repository and frozen bundle")
    if args.output and args.output.resolve().is_relative_to(args.bundle.resolve()):
        parser.error("Aggregate output must be outside the frozen bundle")
    summary, details = replay(args.bundle)
    data = json.dumps(summary, indent=2, sort_keys=True, allow_nan=False) + "\n"
    if args.output:
        args.output.write_text(data)
    if args.controlled_output:
        def private_file(path, flags):
            return os.open(path, flags, 0o600)

        with open(args.controlled_output, "x", opener=private_file) as stream:
            stream.write(json.dumps(details, indent=2, sort_keys=True, allow_nan=False) + "\n")
    if args.check and (OUTPUT / "summary.json").read_text() != data:
        raise SystemExit("Replay differs from the checked-in aggregate")
    print(f"{summary['inputs']['portable_verified']} portable and "
          f"{summary['inputs']['controlled_inventory_verified']} inventory payloads verified.")
    for row in summary["records"]:
        if row["status"] != "inapplicable":
            print(row["sqi"], row["view"], row["status"])
    return int(any(row["status"] == "error" for row in summary["records"]))


if __name__ == "__main__":
    raise SystemExit(main())
