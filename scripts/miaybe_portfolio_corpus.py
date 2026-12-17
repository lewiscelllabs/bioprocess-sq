"""Operator-only frozen biological arm of #286. No controlled rows in evidence.

The accepted #210/#199/#211 verification and #284 reporting contract are reused.
Only the four eligible characterization routes and three applicable views enter
this adapter. The selected endpoints are unchanged by these particular view rules.
"""
from collections import Counter, defaultdict
from contextlib import closing
import json
from math import isfinite

from assemble_corpus import read_records
from run_v1_corpus import verify_bundle, frozen_records, qualification, projected, read, run_context, core
from check_terroir_corpus import check
from terroir_cdm import new_database
from terroir_corpus import GRID
from miaybe_portfolio import (ROOT,MAPPING,BASE,REV,HOUR_US,Store,Reporting,report_for,mappings,
                              need,gap,digest,file_hash,read_selected,safe_result)

TABLES=('studies','runs','samples','aliquots','assays','features','measurements','harvests')


def checked_bundle(bundle):
    manifest, inputs=verify_bundle(bundle)
    frozen=frozen_records(inputs['catalog']); decisions,inputs['qualification']=qualification(inputs,frozen)
    tasks=[t for t in read(bundle/'runner/tasks.json') if t['sqi'] in mappings()['biological']]
    need(len(tasks)==4 and {t['sqi'] for t in tasks}==set(mappings()['biological']),'Missing core task')
    prior=read(ROOT/'benchmarks/synthetic/execution/summary.json')['records']
    ledger=read(bundle/'runner/coverage.json')
    for t in tasks:
        d=decisions[t['sqi']];p=next(r for r in ledger['pairs'] if r['sqi']==t['sqi'])
        need(d['decision']=='eligible' and all(d[k]==t[k] for k in ('sqi','evaluation','context','view')) and
             p['evaluation']==t['evaluation'] and t['context'] in p['generated_contexts'],'Ineligible frozen context')
        for view in mappings()['views']:
            need(any(r['sqi']==t['sqi'] and r['context']==t['context'] and r['view']==view and r['qualification']=='eligible' and r['status']=='matched' for r in prior),'Unqualified view')
    tables={name:{} for name in (*TABLES,'arms','cohorts','matrices')};locators={}
    for entry in manifest['artifacts']:
        table=entry.get('table')
        if entry['role']!='analyst' or table not in tables:continue
        need(entry['path'].startswith(f'analyst/tables/{table}/'),'Nonanalyst source')
        for row in read_records(bundle,[entry]):
            key=row.pop('id');need(key not in tables[table],'Duplicate source record')
            tables[table][key]=row;locators[table,key]=dict(path=entry['path'],sha256=entry['sha256'],id=key)
    return manifest,inputs,frozen,tasks,tables,locators


def project_core(manifest,tables,locators,task,view):
    """Exact scalar source and provenance, no controlled task object returned."""
    route=mappings()['biological'][task['sqi']];feature=route['feature']
    baseline=projected(tables,task,manifest['views'][view],manifest['seed'])
    meas={};harvests={}
    for k,v in tables['measurements'].items():
        if v['feature']==feature:need(v['assay'] not in meas,'Duplicate assay quantity');meas[v['assay']]=k
    for k,v in tables['harvests'].items():
        sample=v['sample'];run=tables['samples'][sample]['run'];need(run not in harvests,'Ambiguous harvest');harvests[run]=(sample,k)
    result=[]
    for r in baseline:
        study,run,assay=r['study'],r['run'],r['assay'];aliquot=tables['assays'][assay]['aliquot'];sample=tables['aliquots'][aliquot]['sample'];mid=meas[assay];source=tables['measurements'][mid]
        need(tables['studies'][study]['experimental_unit']=='vessel' and tables['studies'][study]['time_origin']=='inoculation' and tables['samples'][sample]['run']==run,'Unqualified unit/clock/sample linkage')
        need(tables['features'][feature]['representation']=='native' and tables['features'][feature]['datatype']=='number' and source['value']==r['value'] and source['state']==r['state']=='observed' and r['limit'] is None,'Unqualified view observation; transform requires separate reviewed mapping')
        need(tables['assays'][assay]['available_at']==r['available_at'],'View alters endpoint availability; requires qualified versioned transform')
        hsample,hkey=harvests[run]; need(hsample in tables['samples'],'Missing actual harvest link')
        ids=dict(studies=study,runs=run,samples=sample,aliquots=aliquot,assays=assay,features=feature,measurements=mid,harvests=hkey)
        result.append(dict(study=study,run=run,unit=tables['runs'][run]['unit'],sample=sample,aliquot=aliquot,assay=assay,observation=mid,feature=feature,method=r['method'],modality=r['modality'],native=r['unit'],value=r['value'],sampled=r['sampled_at'],released=r['available_at'],harvest=sample==hsample,sources={k:locators[k,v] for k,v in ids.items()}))
    need(set(r['run'] for r in result)==set(task['runs']) and len(set(r['unit'] for r in result))==12,'Wrong population')
    return result


