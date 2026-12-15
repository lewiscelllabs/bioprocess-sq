"""Replay #36 information withdrawals with the existing V1 methods and references."""

import argparse
from collections import Counter
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path

from benchmark_evidence import checksum
from catalog_yaml import safe_load
from check_analytical_fixtures import CHECKS, DIRECTORY, TEMPLATES, matches, replay as named_replay
from evaluation_contract import ROOT, load_yaml
from execution_plan import digest
from frozen_portfolio import frozen_records, git_text
from information_mask import drop_closure, project_rows
import run_v1_corpus as v1


LINKS_PATH = "benchmarks/analytical-fixtures/registry-links.yaml"
LINKS_COMMIT = "e4ea5b8b5b4a158535c3fd0c21368fbb9058f073"
LINKS_SHA = "af6009d2679d9e850d353154344eb264f41e5751aeda72297c0729056d3d8ef0"
PROTOCOL = DIRECTORY / "ablation.yaml"
DERIVATIONS = ROOT / "benchmarks/synthetic/entity-design/derivation-register.yaml"
OUTPUT = ROOT / "benchmarks/ablation/results.json"
MODES = ("reporting-field", "semantic-information")
TARGETS = {"SQI-0001": "vcd", "SQI-0002": "titer", "SQI-0003": "viability", "SQI-0017": "vcd"}


def pinned(path, commit, expected):
    data = git_text(ROOT, "show", f"{commit}:{path}").encode()
    if sha256(data).hexdigest() != expected:
        raise ValueError(f"Pinned input digest differs: {path}")
    return data


def subsets(fields):
    fields = sorted(fields)
    for count in range(len(fields) + 1):
        yield from map(frozenset, combinations(fields, count))


def route_outcome(fixture_id, route, retained, rows, options, requires, expected, tolerance):
    if not requires <= retained:
        return {"status": "tested-insufficient", "reason": "required-input-withdrawn"}
    # Whitelist the route's declared inputs. Clock entries for predictors are
    # available only if the associated column is in that projection.
    if "clocks" in options:
        options = {**options, "clocks": {key: value for key, value in options["clocks"].items()
                                         if key in requires}}
    observed, reasons = [], []
    for case, target in zip(rows, expected, strict=True):
        answer, reason = CHECKS[fixture_id](project_rows(case, retained - requires), options, route)
        if not reason and not matches(answer, target, tolerance):
            reason = "outside-tolerance"
        observed.append(answer)
        reasons.append(reason)
    return {"status": "tested-insufficient" if any(reasons) else "tested-sufficient",
            "observed": observed, "reasons": reasons}


