#!/usr/bin/env python3
"""Local TERROIR 0.1.0-pilot: initialize, load typed records, validate and query.

No ARBOR/source mappings, biological generation, scoring or live services.
P1/P3 use the same relational contract and must establish source evidence.
"""
from __future__ import annotations

import argparse
from collections import defaultdict
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from fractions import Fraction
from hashlib import sha256
import json
import math
from pathlib import Path
import re

import duckdb

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = ROOT / "schemas/terroir"
MANIFEST = ROOT / "review/terroir/core-contract.json"
VERSION = "0.1.0-pilot"
ENGINE_VERSION = "1.4.3"
TIME_LIMIT = 10**18
SCALES_US = {"s": 10**6, "min": 60*10**6, "h": 3600*10**6, "d": 86400*10**6}
CONTROL_TABLES = {"contract_version", "registry_role"}


@dataclass(frozen=True, order=True)
class Finding:
    code: str
    relation: str
    key: str
    detail: str


class ContractError(ValueError):
    """A failed CDM integrity gate, not a failed scientific evaluation."""

    def __init__(self, findings):
        self.findings = tuple(findings)
        super().__init__("; ".join(f"{f.code}: {f.relation}/{f.key} ({f.detail})"
                                   for f in self.findings))


def load_contract(*, verify_evidence=False):
    """Validate immutable scientific inputs and independent role dispositions."""
    contract = json.loads(MANIFEST.read_text())
    if contract["version"] != VERSION or contract["engine"] != f"duckdb=={ENGINE_VERSION}":
        raise ValueError("Core version or declared engine drift")
    # Only a controlled operator checks reference/ablation/scoring artifact
    # bytes. Analyst initialization reads the independent registry, not them.
    for path, digest in contract["pins"].items():
        if (verify_evidence or path == "review/requirements/registry.json") and (
                sha256((ROOT / path).read_bytes()).hexdigest() != digest):
            raise ValueError(f"Scientific input pin mismatch: {path}")
    for name, digest in contract["ddl_sha256"].items():
        if sha256((SCHEMA / name).read_bytes()).hexdigest() != digest:
            raise ValueError(f"Schema definition pin mismatch: {name}")
    registry = json.loads((ROOT / "review/requirements/registry.json").read_text())
    if set(contract["roles"]) != set(registry["elements"]) or len(contract["roles"]) != 66:
        raise ValueError("Independent registry role disposition mismatch")
    for role, entry in contract["roles"].items():
        status = entry["disposition"]
        if (status not in {"core-structure", "partial-structure", "deferred"}
                or (status == "deferred") != (not entry["relations"])
                or entry["scientific_validation"] != "untested"
                or not entry["reason"].strip()):
            raise ValueError(f"Invalid design-only disposition: {role}")
    return contract


def schema_names(kind):
    source = (SCHEMA / ("core.sql" if kind == "TABLE" else "views.sql")).read_text()
    return set(re.findall(rf"CREATE {kind} terroir\.([a-z_]+)\s", source))


def version_row(contract):
    return (VERSION, contract["ddl_sha256"]["core.sql"],
            contract["ddl_sha256"]["views.sql"], sha256(MANIFEST.read_bytes()).hexdigest())


def table_columns(connection):
    """Discover declared base relations/columns only, never interpolate user SQL."""
    rows = connection.execute("""
        SELECT c.table_name, c.column_name
        FROM information_schema.columns c
        JOIN information_schema.tables t USING (table_catalog, table_schema, table_name)
        WHERE c.table_schema='terroir' AND t.table_type='BASE TABLE'
        ORDER BY c.table_name, c.ordinal_position
    """).fetchall()
    result = defaultdict(list)
    for table, column in rows:
        result[table].append(column)
    return dict(result)


