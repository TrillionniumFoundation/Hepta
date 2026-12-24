"""Apply fixed calibration contexts through the actual HIA ranker and score heldout regret."""
from pathlib import Path
import ctypes,json,sys,statistics,hashlib
d,branch,select,table=map(Path,sys.argv[1:5]);proto=json.load(open(d/'PROTOCOL.json'))
f=ctypes.CDLL(str((d/'policy.so').resolve())).choose_profile;f.argtypes=[ctypes.c_uint64]*5;f.restype=ctypes.c_uint64
def read(p):
 rows=[list(map(int,l.split())) for l in p.read_text().splitlines()];assert len(rows)==36 and len({(x[0],x[1]) for x in rows})==36 and len({x[4] for x in rows})==1
 costs=[round(statistics.median(x[2]*1000/x[3] for x in rows if x[1]==i)) for i in range(3)]
 assert all(0<=v<1<<32 for v in costs)
 return rows,costs
out={}
for n in ('diamond','loop'):
 sizes=[(p/n/'fused.o').stat().st_size for p in (branch,select,table)]
 calibr,ct=read(d/f'{n}-calibration.log');held,ht=read(d/f'{n}-heldout.log')
 rows=[(t<<32)|b for b,t in zip(sizes,ct)]
 checks=[]
 for c in proto['fixed_contexts']:
  cap=c['bytes'];lw=c['latency_weight'];sw=c['size_weight'];w=lw|(sw<<16)
  feasible=[i for i,b in enumerate(sizes) if b<=cap]
  def costs(t):return [lw*x+sw*y for x,y in zip(t,sizes)]
  cs=costs(ct);hs=costs(ht);expected=min(feasible,key=lambda i:(cs[i],i)) if feasible else 3
  selected=f(cap,w,*rows);assert selected==expected
  hindsight=min(feasible,key=lambda i:(hs[i],i)) if feasible else 3
  regret=hs[selected]-hs[hindsight] if feasible else None
  checks.append({'context':c['name'],'actual_native_choice':selected,'calibration_costs':cs,'heldout_costs':hs,'heldout_hindsight_choice':hindsight,'heldout_regret':regret,'size_cap_satisfied':selected==3 or sizes[selected]<=cap})
 out[n]={'actual_compiled_object_bytes':sizes,'calibration_median_ps_per_byte':ct,'heldout_median_ps_per_byte':ht,'actual_calibration_byte_calls':sum(x[3] for x in calibr),'actual_heldout_byte_calls':sum(x[3] for x in held),'actual_raw_calibration_rows':calibr,'actual_raw_heldout_rows':held,'choices':checks}
(d/'ACTUAL_POLICY.json').write_text(json.dumps(out,sort_keys=True,indent=2)+'\n')
print({n:{k:v for k,v in r.items() if not k.startswith('actual_raw')} for n,r in out.items()})
