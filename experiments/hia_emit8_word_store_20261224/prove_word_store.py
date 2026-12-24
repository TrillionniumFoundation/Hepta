"""Independent guarded u64 arithmetic equivalence; no compiler or native code."""
import json
from pathlib import Path
import sys
import z3 as z
if z.get_version_string()!="4.15.4":raise ValueError("pinned solver required")
x,p,n=z.BitVecs("word cursor extent",64);k=lambda x:z.BitVecVal(x,64)
guard=z.And(z.ULE(n,k(1048576)),z.ULE(p,n),z.ULE(k(8),n-p))
rows=[]
def prove(name,formula):
    s=z.Solver();s.set(timeout=3000);s.add(guard,z.Not(formula));a=str(s.check())
    if a!="unsat":raise ValueError((name,a))
    rows.append({"obligation":name,"result":a,"query_sha256":__import__("hashlib").sha256(s.to_smt2().encode()).hexdigest()})
prove("phase2 guarded end in extent and no wrap",z.And(z.UGE(p+k(8),p),z.ULE(p+k(8),n)))
for j in range(8):
    prove("byte "+str(j)+" is in extent and exact LE value",
          z.And(z.ULT(p+k(j),n),z.UGE(p+k(j),p),z.Extract(7,0,z.LShR(x,k(8*j)))==z.Extract(8*j+7,8*j,x)))
prove("exact same u32 cursor",z.And(z.Extract(63,32,p+k(8))==0,z.ULE(p+k(8),k(1048576))))
r={"schema":"hepta.audit.emit8-guarded-local-equivalence.v1","solver":z.get_version_string(),"proofs":rows,
   "semantics":"when phase=2, remaining=8, pos<=extent, 8<=extent-pos, extent<=1MiB; source-defined LE store, all eight byte writes and final exact cursor equivalent; no interleaving or invalid foreign buffer claim; other arms unchanged"}
Path(sys.argv[1]).write_text(json.dumps(r,indent=2,sort_keys=True)+"\n")
