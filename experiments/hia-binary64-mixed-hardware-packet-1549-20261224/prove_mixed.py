"""Conditional source selector and exact decoded mixed-FP interface model."""
from decode_mixed import pin,require
def prove(z,checked,decoded):
 B=lambda v:z.BitVecVal(v,64);rs=[]
 def q(name,cond,domain=None):
  s=z.Solver();s.set(timeout=20000);s.add(z.Not(cond) if domain is None else z.And(domain,z.Not(cond)));raw=s.to_smt2();r=s.check();require(str(r)=='unsat','actual '+name+' '+str(r));rs.append({'name':name,'actual':str(r),'query':pin(raw.encode()),'smt2':raw})
 funcs={f['name']:f for f in checked.as_dict()['functions']}
 def eval(fn,args):
  b=funcs[fn]['blocks'][0];env={p['name']:v for p,v in zip(b['params'],args)}
  for n in b['ops']:
   op=n['op'];a=[env[k] for k in n['args']]
   if op=='const':v=B(n['attrs']['value'])
   elif op=='compare.eq':v=a[0]==a[1]
   elif op=='compare.lt':v=z.ULT(*a)
   elif op=='select':v=z.If(*a)
   elif op=='call' and n['attrs']=={'function':'mixed_units'}:v=eval('mixed_units',a)[0]['result']
   else:raise ValueError('unexpected selector source '+op)
   env[n['out'][0]['name']]=v
  return env,b['term']
 target,idx=z.BitVecs('target index',64);n,t=eval('mixed_units',[target]);require(t=={'op':'ret','values':['result']},'exact source count return');want=z.If(target==0,B(124),z.If(target==1,B(27),B(0)))
 q('actual_mixed_count_for_every_u64_target',n['result']==want)
 a,t=eval('mixed_unit',[target,idx]);require(t=={'cond':'good','else':{'args':[],'target':'invalid'},'op':'branch','then':{'args':['target','idx'],'target':'select_target'}},'actual dispatch branch differs')
 q('actual_only_supported_target_and_inrange_unit',a['good']==z.And(z.Or(target==0,target==1),z.ULT(idx,want)))
 invalid=next(b for b in funcs['mixed_unit']['blocks'] if b['id']=='invalid');require(invalid['ops'][0]['attrs']=={'value':(1<<64)-1} and invalid['term']=={'op':'ret','values':['sentinel']},'actual refusal sentinel differs')
 for target_name,info in decoded.items():require(info['flow']==['p=a*b','s=p+c','d=s-a','q=d/b','abs(q)','sqrt(abs(q))','canonical final NaN'] and info['fp_op_count']==5 and info['scope_count']==1,'actual decoded flow differs')
 # The FP sort collapses payload/sign distinctions for NaN; raw bit
 # canonicalization changes only NaN payload/sign. Prove bit transport
 # preserving the mathematical floating value (including signed zeros).
 F=z.Float64();raw=z.BitVec('raw_binary64',64);nan=z.And(z.Extract(62,52,raw)==z.BitVecVal(2047,11),z.Extract(51,0,raw)!=z.BitVecVal(0,52));canon=z.If(z.UGT(raw<<1,B(0xffe0000000000000)),B(0x7ff8000000000000),raw);v=z.fpBVToFP(raw,F)
 q('actual_integer_nan_canonicalizer_exact_for_all_raw_bits',canon==z.If(nan,B(0x7ff8000000000000),raw))
 q('canonicalizing_intermediate_changes_no_abstract_FP_value',z.fpBVToFP(canon,F)==v)
 absraw=z.LShR(raw<<1,1);q('actual_shift_pair_equals_sign_clear_abs',absraw==raw&B(0x7fffffffffffffff))
 q('raw_sign_clear_has_same_abstract_FP_value_as_IEEE_abs',z.fpBVToFP(absraw,F)==z.fpAbs(v))
 # At the decoded instruction interface, any legal NaN result encoding
 # is canonicalized identically and the same deterministic FP operation
 # sees the same abstract operand even when earlier canonicalization
 # is omitted. Separate actual FP operator NaN absorption lemmas.
 x,y=z.FPs('fp_x fp_y',F);rm=z.RNE()
 for name,op in [('mul',z.fpMul),('add',z.fpAdd),('sub',z.fpSub),('div',z.fpDiv)]:
  v2=op(rm,x,y);q('IEEE_'+name+'_NaN_absorbs_any_other_operand',z.fpIsNaN(v2),z.Or(z.fpIsNaN(x),z.fpIsNaN(y)))
 q('IEEE_sqrt_NaN_absorbing',z.fpIsNaN(z.fpSqrt(rm,x)),z.fpIsNaN(x))
 val=z.FP('decoded_final_value',F);enc=z.BitVec('decoded_final_result_encoding',64);actual=z.If(z.UGT(enc<<1,B(0xffe0000000000000)),B(0x7ff8000000000000),enc);reference=z.If(z.fpIsNaN(val),B(0x7ff8000000000000),z.fpToIEEEBV(val));domain=z.And(z.fpBVToFP(enc,F)==val,z.Implies(z.Not(z.fpIsNaN(val)),enc==z.fpToIEEEBV(val)));q('decoded_final_result_nan_canonical_or_exact_ieee_bit_transport',actual==reference,domain)
 return {'actual_UNSAT_queries':rs,'conditional_composition':'Both decoders independently admit literal five-operation dataflow under one private RNE save/restore. Interim raw NaN canonicalization changes no abstract FP value; all deterministic subsequent operations therefore observe the same FP values, including NaN absorption. Integer abs is exact sign clear and maps to FP abs at the abstract interface; final canonical result exactly as prior mixed source. No exception flags or NaN payloads exposed. No full ISA/silicon/runtime proof.'}
