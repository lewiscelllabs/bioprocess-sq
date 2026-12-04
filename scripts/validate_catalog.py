from pathlib import Path
import json, re, yaml
from jsonschema import Draft202012Validator
root = Path(__file__).resolve().parents[1]
keys = ('objectives','domains','patterns','questions','instances','evaluations')
records = {}
versions = set()
for key in keys:
    doc = yaml.safe_load((root/'catalog'/f'{key}.yaml').read_text())
    schema = json.loads((root/'schemas'/f'{key}.schema.json').read_text())
    Draft202012Validator(schema).validate(doc)
    versions.add((doc['schema_version'],doc['catalog_version']))
    rows = doc[key]
    records[key] = {r['id']:r for r in rows}
    assert len(records[key]) == len(rows), f'Duplicate ID in {key}'
assert len(versions)==1, 'Mismatched versions'
for p in records['patterns'].values():
    assert p['objective_id'] in records['objectives']
    assert set(re.findall(r'\{([^{}]+)\}',p['template'])) == {s['name'] for s in p['slots']}
for q in records['questions'].values():
    assert q['objective_id'] in records['objectives']
    assert set(q['domain_ids']) <= records['domains'].keys()
    assert q['signature']['objective_id'] == q['objective_id']
    assert q['signature']['target_or_estimand']
    assert q['pattern_ids']
    for pid in q['pattern_ids']:
        assert records['patterns'][pid]['objective_id']==q['objective_id']
for i in records['instances'].values():
    assert i['question_id'] in records['questions']
    if i['status'] != 'illustrative':
        assert i['bindings'] and i['evaluation_id']
    if i['evaluation_id']:
        assert records['evaluations'][i['evaluation_id']]['instance_id']==i['id']
for e in records['evaluations'].values():
    assert records['instances'][e['instance_id']]['evaluation_id']==e['id']
print('Structural and reference checks passed:', ', '.join(f'{k}={len(records[k])}' for k in keys))
print('Pending pattern assignments:',sum(not q['pattern_ids'] for q in records['questions'].values()))
print('Illustrative instances:',sum(i['status']=='illustrative' for i in records['instances'].values()))

review = yaml.safe_load((root/'review/pair_assessments.yaml').read_text())
for row in review['assessments']:
    assert row['left_id'] in records['questions'] and row['right_id'] in records['questions']
    assert row['left_id'] != row['right_id']
    assert row['relation'] in {'equivalent','narrower','broader','partial_overlap','distinct'}
print('Pair-review references checked:', len(review['assessments']))

from collections import Counter
coverage = Counter(i['question_id'] for i in records['instances'].values())
assert set(coverage) == set(records['questions']), 'Not all canonical SQs have instances'
for i in records['instances'].values():
    q = records['questions'][i['question_id']]
    assert set(i['pattern_ids']) <= set(q['pattern_ids'])
    e = records['evaluations'][i['evaluation_id']]
    assert (i['design_status'] == 'executable-fixture') == (e['execution_status'] == 'executed-synthetic')
    if e['execution_status'] == 'executed-synthetic':
        assert e['oracle'] is not None and e['tolerance'] is not None and e['dataset_ref']
        assert (root/e['dataset_ref']).is_file(), e['dataset_ref']
    else:
        assert e['oracle'] is None and e['dataset_ref'] is None
assert len({q['question'] for q in records['questions'].values()}) == len(records['questions'])
print('Canonical SQ coverage:', len(coverage), '/', len(records['questions']))
print('Evaluation plans:', Counter(e['execution_status'] for e in records['evaluations'].values()))
