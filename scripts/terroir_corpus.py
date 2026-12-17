"""P2: strictly scoped, analyst-only SQI-0001 binding to the accepted P0 CDM.

No bundle path, task/reference selector, oracle, scorer or identity map is accepted
by this adapter. The trusted operator must verify and project the freeze first.
"""
from collections import defaultdict
from hashlib import sha256
import json
import math
import re

from terroir_cdm import ROOT, VERSION, assert_valid, exact_time_us, insert_rows
from terroir_analytical import query, ProjectionError

BINDINGS = ROOT / "review/terroir/corpus-binding.json"
FEATURE = "core-vcd"
UNIT = "cell/L"
BASIS = "viable cell count per liquid culture volume"
CONTRACT = "EVAL-0001/core-peak_observed_vcd/reference-complete"
REV = "1"
GRID = (0, 24, 48, 72, 96, 120)
TABLES = ("studies", "runs", "samples", "aliquots", "assays", "features", "measurements")
FIELDS = {"study", "run", "unit", "sample", "aliquot", "assay", "measurement",
          "feature", "method", "modality", "unit_of_measure", "state", "value", "source_lexeme",
          "sampled_at", "available_at", "sources"}


class SourceError(ValueError):
    """Absent or incompatible source evidence, not a CDM defect."""


def digest(value):
    return sha256(json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()).hexdigest()


def binding():
    result = json.loads(BINDINGS.read_text())
    if result["core_version"] != VERSION or result["version"] != "0.1.0-pilot":
        raise ValueError("Incompatible P2 binding")
    return result


def validate_source(rows):
    """Reject ambiguous semantic/grain declarations before writing anything.

    Incomplete profiles are intentionally permitted: the existing method must
    abstain on incomplete per-vessel grids rather than infer missing data.
    """
    seen, runs, units = set(), {}, {}
    for row in rows:
        if set(row) != FIELDS or set(row["sources"]) != set(TABLES):
            raise SourceError("Unexpected analyst projection fields")
        if (row["feature"] != FEATURE or row["unit_of_measure"] != UNIT
                or row["modality"] != "process" or row["method"] != "viable-count"):
            raise SourceError("Unqualified quantity/basis/unit or method")
        if (row["state"] != "observed" or type(row["value"]) not in (float, int)
                or not math.isfinite(row["value"]) or row["value"] < 0
                or float(row["source_lexeme"]) != row["value"]):
            raise SourceError("Unsupported/nonobserved source value")
        if (row["sampled_at"] not in GRID or row["available_at"] < row["sampled_at"]
                or exact_time_us(str(row["available_at"]), "h", "elapsed") is None):
            raise SourceError("Invalid source clock/window")
        for table, field in zip(TABLES, ("study", "run", "sample", "aliquot", "assay", "feature", "measurement"), strict=True):
            source = row["sources"][table]
            if (set(source) != {"path", "sha256", "id"} or source["id"] != row[field]
                    or not re.fullmatch(rf"analyst/tables/{table}/part-\d{{5}}\.jsonl\.gz", source["path"])
                    or not re.fullmatch(r"[0-9a-f]{64}", source["sha256"])):
                raise SourceError("Unqualified source locator")
        key = (row["study"], row["unit"], row["sampled_at"])
        if (key in seen or runs.setdefault((row["study"], row["run"]), row["unit"]) != row["unit"]
                or units.setdefault((row["study"], row["unit"]), row["run"]) != row["run"]):
            raise SourceError("Ambiguous vessel identity or repeated grid observation")
        seen.add(key)