def canonical_core(source,sqi,view,context,freeze_hash,*,control=None):
    """Reporting then CDM representation and registered endpoint extraction.

    Study/run/sample/assay and measurement are actual source IDs. P0 lacks a
    first-class aliquot/harvest relation: preserve source records; selected
    harvest endpoint evidence points to actual harvest locator, never day guess.
    """
    route=mappings()['biological'][sqi]; report=report_for(sqi)
    report['mapping']=dict(id=f'{sqi}/{context}/{view}',version='0.1.0',mapping_sha256=file_hash(MAPPING),source_sha256=freeze_hash,projection_sha256=digest(source),dictionary_id='verified-frozen-source')
    if not source: gap(report,'missing-observations','No eligible observations',classification='missing-measurement');return report,[],{}
    study=source[0]['study']; cid=f'{sqi}/{context}/{view}'; meta=dict(artifact=str(MAPPING.relative_to(ROOT)),revision=file_hash(MAPPING),record=sqi)
    reporting=Reporting(report,study,meta,True);reporting.applicability({'unit-id','measurement-unit','sample-time','time-origin'})
    st=Store();st.artifact('mapping',str(MAPPING.relative_to(ROOT)),'0.1.0',file_hash(MAPPING),'contract');st.record('meta','mapping',cid)
    st.scoped('analysis_contract',study,cid,contract_id=cid,revision=REV,sqi_ref=sqi,estimand_ref=context,window_ref='observed grid 0–120 h',endpoint_rule_ref='actual harvest sample' if sqi in ('SQI-0002','SQI-0003') else 'complete six-point grid',source_id='meta')
    seen=set();unit_run={};run_unit={};expected={}
    try:
        for row in source:
            u=row['unit'];obs=row['observation'];sample=row['sample'];assay=row['assay'];run=row['run']
            need(row['study']==study and row['feature']==route['feature'] and row['native']==route['unit'] and row['method']==route['method'] and row['modality']==route['modality'],'Ambiguous source unit/basis/method')
            need(type(row['value']) in (int,float) and isfinite(row['value']) and row['value']>=0 and (row['native']!='fraction' or row['value']<=1),'Invalid native numeric value')
            need(row['sampled'] in GRID and row['released']>=row['sampled'] and row['harvest']==(row['sampled']==120),'Invalid source clock or actual harvest linkage')
            need((u,row['sampled']) not in seen and unit_run.setdefault(u,run)==run and run_unit.setdefault(run,u)==u,'Duplicate or ambiguous unit/time')
            seen.add((u,row['sampled']))
            refs={}
            for name,s in row['sources'].items():
                need(s['path'].startswith(f'analyst/tables/{name}/') and len(s['sha256'])==64,'Unqualified source provenance')
                st.artifact(s['path'],s['path'],freeze_hash,s['sha256'],'analyst-data' if name=='measurements' else 'analyst-metadata')
                refs[name]=st.record(f"{name}/{s['id']}",s['path'],s['id'])
            need(all(row[k]==row['sources'][n]['id'] for k,n in [('study','studies'),('run','runs'),('sample','samples'),('assay','assays'),('aliquot','aliquots'),('feature','features'),('observation','measurements')]),'Source identity mismatch')
            def ref(n):s=row['sources'][n];return dict(artifact=s['path'],revision=s['sha256'],record=s['id'])
            reporting.emit('unit-id',u,dict(namespace=study,id=u),ref('runs'),mode='automatic')
            reporting.emit('measurement-unit',obs,dict(system='local',code=row['native'],quantity_kind=route['feature'],basis=route['basis']),ref('features'))
            reporting.emit('sample-time',obs,dict(elapsed=row['sampled'],unit='h',clock_id=u),ref('samples'),mode='automatic')
            reporting.emit('time-origin',u,dict(clock_id=u,event='inoculation',scope='experimental-unit',unit_ref=u),ref('studies'))
            st.scoped('study',study,study,source_id=refs['studies'])
            st.scoped('experimental_unit',study,u,unit_id=u,unit_kind='vessel',definition='Source-declared experimental vessel',source_id=refs['runs'])
            st.scoped('clock',study,u,clock_id=u,clock_kind='elapsed',scope_unit_id=u,origin_ref='inoculation',source_id=refs['studies'])
            collection=st.time(study,sample+'/collection',u,row['sampled'],'h',refs['samples']);release=st.time(study,assay+'/release',u,row['released'],'h',refs['assays'])
            st.scoped('sample',study,sample,sample_id=sample,unit_id=u,collection_time_id=collection,source_id=refs['samples'])
            st.add('method',row['method'],method_id=row['method'],revision=REV,procedure_ref='Source-local label; not physical procedure certification',source_id='meta')
            st.scoped('assay',study,assay,assay_id=assay,sample_id=sample,method_id=row['method'],method_revision=REV,source_id=refs['assays'])
            st.quantity(route['feature'],['numeric',route['feature'],route['basis'],route['unit']],refs['features'])
            st.scoped('observation',study,obs,observation_id=obs,target_kind='assay',assay_id=assay,quantity_id=route['feature'],quantity_revision=REV,source_id=refs['measurements'])
            raw=json.dumps(row['value'],allow_nan=False)
            st.scoped('observation_version',study,obs,observation_id=obs,version_id=REV,value_state='provided',original_value=raw,source_lexeme=raw,original_numeric=row['value'],original_unit=row['native'],canonical_numeric=row['value'],canonical_unit=row['native'],release_state='provided',release_reported=True,release_time_id=release,release_source_id=refs['assays'],record_id=refs['measurements'])
            harvest=sqi in ('SQI-0002','SQI-0003'); usage='endpoint' if not harvest or row['harvest'] else 'other'
            st.scoped('analysis_observation',study,obs,contract_id=cid,observation_id=obs,version_id=REV,usage=usage,evidence_id=refs['harvests'] if harvest and row['harvest'] else 'meta')
            expected[obs]=(row,usage,refs)
    except ValueError as exc:
        report['status']='rejected';gap(report,'invalid-source',str(exc),classification='semantic-or-structural');return report,[],{}
    with closing(new_database()) as db:
        st.load(db);canonical=read_selected(db,cid)
        evidence={r[0]:r[1] for r in db.execute('SELECT observation_id,evidence_id FROM terroir.analysis_observation WHERE contract_id=?',[cid]).fetchall()}
        run_ids={r[0]:r[1] for r in db.execute('SELECT u.unit_id,s.locator FROM terroir.experimental_unit u JOIN terroir.source_record s ON u.source_id=s.record_id').fetchall()}
        actual_records=set(db.execute('SELECT a.source_namespace,a.sha256,r.locator FROM terroir.source_record r JOIN terroir.source_artifact a USING(artifact_id)').fetchall())
        need(len(canonical)==len(expected),'Lost selected version')
        rows=[];tables=dict(harvest_samples={},assays={},aliquots={})
        for r in canonical:
            row,usage,refs=expected.pop(r['observation_id'])
            need((r['unit_id'],r['sample_id'],r['assay_id'],r['quantity_id'],r['basis'],r['canonical_unit'],r['canonical_numeric'],r['original_numeric'],r['source_lexeme'],r['time_us'],r['released_us'],r['clock_origin'],r['version_id'],r['locator'],r['source_sha256'],r['usage'],run_ids[r['unit_id']])==
                 (row['unit'],row['sample'],row['assay'],row['feature'],route['basis'],row['native'],row['value'],row['value'],json.dumps(row['value']),row['sampled']*HOUR_US,row['released']*HOUR_US,'inoculation',REV,row['observation'],row['sources']['measurements']['sha256'],usage,row['run']),'Canonical source preservation mismatch')
            need({(s['path'],s['sha256'],s['id']) for s in row['sources'].values()}<=actual_records,'Supporting provenance lost')
            if usage!='endpoint':continue
            if sqi in ('SQI-0002','SQI-0003'):
                need(evidence[r['observation_id']]==refs['harvests'],'Harvest declaration not selected')
                tables['harvest_samples'][run_ids[r['unit_id']]]=r['sample_id']
                # Compatibility shape for existing core(): exact canonical assay→sample.
                # Transient lookup keyed by canonical sample, not a new aliquot entity.
                tables['assays'][r['assay_id']]={'aliquot':r['sample_id']};tables['aliquots'][r['sample_id']]={'sample':r['sample_id']}
            rows.append(dict(run=run_ids[r['unit_id']],study=r['study_id'],assay=r['assay_id'],feature=r['quantity_id'],modality=route['modality'],method=r['method_id'],unit=r['canonical_unit'],state='observed',value=r['canonical_numeric'],limit=None,sampled_at=r['time_us']/HOUR_US,available_at=r['released_us']/HOUR_US))
        report['canonical']=canonical
        report['mapping']['provenance_records_verified']=len(actual_records)
    return report,rows,tables


