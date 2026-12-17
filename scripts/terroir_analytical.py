"""P1 fixture-local bindings for the accepted TERROIR P0 relational interface.

Accept only a redacted analyst projection, never references or control answers.
Source rows have stable locators, not invented sample/experimental-unit IDs.
"""
from collections import defaultdict
from hashlib import sha256
import json

import yaml

from terroir_cdm import ROOT, VERSION, assert_valid, exact_time_us, insert_rows

BINDINGS = ROOT / "review/terroir/analytical-bindings.yaml"
INPUT = "benchmarks/analytical-fixtures/inputs.yaml"
REV = "1"


class ProjectionError(ValueError):
    """Canonical query failed to preserve the required source grain/joins."""


def bindings():
    manifest = yaml.safe_load(BINDINGS.read_text())
    if manifest["version"] != "0.1.0-pilot" or manifest["core_version"] != VERSION:
        raise ValueError("Incompatible P1 bindings")
    return manifest


def withheld_fields(fid, row):
    """Restrict answer-bearing holdout values before crossing the analyst boundary."""
    if fid == "A2" and row["group_split"] == "test":
        return {"endpoint"}
    if fid == "A4" and row["split"] == "test":
        # The late and future fields in this particular fixture equal the target.
        return {"endpoint", "delayed", "future"}
    return set()


def analyst_projection(inputs):
    """Operator-side explicit projection; no reference document needed.

    Return only data/metadata admissible to the CDM, with None denoting deliberately
    withheld values (not missing source measurements).
    """
    result = {}
    for fid, fixture in inputs["fixtures"].items():
        columns = fixture["columns"]
        rows = [dict(zip(columns, r, strict=True)) for r in fixture["rows"]]
        result[fid] = {
            "rows": [{k: None if k in withheld_fields(fid, row) else v
                      for k, v in row.items()} for row in rows],
            "options": fixture.get("options", {}),
            "routes": fixture.get("routes", {}),
            "anchor": fixture["anchors"][0],
            "target": fixture["target"],
            "assumptions": fixture["assumptions"],
        }
    return result


