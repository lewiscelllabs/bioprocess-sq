#!/usr/bin/env python3
"""Run the 25-distinct-SQI #286 portfolio and optional strictly verified core bundle."""
import argparse
from copy import deepcopy
import csv
from collections import Counter
import io
import json
from pathlib import Path

from miaybe_portfolio import (ROOT,BASE,MAPPING,mappings,run,fixture_payload,safe_result,dictionary,
                              file_hash,need,project,registered_cases,report_for,canonical_fixture,EligibilityError)
from miaybe_portfolio_corpus import replay

EVIDENCE=ROOT/'review/terroir/miaybe-portfolio-evidence.json'


def controls():
    """Deliberate, isolated source/reporting perturbations; never change the fixture."""
    results=[]
    for sqi in ('SQI-0002','SQI-0008','SQI-0017','SQI-0011'):
        base=fixture_payload(sqi);route=mappings()['routes'][sqi]
        for name,expected in [('recoverable-dictionary','ready'),('missing-dictionary','abstained'),('explicit-known-declarations','ready'),('contradictory-quantity-mapping','rejected'),('missing-measurement','abstained'),('ambiguous-duplicate','rejected')]:
            p=deepcopy(base)
            if name=='missing-dictionary':p['source']['metadata']={}
            elif name=='explicit-known-declarations':p['source']['metadata']={k:v for k,v in dictionary(route).items() if k!='dictionary_id'}
            elif name=='contradictory-quantity-mapping':p['source']['metadata']['quantity_mapping']='unqualified basis'
            elif name in ('missing-measurement','ambiguous-duplicate'):
                inp=csv.DictReader(io.StringIO(p['source']['csv']));rows=list(inp)
                if name=='missing-measurement':rows[0][next(iter(route['fields']))]=''
                else:rows.append(dict(rows[0]))
                f=io.StringIO();writer=csv.DictWriter(f,fieldnames=inp.fieldnames);writer.writeheader();writer.writerows(rows);p['source']['csv']=f.getvalue()
            result=run(p,validate_only=True)
            need(result['status']==expected and result['canonical'] is None and result['result'] is None,f'{sqi}/{name} unexpected status')
            counts=result['validation']['pathway_counts']
            if name=='explicit-known-declarations':need(counts['manual']>0,'Manual documented fallback not exercised')
            if name=='recoverable-dictionary':need(counts['manual']==0,'Qualified dictionary incurred manual fallback')
            results.append(dict(sqi=sqi,control=name,outcome=result['status'],pathway_counts=dict(counts),gap_codes=sorted({g['code'] for g in result['validation']['gaps']})))
    for sqi in ('SQI-0008','SQI-0009','SQI-0013'):
        route=dict(mappings()['routes'][sqi],sqi=sqi);binding=registered_cases()[sqi][0]
        source=fixture_payload(sqi)['source'];rows=list(csv.DictReader(io.StringIO(source['csv'])))
        projected,_=project(rows,route,binding)
        try:
            canonical_fixture(projected,route,report_for(sqi),binding,omit_release=binding['parameters']['predictor_columns'][0])
        except EligibilityError:
            results.append(dict(sqi=sqi,control='unknown-predictor-release-before-cutoff',outcome='abstained',gap_codes=['prospective-eligibility']))
        else: raise RuntimeError('Unknown release admitted by as-of query')
    return results


def portfolio(bundle=None):
    doc=mappings();records=[]
    for sqi,r in doc['routes'].items():
        report=run(fixture_payload(sqi))
        records.append(dict(sqi=sqi,evaluation=r['evaluation'],question=r['question'],objective=r['objective'],fixture=r['fixture'],fixture_sha256=r['source_sha256'],
                            evidence_level='synthetic analytical fixture; not experimental validation',**safe_result(report)))
    biology=replay(bundle) if bundle else dict(status='untested-no-verified-bundle',records=[dict(sqi=sqi,view=view,status='untested',reason='Strictly verified #210 bundle required') for sqi in doc['biological'] for view in doc['views']],controls=[])
    analytical={r['sqi'] for r in records if r['status']=='answered' and r['verification']['status']=='matched'}
    biological={r['sqi'] for r in biology['records'] if r['status']=='answered' and r['verification']['status']=='matched'}
    import platform
    from importlib.metadata import version
    environment=dict(python=platform.python_version(),packages={k:version(k) for k in ('numpy','duckdb','PyYAML','jsonschema','referencing')})
    return dict(version='0.1.0',environment=environment,accepted_base=BASE,mapping_sha256=file_hash(MAPPING),pins=doc['pins'],
                implementation_sha256={f'scripts/{name}.py':file_hash(ROOT/f'scripts/{name}.py') for name in ('miaybe_portfolio','miaybe_portfolio_corpus','run_miaybe_portfolio')},
                selection=doc['selection'],summary=dict(selected_distinct_sqis=len(records),analytical_status=dict(Counter(r['status'] for r in records)),biological_pair_status=dict(Counter(r['status'] for r in biology['records'])),biological_distinct_matched=len(biological),distinct_matched=len(analytical|biological),remaining_sqis=sorted(set(doc['routes'])-(analytical|biological))),
                records=records,controls=controls(),biological=biology)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--bundle',type=Path,help='Strictly verified #210 operator-controlled bundle');p.add_argument('--output',type=Path);p.add_argument('--check',action='store_true',help='Compare exact safe evidence (requires matching verified bundle and runtime)');p.add_argument('--input',type=Path,help='Run a single public #284-style input');p.add_argument('--validate-only',action='store_true');a=p.parse_args()
    if a.input:
        print(json.dumps(run(json.loads(a.input.read_text()),validate_only=a.validate_only),indent=2,allow_nan=False));return
    if a.validate_only:p.error('--validate-only needs --input')
    report=portfolio(a.bundle);data=json.dumps(report,sort_keys=True,indent=2,allow_nan=False)+'\n'
    if a.output:a.output.write_text(data)
    if a.check and EVIDENCE.read_text()!=data:raise SystemExit('Evidence differs from checked-in run')
    print(json.dumps(report['summary'],indent=2))


if __name__=='__main__':main()
