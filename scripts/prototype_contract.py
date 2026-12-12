"""Check the small FEED bridge to #201. Emit counts and provenance only."""
from __future__ import annotations

import csv
import hashlib
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

if __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parent))

from validate_corpus_interfaces import ROOT, load_yaml
from validate_multimodal_entities import EXAMPLE, validate_entities, validate_register

PILOT = ROOT / "benchmarks/synthetic/prototype-v1"
PARAMETERS = ROOT / "benchmarks/synthetic/mechanism-design-v1/parameters.yaml"
RUNS = ("FC1-R01", "FC2-R06")
# Common to both arms. Do not project the arm-revealing h24 snapshot.
READS = {
    (0, "lactate_ref"): ("lactate_mmol_l", "mmol/L"),
    (48, "transcript_qpcr"): ("rna_relative", "relative"),
    (72, "vcd_counter"): ("vcd_billion_l", "billion_cell/L"),
    (72, "titer_probe"): ("harvest_titer_g_l", "g/L"),
    (72, "titer_hplc"): ("harvest_titer_g_l", "g/L"),
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read_csv(path):
    with path.open(newline="", encoding="utf-8") as stream:
        return list(csv.DictReader(stream))


def index_reads(wide, rows, protocol, parameters):
    """Check actual assay/time sets, including absence, before selecting any reads."""
    grid = protocol["generation"]["grid_hours"]
    require(grid == [0, 24, 48, 72] and parameters["sample_hour"] == 48
            and parameters["final_hour"] == 72
            and protocol["links"]["molecular"]["sampled_at_hours"] == 48, "unexpected clock")
    index = defaultdict(dict)
    for row in rows:
        run = row["run"]
        if run not in wide and row["study"] not in ("FEED", "FEED_OBS"):
            continue
        require(run in wide and all(row[key] == wide[run][key] for key in
                ("study", "campaign", "arm", "clone", "lineage", "passage")), f"{run}: identity mismatch")
        hour, method = float(row["sampled_at"]), row["assay"]
        lag = protocol["availability"].get(method + "_lag_hours", 0)
        require(float(row["available_at"]) == hour + lag and lag >= 0, f"{run}: wrong lag for {method}")
        require((hour, method) not in index[run], f"{run}: duplicate read")
        index[run][hour, method] = row

    mask = defaultdict(Counter)
    for run, row in wide.items():
        study, arm = row["study"], row["arm"]
        feed = protocol["studies"][study]["arms"][arm]["feed_hour"]
        # The diagnostic snapshots *after* events. Two events at h48 yield one snapshot.
        require(feed == {"early": 24, "late": 48}[arm], f"{study}: feed schedule changed")
        hours = {0, feed, parameters["sample_hour"], parameters["final_hour"]}
        expected = {(h, m) for h in hours for m in ("vcd_counter", "lactate_probe", "lactate_ref")}
        expected.update({(48, "transcript_qpcr"), (72, "titer_probe"), (72, "titer_hplc"), (72, "aggregate_sec")})
        require(index[run].keys() == expected, f"{run}: event schedule mismatch")
        mask[study][arm] += int((24, "vcd_counter") in index[run])
    return index, mask


def typed_slice(source, wide, reads, protocol, parameters):
    """Project two vessels. Keys encode the original run, time and method, never row order."""
    raw = source["tables"]
    doc = {key: source[key] for key in ("schema_version", "catalog_pin", "corpus_id", "status")}
    require(all(doc[k] == protocol[k] for k in ("catalog_pin", "corpus_id", "status"))
            and source["configuration"] == protocol["configuration"], "inconsistent prototype metadata")
    tables = {name: raw[name] for name in ("hosts", "constructs", "clones", "lineages")}
    doc.update(configuration="feed-contract", tables=tables)
    study = raw["studies"]["FEED"]
    tables["studies"] = {"FEED": dict(protocol=source["configuration"], time_origin=study["time_origin"],
                                      experimental_unit=study["experimental_unit"])}
    tables["cohorts"] = {"FEED": dict(study="FEED", label=study["assignment_mechanism"])}
    for table in ("arms", "runs", "events", "samples", "aliquots", "assays", "features",
                  "measurements", "harvests", "outcomes", "reporting"):
        tables[table] = {}
    matrix = dict(modality="transcript", assay_ids=[], feature_ids=["rna_relative"], cells=[])
    tables["matrices"] = {"transcript": matrix}
    alias = "vcd_million_ml"
    tables["features"][alias] = raw["features"][alias]
    require(raw["features"][alias]["unit"] == "10^6 cells/mL", "incorrect VCD alias unit")

    for run in RUNS:
        row, vessel = wide[run], raw["runs"][run]
        arm = "FEED-" + row["arm"]
        feed = protocol["studies"]["FEED"]["arms"][row["arm"]]["feed_hour"]
        require(vessel["study"] == row["study"] == "FEED" and vessel["arm"] == arm
                and all(vessel[k] == row[k] for k in ("clone", "lineage", "campaign"))
                and raw["lineages"][row["lineage"]]["passage"] == int(row["passage"])
                and raw["arms"][arm]["assignment"] == f"feed at hour {feed}", f"{run}: broken run join")
        tables["arms"][arm] = dict(cohort=raw["arms"][arm]["cohort"], assignment=row["arm"])
        tables["runs"][run] = {k: vessel[k] for k in ("arm", "clone", "lineage", "site", "campaign", "scale_l")}
        tables["runs"][run].update(block=row["campaign"], unit=run)

        # Dictionary requires positive recovered_l. Explicit full-recovery convention,
        # never an additional measured channel or a basis for a mass reconstruction.
        require(vessel["scale_l"] == parameters["initial_volume"], "inconsistent starting volume")
        volume = vessel["scale_l"] + parameters["feed_volume"] - parameters["sample_volume"]
        tables["reporting"][run] = dict(run=run, interval="h0-h72", stream_model="nominal",
                                         loss_model="assumed-full-recovery")
        for kind, hour, amount in (("feed", feed, parameters["feed_volume"]),
                                   ("withdrawal", 48, parameters["sample_volume"]), ("harvest", 72, volume)):
            tables["events"][f"{run}-{kind}"] = dict(run=run, kind=kind, phase="executed", at=hour,
                                                      available_at=hour, volume_l=amount)
        for hour, event in ((0, None), (48, f"{run}-withdrawal"), (72, f"{run}-harvest")):
            tables["samples"][f"{run}-h{hour}"] = dict(run=run, event=event, compartment="broth", sampled_at=hour)
        tables["harvests"][run] = dict(sample=f"{run}-h72", fraction="whole-broth", recovered_l=volume)

        for (hour, method), (feature, unit) in READS.items():
            read = reads[run][hour, method]
            spec = raw["features"][feature]
            units = (read["unit"], spec["unit"], protocol["assays"][method]["unit"])
            require(read["feature"] == feature and all(u == unit for u in units),
                    f"{run}/{method}: feature or unit mismatch")
            sample = f"{run}-h{hour}"
            key = f"{sample}-{method}"
            assay = raw["assays"][method]
            require(assay["method"] == method, f"{run}: method mismatch")
            tables["aliquots"][key] = dict(sample=sample, preparation="digital")
            tables["assays"][key] = dict(aliquot=key, method=method, batch=assay["batch"],
                                          modality=assay["modality"], available_at=float(read["available_at"]))
            cell = dict(value=float(read["value"]), state="observed", limit=None)
            # Split the long titer feature by method so selectors address real measurements.
            if method in ("titer_probe", "titer_hplc"):
                feature = method
                tables["outcomes"][key] = dict(harvest=run, measurement=key)
            tables["features"][feature] = spec
            if method == "transcript_qpcr":
                matrix["assay_ids"].append(key)
                matrix["cells"].append([cell])
            else:
                tables["measurements"][key] = dict(assay=key, feature=feature, **cell)
            if method == "vcd_counter":
                require(float(row[alias]) == float(row["vcd_final"]) == cell["value"], f"{run}: VCD alias mismatch")
                tables["measurements"][key + "-ml"] = dict(assay=key, feature=alias, **cell)
            if feature in ("titer_probe", "titer_hplc"):
                require(float(row[feature]) == cell["value"], f"{run}: titer join mismatch")
    return doc


def typed_register(legacy, doc, protocol):
    """Translate only observed alternatives. No mass or productivity target exists."""
    paths = {p["id"]: p for p in legacy["pathways"]}
    require(legacy["corpus_id"] == doc["corpus_id"] and len(paths) == len(legacy["pathways"]) == 4,
            "unexpected register identity or pathway count")
    register = {k: doc[k] for k in ("schema_version", "catalog_pin", "corpus_id", "status")}
    register["pathways"] = []
    for name, kind, target, alternate in (
        ("PW-vcd-unit-alias", "equivalent_representation", "vcd_billion_l", "vcd_million_ml"),
        ("PW-titer-assay-pair", "independent_measurement", "titer_probe", "titer_hplc"),
    ):
        path = paths[name]
        closure = path["closure"]
        pair = {target, alternate}
        require(path["kind"] == kind and set(path["elements"]) == set(closure["semantic_closure"]) == pair
                and closure["reporting_field_closure"] == [target]
                and path["target"] == ("harvest_titer_g_l" if kind == "independent_measurement" else target),
                f"{name}: selector or closure mismatch")
        entry = dict(id=name, kind=kind, target="feature." + target, route=["feature." + alternate],
                     information_categories=path["information_categories"],
                     closure={k: ["feature." + v for v in values] for k, values in closure.items()},
                     rationale=dict(basis="illustrative", note=path["rationale"]))
        if kind == "independent_measurement":
            evidence = path["measurement_independence"]
            require(all(protocol["assays"][m]["reference_standard"] == "RS1" for m in pair)
                    and evidence["methods_independent"]["status"] == "supported"
                    and evidence["errors_independent"]["status"] == "not_supported",
                    "titer method or shared error claim changed")
            entry["measurement_independence"] = {
                **evidence, "shared_bias_note": "RS1 is shared by design. Only independent read noise is "
                "simulated. Shared bias magnitude and error covariance are unverified."
            }
        register["pathways"].append(entry)
    require(paths["PW-rna-as-secretion-proxy"]["sufficiency"]["state"] == "assumed_untested"
            and set(paths["PW-harvest-titer"]["elements"]) == {"harvest_mass_g", "harvest_volume_l"},
            "review excluded pathways")
    return register


def audit(pilot=PILOT):
    analyst = pilot / "analyst"
    protocol = load_yaml(pilot / "protocol.yaml")
    dictionary = load_yaml(EXAMPLE / "dictionary.yaml")
    source = load_yaml(analyst / "entities.yaml")
    parameters = load_yaml(PARAMETERS)["diagnostic_parameters"]
    require(protocol["generation"]["mechanism_source"] == PARAMETERS.relative_to(ROOT).as_posix(),
            "mechanism path mismatch")
    values = {}
    for field in ("initial_volume", "feed_volume", "sample_volume", "sample_hour", "final_hour"):
        require(parameters[field]["unit"] == ("L" if field.endswith("volume") else "h"), f"{field}: wrong unit")
        values[field] = parameters[field]["value"]
    wide = {}
    for study, filename in (("FEED", "feed-runs.csv"), ("FEED_OBS", "feed-obs-runs.csv")):
        cohort = read_csv(analyst / filename)
        count = protocol["studies"][study]["runs_per_arm"]
        require(Counter(r["arm"] for r in cohort) == {"early": count, "late": count}, f"{study}: arm counts")
        for row in cohort:
            require(row["study"] == study and row["run"] not in wide, "duplicate or misplaced run")
            wide[row["run"]] = row
    reads, mask = index_reads(wide, read_csv(analyst / "measurements.csv"), protocol, values)
    doc = typed_slice(source, wide, reads, protocol, values)
    register = typed_register(load_yaml(analyst / "derivation-register.yaml"), doc, protocol)
    errors = validate_entities(doc, dictionary)
    errors.extend(validate_register(register, doc, dictionary))
    require(not errors, ", ".join(errors))
    return doc, register, mask


def evidence():
    doc, register, mask = audit()
    sources = [PILOT / "protocol.yaml", PARAMETERS, EXAMPLE / "dictionary.yaml"]
    sources.extend(PILOT / "analyst" / name for name in (
        "entities.yaml", "measurements.csv", "feed-runs.csv", "feed-obs-runs.csv", "derivation-register.yaml"))
    return {
        "version": "0.1.0", "schema_version": doc["schema_version"], "status": doc["status"],
        "catalog_commit": doc["catalog_pin"]["commit"], "h24_runs": mask,
        "counts": {name: len(rows) for name, rows in doc["tables"].items()},
        "resolved": [path["id"] for path in register["pathways"]],
        "unavailable": {"PW-harvest-titer": "no measured mass or recovery",
                        "PW-rna-as-secretion-proxy": "no observed target, sufficiency untested"},
        "source_sha256": {p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in sources},
        "slice_sha256": hashlib.sha256(json.dumps([doc, register], sort_keys=True, allow_nan=False).encode()).hexdigest(),
    }


if __name__ == "__main__":
    print(json.dumps(evidence(), indent=2, sort_keys=True))
