#!/usr/bin/env python3
"""Replay #199 diagnostics on an existing verified #210 bundle."""
import argparse
from collections import Counter, defaultdict
import json
import math
from pathlib import Path

from assemble_corpus import checksum, read_records, verify_candidate
from benchmark_qualification import ROOT, read_yaml, scientific_hash
from corpus_views import observations
from frozen_portfolio import frozen_records
from verify_portable_corpus import MANIFEST, RECEIPT, check_manifest, verify

DIRECTORY = Path("benchmarks/synthetic/assembly")
ASSESSMENTS = DIRECTORY / "qualification-assessments.yaml"
REPORT = DIRECTORY / "qualification-summary.json"
PRIORITIES = Path("review/priorities/v0.2/handoff-v0.2.1/weights.json")
CORE = {
    "SQI-0001": ("core-vcd", "cell/L", [0, 24, 48, 72, 96, 120]),
    "SQI-0002": ("core-titer", "g/L", [120]),
    "SQI-0003": ("core-viability", "fraction", [120]),
    "SQI-0017": ("core-vcd", "cell/L", [0, 24, 48, 72, 96, 120]),
}


def read_json(path):
    return json.loads(path.read_bytes())


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def index_rows(rows, field):
    groups = defaultdict(list)
    for row in rows:
        groups[row[field]].append(row)
    return groups


def analyst_tables(bundle, manifest):
    groups = index_rows([
        row for row in manifest["artifacts"] if row["role"] == "analyst" and "table" in row
    ], "table")
    tables = {}
    for name, entries in groups.items():
        tables[name] = {}
        for row in read_records(bundle, entries):
            tables[name][row.pop("id")] = row
    # All seven frozen estimands use scalar assays. Matrix content is verified
    # by the portable gate and belongs to a study without a scored context.
    tables["matrices"] = {}
    return tables


def reference_values(bundle, task, tranche, key):
    ids = read_json(bundle / f"runner/{tranche}/identity-map.json")[key]
    values = read_json(bundle / task["reference"])
    return {new: values[old] for old, new in ids.items() if old in values}


def core_checks(task, rows, tables, bundle):
    feature, unit, hours = CORE[task["sqi"]]
    groups = index_rows([r for r in rows if r["feature"] == feature and r["sampled_at"] in hours], "run")
    reference = reference_values(bundle, task, "core", "runs")
    harvest = {row["sample"] for row in tables["harvests"].values()}
    require(set(groups) == set(task["runs"]), "Missing core run")
    for run, values in groups.items():
        values.sort(key=lambda row: row["sampled_at"])
        require([row["sampled_at"] for row in values] == hours, "Unexpected core sampling window")
        require(all(row["state"] == "observed" and row["unit"] == unit
                    and row["available_at"] >= row["sampled_at"] for row in values), "Invalid core assay")
        if len(hours) == 1:
            assay = tables["assays"][values[0]["assay"]]
            require(tables["aliquots"][assay["aliquot"]]["sample"] in harvest, "Endpoint not linked to harvest")
        scale = {"cell/L": 1e-9, "fraction": 100, "g/L": 1}[unit]
        observed = [row["value"] * scale for row in values]
        require(all(math.isfinite(value) and value >= 0 and (unit != "fraction" or value <= 100)
                    for value in observed), "Core endpoint outside measurement scale")
        if task["sqi"] == "SQI-0017":
            derived = math.fsum((a + b) / 2 * (end - start) / 24
                                for a, b, start, end in zip(observed, observed[1:], hours, hours[1:]))
        else:
            derived = max(observed)
        require(math.isclose(derived, reference[run][task["reference_field"]], abs_tol=1e-9),
                "Core reference disagrees with observed derivation")
    return dict(required_readings=sum(map(len, groups.values())), reference_checks=len(groups),
                readings_unavailable_at_last_sample=sum(row["available_at"] > max(hours)
                                                        for group in groups.values() for row in group),
                last_sample_hour=max(hours), last_release_hour=max(r["available_at"] for group in groups.values()
                                                                    for r in group))


def partition_counts(bundle, tranche, runs):
    splits = read_json(bundle / f"runner/{tranche}/assembled-partitions.json")["partitions"]
    group_sets = {name: {runs[r]["block"] for r in members if r in runs} for name, members in splits.items()}
    require(sum(map(len, group_sets.values())) == len(set().union(*group_sets.values())),
            f"{tranche} groups cross partitions")
    require(set(runs) == {r for members in splits.values() for r in members if r in runs},
            f"{tranche} partition membership incomplete")
    return {name: len(groups) for name, groups in group_sets.items()}


