"""Exact phase/capacity/cursor partition for specialized emit8, independent of emitter."""
import hashlib,json,sys
from pathlib import Path
import z3 as z
if z.get_version_string()!="4.15.4":raise ValueError("pinned solver required")
phase,p,n,x=z.BitVecs("phase cursor capacity word",64);k=lambda x:z.BitVecVal(x,64)
domain=z.And(z.ULE(phase,k(255)),z.ULE(p,k((1<<32)-1)),z.ULE(n,k(1<<20)))
capacity_ok=z.And(z.ULE(p,n),z.ULE(k(8),n-p))
old_fast=z.Or(phase==k(1),capacity_ok)
# Original emit8 tail calls unchanged f45 with remaining=8. For phase 0 f45
# returns before cursor read. For phase 1 it counts without output guard.
# For all other phases it only reaches the write/count arm if capacity_ok.
old_skip=phase==k(0)
old_write=z.And(z.Not(old_skip),old_fast,phase==k(2))
old_count=z.And(z.Not(old_skip),old_fast)
old_short=z.And(z.Not(old_skip),z.Not(old_fast))
new_skip=phase==k(0)
new_write=z.And(z.Not(new_skip),phase!=k(1),capacity_ok,phase==k(2))
new_count=z.Or(phase==k(1),z.And(z.Not(new_skip),phase!=k(1),capacity_ok))
new_short=z.And(z.Not(new_skip),phase!=k(1),z.Not(capacity_ok))
rows=[]
def prove(name,condition,proposition):
 s=z.Solver();s.set(timeout=3000);s.add(domain,condition,z.Not(proposition));r=str(s.check())
 if r!="unsat":raise ValueError((name,r))
 rows.append({"obligation":name,"result":r,"query_sha256":hashlib.sha256(s.to_smt2().encode()).hexdigest()})
for name,a,b in (("phase zero skip",old_skip,new_skip),("actual write arm",old_write,new_write),
                 ("cursor count arm",old_count,new_count),("original short fallback",old_short,new_short)):
 prove(name,z.BoolVal(True),a==b)
prove("phase1 exact wrapped u32 cursor",phase==k(1),
      z.Extract(31,0,p+k(8))==z.Extract(31,0,p)+z.BitVecVal(8,32))
prove("guarded exact end and no wrap",old_write,z.And(z.UGE(p+k(8),p),z.ULE(p+k(8),n)))
for j in range(8):
 prove("byte "+str(j)+" bound and LE extraction",old_write,
       z.And(z.ULT(p+k(j),n),z.UGE(p+k(j),p),z.Extract(7,0,z.LShR(x,k(8*j)))==z.Extract(8*j+7,8*j,x)))
prove("guarded exact u32 cursor",z.And(old_count,phase!=k(1)),
      z.And(z.Extract(63,32,p+k(8))==0,z.ULE(p+k(8),k(1<<20))))
out={"schema":"hepta.audit.specialized-f23-local-equivalence.v1","solver":z.get_version_string(),
     "proofs":rows,"assumptions":"valid separate admitted buffers, phase byte/cursor u32, output <=1MiB, same immutable pre-state; repeated read-only checks before the identical f45 short fallback, no output or cursor writes before it; no arbitrary pointer or async fault claim"}
Path(sys.argv[1]).write_text(json.dumps(out,indent=2,sort_keys=True)+"\n")
