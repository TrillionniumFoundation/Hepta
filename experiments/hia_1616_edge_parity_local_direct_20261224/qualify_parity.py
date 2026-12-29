"""Exact original scalar loop and independent all-u64 parity-invariant proof."""
import hashlib,json,sys,random
from pathlib import Path
import z3
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program import execute_program
from select_stock import selection
def sha(b):return hashlib.sha256(b).hexdigest()
def wire(x):return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def source(name,body):return ('hia-asm.v1 hepta.hia.program.v8 '+name+'\nexports(edge_swap)\n'+body).encode()
def main():
 repo=Path(sys.argv[1]);out=Path(sys.argv[2]);out.mkdir()
 raw,core,orig,_=selection(repo);assert sha(raw)=='33522e8849ad2ebf64f25d3c1b3edb89a76e8cba69cf1c7dde005fd561296111'
 text=raw.decode();body='fn edge_swap'+text.split('fn edge_swap',1)[1];original=source('edge_original',body)
 select=source('edge_parity_select','''fn edge_swap(a:u64,b:u64,n:u64) -> (u64) effects() entry(entry)
block entry(a:u64,b:u64,n:u64)
  one:u64 = const() {"value":1}
  odd:u64 = bit.and(n,one)
  zero:u64 = const() {"value":0}
  swapped:bool = compare.ne(odd,zero)
  left:u64 = select(swapped,b,a)
  right:u64 = select(swapped,a,b)
  factor:u64 = const() {"value":1000}
  hi:u64 = int.mul.wrap(left,factor)
  answer:u64 = int.add.wrap(hi,right)
  ret(answer)
end
''')
 branch=source('edge_parity_branch','''fn edge_swap(a:u64,b:u64,n:u64) -> (u64) effects() entry(entry)
block entry(a:u64,b:u64,n:u64)
  one:u64 = const() {"value":1}
  odd:u64 = bit.and(n,one)
  zero:u64 = const() {"value":0}
  swapped:bool = compare.ne(odd,zero)
  branch swapped done(b,a) done(a,b)
block done(left:u64,right:u64)
  factor:u64 = const() {"value":1000}
  hi:u64 = int.mul.wrap(left,factor)
  answer:u64 = int.add.wrap(hi,right)
  ret(answer)
end
''')
 cores={};rows={}
 for label,raw in [('original',original),('parity_select',select),('parity_branch',branch)]:
  c=assemble_program(raw);f=c.as_dict()['functions'][0];assert f['name']=='edge_swap' and f['returns']==['u64'] and [x['type'] for x in f['params']]==['u64']*3 and not f['effects']
  if label=='original':assert f==next(f for f in core.as_dict()['functions'] if f['name']=='edge_swap')
  (out/(label+'.hepta')).write_bytes(raw);cores[label]=c
  rows[label]={'source_sha256':sha(raw),'core_sha256':c.sha256,'blocks':len(f['blocks']),'operations':sum(len(b['ops']) for b in f['blocks']),'exact_u64_signature':True}
 # Exact mathematical invariant of original loop: k elapsed iterations, n original unsigned count,
 # 0<=k<=n, left=n-k, pair orientation parity(k). Finite unsigned induction, then same mod2^64 expression.
 ctx=z3.Context();a,b,n,k,x,y,l=[z3.BitVec(v,64,ctx=ctx) for v in 'abnkxyl'];bv=lambda z:z3.BitVecVal(z,64,ctx=ctx)
 odd=lambda q:(q&bv(1))!=bv(0)
 ix=lambda q:z3.If(odd(q),b,a);iy=lambda q:z3.If(odd(q),a,b)
 inv=z3.And(z3.ULE(k,n),l==n-k,x==ix(k),y==iy(k));step=k+bv(1)
 nextinv=z3.And(z3.ULE(step,n),l-bv(1)==n-step,y==ix(step),x==iy(step))
 base=z3.And(z3.ULE(bv(0),n),n==n-bv(0),a==ix(bv(0)),b==iy(bv(0)))
 old=x*bv(1000)+y;new=ix(n)*bv(1000)+iy(n)
 wrong=z3.If((n&bv(2))!=bv(0),b,a)*bv(1000)+z3.If((n&bv(2))!=bv(0),a,b)
 queries=[('base',z3.Not(base),'unsat'),('nonzero_implies_strict_iteration_bound',z3.And(inv,l!=bv(0),z3.Not(z3.ULT(k,n))),'unsat'),('step_no_wrap',z3.And(inv,l!=bv(0),z3.Or(step==bv(0),z3.Not(z3.ULT(l-bv(1),l)))),'unsat'),('inductive_step',z3.And(inv,l!=bv(0),z3.Not(nextinv)),'unsat'),('terminal_k_equals_n',z3.And(inv,l==bv(0),k!=n),'unsat'),('terminal_result_equivalence',z3.And(inv,l==bv(0),old!=new),'unsat'),('wrong_mask_counterexample_explicit_witness',z3.And(a==bv(1),b==bv(2),n==bv(1),new!=wrong),'sat')]
 proof=[]
 for name,q,want in queries:
  s=z3.Solver(ctx=ctx);s.set(timeout=5000);s.add(q);text=s.to_smt2();actual=str(s.check());assert actual==want,(name,actual)
  (out/(name+'.smt2')).write_text(text);proof.append({'name':name,'expected':want,'actual':actual,'smt_sha256':sha(text.encode())})
 rng=random.Random(1616);mask=(1<<64)-1
 def oracle(a,b,n):return (((b if n&1 else a)*1000)+(a if n&1 else b))&mask
 cases=[(a,b,n) for a in (0,1,mask,1<<63) for b in (0,1,mask,1<<63) for n in (0,1,2,3,63,64,127,128,1024)]
 cases +=[(rng.getrandbits(64),rng.getrandbits(64),rng.randrange(129)) for _ in range(128)]
 large=[(rng.getrandbits(64),rng.getrandbits(64),n) for n in (1<<63,(1<<63)+1,mask-1,mask) for _ in range(64)]
 checks={}
 for label,c in cores.items():
  inputs=cases+(large if label!='original' else [])
  for a,b,n in inputs:assert execute_program(c,'edge_swap',[a,b,n])['result']==oracle(a,b,n)
  checks[label]=len(inputs)
 result={'source_stock_sha256':'33522e8849ad2ebf64f25d3c1b3edb89a76e8cba69cf1c7dde005fd561296111','source_candidate_rows':rows,'SMT_obligations':proof,'solver_version':z3.get_version_string(),'bounded_actual_host_VM_observations':checks,'original_loop_extreme_counts_not_executed':True,'mathematical_induction_scope':'unsigned finite k<=n; left=n-k; swap parity; n decreases to zero; output wrapping arithmetic; not whole machine refinement','native_execution_observed':False,'whole_machine_proved':False}
 (out/'qualification.json').write_bytes(wire(result));print(json.dumps(result,sort_keys=True))
if __name__=='__main__':main()