def media_checks(task, rows, tables, bundle):
    runs = {r: tables["runs"][r] for r in task["runs"]}
    reference = read_json(bundle / task["reference"])["contrasts"]["factorial"]
    weights = reference["weights"]
    harvested_samples = {row["sample"] for row in tables["harvests"].values()}
    by_run = index_rows([r for r in rows if r["feature"] == "media-titer" and
                         tables["aliquots"][tables["assays"][r["assay"]]["aliquot"]]["sample"]
                         in harvested_samples], "run")
    require(set(by_run) == set(runs), "Missing factorial endpoint")
    blocks = defaultdict(dict)
    schedules = defaultdict(list)
    for event in tables["events"].values():
        if event["run"] in runs and event["phase"] == "executed" and event["kind"] == "feed":
            schedules[event["run"]].append(event["at"])
    for run, endpoints in by_run.items():
        endpoint, = endpoints
        require(endpoint["sampled_at"] == 72 and endpoint["available_at"] >= 72
                and endpoint["state"] == "observed" and endpoint["unit"] == "g/L",
                "Unexpected factorial assay")
        arm = runs[run]["arm"]
        require(tables["arms"][arm]["assignment"] == "randomized-within-block", "Unexpected factorial assignment")
        block = blocks[runs[run]["block"]]
        label = arm.removeprefix("media-factorial-")
        require(label not in block, "Duplicate factorial arm within block")
        block[label] = endpoint["value"]
    require(len({tuple(sorted(hours)) for hours in schedules.values()}) == 1 and schedules.keys() == runs.keys(),
            "Factorial executed feed times differ")
    require(all(set(block) == weights.keys() for block in blocks.values()), "Incomplete factorial block")
    contrast = math.fsum(math.fsum(block[arm] * weight for arm, weight in weights.items())
                         for block in blocks.values()) / len(blocks)
    require(math.isclose(contrast, reference["observed"]["estimate"], abs_tol=1e-9),
            "Factorial observed reference disagrees with block contrast")
    return dict(complete_blocks=len(blocks), cells_per_block=len(weights), required_readings=len(by_run),
                independent_blocks_by_source_partition=partition_counts(bundle, "media", runs),
                reference_checks=1)


def lineage_checks(task, rows, tables, bundle):
    runs = {r: tables["runs"][r] for r in task["runs"]}
    reference = reference_values(bundle, task, "lineage", "clones")
    counts = {r: {} for r in runs}
    for row in rows:
        feature = row["feature"].removeprefix("lineage-")
        if feature.startswith("genotype-") or feature == "bulk-copy-number":
            require(row["state"] == "observed" and row["available_at"] >= row["sampled_at"],
                    "Missing or invalid lineage observation")
            require(feature not in counts[row["run"]], "Duplicate lineage feature")
            counts[row["run"]][feature] = row["value"]
    for values in counts.values():
        require("bulk-copy-number" in values and values["genotype-cells"] > 0
                and sum(values["genotype-" + genotype] for genotype in
                        ("ancestral", "low-dosage", "high-dosage")) == values["genotype-cells"],
                "Genotype counts do not reconcile")
    clone_passages = Counter((run["clone"], tables["lineages"][run["lineage"]]["passage"])
                             for run in runs.values())
    require(all(count == 2 for count in clone_passages.values()), "Unexpected vessels per clone passage")
    require(set(reference) == {clone for clone, _ in clone_passages}, "Incomplete lineage reference")
    require(all(str(passage) in reference[clone]["by_passage"]
                and reference[clone]["by_passage"][str(passage)]["verification_sample"]
                for clone, passage in clone_passages), "Missing independent verification sample")
    masked = next(row for row in reference.values() if row["regime"] == "masked-mixture")
    stable = next(row for row in reference.values() if row["regime"] == "stable-mixture")
    require(all(math.isclose(row["bulk_copies_per_cell"], stable["by_passage"][p]["bulk_copies_per_cell"])
                for p, row in masked["by_passage"].items())
            and masked["by_passage"]["30"]["fractions"] != stable["by_passage"]["30"]["fractions"],
            "Bulk-only ambiguity witness failed")
    return dict(founders=len({run["block"] for run in runs.values()}), clones=len(reference),
                clone_passages=len(clone_passages), vessels_per_clone_passage=2,
                founders_by_source_partition=partition_counts(bundle, "lineage", runs),
                required_readings=sum(map(len, counts.values())), bulk_only_ambiguity=True)


