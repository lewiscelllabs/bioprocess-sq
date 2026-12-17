"""#286 fixture-local MIAYBE-first portfolio; never extend the frozen catalog.

The operator isolates reference/held-out data before the CDM boundary. Only
registered, versioned mappings are supported; this is not a general importer.
"""
from collections import Counter, defaultdict
from contextlib import closing
import csv
from functools import lru_cache
from hashlib import sha256
import io
import json
import math
from statistics import mean, median

import yaml
from jsonschema import ValidationError

from run_miaybe_demo import (ROOT, VERSION_INPUT, digest, file_hash, gap, need,
                            InputError, reporting_contract, run as baseline_run)
from check_miaybe_interface import assess_claim
from terroir_cdm import VERSION, new_database, insert_rows, assert_valid, exact_time_us
from terroir_analytical import query
from execution_plan import plan
from run_evaluations import invoke, score
from evaluation_contract import AnalystBundle
from run_characterization_benchmarks import compute

MAPPING = ROOT / 'review/terroir/miaybe-portfolio-bindings.json'
BASE = 'bcec942049663a51118d2d654ad092999f1d90a4'
HOUR_US = 3600 * 10**6
REV = '1'


class EligibilityError(ValueError):
    """Qualified source cannot provide an eligible scientific analysis."""


@lru_cache(maxsize=1)
def mappings():
    doc = json.loads(MAPPING.read_text())
    need(doc['version'] == VERSION_INPUT and doc['accepted_base'] == BASE, 'Mapping version mismatch')
    for path, expected in doc['pins'].items():
        need(file_hash(ROOT / path) == expected, f'Accepted pin changed: {path}')
    need(len(doc['routes']) == 25 and len({r['evaluation'] for r in doc['routes'].values()}) == 25,
         'Expected 25 distinct SQI/EVAL bindings')
    return doc


@lru_cache(maxsize=1)
def contracts():
    return reporting_contract()


def report_for(sqi, *, validate_only=False):
    spec, contract, _ = contracts()
    return dict(contract_version=VERSION_INPUT, sqi=sqi, stage='validation' if validate_only else 'execution',
                status='abstained', validation=dict(claims=[], preview_claims=[], applicability=[], gaps=[],
                    pathway_counts=Counter(dict.fromkeys(contract['pathways'], 0))),
                mapping=None, canonical=None, result=None, verification={'status':'not-run'},
                versions=dict(accepted_base=BASE, miaybe=spec['version'], terroir=VERSION,
                              specification_sha256=mappings()['pins']['review/miaybe-proposal/provisional-specification.json'],
                              mapping_sha256=file_hash(MAPPING),
                              reporting_interface_sha256=mappings()['pins']['review/miaybe-proposal/reporting-interface.json'],
                              terroir_contract_sha256=mappings()['pins']['review/terroir/core-contract.json']))