def fixture_results(fixture_id, fixture, reference, plan, tolerance):
    fields = frozenset(fixture["columns"])
    source = [dict(zip(fixture["columns"], row, strict=True)) for row in fixture["rows"]]
    controls = [reference["controls"][key] for key in plan["reference_controls"]]
    expected = [control["value"] for control in controls]
    cases = [source if "row" not in control else [source[control["row"]]] for control in controls]
    options = fixture.get("options", {})
    declared = fixture.get("routes", {})
    routes = {route: set(spec.get("requires", declared.get(route, {}).get("requires", [])))
              for route, spec in plan["routes"].items()}
    categories = plan["field_burden_categories"]
    if set(categories) != fields or any(not needs or needs - fields for needs in routes.values()):
        raise ValueError(f"Invalid route dependencies: {fixture_id}")
    equivalent = [*fixture.get("semantic_equivalents", []), *plan.get("semantic_cuts", {}).values()]
    if any(set(a) & set(b) for a, b in combinations(equivalent, 2)):
        raise ValueError(f"Overlapping semantic groups: {fixture_id}")
    semantic = {group[0]: group for group in fixture.get("semantic_equivalents", [])}
    semantic.update(plan.get("semantic_cuts", {}))
    used = set().union(*map(set, semantic.values()))
    semantic.update({field: [field] for field in fields - used})
    modes = {}
    cache = {}
    for mode in MODES:
        universe = semantic if mode == "semantic-information" else {field: [field] for field in fields}
        records = []
        for keep in subsets(universe):
            cut = drop_closure((field for key in universe.keys() - keep for field in universe[key]),
                               fields=fields, mode=mode, equivalents=equivalent,
                               requires=plan.get("requires"))
            retained = fields - cut
            if retained not in cache:
                masked = [project_rows(case, cut) for case in cases]
                cache[retained] = {
                    route: route_outcome(fixture_id, route, retained, masked, options, needs,
                                         expected, tolerance)
                    for route, needs in routes.items()
                }
            outcomes = cache[retained]
            success = any(outcome["status"] == "tested-sufficient" for outcome in outcomes.values())
            records.append({"kept": sorted(keep), "retained_fields": sorted(retained),
                            "fixed_route_status": next(iter(outcomes.values()))["status"],
                            "route_recovery_status": "tested-sufficient" if success else "tested-insufficient",
                            "routes": outcomes})
        sufficient = [frozenset(row["kept"]) for row in records
                      if row["route_recovery_status"] == "tested-sufficient"]
        if not sufficient or records[-1]["fixed_route_status"] != "tested-sufficient":
            raise ValueError(f"Reference-complete analytical replay failed: {fixture_id}")
        minimal = [keep for keep in sufficient if not any(other < keep for other in sufficient)]
        minimum = min(map(len, minimal))
        modes[mode] = {
            "universe": universe, "tested_subsets": len(records), "subsets": records,
            "subsets_sha256": digest(records),
            "sufficient_subsets": len(sufficient),
            "inclusion_minimal": [sorted(keep) for keep in minimal],
            "minimum_cardinality": minimum,
            "global_minima": [sorted(keep) for keep in minimal if len(keep) == minimum],
            "necessary_across_recoveries": sorted(set.intersection(*(set(keep) for keep in sufficient))),
            "nonmonotone": any(
                good < set(row["kept"]) for good in minimal for row in records
                if row["route_recovery_status"] == "tested-insufficient"),
            "minimum_scope": "Enumerated universe, fixed assumptions and declared method routes.",
        }
    if "known_inclusion_minimal_sets" in reference:
        known = {frozenset(keep) for keep in reference["known_inclusion_minimal_sets"]}
        actual = modes["reporting-field"]
        if (known != {frozenset(keep) for keep in actual["inclusion_minimal"]}
                or actual["minimum_cardinality"] != reference["minimum_cardinality"]):
            raise ValueError("A7 did not reproduce the independently known optimum")
        actual["independent_optimum_verified"] = True
    return {
        "anchors": fixture["anchors"], "evidence_scope": "mechanism-only",
        "assumptions": fixture["assumptions"], "fixed_options": options,
        "field_burden_categories": plan["field_burden_categories"],
        "reference_controls": plan["reference_controls"], "derivation": reference["derivation"],
        "tolerance": tolerance, "fixed_route": next(iter(routes)),
        "route_requirements": {route: sorted(needs) for route, needs in routes.items()},
        "routes_exhausted": list(routes),
        "identifiability": ("A7 has independent missing-constraint witnesses for this finite decision."
                            if fixture_id == "A7" else "No general identifiability claim from method outcomes."),
        "modes": modes,
    }


def analytical(links, registry):
    inputs = load_yaml(DIRECTORY / "inputs.yaml")
    refs = load_yaml(DIRECTORY / "references.yaml")
    plan = load_yaml(PROTOCOL)
    controls = named_replay()
    named = {(row["fixture"], row["control"]): row for row in controls["controls"]}
    if (not all(row["matches_reference"] for row in named.values())
            or inputs["fixtures"].keys() != links["fixtures"].keys()
            or inputs["fixtures"].keys() != plan["fixtures"].keys()):
        raise ValueError("Analytical fixtures and named controls do not reconcile")
    results = {}
    for fixture, rows in inputs["fixtures"].items():
        joined = links["fixtures"][fixture]
        result = fixture_results(fixture, rows, refs["fixtures"][fixture],
                                 plan["fixtures"][fixture], refs["absolute_tolerance"])
        if set(rows["anchors"]) != joined["anchors"].keys():
            raise ValueError(f"Registry anchors changed: {fixture}")
        result["registry_links"] = {
            sqi: {"sq": registry["instances"][sqi]["sq_id"],
                  "evaluation": registry["instances"][sqi]["eval_id"], "roles": roles}
            for sqi, roles in joined["anchors"].items()
        }
        result["named_sets"] = {}
        for name, spec in joined["sets"].items():
            row = named[fixture, spec["control"]] if "control" in spec else {}
            if row and row["status"] != spec["status"]:
                raise ValueError(f"Named alternative changed: {fixture}/{name}")
            result["named_sets"][name] = {**row, **spec}
        result["controls"] = [row for (key, _), row in named.items() if key == fixture]
        results[fixture] = result
    return results, controls["input_sha256"]