class Loader:
    """Stage typed P0 records, then insert parent-first in one transaction."""
    ORDER = (
        "source_artifact", "source_record", "study", "experimental_unit",
        "unit_group", "group_member", "clock", "time_point", "quantity",
        "observation", "observation_version", "design", "factor", "stratum_cell",
        "stratum_member", "analysis_contract", "partition_member",
        "analysis_observation", "candidate", "criterion", "candidate_replicate",
        "pathway", "pathway_requirement",
    )

    def __init__(self, manifest, name, digest, projection_digest):
        self.data = defaultdict(dict)
        self.manifest = manifest
        self.add("source_artifact", "inputs", artifact_id="inputs",
                 source_namespace=name, revision=manifest["source_commit"],
                 sha256=digest, access_class="analyst-data")
        self.add("source_artifact", "projection", artifact_id="projection",
                 source_namespace=f"{name}#redacted-analyst-projection",
                 revision=f"{manifest['source_commit']}:{manifest['version']}",
                 sha256=projection_digest, access_class="analyst-data")
        self.add("source_artifact", "bindings", artifact_id="bindings",
                 source_namespace=str(BINDINGS.relative_to(ROOT)), revision=manifest["version"],
                 sha256=sha256(BINDINGS.read_bytes()).hexdigest(), access_class="contract")

    def add(self, table, key, **row):
        previous = self.data[table].setdefault(key, row)
        if previous != row:
            raise ValueError(f"Conflicting {table} identity: {key}")
        return key

    def source(self, fid, locator):
        key = f"{fid}/{locator}"
        return self.add("source_record", key, record_id=key, artifact_id="inputs",
                        locator=f"fixtures/{fid}/{locator}")

    def binding_source(self, fid, field):
        key = f"binding/{fid}/{field}"
        return self.add("source_record", key, record_id=key, artifact_id="bindings",
                        locator=f"fixtures/{fid}/fields/{field}")

    def scoped(self, table, fid, key, **row):
        return self.add(table, (fid, key), study_id=fid, **row)

    def unit(self, fid, unit, definition, source):
        self.scoped("experimental_unit", fid, unit, unit_id=unit, unit_kind="source-unit",
                    definition=definition, source_id=source)

    def time(self, fid, key, day, source):
        self.scoped("clock", fid, "day", clock_id="day", clock_kind="elapsed",
                    origin_ref=f"{fid}: local day-index zero; physical origin unspecified",
                    source_id=self.source(fid, "clock-definition"))
        self.scoped("time_point", fid, key, time_id=key, clock_id="day",
                    time_state="provided", original_value=str(day), original_scale="d",
                    normalized_us=exact_time_us(str(day), "d", "elapsed"), source_id=source)
        return key

    def quantity(self, fid, field, spec):
        kind, prop, basis, unit = spec
        qid = f"{fid}.{field}"
        self.add("quantity", qid, quantity_id=qid, revision=REV, property=prop,
                 basis=basis, value_kind=kind, canonical_unit=unit,
                 definition_id=self.binding_source(fid, field))
        return qid

    def observation(self, fid, row_id, field, value, *, unit_id=None, acquisition=None,
                    release=None, signal_id=None, usage=None):
        spec = self.manifest["fixtures"][fid]["fields"][field]
        qid = self.quantity(fid, field, spec)
        oid = f"{row_id}/{field}"
        source = self.source(fid, row_id)
        field_source = self.source(fid, f"{row_id}/{field}")
        self.scoped("observation", fid, oid, observation_id=oid, quantity_id=qid,
                    quantity_revision=REV, target_kind="unit" if unit_id else "source-record-only",
                    unit_id=unit_id, source_id=source)
        version = dict(value_state="withheld" if value is None else "provided",
                       original_value=None if value is None else str(value),
                       source_lexeme=None if value is None else str(value),
                       original_numeric=float(value) if value is not None and spec[0]=="numeric" else None,
                       original_unit=spec[3], reason="operator-withheld held-out value" if value is None else None,
                       acquisition_time_id=acquisition, signal_source_id=signal_id,
                       record_id=field_source)
        if spec[3] is not None and value is not None:
            version.update(canonical_numeric=float(value), canonical_unit=spec[3])
        if release is not None:
            version.update(release_state="provided", release_time_id=release,
                           release_reported=True, release_source_id=self.source(fid, f"clocks/{field}/release"))
        self.scoped("observation_version", fid, oid, observation_id=oid, version_id=REV, **version)
        if usage is not None:
            self.scoped("analysis_observation", fid, oid, contract_id="fixture",
                        observation_id=oid, version_id=REV, usage=usage, evidence_id=field_source)

    def study(self, fid, fixture, omit_release=None):
        if set(fixture) != {"rows", "options", "routes", "anchor", "target", "assumptions"}:
            raise ValueError("Unexpected fields in analyst fixture")
        meta = self.source(fid, "definition")
        self.scoped("study", fid, fid, source_id=meta)
        self.add("source_record", f"projection/{fid}", record_id=f"projection/{fid}",
                 artifact_id="projection", locator=f"fixtures/{fid}")
        rows, options = fixture["rows"], fixture["options"]
        fields = self.manifest["fixtures"][fid]["fields"]
        if not rows or any(set(row) != set(fields) for row in rows):
            raise ValueError(f"{fid}: missing or extra source columns")
        for row in rows:
            withheld = withheld_fields(fid, row)
            if any((row[k] is None) != (k in withheld) for k in fields):
                raise ValueError(f"{fid}: unexpected null or unredacted held-out field")
        contract = dict(contract_id="fixture", revision=REV, sqi_ref=fixture["anchor"],
                        estimand_ref=fixture["target"], source_id=meta)
        if fid == "A1":
            contract.update(cutoff_time_id=self.time(fid, "window-end", options["through_day"], meta),
                            window_ref=options["run"])
        if fid == "A2":
            contract.update(split_policy_ref="family-holdout", split_group_kind="family")
        if fid == "A4":
            contract.update(cutoff_time_id=self.time(fid, "origin", options["origin"], meta),
                            split_policy_ref="unit-holdout",
                            endpoint_rule_ref=self.time(fid, "horizon", options["horizon"], meta))
        self.scoped("analysis_contract", fid, "fixture", **contract)

        if fid == "A3":
            self.quantity(fid, "endpoint", self.manifest["fixtures"][fid]["aggregate_quantity"])
            for design in ("observational", "randomized"):
                self.scoped("design", fid, design, design_id=design, design_kind=design,
                            assignment_mechanism=None if design=="observational" else "randomized",
                            evidence_id=meta)
        if fid == "A5":
            qid = self.quantity(fid, "sensor", fields["sensor"])
            self.scoped("criterion", fid, "threshold", contract_id="fixture", criterion_id="threshold",
                        quantity_id=qid, quantity_revision=REV, comparator="<", bound=options["threshold"],
                        aggregation_rule="flagged low sensor", source_id=meta)
        if fid == "A7":
            self.scoped("design", fid, "candidates", design_id="candidates", design_kind="other",
                        evidence_id=meta)
            self.scoped("factor", fid, "rate", design_id="candidates", factor_id="rate",
                        definition="fixed tested rate; unit and actual delivery unspecified")
            for field, comparator, limit in zip(("ammonia","viable","titer"), ("<=",">=",">="), options["limits"], strict=True):
                qid = self.quantity(fid, field, fields[field])
                self.scoped("criterion", fid, field, contract_id="fixture", criterion_id=field,
                            quantity_id=qid, quantity_revision=REV, comparator=comparator, bound=limit,
                            bound_unit=fields[field][3], aggregation_rule="every replicate", source_id=meta)

        for i, row in enumerate(rows):
            rid = f"rows/{i:06d}"
            source = self.source(fid, rid)
            unit = row.get("run", row.get("unit"))
            if unit:
                self.unit(fid, unit, self.manifest["fixtures"][fid]["grain"], meta)
            if fid == "A2":
                family = row["family"]
                self.scoped("unit_group", fid, family, group_id=family, group_kind="family",
                            definition="fixture independent family", source_id=meta)
                self.scoped("group_member", fid, unit, group_id=family, unit_id=unit, source_id=source)
                self.scoped("partition_member", fid, family, contract_id="fixture", member_id=family,
                            member_kind="group", group_id=family, partition_name=row["group_split"],
                            evidence_id=meta)
            if fid == "A4":
                self.scoped("partition_member", fid, unit, contract_id="fixture", member_id=unit,
                            member_kind="unit", unit_id=unit, partition_name=row["split"], evidence_id=source)
                if unit not in options["partitions"][row["split"]]:
                    raise ValueError("Source partition mismatch")
            if fid == "A3":
                if row["assignment"] != "randomized":
                    raise ValueError("Unrecognized assignment evidence")
                for design in ("observational", "randomized"):
                    cell = f"{rid}/{design}"
                    self.scoped("stratum_cell", fid, cell, cell_id=cell, design_id=design,
                                stratum_key=f"W={row['W']};Z={row['Z']}", arm=row["arm"],
                                observed_count=row[design], outcome_value=row["endpoint"],
                                outcome_quantity_id=f"{fid}.endpoint", outcome_quantity_revision=REV,
                                record_id=source)
                    for field in ("W", "Z"):
                        self.scoped("stratum_member", fid, (cell, field), cell_id=cell, variable_id=field,
                                    level_value=str(row[field]), evidence_id=source)
                continue
            if fid == "A7":
                candidate = str(row["rate"])
                self.scoped("candidate", fid, candidate, contract_id="fixture", candidate_id=candidate,
                            design_id="candidates", factor_id="rate", tested_level=candidate,
                            record_id=meta)
                self.scoped("candidate_replicate", fid, rid, contract_id="fixture",
                            candidate_id=candidate, replicate_id=rid, record_id=source, evidence_id=source)

            for field, spec in fields.items():
                if not isinstance(spec, list):
                    continue
                acq = rel = signal_id = usage = None
                if fid == "A1":
                    acq = self.time(fid, rid, row["day"], self.source(fid, f"{rid}/day"))
                elif fid == "A4":
                    sample, release = options["clocks"][field]
                    acq = self.time(fid, f"{field}/sample", sample, self.source(fid, f"clocks/{field}/sample"))
                    if field != omit_release:
                        rel = self.time(fid, f"{field}/release", release, self.source(fid, f"clocks/{field}/release"))
                    usage = "endpoint" if field == "endpoint" else "predictor"
                elif fid == "A5" and field in ("sensor", "readout"):
                    label = row["sensor_source" if field=="sensor" else "source"]
                    signal_id = self.source(fid, f"signals/{label}")
                elif fid == "A6":
                    acq = self.time(fid, "day-5", 5, meta)
                elif fid == "A7":
                    usage = "endpoint"
                self.observation(fid, rid, field, row[field], unit_id=unit, acquisition=acq,
                                 release=rel, signal_id=signal_id, usage=usage)
        for route, info in fixture["routes"].items():
            roles = self.manifest["fixtures"][fid]["route_roles"][route]
            if set(roles) != set(info["requires"]):
                raise ValueError("Route requirements differ from reviewed source binding")
            evidence = self.source(fid, f"routes/{route}")
            self.scoped("pathway", fid, route, contract_id="fixture", pathway_id=route,
                        information_target=fixture["target"], applicability_ref=info["condition"],
                        applicability_state="applicable", qualification="qualified", evidence_id=evidence)
            for field, role in roles.items():
                self.scoped("pathway_requirement", fid, (route, field), contract_id="fixture",
                            pathway_id=route, role_id=role, requirement_id=field,
                            fulfillment_state="satisfied", evidence_id=self.source(fid, f"columns/{field}"))

    def load(self, db):
        db.execute("BEGIN TRANSACTION")
        try:
            for relation in self.ORDER:
                batches = defaultdict(list)
                for row in self.data[relation].values():
                    batches[tuple(sorted(row))].append(row)
                for rows in batches.values():
                    insert_rows(db, relation, rows)
            assert_valid(db)
            db.execute("COMMIT")
        except Exception:
            db.execute("ROLLBACK")
            raise


