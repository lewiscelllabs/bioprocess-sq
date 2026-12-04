"""Independent, small deterministic characterization fixtures. No MIS field mapping."""
from pathlib import Path
from benchmark_evidence import write_evidence
import csv,json,math,yaml,numpy as np
R=Path(__file__).resolve().parents[1]
# Explicit fixtures and independent expected outputs, not biological recommendations.
def compute(sq, rows):
    if sq==2: return min(x['day'] for x in rows if x['vcd']==max(y['vcd'] for y in rows))
    if sq==3: return max(math.log(b['vcd']/a['vcd'])/(b['day']-a['day']) for a,b in zip(rows,rows[1:]))
    if sq==4: return sum((a['vcd']+b['vcd'])/2*(b['day']-a['day']) for a,b in zip(rows,rows[1:]))
    if sq==5: return math.log(rows[-1]['vcd']/rows[0]['vcd'])/(rows[-1]['day']-rows[0]['day'])
    if sq in (7,9):
        key,threshold=('viability',90) if sq==7 else ('glucose',1)
        for a,b in zip(rows,rows[1:]):
            if a[key]>=threshold>b[key]: return a['day']+(a[key]-threshold)/(a[key]-b[key])*(b['day']-a['day'])
        raise ValueError('No threshold crossing in fixture')
    if sq==10:
        d=[b['lactate']-a['lactate'] for a,b in zip(rows,rows[1:])]
        return next(rows[j]['day'] for j in range(1,len(d)) if d[j]<0<d[j-1])
    if sq==15: return min(x['day'] for x in rows if x['titer']==max(y['titer'] for y in rows))
    if sq==18: return (rows[-1]['titer']-rows[0]['titer'])/(rows[-1]['day']-rows[0]['day'])
    if sq==112: return 1-rows[0]['permeate_cells']/rows[0]['culture_cells']
    if sq==213: return max(x['titer'] for x in rows)
    raise ValueError(sq)
def run():
    I={i['id']:i for i in yaml.safe_load((R/'catalog/instances.yaml').read_text())['instances']}
    E=yaml.safe_load((R/'catalog/evaluations.yaml').read_text())['evaluations']; results=[]
    for e in E:
        i=I[e['instance_id']]
        if e.get('runner')!='characterization': continue
        with (R/e['dataset_ref']).open() as f: rows=[{k:float(v) for k,v in row.items()} for row in csv.DictReader(f)]
        sq=int(i['question_id'][3:]); actual=compute(sq,rows); passed=abs(actual-e['oracle'])<=e['tolerance']
        results.append(dict(instance_id=i['id'],question_id=i['question_id'],actual=actual,expected=e['oracle'],passed=passed))
    (R/'benchmarks/characterization_results.json').write_text(json.dumps(results,indent=2)+'\n')
    print(f'{sum(x["passed"] for x in results)}/{len(results)} additional characterization tests passed')
    write_evidence(R, "scripts/run_characterization_benchmarks.py", R/"benchmarks/characterization_results.json",
        [e for e in E if e.get("runner") == "characterization"])
    assert all(x["passed"] for x in results)
if __name__=='__main__': run()
