"""Independent pure Core proof and native finite tests of detached profile ranking."""
from pathlib import Path
import sys,json,ctypes,random,hashlib
import z3
core,d=map(Path,sys.argv[1:3]);sys.path.insert(0,str(core.resolve()))
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program_native import emit_program_machine
p=assemble_program((d/'profile_policy.hepta').read_bytes());assert emit_program_machine(p).object_bytes==(d/'policy.o').read_bytes()
funcs={x['name']:x for x in json.loads(p.canonical_bytes)['functions']}
sha=lambda b:hashlib.sha256(b).hexdigest();M=(1<<64)-1
def eval_core(name,args):
 f=funcs[name];assert len(f['blocks'])==1
 block=f['blocks'][0];env={p['name']:x for p,x in zip(block['params'],args)}
 for op in block['ops']:
  a=[env[k] for k in op['args']];t=op['op']
  if t=='const':v=z3.BitVecVal(op['attrs']['value'],64)
  elif t=='bit.and':v=a[0]&a[1]
  elif t=='int.shr.checked':assert z3.is_bv_value(a[1]) and a[1].as_long()<64;v=z3.LShR(a[0],a[1])
  elif t=='int.mul.wrap':v=a[0]*a[1]
  elif t=='int.add.wrap':v=a[0]+a[1]
  elif t=='compare.le':v=z3.ULE(a[0],a[1])
  elif t=='compare.lt':v=z3.ULT(a[0],a[1])
  elif t=='bool.and':v=z3.And(*a)
  elif t=='select':v=z3.If(*a)
  elif t=='call':v=eval_core(op['attrs']['function'],a)
  else:raise ValueError(t)
  assert len(op['out'])==1;env[op['out'][0]['name']]=v
 return env[block['term']['values'][0]]
def prove(name,expr):
 s=z3.Solver();s.set(timeout=10000);s.add(expr);result=s.check();assert result==z3.unsat,(name,result,s.reason_unknown());return {'name':name,'query_sha256':sha(s.to_smt2().encode())}
cap,weights,*rows=z3.BitVecs('cap weights p0 p1 p2',64)
def spec_fields(v):return z3.ZeroExt(32,z3.Extract(31,0,v)),z3.ZeroExt(32,z3.Extract(63,32,v))
tw=z3.ZeroExt(48,z3.Extract(15,0,weights));sw=z3.ZeroExt(48,z3.Extract(31,16,weights))
scores=[eval_core('score',[weights,x]) for x in rows]
proofs=[]
for i,row in enumerate(rows):
 b,t=spec_fields(row);spec=b*sw+t*tw;proofs.append(prove(f'score-field-arithmetic-{i}',scores[i]!=spec))
# Exact numerical domain: each 32-bit metric times 16-bit weight fits in 48 bits; sum in 49.
x,y,w,v=z3.BitVecs('metric0 metric1 weight0 weight1',16)
# Avoid expanding 64-bit multipliers for the dominance proof: prove cost bound algebraically in integers.
a,b,l,s=z3.Ints('metric_a metric_b weight_a weight_b')
q=z3.Solver();q.set(timeout=10000);q.add(a>=0,a<=4294967295,b>=0,b<=4294967295,l>=0,l<=65535,s>=0,s<=65535,a*l+b*s>=1<<49)
assert q.check()==z3.unsat
proofs.append({'name':'cost-domain-bound-49bits','query_sha256':sha(q.to_smt2().encode())})
fit=[z3.ULE(spec_fields(x)[0],cap) for x in rows]
s0,s1,s2=scores;f0,f1,f2=fit
zero,one,two,none=[z3.BitVecVal(x,64) for x in range(4)]
expect=z3.If(z3.And(f0,z3.Or(z3.Not(f1),z3.ULE(s0,s1)),z3.Or(z3.Not(f2),z3.ULE(s0,s2))),zero,z3.If(z3.And(f1,z3.Or(z3.Not(f0),z3.ULT(s1,s0)),z3.Or(z3.Not(f2),z3.ULE(s1,s2))),one,z3.If(f2,two,none)))
actual=eval_core('choose_profile',[cap,weights,*rows])
# Scores are bounded by the proven arithmetic domain; include the bound explicitly in order proof.
constraint=z3.And(*[z3.ULT(x,1<<49) for x in scores])
proofs.append(prove('argmin-tie-and-cap',z3.And(constraint,actual!=expect)))
# Fresh native numerical calls, including arbitrary full bit patterns.
f=ctypes.CDLL(str((d/'policy.so').resolve())).choose_profile;f.argtypes=[ctypes.c_uint64]*5;f.restype=ctypes.c_uint64
def reference(cap,w,rows):
 tw=w&65535;sw=(w>>16)&65535
 vals=[((x>>32)*tw+(x&0xffffffff)*sw,i) for i,x in enumerate(rows) if (x&0xffffffff)<=cap]
 return min(vals)[1] if vals else 3
rng=random.Random(202612242130);digest=hashlib.sha256();count=0
for i in range(20000):
 rows=[rng.getrandbits(64) for _ in range(3)]
 c=rng.choice([0,1,(1<<32)-1,M,rng.getrandbits(32),rows[rng.randrange(3)]&0xffffffff])
 w=rng.choice([0,M,rng.getrandbits(64),1,1<<16]);want=reference(c,w,rows)
 got=f(c,w,*rows);assert got==want
 digest.update(json.dumps([c,w,*rows,got]).encode());count+=1
out={'schema':'hepta.audit.context-policy-source-proof.v1','core_sha256':p.sha256,'object_sha256':sha((d/'policy.o').read_bytes()),'actual_native_scalar_calls':count,'digest':digest.hexdigest(),'proofs':proofs,'scope':'detached fixed three-profile ranking only; source/Core proof plus finite native calls, not full machine refinement, NDU proof, or production selection'}
(d/'QUALIFY.json').write_text(json.dumps(out,sort_keys=True,indent=2)+'\n');print(out)