def initialize(connection):
    """Create a fresh versioned schema atomically; never overwrite an existing CDM."""
    if duckdb.__version__ != ENGINE_VERSION:
        raise ValueError(f"Expected DuckDB {ENGINE_VERSION}, got {duckdb.__version__}")
    contract = load_contract()
    connection.execute("BEGIN TRANSACTION")
    try:
        connection.execute((SCHEMA / "core.sql").read_text())
        connection.execute((SCHEMA / "views.sql").read_text())
        connection.execute("INSERT INTO terroir.contract_version VALUES (?, ?, ?, ?)",
                           version_row(contract))
        connection.executemany("INSERT INTO terroir.registry_role VALUES (?)",
                               [(role,) for role in contract["roles"]])
        available = {row[0] for row in connection.execute(
            "SELECT table_name FROM information_schema.tables WHERE table_schema='terroir'"
        ).fetchall()}
        # DuckDB information_schema.tables includes views, as required here.
        for role, entry in contract["roles"].items():
            if not set(entry["relations"]) <= available:
                raise ValueError(f"Unknown disposition relation for {role}")
        connection.execute("COMMIT")
    except Exception:
        connection.execute("ROLLBACK")
        raise
    return connection


def new_database(path=":memory:"):
    """Return a fresh local connection, initialized with immutable input lock."""
    connection = duckdb.connect(str(path))
    try:
        return initialize(connection)
    except Exception:
        connection.close()
        raise


def insert_rows(connection, relation, records):
    """Parameterized insertion using declared fields; caller owns transaction.

    Records use identical column sets per call, may omit nullable/defaulted
    fields, and are inserted in provided order. No oracle or worker input is
    read here. Insert parents first, call assert_valid before analyst queries
    or COMMIT, and rollback the caller's transaction on an error.
    """
    allowed = table_columns(connection)
    if relation not in allowed or relation not in schema_names("TABLE") or relation in CONTROL_TABLES:
        raise ValueError(f"Not an insertable TERROIR relation: {relation}")
    records = list(records)
    if not records:
        return
    keys = set(records[0])
    if not keys or not keys <= set(allowed[relation]) or any(set(r) != keys for r in records):
        raise ValueError(f"Inconsistent or unknown columns for {relation}")
    columns = [c for c in allowed[relation] if c in keys]
    fields = ", ".join(f'"{c}"' for c in columns)
    marks = ", ".join("?" for _ in columns)
    connection.executemany(f'INSERT INTO terroir."{relation}" ({fields}) VALUES ({marks})',
                           [[r[c] for c in columns] for r in records])


def fetch_records(connection, relation):
    # Deliberately only declared relations (for validator internals).
    if relation not in table_columns(connection) or relation not in schema_names("TABLE"):
        raise ValueError(f"Unknown base relation: {relation}")
    cursor = connection.execute(f'SELECT * FROM terroir."{relation}"')
    fields = [c[0] for c in cursor.description]
    return [dict(zip(fields, row, strict=True)) for row in cursor.fetchall()]


def exact_time_us(value, scale, kind):
    """Normalize declared time at exact microsecond precision, else unresolved.

    No implicit rounding at a cutoff. Instant strings need explicit offsets;
    accept ISO-8601 to microsecond precision, not truncated nanoseconds.
    """
    try:
        if kind == "elapsed" and scale in SCALES_US:
            ticks = Fraction(value) * SCALES_US[scale]
            return int(ticks) if ticks.denominator == 1 and abs(ticks) <= TIME_LIMIT else None
        if kind == "instant" and scale == "iso8601":
            if not re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{1,6})?(?:Z|[+-]\d{2}:\d{2})", value):
                return None
            stamp = datetime.fromisoformat(value.replace("Z", "+00:00"))
            delta = stamp.astimezone(timezone.utc) - datetime(1970, 1, 1, tzinfo=timezone.utc)
            ticks = (delta.days*86400 + delta.seconds)*10**6 + delta.microseconds
            return ticks if abs(ticks) <= TIME_LIMIT else None
    except (ValueError, OverflowError, ZeroDivisionError):
        pass
    return None


