"""P0 structural controls; no new biological generation or scoring.

Minimal records reuse the #269 illustrative A/B VCD values, same clock and
release examples. These are schema/eligibility controls, not the P1 adapter.
"""
import hashlib
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

import duckdb

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from terroir_cdm import (ContractError, VERSION, assert_valid, exact_time_us, initialize,
                         insert_rows, load_contract, new_database, validate)

HOUR = 3600 * 10**6


class TerroirCoreTests(unittest.TestCase):
    def setUp(self):
        self.db = new_database()
        self.add("source_artifact", artifact_id="example", source_namespace="structural-control",
                 revision="1", sha256=hashlib.sha256(b"structural-control").hexdigest(),
                 access_class="analyst-metadata")
        for i in ("src", "other", "approval", "transform", "raw-row"):
            self.add("source_record", record_id=i, artifact_id="example", locator=i)
        self.add("quantity", quantity_id="vcd", revision="1", property="viable-cells",
                 basis="viable-count-per-culture-volume", value_kind="numeric",
                 canonical_unit="cells/mL", definition_id="src")
        self.add("unit_conversion", conversion_id="per-L", quantity_id="vcd", quantity_revision="1",
                 source_unit="cells/L", target_unit="cells/mL", multiplier=.001,
                 offset_value=0, transform_revision="example-reviewed-1", evidence_id="transform")
        self.add("method", method_id="M-count", revision="1", procedure_ref="illustrative counting method", source_id="src")
        for study in ("A", "B"):
            self.add("study", study_id=study, source_id="src")
            self.add("experimental_unit", study_id=study, unit_id="v1",
                     unit_kind="vessel", definition="illustrative unit", source_id="src")
            self.add("clock", study_id=study, clock_id="c1", scope_unit_id="v1",
                     clock_kind="elapsed", origin_ref="declared inoculation", source_id="src")
            self.time(study, "sample", "24", "h", 24*HOUR) if study == "A" else self.time(study, "sample", "1", "d", 24*HOUR)
            self.time(study, "release", "25", "h", 25*HOUR) if study == "A" else self.time(study, "release", "1.25", "d", 30*HOUR)
            self.time(study, "cutoff", "25", "h", 25*HOUR)
            self.add("sample", study_id=study, sample_id="s1", unit_id="v1",
                     collection_time_id="sample", source_id="src")
            self.observation(study, "o1", target_kind="sample", sample_id="s1")
            self.add("analysis_contract", study_id=study, contract_id="c", revision="1",
                     sqi_ref="illustrative", estimand_ref="timing-only", cutoff_time_id="cutoff", source_id="src")
        self.version("A", "o1", "r1", value=1000000, release="release")
        self.version("B", "o1", "r1", value=1000000000, unit="cells/L", canonical=1000000,
                     conversion="per-L", release="release")
        for study in ("A", "B"):
            self.select(study, "o1", "r1")

    def tearDown(self):
        self.db.close()

    def add(self, table, **row):
        insert_rows(self.db, table, [row])

    def time(self, study, name, original, scale, ticks, clock="c1"):
        self.add("time_point", study_id=study, time_id=name, clock_id=clock,
                 time_state="provided", original_value=original, original_scale=scale,
                 normalized_us=ticks, source_id="src")

    def observation(self, study, oid, *, target_kind, quantity="vcd", **target):
        self.add("observation", study_id=study, observation_id=oid, target_kind=target_kind,
                 quantity_id=quantity, quantity_revision="1", source_id="raw-row", **target)

    def version(self, study, oid, vid, *, value=1000000, unit="cells/mL",
                canonical=1000000, conversion=None, release=None, previous=None,
                acquire="sample", **extra):
        data=dict(study_id=study, observation_id=oid, version_id=vid,
                  supersedes_version_id=previous, value_state="provided", original_value=str(value),
                  original_numeric=value, original_unit=unit, canonical_numeric=canonical,
                  canonical_unit="cells/mL" if canonical is not None else None,
                  conversion_id=conversion, acquisition_time_id=acquire,
                  method_id="M-count", method_revision="1", record_id="src")
        if release:
            data.update(release_state="provided", release_time_id=release,
                        release_reported=True, release_source_id="approval")
        data.update(extra)
        self.add("observation_version", **data)

    def select(self, study, oid, vid, usage="predictor", contract="c"):
        self.add("analysis_observation", study_id=study, contract_id=contract, observation_id=oid,
                 version_id=vid, usage=usage, evidence_id="src")

    def codes(self):
        return {item.code for item in validate(self.db)}

    def query(self, sql):
        return self.db.execute(sql).fetchall()

    def test_fresh_database_and_study_scoped_grain(self):
        assert_valid(self.db)
        self.assertEqual(self.query("SELECT version FROM terroir.contract_version"), [(VERSION,)])
        self.assertEqual(self.query("SELECT count(*) FROM terroir.registry_role"), [(66,)])
        self.assertEqual(self.query("""SELECT study_id,unit_id,sample_id,canonical_numeric,
             original_unit FROM terroir.v_observed_quantity ORDER BY study_id"""),
                         [("A","v1","s1",1000000,"cells/mL"),("B","v1","s1",1000000,"cells/L")])
        # Exact inclusive cutoff; B's otherwise equivalent observation is late.
        self.assertEqual(self.query("SELECT study_id,version_id FROM terroir.v_asof_observation"),
                         [("A","r1")])
        self.assertEqual(len(self.query("SELECT * FROM terroir.v_retro_observation")), 2)
        with self.assertRaises(duckdb.ConstraintException):
            self.add("sample", study_id="A", sample_id="orphan", unit_id="absent", source_id="src")
        with self.assertRaises(duckdb.ConstraintException):
            self.observation("A", "bad", target_kind="sample", unit_id="v1", sample_id="s1")

    def test_exact_version_unknown_release_retains_observation(self):
        self.observation("A", "unknown", target_kind="sample", sample_id="s1")
        self.version("A", "unknown", "r1")
        self.select("A", "unknown", "r1")
        self.version("A", "o1", "r2", value=1000000, release=None, previous="r1",
                     release_state="withheld", release_reported=True, release_source_id="other",
                     release_reason="illustrative unresolved release")
        self.observation("A", "source-only", target_kind="source-record-only")
        self.version("A", "source-only", "r1", acquire=None)
        assert_valid(self.db)
        self.assertEqual(self.query("""SELECT observation_id,version_id,release_state,canonical_numeric
            FROM terroir.v_retro_observation WHERE study_id='A' ORDER BY observation_id,version_id"""),
            [("o1","r1","provided",1000000),("o1","r2","withheld",1000000),("unknown","r1","unknown",1000000)])
        self.assertEqual(self.query("SELECT observation_id,version_id FROM terroir.v_asof_observation"),
                         [("o1","r1")])
        self.assertEqual(self.query("SELECT unit_id FROM terroir.v_observed_quantity WHERE observation_id='source-only'"),
                         [(None,)])
        self.select("A","o1","r2")
        self.assertIn("ambiguous-predictor-version", self.codes())

    def test_late_revision_and_nonpredictor_are_not_available(self):
        self.time("A","late","30","h",30*HOUR)
        self.version("A","o1","r2",value=1000000,release="late",previous="r1")
        self.add("analysis_contract",study_id="A",contract_id="revised",revision="1",
                 sqi_ref="illustrative",estimand_ref="timing-only",cutoff_time_id="cutoff",source_id="src")
        self.select("A","o1","r2",contract="revised")
        self.observation("A","endpoint",target_kind="sample",sample_id="s1")
        self.version("A","endpoint","r1",release="release")
        self.select("A","endpoint","r1",usage="endpoint")
        assert_valid(self.db)
        self.assertEqual(self.query("SELECT contract_id,observation_id,version_id FROM terroir.v_asof_observation"),
                         [("c","o1","r1")])

    def test_time_alignment_needs_explicit_evidence_and_exact_ticks(self):
        self.add("clock",study_id="A",clock_id="different",scope_unit_id="v1",
                 clock_kind="elapsed",origin_ref="different event",source_id="src")
        self.time("A","other-release","1","h",HOUR,clock="different")
        self.observation("A","aligned",target_kind="sample",sample_id="s1")
        self.version("A","aligned","r1",release="other-release")
        self.select("A","aligned","r1")
        assert_valid(self.db)
        self.assertEqual(self.query("SELECT observation_id FROM terroir.v_asof_observation"),[("o1",)])
        self.add("clock_alignment",study_id="A",from_clock_id="different",to_clock_id="c1",
                 offset_us=24*HOUR,transform_revision="qualified-example",evidence_id="transform")
        assert_valid(self.db)
        self.assertEqual(set(self.query("SELECT observation_id,release_us FROM terroir.v_asof_observation")),
                         {("o1",25*HOUR),("aligned",25*HOUR)})
        self.time("A","late-tick","90000.000001","s",25*HOUR+1)
        self.observation("A","late-tick",target_kind="sample",sample_id="s1")
        self.version("A","late-tick","r1",release="late-tick")
        self.select("A","late-tick","r1")
        assert_valid(self.db)
        self.assertNotIn(("late-tick",), self.query("SELECT observation_id FROM terroir.v_asof_observation"))
        self.assertIsNone(exact_time_us("0.000000001","s","elapsed"))
        self.assertEqual(exact_time_us("1970-01-01T01:00:00+01:00","iso8601","instant"),0)
        self.assertIsNone(exact_time_us("1970-01-01T00:00:00","iso8601","instant"))
        self.assertIsNone(exact_time_us("1970-01-01T00:00:00.0000001Z","iso8601","instant"))

    def test_wrong_clock_time_order_and_fabricated_release_rejected(self):
        self.time("A","early","23","h",23*HOUR)
        self.observation("A","early",target_kind="sample",sample_id="s1")
        self.version("A","early","r1",release="early")
        self.assertIn("time-order",self.codes())
        self.time("A","wrong","24","h",25*HOUR)
        self.assertIn("time-normalization",self.codes())
        with self.assertRaises(duckdb.ConstraintException):
            self.version("A","o1","imputed",release_state="provided")

    def test_wrong_quantity_conversion_and_nonfinite_rejected(self):
        self.add("quantity",quantity_id="total",revision="1",property="total-cells",
                 basis="total-count-per-culture-volume",value_kind="numeric",canonical_unit="cells/mL",definition_id="src")
        self.observation("A","total",target_kind="sample",sample_id="s1",quantity="total")
        self.version("A","total","r1",value=1000000000,unit="cells/L",conversion="per-L")
        self.assertIn("unit-transform",self.codes())
        self.observation("A","incorrect",target_kind="sample",sample_id="s1")
        self.version("A","incorrect","r1",canonical=1000)
        self.assertIn("unit-transform",self.codes())
        self.observation("A","nonfinite",target_kind="sample",sample_id="s1")
        self.version("A","nonfinite","r1",value=float("nan"),canonical=float("nan"))
        self.assertIn("nonfinite-value",self.codes())

    def test_censored_missing_and_unitless_original_not_imputed(self):
        for oid,state in (("censored","censored"),("missing","unknown")):
            self.observation("A",oid,target_kind="sample",sample_id="s1")
            values=dict(study_id="A",observation_id=oid,version_id="r1",value_state=state,
                        original_unit="cells/mL",reason="illustrative",record_id="src")
            if state=="censored":
                values.update(censor_limit=100,censor_qualifier="<",source_lexeme="<100")
            self.add("observation_version",**values)
        self.add("quantity",quantity_id="fixture-local",revision="1",property="fixture numeric role",
                 basis="source-local unspecified",value_kind="numeric",definition_id="src")
        self.observation("A","local",target_kind="source-record-only",quantity="fixture-local")
        self.version("A","local","r1",value=4,unit=None,canonical=None,acquire=None)
        assert_valid(self.db)
        self.assertEqual(self.query("""SELECT observation_id,value_state,canonical_numeric,censor_limit,original_numeric
            FROM terroir.v_observed_quantity WHERE observation_id IN ('censored','missing','local')
            ORDER BY observation_id"""),
            [("censored","censored",None,100,None),("local","provided",None,None,4),("missing","unknown",None,None,None)])

    def test_explicit_group_split_preservation_and_overlap(self):
        self.add("experimental_unit",study_id="A",unit_id="v2",unit_kind="vessel",definition="second test key",source_id="src")
        self.add("unit_group",study_id="A",group_id="F",group_kind="family",definition="declared group",source_id="src")
        for unit in ("v1","v2"):
            self.add("group_member",study_id="A",group_id="F",unit_id=unit,source_id="src")
        self.add("analysis_contract",study_id="A",contract_id="split",revision="1",sqi_ref="illustrative",
                 estimand_ref="split",split_policy_ref="group disjoint",split_group_kind="family",source_id="src")
        self.add("partition_member",study_id="A",contract_id="split",member_id="F",member_kind="group",
                 group_id="F",partition_name="train",evidence_id="src")
        assert_valid(self.db)
        self.assertEqual(set(self.query("SELECT unit_id,partition_name FROM terroir.v_group_partition")),
                         {("v1","train"),("v2","train")})
        self.add("partition_member",study_id="A",contract_id="split",member_id="v2",member_kind="unit",
                 unit_id="v2",partition_name="test",evidence_id="src")
        self.assertTrue({"partition-overlap","group-partition-overlap"} <= self.codes())

    def test_design_aggregate_and_source_record_replicate(self):
        self.add("design",study_id="A",design_id="D",design_kind="observational",evidence_id="src")
        self.add("factor",study_id="A",design_id="D",factor_id="rate",definition="fixture role")
        self.add("assignment",study_id="A",design_id="D",unit_id="v1",factor_id="rate",
                 assigned_level="2",source_id="src")
        self.add("exposure",study_id="A",design_id="D",unit_id="v1",factor_id="rate",
                 exposure_id="e",delivered_level="3",source_id="src")
        self.add("stratum_cell",study_id="A",cell_id="cell",design_id="D",stratum_key="W",
                 arm="assigned",observed_count=4,outcome_value=2,record_id="raw-row")
        self.add("stratum_member",study_id="A",cell_id="cell",variable_id="W",level_value="1",evidence_id="src")
        self.add("candidate",study_id="A",contract_id="c",candidate_id="rate",
                 design_id="D",factor_id="rate",tested_level="2",record_id="src")
        self.add("candidate_replicate",study_id="A",contract_id="c",candidate_id="rate",
                 replicate_id="record-ordinal",record_id="raw-row",evidence_id="src")
        self.observation("A","rep",target_kind="source-record-only")
        self.version("A","rep","r1",acquire=None)
        self.select("A","rep","r1",usage="endpoint")
        assert_valid(self.db)
        self.assertEqual(self.query("SELECT observed_count,design_kind FROM terroir.v_design_cells"),[(4,"observational")])
        self.assertEqual(self.query("SELECT assigned_level FROM terroir.assignment"),[("2",)])
        self.assertEqual(self.query("SELECT delivered_level FROM terroir.exposure"),[("3",)])
        self.assertEqual(self.query("SELECT replicate_id,unit_id,observation_id FROM terroir.v_candidate_replicates"),
                         [("record-ordinal",None,"rep")])
        self.add("candidate_replicate",study_id="A",contract_id="c",candidate_id="rate",
                 replicate_id="duplicate-record",record_id="raw-row",evidence_id="src")
        self.assertIn("duplicate-source-replicate",self.codes())

    def test_assay_provenance_and_exact_derivation_lineage(self):
        self.add("calibration",calibration_id="cal",method_id="M-count",method_revision="1",
                 signal_definition_ref="illustrative signal",gain=1,offset_value=0,
                 valid_min=0,valid_max=100, evidence_id="transform")
        self.add("assay",study_id="A",assay_id="a",sample_id="s1",method_id="M-count",
                 method_revision="1",signal_source_id="other",calibration_id="cal",source_id="src")
        self.observation("A","derived",target_kind="assay",assay_id="a")
        self.version("A","derived","r1")
        self.add("derivation",study_id="A",derivation_id="d",result_observation_id="derived",result_version_id="r1",
                 transform_revision="illustrative:v1",applicability_ref="declared",evidence_id="transform")
        self.assertIn("missing-derivation-input",self.codes())
        self.add("derivation_input",study_id="A",derivation_id="d",observation_id="o1",version_id="r1",input_role="signal")
        assert_valid(self.db)
        self.assertEqual(self.query("SELECT signal_source_id,calibration_id FROM terroir.v_observed_quantity WHERE observation_id='derived'"),
                         [("other","cal")])
        self.add("derivation_input",study_id="A",derivation_id="d",observation_id="derived",version_id="r1",input_role="invalid-self")
        self.assertIn("lineage-cycle",self.codes())

    def test_alternative_evidence_paths_are_conditional_not_answerability(self):
        for path,quality in (("direct","qualified"),("derived","qualified"),("proposed","proposed")):
            self.add("pathway",study_id="A",contract_id="c",pathway_id=path,information_target="target",
                     applicability_ref="illustrative applicability",applicability_state="applicable",
                     qualification=quality,evidence_id="src")
            self.add("pathway_requirement",study_id="A",contract_id="c",pathway_id=path,role_id="unit-id",
                     requirement_id="1",fulfillment_state="satisfied",evidence_id="src")
        self.add("pathway_requirement",study_id="A",contract_id="c",pathway_id="derived",role_id="calibration-basis",
                 requirement_id="2",fulfillment_state="missing")
        assert_valid(self.db)
        self.assertEqual(self.query("SELECT pathway_id,declared_complete FROM terroir.v_route_evidence ORDER BY pathway_id"),
                         [("derived",False),("direct",True),("proposed",False)])
        with self.assertRaises(duckdb.ConstraintException):
            self.add("pathway_requirement",study_id="A",contract_id="c",pathway_id="derived",role_id="unknown-role",
                     requirement_id="3",fulfillment_state="satisfied",evidence_id="src")

    def test_reference_data_not_allowed_and_pins_operator_only(self):
        with self.assertRaises(duckdb.ConstraintException):
            self.add("source_artifact",artifact_id="oracle",source_namespace="oracle",revision="1",
                     sha256="0"*64,access_class="oracle")
        with self.assertRaises(ValueError):
            self.add("registry_role",role_id="invented")
        old = Path.read_bytes

        def no_reference(path):
            if path.name in {"references.yaml","results.json","summary.json","qualification-summary.json"}:
                raise AssertionError("analyst opened controlled evidence artifact")
            return old(path)

        with patch.object(Path,"read_bytes",no_reference):
            assert_valid(self.db)
            fresh = new_database()
            fresh.close()
        self.assertEqual(len(load_contract(verify_evidence=True)["pins"]), 11)

    def test_file_database_persistence_and_version_guard(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"local.duckdb"
            conn=new_database(path)
            assert_valid(conn)
            with self.assertRaises(duckdb.CatalogException):
                initialize(conn)
            conn.close()
            conn=duckdb.connect(str(path),read_only=True)
            assert_valid(conn)
            conn.close()
        self.db.execute("UPDATE terroir.contract_version SET version='wrong'")
        with self.assertRaises(ContractError):
            assert_valid(self.db)


if __name__ == "__main__":
    unittest.main()
