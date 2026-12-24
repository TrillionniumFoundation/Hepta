"""Use existing SysV callee-save/SP observer over each positive sequential raw source."""
from pathlib import Path
import sys,ctypes,struct,json
root,prior_d,prior_l,raw_d,raw_l,observer=map(Path,sys.argv[1:7]);obs=ctypes.CDLL(str(observer.resolve())).check_entry
obs.argtypes=[ctypes.c_void_p]+[ctypes.c_uint64]*4+[ctypes.POINTER(ctypes.c_uint64)];obs.restype=ctypes.c_uint32
out={}
for n,prior,raw_prior in [('diamond',prior_d,raw_d),('loop',prior_l,raw_l)]:
 d=root/n;lib=ctypes.CDLL(str((d/'full_step.so').resolve()));step=ctypes.cast(lib.raw_step,ctypes.c_void_p).value;finish=ctypes.cast(lib.raw_finish,ctypes.c_void_p).value
 rows=json.load(open(prior/'FIXTURES.json'));report=json.load(open(raw_prior/'REPORT.json'));expected={r['source']:r['descriptor'] for r in report['actual']}
 count=fin=0
 for name,x in rows.items():
  state=0
  for byte in bytes.fromhex(x['source_hex']):
   r=ctypes.c_uint64();assert obs(step,state,byte,0,0,ctypes.byref(r))==1;state=r.value;assert state!=(1<<64)-1;count+=1
  r=ctypes.c_uint64();assert obs(finish,state,0,0,0,ctypes.byref(r))==1 and r.value==expected[name];fin+=1
 out[n]={'actual_step_gpr_sp_canary_checks':count,'actual_finish_gpr_sp_canary_checks':fin}
(root/'ABI.json').write_text(json.dumps(out,sort_keys=True,indent=2)+'\n');print(out)
