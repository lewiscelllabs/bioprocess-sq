"""P3 control suite: re-use P0 structural examples, never fixture/oracle imports."""
from collections import Counter
from copy import deepcopy
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

import duckdb

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import test_terroir_cdm as p0
from terroir_cdm import ContractError, new_database
from terroir_semantic import (MappingError, load_mapping, project, subject,
                              validate_mapping)


class SemanticTests(unittest.TestCase):
    def setUp(self):
        # The accepted P0 A/B example and insertion helpers remain the only
        # starting fixture. P3 creates no new biological data or source adapter.
        self.fixture = p0.TerroirCoreTests()
        self.fixture.setUp()
        self.addCleanup(self.fixture.tearDown)
        self.db = self.fixture.db
        self.add = self.fixture.add
        self.version = self.fixture.version
        self.observation = self.fixture.observation
        self.select = self.fixture.select

    def equivalent(self, sql, rows):
        self.assertEqual(Counter(self.db.execute(sql).fetchall()), Counter(rows))

    def test_observation_quantity_unit_basis_provenance_and_repeat_scope(self):
        g = project(self.db)
        v = g.value
        out = []
        for node in g.select("ObservationVersion"):
            q = g.follow(node, "quantityRef")
            sampled = g.follow(node, "sampleRef")
            unit = g.follow(sampled, "unitRef")
            provenance = g.follow(node, "record_idRef")
            artifact = g.follow(provenance, "artifactRef")
            out.append((*node["key"], v(unit, "unit_id"), v(q, "property"), v(q, "basis"),
                        v(node, "original_numeric"), v(node, "original_unit"),
                        v(node, "canonical_numeric"), v(node, "canonical_unit"),
                        v(provenance, "locator"), v(artifact, "sha256")))
        self.assertEqual(len(out), 2)
        self.equivalent("""SELECT o.study_id,o.observation_id,o.version_id,s.unit_id,
            o.property,o.basis,o.original_numeric,o.original_unit,o.canonical_numeric,
            o.canonical_unit,r.locator,a.sha256 FROM terroir.v_observed_quantity o
            JOIN terroir.sample s USING(study_id,sample_id)
            JOIN terroir.source_record r ON o.record_id=r.record_id
            JOIN terroir.source_artifact a USING(artifact_id)""", out)
        a, b = g.get("ObservationVersion", "A", "o1", "r1"), g.get("ObservationVersion", "B", "o1", "r1")
        self.assertNotEqual(a["id"], b["id"])
        self.assertNotEqual(g.follow(a, "unitRef")["id"], g.follow(b, "unitRef")["id"])
        self.assertEqual(v(a, "canonical_numeric"), v(b, "canonical_numeric"))
        self.assertNotEqual(v(a, "original_unit"), v(b, "original_unit"))
        transform = g.follow(b, "conversionRef")
        self.assertEqual(v(transform, "transform_revision"), "example-reviewed-1")
        self.assertIsNotNone(g.follow(transform, "evidence_idRef"))
        # No concatenation/punctuation/Unicode collisions; class scope too.
        self.assertNotEqual(subject("ObservationVersion", ["a/b","c","d"]),
                            subject("ObservationVersion", ["a","b/c","d"]))
        self.assertNotEqual(subject("ObservationVersion", ["a","b","%"]),
                            subject("ObservationVersion", ["a","b","%25"]))
        self.assertNotEqual(subject("ObservationVersion", ["A","o1","r1"]),
                            subject("RetrospectiveCandidate", ["A","o1","r1"]))

    def test_same_unit_label_different_quantity_basis_stays_distinct(self):
        # Repeat the accepted P0 wrong-basis quantity definition, but make a
        # valid identity-unit observation rather than attempting conversion.
        self.add("quantity",quantity_id="total",revision="1",property="total-cells",
                 basis="total-count-per-culture-volume",value_kind="numeric",
                 canonical_unit="cells/mL",definition_id="src")
        self.observation("A","total",target_kind="sample",sample_id="s1",quantity="total")
        self.version("A","total","r1",release="release")
        g=project(self.db)
        v=g.value
        groups=Counter()
        for member in g.select("RetrospectiveCandidate"):
            n=g.follow(member,"observationVersionRef")
            q=g.follow(n,"quantityRef")
            groups[(v(q,"property"),v(q,"basis"),v(n,"canonical_unit"))]+=1
        rows=[(*key,count) for key,count in groups.items()]
        self.equivalent("""SELECT property,basis,canonical_unit,count(*)
                          FROM terroir.v_retro_observation GROUP BY ALL""",rows)
        self.assertEqual(len(groups),2)
        self.assertEqual(sorted(groups.values()),[1,2])
        self.assertNotEqual(g.follow(g.get("ObservationVersion","A","total","r1"),"quantityRef")["id"],
                            g.follow(g.get("ObservationVersion","A","o1","r1"),"quantityRef")["id"])

    def test_unknown_release_exact_revision_and_null_grain(self):
        self.observation("A", "unknown", target_kind="sample", sample_id="s1")
        self.version("A", "unknown", "r1")
        self.select("A", "unknown", "r1")
        self.version("A", "o1", "r2", previous="r1", release_state="withheld",
                     release_reported=True, release_source_id="other", release_reason="illustrative unresolved release")
        self.observation("A", "source-only", target_kind="source-record-only")
        self.version("A", "source-only", "r1", acquire=None)
        g = project(self.db)
        v = g.value
        # Reconstruct the retrospective gate from mapped version values, not
        # the precomputed membership, and compare also the view membership.
        derived = [tuple(n["key"]) for n in g.select("ObservationVersion")
                   if v(n, "value_state") == "provided" and g.follow(n, "unitRef") is not None
                   and v(n, "canonical_numeric") is not None]
        membership = [tuple(g.follow(n, "observationVersionRef")["key"])
                      for n in g.select("RetrospectiveCandidate")]
        sql = "SELECT study_id,observation_id,version_id FROM terroir.v_retro_observation"
        self.equivalent(sql, derived)
        self.equivalent(sql, membership)
        self.assertIn(("A", "o1", "r2"), derived)
        self.assertIn(("A", "unknown", "r1"), derived)
        self.assertNotIn(("A", "source-only", "r1"), derived)
        revised = g.get("ObservationVersion", "A", "o1", "r2")
        self.assertEqual(g.follow(revised, "priorVersionRef")["key"], ["A", "o1", "r1"])
        self.assertIsNone(g.follow(revised, "release_time_idRef"))
        self.assertEqual(v(revised, "release_state"), "withheld")
        self.assertEqual(v(revised, "release_reason"), "illustrative unresolved release")
        source_only = g.get("ObservationVersion", "A", "source-only", "r1")
        self.assertIsNone(g.follow(source_only, "unitRef"))
        self.assertTrue(any(r["subject"] == source_only["id"] and r["code"] == "unresolved-grain"
                            for r in g.unresolved))
        self.assertEqual([tuple(n["key"]) for n in g.select("ProspectiveCandidate")], [("A","c","o1","r1")])
        self.equivalent("""SELECT study_id,contract_id,observation_id,version_id,
                          acquisition_us,release_us,cutoff_us FROM terroir.v_asof_observation""",
                        self.timing_query(g))

    def timing_query(self, g):
        """Traverse mapped selection, contract, time and version edges,
        independently apply the bounded P0 timing gate (not an evaluator)."""
        v = g.value
        out = []
        for s in g.select("AnalysisSelection"):
            if v(s, "usage") != "predictor":
                continue
            o = g.follow(s, "observationVersionRef")
            c = g.follow(s, "contractRef")
            cut = g.follow(c, "cutoff_time_idRef")
            unit = g.follow(o, "unitRef")
            if (v(o, "value_state") != "provided" or v(o, "release_state") != "provided"
                    or unit is None or cut is None or v(cut, "time_state") != "provided"):
                continue
            clock = g.follow(cut, "clockRef")
            scoped_unit = g.follow(clock, "scopeUnitRef")
            if scoped_unit is not None and scoped_unit["id"] != unit["id"]:
                continue
            def aligned(relation):
                point = g.follow(o, relation)
                if point is None:
                    return None
                row = g.get("AlignedTime", point["key"][0], point["key"][1], clock["key"][1])
                return None if row is None else v(row, "aligned_us")
            ac, rel, col = (aligned(r) for r in ("acquisition_time_idRef","release_time_idRef",
                                                "collection_time_idRef"))
            cutoff = v(cut, "normalized_us")
            if None in (ac, rel, cutoff) or not ac <= rel <= cutoff:
                continue
            if v(o, "target_kind") != "unit" and (col is None or col > ac):
                continue
            out.append((*s["key"], ac, rel, cutoff))
        return out

    def test_timing_equivalence_late_release_nonpredictor_and_exact_cutoff(self):
        self.fixture.test_late_revision_and_nonpredictor_are_not_available()
        g = project(self.db)
        sql = """SELECT study_id,contract_id,observation_id,version_id,
                        acquisition_us,release_us,cutoff_us FROM terroir.v_asof_observation"""
        expected = [("A","c","o1","r1",24*p0.HOUR,25*p0.HOUR,25*p0.HOUR)]
        self.assertEqual(self.timing_query(g), expected)
        self.equivalent(sql, self.timing_query(g))
        v = g.value
        self.equivalent(sql, [(*n["key"], v(n,"acquisition_us"), v(n,"release_us"), v(n,"cutoff_us"))
                              for n in g.select("ProspectiveCandidate")])
        n = g.get("ProspectiveCandidate", "A","c","o1","r1")
        self.assertEqual(g.follow(g.follow(n,"selectionRef"),"evidence_idRef")["key"], ["src"])

    def test_direct_alignment_and_microsecond_negative_control(self):
        # Accepted P0 controls for no alignment, then evidenced direct
        # alignment, then a one-microsecond-late observation.
        self.fixture.test_time_alignment_needs_explicit_evidence_and_exact_ticks()
        g = project(self.db)
        sql = """SELECT study_id,contract_id,observation_id,version_id,
                        acquisition_us,release_us,cutoff_us FROM terroir.v_asof_observation"""
        self.equivalent(sql, self.timing_query(g))
        self.assertEqual({row[2] for row in self.timing_query(g)}, {"o1","aligned"})
        align = g.get("ClockAlignment","A","different","c1")
        self.assertEqual(g.follow(align,"evidence_idRef")["key"], ["transform"])
        self.assertIsNone(g.get("AlignedTime","A","other-release","does-not-exist"))
        self.assertIsNone(g.get("ProspectiveCandidate","A","c","late-tick","r1"))

    def test_censored_and_ambiguous_unit_not_asserted(self):
        self.fixture.test_censored_missing_and_unitless_original_not_imputed()
        g = project(self.db)
        v = g.value
        subset = [n for n in g.select("ObservationVersion") if n["key"][1] in {"censored","missing","local"}]
        self.equivalent("""SELECT observation_id,value_state,canonical_numeric,censor_limit,original_numeric
            FROM terroir.v_observed_quantity WHERE observation_id IN ('censored','missing','local')""",
            [(n["key"][1],v(n,"value_state"),v(n,"canonical_numeric"),v(n,"censor_limit"),v(n,"original_numeric")) for n in subset])
        local = g.get("ObservationVersion","A","local","r1")
        self.assertIsNone(v(local,"canonical_numeric"))
        self.assertIsNone(g.follow(local,"conversionRef"))
        self.assertIn("unqualified-numeric", {r["code"] for r in g.unresolved if r["subject"] == local["id"]})
        self.assertTrue(all(m["target_term"] is None for m in g.metadata["unresolved_external_mappings"]))
        self.assertIn("ambiguous",{m["status"] for m in g.metadata["unresolved_external_mappings"]})

    def test_lineage_and_assay_provenance(self):
        self.add("calibration",calibration_id="cal",method_id="M-count",method_revision="1",
                 signal_definition_ref="illustrative signal",gain=1,offset_value=0,
                 valid_min=0,valid_max=100,evidence_id="transform")
        self.add("assay",study_id="A",assay_id="a",sample_id="s1",method_id="M-count",
                 method_revision="1",signal_source_id="other",calibration_id="cal",source_id="src")
        self.observation("A","derived",target_kind="assay",assay_id="a")
        self.version("A","derived","r1")
        self.add("derivation",study_id="A",derivation_id="d",result_observation_id="derived",
                 result_version_id="r1",transform_revision="illustrative:v1",applicability_ref="declared",evidence_id="transform")
        self.add("derivation_input",study_id="A",derivation_id="d",observation_id="o1",version_id="r1",input_role="signal")
        g = project(self.db)
        rows = []
        for n in g.select("DerivationInput"):
            d = g.follow(n,"derivationRef")
            target = g.follow(d,"observationVersionRef")
            src = g.follow(n,"observationVersionRef")
            evidence = g.follow(d,"evidence_idRef")
            rows.append((target["key"][0],target["key"][1],target["key"][2],src["key"][1],src["key"][2],
                         g.value(n,"input_role"),g.value(d,"transform_revision"),g.value(evidence,"locator")))
        self.equivalent("""SELECT d.study_id,d.result_observation_id,d.result_version_id,i.observation_id,
                  i.version_id,i.input_role,d.transform_revision,r.locator FROM terroir.derivation d
                  JOIN terroir.derivation_input i USING(study_id,derivation_id)
                  JOIN terroir.source_record r ON d.evidence_id=r.record_id""",rows)
        self.assertEqual(len(rows),1)
        derived = g.get("ObservationVersion","A","derived","r1")
        self.assertEqual(g.follow(derived,"signal_source_idRef")["key"],["other"])
        self.assertEqual(g.follow(g.follow(derived,"calibrationRef"),"evidence_idRef")["key"],["transform"])
        # A broken lineage is rejected by P0 before projection.
        self.add("derivation_input",study_id="A",derivation_id="d",observation_id="derived",
                 version_id="r1",input_role="invalid-self")
        with self.assertRaises(ContractError):
            project(self.db)

    def test_design_candidate_outer_join_and_assignment_delivery(self):
        self.add("design",study_id="A",design_id="D",design_kind="observational",evidence_id="src")
        self.add("factor",study_id="A",design_id="D",factor_id="rate",definition="fixture role")
        self.add("assignment",study_id="A",design_id="D",unit_id="v1",factor_id="rate",assigned_level="2",source_id="src")
        self.add("exposure",study_id="A",design_id="D",unit_id="v1",factor_id="rate",exposure_id="e",delivered_level="3",source_id="src")
        self.add("stratum_cell",study_id="A",cell_id="cell",design_id="D",stratum_key="W",
                 arm="assigned",observed_count=4,outcome_value=2,record_id="raw-row")
        self.add("stratum_member",study_id="A",cell_id="cell",variable_id="W",level_value="1",evidence_id="src")
        self.add("candidate",study_id="A",contract_id="c",candidate_id="rate",design_id="D",
                 factor_id="rate",tested_level="2",record_id="src")
        for rid,record in [("record-ordinal","raw-row"),("unmatched","other")]:
            self.add("candidate_replicate",study_id="A",contract_id="c",candidate_id="rate",
                     replicate_id=rid,record_id=record,evidence_id="src")
        self.observation("A","rep",target_kind="source-record-only")
        self.version("A","rep","r1",acquire=None)
        self.select("A","rep","r1",usage="endpoint")
        g = project(self.db)
        v = g.value
        self.equivalent("""SELECT study_id,cell_id,observed_count,design_kind FROM terroir.v_design_cells""",
                        [(*n["key"],v(n,"observed_count"),v(g.follow(n,"designRef"),"design_kind"))
                         for n in g.select("DesignCell")])
        self.assertEqual(v(g.select("Assignment")[0],"assigned_level"),"2")
        self.assertEqual(v(g.select("Exposure")[0],"delivered_level"),"3")
        rows=[]
        for n in g.select("CandidateReplicate"):
            endpoint=g.follow(n,"observationVersionRef")
            rows.append((*n["key"][:4],v(n,"unit_id"),*(endpoint["key"][1:] if endpoint else [None,None])))
        self.equivalent("""SELECT study_id,contract_id,candidate_id,replicate_id,unit_id,observation_id,version_id
                         FROM terroir.v_candidate_replicates""",rows)
        self.assertEqual(len(rows),2)
        missing=g.get("CandidateReplicate","A","c","rate","unmatched",None,None)
        self.assertIsNone(g.follow(missing,"observationVersionRef"))
        self.assertIsNone(g.follow(missing,"unitRef"))
        self.assertIn("endpoint-unresolved",{r["code"] for r in g.unresolved if r["subject"]==missing["id"]})

    def test_group_membership_and_route_conjunction(self):
        self.add("experimental_unit",study_id="A",unit_id="v2",unit_kind="vessel",
                 definition="second test key",source_id="src")
        self.add("unit_group",study_id="A",group_id="F",group_kind="family",definition="declared group",source_id="src")
        for u in ("v1","v2"):
            self.add("group_member",study_id="A",group_id="F",unit_id=u,source_id="src")
        self.add("analysis_contract",study_id="A",contract_id="split",revision="1",sqi_ref="illustrative",
                 estimand_ref="split",split_policy_ref="group disjoint",split_group_kind="family",source_id="src")
        self.add("partition_member",study_id="A",contract_id="split",member_id="F",member_kind="group",
                 group_id="F",partition_name="train",evidence_id="src")
        self.fixture.test_alternative_evidence_paths_are_conditional_not_answerability()
        g=project(self.db)
        v=g.value
        self.equivalent("""SELECT study_id,contract_id,member_kind,member_id,unit_id,partition_name
                         FROM terroir.v_group_partition""",
                        [(*n["key"],v(g.follow(n,"memberRef"),"partition_name")) for n in g.select("Partition")])
        rows=[]
        for path in g.select("Pathway"):
            requirements=[r for r in g.select("PathwayRequirement")
                          if g.follow(r,"pathwayRef")["id"]==path["id"]]
            satisfied=sum(v(r,"fulfillment_state")=="satisfied" for r in requirements)
            complete=(v(path,"applicability_state")=="applicable" and v(path,"qualification")=="qualified"
                      and bool(requirements) and satisfied==len(requirements))
            rows.append((*path["key"],len(requirements),satisfied,complete))
        sql="""SELECT study_id,contract_id,pathway_id,requirement_count,satisfied_count,declared_complete
               FROM terroir.v_route_evidence"""
        self.equivalent(sql,rows)
        self.equivalent(sql,[(*n["key"],v(n,"requirement_count"),v(n,"satisfied_count"),v(n,"declared_complete"))
                             for n in g.select("RouteEvidence")])
        self.assertEqual({row[2] for row in rows if row[-1]}, {"direct"})

    def test_contract_rejects_bad_scope_types_and_external_equivalence(self):
        manifest=load_mapping()
        bad=deepcopy(manifest)
        bad["mappings"]["ObservationVersion"]["subject_key"].remove("study_id")
        with self.assertRaises(MappingError):
            validate_mapping(self.db,bad)
        bad=deepcopy(manifest)
        bad["mappings"]["ObservationVersion"]["properties"][0][-1]="BIGINT"
        with self.assertRaises(MappingError):
            validate_mapping(self.db,bad)
        bad=deepcopy(manifest)
        link=next(r for r in bad["mappings"]["ObservationVersion"]["relations"] if r["term"].endswith(".unitRef"))
        link["source_columns"][0]="observation_id"
        with self.assertRaises(MappingError):
            validate_mapping(self.db,bad)
        bad=deepcopy(manifest)
        bad["unresolved_external_mappings"][0]["target_term"]="external-unverified"
        with self.assertRaises(MappingError):
            validate_mapping(self.db,bad)
        bad=deepcopy(manifest)
        bad["provenance"]["core_contract_sha256"]="0"*64
        with self.assertRaises(MappingError):
            validate_mapping(self.db,bad)
        # Deliberate wrong but structurally typed key join: refuse dangling
        # target rather than silently dropping or fabricating an entity.
        bad=deepcopy(manifest)
        link=next(r for r in bad["mappings"]["ObservationVersion"]["relations"] if r["term"].endswith(".unitRef"))
        link["source_columns"][1]="observation_id"
        link["nullable_columns"]=["observation_id"]
        with patch("terroir_semantic.load_mapping",return_value=bad):
            with self.assertRaises(MappingError):
                project(self.db)

    def test_deterministic_no_controlled_evidence_access_and_read_only(self):
        original=Path.read_bytes
        original_text=Path.read_text
        def guarded(path):
            if path.name in {"references.yaml","results.json","summary.json","qualification-summary.json"}:
                raise AssertionError("P3 accessed controlled evidence bytes")
            return original(path)
        def guarded_text(path,*args,**kwargs):
            if path.name in {"references.yaml","results.json","summary.json","qualification-summary.json"}:
                raise AssertionError("P3 accessed controlled evidence text")
            return original_text(path,*args,**kwargs)
        first=project(self.db).to_json()
        with patch.object(Path,"read_bytes",guarded), patch.object(Path,"read_text",guarded_text):
            self.assertEqual(first,project(self.db).to_json())
            with tempfile.TemporaryDirectory() as d:
                dbpath=Path(d)/"empty.duckdb"
                db=new_database(dbpath)
                db.close()
                with duckdb.connect(str(dbpath),read_only=True) as db:
                    self.assertEqual(project(db).nodes,{})
        self.assertEqual(self.db.execute("SELECT count(*) FROM terroir.v_observed_quantity").fetchone(),(2,))


if __name__=="__main__":
    unittest.main()
