"""Actual packed binary32 pure source block/dyadic invariant proofs."""
import argparse,gzip,hashlib,json,subprocess,sys
from pathlib import Path
CORE='50fa70272c8f5528172b644b21d3d5630890e451';TREE='7525e5bbc2edd81efe5c127950244954aa06df04'
def pin(b):return {'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
def require(ok,why):
 if not ok:raise ValueError(why)
def main():
 p=argparse.ArgumentParser();p.add_argument('--hepta',type=Path,required=True);p.add_argument('--z3-package',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();core=a.hepta.resolve();sys.path[:0]=[str(core),str(a.z3_package.resolve())]
 import z3 as z
 from hepta.hia_agent_assembly import assemble_program
 from tools.check_hia_agent_schema_sources import _require_source_scope
 git=lambda *x:subprocess.check_output(['git','-C',str(core),*x]);require(git('rev-parse','HEAD').decode().strip()==CORE and git('rev-parse','HEAD^{tree}').decode().strip()==TREE and not git('status','--short'),'exact stock');require(z.get_version_string()=='4.15.4','Z3 version');_require_source_scope()
 src=Path(__file__).with_name('binary32_packed_fma.hepta').read_bytes();checked=assemble_program(src);functions={f['name']:f for f in checked.as_dict()['functions']};B=lambda n:z.BitVecVal(n,64);qs=[]
 def prove(name,expr,dom=None):
  sol=z.Solver();sol.set(timeout=30000);sol.add(z.Not(expr) if dom is None else z.And(dom,z.Not(expr)));r=sol.check();require(r==z.unsat,'actual proof '+name+' '+str(r));qs.append({'name':name,'actual':str(r),'query':pin(sol.to_smt2().encode())});print(name,r,flush=True)
 def block(name,b,args,stop=False):
  f=next(v for v in functions[name]['blocks'] if v['id']==b);require(len(args)==len(f['params']),'block arity');e={p['name']:v for p,v in zip(f['params'],args)};checks=[]
  for n in f['ops']:
   op=n['op'];aa=[e[k] for k in n['args']];out=n['out'];at=n['attrs']
   if op=='call':
    require(stop,'unhandled call');break
   require(len(out)==1,'one result');typ=out[0]['type']
   if op=='const':v=z.BoolVal(at['value']) if typ=='bool' else B(at['value'])
   elif op=='bit.and':v=aa[0]&aa[1]
   elif op=='bit.or':v=aa[0]|aa[1]
   elif op=='bit.xor':v=aa[0]^aa[1]
   elif op=='int.add.wrap':v=aa[0]+aa[1]
   elif op=='int.mul.wrap':v=aa[0]*aa[1]
   elif op=='int.sub.wrap':v=aa[0]-aa[1]
   elif op=='int.shl.checked':checks.append(z.ULT(aa[1],64));v=aa[0]<<aa[1]
   elif op=='int.shr.checked':checks.append(z.ULT(aa[1],64));v=z.LShR(*aa)
   elif op=='compare.eq':v=aa[0]==aa[1]
   elif op=='compare.ne':v=aa[0]!=aa[1]
   elif op=='compare.lt':v=z.ULT(*aa)
   elif op=='compare.le':v=z.ULE(*aa)
   elif op=='compare.gt':v=z.UGT(*aa)
   elif op=='compare.ge':v=z.UGE(*aa)
   elif op=='bool.and':v=z.And(*aa)
   elif op=='bool.or':v=z.Or(*aa)
   elif op=='bool.not':v=z.Not(aa[0])
   elif op=='select':v=z.If(*aa)
   else:raise ValueError(op)
   e[out[0]['name']]=v
  ret=None if f['term']['op']!='ret' or stop else [e[v] for v in f['term']['values']]
  return ret,e,checks,f['term']
 x,d,e,s=z.BitVecs('x d e s',64);st,same=z.Bools('sticky same');q=z.LShR(x,d);lost=(q<<d)!=x
 (v,ls),env,ch,_=block('floor64','narrow',[x,d]);prove('actual_floor64_small',z.And(v==q,ls==lost,*ch),z.ULT(d,64))
 (v,ls),env,ch,_=block('floor64','all_lost',[x]);prove('actual_floor64_large',z.And(v==q,ls==lost),z.UGE(d,64))
 _,env,ch,_=block('normalize32','start',[x]);f=z.Extract(22,0,x);ex=z.Extract(30,23,x);sig=z.ZeroExt(41,f)|z.If(ex==0,B(0),B(1<<23));eff=z.If(ex==0,B(1),z.ZeroExt(56,ex))
 prove('actual_normalize32_initial_exact_fields',z.And(env['sig']==sig,env['offset']==eff+32,*ch),z.ULT(x,0x7f800000))
 _,env,ch,_=block('normalize32','step',[x,e]);prove('actual_normalize_step_doubles_without_overflow',z.And(env['vv']==x<<1,env['ee']==e-1,*ch),z.And(z.UGT(x,0),z.ULT(x,1<<23)))
 # Prove 23 possible leading positions of positive subnormal and exact loop bound.
 prove('subnormal_normalization_terminates_within23',z.UGE(x<<23,1<<23),z.And(z.UGT(x,0),z.ULT(x,1<<23)))
 a0,b0,ae,be=z.BitVecs('sig_a sig_b ae be',64);(win,ep),env,ch,_=block('product_window','start',[a0,b0,ae,be]);p=env['p']
 prove('actual_product_source_exact_low48_operation',p==a0*b0)
 # Multiplication of bounded positive 24-bit significands is exact in
 # 48 bits by elementary integer bound (2^23 <= a,b < 2^24).
 fresh=z.BitVec('exact_product',64);dom=z.And(z.UGE(fresh,1<<46),z.ULT(fresh,1<<48));carry=z.UGE(fresh,1<<47);shift=z.If(carry,B(8),B(9));window=fresh<<shift
 prove('exact_48bit_product_window_no_loss_and_top55',z.And(z.LShR(window,shift)==fresh,z.UGE(window,1<<55),z.ULT(window,1<<56)),dom)
 # Bind actual source output to this window schema for its exact product.
 prove('actual_product_window_selected_shift_exponent',z.And(win==p<<z.If(z.UGE(p,1<<47),B(8),B(9)),ep==ae+be+B(194)+z.If(z.UGE(p,1<<47),B(1),B(0)),*ch))
 big,small=z.BitVecs('big small',64);(res,),env,_,_=block('combine_windows','start',[big,small,st,same]);prove('actual_combination_sum_exact',res==big+small,same);prove('actual_directional_subtraction_floor',res==big-small-z.If(st,B(1),B(0)),z.Not(same))
 prove('normalized_sum_no_u64_overflow',z.UGE(big+small,big),z.And(z.ULT(big,1<<56),z.ULT(small,1<<56)))
 norm=z.BitVec('normalized_small',64);Q=z.LShR(norm,d);haslost=(Q<<d)!=norm;ndom=z.And(z.UGE(norm,1<<55),z.ULT(norm,1<<56),norm&B(255)==0)
 prove('alignment_sticky_requires_distance_at_least8plus1',z.Implies(haslost,z.UGE(d,9)),ndom)
 prove('sticky_smaller_floor_below2pow47',z.ULT(Q,1<<47),z.And(ndom,z.UGE(d,9)))
 prove('sticky_subtraction_at_most_one_left_shift',z.And(z.UGE(big-small-1,1<<54),z.ULT(big-small-1,1<<56)),z.And(z.UGE(big,1<<55),z.ULT(big,1<<56),z.ULT(small,1<<47)))
 _,env,ch,_=block('finish_window','left_shift',[x,e,st,s]);prove('actual_left_shift_normalization',z.And(env['vv']==x<<1,env['left_e']==e-1,*ch),z.ULT(x,1<<55))
 _,env,ch,_=block('finish_window','shift_carry',[x,e,st,s]);prove('actual_carry_floor_and_sticky',z.And(env['q']==z.LShR(x,1),env['st']==z.Or(st,x&B(1)!=0),env['ee']==e+1,*ch))
 frac=z.BitVec('fraction_increment',64);prove('single_sticky_left_shift_unknown_fraction_no_carry_across_29bit_quantum',z.LShR(x+frac,29)==z.LShR(x,29),z.And(x&B(1)==0,z.ULE(frac,1)))
 # Independent additive-bias RNE quotient formula, then encode fields.
 (res,),env,ch,_=block('round32','start',[x,e,s]);r=z.LShR(x+3+(z.LShR(x,3)&1),3);carry=z.UGE(r,1<<24);sig2=z.If(carry,z.LShR(r,1),r);ef=e+z.If(carry,B(1),B(0));raw=z.If(z.UGE(ef,255),B(0x7f800000),z.If(z.UGE(sig2,1<<23),ef<<23,B(0))|(sig2&B((1<<23)-1)))|s
 dom=z.And(z.ULT(x,1<<27),z.UGE(e,1),z.ULE(e,254),z.Or(s==0,s==1<<31))
 prove('actual_round32_RNE_matches_independent_bias_and_encoding',z.And(res==raw,*ch),dom);prove('actual_round32_output_fits_raw32',z.ULE(res,0xffffffff),dom)
 # Actual normal branch and underflow threshold.
 _,en,_,_=block('finish_window','normal',[x,e,s]);prove('actual_overflow_bias_boundary',en['too_large']==z.UGE(e,640))
 _,en,_,_=block('finish_window','pack',[x,e,s],True);prove('actual_encoded_binary32_exponent',en['ef']==e-385,z.And(z.UGE(e,386),z.ULT(e,640)))
 # Special classification and signed zero.
 _,en,_,_=block('fma32','start',[a0,b0,x]);M=B((1<<31)-1);I=B(0x7f800000);S=B(1<<31);am=a0&M;bm=b0&M;cm=x&M;ps=(a0^b0)&S;cs=x&S;invalid=z.Or(z.UGT(am,I),z.UGT(bm,I),z.UGT(cm,I),z.And(z.Or(am==I,bm==I),z.Or(am==0,bm==0)),z.And(z.Or(am==I,bm==I),cm==I,ps!=cs))
 prove('actual_fma32_special_priority',z.And(en['invalid']==invalid,en['ps']==ps,en['cs']==cs))
 (v,),_,_,_=block('fma32','zero_product',[x,ps,cs,st]);prove('actual_signed_zero_product_or_addend',v==z.If(st,z.If(ps==cs,cs,B(0)),x|cs))
 aa,bb,cc=z.BitVecs('packed_a packed_b packed_c',64);_,en,ch,_=block('packed_binary32_fma','start',[aa,bb,cc],True);prove('actual_packed_lane_input_splits',z.And(en['a0']==z.ZeroExt(32,z.Extract(31,0,aa)),en['a1']==z.ZeroExt(32,z.Extract(63,32,aa)),en['b0']==z.ZeroExt(32,z.Extract(31,0,bb)),en['b1']==z.ZeroExt(32,z.Extract(63,32,bb)),en['c0']==z.ZeroExt(32,z.Extract(31,0,cc)),en['c1']==z.ZeroExt(32,z.Extract(63,32,cc)),*ch))
 p0,p1=z.BitVecs('prior_results0 prior_results1',64);packed=p0|(p1<<32);prove('packed_result_no_lane_bleed',z.And(z.Extract(31,0,packed)==z.Extract(31,0,p0),z.Extract(63,32,packed)==z.Extract(31,0,p1)),z.And(z.ULE(p0,0xffffffff),z.ULE(p1,0xffffffff)))
 report={'schema':'hepta.audit.packed-binary32-fma-source.v1','exact_core':CORE,'exact_tree':TREE,'source':pin(src),'verified_core':pin(checked.canonical_bytes),'actual_UNSAT_queries':qs,'mathematical_composition':'Each normalized finite nonzero significand fits 24 bits at top23 and exact product fits 48 bits (positive operands in [2^23,2^24)), hence actual u64 multiply cannot wrap. Common exponent bias512; exact window top55, product shifts8/9 and addend shift32. floor and sticky directional subtraction as in prior FMA64; discarded fraction only at distance>=9, hence at most one left shift with sticky, no crossing 29-bit extraction quantum, one final independent RNE after subnormal jam. Each scalar result <=32 bits, pack disjoint. Source block and mathematical invariant refinements, not a monolithic all-triple IEEE FPA proof.','ordinary_typed_FP32':False,'whole_backend_refinement':False}
 _require_source_scope();require(not git('status','--short'),'stock unchanged');raw=(json.dumps(report,sort_keys=True,indent=2)+'\n').encode();a.output.write_bytes(gzip.compress(raw,mtime=0));print(len(qs),pin(raw),flush=True)
if __name__=='__main__':main()