def load_analyst(db, rows):
    """Load only allowlisted projected scalar observations and their provenance."""
    validate_source(rows)
    spec = binding()
    records = defaultdict(dict)

    def add(table, key, **record):
        if records[table].setdefault(key, record) != record:
            raise SourceError(f"Conflicting source identity in {table}")
        return key

    def source(row, table):
        item = row["sources"][table]
        aid = item["path"]
        add("source_artifact", aid, artifact_id=aid, source_namespace=aid,
            revision=spec["freeze_manifest_sha256"], sha256=item["sha256"],
            access_class="analyst-data" if table == "measurements" else "analyst-metadata")
        key = f"{table}/{item['id']}"
        return add("source_record", key, record_id=key, artifact_id=aid, locator=item["id"])

    add("source_artifact", "p2-binding", artifact_id="p2-binding", access_class="contract",
        source_namespace=str(BINDINGS.relative_to(ROOT)), revision=spec["version"],
        sha256=sha256(BINDINGS.read_bytes()).hexdigest())
    add("source_record", "p2-contract", record_id="p2-contract", artifact_id="p2-binding", locator="context")
    add("source_artifact", "p2-projection", artifact_id="p2-projection", access_class="analyst-data",
        source_namespace="SQI-0001/reference-complete/analyst-projection", revision=spec["version"],
        sha256=digest(rows))
    for row in rows:
        study, unit, sample, assay, obs = (row[k] for k in ("study", "unit", "sample", "assay", "measurement"))
        s = {table: source(row, table) for table in TABLES}

        def scoped(table, key, **fields):
            return add(table, (study, key), study_id=study, **fields)

        scoped("study", study, source_id=s["studies"])
        scoped("experimental_unit", unit, unit_id=unit, unit_kind="vessel",
               definition="source-declared independent experimental vessel", source_id=s["runs"])
        scoped("clock", unit, clock_id=unit, scope_unit_id=unit, clock_kind="elapsed",
               origin_ref="inoculation", source_id=s["studies"])

        def time(key, field, source_id):
            value = str(row[field])
            scoped("time_point", key, time_id=key, clock_id=unit, time_state="provided",
                   original_value=value, original_scale="h", normalized_us=exact_time_us(value, "h", "elapsed"),
                   source_id=source_id)
            return key

        collection = time(f"{sample}/collection", "sampled_at", s["samples"])
        release = time(f"{assay}/release", "available_at", s["assays"])
        scoped("sample", sample, sample_id=sample, unit_id=unit, collection_time_id=collection, source_id=s["samples"])
        # Source method label, not an invented physical method revision. Use
        # the frozen source revision to version the local declaration only.
        method = row["method"]
        add("method", method, method_id=method, revision=REV,
            procedure_ref="source-local viable-count label; physical procedure revision unspecified",
            source_id="p2-contract")
        scoped("assay", assay, assay_id=assay, sample_id=sample, method_id=method, method_revision=REV,
               source_id=s["assays"])
        add("quantity", FEATURE, quantity_id=FEATURE, revision=REV, property="viable cell density",
            basis=BASIS, value_kind="numeric", canonical_unit=UNIT, definition_id=s["features"])
        scoped("observation", obs, observation_id=obs, target_kind="assay", assay_id=assay,
               quantity_id=FEATURE, quantity_revision=REV, source_id=s["measurements"])
        scoped("observation_version", obs, observation_id=obs, version_id=REV, value_state="provided",
               original_value=row["source_lexeme"], source_lexeme=row["source_lexeme"],
               original_numeric=row["value"], original_unit=UNIT, canonical_numeric=row["value"], canonical_unit=UNIT,
               release_state="provided", release_reported=True, release_time_id=release,
               release_source_id=s["assays"], record_id=s["measurements"])
        # No acquisition timestamp is separately supplied by the source. The
        # sample collection clock and result release are independent fields.
        scoped("analysis_contract", CONTRACT, contract_id=CONTRACT, revision=REV, sqi_ref="SQI-0001",
               estimand_ref="maximum of observed daily viable cell density per vessel",
               window_ref="0,24,48,72,96,120 h from inoculation", endpoint_rule_ref="complete observed grid",
               source_id="p2-contract")
        scoped("analysis_observation", obs, contract_id=CONTRACT, observation_id=obs, version_id=REV,
               usage="endpoint", evidence_id="p2-contract")
    db.execute("BEGIN TRANSACTION")
    try:
        for table in ("source_artifact", "source_record", "study", "experimental_unit", "clock", "time_point",
                      "sample", "method", "assay", "quantity", "observation", "observation_version",
                      "analysis_contract", "analysis_observation"):
            insert_rows(db, table, records[table].values())
        assert_valid(db)
        db.execute("COMMIT")
    except Exception:
        db.execute("ROLLBACK")
        raise


