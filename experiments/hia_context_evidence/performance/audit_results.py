"""Recompute a fixed two-run scalar policy comparison from raw batch times."""
from pathlib import Path
from statistics import median,quantiles
import json,hashlib
p=Path(__file__).resolve().parent
def load(k):return json.loads((p/k).read_bytes())
def pin(k):return hashlib.sha256((p/k).read_bytes()).hexdigest()
assert pin('fixed.json')=='37b6f0531f141037c72bfa892ace6489ca940d31c724af54ee7f36b75a8cba34'
q=load('fixed.json')
out={}
baseline=None
for cpu,seed in q['new_runs']:
 file=f'cpu{cpu}.json'
 x=load(file)
 assert (x['cpu'],x['seed'],x['rounds'],x['calls_per_batch'])==(cpu,seed,q['rounds'],q['calls'])
 assert set(x['cases'])==set(q['choices'])
 totals={k:0 for k in ('cpp','rust','direct','v5','leaf_v2')}
 selected=0; rows={}
 for name,d in x['cases'].items():
  pick=q['choices'][name]
  method=pick['warm_selection']
  assert d['images'][method]['image_sha256']==pick['selected_image_sha256']
  assert len(d['samples'])==q['rounds'] and d['checks_per_image']==1024
  assert all((set(row['ns'])==set(totals) and sorted(row['order'])==sorted(totals) and min(row['ns'].values())>0) for row in d['samples'])
  for key in totals:totals[key]+=sum(r['ns'][key] for r in d['samples'])
  selected+=sum(r['ns'][method] for r in d['samples'])
  rows[name]={}
  for ref in ('cpp','rust','direct'):
   samples=[r['ns'][method]/r['ns'][ref] for r in d['samples']]
   lo,mid,hi=quantiles(samples,method='inclusive')
   assert abs(median(samples)-d['stats'][method]['paired_time_ratios'][ref]['median'])<1e-9
   rows[name][ref]=[lo,mid,hi]
 targets={name:d['images'] for name,d in x['cases'].items()}
 if baseline is None:baseline=targets
 assert targets==baseline
 assert selected==totals['leaf_v2']
 out[file]=dict(sha256=pin(file),total_ns=totals,selected_ns=selected,ratios={k:selected/v for k,v in totals.items()},quartiles=rows)
 print(cpu,selected, {k:round(selected/v,4) for k,v in totals.items()})
 print({k: [round(rows[name][k][1],3) for name in rows] for k in ['cpp','rust']})
 print('overlap',sum(rows[name][k][0]<=1<=rows[name][k][2] for k in ('cpp','rust') for name in rows))
assert out == load('summary.json')
print('Verified the two timing runs and all recorded summaries.')