def cutoff_routes(task, baseline, feature_ids, register):
    """Audit #201 design routes and the #210 remapped routes against this task."""
    target = TARGETS[task["sqi"]]
    scope_features = {row["feature"] for row in baseline}
    cut = set(scope_features)
    declarations, excluded = {}, {}
    for source, paths in register.items():
        for path in paths["pathways"]:
            selector = path["target"].removeprefix("feature.")
            key = f"{source}:{path['id']}"
            if selector.removeprefix("omics-") == target and selector.startswith("omics-"):
                excluded[key] = "different frozen study"
            if selector.removeprefix("core-") != target:
                continue
            closure = path["closure"]["semantic_closure"]
            declarations[key] = closure
            for element in closure:
                if element.startswith("feature."):
                    feature = element.removeprefix("feature.")
                    cut.update({feature, f"core-{feature}"} & feature_ids)
    if scope_features != v1.FEATURES[task["sqi"]]:
        raise ValueError("Unexpected bound observation features")
    return drop_closure(cut, fields=feature_ids, mode="semantic-information"), declarations, excluded


def eligible_corpus(bundle, task, tables, manifest, evaluation, accepted, register):
    view = manifest["views"][task["view"]]
    baseline = v1.projected(tables, task, view, manifest["seed"])
    features, declarations, excluded = cutoff_routes(task, baseline, tables["features"].keys(), register)
    # Only linkage metadata required for the retained assays can enter the
    # existing method. Values in other tables, including harvest mass, are absent.
    def replay(rows):
        assays = {row["assay"]: {"aliquot": tables["assays"][row["assay"]]["aliquot"]} for row in rows}
        metadata = {"assays": assays, "aliquots": {
            assay["aliquot"]: {"sample": tables["aliquots"][assay["aliquot"]]["sample"]}
            for assay in assays.values()
        }, "harvest_samples": {run: tables["harvest_samples"][run] for run in task["runs"]}}
        return v1.run_context(bundle, task, rows, metadata, evaluation)[:2]

    status, metrics = replay(baseline)
    if (status, metrics) != (accepted["status"], accepted["metrics"]) or status != "matched":
        raise ValueError(f"Frozen baseline mismatch: {task['sqi']}")
    # Reuse the freeze's observation operator and its existing view/cut handling.
    removed = {**view, "pathway_cuts": {**view["pathway_cuts"], **{f"ablation:{f}": f for f in features}}}
    reduced = v1.projected(tables, task, removed, manifest["seed"])
    if reduced or not baseline:
        raise ValueError(f"Unexpected retained inputs: {task['sqi']}")
    masked_status, masked_metrics = replay(reduced)
    if masked_status != "abstained":
        raise ValueError(f"Measurement withdrawal did not abstain: {task['sqi']}")
    return {
        "scope": "observed synthetic characterization", "test_status": "executed",
        "kind": "semantic-information", "burden_category": "measured-data",
        "removed_features": sorted(features), "derivation_closures_reviewed": declarations,
        "derivation_routes_excluded": excluded,
        "fixed_method": {"baseline": status, "masked": masked_status,
                         "baseline_metrics": metrics, "masked_metrics": masked_metrics},
        "recomputed_answerability": "unresolved-no-qualified-substitute",
        "reporting_field_substitution": "unsupported-no-qualified-alternate-representation",
        "identifiability": "The frozen method has no admitted measurement after masking. "
                           "No broader non-identifiability claim is made.",
        "population_size": len(task["runs"]),
        "population_sha256": digest(task["runs"]),
        "baseline_observations": len(baseline), "masked_observations": len(reduced),
        "reference_sha256": checksum(bundle / task["reference"]),
    }


