"""Matched actual raw source states and numerical controls across three native implementations."""
import json,ctypes,random,struct,hashlib,sys
from pathlib import Path
root,full,prior_d,prior_l,compact=map(Path,sys.argv[1:6]);M=(1<<64)-1
out={}
for n,prior in [('diamond',prior_d),('loop',prior_l)]:
 d=root/n;paths=[full/n/'full_step.so',d/'reference-cpp.so',d/'reference-rust.so'];pairs=[]
 for path in paths:
  lib=ctypes.CDLL(str(path.resolve()));step=lib.raw_step;step.argtypes=[ctypes.c_uint64]*2;step.restype=ctypes.c_uint64;finish=lib.raw_finish;finish.argtypes=[ctypes.c_uint64];finish.restype=ctypes.c_uint64;pairs.append((step,finish))
 fixtures=json.load(open(prior/'FIXTURES.json'));held=json.load(open(compact/n/'HELDOUT_FIXTURES.json'))
 rows=[bytes.fromhex(v['source_hex']) for v in fixtures.values()]+[bytes.fromhex(v['source_hex']) for v in held]
 calls=0;fins=0;digest=hashlib.sha256()
 for raw in rows:
  state=0
  for b in raw:
   x=[f(state,b) for f,_ in pairs];assert len(set(x))==1 and x[0]!=M;state=x[0];calls+=1
  y=[f(state) for _,f in pairs];assert len(set(y))==1 and y[0]!=M;fins+=1;digest.update(struct.pack('<Q',y[0]))
 rng=random.Random(202612242222);numeric=0
 for i in range(100000):
  state=rng.choice([rng.getrandbits(64),rng.getrandbits(50),(rng.getrandbits(40)<<10)|rng.choice([1,2,633 if n=='diamond' else 694])]);b=rng.choice([rng.getrandbits(64),rng.getrandbits(8),48,57,40,41])
  x=[f(state,b) for f,_ in pairs];y=[f(state) for _,f in pairs];assert len(set(x))==len(set(y))==1;numeric+=1;digest.update(struct.pack('<4Q',state,b,x[0],y[0]))
 out[n]={'actual_sources':len(rows),'actual_native_step_checks_per_arm':calls,'actual_native_finish_checks_per_arm':fins,'actual_numerical_state_comparisons_per_arm':numeric,'numeric_digest':digest.hexdigest()}
(root/'QUALIFY.json').write_text(json.dumps(out,sort_keys=True,indent=2)+'\n');print(out)