class Reporting:
    """Bind actual checked source facts to resolved #271 role occurrences.

    Metadata declarations are local to these deterministic fixtures. No asserted
    caller check or generic header match establishes qualification.
    """
    def __init__(self, report, study, declarations, linked):
        self.report, self.study, self.declarations, self.linked = report, study, declarations, linked
        self.spec, self.contract, self.definitions = contracts()
        self.roles = {e['role']: e for e in self.spec['elements']}
        self.rules = {r['proposal_id']: r for r in self.contract['elements']}
        self.seen = set()

    def emit(self, role, target, value, ref, *, mode='existing', reason=None):
        if (role, target) in self.seen:
            return
        self.seen.add((role, target))
        e = self.roles[role]; flag = e['required_when'].get('flag')
        claim = dict(id=f"{e['id']}/{target}", proposal_id=e['id'],
                     target=dict(study=self.study, entity=e['entity'], record=target, record_version=REV),
                     context={flag: True} if flag else {}, status='unknown' if value is None else 'provided',
                     expected='unresolved-value' if value is None else 'candidate-satisfied')
        if value is None:
            claim['reason'] = reason or 'No qualified source declaration'
        else:
            if not self.linked and mode == 'existing':
                mode = 'manual'
            claim.update(value=value, pathway=mode, source=ref)
            keys = set(self.contract['common_checks']) | set(self.rules[e['id']]['role_checks']) | set(self.contract['pathways'][mode]['checks'])
            evidence = f"{ref['artifact']}#{ref['record']}"
            claim['checks'] = {k:dict(state='supported', evidence_ref=evidence) for k in sorted(keys)}
            if mode in ('automatic','derived'):
                claim['transform'] = dict(id=self.report['mapping']['id'], revision=VERSION_INPUT,
                                          inputs=[ref,self.declarations])
            if mode == 'manual':
                claim['alternatives'] = {
                    'existing':dict(state='unavailable',reason='No dictionary selected',evidence_ref='input/metadata'),
                    'automatic':dict(state='unqualified',reason='Headers alone do not establish semantics',evidence_ref='input/csv'),
                    'derived':dict(state='unqualified',reason='Measurements cannot establish this source declaration',evidence_ref='input/csv'),
                    'external':dict(state='not-applicable',reason='No external resolver for this fixture',evidence_ref=str(MAPPING.relative_to(ROOT)))}
        disposition = assess_claim(claim, self.contract, self.definitions)
        self.report['validation']['claims'].append(dict(claim=claim, disposition=disposition,
                                                       evidence='unresolved-source' if value is None else 'source-binding-checked'))
        if disposition == 'candidate-satisfied':
            self.report['validation']['pathway_counts'][mode] += 1
        else:
            gap(self.report, role, reason or disposition, target=target)

    def applicability(self, applicable, *, unresolved=()):
        for role, e in self.roles.items():
            self.report['validation']['applicability'].append(dict(proposal_id=e['id'], flag=e['required_when'].get('flag'),
                disposition='unresolved' if role in unresolved else 'applicable' if role in applicable else 'not-applicable',
                scope='registered fixture-local estimand; not universal necessity'))


class Store:
    """Shared typed relations at real source grain; no new CDM or source fallback."""
    ORDER = ('source_artifact','source_record','study','experimental_unit','clock','time_point',
             'sample','method','assay','quantity','unit_conversion','observation','observation_version',
             'analysis_contract','partition_member','analysis_observation')
    def __init__(self):
        self.data = defaultdict(dict)
    def add(self, table, key, **row):
        need(self.data[table].setdefault(key,row) == row, f'Conflicting {table} identity')
        return key
    def scoped(self, table, study, key, **row):
        self.add(table,(study,key),study_id=study,**row)
        return key
    def artifact(self, key, namespace, revision, checksum, access):
        return self.add('source_artifact',key,artifact_id=key,source_namespace=namespace,
                        revision=revision,sha256=checksum,access_class=access)
    def record(self, key, artifact, locator):
        return self.add('source_record',key,record_id=key,artifact_id=artifact,locator=locator)
    def time(self, study, key, clock, value, scale, source):
        normalized = exact_time_us(str(value),scale,'elapsed')
        need(normalized is not None,'Invalid source clock')
        return self.scoped('time_point',study,key,time_id=key,clock_id=clock,time_state='provided',
                           original_value=str(value),original_scale=scale,normalized_us=normalized,source_id=source)
    def quantity(self, key, spec, source):
        kind, prop, basis, unit = spec
        return self.add('quantity',key,quantity_id=key,revision=REV,property=prop,basis=basis,
                        value_kind=kind,canonical_unit=unit,definition_id=source)
    def load(self, db):
        db.execute('BEGIN TRANSACTION')
        try:
            for table in self.ORDER:
                batches = defaultdict(list)
                for row in self.data[table].values():
                    batches[tuple(sorted(row))].append(row)
                for rows in batches.values(): insert_rows(db,table,rows)
            assert_valid(db)
            db.execute('COMMIT')
        except Exception:
            db.execute('ROLLBACK'); raise


