#!/usr/bin/env python3
"""Bounded MIAYBE-first reuse of the existing synthetic SQI-0001 profile.

No oracle enters reporting, mapping, CDM loading or the evaluated method.
"""
import argparse
from collections import Counter, defaultdict
from contextlib import closing
import csv
from decimal import Decimal, InvalidOperation
from hashlib import sha256
import io
import json
import math
from pathlib import Path

from jsonschema import ValidationError
import yaml

from check_reporting_specification import load_provisional
from check_miaybe_interface import assess_claim
from terroir_cdm import ROOT, VERSION, assert_valid, exact_time_us, insert_rows, new_database
from terroir_analytical import query
from terroir_corpus import BASIS, FEATURE, GRID, UNIT
from run_template_pilot import build_analyst_bundle
from run_evaluations import invoke, score

VERSION_INPUT = "0.1.0"
SOURCE_DIR = ROOT / "synthetic/miaybe-demo"
MAPPING = SOURCE_DIR / "source-mappings.json"
BASE = "2db297c482d02e741b361c14cdc6a263b386927f"
EVAL_DIR = ROOT / "benchmarks/evaluation"
SCALE = {"cell/L": 1, "10^6 cells/mL": 10**9}
HOUR_US = 3600 * 10**6
OUTPUT_UNIT = "10^6 cells/mL"
CONTRACT = "BIND-0001-primary"  # Registered baseline binding, not P2 corpus context.
REV = "1"


def digest(value):
    return sha256(json.dumps(value, sort_keys=True, allow_nan=False).encode()).hexdigest()


def file_hash(path):
    return sha256(path.read_bytes()).hexdigest()


def reporting_contract():
    spec, contract, definitions, _ = load_provisional()
    return spec, contract, definitions


class InputError(ValueError):
    """Invalid source/unsupported semantic binding, not a scientific finding."""


def need(condition, detail):
    if not condition:
        raise InputError(detail)


def mapping_document():
    data = json.loads(MAPPING.read_text())
    need(data["version"] == VERSION_INPUT and data["accepted_base"] == BASE, "Unsupported source mapping revision")
    return data


def gap(report, code, detail, *, classification="missing-information", target=None):
    report["validation"]["gaps"].append(dict(code=code, classification=classification,
                                              detail=detail, target=target))


def source_rows(source, mapping, report):
    """Extract only registered columns. Preserve native cell lexeme and locator."""
    reader = csv.DictReader(io.StringIO(source["csv"]), strict=True)
    need(reader.fieldnames == mapping["columns"], "Unexpected or ambiguous CSV columns")
    records = []
    for row_no, row in enumerate(reader, 2):
        need(None not in row and all(v is not None for v in row.values()), "Malformed CSV row")
        unit = row[mapping["unit_column"]].strip()
        if not unit:
            gap(report, "unit-identity", "Source vessel identity absent", target=f"row:{row_no}")
            continue
        entries = ([(mapping["value_column"], row[mapping["time_column"]])]
                   if "time_column" in mapping else mapping["time_columns"].items())
        for col, raw_time in entries:
            records.append(dict(unit=unit, time=raw_time, raw=row[col],
                                locator=f"row:{row_no}/column:{col}"))
    if not records:
        gap(report, "no-observations", "No linked observation rows", classification="missing-measurement")
    return records


def effective_metadata(source, mapping, report):
    """A selected local versioned dictionary can recover omitted metadata.

    Without it, only explicit source declarations are used. Neither headers
    nor numeric magnitude are a semantic resolver. Conflicts fail closed.
    """
    supplied = source["metadata"]
    dictionary = mapping["dictionary"]
    need(isinstance(supplied, dict) and set(supplied) <= (set(dictionary) - {"id"}) | {"dictionary_id"},
         "Unexpected source metadata keys")
    linked = supplied.get("dictionary_id")
    need(linked is None or linked == dictionary["id"], "Unknown/incompatible dictionary reference")
    effective = {}
    for field, expected in dictionary.items():
        if field == "id":
            continue
        provided = supplied.get(field)
        if linked and provided is not None:
            need(provided == expected, f"Conflicting dictionary declaration: {field}")
        value = expected if linked else provided
        if value is None or value == "":
            gap(report, field, "Explicit source fact or qualified local dictionary required")
        else:
            # This is a declared source-local test binding, not term matching.
            need(value == expected, f"Unqualified or incompatible source semantic: {field}")
            effective[field] = value
    return effective, bool(linked)


