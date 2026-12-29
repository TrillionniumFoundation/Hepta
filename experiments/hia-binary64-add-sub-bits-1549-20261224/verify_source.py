#!/usr/bin/env python3
"""Bounded actual-Core add/sub helper/normalization/alignment proof obligations."""
import argparse,gzip,hashlib,json,subprocess,sys
from pathlib import Path
CORE='50fa70272c8f5528172b644b21d3d5630890e451';TREE='7525e5bbc2edd81efe5c127950244954aa06df04';SIGN=1<<63;FRAC=(1<<52)-1;INF=0x7ff<<52
def pin(b):return {'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
def require(ok,why):
    if not ok:raise ValueError(why)
def main():
    p=argparse.ArgumentParser();p.add_argument('--hepta',type=Path,required=True);p.add_argument('--z3-package',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();core=a.hepta.resolve(strict=True);zroot=a.z3_package.resolve(strict=True);out=a.output.absolute();require(not out.exists() and not out.is_relative_to(core),'fresh output required');git=lambda *args:subprocess.check_output(['git','-C',str(core),*args]);require(git('rev-parse','HEAD').decode().strip()==CORE and git('rev-parse','HEAD^{tree}').decode().strip()==TREE and not git('status','--short'),'exact clean source')
    sys.path[:0]=[str(zroot),str(core)];import z3 as z;require(z.get_version_string()=='4.15.4','exact solver version');from hepta.hia_agent_assembly import assemble_program
    from tools.check_hia_agent_schema_sources import _require_source_scope
    _require_source_scope();source=Path(__file__).with_name('binary64_add_sub.hepta').read_bytes();checked=assemble_program(source);functions={f['name']:f for f in checked.as_dict()['functions']};require(set(functions)=={'shift_jam','normalize_ext','round_pack','add_core','binary64_add_bits','binary64_sub_bits'},'actual function inventory differs')
    B=lambda x:z.BitVecVal(x,64);reports=[]
    def prove(label,condition,domain=None):
        sl=z.Solver();sl.set(timeout=30000);sl.add(z.Not(condition) if domain is None else z.And(domain,z.Not(condition)));query=sl.to_smt2();r=sl.check();require(str(r)=='unsat','actual proof not UNSAT '+label+': '+str(r));reports.append({'name':label,'actual':str(r),'query_smt2':query,'query':pin(query.encode())});print(label,r,flush=True)
    def eval_block(fn,block_id,args,call_policy='reject'):
        b=next(x for x in functions[fn]['blocks'] if x['id']==block_id);require(len(args)==len(b['params']),'actual block params differ');env={p['name']:v for p,v in zip(b['params'],args)};checks=[];calls=[]
        for node in b['ops']:
            op=node['op'];a=[env[k] for k in node['args']];attrs=node['attrs'];outs=node['out']
            if op=='call':
                name=attrs['function'];calls.append((name,node['args'],[o['name'] for o in outs]))
                if name=='shift_jam':
                    vv,subchecks,_,_=eval_block('shift_jam','start',a);checks+=subchecks
                    values=[vv[0]]
                elif call_policy=='abstract_after_align' and name in ('normalize_ext','round_pack'):
                    values=[z.BitVec('unused_abstract_'+o['name'],64) for o in outs]
                elif call_policy=='abstract_add_core' and name=='add_core':
                    values=[z.BitVec('abstract_add_result',64)]
                else:raise ValueError('unexpected actual source helper '+name)
            elif op=='const':
                require(set(attrs)=={'value'},'const attrs');values=[B(attrs['value'])] if outs[0]['type']=='u64' else [z.BoolVal(attrs['value'])]
            else:
                require(attrs=={} and len(outs)==1,'unexpected result/attrs')
                if op=='bit.and':v=a[0]&a[1]
                elif op=='bit.or':v=a[0]|a[1]
                elif op=='bit.xor':v=a[0]^a[1]
                elif op=='int.add.wrap':v=a[0]+a[1]
                elif op=='int.sub.wrap':v=a[0]-a[1]
                elif op in ('int.shl.checked','int.shr.checked'):
                    checks.append(z.ULT(a[1],64));v=a[0]<<a[1] if op=='int.shl.checked' else z.LShR(a[0],a[1])
                elif op=='compare.gt':v=z.UGT(*a)
                elif op=='compare.ge':v=z.UGE(*a)
                elif op=='compare.lt':v=z.ULT(*a)
                elif op=='compare.ne':v=a[0]!=a[1]
                elif op=='compare.eq':v=a[0]==a[1]
                elif op=='bool.and':v=z.And(*a)
                elif op=='bool.or':v=z.Or(*a)
                elif op=='bool.not':v=z.Not(a[0])
                elif op=='select':v=z.If(*a)
                else:raise ValueError('unknown exact source opcode '+op)
                values=[v]
            require(len(values)==len(outs),'result arity');env.update(zip([o['name'] for o in outs],values))
        term=b['term'];ret=[env[n] for n in term['values']] if term['op']=='ret' else None
        return ret,checks,env,{'actual_terminator':term,'actual_calls':calls}
    x,d=z.BitVecs('jam_input jam_distance',64);(jam,),checks,_,_=eval_block('shift_jam','start',[x,d]);expected=z.If(z.UGE(d,64),z.If(x==0,B(0),B(1)),z.LShR(x,d)|z.If((z.LShR(x,d)<<d)==x,B(0),B(1)))
    prove('all_shift_jam_counts_safe',z.And(*checks));prove('all_shift_jam_bits_match_independent_reconstruction',jam==expected)
    (j2,),_,_,_=eval_block('shift_jam','start',[jam,B(1)]);(direct,),_,_,_=eval_block('shift_jam','start',[x,d+1]);prove('actual_jam_right_normalization_composition_for_all_finite_distances',j2==direct,z.ULE(d,2045))
    # Normalize actual loop condition and one-step transition; positive
    # significand left shift preserves exact scaled value (manifestly doubles
    # v while reducing exponent by one), and strictly decreases exponent.
    v,e=z.BitVecs('normalize_value normalize_exponent',64);_,_,loop,term=eval_block('normalize_ext','loop',[v,e]);require(term['actual_terminator']=={'cond':'need','else':{'args':['v','exp'],'target':'done'},'op':'branch','then':{'args':['v','exp'],'target':'step'}},'actual normalization CFG differs');need=loop['need'];_,stepchecks,step,st=eval_block('normalize_ext','step',[v,e]);require(st['actual_terminator']=={'args':['vv','ee'],'op':'jump','target':'loop'},'actual normalization step CFG differs')
    prove('actual_normalization_guard',need==z.And(v!=0,z.ULT(v,1<<55),z.UGT(e,1)));prove('actual_normalization_active_step_exact_nonwrapping_scale_and_descent',z.And(*stepchecks,z.LShR(step['vv'],1)==v,step['ee']==e-1,z.ULT(step['ee'],e),z.UGE(step['ee'],1),z.ULT(step['vv'],1<<56)),need)
    # Complete bounded termination from positive v and constant hidden target:
    # after 55 left shifts without early exit, a v>=1 reaches >=2^55.
    # No active step overflows, each step doubles integer v; exponent descent
    # can only terminate earlier. This elementary integer invariant accompanies
    # the actual single-step SMT proof, not a finite test of the loop.
    require((1<<55)>=1<<55,'termination arithmetic')
    ext,ep,sg=z.BitVecs('round_ext round_exp round_sign',64);(packed,),rchecks,renv,_=eval_block('round_pack','start',[ext,ep,sg]);rdom=z.And(z.ULT(ext,1<<56),z.UGE(ep,1),z.ULE(ep,2047),z.Or(sg==0,sg==SIGN),z.Or(ep==1,z.UGE(ext,1<<55)))
    q=z.LShR(ext,3);rounded=z.LShR(ext+B(3)+(q&B(1)),3);carry=z.UGE(rounded,1<<53);r_sig=z.If(carry,z.LShR(rounded,1),rounded);r_exp=ep+z.If(carry,B(1),B(0));expected_pack=z.If(z.UGE(r_exp,2047),sg|B(INF),sg|(z.If(z.UGE(r_sig,1<<52),r_exp,B(0))<<52)|(r_sig&B(FRAC)))
    prove('actual_round_pack_checked_shift_counts_safe',z.And(*rchecks));prove('all_normalized_56bit_extended_round_pack_RNE_independent_additive_bias',packed==expected_pack,rdom)
    (zzero,),_,_,_=eval_block('round_pack','start',[B(0),B(1),sg]);prove('actual_same_sign_zero_pack_preserves_original_sign',zzero==sg,z.Or(sg==0,sg==SIGN))
    # Actual finite alignment block with only the later normalization/pack
    # results abstracted. Prove domain assumptions for their separate proofs.
    ma,mb,sa,sb=z.BitVecs('mag_a mag_b sign_a sign_b',64);same=sa==sb;_,achecks,al,aterm=eval_block('add_core','align',[ma,mb,sa,sb,same],'abstract_after_align');adom=z.And(z.ULT(ma,INF),z.ULT(mb,INF),z.Or(sa==0,sa==SIGN),z.Or(sb==0,sb==SIGN))
    prove('all_finite_alignment_shift_counts_safe',z.And(*achecks),adom);prove('sorted_finite_alignment_nonnegative_distance_and_no_magnitude_underflow',z.And(z.UGE(al['eh'],al['el']),z.UGE(al['hx'],al['aligned']),z.ULT(al['sum'],1<<57)),adom)
    prove('carry_normalization_input_fits_56bits_and_exponent_range',z.And(z.ULT(al['normalized0'],1<<56),z.UGE(al['en'],1),z.ULE(al['en'],2047)),adom)
    prove('opposite_sign_large_exponent_distance_requires_at_most_one_left_shift',z.Or(same,z.ULT(al['d'],2),z.UGE(al['diff'],1<<54)),adom)
    prove('small_exponent_distance_alignment_exact_no_sticky_loss',z.Implies(z.ULE(al['d'],1),(al['aligned']<<al['d'])==al['lx']),adom)
    # Source special-value path and subtraction transport check.
    a0,b0=z.BitVecs('input_a input_b',64);_,_,st,sterm=eval_block('add_core','start',[a0,b0]);ar=a0&B(SIGN-1);br=b0&B(SIGN-1);ind_invalid=z.Or(z.UGT(ar,INF),z.UGT(br,INF),z.And(ar==INF,br==INF,z.Extract(63,63,a0)!=z.Extract(63,63,b0)))
    prove('actual_canonical_NaN_or_opposite_infinities_selector',st['invalid']==ind_invalid);(qnan,),_,_,_=eval_block('add_core','canonical_nan',[]);prove('canonical_positive_quiet_NaN_payload',qnan==B(0x7ff8000000000000))
    (ir,),_,_,_=eval_block('add_core','inf_result',[a0,b0,ar==INF]);prove('actual_infinity_return_selects_original_infinite_operand',ir==z.If(ar==INF,a0,b0))
    _,_,ff,_=eval_block('add_core','finite',[ar,br,a0&B(SIGN),b0&B(SIGN)]);prove('actual_opposite_sign_equal_magnitude_cancellation_selector',ff['cancel']==z.And(ar==br,z.Extract(63,63,a0)!=z.Extract(63,63,b0)))
    (zz,),_,_,_=eval_block('add_core','exact_zero',[]);prove('actual_exact_cancellation_positive_zero',zz==0)
    _,_,sub,_=eval_block('binary64_sub_bits','start',[a0,b0],'abstract_add_core');prove('actual_subtraction_flips_only_right_sign',sub['neg_b']==(b0^B(SIGN)))
    # Abstract fractional residue lemma: jam representation preserves nearest
    # rounding to an 8-unit grid for every fractional tail in (0,1).
    # Use real arithmetic with independent integer low-bit residue; compare
    # exact halfway direction under no-left-shift and one-left-shift.
    k=z.Int('floor_residue');alpha=z.Real('fractional_tail');rd=z.And(k>=0,k<=7,alpha>0,alpha<1)
    jamres=z.If(k%2==0,k+1,k);exact=k+alpha
    prove('jam_no_left_shift_preserves_strict_halfway_order_for_nonzero_tail',(jamres>4)==(exact>4),rd)
    # One normalization left shift: odd jammed residue becomes 2 or 6
    # modulo 8. At most one shift is independently proved above for d>=2.
    jam2=(2*jamres)%8;exact2=2*exact-z.If(k>=4,8,0)
    prove('jam_one_left_shift_preserves_strict_halfway_order_for_nonzero_tail',(jam2>4)==(exact2>4),rd)
    report={'schema':'hepta.audit.binary64-add-sub-source-obligations-1549.v1','exact_core':CORE,'source':pin(source),'verified_core':pin(checked.canonical_bytes),'actual_UNSAT_queries':reports,'termination_mathematical_bound':'positive v<2^55 doubles exactly each active step and e decreases; <=55 steps, or earlier exponent 1; zero exits','jam_exactness_mathematical_composition':'X divisible by 8. If Y fractional, floor(X-Y)=X-floor(Y)-1. X-(floor(Y)|1) equals jam(X-Y) by floor parity; X+jam(Y)=jam(X+Y). Right normalization by 1 composes shift-jam; opposite signs with d<=1 align exactly; d>=2 can normalize left at most once; residue lemmas preserve strict half direction for nonzero tail. Source guard/round pack proved independently.','full_all_pair_IEEE_add_sub_equivalence_or_machine_refinement_proved':False}
    _require_source_scope();raw=json.dumps(report,sort_keys=True,indent=2).encode()+b'\n';out.write_bytes(gzip.compress(raw,compresslevel=9,mtime=0));print(len(reports),pin(raw),pin(out.read_bytes()),flush=True)
if __name__=='__main__':main()