def read_selected(db, contract_id):
    """Return exact versions + provenance and clock data; as-of and split gates separately."""
    assert_valid(db)
    return query(db, '''SELECT x.contract_id,x.usage,v.*,r.locator,a.sha256 AS source_sha256,
                        t.original_value AS time_original,t.normalized_us AS time_us,
                        c.origin_ref AS clock_origin,rel.normalized_us AS released_us
        FROM terroir.analysis_observation x JOIN terroir.v_observed_quantity v USING(study_id,observation_id,version_id)
        JOIN terroir.source_record r ON v.record_id=r.record_id JOIN terroir.source_artifact a USING(artifact_id)
        LEFT JOIN terroir.time_point t ON v.study_id=t.study_id AND t.time_id=COALESCE(v.collection_time_id,v.acquisition_time_id)
        LEFT JOIN terroir.clock c ON t.study_id=c.study_id AND t.clock_id=c.clock_id
        LEFT JOIN terroir.time_point rel ON v.study_id=rel.study_id AND rel.time_id=v.release_time_id
        WHERE x.contract_id=? ORDER BY v.observation_id''',(contract_id,))


def dictionary(route):
    # Declarations refer to reviewed source meanings, not duplicate MIS definitions.
    return dict(dictionary_id='fixture-dictionary', grain=route['unit_key'] or 'declared-single-run',
                origin=route['clock_origin'], quantity_mapping=json.dumps(route['fields'],sort_keys=True),
                timing_mapping=json.dumps([route['grid_days'],route['fixed_day'],route['clocks']],sort_keys=True),
                group_mapping=json.dumps(route['group_fields']))


def parse_source(source, route, report):
    need(isinstance(source,dict) and set(source)=={'mapping_id','csv','metadata'} and isinstance(source['csv'],str), 'Expected source mapping, CSV and metadata')
    expected = dictionary(route); metadata = source['metadata']
    need(isinstance(metadata,dict) and set(metadata)<=set(expected),'Unexpected source metadata')
    linked = metadata.get('dictionary_id') is not None
    need(not linked or metadata['dictionary_id']==expected['dictionary_id'],'Unknown dictionary')
    for k,v in expected.items():
        if k=='dictionary_id' or v is None: continue
        supplied=metadata.get(k)
        if supplied is not None: need(supplied==v,f'Unqualified source declaration: {k}')
        if not linked and supplied is None: gap(report,k,'Missing source declaration; select qualified dictionary or record known declaration')
    reader=csv.DictReader(io.StringIO(source['csv']),strict=True)
    need(reader.fieldnames==route['headers'],'Ambiguous source columns')
    rows=list(reader)
    need(all(None not in r and all(v is not None for v in r.values()) for r in rows),'Malformed source row')
    if len(rows)!=route['row_count']:
        gap(report,'source-cardinality','Incomplete or extra registered source records',classification='scientific-eligibility')
    key=route['unit_key']; grid=route['grid_days']; ids=set(); profiles=defaultdict(list)
    for i,r in enumerate(rows,2):
        unit = r[key] if key else route['fixed_unit']
        if not unit:
            gap(report,'unit-id','Missing independent unit identity',target=f'row:{i}');continue
        day=None
        if grid:
            try: day=int(r['day']); need(str(day)==r['day'],'Invalid observed day')
            except ValueError as exc: raise InputError('Invalid observed day') from exc
            profiles[unit].append(day)
        pair=(unit,day)
        need(pair not in ids,'Ambiguous repeated unit/time record');ids.add(pair)
        for f,(kind,_,basis,native) in route['fields'].items():
            if not r[f].strip():
                gap(report,'missing-observation','Missing observation; manual metadata cannot recover it',classification='missing-measurement',target=f'row:{i}/{f}');continue
            if kind=='numeric':
                try: v=float(r[f]);need(math.isfinite(v) and v>=0,'Invalid numeric observation')
                except ValueError as exc: raise InputError('Invalid numeric observation') from exc
                if native=='percent': need(v<=100,'Invalid percentage basis')
        if route['clocks']: need(r['split'] in ('train','test'),'Invalid partition')
    if grid and any(sorted(days)!=list(range(grid[0],grid[1]+1)) for days in profiles.values()):
        gap(report,'incomplete-grid','Observed grid incomplete or outside registered window',classification='scientific-eligibility')
    if grid and key and route['sqi'] in ('SQI-0002','SQI-0003'):
        need(set(profiles)=={'R01'},'Unqualified profile identity')
        need(all(r['harvest'] in ('True','False') for r in rows),'Ambiguous harvest marker')
        if [int(r['day']) for r in rows if r['harvest']=='True']!=[5]:
            gap(report,'harvest-selection','No unique registered day-5 harvest',classification='scientific-eligibility')
    return rows,linked


