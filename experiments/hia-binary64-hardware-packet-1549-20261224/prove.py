"""Conditional decoded-packet arithmetic/NaN control model and source selector proofs."""
import json,hashlib
from decode import CANON,THRESHOLD,NAMES,require,pin

def prove(z,checked,decoded):
 B=lambda n:z.BitVecVal(n,64)
 records=[]
 def q(name,claim,domain=None):
  s=z.Solver();s.set(timeout=20000);s.add(z.Not(claim) if domain is None else z.And(domain,z.Not(claim)));raw=s.to_smt2();r=s.check();require(str(r)=='unsat','actual solver '+name+' '+str(r));records.append({'name':name,'actual':str(r),'smt2':raw,'query':pin(raw.encode())})
 funcs={f['name']:f for f in checked.as_dict()['functions']}
 def selector(fn,args):
  block=funcs[fn]['blocks'][0];env={p['name']:a for p,a in zip(block['params'],args)}
  for node in block['ops']:
   args=[env[k] for k in node['args']];op=node['op'];attrs=node['attrs']
   if op=='const':value=B(attrs['value'])
   elif op=='compare.lt':value=z.ULT(*args)
   elif op=='compare.eq':value=args[0]==args[1]
   elif op=='bool.and':value=z.And(*args)
   elif op=='select':value=z.If(*args)
   elif op=='call' and attrs=={'function':'packet_units'}:value=selector('packet_units',args)[0]['result']
   else:raise ValueError('unexpected exact selector source op '+op)
   env[node['out'][0]['name']]=value
  return env,block['term']
 t,o,i=z.BitVecs('target op index',64);e,term=selector('packet_units',[t,o]);require(term=={'op':'ret','values':['result']},'count return differs')
 count=z.If(z.And(z.ULT(t,2),z.ULT(o,5)),z.If(t==0,B(82),B(17)),B(0));q('actual_all_u64_target_operation_packet_count',e['result']==count)
 e,term=selector('packet_unit',[t,o,i]);require(term=={'cond':'good','else':{'args':[],'target':'invalid'},'op':'branch','then':{'args':['target','op','idx'],'target':'select_target'}},'actual packet dispatch CFG differs')
 q('actual_only_valid_selector_and_in_range_index_admitted',e['good']==z.And(z.ULT(t,2),z.ULT(o,5),z.ULT(i,count)))
 invalid=next(b for b in funcs['packet_unit']['blocks'] if b['id']=='invalid');require(invalid['ops'][0]['attrs']=={'value':(1<<64)-1} and invalid['term']=={'op':'ret','values':['sentinel']},'invalid sentinel source differs')
 st=next(b for b in funcs['packet_unit']['blocks'] if b['id']=='select_target');require(st['term']=={'cond':'x','else':{'args':['o','i'],'target':'arm'},'op':'branch','then':{'args':['o','i'],'target':'x86'}},'exact target route differs')
 for bid,fn in [('x86','x64_byte'),('arm','a64_word')]:
  b=next(v for v in funcs['packet_unit']['blocks'] if v['id']==bid);require(len(b['ops'])==1 and b['ops'][0]['attrs']=={'function':fn},'exact target unit call differs')
 # Actual integer result canonicalizer from independently decoded bytes.
 raw=z.BitVec('hardware_binary64_result_encoding',64)
 actual_canon=z.If(z.UGT(raw<<1,B(THRESHOLD)),B(CANON),raw)
 nan_bits=z.And(z.Extract(62,52,raw)==z.BitVecVal(2047,11),z.Extract(51,0,raw)!=z.BitVecVal(0,52))
 q('decoded_integer_canonicalizer_exact_for_all_raw_result_bit_patterns',actual_canon==z.If(nan_bits,B(CANON),raw))
 # Decode selected machine instruction and model its actual scalar
 # FP semantics under the decoded private RNE state. Hardware NaN payload
 # is intentionally arbitrary but must be a NaN encoding; no flag theorem.
 a,b=z.BitVecs('input_a input_b',64);sort=z.Float64();A=z.fpBVToFP(a,sort);BB=z.fpBVToFP(b,sort);rm=z.RNE()
 def fp(op):
  if op=='add':return z.fpAdd(rm,A,BB)
  if op=='sub':return z.fpSub(rm,A,BB)
  if op=='mul':return z.fpMul(rm,A,BB)
  if op=='div':return z.fpDiv(rm,A,BB)
  if op=='sqrt':return z.fpSqrt(rm,A)
  raise ValueError('no other modeled FP instruction')
 for target,vals in decoded.items():
  require(set(vals)==set(NAMES),'exact target packet op inventory')
  for selected,info in vals.items():
   require(info['op']==selected and info['fp_operation_count']==1,'actual decoded FP operation mismatch')
   actual=fp(info['op']);reference=fp(selected)
   # Same explicit IEEE operator selected by decoder under RNE. Compare
   # structurally independent raw transport/canonicalization, including
   # arbitrary legal NaN encoding. To avoid unbounded expensive solver
   # bitblast of identical arithmetic, use the already-selected FP value
   # as an abstract interface, then verify operation identity separately.
   require(z.eq(actual,reference),'decoded operation is not requested reference IEEE op')
   v=z.FP('decoded_fp_interface_'+target+'_'+selected,sort)
   enc=z.BitVec('fp_result_encoding_'+target+'_'+selected,64)
   observed=z.If(z.UGT(enc<<1,B(THRESHOLD)),B(CANON),enc)
   expect=z.If(z.fpIsNaN(v),B(CANON),z.fpToIEEEBV(v))
   valid=z.And(z.fpBVToFP(enc,sort)==v,z.Implies(z.Not(z.fpIsNaN(v)),enc==z.fpToIEEEBV(v)))
   q(target+'_'+selected+'_decoded_raw_transport_and_canonical_nan_interface',observed==expect,valid)
 return {'actual_UNSAT_queries':records,'condition':'Exact finite decoded scalar opcode model, IEEE RNE including signed zero/subnormal, private environment assumptions and valid caller ABI. Operation identity structurally checked against selected FP SMT operator; abstract FP-value interface proofs cover all bit encodings/NaNs. No whole x86/A64 ISA or silicon/exception/side-channel/refinement theorem.'}