def quality_checks(task, rows, tables, bundle):
    ref = reference_values(bundle, task, "quality", "runs")
    groups = defaultdict(dict)
    harvest_samples = {row["sample"] for row in tables["harvests"].values()}
    for row in rows:
        if row["feature"] != "quality-aggregate_sec":
            continue
        aliquot = tables["aliquots"][tables["assays"][row["assay"]]["aliquot"]]
        require(aliquot["sample"] in harvest_samples and row["state"] == "observed"
                and row["available_at"] >= row["sampled_at"], "Invalid quality harvest reading")
        preparation = aliquot["preparation"]
        group = groups[row["run"]]
        require(preparation not in group, "Repeated quality preparation")
        group[preparation] = (row, aliquot["sample"])
    require(groups.keys() == set(task["runs"]), "Missing handling endpoint")
    for run, group in groups.items():
        require(set(group) == {"prompt", "delayed", "protected"}
                and len({sample for _, sample in group.values()}) == 1, "Unmatched sibling aliquots")
        require(group["prompt"][0]["available_at"] <= group["delayed"][0]["available_at"],
                "Prompt comparator releases after delayed aliquot")
        require(all(math.isclose(row["value"], ref[run]["aggregate_" + prep], abs_tol=0.003)
                    for prep, (row, _) in group.items()), "Separate synthetic aggregate reads disagree beyond error bounds")
    # Restrict the diagnostic to the delayed observation. The same excess
    # can be entirely source-associated or entirely handling-associated.
    excess = [group["delayed"][0]["value"] - group["prompt"][0]["value"] for group in groups.values()]
    require(any(delta > 0 for delta in excess), "No delayed excess to challenge")
    witness = read_json(bundle / "runner/quality/summary.json")["handling"]["missing_route"]
    require(witness == {"both_worlds_agree": True, "result": "insufficient_evidence"},
            "Expected delayed-only ambiguity")
    return dict(matched_harvests=len(groups), preparations_per_harvest=3,
                required_readings=3 * len(groups), delayed_only_ambiguity=True)


CHECKS = {"core": core_checks, "media": media_checks, "lineage": lineage_checks, "quality": quality_checks}


def view_checks(task, tables, manifest, baseline, features):
    def required(rows):
        hours = CORE[task["sqi"]][2] if task["sqi"] in CORE else None
        return [r for r in rows if r["feature"] in features and (hours is None or r["sampled_at"] in hours)]

    runs = set(task["runs"])
    studies = {tables["cohorts"][tables["arms"][tables["runs"][r]["arm"]]["cohort"]]["study"]
               for r in runs}
    baseline_required = required(baseline)
    results = {}
    for name, view in manifest["views"].items():
        if name == task["view"]:
            continue
        selectors = [rule["select"] for rule in view["rules"]]
        if not any(select.get("study") in studies or
                   any(row["feature"] == select.get("feature") for row in baseline) for select in selectors):
            results[name] = {"status": "inapplicable"}
            continue
        changed = list(observations(tables, view, manifest["seed"], runs=runs))
        required_rows = required(changed)
        require(required_rows == baseline_required, f"{task['sqi']} {name} changed required evidence")
        results[name] = dict(status="same_required_evidence",
                             same_required_readings=len(required_rows),
                             changed_auxiliary_readings=sum(before != after for before, after in
                                                            zip(baseline, changed, strict=True)))
    return results


def weighted_coverage(root, questions, contexts):
    # #97 is provisional. Its older SQI allocation omits one frozen pair.
    # Project the SQ weights only, against the entire matching SQ universe.
    path = root / PRIORITIES
    priority = read_json(path)
    selections = {status: {r["sq"] for r in contexts if r["decision"] in statuses}
                  for status, statuses in (("eligible", {"eligible"}), ("including_limited", {"eligible", "limited"}))}
    scenarios = {}
    for name in ("balanced", "scientific", "commercial"):
        ranges = {key: [] for key in selections}
        for scenario in priority["scenarios"][name]["unknown_score_sensitivity"].values():
            weights = (scenario.get("weights") or {}).get("sq", {})
            if weights:
                require(weights.keys() == questions.keys() and math.isclose(sum(weights.values()), 1),
                        "Priority weights differ from the frozen SQ denominator")
                for key, selection in selections.items():
                    ranges[key].append(sum(weights[sq] for sq in sorted(selection)))
        scenarios[name] = {key: [min(values), max(values)] for key, values in ranges.items()}
    return dict(source_sha256=checksum(path), source_catalog_commit=priority["catalog_commit"],
                status=priority["status"], sq_only=scenarios)