@lru_cache(maxsize=1)
def registered_cases():
    _,cases=plan()
    # Existing lock/partition checks are evaluated before selection. No reference
    # or prepared method bundle goes into the canonical loader.
    return {b['instance']:(b,t,ref,e,withheld) for b,t,ref,_,_,e,_,_,withheld in cases if b['id'].endswith('-primary')}


def project(rows, route, binding=None):
    """Operator-side projection, removes held-out endpoint before any CDM/claim.

    Native CSV lexemes retained. Test target does not appear even as a value in
    a provenance record; only its omission is counted by the operator.
    """
    result=[]; withheld={}; target=binding['parameters']['target_column'] if route['clocks'] else None
    for i,r in enumerate(rows,2):
        unit=r[route['unit_key']] if route['unit_key'] else route['fixed_unit']
        split=r.get('split') if target else None
        cells={f:r[f] for f in route['fields'] if not (split=='test' and f==target)}
        if split=='test': withheld[unit]=float(r[target])
        result.append(dict(row=i,unit=unit,day=r.get('day') if route['grid_days'] else None,split=split,cells=cells))
    return result,withheld


def validate_projection(projected, route, report, linked):
    ref=dict(artifact=str(MAPPING.relative_to(ROOT)),revision=file_hash(MAPPING),record=route['sqi'])
    if not linked:
        ref=dict(artifact='input/metadata',revision=report['mapping']['metadata_sha256'],record='explicit-source-declarations')
    assessment=Reporting(report,route['sqi'],ref,linked)
    roles={'unit-id','measurement-unit'}
    if route['clock_origin'] is not None:roles|={'time-origin','sample-time'}
    if route['group_fields'] or route['method']=='divergence':roles.add('comparison-group')
    if route['clocks']:roles.add('release-time')
    roles.update(route['unresolved_roles'])
    assessment.applicability(roles)
    for row in projected:
        u=row['unit']; record=f"row:{row['row']}"; rowref=dict(artifact='input/csv',revision=report['mapping']['source_sha256'],record=record)
        assessment.emit('unit-id',u,dict(namespace=route['sqi'],id=u),rowref,mode='automatic' if route['unit_key'] else 'existing')
        if route['clock_origin'] is not None:
            assessment.emit('time-origin','day',dict(clock_id='day',scope='study',event=route['clock_origin']),ref)
        if route['group_fields']:
            vals=[dict(comparison_id=f,group=row['cells'][f],basis='assigned' if route['sqi']=='SQI-0004' else 'observed') for f in route['group_fields']]
            assessment.emit('comparison-group',u,vals,rowref,mode='automatic')
        elif route['method']=='divergence':
            assessment.emit('comparison-group',u,[dict(comparison_id='matched-reference-profile',group='atypical' if u=='F01' else 'reference',basis='observed')],rowref,mode='automatic')
        for f,raw in row['cells'].items():
            kind,prop,basis,native=route['fields'][f]; loc=f'{record}/{f}'
            if kind=='numeric':
                assessment.emit('measurement-unit',loc,dict(system='local',code=native,quantity_kind=prop,basis=basis) if native else None,ref,
                                reason='Native unit not explicitly qualified in accepted fixture metadata' if native is None else None)
                time=route['clocks'][f][0] if route['clocks'] else int(row['day']) if row['day'] is not None else route['fixed_day']
                if time is not None:
                    # Actual source-local observation index, not a physical sample/assay assertion.
                    assessment.emit('sample-time',loc,dict(elapsed=time,unit='d',clock_id='day'),rowref,mode='automatic')
                if route['clocks'] and f!=list(route['clocks'])[-1]:
                    assessment.emit('release-time',loc,dict(elapsed=route['clocks'][f][1],unit='d',clock_id='day'),ref)
    # Do not invent a material-use/culture-phase or method record to attach a claim.
    for role in route['unresolved_roles']:
        gap(report,role,route['blocker'] or 'Required role unresolved',classification='missing-information')
    if route['blocker'] and not route['unresolved_roles']:
        gap(report,'eligibility',route['blocker'],classification='scientific-eligibility')