def same_numeric(a, b):
    # Arithmetic agreement only; does not certify dimensional equivalence.
    return math.isfinite(a) and math.isfinite(b) and math.isclose(a, b, rel_tol=1e-12, abs_tol=0.0)


def validate(connection):
    """Cross-row, provenance and structural validation; no scientific oracle.

    Unresolved source semantics are retained; contradictions are findings.
    Call this on a complete transaction; database FK/CHECK violations reject
    at insertion. The small local pilot deliberately validates in memory.
    """
    findings = []

    def fail(code, relation, key, detail):
        findings.append(Finding(code, relation, str(key), detail))

    contract = load_contract()
    tables = table_columns(connection)
    if set(tables) != schema_names("TABLE"):
        return [Finding("schema-version", "contract_version", "", "TERROIR base relations differ")]
    objects = {r[0] for r in connection.execute(
        "SELECT table_name FROM information_schema.tables WHERE table_schema='terroir'"
    ).fetchall()}
    if objects != schema_names("TABLE") | schema_names("VIEW"):
        return [Finding("schema-version", "contract_version", "", "TERROIR relations/views differ")]
    if connection.execute("SELECT version,core_sha256,views_sha256,manifest_sha256 FROM terroir.contract_version").fetchall() != [version_row(contract)]:
        fail("schema-version", "contract_version", "", "Expected exact version and artifact digests")
    if {x[0] for x in connection.execute("SELECT role_id FROM terroir.registry_role").fetchall()} != set(contract["roles"]):
        fail("registry-drift", "registry_role", "", "Independent role IDs differ from lock")
    data = {name: fetch_records(connection, name) for name in tables if name not in CONTROL_TABLES}

    def index(name, *keys):
        return {tuple(row[k] for k in keys): row for row in data[name]}

    def keyed(name, *keys):
        return index(name, *keys).items()

    for name, rows in data.items():
        for i, row in enumerate(rows):
            for field, value in row.items():
                if isinstance(value, float) and not math.isfinite(value):
                    fail("nonfinite-value", name, i, field)
                if isinstance(value, str) and not value.strip():
                    fail("empty-declaration", name, i, field)
    for key, r in keyed("source_artifact", "artifact_id"):
        if not re.fullmatch(r"[0-9a-f]{64}", r["sha256"]):
            fail("artifact-digest", "source_artifact", key, "Expected lowercase SHA-256")
    clocks = index("clock", "study_id", "clock_id")
    times = index("time_point", "study_id", "time_id")
    aligns = index("clock_alignment", "study_id", "from_clock_id", "to_clock_id")
    for key, clock in clocks.items():
        if clock["clock_kind"] == "instant" and clock["origin_ref"] != "unix-epoch-utc":
            fail("instant-origin", "clock", key, "Instant clock must declare unix-epoch-utc")
    for key, t in times.items():
        if t["normalized_us"] is not None:
            expected = exact_time_us(t["original_value"], t["original_scale"],
                                     clocks[key[0], t["clock_id"]]["clock_kind"])
            if expected != t["normalized_us"]:
                fail("time-normalization", "time_point", key, "Not exact or unsupported source scale")
    for key, a in aligns.items():
        study, src, dst = key
        left, right = clocks[study, src]["scope_unit_id"], clocks[study, dst]["scope_unit_id"]
        if left is not None and right is not None and left != right:
            fail("clock-unit-scope", "clock_alignment", key, "Different experimental units")
        rev = aligns.get((study, dst, src))
        if rev and rev["offset_us"] != -a["offset_us"]:
            fail("clock-conflict", "clock_alignment", key, "Reciprocal offsets disagree")
        # No inference through paths; detect contradictory explicitly declared
        # direct and two-hop alignments where all three happen to exist.
        for (st, via, end), other in aligns.items():
            direct = aligns.get((study, src, end))
            if st == study and via == dst and direct and direct["offset_us"] != a["offset_us"] + other["offset_us"]:
                fail("clock-conflict", "clock_alignment", key, "Declared direct offsets disagree")

    def scoped_time(study, time, unit, rel, key):
        if time is None:
            return
        c = clocks[study, times[study, time]["clock_id"]]
        if unit is not None and c["scope_unit_id"] not in (None, unit):
            fail("clock-unit-scope", rel, key, "Time belongs to another unit")

    def aligned(study, time):
        if time is None:
            return {}
        t = times[study, time]
        value = t["normalized_us"]
        if value is None:
            return {}
        return {t["clock_id"]: value, **{
            dst: value + a["offset_us"] for (st, src, dst), a in aligns.items()
            if st == study and src == t["clock_id"]
        }}

    def ordered(study, earlier, later, rel, key):
        a, b = aligned(study, earlier), aligned(study, later)
        if any(a[c] > b[c] for c in a.keys() & b.keys()):
            fail("time-order", rel, key, "Later event precedes earlier event on qualified clock")

    quantities = index("quantity", "quantity_id", "revision")
    conversions = index("unit_conversion", "conversion_id")
    for key, conv in conversions.items():
        q = quantities[conv["quantity_id"], conv["quantity_revision"]]
        if q["canonical_unit"] != conv["target_unit"] or q["value_kind"] != "numeric":
            fail("conversion-basis", "unit_conversion", key, "Target not canonical unit of exact quantity revision")
    samples = index("sample", "study_id", "sample_id")
    for key, s in samples.items():
        scoped_time(key[0], s["collection_time_id"], s["unit_id"], "sample", key)
    for key, e in keyed("exposure", "study_id", "exposure_id"):
        scoped_time(key[0], e["time_id"], e["unit_id"], "exposure", key)
    calibrations = index("calibration", "calibration_id")
    assays = index("assay", "study_id", "assay_id")

    def check_calibration(mid, rev, signal, calibration, rel, key):
        if calibration is not None:
            c = calibrations[calibration,]
            if signal is None or (mid, rev) != (c["method_id"], c["method_revision"]):
                fail("calibration-lineage", rel, key, "Calibration must match exact method revision and declared signal")

    for key, a in assays.items():
        check_calibration(a["method_id"], a["method_revision"], a["signal_source_id"],
                          a["calibration_id"], "assay", key)
    observations = index("observation", "study_id", "observation_id")
    versions = index("observation_version", "study_id", "observation_id", "version_id")
    version_edges = defaultdict(set)
    for key, v in versions.items():
        study, oid, _ = key
        o = observations[study, oid]
        q = quantities[o["quantity_id"], o["quantity_revision"]]
        assay = assays.get((study, o["assay_id"]), {})
        sample = samples.get((study, o["sample_id"] or assay.get("sample_id")), {})
        unit = o["unit_id"] or sample.get("unit_id")
        for time in (v["acquisition_time_id"], v["release_time_id"]):
            scoped_time(study, time, unit, "observation_version", key)
        if v["release_time_id"] is not None and times[study, v["release_time_id"]]["time_state"] != "provided":
            fail("release-state", "observation_version", key, "Provided release points to unresolved time")
        ordered(study, sample.get("collection_time_id"), v["acquisition_time_id"], "observation_version", key)
        ordered(study, v["acquisition_time_id"], v["release_time_id"], "observation_version", key)
        ordered(study, sample.get("collection_time_id"), v["release_time_id"], "observation_version", key)
        if v["value_state"] == "provided":
            raw = v["original_numeric"]
            if q["value_kind"] == "numeric":
                try:
                    agrees = raw is not None and math.isfinite(raw) and raw == float(v["original_value"])
                except (TypeError, ValueError, OverflowError):
                    agrees = False
                # Non-normalizable numeric source is preserved only as unresolved
                # on a source record, not a falsely provided numeric observation.
                if not agrees:
                    fail("source-numeric", "observation_version", key, "Parsed numeric must agree with provided source")
            elif raw is not None or v["canonical_numeric"] is not None:
                fail("value-kind", "observation_version", key, "Text quantity cannot have numeric value")
            if v["canonical_numeric"] is not None:
                expected = None
                if v["canonical_unit"] != q["canonical_unit"]:
                    fail("quantity-basis", "observation_version", key, "Wrong canonical unit for quantity revision")
                elif v["conversion_id"] is None:
                    if v["original_unit"] == v["canonical_unit"]:
                        expected = raw
                else:
                    c = conversions[v["conversion_id"],]
                    if (c["quantity_id"], c["quantity_revision"], c["source_unit"], c["target_unit"]) == (
                            o["quantity_id"], o["quantity_revision"], v["original_unit"], v["canonical_unit"]):
                        expected = raw*c["multiplier"]+c["offset_value"]
                if expected is None or not same_numeric(expected, v["canonical_numeric"]):
                    fail("unit-transform", "observation_version", key, "Unqualified or incorrect canonical conversion")
        if v["value_state"] == "censored" and q["value_kind"] != "numeric":
            fail("value-kind", "observation_version", key, "Numeric censor limit on nonnumeric quantity")
        for attr in ("method_id","method_revision","signal_source_id","calibration_id"):
            if v[attr] is not None and assay.get(attr) is not None and v[attr] != assay[attr]:
                fail("assay-lineage", "observation_version", key, f"Conflicting {attr}")
        check_calibration(v["method_id"] or assay.get("method_id"),
                          v["method_revision"] or assay.get("method_revision"),
                          v["signal_source_id"] or assay.get("signal_source_id"),
                          v["calibration_id"] or assay.get("calibration_id"), "observation_version", key)
        prev = v["supersedes_version_id"]
        if prev is not None:
            pkey = (study, oid, prev)
            if pkey not in versions:
                fail("missing-superseded-version", "observation_version", key, "Unknown preceding exact version")
            else:
                version_edges[key].add(pkey)
                ordered(study, versions[pkey]["release_time_id"], v["release_time_id"], "observation_version", key)

    def cycle_check(edges, relation):
        done, active = set(), set()

        def visit(node):
            if node in active:
                fail("lineage-cycle", relation, node, "Cyclic version or derivation dependency")
                return
            if node in done:
                return
            active.add(node)
            for parent in edges.get(node, []):
                visit(parent)
            active.remove(node)
            done.add(node)

        for node in edges:
            visit(node)

    cycle_check(version_edges, "observation_version")
    inputs = defaultdict(list)
    for row in data["derivation_input"]:
        inputs[row["study_id"], row["derivation_id"]].append((row["study_id"], row["observation_id"], row["version_id"]))
    derivation_edges = defaultdict(set)
    for key, d in keyed("derivation", "study_id", "derivation_id"):
        if not inputs[key]:
            fail("missing-derivation-input", "derivation", key, "Lineage requires at least one exact input")
        result = (key[0], d["result_observation_id"], d["result_version_id"])
        derivation_edges[result].update(inputs[key])
        # Derived availability cannot precede any known aligned input release.
        for source in inputs[key]:
            ordered(key[0], versions[source]["release_time_id"], versions[result]["release_time_id"], "derivation", key)
    cycle_check(derivation_edges, "derivation")

    # Do not use repeated technical records or repeated source-only rows to
    # create independent replicates. Unit uniqueness is also a SQL constraint.
    replicate_records = defaultdict(set)
    for r in data["candidate_replicate"]:
        if r["unit_id"] is None:
            key = (r["study_id"], r["contract_id"], r["candidate_id"], r["record_id"])
            replicate_records[key].add(r["replicate_id"])
    for key, reps in replicate_records.items():
        if len(reps) > 1:
            fail("duplicate-source-replicate", "candidate_replicate", key, "Same unresolved source row counted twice")

    # Distinct versions are retained, not silently coalesced into "latest".
    selected = defaultdict(list)
    for r in data["analysis_observation"]:
        selected[r["study_id"], r["contract_id"], r["observation_id"]].append(r)
    for key, choices in selected.items():
        if any(r["usage"] == "predictor" for r in choices) and len(choices) > 1:
            fail("ambiguous-predictor-version", "analysis_observation", key, "Pick one explicitly supported predictor version")

    partitions = defaultdict(set)
    for study, contract_id, unit, name in connection.execute(
            "SELECT study_id,contract_id,unit_id,partition_name FROM terroir.v_group_partition").fetchall():
        if unit is None:
            fail("empty-group-partition", "partition_member", (study, contract_id), "Group has no unit membership")
        else:
            partitions[study, contract_id, unit].add(name)
    for key, labels in partitions.items():
        if len(labels) > 1:
            fail("partition-overlap", "partition_member", key, "Unit in multiple partitions")
    groups = index("unit_group", "study_id", "group_id")
    members = defaultdict(set)
    for m in data["group_member"]:
        members[m["study_id"], m["group_id"]].add(m["unit_id"])
    unit_by_observation = {(st, oid): unit for st, oid, unit in connection.execute(
        "SELECT DISTINCT study_id,observation_id,unit_id FROM terroir.v_observed_quantity"
    ).fetchall()}
    for key, c in keyed("analysis_contract", "study_id", "contract_id"):
        if c["split_policy_ref"] is not None or c["split_group_kind"] is not None:
            for (st, cid, oid), choices in selected.items():
                if (st, cid) == key and any(r["usage"] in {"predictor","endpoint"} for r in choices):
                    unit = unit_by_observation[st, oid]
                    if unit is None or not partitions.get((*key, unit)):
                        fail("unresolved-partition", "analysis_observation", (st, cid, oid),
                             "Declared split requires resolved unit partition")
        if c["split_group_kind"] is None:
            continue
        eligible_groups = {g: u for g, u in members.items() if g[0] == key[0]
                           and groups[g]["group_kind"] == c["split_group_kind"]}
        all_grouped = set().union(*eligible_groups.values()) if eligible_groups else set()
        for (st, cid, unit), labels in partitions.items():
            if (st, cid) == key and unit not in all_grouped:
                fail("unresolved-split-group", "partition_member", (st, cid, unit), "No required group")
        for g, units in eligible_groups.items():
            labels = set().union(*(partitions.get((*key, unit), set()) for unit in units))
            if len(labels) > 1:
                fail("group-partition-overlap", "partition_member", (*key, g[1]), "Declared group crosses partitions")
    return sorted(set(findings))


def assert_valid(connection):
    failures = validate(connection)
    if failures:
        raise ContractError(failures)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    init = sub.add_parser("init", help="Initialize a fresh database (or disposable memory)")
    init.add_argument("database", nargs="?", default=":memory:")
    check = sub.add_parser("validate", help="Validate an existing local database read-only")
    check.add_argument("database")
    sub.add_parser("check-evidence", help="Operator-only check of pinned scientific artifacts")
    args = parser.parse_args()
    if args.command == "check-evidence":
        c = load_contract(verify_evidence=True)
        print(f"{len(c['pins'])}/{len(c['pins'])} immutable scientific artifact hashes verified (operator-side).")
        return
    if args.command == "init":
        conn = new_database(args.database)
    else:
        conn = duckdb.connect(args.database, read_only=True)
    try:
        findings = validate(conn)
        if findings:
            print(json.dumps([asdict(f) for f in findings], indent=2))
            raise SystemExit(1)
        c = load_contract()
        print(f"Valid TERROIR {VERSION} structural contract; DuckDB {duckdb.__version__}; "
              f"{len(c['roles'])} design-only registry dispositions. No scientific answerability claim.")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