def normalize(rows, metadata, report):
    seen = set()
    result = []
    for row in rows:
        try:
            entered_time = Decimal(row["time"])
        except InvalidOperation as exc:
            raise InputError("Invalid elapsed time") from exc
        need(entered_time.is_finite(), "Invalid elapsed time")
        us = exact_time_us(row["time"], metadata["time_scale"], "elapsed")
        need(us is not None and us % HOUR_US == 0 and us // HOUR_US in GRID,
             "Time must be actual collection on the registered day 0–5 grid")
        key = (row["unit"], us)
        need(key not in seen, "Ambiguous repeated vessel/time observation")
        seen.add(key)
        need(row["unit"] == "R01", "Out of scope: registered fixture is vessel R01")
        raw = row["raw"]
        if not raw.strip():
            gap(report, "missing-observed-value", "No measurement; manual metadata cannot recover it",
                classification="missing-measurement", target=row["locator"])
            numeric = None
        else:
            try:
                number = Decimal(raw)
                numeric = float(number)
            except (InvalidOperation, OverflowError, ValueError) as exc:
                raise InputError("Invalid observed numeric value") from exc
            need(number.is_finite() and math.isfinite(numeric) and numeric >= 0
                 and (number == 0 or numeric > 0)
                 and math.isfinite(numeric * SCALE[metadata["native_unit"]]), "Invalid observed VCD")
        result.append({**row, "us": us, "numeric": numeric,
                       "canonical": None if numeric is None else numeric * SCALE[metadata["native_unit"]]})
    for unit in {row["unit"] for row in rows}:
        missing = set(GRID) - {r["us"] // HOUR_US for r in result if r["unit"] == unit}
        if missing:
            gap(report, "incomplete-grid", f"Missing observation hours: {sorted(missing)}",
                classification="missing-measurement", target=unit)
    return result


def locator(row):
    # Source declaration attests one sample and one assay at each actual time.
    # Qualified compound IDs are not row indices and do not assert an aliquot.
    return f"{row['unit']}/hour-{row['us'] // HOUR_US}"


def assess_reporting(rows, metadata, linked, spec, contract, definitions, report, source):
    """Apply finalized #271 conditions to independently checked source occurrences.

    Only reached after the relevant source binding, exact cardinality, quantity
    and clock checks above succeed. For the bounded synthetic local dictionary,
    the inspected declaration is the source—not a guessed external resolver.
    """
    by_role = {e["role"]: e for e in spec["elements"]}
    rows_by_id = {r["proposal_id"]: r for r in contract["elements"]}
    study = metadata["study_id"]
    dictionary_ref = dict(artifact=str(MAPPING.relative_to(ROOT)), revision=file_hash(MAPPING),
                          record=source["mapping_id"] + "/dictionary")
    metadata_ref = dict(artifact="input/metadata", revision=digest(source["metadata"]),
                        record="explicit-source-declaration")
    context_ref = dictionary_ref if linked else metadata_ref
    data_ref = dict(artifact="input/csv", revision=report["mapping"]["source_sha256"], record="CSV")

    def claim(role, target, value, mode, ref, inputs=()):
        e = by_role[role]
        flag = e["required_when"].get("flag")
        c = dict(id=f"{e['id']}/{target}", proposal_id=e["id"],
                 target=dict(study=study, entity=e["entity"], record=target, record_version=REV),
                 context={flag: True} if flag else {}, status="provided", value=value,
                 pathway=mode, source=ref, expected="candidate-satisfied")
        check_keys = (set(contract["common_checks"]) | set(rows_by_id[e["id"]]["role_checks"])
                      | set(contract["pathways"][mode]["checks"]))
        c["checks"] = {k: {"state": "supported",
                            "evidence_ref": ref["artifact"] + "#" + ref["record"]}
                       for k in sorted(check_keys)}
        c["checks"]["target_binding"]["evidence_ref"] = (
            "input/csv#" + target + "; " + str(MAPPING.relative_to(ROOT)) + "#" + source["mapping_id"])
        if mode in ("automatic", "derived"):
            c["transform"] = dict(id=source["mapping_id"], revision=VERSION_INPUT,
                                  inputs=list(inputs))
        if mode == "manual":
            c["alternatives"] = {
                "existing": {"state": "unavailable", "reason": "No dictionary selected for this source", "evidence_ref": "input/metadata"},
                "automatic": {"state": "unqualified", "reason": "Headers alone do not establish meaning", "evidence_ref": "input/csv"},
                "derived": {"state": "unqualified", "reason": "Meaning cannot be derived from observed numbers", "evidence_ref": "input/csv"},
                "external": {"state": "not-applicable", "reason": "No external resolver in this fixture",
                             "evidence_ref": str(MAPPING.relative_to(ROOT))}
            }
        outcome = assess_claim(c, contract, definitions)
        report["validation"]["claims"].append({"claim": c, "disposition": outcome,
                                               "evidence": "source-binding-checked"})
        if outcome != "candidate-satisfied":
            gap(report, outcome, "Reporting acceptance did not pass", target=target)
        else:
            report["validation"]["pathway_counts"][mode] += 1

    for unit in sorted({r["unit"] for r in rows}):
        claim("unit-id", unit, {"namespace": study, "id": unit},
              "automatic" if linked else "manual", data_ref if linked else context_ref,
              [data_ref, context_ref])
        claim("time-origin", unit + "/clock",
              {"clock_id": unit + "/clock", "scope": "experimental-unit", "unit_ref": unit,
               "event": metadata["clock_origin"]}, "existing" if linked else "manual", context_ref)
    for row in rows:
        ref = {**data_ref, "record": row["locator"]}
        claim("measurement-unit", locator(row),
              {"system": "local", "code": metadata["native_unit"],
               "quantity_kind": metadata["quantity_kind"], "basis": metadata["basis"]},
              "existing" if linked else "manual", context_ref)
        claim("sample-time", locator(row),
              {"elapsed": row["us"] // HOUR_US, "unit": "h",
               "clock_id": row["unit"] + "/clock"},
              "derived" if metadata["time_scale"] == "d" else "automatic", ref, [ref, context_ref])
    # Evaluate conditional claims only at actual represented grains. There
    # are no material-use or culture-phase records to which claims could attach.
    for e in spec["elements"]:
        flag = e["required_when"].get("flag")
        if flag is None or flag in {"numeric_observation", "timed_observation"}:
            continue
        if e["entity"] == "experimental-unit":
            targets = sorted({r["unit"] for r in rows})
        elif e["entity"] == "observation":
            targets = [locator(r) for r in rows]
        else:
            continue
        for target in targets:
            c = dict(id=f"{e['id']}/{target}", proposal_id=e["id"],
                     target=dict(study=study, entity=e["entity"], record=target, record_version=REV),
                     context={flag: False}, status="not-applicable",
                     reason="Not required by this registered retrospective observed-profile estimand",
                     expected="not-applicable")
            report["validation"]["claims"].append({"claim": c,
                "disposition": assess_claim(c, contract, definitions), "evidence": "registered-use-context"})


def scope_applicability(spec, report):
    # This is the explicit registered use context, not universal field necessity.
    for e in spec["elements"]:
        flag = e["required_when"].get("flag")
        applies = flag is None or flag in {"numeric_observation", "timed_observation"}
        report["validation"]["applicability"].append({
            "proposal_id": e["id"], "flag": flag, "disposition": "applicable" if applies else "not-applicable",
            "scope": "registered retrospective observed-grid peak"
        })


def report_missing_claims(rows, metadata, spec, contract, definitions, report):
    """Evaluate an unresolved role only where a traceable target exists."""
    study = metadata.get("study_id")
    if study is None:
        return  # no guessed target study
    by_role = {e["role"]: e for e in spec["elements"]}
    fields = {"unit-id": {"unit_kind", "linkage"}, "measurement-unit": {"quantity_kind", "basis", "native_unit"},
              "sample-time": {"time_scale", "time_kind"}, "time-origin": {"clock_origin"}}
    for role, prerequisites in fields.items():
        if prerequisites <= metadata.keys():
            continue
        e = by_role[role]
        flag = e["required_when"].get("flag")
        targets = ({r["unit"] for r in rows} if role == "unit-id" else
                   {r["unit"] + "/clock" for r in rows} if role == "time-origin" else
                   {r["locator"] for r in rows})
        for target in sorted(targets):
            c = dict(id=f"{e['id']}/{target}", proposal_id=e["id"],
                     target=dict(study=study, entity=e["entity"], record=target, record_version=REV),
                     context={flag: True} if flag else {}, status="unknown",
                     reason="Missing source declaration: " + ", ".join(sorted(prerequisites - metadata.keys())),
                     expected="unresolved-value")
            report["validation"]["claims"].append({"claim": c,
                "disposition": assess_claim(c, contract, definitions), "evidence": "unresolved-source"})


def canonical_query(rows, metadata, report):
    """Load real TERROIR tables with exact source grain and original lexemes."""
    study, native = metadata["study_id"], metadata["native_unit"]
    store = defaultdict(dict)

    def add(table, key, **record):
        need(store[table].setdefault(key, record) == record, f"Conflict in {table}")
        return key

    def artifact(key, namespace, revision, sha, access):
        add("source_artifact", key, artifact_id=key, source_namespace=namespace,
            revision=revision, sha256=sha, access_class=access)

    def record(key, artifact_id, loc):
        return add("source_record", key, record_id=key, artifact_id=artifact_id, locator=loc)

    artifact("csv", "input/csv", VERSION_INPUT, report["mapping"]["source_sha256"], "analyst-data")
    artifact("metadata", "input/metadata", VERSION_INPUT, report["mapping"]["metadata_sha256"], "analyst-metadata")
    artifact("mapping", str(MAPPING.relative_to(ROOT)), VERSION_INPUT, file_hash(MAPPING), "contract")
    meta = record("meta", "metadata", "source declarations")
    mapping = record("mapping", "mapping", report["mapping"]["id"])
    metadata_source = mapping if report["mapping"]["dictionary_id"] else meta
    add("study", study, study_id=study, source_id=metadata_source)
    add("quantity", FEATURE, quantity_id=FEATURE, revision=REV, property=metadata["quantity_kind"],
        basis=BASIS, value_kind="numeric", canonical_unit=UNIT, definition_id=metadata_source)
    conversion = None
    if native != UNIT:
        conversion = add("unit_conversion", "scale", conversion_id="scale", quantity_id=FEATURE,
                         quantity_revision=REV, source_unit=native, target_unit=UNIT,
                         multiplier=SCALE[native], offset_value=0, transform_revision=VERSION_INPUT,
                         evidence_id=mapping)
    add("analysis_contract", CONTRACT, study_id=study, contract_id=CONTRACT, revision=REV,
        sqi_ref="SQI-0001", estimand_ref="maximum observed daily VCD; no interpolation",
        window_ref="0–120 h from inoculation", endpoint_rule_ref="complete six-point grid", source_id=mapping)
    for row in rows:
        unit, oid = row["unit"], locator(row)
        sid = record(oid, "csv", row["locator"])
        clock = unit + "/clock"
        add("experimental_unit", unit, study_id=study, unit_id=unit, unit_kind="vessel",
            definition=metadata["linkage"], source_id=metadata_source)
        add("clock", clock, study_id=study, clock_id=clock, clock_kind="elapsed",
            scope_unit_id=unit, origin_ref=metadata["clock_origin"], source_id=metadata_source)
        add("time_point", oid, study_id=study, time_id=oid, clock_id=clock, time_state="provided",
            original_value=row["time"], original_scale=metadata["time_scale"], normalized_us=row["us"],
            source_id=sid)
        add("sample", oid, study_id=study, sample_id=oid, unit_id=unit, collection_time_id=oid, source_id=sid)
        add("assay", oid, study_id=study, assay_id=oid, sample_id=oid, source_id=sid)
        add("observation", oid, study_id=study, observation_id=oid, target_kind="assay", assay_id=oid,
            quantity_id=FEATURE, quantity_revision=REV, source_id=sid)
        observed = row["numeric"] is not None
        add("observation_version", oid, study_id=study, observation_id=oid, version_id=REV,
            value_state="provided" if observed else "unavailable",
            original_value=row["raw"] if observed else None, source_lexeme=row["raw"] if observed else None,
            original_numeric=row["numeric"], original_unit=native,
            canonical_numeric=row["canonical"], canonical_unit=UNIT if observed else None,
            conversion_id=conversion if observed else None,
            reason=None if observed else "Blank source measurement", record_id=sid)
        add("analysis_observation", oid, study_id=study, contract_id=CONTRACT,
            observation_id=oid, version_id=REV, usage="endpoint", evidence_id=mapping)
    with closing(new_database()) as db:
        db.execute("BEGIN TRANSACTION")
        try:
            for table in ("source_artifact", "source_record", "study", "experimental_unit", "clock",
                          "time_point", "sample", "assay", "quantity", "unit_conversion", "observation",
                          "observation_version", "analysis_contract", "analysis_observation"):
                insert_rows(db, table, store[table].values())
            assert_valid(db)
            db.execute("COMMIT")
        except Exception:
            db.execute("ROLLBACK")
            raise
        result = query(db, """
            SELECT x.contract_id, v.version_id, v.unit_id, v.observation_id, v.sample_id, v.assay_id, v.quantity_id,
                   v.basis, v.value_state, v.source_lexeme, v.original_unit, v.original_numeric,
                   v.canonical_numeric, v.canonical_unit, v.release_state, v.acquisition_time_id,
                   t.original_value AS original_time, t.original_scale AS original_time_scale,
                   t.normalized_us, c.origin_ref AS clock_origin, c.scope_unit_id AS clock_unit,
                   r.locator, a.sha256 AS source_sha256
            FROM terroir.analysis_observation x
            JOIN terroir.v_observed_quantity v USING (study_id, observation_id, version_id)
            JOIN terroir.time_point t ON v.study_id=t.study_id AND v.collection_time_id=t.time_id
            JOIN terroir.clock c ON t.study_id=c.study_id AND t.clock_id=c.clock_id
            JOIN terroir.source_record r ON v.record_id=r.record_id
            JOIN terroir.source_artifact a USING (artifact_id)
            WHERE x.contract_id=? AND x.usage='endpoint'
            ORDER BY v.unit_id,t.normalized_us
        """, (CONTRACT,))
        if len(result) != len(rows):
            raise RuntimeError("Canonical observation count changed")
        original = {locator(r): r for r in rows}
        for r in result:
            s = original[r["observation_id"]]
            if ((r["contract_id"], r["version_id"], r["unit_id"], r["sample_id"], r["assay_id"], r["quantity_id"], r["basis"],
                 r["source_lexeme"], r["original_numeric"], r["original_unit"], r["original_time"],
                 r["original_time_scale"], r["normalized_us"], r["clock_origin"], r["clock_unit"],
                 r["canonical_numeric"], r["locator"],
                 r["source_sha256"], r["release_state"], r["acquisition_time_id"])
                != (CONTRACT, REV, s["unit"], locator(s), locator(s), FEATURE, BASIS, s["raw"] if s["numeric"] is not None else None, s["numeric"], native,
                    s["time"], metadata["time_scale"], s["us"], metadata["clock_origin"], s["unit"],
                    s["canonical"], s["locator"],
                    report["mapping"]["source_sha256"], "unknown", None)):
                raise RuntimeError("Source-to-TERROIR preservation mismatch")
    return result


def evaluate(canonical):
    """Use the already registered method, not an implementation of max here."""
    document = yaml.safe_load((EVAL_DIR / "templates.yaml").read_text())
    binding = next(b for b in document["bindings"] if b["id"] == CONTRACT)
    template = next(t for t in document["templates"] if t["id"] == binding["template"])
    # Only exact eligible observed-grid records go to the analyst method.
    if (len(canonical) != len(GRID) or {r["unit_id"] for r in canonical} != {"R01"}
            or [r["normalized_us"] // HOUR_US for r in canonical] != list(GRID)
            or any(r["value_state"] != "provided" or r["canonical_unit"] != UNIT for r in canonical)):
        return None, None
    inputs = [{"run": r["unit_id"], "vcd": r["canonical_numeric"] / 10**9} for r in canonical]
    bundle, withheld = build_analyst_bundle(binding, template, inputs)
    result = invoke(template["implementation"], bundle)
    return result, (binding, template, inputs, withheld)


def verify(answer, scoring, canonical):
    """Operator-only verification: only exact existing fixture may be scored."""
    original = ROOT / "synthetic/generated/SQI-0001.csv"
    # Reference inputs are checked only in the operator-side verifier, not
    # passed into the analyst projection or the source binder.
    for path, expected_sha in mapping_document()["reference_pins"].items():
        if file_hash(ROOT / path) != expected_sha:
            raise RuntimeError(f"Registered reference/evaluation pin changed: {path}")
    with original.open(newline="") as f:
        expected = [(r["run"], int(r["day"]) * 24, float(r["vcd"])) for r in csv.DictReader(f)]
    actual = [(r["unit_id"], r["normalized_us"] // HOUR_US, r["canonical_numeric"] / 10**9)
              for r in canonical]
    if actual != expected:
        return {"status": "not-applicable", "reason": "Not the registered synthetic reference profile"}
    binding, template, inputs, withheld = scoring
    reference = next(r for r in yaml.safe_load((EVAL_DIR / "references.yaml").read_text())["references"]
                     if r["id"] == binding["reference"])
    scores = score(binding, template, reference, inputs, withheld, answer)
    catalog = next(e for e in yaml.safe_load((ROOT / "catalog/evaluations.yaml").read_text())["evaluations"]
                   if e["id"] == "EVAL-0001")
    matched = scores["computational_pass"] and abs(answer.value - catalog["oracle"]) <= catalog["tolerance"]
    return {"status": "matched" if matched else "failed", "reference": reference["id"],
            "evaluation": catalog["id"], "error": scores["error"], "tolerance": catalog["tolerance"],
            "fixture_sha256": file_hash(original), "reference_sha256": file_hash(EVAL_DIR / "references.yaml"),
            "template_sha256": file_hash(EVAL_DIR / "templates.yaml"),
            "catalog_evaluation_sha256": file_hash(ROOT / "catalog/evaluations.yaml")}


def run(payload, *, validate_only=False):
    """Reusable local boundary; validation preview never loads or evaluates TERROIR."""
    spec, contract, definitions = reporting_contract()
    report = dict(contract_version=VERSION_INPUT, sqi="SQI-0001", status="abstained",
                  stage="validation" if validate_only else "execution",
                  validation={"claims": [], "applicability": [], "preview_claims": [], "gaps": [],
                              "pathway_counts": Counter(dict.fromkeys(contract["pathways"], 0))},
                  mapping=None, canonical=None, result=None, verification={"status": "not-run"},
                  versions={"accepted_base": BASE, "miaybe": spec["version"], "terroir": VERSION,
                            "specification_sha256": file_hash(ROOT / "review/miaybe-proposal/provisional-specification.json"),
                            "reporting_interface_sha256": file_hash(ROOT / "review/miaybe-proposal/reporting-interface.json"),
                            "terroir_contract_sha256": file_hash(ROOT / "review/terroir/core-contract.json")})
    try:
        need(isinstance(payload, dict) and set(payload) <= {"contract_version", "sqi", "source", "claims"}
             and payload.get("contract_version") == VERSION_INPUT and payload.get("sqi") == "SQI-0001",
             "Unsupported input contract or SQI")
        source = payload.get("source")
        need(isinstance(source, dict) and set(source) == {"mapping_id", "csv", "metadata"}
             and isinstance(source["csv"], str) and isinstance(source["mapping_id"], str)
             and isinstance(source["metadata"], dict)
             and all(v is None or isinstance(v, str) for v in source["metadata"].values()),
             "Expected a registered mapping, CSV text and metadata object")
        need(isinstance(payload.get("claims", []), list), "Claims must be an array")
        seen = set()
        for claim in payload.get("claims", []):
            try:
                disposition = assess_claim(claim, contract, definitions)
            except (ValueError, ValidationError) as exc:
                raise InputError(f"Invalid preview claim: {exc}") from exc
            need(claim["id"] not in seen, "Duplicate preview claim ID")
            seen.add(claim["id"])
            report["validation"]["preview_claims"].append(
                {"id": claim["id"], "disposition": disposition, "evidence": "caller-asserted-only"})
        mapping = mapping_document()["mappings"].get(source["mapping_id"])
        need(mapping is not None, "Unknown source mapping")
        report["mapping"] = dict(id=source["mapping_id"], version=VERSION_INPUT,
                                 mapping_sha256=file_hash(MAPPING),
                                 source_sha256=sha256(source["csv"].encode()).hexdigest(),
                                 metadata_sha256=digest(source["metadata"]), dictionary_id=None)
        scope_applicability(spec, report)
        rows = source_rows(source, mapping, report)
        metadata, linked = effective_metadata(source, mapping, report)
        report["mapping"]["dictionary_id"] = mapping["dictionary"]["id"] if linked else None
        report["mapping"]["effective_metadata"] = metadata
        if report["validation"]["gaps"]:
            report_missing_claims(rows, metadata, spec, contract, definitions, report)
            return report
        rows = normalize(rows, metadata, report)
        assess_reporting(rows, metadata, linked, spec, contract, definitions, report, source)
        if validate_only:
            if not report["validation"]["gaps"]:
                report["status"] = "ready"
            return report
        canonical = canonical_query(rows, metadata, report)
        report["canonical"] = canonical
        answer, scoring = evaluate(canonical)
        if answer is None and not report["validation"]["gaps"]:
            gap(report, "ineligible-grid", "The registered observed-grid estimand is not eligible",
                classification="scientific-eligibility")
        if answer is not None and answer.abstained:
            gap(report, "method-abstained", answer.abstention_reason, classification="scientific-eligibility")
        if answer is not None and not answer.abstained and not report["validation"]["gaps"]:
            report["result"] = {"values": {"R01": answer.value}, "unit": OUTPUT_UNIT}
            report["verification"] = verify(answer, scoring, canonical)
            report["status"] = "answered" if report["verification"]["status"] != "failed" else "rejected"
            if report["status"] == "rejected":
                report["result"] = None
                gap(report, "reference-mismatch", "Independent evaluator disagrees",
                    classification="scientific-verification")
        return report
    except (InputError, ValidationError, csv.Error) as exc:
        report["status"] = "rejected"
        gap(report, "invalid-source", str(exc), classification="semantic-or-structural")
        return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("--validate-only", action="store_true", help="Reporting and source checks only; no scientific result")
    args = parser.parse_args()
    report = run(json.loads(args.input.read_text()), validate_only=args.validate_only)
    print(json.dumps(report, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