def retrieve(db):
    """Exact selected versions and their actual sample and release clocks.

    No source-table fallback. Leave incomplete units incomplete; core() applies
    its existing full-grid eligibility rule. Fail closed on incompatible rows.
    """
    assert_valid(db)
    rows = query(db, """
        SELECT v.*, u.unit_kind, r.locator AS run, cs.normalized_us AS sampled_us,
               rs.normalized_us AS released_us, cc.origin_ref AS collection_origin,
               rc.origin_ref AS release_origin, cc.scope_unit_id AS collection_unit,
               rc.scope_unit_id AS release_unit, cs.source_id AS collection_source_id,
               rs.source_id AS release_clock_source_id, u.source_id AS run_source_id,
               sm.source_id AS sample_source_id, a.source_id AS assay_source_id,
               q.definition_id AS feature_source_id, st.source_id AS study_source_id,
               m.locator AS measurement_locator,
               ma.source_namespace AS measurement_path, ma.sha256 AS measurement_sha256
        FROM terroir.analysis_observation x
        JOIN terroir.v_observed_quantity v USING (study_id, observation_id, version_id)
        LEFT JOIN terroir.experimental_unit u ON v.study_id=u.study_id AND v.unit_id=u.unit_id
        LEFT JOIN terroir.source_record r ON u.source_id=r.record_id
        LEFT JOIN terroir.study st ON v.study_id=st.study_id
        LEFT JOIN terroir.sample sm ON v.study_id=sm.study_id AND v.sample_id=sm.sample_id
        LEFT JOIN terroir.assay a ON v.study_id=a.study_id AND v.assay_id=a.assay_id
        LEFT JOIN terroir.quantity q ON v.quantity_id=q.quantity_id AND v.quantity_revision=q.revision
        LEFT JOIN terroir.time_point cs ON v.study_id=cs.study_id AND v.collection_time_id=cs.time_id
        LEFT JOIN terroir.time_point rs ON v.study_id=rs.study_id AND v.release_time_id=rs.time_id
        LEFT JOIN terroir.clock cc ON cs.study_id=cc.study_id AND cs.clock_id=cc.clock_id
        LEFT JOIN terroir.clock rc ON rs.study_id=rc.study_id AND rs.clock_id=rc.clock_id
        JOIN terroir.source_record m ON v.record_id=m.record_id
        JOIN terroir.source_artifact ma ON m.artifact_id=ma.artifact_id
        WHERE x.contract_id=? AND x.usage='endpoint'
        ORDER BY v.study_id,v.unit_id,cs.normalized_us,v.observation_id
        """, (CONTRACT,))
    seen = set()
    for row in rows:
        if (row["target_kind"] != "assay" or row["unit_kind"] != "vessel" or not row["run"]
                or row["quantity_id"] != FEATURE or row["basis"] != BASIS or row["quantity_revision"] != REV
                or row["value_state"] != "provided" or row["canonical_unit"] != UNIT or row["original_unit"] != UNIT
                or row["canonical_numeric"] != row["original_numeric"] or row["canonical_numeric"] is None
                or row["method_id"] != "viable-count" or row["release_state"] != "provided"
                or {row["collection_origin"], row["release_origin"]} != {"inoculation"}
                or {row["collection_unit"], row["release_unit"]} != {row["unit_id"]}
                or row["sampled_us"] is None or row["released_us"] is None
                or row["released_us"] < row["sampled_us"]):
            raise ProjectionError("Incompatible canonical endpoint identity, quantity, or clock")
        key = (row["study_id"], row["unit_id"], row["sampled_us"])
        if key in seen or row["sampled_us"] / 3_600_000_000 not in GRID:
            raise ProjectionError("Repeated or out-of-window canonical endpoint")
        seen.add(key)
    return rows


def analytical_rows(rows):
    """Existing #211 core() input shape, solely from canonical query results."""
    return [dict(run=r["run"], study=r["study_id"], assay=r["assay_id"], feature=r["quantity_id"],
                 modality="process", method=r["method_id"], unit=r["canonical_unit"], state="observed",
                 value=r["canonical_numeric"], limit=None, sampled_at=r["sampled_us"] / 3_600_000_000,
                 available_at=r["released_us"] / 3_600_000_000) for r in rows]
