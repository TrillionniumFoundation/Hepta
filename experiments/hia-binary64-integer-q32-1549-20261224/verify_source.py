#!/usr/bin/env python3
"""Actual canonical source obligations for complementary binary64/integer and Q32 bridges."""
import argparse,gzip,hashlib,json,re,subprocess,sys
from pathlib import Path
CORE='50fa70272c8f5528172b644b21d3d5630890e451';TREE='7525e5bbc2edd81efe5c127950244954aa06df04';SIGN=1<<63;F=(1<<52)-1;MASK=(1<<64)-1
def pin(b):return {'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
def require(ok,why):
 if not ok:raise ValueError(why)
def main():
 p=argparse.ArgumentParser();p.add_argument('--hepta',type=Path,required=True);p.add_argument('--z3-package',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();core=a.hepta.resolve(strict=True);zroot=a.z3_package.resolve(strict=True);out=a.output.absolute();require(not out.exists() and not out.is_relative_to(core),'fresh output');git=lambda *args:subprocess.check_output(['git','-C',str(core),*args]);require(git('rev-parse','HEAD').decode().strip()==CORE and git('rev-parse','HEAD^{tree}').decode().strip()==TREE and not git('status','--short'),'exact clean stock source')
 sys.path[:0]=[str(zroot),str(core)];import z3 as z;require(z.get_version_string()=='4.15.4','exact solver version')
 from hepta.hia_agent_assembly import assemble_program
 from tools.check_hia_agent_schema_sources import _require_source_scope
 _require_source_scope();src=Path(__file__).with_name('binary64_integer_q32.hepta').read_bytes();checked=assemble_program(src);functions={f['name']:f for f in checked.as_dict()['functions']};require(len(functions)==16,'actual function inventory')
 old=git('show','28a9dccc03e08b52e19c42bedc703e229663528f:experiments/hia-binary64-add-sub-bits-1549-20261224/binary64_add_sub.hepta')
 proofraw=gzip.decompress(git('show','28a9dccc03e08b52e19c42bedc703e229663528f:experiments/hia-binary64-add-sub-bits-1549-20261224/ACTUAL_SOURCE_PROOFS_FINAL.json.gz'));prior=json.loads(proofraw)
 require(prior['source']==pin(old) and len(prior['actual_UNSAT_queries'])==21 and all(q['actual']=='unsat' for q in prior['actual_UNSAT_queries']),'prior exact proof differs')
 def fn(b,name):return re.search(rb'(?ms)^fn '+name.encode()+rb'\(.*?^end\n',b)[0]
 reused={name:pin(fn(src,name)) for name in ('shift_jam','round_pack')};require(all(fn(src,name)==fn(old,name) for name in reused),'exact prior helper body differs')
 B=lambda v:z.BitVecVal(v,64);U=lambda v:z.BitVecVal(v,32);rs=[]
 def prove(name,cond,domain=None):
  sl=z.Solver();sl.set(timeout=30000);sl.add(z.Not(cond) if domain is None else z.And(domain,z.Not(cond)));raw=sl.to_smt2();r=sl.check();require(str(r)=='unsat','actual proof '+name+' '+str(r));rs.append({'name':name,'actual':str(r),'query':pin(raw.encode()),'smt2':raw});print(name,r,flush=True)
 def eval_block(fn,block,args,abstract=False):
  b=next(v for v in functions[fn]['blocks'] if v['id']==block);require(len(args)==len(b['params']),'actual params differ');env={p['name']:v for p,v in zip(b['params'],args)};checks=[];calls=[]
  for n in b['ops']:
   op=n['op'];a=[env[x] for x in n['args']];o=n['out'];at=n['attrs']
   if op=='call':
    name=at['function'];calls.append((name,n['args'],[v['name'] for v in o]))
    if name in ('highest_bit','shift_jam'):
     ret,cs,_,_=eval_block(name,'start',a);checks+=cs;vals=ret
    elif abstract:vals=[z.BitVec('abstract_'+v['name'],32 if v['type']=='u32' else 64) for v in o]
    else:raise ValueError('unexpected source call '+name)
   elif op=='const':
    v=at['value'];vals=[z.BoolVal(v) if o[0]['type']=='bool' else U(v) if o[0]['type']=='u32' else B(v)]
   else:
    require(at=={} and len(o)==1,'unexpected attrs/result count')
    if op=='bit.and':v=a[0]&a[1]
    elif op=='bit.or':v=a[0]|a[1]
    elif op=='int.add.wrap':v=a[0]+a[1]
    elif op=='int.sub.wrap':v=a[0]-a[1]
    elif op in ('int.shl.checked','int.shr.checked'):
     checks.append(z.ULT(a[1],64));v=a[0]<<a[1] if op=='int.shl.checked' else z.LShR(a[0],a[1])
    elif op=='compare.lt':v=z.ULT(*a)
    elif op=='compare.le':v=z.ULE(*a)
    elif op=='compare.gt':v=z.UGT(*a)
    elif op=='compare.ge':v=z.UGE(*a)
    elif op=='compare.eq':v=a[0]==a[1]
    elif op=='compare.ne':v=a[0]!=a[1]
    elif op=='bool.and':v=z.And(*a)
    elif op=='bool.or':v=z.Or(*a)
    elif op=='bool.not':v=z.Not(a[0])
    elif op=='select':v=z.If(*a)
    else:raise ValueError('unexpected actual source opcode '+op)
    vals=[v]
   require(len(vals)==len(o),'result arity');env.update(zip([v['name'] for v in o],vals))
  term=b['term'];ret=[env[x] for x in term['values']] if term['op']=='ret' else None
  return ret,checks,env,{'term':term,'calls':calls}
 m=z.BitVec('magnitude',64);(p,),checks,_,_=eval_block('highest_bit','start',[m]);prove('actual_highest_bit_shifts_safe',z.And(*checks))
 prove('actual_nonzero_magnitude_highest_bit_exact',z.And(z.ULE(p,63),z.LShR(m,p)==1),m!=0)
 s,e=z.BitVecs('sign_mask exponent_base',64);dom=z.And(m!=0,z.Or(s==0,s==SIGN),z.Or(e==1023,e==991));_,_,st,t=eval_block('from_magnitude','start',[m,e,s]);require(t['term']['then']['target']=='return_zero' and t['term']['else']['target']=='convert','zero CFG differs');prove('actual_forward_zero_selector',st['is_zero']==(m==0));(zz,),_,_,_=eval_block('from_magnitude','return_zero',[]);prove('actual_integer_zero_maps_positive_binary64_zero',zz==0)
 _,checks,cv,t=eval_block('from_magnitude','convert',[m,e,s],True);require(t['calls']==[('highest_bit',['mag'],['p']),('shift_jam',['mag','right_count'],['contracted']),('round_pack',['ext','exp','sg'],['result'])],'forward source calls differ')
 prove('actual_forward_alignment_shift_counts_safe',z.And(*checks,z.ULE(cv['left_count'],55),z.ULE(cv['right_count'],8)),dom)
 d=z.If(z.UGT(p,55),p-55,B(0));q=z.LShR(m,d);jam=q|z.If((q<<d)==m,B(0),B(1));ind=z.If(z.UGT(p,55),jam,m<<(55-p))
 prove('actual_forward_exact_extended_significand_normalization_and_jam',cv['ext']==ind,dom)
 prove('actual_forward_round_pack_domain_valid',z.And(z.UGE(cv['ext'],1<<55),z.ULT(cv['ext'],1<<56),cv['exp']==p+e,z.UGE(cv['exp'],991),z.ULE(cv['exp'],1086)),dom)
 prove('actual_forward_left_shift_retains_all_integer_bits',z.LShR(cv['expanded'],cv['left_count'])==m,z.And(dom,z.ULE(p,55)))
 bits=z.BitVec('signed_twos_complement_bits',64);_,_,sg,t=eval_block('from_signed_bits','start',[bits,e],True);require(t['calls']==[('from_magnitude',['mag','base','sign'],['result'])],'signed call differs')
 prove('actual_signed_input_exact_twos_complement_magnitude_and_sign',z.And(sg['sign']==bits&B(SIGN),sg['mag']==z.If(z.Extract(63,63,bits)==1,-bits,bits)))
 scale=z.BitVec('fixed_scale',64);sm=z.Bool('signed_mode');(status,result),checks,r,t=eval_block('convert_pair','start',[bits,scale,sm]);sd=z.Or(scale==0,scale==32)
 prove('all_reverse_checked_shift_counts_safe',z.And(*checks,z.UGE(r['right_count'],1),z.ULE(r['right_count'],53),z.ULE(r['left_count'],11)),sd)
 ex=z.ZeroExt(53,z.Extract(62,52,bits));frac=z.ZeroExt(12,z.Extract(51,0,bits));sgn=z.Extract(63,63,bits)==1;sig=frac|B(1<<52);low=1022-scale;mid=1075-scale;high=1086-scale;right=z.And(z.UGE(ex,low),z.ULT(ex,mid));left=z.And(z.UGE(ex,mid),z.ULE(ex,high));rd=z.If(right,mid-ex,B(1));ld=z.If(left,ex-mid,B(0));iq=z.LShR(sig,rd);bias=(B(1)<<(rd-1))-1+(iq&B(1));rounded=z.LShR(sig+bias,rd);mag=z.If(left,sig<<ld,z.If(right,rounded,B(0)))
 prove('actual_reverse_exponent_partition_and_scale_exact',z.And(r['exp']==ex,r['frac']==frac,r['sig']==sig,r['negative']==sgn,r['right_domain']==right,r['left_domain']==left),sd)
 prove('actual_reverse_RNE_quantization_independent_additive_bias',r['mag']==mag,sd)
 prove('actual_reverse_left_domain_exact_no_significand_overflow',z.LShR(r['larger_mag'],r['left_count'])==sig,z.And(sd,left))
 limit=z.If(sm,z.If(sgn,B(SIGN),B(SIGN-1)),B(MASK));out_of_range=z.Or(z.UGT(ex,high),z.UGT(mag,limit),z.And(z.Not(sm),sgn,mag!=0));expected_status=z.If(ex==2047,z.If(frac==0,U(2),U(1)),z.If(out_of_range,U(3),U(0)))
 prove('actual_reverse_nan_infinity_range_priority_and_signed_unsigned_limits',status==expected_status,sd)
 expected_result=z.If(status==0,z.If(z.And(sm,sgn),-r['mag'],r['mag']),B(0));prove('actual_reverse_exact_result_bits_or_zero_on_any_refusal_compositional',result==expected_result,sd)
 prove('actual_reverse_below_half_including_subnormal_rounds_zero',z.And(status==0,result==0),z.And(sd,z.ULT(ex,low)))
 prove('actual_negative_unsigned_accepted_only_if_rounded_magnitude_zero',z.Implies(status==0,z.And(mag==0,result==0)),z.And(sd,z.Not(sm),sgn))
 # Literal bounds for signed min / unsigned max and Q32 scaling.
 for ss in (0,32):
  require(1022-ss>=990 and 1075-ss-(1022-ss)==53 and (1086-ss)-(1075-ss)==11,'exact mathematical threshold arithmetic')
  require(-1074+ss<-1,'subnormal scale bound')
  for signed,signval in ((False,0),(True,0),(True,SIGN)):
   boundary=(1086-ss)<<52|signval;(st0,rv),_,_,_=eval_block('convert_pair','start',[B(boundary),B(ss),z.BoolVal(signed)]);want_status=3 if signed and not signval else 0;want_value=0 if want_status else SIGN
   prove('literal_limit_scale_'+str(ss)+'_signed_'+str(signed)+'_sign_'+str(bool(signval)),z.And(st0==want_status,rv==B(want_value)))
 # Actual all wrapper parameter constants and return arity, no public
 # typed FP assumption. Existing unscaled signed reverse API untouched.
 forward={'u64_to_binary64_bits':(False,1023),'i64_bits_to_binary64_bits':(True,1023),'u64_q32_to_binary64_bits':(False,991),'i64_q32_to_binary64_bits':(True,991)}
 reverse={'binary64_rne_u64_status':(False,0,'status'),'binary64_rne_u64_value':(False,0,'value'),'binary64_rne_u64_q32_status':(False,32,'status'),'binary64_rne_u64_q32_value':(False,32,'value'),'binary64_rne_i64_q32_status':(True,32,'status'),'binary64_rne_i64_q32_bits':(True,32,'value')}
 for name,(signed,base) in forward.items():
  _,_,w,t=eval_block(name,'start',[bits],True);require(w['base'].as_long()==base and t['calls']==[('from_signed_bits' if signed else 'from_magnitude',['x','base'] if signed else ['x','base','zero'],['result'])] and t['term']=={'op':'ret','values':['result']},'actual forward wrapper differs '+name)
 for name,(signed,ss,ret) in reverse.items():
  # Abstract call result types are freshly declared; actual constants/flow.
  _,_,w,t=eval_block(name,'start',[bits],True);require(w['scale'].as_long()==ss and z.is_true(w['signed_mode'])==signed and t['calls']==[('convert_pair',['bits','scale','signed_mode'],['status','value'])] and t['term']=={'op':'ret','values':[ret]},'actual reverse wrapper differs '+name)
 report={'schema':'hepta.audit.binary64-integer-q32-source-obligations-1549.v1','exact_core':CORE,'source':pin(src),'verified_core':pin(checked.canonical_bytes),'actual_UNSAT_queries':rs,'exact_reused_prior_bodies':reused,'exact_prior_proof':pin(proofraw),'forward_argument':'For positive magnitude m, p=floor(log2(m)), exact scale x=m*2^-scale. Extended significand = exact align left to bit55 or jam right to bit55. Effective encoded field p+1023-scale. One RNE via existing exact-domain round_pack; zero returns positive zero. Signed input magnitude is twos-complement negation modulo2^64, including i64 min.','reverse_argument':'Normal finite value sig*2^(encoded_exponent-1075+scale). Right domain shift1..53 with exact quotient/remainder RNE; left domain shift0..11 exact u64. Below threshold magnitude<0.5, including all subnormals; above max exponent exceeds u64. Apply exact signed/unsigned range after RNE (negative unsigned round0 allowed), original NaN/Inf status priority. No finite arithmetic wrap in admitted magnitude.','initial_monolithic_result_query':'solver timeout unknown at 30s; final output selection is separately proved using actual previously proved exact magnitude/status, then composition; no unknown claimed UNSAT','whole_ISA_or_backend_proof':False}
 _require_source_scope();raw=json.dumps(report,sort_keys=True,indent=2).encode()+b'\n';out.write_bytes(gzip.compress(raw,compresslevel=9,mtime=0));print(len(rs),pin(raw),pin(out.read_bytes()),flush=True)
if __name__=='__main__':main()
