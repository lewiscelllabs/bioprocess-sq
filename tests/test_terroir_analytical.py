"""P1 independent scientific replay, semantic preservation and failure boundaries."""
from contextlib import closing
from copy import deepcopy
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from check_terroir_fixtures import evaluate, prediction_bundle, replay
from evaluation_contract import load_yaml
from terroir_analytical import (
    INPUT, ProjectionError, analyst_projection, eligible_fields, load_analyst, retrieve,
)
from terroir_cdm import ContractError, assert_valid, new_database


class TerroirAnalyticalTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.inputs = load_yaml(ROOT / INPUT)
        cls.analyst = analyst_projection(cls.inputs)
        cls.db = new_database()
        load_analyst(cls.db, cls.analyst)

    @classmethod
    def tearDownClass(cls):
        cls.db.close()

    def test_all_33_independent_named_controls(self):
        report = replay()
        self.assertEqual(report["evidence_scope"], "mechanism-only")
        self.assertEqual(report["verified_sqis"], [])
        self.assertEqual(report["qualified_biological_substitutions"], 0)
        self.assertEqual(len(report["preservation"]), 7)
        self.assertTrue(all(r["matches_analyst_projection"] for r in report["preservation"]))
        self.assertEqual(sum(r["source_rows"] for r in report["preservation"]), 35)
        self.assertEqual(sum(r["withheld_cells"] for r in report["preservation"]), 8)
        self.assertEqual(len(report["controls"]), 33)
        self.assertEqual(sum(r["status"] == "tested-sufficient" for r in report["controls"]), 13)
        for r in report["controls"]:
            with self.subTest(control=r["control"], fixture=r["fixture"]):
                self.assertTrue(r["matches_reference"], r)

    def test_source_identity_grain_and_units(self):
        db = self.db
        self.assertEqual(db.execute("""SELECT study_id,count(*) FROM terroir.experimental_unit
            GROUP BY study_id ORDER BY study_id""").fetchall(), [
                ("A1",2),("A2",6),("A4",4),("A6",2)])
        self.assertEqual(db.execute("SELECT count(*) FROM terroir.sample").fetchone(), (0,))
        self.assertEqual(db.execute("SELECT count(*) FROM terroir.assay").fetchone(), (0,))
        self.assertEqual(db.execute("""SELECT count(*) FROM terroir.v_observed_quantity
            WHERE original_unit IS NOT NULL AND study_id <> 'A7'""").fetchone(), (0,))
        self.assertEqual(db.execute("""SELECT DISTINCT property,canonical_unit
            FROM terroir.v_observed_quantity WHERE canonical_unit IS NOT NULL
            ORDER BY property""").fetchall(), [("nonviable fraction","percent"),("viable fraction","percent")])
        self.assertEqual(db.execute("""SELECT count(*) FROM terroir.v_observed_quantity
            WHERE study_id='A1' AND unit_id='R1'""").fetchone(), (3,))
        self.assertEqual(len(retrieve(db,"A1")[0]), 4)

    def test_separate_aggregate_design_and_replication(self):
        self.assertEqual(self.db.execute("""SELECT design_id,count(*),sum(observed_count)
            FROM terroir.v_design_cells WHERE study_id='A3' GROUP BY design_id
            ORDER BY design_id""").fetchall(), [("observational",8,32),("randomized",8,8)])
        self.assertEqual(self.db.execute("""SELECT tested_level,count(DISTINCT replicate_id)
            FROM terroir.v_candidate_replicates WHERE study_id='A7'
            GROUP BY tested_level ORDER BY tested_level""").fetchall(),
                         [("1",1),("2",2),("3",1),("4",1),("5",2)])
        rows,_ = retrieve(self.db,"A7")
        self.assertEqual([r["titer"] for r in rows if r["rate"]==5], [1.5,3])
        self.assertEqual(evaluate(self.db,"A7",{}),(2,None))

    def test_source_missing_and_inadequate_independent_evidence(self):
        # Named reporting masks simulate missing inputs, not a defect in P0.
        self.assertEqual(evaluate(self.db,"A1",{"drop":["run"]}),(None,"missing-linkage"))
        self.assertEqual(evaluate(self.db,"A5",{"row":0,"drop":["source"]}),(None,"missing-reference-provenance"))
        self.assertEqual(evaluate(self.db,"A6",{"route":"signal","drop":["gain","offset"]}),
                         (None,"missing-calibration"))

    def test_semantic_design_gate_and_lineage(self):
        self.assertEqual(evaluate(self.db,"A2",{"route":"row_split"}),(None,"partition-overlap"))
        self.assertEqual(evaluate(self.db,"A5",{"row":1}),(None,"shared-source-or-calibration"))
        self.assertEqual(evaluate(self.db,"A5",{"row":3}),(None,"shared-source-or-calibration"))
        # Repeated generating-signal labels have shared provenance; calibration
        # label evidence does not invent unknown coefficients or validity bounds.
        rows,_ = retrieve(self.db,"A5")
        self.assertEqual(rows[1]["source"], rows[1]["sensor_source"])
        self.assertEqual(rows[3]["calibration"], rows[3]["sensor_calibration"])
        self.assertEqual(self.db.execute("SELECT count(*) FROM terroir.calibration").fetchone(),(0,))
        self.assertEqual(self.db.execute("""SELECT count(*) FROM terroir.v_route_evidence
            WHERE declared_complete""").fetchone(), (7,))

    def test_unknown_release_retains_value_but_not_prospective_eligibility(self):
        self.assertEqual(eligible_fields(self.db),{"timely"})
        for route in ("delayed","future","endpoint"):
            self.assertEqual(evaluate(self.db,"A4",{"route":route}),(None,"inadmissible-at-origin"))
        with closing(new_database()) as db:
            load_analyst(db,{"A4":self.analyst["A4"]},omit_release="timely")
            self.assertEqual(eligible_fields(db),set())
            self.assertEqual(evaluate(db,"A4",{"route":"timely"}),(None,"inadmissible-at-origin"))
            self.assertEqual(db.execute("""SELECT original_numeric,release_state,release_reported
                FROM terroir.v_observed_quantity WHERE quantity_id='A4.timely'
                ORDER BY observation_id""").fetchall(),
                             [(1.0,"unknown",False),(2.0,"unknown",False),(3.0,"unknown",False),(4.0,"unknown",False)])

    def test_transformation_loss_detected_even_when_structure_valid(self):
        # Simulated ETL omission: retain the source observation but fail the
        # contract-selected endpoint join for one replicate. Do not drop the row.
        with closing(new_database()) as db:
            load_analyst(db,{"A7":self.analyst["A7"]})
            db.execute("""DELETE FROM terroir.analysis_observation
                WHERE study_id='A7' AND observation_id='rows/000005/titer'""")
            assert_valid(db)
            with self.assertRaisesRegex(ProjectionError,"candidate replicate endpoint"):
                retrieve(db,"A7")

    def test_representation_gate_rejects_unqualified_conversion(self):
        # Deliberate invalid physical representation, not an observed P0 defect.
        with closing(new_database()) as db:
            load_analyst(db,{"A7":self.analyst["A7"]})
            db.execute("""INSERT INTO terroir.observation_version SELECT * REPLACE
                ('bad-transform' AS version_id,0.99 AS canonical_numeric)
                FROM terroir.observation_version
                WHERE study_id='A7' AND observation_id='rows/000000/viable'""")
            with self.assertRaises(ContractError) as ctx:
                assert_valid(db)
            self.assertIn("unit-transform",{f.code for f in ctx.exception.findings})

    def test_analytical_failure_distinct_from_missing_information(self):
        # Independent reference scoring rejects these computable but wrong estimands.
        self.assertEqual(evaluate(self.db,"A3",{"route":"crude","drop":["W","Z","randomized"]}),(3,None))
        self.assertEqual(evaluate(self.db,"A6",{"route":"imperfect_signal","drop":["direct","signal"]}),
                         ({"r1":4.5,"r2":5.5},None))

    def test_heldout_answer_values_never_enter_cdm_or_worker_bundle(self):
        changed = deepcopy(self.inputs)
        for fid, cols, split in (("A2",("endpoint",),"group_split"),
                                 ("A4",("endpoint","delayed","future"),"split")):
            fixture=changed["fixtures"][fid]
            for row in fixture["rows"]:
                if row[fixture["columns"].index(split)]=="test":
                    for field in cols:
                        row[fixture["columns"].index(field)]=99999
        self.assertEqual(analyst_projection(changed),self.analyst)
        self.assertEqual(self.db.execute("""SELECT count(*) FROM terroir.v_observed_quantity
            WHERE value_state='withheld' AND (original_value IS NOT NULL OR original_numeric IS NOT NULL
              OR source_lexeme IS NOT NULL OR canonical_numeric IS NOT NULL)""").fetchone(),(0,))
        self.assertEqual(self.db.execute("""SELECT count(*) FROM terroir.v_observed_quantity
            WHERE value_state='withheld'""").fetchone(),(8,))
        for fid, split, field in (("A2","group_split","feature"),("A4","split","timely")):
            rows,_=retrieve(self.db,fid)
            bundle=prediction_bundle(rows,split,field,"test")
            self.assertTrue(all(set(r)=={"unit",field} for r in bundle.test))
            self.assertTrue(all(set(r)=={"unit",field,"endpoint"} for r in bundle.train))
        bad=deepcopy(self.analyst["A4"])
        bad["rows"][-1]["endpoint"]=99999
        with closing(new_database()) as db:
            with self.assertRaisesRegex(ValueError,"unredacted"):
                load_analyst(db,{"A4":bad})
            self.assertEqual(db.execute("SELECT count(*) FROM terroir.study").fetchone(),(0,))
        with self.assertRaisesRegex(ValueError,"scoring data"):
            evaluate(self.db,"A1",{"value":4})

    def test_analyst_adapter_does_not_read_references(self):
        original_bytes, original_text = Path.read_bytes, Path.read_text
        def guard(read):
            def wrapped(path,*args,**kwargs):
                if any(token in str(path) for token in ("references.yaml","ablation/results.json","execution/summary.json")):
                    raise AssertionError(f"Controlled artifact opened by analyst adapter: {path}")
                return read(path,*args,**kwargs)
            return wrapped
        with patch.object(Path,"read_bytes",guard(original_bytes)), patch.object(Path,"read_text",guard(original_text)):
            with closing(new_database()) as db:
                load_analyst(db,self.analyst)
                assert_valid(db)
                self.assertEqual(len(retrieve(db,"A2")[0]),6)
                result, reason=evaluate(db,"A4",{"route":"timely"})
                self.assertIsNone(reason)
                self.assertEqual(set(result),{"r3","r4"})


if __name__ == "__main__":
    unittest.main()
