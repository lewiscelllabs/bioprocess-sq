"""#286 regressions; intentionally outside historically pinned test_miaybe* glob."""
import copy
import os
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from miaybe_portfolio import (mappings,fixture_payload,run,project,registered_cases,
                              canonical_fixture,report_for,dictionary,safe_result)
from run_miaybe_portfolio import controls
from miaybe_portfolio_corpus import replay


class PortfolioTests(unittest.TestCase):
    def test_frozen_selection(self):
        doc=mappings(); self.assertEqual(len(doc['routes']),25)
        self.assertEqual(len({r['evaluation'] for r in doc['routes'].values()}),25)
        self.assertEqual(set(doc['biological']),{'SQI-0001','SQI-0002','SQI-0003','SQI-0017'})
        self.assertEqual(len(doc['views']),3)

    def test_reporting_both_modes_and_abstention(self):
        for sqi in ('SQI-0002','SQI-0017','SQI-0011'):
            with self.subTest(sqi=sqi):
                p=fixture_payload(sqi)
                with patch('miaybe_portfolio.canonical_fixture',side_effect=AssertionError('CDM called')):
                    self.assertEqual(run(p,validate_only=True)['status'],'ready')
                r=run(p);self.assertEqual(r['status'],'answered');self.assertEqual(r['verification']['status'],'matched')
                self.assertGreater(len(r['canonical']),0)
                self.assertEqual(r['validation']['pathway_counts']['manual'],0)
        for sqi in ('SQI-0005','SQI-0010','SQI-0015','SQI-0119'):
            with self.subTest(sqi=sqi):
                with patch('miaybe_portfolio.canonical_fixture',side_effect=AssertionError('Unqualified CDM called')):
                    r=run(fixture_payload(sqi));self.assertEqual(r['status'],'abstained');self.assertIsNone(r['result']);self.assertTrue(r['validation']['gaps'])

    def test_forecast_targets_absent_before_cdm_and_worker(self):
        import csv,io
        for sqi in ('SQI-0008','SQI-0009','SQI-0013'):
            route=dict(mappings()['routes'][sqi],sqi=sqi);b=registered_cases()[sqi][0]
            payload=fixture_payload(sqi);rows=list(csv.DictReader(io.StringIO(payload['source']['csv'])))
            projection,withheld=project(rows,route,b);target=b['parameters']['target_column']
            self.assertEqual(len(withheld),10)
            self.assertTrue(all(target not in r['cells'] for r in projection if r['split']=='test'))
            changed=copy.deepcopy(rows)
            for r in changed:
                if r['split']=='test':r[target]='99999'
            projected2,withheld2=project(changed,route,b)
            self.assertEqual(projection,projected2);self.assertNotEqual(withheld,withheld2)
            from miaybe_portfolio import invoke as original
            def guard(method,bundle):
                self.assertTrue(all(target not in r for r in bundle.test));return original(method,bundle)
            with patch('miaybe_portfolio.invoke',side_effect=guard):r=run(payload)
            self.assertEqual(r['verification']['status'],'matched')
            test_ids={row['run'] for row in rows if row['split']=='test'}
            self.assertFalse(any(c['quantity_id']==target and c['unit_id'] in test_ids for c in r['canonical']))
            self.assertEqual(r['mapping']['withheld_test_targets'],10)

    def test_source_controls(self):
        self.assertEqual(len(controls()),27)

    def test_wrong_science_does_not_recover(self):
        from evaluation_templates import MethodResult
        with patch('miaybe_portfolio.invoke',return_value=MethodResult(predictions={},training_residual_rmse=0,value=900)):
            r=run(fixture_payload('SQI-0002'))
        self.assertEqual(r['status'],'rejected');self.assertIsNone(r['result']);self.assertEqual(r['verification']['status'],'failed')

    def test_operational_failure_propagates(self):
        with patch('miaybe_portfolio.canonical_fixture',side_effect=RuntimeError('CDM unavailable')):
            with self.assertRaises(RuntimeError):run(fixture_payload('SQI-0002'))

    @unittest.skipUnless(os.environ.get('TERROIR_P2_BUNDLE'),'operator-controlled verified #210 fixture required')
    def test_frozen_core_views(self):
        result=replay(Path(os.environ['TERROIR_P2_BUNDLE']))
        self.assertEqual(len(result['records']),12);self.assertEqual(len(result['controls']),8)
        self.assertTrue(all(r['status']=='answered' and r['verification']['metrics']['matched']==12 for r in result['records']))
        self.assertEqual({r['sqi'] for r in result['records']},set(mappings()['biological']))
        import json
        encoded=json.dumps(result)
        for restricted in ('analyst/tables/','oracle/core/','core-run-','core-sample-','core-assay-'):
            self.assertNotIn(restricted,encoded)


if __name__=='__main__':unittest.main()