def canonical_fixture(projected, route, report, binding=None, *, omit_release=None):
    """Store local unit-target observations; actual sample/assay IDs absent.

    A shared relative clock is qualified by fixture design for local comparisons;
    no absolute physical origin, procedure, dispense, or actual exposure invented.
    """
    st=Store(); sid=route['sqi']; cid=binding['id'] if binding else route['evaluation']+'/fixture-local'
    st.artifact('mapping',str(MAPPING.relative_to(ROOT)),VERSION_INPUT,file_hash(MAPPING),'contract')
    st.record('meta','mapping',sid)
    # Source artifact is the redacted projection for forecasts; original fixture
    # checksum remains operator evidence, never a pointer to held-out input.
    projection_hash=digest(projected)
    st.artifact('data',sid+'/analyst-projection',VERSION_INPUT,projection_hash,'analyst-data')
    st.scoped('study',sid,sid,source_id='meta')
    if route['clock_origin'] is not None:
        st.scoped('clock',sid,'day',clock_id='day',clock_kind='elapsed',origin_ref=route['clock_origin'],source_id='meta')
    contract=dict(contract_id=cid,revision=REV,sqi_ref=sid,estimand_ref=route['question'],source_id='meta')
    if route['clocks']:
        cutoff=max(v[0] for k,v in route['clocks'].items() if k!=binding['parameters']['target_column'])
        contract.update(cutoff_time_id=st.time(sid,'cutoff','day',cutoff,'d','meta'),split_policy_ref='registered unit holdout')
    st.scoped('analysis_contract',sid,cid,**contract)
    for f,q in route['fields'].items(): st.quantity(f,q,'meta')
    expected={}
    for row in projected:
        u=row['unit']; rid=f"row:{row['row']:06d}"; ref=st.record(rid,'data',rid)
        st.scoped('experimental_unit',sid,u,unit_id=u,unit_kind='lot' if route['unit_key']=='lot' else 'vessel',definition='Declared fixture unit; not independently certified physical experiment',source_id='meta')
        if row['split']:
            st.scoped('partition_member',sid,u,contract_id=cid,member_id=u,member_kind='unit',unit_id=u,partition_name=row['split'],evidence_id=ref)
        for f,raw in row['cells'].items():
            kind,_,basis,native=route['fields'][f]; oid=f'{rid}/{f}'; source=st.record(oid,'data',oid)
            time=route['clocks'][f][0] if route['clocks'] else int(row['day']) if row['day'] is not None else route['fixed_day']
            acq=st.time(sid,oid+'/time','day',time,'d',source) if time is not None else None
            release=st.time(sid,oid+'/release','day',route['clocks'][f][1],'d','meta') if route['clocks'] and f!=omit_release else None
            st.scoped('observation',sid,oid,observation_id=oid,target_kind='unit',unit_id=u,quantity_id=f,quantity_revision=REV,source_id=ref)
            version=dict(observation_id=oid,version_id=REV,value_state='provided',original_value=raw,source_lexeme=raw,record_id=source,acquisition_time_id=acq)
            if kind=='numeric': version.update(original_numeric=float(raw),original_unit=native,canonical_numeric=float(raw) if native else None,canonical_unit=native)
            if release: version.update(release_state='provided',release_reported=True,release_time_id=release,release_source_id='meta')
            st.scoped('observation_version',sid,oid,**version)
            usage='predictor' if route['clocks'] and f!=binding['parameters']['target_column'] else 'endpoint'
            st.scoped('analysis_observation',sid,oid,contract_id=cid,observation_id=oid,version_id=REV,usage=usage,evidence_id='meta')
            expected[oid]=(u,f,raw,native,time,basis)
    with closing(new_database()) as db:
        st.load(db); canonical=read_selected(db,cid)
        need(len(canonical)==len(expected),'Canonical cardinality changed')
        assembled={}
        for r in canonical:
            oid=r['observation_id']; u,f,raw,native,time,basis=expected.pop(oid)
            need((r['unit_id'],r['quantity_id'],r['version_id'],r['source_lexeme'],r['original_unit'],r['basis'],r['time_us'],r['locator'],r['source_sha256'])==
                 (u,f,REV,raw,native,basis,None if time is None else time*24*HOUR_US,oid,projection_hash),'Canonical identity, basis, value or time changed')
            if r['value_kind']=='numeric': need(r['canonical_numeric']==float(raw) and r['canonical_unit']==native,'Canonical numeric/unit mismatch')
            if route['clocks'] and f!=omit_release:
                need(r['released_us']==route['clocks'][f][1]*24*HOUR_US and r['release_state']=='provided','Canonical release version/time changed')
            record=oid.rsplit('/',1)[0]; item=assembled.setdefault(record,{})
            if route['unit_key']: item[route['unit_key']]=r['unit_id']
            if route['grid_days']: item['day']=str(r['time_us']//(24*HOUR_US))
            item[f]=r['source_lexeme'] if r['value_kind']=='text' else str(r['canonical_numeric'])
            # Preserve original categorical integer lexemes used by registered arm labels.
            if f=='scale':item[f]=str(int(r['canonical_numeric']))
        if route['clocks']:
            allowed={r['observation_id'] for r in query(db,'SELECT observation_id FROM terroir.v_asof_observation WHERE contract_id=?',(cid,))}
            expected_predictors={r['observation_id'] for r in canonical if r['usage']=='predictor'}
            if allowed!=expected_predictors: raise EligibilityError('Missing or late predictor in as-of query')
            partitions={r['unit_id']:r['partition_name'] for r in query(db,'SELECT * FROM terroir.v_group_partition WHERE contract_id=?',(cid,))}
            need(partitions=={r['unit']:r['split'] for r in projected},'Canonical split membership changed')
            for row in assembled.values():row['split']=partitions[row[route['unit_key']]]
        return canonical,list(assembled.values()),cid


def analyze(route, canonical_rows, withheld, registered):
    """Only reconstructed CDM rows enter methods; scorer data remains operator-side."""
    if registered:
        from run_template_pilot import build_analyst_bundle
        b,t,ref,e,_=registered
        scoring_rows=[dict(r) for r in canonical_rows]
        if withheld:
            target=b['parameters']['target_column']; key=b['parameters']['unit_key']
            # The existing operator bundle builder separates test outcomes. Its
            # worker receives only permitted train/test projections, never this list.
            for r in scoring_rows:
                if r['split']=='test':r[target]=str(withheld[r[key]])
        bundle, actual_withheld=build_analyst_bundle(b,t,scoring_rows)
        need(actual_withheld==withheld,'Evaluation partition/scorer mismatch')
        if withheld:
            need(all(b['parameters']['target_column'] not in r for r in bundle.test),'Held-out endpoint leaked')
        answer=invoke(t['implementation'],bundle)
        return answer, lambda:score(b,t,ref,scoring_rows,withheld,answer), b['id'], ref['id']
    # These existing baseline formulae did not have a #33 primary binding.
    # Keep their fixed estimands, independent catalog comparator and limitations.
    from evaluation_templates import MethodResult
    sqi=route['sqi']; mode=route['method']
    if mode=='characterization':
        sq=int(route['question'][3:]); numeric=[{k:float(v) for k,v in r.items()} for r in canonical_rows]
        numeric.sort(key=lambda r:r.get('day',0))
        try: value=compute(sq,numeric)
        except (ValueError,StopIteration,ZeroDivisionError): value=None
    elif mode=='interaction':
        # Existing SQI-0006 baseline difference-in-differences; association only.
        cells=defaultdict(list)
        for r in canonical_rows: cells[(float(r['zinc']),float(r['glucosamine']))].append(float(r['galactosylation']))
        need(set(cells)=={(1.,0.),(1.,2.),(3.,0.),(3.,2.)} and all(len(v)==4 for v in cells.values()),'Ineligible factorial cells')
        value=(mean(cells[3.,2.])-mean(cells[3.,0.]))-(mean(cells[1.,2.])-mean(cells[1.,0.]))
    elif mode=='slope':
        # Same reviewed OLS slope method as the zinc-labeled fixture, not causation.
        bundle=AnalystBundle(sqi,'fixture-local','run',('feed_rate','ammonia'),None,tuple(canonical_rows),(),{}, {'dose_response_columns':['feed_rate','ammonia']})
        value=invoke('scripts.evaluation_templates.dose_response_slope',bundle).value
    elif mode=='divergence':
        # Existing baseline: first of two consecutive deviations from median.
        days=defaultdict(dict)
        for r in canonical_rows: days[int(r['day'])][r['run']]=float(r['vcd'])
        flags=[]
        for d in range(7):
            need(set(days[d])=={'F01',*(f'R{k}' for k in range(5))},'Missing matched reference unit')
            flags.append(abs(days[d]['F01']-median(v for k,v in days[d].items() if k!='F01'))>1)
        value=next((d for d in range(6) if flags[d] and flags[d+1]),None)
    else: raise RuntimeError('Unimplemented routed method')
    if value is None: return MethodResult(predictions={},training_residual_rmse=0.,abstained=True,abstention_reason='No qualifying event'),None,mode,None
    answer=MethodResult(predictions={},training_residual_rmse=0.,value=float(value))
    def compare():
        # Deliberately read the prespecified oracle only after analysis.
        evaluation=next(e for e in yaml.safe_load((ROOT/'catalog/evaluations.yaml').read_text())['evaluations'] if e['id']==route['evaluation'])
        error=abs(answer.value-evaluation['oracle'])
        return dict(estimate=answer.value,error=error,computational_pass=error<=evaluation['tolerance'],outcome='matches_reference' if error<=evaluation['tolerance'] else 'failed',tolerance=evaluation['tolerance'])
    return answer,compare,mode,route['evaluation']+'/catalog-oracle'


def run(payload, *, validate_only=False):
    """#284 envelope, explicitly registered per-SQI dictionary and source binding.

    Controlled corpus runs are separately operator-only. No arbitrary query,
    reference input, method plugin, or user-selected scoring target is accepted.
    """
    if isinstance(payload,dict) and payload.get('sqi')=='SQI-0001':
        return baseline_run(payload,validate_only=validate_only)
    sqi=payload.get('sqi') if isinstance(payload,dict) else None
    report=report_for(sqi,validate_only=validate_only)
    try:
        need(isinstance(payload,dict) and set(payload)<={'contract_version','sqi','source','claims'} and payload.get('contract_version')==VERSION_INPUT,'Unsupported input contract')
        route=mappings()['routes'].get(sqi);need(route is not None,'Unsupported SQI')
        route=dict(route,sqi=sqi)
        source=payload.get('source'); need(isinstance(source,dict) and source.get('mapping_id')==sqi+'/fixture','Unknown source mapping')
        need(isinstance(source.get('csv'),str),'Expected CSV text')
        report['mapping']=dict(id=source['mapping_id'],version=VERSION_INPUT,mapping_sha256=file_hash(MAPPING),
                               source_sha256=sha256(source['csv'].encode()).hexdigest(),metadata_sha256=digest(source.get('metadata')))
        spec,contract,definitions=contracts(); seen=set(); claims=payload.get('claims',[])
        need(isinstance(claims,list),'Claims must be an array')
        for c in claims:
            try: disposition=assess_claim(c,contract,definitions)
            except ValueError as exc: raise InputError(str(exc)) from exc
            need(c['id'] not in seen,'Duplicate preview claim');seen.add(c['id'])
            report['validation']['preview_claims'].append(dict(id=c['id'],disposition=disposition,evidence='caller-asserted-only'))
        rows,linked=parse_source(source,route,report)
        report['mapping']['dictionary_id']='fixture-dictionary' if linked else None
        if report['validation']['gaps']: return report
        registered=registered_cases().get(sqi) if route['method']=='registered' else None
        if route['method']=='registered':need(registered is not None,'Missing registered primary evaluation')
        if route['clocks']:
            from execution_plan import validate_partition
            b,t,ref,_,_=registered
            try: validate_partition(rows,b['parameters'],ref['split'],route['clocks'])
            except ValueError as exc: raise InputError(str(exc)) from exc
        projected,withheld=project(rows,route,registered[0] if registered else None)
        validate_projection(projected,route,report,linked)
        report['mapping']['projection_sha256']=digest(projected)
        report['mapping']['withheld_test_targets']=len(withheld)
        if report['validation']['gaps']:return report
        if validate_only:report['status']='ready';return report
        canonical,reconstructed,cid=canonical_fixture(projected,route,report,registered[0] if registered else None)
        report['canonical']=canonical
        # Result verification is restricted to exact original fixture bytes.
        answer,compare,method,reference=analyze(route,reconstructed,withheld,registered)
        if answer.abstained:
            gap(report,'method-abstained',answer.abstention_reason,classification='scientific-eligibility');return report
        if report['mapping']['source_sha256']!=route['source_sha256']:
            gap(report,'unverified-profile','No independent reference for changed fixture',classification='scientific-verification');return report
        outcome=compare(); report['verification']=dict(status='matched' if outcome['computational_pass'] else 'failed',reference=reference,evaluation=route['evaluation'],method=method,metrics=outcome,reference_kind=registered[2]['kind'] if registered else 'prespecified catalog oracle', tolerance=registered[1]['acceptance']['tolerance'] if registered else outcome.get('tolerance'),expected_reference=registered[2].get('value',registered[2].get('expected_result')) if registered else None)
        if outcome['computational_pass']:
            report['status']='answered';report['result']={'value':answer.value,'predictions_count':len(answer.predictions or {}),'estimate':outcome.get('estimate'),'unit':route['result_unit']}
        else:
            report['status']='rejected';gap(report,'reference-mismatch','Independent reference comparison failed',classification='scientific-verification')
        return report
    except EligibilityError as exc:
        gap(report,'prospective-eligibility',str(exc),classification='scientific-eligibility');return report
    except (InputError,ValidationError,csv.Error) as exc:
        # Operational/scorer/CDM failures are not scientific abstentions.
        report['status']='rejected';gap(report,'invalid-source',str(exc),classification='semantic-or-structural');return report


def fixture_payload(sqi):
    if sqi=='SQI-0001':return json.loads((ROOT/'synthetic/miaybe-demo/long.json').read_text())
    route=mappings()['routes'][sqi]
    return dict(contract_version=VERSION_INPUT,sqi=sqi,source=dict(mapping_id=sqi+'/fixture',csv=(ROOT/route['fixture']).read_bytes().decode(),metadata={'dictionary_id':'fixture-dictionary'}),claims=[])


def safe_result(report):
    """Versioned safe evidence; no original rows, unit IDs, predictions or claims."""
    val=report['validation']; outcomes=Counter(x['disposition'] for x in val['claims'])
    roles=defaultdict(Counter)
    for item in val['claims']:
        c=item['claim']; roles[c['proposal_id']][item['disposition']]+=1
        if item['disposition']=='candidate-satisfied':roles[c['proposal_id']][c['pathway']]+=1
    gaps=Counter((x['code'],x['classification'],x['detail']) for x in val['gaps'])
    mapping=report['mapping'] or {}; canon=report['canonical']
    return dict(status=report['status'],verification=report['verification'],mapping={k:v for k,v in mapping.items() if k not in ('effective_metadata',)},
                reporting=dict(role_dispositions=dict(outcomes),per_role={k:dict(v) for k,v in roles.items()},pathway_counts=dict(val['pathway_counts']),applicability=val['applicability'],
                    gaps=[dict(code=k[0],classification=k[1],detail=k[2],occurrences=n) for k,n in sorted(gaps.items())]),
                canonical=None if canon is None else dict(rows=len(canon),sha256=digest(canon),query='exact selected observation versions' + ('; as-of and unit partition' if mapping.get('withheld_test_targets') else '; selected harvest evidence if applicable' if mapping.get('dictionary_id')=='verified-frozen-source' else '')),
                result=report['result'])
