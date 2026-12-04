"""Deterministic synthetic acceptance tests. No MIAYBE field mappings or empirical validation."""
from pathlib import Path
from benchmark_evidence import write_evidence
import csv,json,yaml,numpy as np
R=Path(__file__).resolve().parents[1]; dest=R/'synthetic/generated';dest.mkdir(parents=True,exist_ok=True)
E=yaml.safe_load((R/'catalog/evaluations.yaml').read_text())['evaluations']; results=[]
def save(i,rows):
 p=dest/f'SQI-{i:04}.csv';
 with p.open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def ols(x,y):return np.linalg.lstsq(np.column_stack([np.ones(len(x)),np.array(x)]),y,rcond=None)[0]
def forecast(i):
 rows=[]; X=[];Y=[]
 for k in range(30):
  a=1+0.1*k; b=.2+.05*(k%7);split='train' if k<20 else 'test'
  if i==8: x=[a,a+3*b];y=a+5*b; row={'run':k,'split':split,'day0_lactate':x[0],'day3_lactate':x[1],'day5_lactate':y}
  elif i==13:x=[a,a+5*b];y=a+10*b;row={'run':k,'split':split,'day0_vcd':x[0],'day5_vcd':x[1],'day10_vcd':y}
  else:x=[a+5*b];y=2+1.5*x[0];row={'run':k,'split':split,'day5_lactate':x[0],'harvest_high_mannose':y}
  rows.append(row);X.append(x);Y.append(y)
 X=np.array(X);Y=np.array(Y);coef=ols(X[:20],Y[:20]);pred=np.column_stack([np.ones(10),X[20:]])@coef;rmse=float(np.sqrt(np.mean((pred-Y[20:])**2)));baseline=X[20:,-1] if i!=9 else np.full(10,Y[:20].mean());base=float(np.sqrt(np.mean((baseline-Y[20:])**2)));return rows,rmse,base
for e in E:
 if e.get('runner') != 'baseline': continue
 i=int(e['instance_id'][4:]);base=None
 if i<=3:
  rows=[dict(run='R01',day=d,vcd=v,titer=t,viability=z,harvest=(d==5)) for d,(v,t,z) in enumerate(zip([.5,2,5,8,7,6],[.1,.3,.7,1.1,1.9,2.4],[99,98,98,97,95,91]))];v=max(r['vcd'] for r in rows) if i==1 else next(r['titer' if i==2 else 'viability'] for r in rows if r['harvest'])
 elif i==4:
  rows=[dict(run=f'{x}-{k}',zinc=x,titer=1+.4*x+z) for x in range(1,5) for k,z in enumerate([-.03,-.01,.01,.03])];v=ols([[r['zinc']] for r in rows],[r['titer'] for r in rows])[1]
 elif i==5:
  rows=[dict(lot=k,supplier=1+k*.2,inhouse=1+k*.2+.2+z) for k,z in enumerate([-.04,.04,-.02,.02,-.01,.01,0,0])];v=np.mean([r['inhouse']-r['supplier'] for r in rows])
 elif i==6:
  rows=[dict(run=f'{a}-{b}-{k}',zinc=1+2*a,glucosamine=2*b,galactosylation=30+2*a+3*b+6*a*b+z) for a in (0,1) for b in (0,1) for k,z in enumerate([-.3,-.1,.1,.3])];m=lambda a,b:np.mean([r['galactosylation'] for r in rows if r['zinc']==1+2*a and r['glucosamine']==2*b]);v=m(1,1)-m(0,1)-m(1,0)+m(0,0)
 elif i==7:
  rows=[dict(run=f'{x}-{k}',feed_rate=x,ammonia=.5+.3*x+z) for x in range(1,5) for k,z in enumerate([-.02,0,.02])];v=ols([[r['feed_rate']] for r in rows],[r['ammonia'] for r in rows])[1]
 elif i in (8,9,13):rows,v,base=forecast(i)
 elif i==10:
  rows=[dict(run=f'{lot}{k}',lot=lot,high_mannose=12 if k<n else 7) for lot,n in [('A',2),('B',8),('C',1)] for k in range(10)];v=max('ABC',key=lambda l:sum(r['high_mannose']>10 for r in rows if r['lot']==l)/10)
 elif i==11:
  rows=[dict(run=f'{x}-{k}',rate=x,ammonia=.7+.35*x+z,viability=98-2*x,titer=1.5+.4*x) for x in range(1,6) for k,z in enumerate([-.02,0,.02])];v=max(x for x in range(1,6) if all(r['ammonia']<=2 and r['viability']>=90 and r['titer']>=2 for r in rows if r['rate']==x))
 elif i==12:
  rows=[dict(run=f'{s}-{a}-{k}',scale=s,supplemented=a,titer=2+(.5 if s==2 else .2)*a+z) for s in (2,200) for a in (0,1) for k,z in enumerate([-.03,-.01,.01,.03])];m=lambda s,a:np.mean([r['titer'] for r in rows if r['scale']==s and r['supplemented']==a]);v=(m(200,1)-m(200,0))-(m(2,1)-m(2,0))
 elif i==14:
  rows=[dict(run=f'R{k}',day=d,vcd=d+1+(k-2)*.1) for k in range(5) for d in range(7)]+[dict(run='F01',day=d,vcd=d+1-(2 if d>=3 else 0)) for d in range(7)];flag=[abs(next(r['vcd'] for r in rows if r['run']=='F01' and r['day']==d)-np.median([r['vcd'] for r in rows if r['run']!='F01' and r['day']==d]))>1 for d in range(7)];v=next(d for d in range(6) if flag[d] and flag[d+1])
 else: raise ValueError(f'No executable benchmark for {i}')
 save(i,rows);v=v if isinstance(v,str) else float(v);oracle=e['oracle'];ok=v==oracle if isinstance(oracle,str) else abs(v-oracle)<=e['tolerance'];ok=bool(ok and (base is None or v<base));results.append(dict(instance_id=e['instance_id'],actual=v,expected=oracle,baseline_rmse=base,passed=ok))
(R/'benchmarks/results.json').write_text(json.dumps(results,indent=2));print(f'{sum(x["passed"] for x in results)}/{len(results)} synthetic acceptance tests passed')
write_evidence(R, "scripts/run_benchmarks.py", R/"benchmarks/results.json",
    [e for e in E if e.get("runner") == "baseline"])
assert all(x["passed"] for x in results)
