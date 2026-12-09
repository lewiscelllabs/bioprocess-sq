from collections import Counter, defaultdict
from difflib import SequenceMatcher
from itertools import combinations
from pathlib import Path
import unicodedata
import json, re
from jsonschema import Draft202012Validator

from catalog_yaml import safe_load

root = Path(__file__).resolve().parents[1]
keys = ('objectives','domains','patterns','questions','instances','evaluations')
records = {}
versions = set()
for key in keys:
    doc = safe_load((root/'catalog'/f'{key}.yaml').read_text())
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
    assert i['question_id'] in records['questions'], f"{i['id']}: unknown parent {i['question_id']}"
    if i['status'] != 'illustrative':
        assert i['bindings'] and i['evaluation_id']
    if i['evaluation_id']:
        evaluation = records['evaluations'].get(i['evaluation_id'])
        assert evaluation and evaluation['instance_id'] == i['id'], f"{i['id']}: broken evaluation link"
for e in records['evaluations'].values():
    instance = records['instances'].get(e['instance_id'])
    assert instance and instance['evaluation_id'] == e['id'], f"{e['id']}: broken instance link"
print('Structural and reference checks passed:', ', '.join(f'{k}={len(records[k])}' for k in keys))
print('Pending pattern assignments:',sum(not q['pattern_ids'] for q in records['questions'].values()))
print('Illustrative instances:',sum(i['status']=='illustrative' for i in records['instances'].values()))

review = safe_load((root/'review/pair_assessments.yaml').read_text())
for row in review['assessments']:
    assert row['left_id'] in records['questions'] and row['right_id'] in records['questions']
    assert row['left_id'] != row['right_id']
    assert row['relation'] in {'equivalent','narrower','broader','partial_overlap','distinct'}
print('Pair-review references checked:', len(review['assessments']))

coverage = Counter(i['question_id'] for i in records['instances'].values())
assert set(coverage) == set(records['questions']), 'Not all canonical SQs have instances'
for i in records['instances'].values():
    q = records['questions'][i['question_id']]
    assert set(i['pattern_ids']) <= set(q['pattern_ids']), f"{i['id']}: pattern outside parent"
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


def normalized_text(value):
    return " ".join(unicodedata.normalize("NFKC", value).casefold().split())


def normalized_binding(value):
    if isinstance(value, str):
        return normalized_text(value)
    if isinstance(value, dict):
        return {key: normalized_binding(item) for key, item in value.items()}
    if isinstance(value, list):
        return [normalized_binding(item) for item in value]
    return value


siblings = defaultdict(list)
for instance in records["instances"].values():
    siblings[instance["question_id"]].append(instance)

for parent, instances in siblings.items():
    for left, right in combinations(instances, 2):
        label = f"{parent} {left['id']} / {right['id']}"
        if left["bindings"] and normalized_binding(left["bindings"]) == normalized_binding(right["bindings"]):
            print(f"Review duplicate scientific bindings: {label}")
        elif SequenceMatcher(None, normalized_text(left["question"]), normalized_text(right["question"])).ratio() >= 0.9:
            print(f"Review possible semantic duplicate: {label}")
