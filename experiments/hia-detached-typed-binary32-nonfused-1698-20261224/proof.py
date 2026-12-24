"""Conditional FMA specialization proofs. Not a new proof of all FP32 kernel internals."""
import json,time
from raw import MASK,SIGN,ONE,require,sha

def prove(z,raw_checked):
 out=[];mutants=[];full=[]
 def q(name,test,dom=None):
  s=z.Solver();s.set(timeout=5000)
  if dom is not None:s.add(dom)
  s.add(z.Not(test));v=s.check();require(v==z.unsat,'specialization proof '+name+': '+str(v));out.append({'name':name,'actual':'unsat','smt2_sha256':sha(s.to_smt2().encode())})
 def sat(name,expr):
  s=z.Solver();s.add(expr);require(s.check()==z.sat,'mutant not distinguished');mutants.append({'name':name,'actual':'sat'})
 # Every finite binary32 value can be represented by integer A times 2^-149.
 # Product and addition are compared at quantum 2^-298; +1 is exact 2^149 units.
 A,B=z.Ints('finite_scaled_a finite_scaled_b');unit=1<<149;R=z.Function('deterministic_RNE_at_2minus298',z.IntSort(),z.BoolSort(),z.BitVecSort(32));sa,sb=z.Bools('a_sign b_sign');prod_sign=z.Xor(sa,sb)
 # Exact zero-sign rule for sums: only two matching negative zero inputs produce -0.
 add_z=z.And(A==0,B==0,sa,sb);sub_z=z.And(A==0,B==0,sa,z.Not(sb));mul_z=z.And(z.Or(A==0,B==0),prod_sign)
 q('finite_add_exact_dyadic_and_zero_sign',R(A*unit+B*unit,add_z)==R((A+B)*unit,add_z))
 q('finite_sub_exact_dyadic_and_zero_sign',R(A*unit+(-B)*unit,sub_z)==R((A-B)*unit,sub_z))
 q('finite_mul_exact_dyadic_and_zero_sign',R(A*B+0,mul_z)==R(A*B,mul_z))
 # Class abstraction of exceptional values: 0 finite nonzero, 1 zero, 2 infinity, 3 NaN.
 # Returned markers 0 finite defer-to-exact arithmetic, 1 canonical NaN, 2/3 +/-inf, 4/5 +/-zero.
 a,b,c=z.Ints('a_class b_class c_class');sc=z.Bool('c_sign');dom=z.And(a>=0,a<=3,b>=0,b<=3,c>=0,c<=3)
 def inf(s):return z.If(s,3,2)
 def zero(s):return z.If(s,5,4)
 def fma_special(x,xs,y,ys,t,ts):
  p=z.Xor(xs,ys);pi=z.Or(x==2,y==2);pz=z.Or(x==1,y==1)
  return z.If(z.Or(x==3,y==3,t==3,z.And(pi,pz),z.And(pi,t==2,p!=ts)),1,z.If(pi,inf(p),z.If(t==2,inf(ts),z.If(z.And(pz,t==1),zero(z.And(p,ts)),0))))
 def add_special(x,xs,y,ys):return z.If(z.Or(x==3,y==3,z.And(x==2,y==2,xs!=ys)),1,z.If(x==2,inf(xs),z.If(y==2,inf(ys),z.If(z.And(x==1,y==1),zero(z.And(xs,ys)),0))))
 def mul_special(x,xs,y,ys):
  p=z.Xor(xs,ys);return z.If(z.Or(x==3,y==3,z.And(z.Or(x==2,y==2),z.Or(x==1,y==1))),1,z.If(z.Or(x==2,y==2),inf(p),z.If(z.Or(x==1,y==1),zero(p),0)))
 q('all_special_class_add_and_signed_zero',fma_special(a,sa,0,z.BoolVal(False),b,sb)==add_special(a,sa,b,sb),dom)
 q('all_special_class_sub_and_signed_zero',fma_special(a,sa,0,z.BoolVal(False),b,z.Not(sb))==add_special(a,sa,b,z.Not(sb)),dom)
 q('all_special_class_mul_and_signed_zero',fma_special(a,sa,b,sb,1,prod_sign)==mul_special(a,sa,b,sb),dom)
 sat('incorrect_plus_zero_mul_changes_negative_zero',z.And(dom,a==1,b==0,sa,z.Not(sb),fma_special(a,sa,b,sb,1,z.BoolVal(False))!=mul_special(a,sa,b,sb)))
 # Actual canonical Core wrappers evaluated symbolically using abstract exact scalar FMA.
 U=z.Function('exact_fma_binary32',*[z.BitVecSort(32)]*4);x,y=z.BitVecs('raw_a raw_b',64);m={f['name']:f for f in raw_checked.as_dict()['functions']}
 def lo(v):return z.Extract(31,0,v)
 def hi(v):return z.Extract(63,32,v)
 for packed in (False,True):
  for op in ('add','sub','mul'):
   name=('packed_' if packed else '')+'binary32_'+op+'_bits';f=m[name];blk=f['blocks'][0];env=dict(zip([p['name'] for p in blk['params']],[x,y]));calls=0
   for ins in blk['ops']:
    args=[env[v] for v in ins['args']];k=ins['op'];attrs=ins['attrs'];d=ins['out'][0]['name'];require(ins['out'][0]['type']=='u64','raw helper type')
    if k=='const':v=z.BitVecVal(attrs['value'],64)
    elif k=='bit.and':v=args[0]&args[1]
    elif k=='bit.xor':v=args[0]^args[1]
    elif k=='call':
     require(attrs=={'function':'packed_binary32_fma' if packed else 'fma32'},'exact FMA target');calls+=1
     if not packed:q('actual_'+name+'_all_scalar_FMA_arguments_clean_high32',z.And(*(hi(a)==0 for a in args)))
     v=z.Concat(U(*(hi(a) for a in args)),U(*(lo(a) for a in args))) if packed else z.ZeroExt(32,U(*(lo(a) for a in args)))
    else:raise ValueError('unexpected actual raw op')
    env[d]=v
   require(calls==1 and blk['term']['op']=='ret','single FMA specialization');got=env[blk['term']['values'][0]]
   def want(a,b):
    return U(a,z.BitVecVal(ONE,32),b) if op=='add' else U(a,z.BitVecVal(ONE,32),b^SIGN) if op=='sub' else U(a,b,(a^b)&SIGN)
   # scalar specialization additionally proves high inputs erased before the raw call
   target=z.Concat(want(hi(x),hi(y)),want(lo(x),lo(y))) if packed else z.ZeroExt(32,want(lo(x),lo(y)))
   q('actual_'+name+'_canonical_call_and_lane_routing',got==target)
 # Independent direct floating-theory query: preserve unknown/timeout rather than imply it proved the theorem.
 aa,bb=z.BitVecs('all_fp32_a all_fp32_b',32);fp=z.Float32();av=z.fpBVToFP(aa,fp);bv=z.fpBVToFP(bb,fp);one=z.FPVal(1,fp);rm=z.RNE();zero_v=z.fpBVToFP((aa^bb)&SIGN,fp);canonical=lambda v:z.If(z.fpIsNaN(v),z.BitVecVal(0x7fc00000,32),z.fpToIEEEBV(v))
 for name,got,want in [('add',z.fpFMA(rm,av,one,bv),z.fpAdd(rm,av,bv)),('sub',z.fpFMA(rm,av,one,z.fpNeg(bv)),z.fpSub(rm,av,bv)),('mul',z.fpFMA(rm,av,bv,zero_v),z.fpMul(rm,av,bv))]:
  sol=z.Solver();sol.set(timeout=5000);sol.add(canonical(got)!=canonical(want));res=sol.check();require(res!=z.sat,'all input FP semantic counterexample');full.append({'operation':name,'actual':str(res),'reason_unknown':sol.reason_unknown() if res==z.unknown else None,'solver_timeout_ms':5000,'smt2_sha256':sha(sol.to_smt2().encode())})
 return {'conditional_specialization_UNSAT':out,'SAT_mutants':mutants,'full_FP_theory_queries':full,'scope':'Exact dyadic equality at common quantum and exceptional/signed-zero classes conditional on deterministic RNE/FMA contract; actual canonical wrapper routing with abstract scalar FMA. Underflow/overflow/subnormal results follow identical exact value and rounding. Full solver timeouts not proofs; no all-input prior kernel implementation proof.'}