def biological(bundle, links, handoff):
    manifest, inputs = v1.verify_bundle(bundle)
    for key in ("freeze_sha256", "portable_manifest_sha256", "coverage_sha256", "catalog"):
        if inputs[key] != handoff["inputs"][key]:
            raise ValueError(f"Bundle and accepted #211 handoff differ: {key}")
    frozen = frozen_records(inputs["catalog"])
    decisions, qualification = v1.qualification(inputs, frozen)
    if qualification != handoff["inputs"]["qualification"]:
        raise ValueError("Unexpected #199 qualification revision")
    tables = v1.analyst_tables(bundle, manifest)
    register = {"design": load_yaml(DERIVATIONS),
                "freeze": v1.read(bundle / "runner/derivation-register.json")}
    ledger = v1.read(bundle / "runner/coverage.json")
    tasks = v1.read(bundle / "runner/tasks.json")
    baselines = {r["sqi"]: r for r in handoff["records"] if r["view_effect"] == "reference-complete"}
    if len(tasks) != len(baselines) or {task["sqi"] for task in tasks} != baselines.keys():
        raise ValueError("Unexpected #211 context roster")
    results = {}
    for task in tasks:
        sqi = task["sqi"]
        accepted = baselines[sqi]
        decision = decisions[sqi]
        if any(task[key] != decision[key] or task[key] != accepted[key]
               for key in ("context", "evaluation", "view")) or decision["decision"] != accepted["qualification"]:
            raise ValueError(f"Task differs from accepted handoff: {sqi}")
        row = {key: accepted[key] for key in ("sq", "sqi", "evaluation", "context", "qualification",
                                               "qualification_scope", "reference_kind", "reference_properties")}
        row["availability_views"] = {r["view"]: r["view_effect"] for r in handoff["records"]
                                     if r["sqi"] == sqi and r["view"] != task["view"]}
        if decision["decision"] == "eligible":
            row.update(eligible_corpus(bundle, task, tables, manifest,
                                       frozen["evaluations"][task["evaluation"]], accepted, register))
        else:
            row.update(test_status="unsupported-limited-scope", reason=accepted["limitation"],
                       prior_negative_control=accepted.get("negative_control"))
        results[sqi] = row
    return {
        "freeze_sha256": inputs["freeze_sha256"],
        "verified_payloads": {"portable": inputs["portable_verified"],
                              "controlled": inputs["controlled_inventory_verified"]},
        "qualification": qualification,
        "handoff_coverage": handoff["coverage"],
        "coverage_ledger_sha256": inputs["coverage_sha256"],
        "catalog_denominators": {"sq": len({r["sq"] for r in ledger["pairs"]}), "sqi": len(ledger["pairs"])},
        "availability_counts": links["corpus"]["view_counts"],
        "intervention_counts": dict(Counter(row["test_status"] for row in results.values())),
        "registry_alternatives": links["registry_alternatives"],
        "corpus_substitution": links["corpus"]["alternatives"],
        "contexts": results,
        "derivation_register_sha256": {"design": checksum(DERIVATIONS),
                                      "freeze": checksum(bundle / "runner/derivation-register.json")},
    }


def report(bundle=None, *, include_subsets=False):
    links = safe_load(pinned(LINKS_PATH, LINKS_COMMIT, LINKS_SHA).decode())
    registry_pin = links["registry"]
    raw_registry = pinned(registry_pin["path"], registry_pin["commit"], registry_pin["sha256"])
    if checksum(ROOT / registry_pin["path"]) != registry_pin["sha256"]:
        raise ValueError("Working candidate registry differs from #262 pin")
    corpus_pin = links["corpus"]
    handoff = json.loads(pinned(corpus_pin["path"], corpus_pin["commit"], corpus_pin["sha256"]))
    fixtures, method_digests = analytical(links, json.loads(raw_registry))
    if not include_subsets:
        for result in fixtures.values():
            for mode in result["modes"].values():
                del mode["subsets"]
    inputs = {"links": {"commit": LINKS_COMMIT, "path": LINKS_PATH, "sha256": LINKS_SHA},
              "registry": registry_pin,
              "execution": {key: corpus_pin[key] for key in ("commit", "path", "sha256")},
              "sha256": {**method_digests, **{str(path.relative_to(ROOT)): checksum(path)
                         for path in (PROTOCOL, TEMPLATES, Path(__file__).resolve(),
                                      ROOT / "scripts/run_v1_corpus.py")}}}
    return {
        "version": 1, "inputs": inputs,
        "verified_catalog_sqis_by_analytical_fixtures": [],
        "burden_model": "Unit counts on the fixture-local universe. No cost or mapping to MIAYBE fields.",
        "analytical": fixtures,
        "biological": biological(bundle, links, handoff) if bundle else None,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    scope = parser.add_mutually_exclusive_group(required=True)
    scope.add_argument("--bundle", type=Path, help="Verified controlled #210 bundle")
    scope.add_argument("--fixtures-only", action="store_true")
    parser.add_argument("--include-subsets", action="store_true", help="Include every scored subset")
    parser.add_argument("--check", action="store_true", help="Match the checked-in full replay")
    args = parser.parse_args()
    if args.check and (not args.bundle or args.include_subsets):
        parser.error("--check requires --bundle and the default aggregate format")
    evidence = json.dumps(report(args.bundle, include_subsets=args.include_subsets), indent=2, sort_keys=True, allow_nan=False) + "\n"
    if args.check:
        if evidence != OUTPUT.read_text():
            raise SystemExit("Ablation replay differs from checked-in results")
        print("Ablation replay matches checked-in results.")
    else:
        print(evidence, end="")


if __name__ == "__main__":
    main()
