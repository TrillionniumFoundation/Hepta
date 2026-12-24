"""Independent bit-vector obligations and accepted-digit induction summary."""
import hashlib,json,sys
from pathlib import Path
import z3 as z
if z.get_version_string()!="4.15.4":raise ValueError("pinned solver required")
c,p,n,v,count,first,err,loc,tokenloc=z.BitVecs("byte pos n value count first error error_location token_location",64)
k=lambda v:z.BitVecVal(v,64)
d=c-k(48);old=z.And(z.UGE(c,k(48)),z.ULE(c,k(57)));new=z.ULT(d,k(10))
byte_domain=z.ULE(c,k(255))
old_over=z.Or(z.UGT(v,k(1844674407370955161)),z.And(v==k(1844674407370955161),z.UGT(c-k(48),k(5))))
new_over=z.Or(z.UGT(v,k(1844674407370955161)),z.And(v==k(1844674407370955161),z.UGT(d,k(5))))
fail=lambda predicate,code:z.If(z.And(predicate,err==k(0)),k(code),err)
failure_location=lambda predicate:z.If(z.And(predicate,err==k(0)),tokenloc,loc)
rows=[]
def prove(name,condition,goal):
 s=z.Solver();s.set(timeout=3000);s.add(condition,z.Not(goal));r=str(s.check())
 if r!="unsat":raise ValueError((name,r))
 rows.append({"obligation":name,"result":r,"query_sha256":hashlib.sha256(s.to_smt2().encode()).hexdigest()})
prove("every byte old/new digit recognition",byte_domain,old==new)
prove("accepted numeric byte value",z.And(byte_domain,old),z.And(z.ULE(d,k(9)),d==c-k(48)))
prove("same overflow52 predicate",z.And(byte_domain,old),old_over==new_over)
prove("same first-error code on each accepted digit",z.And(byte_domain,old),fail(old_over,52)==fail(new_over,52))
prove("same first-error location and prior retention",z.And(byte_domain,old),failure_location(old_over)==failure_location(new_over))
prove("same wrapped next accumulator for every u64 prior",z.And(byte_domain,old),v*k(10)+(c-k(48))==v*k(10)+d)
prove("same first digit capture",z.And(byte_domain,old),z.If(count==k(0),c-k(48),first)==z.If(count==k(0),d,first))
prove("accepted source cursor advance in bounds no wrap",z.And(z.ULE(n,k(1<<20)),z.ULT(p,n)),z.And(z.UGT(p+k(1),p),z.ULE(p+k(1),n)))
prove("accepted count increment in bounds no wrap",z.And(z.ULE(n,k(1<<20)),z.ULT(count,n)),z.And(z.UGT(count+k(1),count),z.ULE(count+k(1),n)))
prove("sentinel at end always stops",z.BoolVal(True),z.Not(z.ULT(k(10),k(10))))
prove("final invalid/leading zero53 predicate unchanged",z.BoolVal(True),
      z.Or(count==k(0),z.And(z.UGT(count,k(1)),first==k(0)))==z.Or(count==k(0),z.And(z.ULT(k(1),count),first==k(0))))
prove("store identical wrapped u32 cursor",z.BoolVal(True),z.Extract(31,0,p)==z.Extract(31,0,p & k(0xffffffff)))
out={"schema":"hepta.audit.cached-decimal-f31-local-equivalence.v1","solver":z.get_version_string(),"proofs":rows,
     "induction":"initial tuple (pos,value=0,count=0,first=0,prior error/location) equal. Guarded lookahead only when pos<n, otherwise sentinel 10. At each step the same byte is accepted iff old predicate; one cached digit equals old repeated loads of immutable source. The identical fail52 update (first error wins), wrapping multiply/add, first/count/pos updates preserve tuple. The next loop either sees same next byte or sentinel, so termination at same pos and final count/first/fail53/cursor equal, including overflow continuation. No read at or past source end; no async mutation or invalid foreign pointer claim."}
Path(sys.argv[1]).write_text(json.dumps(out,indent=2,sort_keys=True)+"\n")
