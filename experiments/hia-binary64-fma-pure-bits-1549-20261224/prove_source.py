"""Actual canonical source block refinement proofs, with independent dyadic invariants."""
import argparse,gzip,hashlib,json,re,subprocess,sys
from pathlib import Path
CORE='50fa70272c8f5528172b644b21d3d5630890e451';TREE='7525e5bbc2edd81efe5c127950244954aa06df04';MUL='e35eddd4fd8b995a3e5c1215ae3a1ad88db4ec0c';MP='experiments/hia-binary64-mul-bits-1549-20261224/'
def pin(b):return {'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
def require(ok,why):
 if not ok:raise ValueError(why)
def main():
 p=argparse.ArgumentParser();p.add_argument('--hepta',type=Path,required=True);p.add_argument('--z3-package',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();core=a.hepta.resolve();sys.path[:0]=[str(core),str(a.z3_package.resolve())]
 import z3 as z
 from hepta.hia_agent_assembly import assemble_program
 from tools.check_hia_agent_schema_sources import _require_source_scope
 git=lambda *x:subprocess.check_output(['git','-C',str(core),*x]);require(git('rev-parse','HEAD').decode().strip()==CORE and git('rev-parse','HEAD^{tree}').decode().strip()==TREE and not git('status','--short'),'exact clean stock');require(z.get_version_string()=='4.15.4','Z3 version');_require_source_scope()
 src=Path(__file__).with_name('binary64_fma.hepta').read_bytes();checked=assemble_program(src);functions={f['name']:f for f in checked.as_dict()['functions']}
 prior=git('show',MUL+':'+MP+'binary64_mul.hepta');pr=gzip.decompress(git('show',MUL+':'+MP+'ACTUAL_SOURCE_PROOFS.json.gz'));pj=json.loads(pr);require(pj['source']==pin(prior) and len(pj['actual_UNSAT_queries'])==18 and all(q['actual']=='unsat' for q in pj['actual_UNSAT_queries']),'exact prior mul proof')
 def fn(s,n):return re.search(rb'(?ms)^fn '+n.encode()+rb'\(.*?^end\n',s)[0]
 reused={n:pin(fn(src,n)) for n in ['mul128','shift_jam','round_pack','normalize_sig']};require(all(fn(src,n)==fn(prior,n) for n in reused),'previous source helpers exact')
 B=lambda n:z.BitVecVal(n,64);C=lambda n:z.BitVecVal(n,128);qs=[]
 def prove(name,expr,domain=None):
  solver=z.Solver();solver.set(timeout=30000);solver.add(z.Not(expr) if domain is None else z.And(domain,z.Not(expr)));r=solver.check();require(r==z.unsat,'actual proof '+name+' '+str(r));qs.append({'name':name,'actual':str(r),'query':pin(solver.to_smt2().encode())});print(name,r,flush=True)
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
 h,l,d=z.BitVecs('h l d',64);N=z.Concat(h,l);D=z.ZeroExt(64,d);q=z.LShR(N,D);lost=(q<<D)!=N
 for name,args,dom in [('unchanged',[h,l],d==0),('narrow',[h,l,d],z.And(z.UGT(d,0),z.ULT(d,64))),('wide',[h,l,d],z.And(z.UGE(d,64),z.ULT(d,128))),('all_lost',[h,l],z.UGE(d,128))]:
  (rh,rl,st),e,checks,_=block('pair_floor',name,args);prove('actual_pair_floor_'+name,z.And(z.Concat(rh,rl)==q,st==lost,*checks),dom)
 ae,be=z.BitVecs('ae be',64);(ph,pl,pe),e,checks,_=block('product_window','start',[h,l,ae,be]);pdom=z.And(z.UGE(N,1<<104),z.ULT(N,1<<106));upper=z.UGE(N,1<<105);shift=z.If(upper,C(14),C(15));P=z.Concat(ph,pl)
 prove('actual_full_product_alignment_exact_no_bits_lost',z.And(P==N<<shift,z.LShR(P,shift)==N,z.UGE(P,1<<119),z.ULT(P,1<<120),*checks),pdom)
 prove('actual_full_product_exponent_offset',pe==ae+be+B(1922)+z.If(upper,B(1),B(0)),pdom)
 bh,bl,sh,sl=z.BitVecs('big_hi big_lo small_hi small_lo',64);sticky,same=z.Bools('sticky same');(rh,rl),e,checks,_=block('add_window','start',[bh,bl,sh,sl,sticky,same]);big=z.Concat(bh,bl);small=z.Concat(sh,sl);R=z.Concat(rh,rl)
 prove('actual_pair_add_with_carry',R==big+small,same)
 prove('actual_pair_subtract_with_directional_fraction_floor',R==big-small-z.If(sticky,C(1),C(0)),z.Not(same))
 prove('aligned_sum_never_wraps_128',z.UGE(big+small,big),z.And(z.ULT(big,1<<120),z.ULT(small,1<<120)))
 # Actual window selection (c low zero) and nonnegative exponent delta.
 ce,ps,cs,ch=z.BitVecs('ce ps cs ch',64);_,aenv,_,_=block('align_windows','start',[ph,pl,pe,ps,ch,ce,cs],True);prod=z.Or(z.UGT(pe,ce),z.And(pe==ce,z.UGE(z.Concat(ph,pl),z.Concat(ch,B(0)))))
 prove('actual_window_larger_magnitude_selection',aenv['product_large']==prod)
 prove('actual_window_nonnegative_distance_and_big_sign',z.And(z.UGE(aenv['be'],aenv['se']),aenv['dist']==aenv['be']-aenv['se'],aenv['bs']==z.If(prod,ps,cs)))
 # Domain of any sticky alignment: exact normalized operands have at least
 # fourteen zero low bits. Thus a lost fraction requires d >= 15. Its
 # magnitude is too small for deep cancellation.
 norm=z.BitVec('normalized_small',128);shift64=z.BitVec('distance',64);Q=z.LShR(norm,z.ZeroExt(64,shift64));haslost=(Q<<z.ZeroExt(64,shift64))!=norm
 ndom=z.And(z.UGE(norm,1<<119),z.ULT(norm,1<<120),norm&C((1<<14)-1)==0)
 prove('alignment_sticky_implies_distance_at_least_15',z.Implies(haslost,z.UGE(shift64,15)),ndom)
 # Avoid a monolithic variable-shift range expression: split the bound
 # into exact unsigned exponent categories as in original pair_floor.
 prove('sticky_alignment_smaller_floor_less_than_2pow105',z.ULT(Q,1<<105),z.And(ndom,z.UGE(shift64,15)))
 X,Y=z.BitVecs('large_window aligned_small_floor',128)
 prove('sticky_subtraction_at_most_one_left_normalization',z.And(z.UGE(X-Y-1,1<<118),z.ULT(X-Y-1,1<<120)),z.And(z.UGE(X,1<<119),z.ULT(X,1<<120),z.ULT(Y,1<<105)))
 prove('sticky_result_nonzero',X-Y-1!=0,z.And(z.UGE(X,1<<119),z.ULT(Y,1<<105)))
 # Actual normalization pair shifts preserve exact represented floor.
 ex,sg=z.BitVecs('window_exp window_sign',64);_,env,checks,term=block('finish_window','left_shift',[h,l,ex,sticky,sg]);prove('actual_window_left_normalization_shift_exact',z.And(z.Concat(env['expanded_hi'],env['expanded_lo'])==N<<1,env['newe']==ex-1,*checks),z.ULT(N,1<<119))
 _,env,checks,term=block('finish_window','shift_carry',[h,l,ex,sticky,sg]);prove('actual_window_carry_right_floor_and_sticky',z.And(z.Concat(env['oh'],env['ol'])==z.LShR(N,1),env['sticky_c']==z.Or(sticky,(l&B(1))!=0),env['adjusted']==ex+1,*checks))
 # If sticky and one left shift, unknown floor increment <=1 cannot
 # cross low64 boundary because shifted low bit is even. Jam stays true.
 frac=z.BitVec('possible_fraction_increment',64);evenlo=z.BitVec('even_low',64)
 prove('left_shift_sticky_fraction_cannot_carry_into_high_word',z.UGE(evenlo+frac,evenlo),z.And(evenlo&B(1)==0,z.ULE(frac,1)))
 _,env,_,_=block('finish_window','finalize',[h,l,ex,sticky,sg]);prove('actual_window_final_extended_significand_jam',env['ext']==h|z.If(z.Or(l!=0,sticky),B(1),B(0)))
 prove('actual_window_underflow_boundary',env['under']==z.ULT(ex,3074))
 _,env,_,_=block('finish_window','normal',[h,ex,sg]);prove('actual_window_overflow_boundary',env['too_large']==z.UGE(ex,5120))
 _,env,_,_=block('finish_window','pack',[h,ex,sg],True);prove('actual_window_encoded_normal_exponent',env['ef']==ex-3073,z.And(z.UGE(ex,3074),z.ULT(ex,5120)))
 _,en,_,_=block('binary64_fma_bits','start',[h,l,ex]);S=B(1<<63);M=B((1<<63)-1);I=B(0x7ff0000000000000);am,bm,cm=h&M,l&M,ex&M;ps=(h^l)&S;cs=ex&S;inv=z.Or(z.UGT(am,I),z.UGT(bm,I),z.UGT(cm,I),z.And(z.Or(am==I,bm==I),z.Or(am==0,bm==0)),z.And(z.Or(am==I,bm==I),cm==I,ps!=cs))
 prove('actual_special_priority_all_bitpatterns',z.And(en['invalid']==inv,en['ps']==ps,en['cs']==cs))
 (v,),_,_,_=block('binary64_fma_bits','zero_product',[h,ps,cs,sticky]);prove('actual_zero_product_signed_zero_or_exact_addend',v==z.If(sticky,z.If(ps==cs,cs,B(0)),h|cs))
 # Explicit proof argument ties exact product dyadics to exponent bias.
 report={'schema':'hepta.audit.binary64-fma-source-partition-1549.v1','source':pin(src),'verified_core':pin(checked.canonical_bytes),'exact_core':CORE,'exact_tree':TREE,'reused_exact_functions':reused,'prior_mul_proof':pin(pr),'actual_UNSAT_queries':qs,'composition_argument':'Normalize each nonzero finite input significand to bit52 (prior exact proof), exponent e = unbiased+1087. Exact product 106 bits normalized into bit119 by 14/15 left shift, product exponent common bias4096; c bit52 shifted67, exponent common bias4096. Align smaller by exact floor/remainder. Same-sign integer floor plus positive fraction. Opposite-sign subtract floor and one iff nonzero lost fraction, yielding floor plus positive complementary fraction; no double rounding. For lost fraction, distance>=15; cancellation can normalize at most one left shift; unknown fraction after shift remains below two units, even low word cannot carry into high, sticky exact at final high-word extraction. Deep cancellation only on exact alignment. Normalize by exact shifts; one final prior round_pack RNE after subnormal shift_jam, signed zero and overflow. All prior source helpers unchanged; conditional on stated mathematical invariants, not one monolithic full FPA query or whole ISA proof.','whole_backend_refinement_proved':False}
 _require_source_scope();require(not git('status','--short'),'stock source changed');raw=(json.dumps(report,sort_keys=True,indent=2)+'\n').encode();a.output.write_bytes(gzip.compress(raw,mtime=0));print(len(qs),pin(raw))
if __name__=='__main__':main()
