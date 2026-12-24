"""Evaluate the exact untouched prior canonical HIA source's status formula,
then prove its equivalence to selected raw classification/thresholds.
"""
import ast,gzip,json
from decode import pin,require
def prove_ranges(z,core,git,report,assemble_program):
 require(z.get_version_string()=='4.15.4','exact solver version')
 prior='a8b1b033f61a272cf51491cd2fec29ad4de48bb1';prefix='experiments/hia-binary64-integer-q32-1549-20261224/'
 src=git(core,'show',prior+':'+prefix+'binary64_integer_q32.hepta');checked=assemble_program(src);require(pin(src)==report['actual_source'] and pin(checked.canonical_bytes)==report['actual_verified_core'],'exact previous pure source')
 previous=git(core,'show',prior+':'+prefix+'verify_source.py');proof=gzip.decompress(git(core,'show',prior+':'+prefix+'ACTUAL_SOURCE_PROOFS.json.gz'));pj=json.loads(proof);require(pj['source']==pin(src) and pj['verified_core']==pin(checked.canonical_bytes) and len(pj['actual_UNSAT_queries'])==23 and all(x['actual']=='unsat' for x in pj['actual_UNSAT_queries']),'exact prior source proof identity')
 node=next(x for n in ast.parse(previous).body if isinstance(n,ast.FunctionDef) and n.name=='main' for x in n.body if isinstance(x,ast.FunctionDef) and x.name=='eval_block')
 B=lambda n:z.BitVecVal(n,64);U=lambda n:z.BitVecVal(n,32)
 ns={'z':z,'B':B,'U':U,'require':require,'functions':{f['name']:f for f in checked.as_dict()['functions']}}
 exec(compile(ast.Module(body=[node],type_ignores=[]),'prior_canonical_source_eval_block','exec'),ns)
 bits=z.BitVec('input_bits',64);sgn=z.Extract(63,63,bits)==1;mag=bits&B((1<<63)-1);ex=z.LShR(mag,52);out=[]
 def prove(name,p,domain=None):
  sl=z.Solver();sl.set(timeout=30000);sl.add(z.Not(p) if domain is None else z.And(domain,z.Not(p)));r=sl.check();require(r==z.unsat,'actual solver '+name+' '+str(r));out.append({'name':name,'actual':str(r),'query':pin(sl.to_smt2().encode())});print(name,r,flush=True)
 for signed,scale,name in [(False,0,'u64'),(False,32,'u64_q32'),(True,32,'i64_q32')]:
  (st,val),checks,r,_=ns['eval_block']('convert_pair','start',[bits,B(scale),z.BoolVal(signed)])
  pos=(1086 if signed else 1087)-scale;neg=(1086 if signed else 1022)-scale;posb=B(pos<<52);negb=B(neg<<52);inf=B(0x7ff0000000000000)
  wanted=z.If(z.UGT(mag,inf),U(1),z.If(mag==inf,U(2),z.If(z.If(sgn,z.UGT(mag,negb),z.UGE(mag,posb)),U(3),U(0))))
  # Partition to avoid difficult combined bit-vector solver query, and preserve
  # each distinct original exponent rounding/range decision.
  prove(name+'_special_priority',st==wanted,ex==2047)
  prove(name+'_below_half',z.And(st==wanted,val==0),z.ULT(ex,1022-scale))
  prove(name+'_right_round_domain_status',st==wanted,z.And(z.UGE(ex,1022-scale),z.ULT(ex,1075-scale)))
  prove(name+'_left_shift_domain_status',st==wanted,z.And(z.UGE(ex,1075-scale),z.ULE(ex,1086-scale)))
  prove(name+'_oversized_exponent_status',st==wanted,z.And(z.UGT(ex,1086-scale),z.ULT(ex,2047)))
  prove(name+'_all_refusal_values_zero',z.Implies(st!=0,val==0))
  if not signed:prove(name+'_all_accepted_negative_values_zero',z.Implies(z.And(sgn,st==0),val==0))
  if not signed:
   midpoint=B((1086-scale)<<52);prove(name+'_high_half_accepted_exact_integral',z.And(r['left_domain'],z.UGE(r['left_count'],10),z.UGE(r['mag'],1<<63),z.ULT(r['mag']-B(1<<63),1<<63)),z.And(z.Not(sgn),z.UGE(mag,midpoint),z.ULT(mag,posb)))
  else:prove(name+'_negative_limit_inclusive_exact',z.And(st==0,val==B(1<<63)),bits==B((1<<63)|((1086-scale)<<52)))
 return {'exact_prior_source':pin(src),'exact_prior_23_proofs':pin(proof),'fresh_partitioned_UNSAT':out}