def evaluate(bundle):
    receipt = read_json(RECEIPT)
    entries = check_manifest(read_json(MANIFEST), receipt)
    failures = [path for path, error in verify(bundle, entries) if error]
    require(not failures, f"Portable inventory failed for {', '.join(failures)}")
    manifest = verify_candidate(bundle, receipt["manifest"]["sha256"], freeze=True, portable=True)
    ledger_path = bundle / "runner/coverage.json"
    require(checksum(ledger_path) == receipt["coverage"]["sha256"], "Coverage ledger differs from receipt")
    ledger = read_json(ledger_path)
    frozen = frozen_records(receipt["catalog_pin"])
    tasks = read_json(bundle / "runner/tasks.json")
    generated = {(r["sq"], r["sqi"], r["evaluation"], context)
                 for r in ledger["pairs"] for context in r["generated_contexts"]}
    require(len(tasks) == len(generated) == receipt["coverage"]["generated_contexts"]
            and {(frozen["instances"][t["sqi"]]["question_id"], t["sqi"], t["evaluation"], t["context"])
                 for t in tasks} == generated, "Task context inventory differs from ledger")
    assessments = read_yaml(ROOT / ASSESSMENTS)
    require(set(assessments["contexts"]) == {t["sqi"] for t in tasks}, "Assessment inventory differs from freeze")
    tables = analyst_tables(bundle, manifest)
    oracle = {r["path"] for r in manifest["artifacts"] if r["role"] == "oracle"}
    contexts = []
    for task in tasks:
        sqi = task["sqi"]
        sq = frozen["instances"][sqi]["question_id"]
        require(task["reference"] in oracle and task.get("reference_manifest", task["reference"]) in oracle,
                "Reference outside controlled role")
        baseline = list(observations(tables, manifest["views"][task["view"]], manifest["seed"], runs=set(task["runs"])))
        diagnostics = CHECKS[task["tranche"]](task, baseline, tables, bundle)
        assessment = {**assessments["contexts"][sqi]}
        features = set(assessment.pop("diagnostic_features"))
        runs = [tables["runs"][r] for r in task["runs"]]
        controls = assessment.pop("negative_control", None)
        if controls:
            controls = {**controls, "reference_kind": "analytic", "properties": {
                "reference_correctness": dict(
                    status="supported", evidence=controls["reason"],
                    assumptions=["The restricted observation exposes only the stated measurement route."],
                    uncertainty="The equality is conditional on the stated synthetic witness."),
                "computational_independence": dict(
                    status="supported", evidence="The ambiguity comparison is established separately from the evaluated method.",
                    assumptions=["Administrative and scorer data are excluded."],
                    uncertainty="Exposure of additional measurements can change the result."),
                "estimand_identifiability": dict(
                    status="not_supported", evidence=controls["reason"],
                    assumptions=["Only the deliberately restricted observation is permitted."],
                    uncertainty="The full reference-complete view is assessed separately."),
            }}
        contexts.append(dict(**assessment, sq=sq, sqi=sqi, evaluation=task["evaluation"], context=task["context"],
                             sqi_sha256=scientific_hash(frozen["instances"][sqi]),
                             evaluation_sha256=scientific_hash(frozen["evaluations"][task["evaluation"]]),
                             view=task["view"], scope=task["scope"], negative_control=controls,
                             diagnostics=dict(vessels=len(runs), declared_units=len({r["unit"] for r in runs}),
                                              blocks=len({r["block"] for r in runs}), **diagnostics),
                             views=view_checks(task, tables, manifest, baseline, features)))
    dispositions = dict(Counter(r["generation_status"] for r in ledger["pairs"]))
    require(dispositions == receipt["coverage"]["generation"], "Coverage disposition totals changed")
    coverage = {}
    for status in ("eligible", "limited", "unsuitable"):
        rows = [r for r in contexts if r["decision"] == status]
        coverage[status] = {k: len({r[k] for r in rows}) for k in ("sq", "sqi", "context")}
    for status in ("pending", "unsupported"):
        rows = [r for r in ledger["pairs"] if r["generation_status"] == status]
        coverage[status] = {k: len({r[k] for r in rows}) for k in ("sq", "sqi")}
    return dict(version=assessments["version"], rubric_sha256=checksum(ROOT / ASSESSMENTS),
                freeze_id=receipt["id"], freeze_manifest_sha256=receipt["manifest"]["sha256"],
                generator_commit=receipt["generator_commit"], coverage_sha256=receipt["coverage"]["sha256"],
                portable_manifest_sha256=checksum(MANIFEST), portable_payloads=len(entries),
                catalog_pin=receipt["catalog_pin"], reviewer=assessments["reviewer"],
                coverage=coverage, weighted=weighted_coverage(ROOT, frozen["questions"], contexts),
                contexts=contexts), ledger_path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bundle", type=Path)
    parser.add_argument("--check", action="store_true", help="Require exact agreement with the reviewed summary")
    parser.add_argument("--ledger-output", type=Path, help="Copy the unmodified coverage ledger to a private file")
    args = parser.parse_args()
    summary, ledger_path = evaluate(args.bundle)
    serialized = json.dumps(summary, sort_keys=True, indent=2) + "\n"
    if args.check:
        require(serialized == (ROOT / REPORT).read_text(), "Qualification summary differs from replay")
        print(f"Verified {summary['portable_payloads']} portable payloads and {len(summary['contexts'])} qualification records")
    else:
        print(serialized, end="")
    if args.ledger_output:
        with args.ledger_output.open("xb") as output:
            output.write(ledger_path.read_bytes())


if __name__ == "__main__":
    main()