def load_analyst(db, fixtures, *, omit_release=None):
    """Load a redacted fixture subset; stable P0 views are the integration boundary.

    omit_release is an A4-only negative control on a fresh database.
    No reference files or scoring instructions are opened by this function.
    """
    manifest = bindings()
    if omit_release not in (None, "timely") or (omit_release and "A4" not in fixtures):
        raise ValueError("Unsupported release intervention")
    if not fixtures or not set(fixtures) <= set(manifest["fixtures"]):
        raise ValueError("Unknown fixture selection")
    digest = sha256(json.dumps({"fixtures": fixtures, "omit_release": omit_release},
                               sort_keys=True, allow_nan=False).encode()).hexdigest()
    loader = Loader(manifest, INPUT, manifest["pins"][INPUT], digest)
    for fid, fixture in fixtures.items():
        loader.study(fid, fixture, omit_release if fid=="A4" else None)
    loader.load(db)


def query(db, sql, parameters=()):
    cursor = db.execute(sql, parameters)
    names = [x[0] for x in cursor.description]
    return [dict(zip(names, row, strict=True)) for row in cursor.fetchall()]


def retrieve(db, fid):
    """Reconstruct analyst rows and public options from P0, not from source YAML.

    Nulls for withheld values are absent from the resulting dictionaries.
    A4 timing admission must additionally pass eligible_fields().
    """
    fields = bindings()["fixtures"][fid]["fields"]
    records = query(db, """SELECT record_id FROM terroir.source_record
        WHERE regexp_full_match(locator, ?) ORDER BY locator""", [f"fixtures/{fid}/rows/[0-9]{{6}}"])
    rows = {r["record_id"]: {} for r in records}

    def put(record, field, value):
        row = rows[record]
        if field in row and row[field] != value:
            raise ProjectionError(f"Conflicting projection {record}/{field}")
        row[field] = value

    if fid == "A3":
        cells = query(db, """SELECT c.*, m.variable_id, m.level_value,
            q.property, q.basis, q.canonical_unit, q.value_kind
            FROM terroir.v_design_cells c JOIN terroir.stratum_member m USING(study_id, cell_id)
            JOIN terroir.quantity q ON c.outcome_quantity_id=q.quantity_id
                AND c.outcome_quantity_revision=q.revision
            WHERE study_id=? ORDER BY cell_id, variable_id""", [fid])
        for c in cells:
            spec = bindings()["fixtures"][fid]["aggregate_quantity"]
            if [c["value_kind"], c["property"], c["basis"], c["canonical_unit"]] != spec or (
                c["design_id"] != c["design_kind"] or c["outcome_quantity_revision"] != REV
                or c["outcome_quantity_id"] != f"{fid}.endpoint"
            ):
                raise ProjectionError("Aggregate design/quantity binding drift")
            rid = c["record_id"]
            put(rid, c["design_id"], c["observed_count"])
            put(rid, "arm", c["arm"])
            put(rid, "endpoint", c["outcome_value"])
            put(rid, c["variable_id"], int(c["level_value"]))
            if c["design_id"] == "randomized":
                put(rid, "assignment", c["assignment_mechanism"])
        if len(cells) != 4 * len(rows):
            raise ProjectionError("Aggregate design/stratum cardinality changed")
    else:
        observed = query(db, """SELECT o.*, t.original_value AS day, s.locator AS signal_locator
            FROM terroir.v_observed_quantity o
            LEFT JOIN terroir.time_point t ON o.study_id=t.study_id AND o.acquisition_time_id=t.time_id
            LEFT JOIN terroir.source_record s ON o.signal_source_id=s.record_id
            WHERE o.study_id=? ORDER BY o.observation_id, o.version_id""", [fid])
        seen = set()
        for o in observed:
            rid = o["source_id"]
            field = o["quantity_id"].removeprefix(f"{fid}.")
            key = (rid, field)
            if key in seen or o["version_id"] != REV or field not in fields or not isinstance(fields[field], list):
                raise ProjectionError(f"Unexpected quantity/version/grain {key}")
            seen.add(key)
            if o["record_id"] != f"{rid}/{field}":
                raise ProjectionError(f"Wrong exact source field lineage at {key}")
            kind, prop, basis, unit = fields[field]
            if (o["value_kind"], o["property"], o["basis"], o["original_unit"],
                    o["quantity_unit"], o["quantity_revision"]) != (kind, prop, basis, unit, unit, REV):
                raise ProjectionError(f"Quantity/basis binding drift at {key}")
            if o["value_state"] == "provided":
                put(rid, field, o["original_numeric"] if o["value_kind"]=="numeric" else o["original_value"])
            elif o["value_state"] != "withheld":
                raise ProjectionError(f"Unresolved value state at {key}")
            if fid in ("A1", "A2", "A4", "A6"):
                put(rid, "run" if fid=="A1" else "unit", o["unit_id"])
            if fid == "A1":
                put(rid, "day", int(o["day"]))
            if fid == "A5" and field in ("sensor","readout") and o["signal_locator"]:
                put(rid, "sensor_source" if field=="sensor" else "source", o["signal_locator"].split("/")[-1])
        if len(seen) != len(rows) * sum(isinstance(x, list) for x in fields.values()):
            raise ProjectionError("Observation cardinality changed")

    if fid in ("A2","A4"):
        partitions = {r["unit_id"]: r for r in query(db, """SELECT * FROM terroir.v_group_partition
            WHERE study_id=? AND contract_id='fixture'""", [fid])}
        for rid, r in rows.items():
            p = partitions[r["unit"]]
            put(rid, "group_split" if fid=="A2" else "split", p["partition_name"])
            if fid=="A2":
                put(rid, "family", p["member_id"])
    if fid == "A7":
        reps = query(db, """SELECT * FROM terroir.v_candidate_replicates WHERE study_id=?
            AND contract_id='fixture' ORDER BY replicate_id, quantity_id""", [fid])
        if len(reps) != 4 * len(rows):
            raise ProjectionError("Missing or duplicated candidate replicate endpoint")
        for r in reps:
            put(r["record_id"], "rate", float(r["tested_level"]))
            field = r["quantity_id"].removeprefix(f"{fid}.")
            if r["value_state"] != "provided" or rows[r["record_id"]].get(field) != r["original_numeric"]:
                raise ProjectionError("Candidate endpoint join is incomplete or disagrees")
    for r in rows.values():
        if set(r) != set(fields) - withheld_fields(fid, r) or any(v is None for v in r.values()):
            raise ProjectionError(f"{fid}: incomplete canonical row")

    contract, = query(db, """SELECT c.*, t.original_value AS cutoff_day
        FROM terroir.analysis_contract c LEFT JOIN terroir.time_point t
        ON c.study_id=t.study_id AND c.cutoff_time_id=t.time_id
        WHERE c.study_id=? AND c.contract_id='fixture'""", [fid])
    options = {}
    if fid == "A1":
        options = {"run": contract["window_ref"], "through_day": int(contract["cutoff_day"])}
    if fid == "A4":
        clocks = {}
        for o in query(db, """SELECT DISTINCT o.quantity_id, a.original_value AS acquisition,
            r.original_value AS release FROM terroir.v_observed_quantity o
            LEFT JOIN terroir.time_point a ON o.study_id=a.study_id AND o.acquisition_time_id=a.time_id
            LEFT JOIN terroir.time_point r ON o.study_id=r.study_id AND o.release_time_id=r.time_id
            WHERE o.study_id=?""", [fid]):
            if o["release"] is not None:
                field = o["quantity_id"].removeprefix(f"{fid}.")
                if field in clocks:
                    raise ProjectionError("Nonuniform field clocks")
                clocks[field] = [int(o["acquisition"]), int(o["release"])]
        horizon, = query(db, """SELECT original_value FROM terroir.time_point WHERE study_id=? AND time_id=?""",
                         [fid, contract["endpoint_rule_ref"]])
        options = {"origin": int(contract["cutoff_day"]), "horizon": int(horizon["original_value"]),
                   "clocks": clocks, "partitions": {p: [r["unit"] for r in rows.values() if r["split"]==p]
                                                   for p in ("train","test")}}
    if fid in ("A5","A7"):
        criteria = {r["criterion_id"]: r for r in query(db, """SELECT * FROM terroir.criterion
            WHERE study_id=? AND contract_id='fixture'""", [fid])}
        expected = {"threshold": ("sensor", "<", "flagged low sensor", None)} if fid=="A5" else {
            "ammonia": ("ammonia", "<=", "every replicate", None),
            "viable": ("viable", ">=", "every replicate", "percent"),
            "titer": ("titer", ">=", "every replicate", None)}
        if set(criteria) != set(expected):
            raise ProjectionError("Criterion identity changed")
        for cid, (field, comparator, aggregation, unit) in expected.items():
            c = criteria[cid]
            if (c["quantity_id"], c["quantity_revision"], c["comparator"], c["aggregation_rule"], c["bound_unit"]) != (
                    f"{fid}.{field}", REV, comparator, aggregation, unit):
                raise ProjectionError("Criterion semantic contract changed")
        options = {"threshold": criteria["threshold"]["bound"]} if fid=="A5" else {
            "limits": [criteria[f]["bound"] for f in ("ammonia","viable","titer")]}
    return list(rows.values()), options


def eligible_fields(db):
    """A4 inclusive exact-version timing gate: only fields available for every unit."""
    counts = query(db, """SELECT quantity_id, count(DISTINCT unit_id) AS n
        FROM terroir.v_asof_observation WHERE study_id='A4' AND contract_id='fixture'
        GROUP BY quantity_id""")
    n, = db.execute("SELECT count(*) FROM terroir.experimental_unit WHERE study_id='A4'").fetchone()
    return {r["quantity_id"].removeprefix("A4.") for r in counts if n and r["n"] == n}