def replay(bundle):
    manifest,inputs,frozen,tasks,tables,locators=checked_bundle(bundle)
    records=[];controls=[]
    for task in tasks:
        sqi=task['sqi'];evaluation=frozen['evaluations'][task['evaluation']]
        for view in mappings()['views']:
            source=project_core(manifest,tables,locators,task,view)
            report,rows,compat=canonical_core(source,sqi,view,task['context'],inputs['freeze_sha256'])
            if not report['validation']['gaps']:
                # Reference and identity map are opened only by the trusted operator scorer.
                actual={**task,'view':view}
                status,metrics,_=run_context(bundle,actual,rows,compat,evaluation)
                report['verification']=dict(status=status,reference='accepted #211 core comparator',evaluation=task['evaluation'],metrics={k:metrics[k] for k in ('compared','matched','max_absolute_error','tolerance','unit','last_required_result_hour')})
                report['status']='answered' if status=='matched' and metrics['matched']==metrics['compared']==12 else 'abstained' if status=='abstained' else 'rejected'
                if report['status']!='answered':gap(report,'biological-reference',status,classification='scientific-verification')
            records.append(dict(sqi=sqi,evaluation=task['evaluation'],context=task['context'],view=view,qualification='advisory-eligible',**safe_result(report)))
            if view=='reference-complete':
                # All required final points withdrawn; no synthetic replacement.
                reduced=[r for r in source if r['sampled']!=120]
                neg,rr,tt=canonical_core(reduced,sqi,view,task['context'],inputs['freeze_sha256'])
                estimates,_=core({'sqi':sqi,'context':task['context']},rr,tt) if rr else ({},{})
                # Harvest case with nonharvest rows has no selected endpoint, so core sees none.
                need(not estimates,'Missing endpoint returned scientific answer')
                controls.append(dict(sqi=sqi,control='all-required-final-observations-missing',outcome='abstained',answered_units=0))
                invalid=[dict(r) for r in source];invalid[0]['native']='unqualified-unit'
                bad,_,_=canonical_core(invalid,sqi,view,task['context'],inputs['freeze_sha256'])
                need(bad['status']=='rejected','Unqualified unit accepted')
                controls.append(dict(sqi=sqi,control='incompatible-native-unit',outcome='rejected'))
    return dict(freeze_sha256=inputs['freeze_sha256'],qualification=inputs['qualification'],portable_verified=inputs['portable_verified'],controlled_inventory_verified=inputs['controlled_inventory_verified'],records=records,controls=controls)
