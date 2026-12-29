#!/usr/bin/env python3
"""Actual-Core division finite-domain source/component proof obligations."""
import argparse,gzip,hashlib,json,re,subprocess,sys
from pathlib import Path
CORE='50fa70272c8f5528172b644b21d3d5630890e451';TREE='7525e5bbc2edd81efe5c127950244954aa06df04';SIGN=1<<63;FRAC=(1<<52)-1;INF=0x7ff<<52
def pin(b):return {'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
def require(ok,why):
    if not ok:raise ValueError(why)
def main():
    p=argparse.ArgumentParser();p.add_argument('--hepta',type=Path,required=True);p.add_argument('--z3-package',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();core=a.hepta.resolve(strict=True);zroot=a.z3_package.resolve(strict=True);out=a.output.absolute();require(not out.exists() and not out.is_relative_to(core),'fresh output required');git=lambda *args:subprocess.check_output(['git','-C',str(core),*args]);require(git('rev-parse','HEAD').decode().strip()==CORE and git('rev-parse','HEAD^{tree}').decode().strip()==TREE and not git('status','--short'),'exact clean source')
    sys.path[:0]=[str(zroot),str(core)];import z3 as z;require(z.get_version_string()=='4.15.4','exact solver version');from hepta.hia_agent_assembly import assemble_program
    from tools.check_hia_agent_schema_sources import _require_source_scope
    _require_source_scope();source=Path(__file__).with_name('binary64_div.hepta').read_bytes();checked=assemble_program(source);functions={f['name']:f for f in checked.as_dict()['functions']};require(set(functions)=={'shift_jam','round_pack','normalize_sig','finish_product','quotient_ext','binary64_div_bits'},'actual function inventory differs')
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
                elif call_policy=='abstract' and name in ('round_pack','normalize_sig','quotient_ext','finish_product'):
                    values=[z.BitVec('abstract_'+o['name'],64) for o in outs]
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
                elif op=='int.mul.wrap':v=a[0]*a[1]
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


    old=git('show','e35eddd4fd8b995a3e5c1215ae3a1ad88db4ec0c:experiments/hia-binary64-mul-bits-1549-20261224/binary64_mul.hepta')
    def fn(src,name):return re.search(rb'(?ms)^fn '+name.encode()+rb'\(.*?^end\n',src)[0]
    reused={}
    for name in ('shift_jam','round_pack','normalize_sig','finish_product'):
        require(fn(source,name)==fn(old,name),'exact reused source body differs '+name);reused[name]=pin(fn(source,name))
    previous_raw=gzip.decompress(git('show','e35eddd4fd8b995a3e5c1215ae3a1ad88db4ec0c:experiments/hia-binary64-mul-bits-1549-20261224/ACTUAL_SOURCE_PROOFS.json.gz'))
    previous=json.loads(previous_raw);require(previous['source']==pin(old) and len(previous['actual_UNSAT_queries'])==18 and all(r['actual']=='unsat' for r in previous['actual_UNSAT_queries']),'prior source proof differs')
    a,b=z.BitVecs('a b',64);_,_,x,t=eval_block('binary64_div_bits','start',[a,b]);am=a&B(SIGN-1);bm=b&B(SIGN-1);sign=(a^b)&B(SIGN);invalid=z.Or(z.UGT(am,INF),z.UGT(bm,INF),z.And(am==INF,bm==INF),z.And(am==0,bm==0))
    finite=z.And(z.UGT(am,0),z.ULT(am,INF),z.UGT(bm,0),z.ULT(bm,INF))
    prove('actual_all_special_division_selectors_sign',z.And(x['invalid']==invalid,x['to_inf']==z.Or(am==INF,bm==0),x['to_zero']==z.Or(am==0,bm==INF),x['sign']==sign))
    prove('actual_division_finite_path_requires_nonzero_finite_magnitudes',z.And(z.Not(x['invalid']),z.Not(x['to_inf']),z.Not(x['to_zero']))==finite)
    prove('noninvalid_zero_and_infinity_paths_disjoint',z.Not(z.And(x['to_inf'],x['to_zero'])),z.Not(x['invalid']))
    require(t['actual_terminator']['then']['target']=='canonical_nan' and t['actual_terminator']['else']['target']=='special_check','invalid branch CFG differs')
    _,_,_,t=eval_block('binary64_div_bits','special_check',[am,bm,sign,x['to_inf'],x['to_zero']]);require(t['actual_terminator']['then']['target']=='infinity' and t['actual_terminator']['else']['target']=='finite_check','inf CFG differs')
    _,_,_,t=eval_block('binary64_div_bits','finite_check',[am,bm,sign,x['to_zero']]);require(t['actual_terminator']['then']['target']=='signed_zero' and t['actual_terminator']['else']['target']=='divide','zero CFG differs')
    (nan,),_,_,_=eval_block('binary64_div_bits','canonical_nan',[]);(inf,),_,_,_=eval_block('binary64_div_bits','infinity',[sign]);(zero,),_,_,_=eval_block('binary64_div_bits','signed_zero',[sign])
    prove('actual_canonical_nan_signed_infinity_signed_zero_returns',z.And(nan==B(0x7ff8000000000000),inf==sign|B(INF),zero==sign))
    # Exact initial ratio normalization to [1,2) and initial Euclidean
    # quotient/remainder. Source code uses only bounded shifts/subtraction.
    ma,mb=z.BitVecs('mantissa_a mantissa_b',64);md=z.And(z.UGE(ma,1<<52),z.ULT(ma,1<<53),z.UGE(mb,1<<52),z.ULT(mb,1<<53));_,checks,st,t=eval_block('quotient_ext','start',[ma,mb]);require(t['actual_terminator']=={'args':['one','rem','b','count','adjust'],'op':'jump','target':'loop'},'actual quotient loop initial CFG differs')
    prove('actual_quotient_numerator_normalization_and_adjustment',z.And(*checks,st['numerator']==z.If(z.ULT(ma,mb),ma<<1,ma),st['adjust']==z.If(z.ULT(ma,mb),B(1),B(0)),z.UGE(st['numerator'],mb),z.ULT(st['numerator'],mb<<1)),md)
    prove('actual_initial_euclidean_state_q1_and_remainder_and_count55',z.And(st['one']==1,st['count']==55,st['rem']==st['numerator']-mb,st['numerator']==mb+st['rem'],z.ULT(st['rem'],mb)),md)
    q,r,den,n,adj=z.BitVecs('q r den n adj',64);_,_,lo,t=eval_block('quotient_ext','loop',[q,r,den,n,adj]);require(t['actual_terminator']=={'cond':'more','else':{'args':['q','r','adj'],'target':'done'},'op':'branch','then':{'args':['q','r','den','n','adj'],'target':'step'}},'actual quotient loop branch CFG differs')
    prove('actual_quotient_count_guard',lo['more']==(n!=0))
    _,checks,step,t=eval_block('quotient_ext','step',[q,r,den,n,adj]);require(t['actual_terminator']=={'args':['next_q','next_r','sd','next_n','sa'],'op':'jump','target':'loop'},'actual quotient step CFG differs')
    sd=z.And(z.UGE(den,1<<52),z.ULT(den,1<<53),z.ULT(r,den),z.UGE(q,1),z.ULT(q,1<<55),z.UGE(n,1),z.ULE(n,55),z.ULE(adj,1))
    prove('actual_step_safe_shift_counts_exact_double_no_wrap',z.And(*checks,z.LShR(step['doubled'],1)==r,z.LShR(step['q2'],1)==q,z.ULT(step['doubled'],1<<54),z.ULT(step['q2'],1<<56)),sd)
    prove('actual_next_quotient_bit_and_remainder_are_exact',z.And(step['bit']==z.If(z.UGE(r<<1,den),B(1),B(0)),step['next_r']==z.If(z.UGE(r<<1,den),(r<<1)-den,r<<1),z.ULT(step['next_r'],den),step['next_q']==(q<<1)+step['bit'],z.UGE(step['next_q'],q<<1),z.ULT(step['next_q'],(q<<1)+2)),sd)
    prove('actual_step_count_strict_descent',z.And(step['next_n']==n-1,z.ULT(step['next_n'],n),z.ULE(step['next_n'],54)),sd)
    # Exact integer induction: every admitted step preserves the scaled
    # Euclidean identity. Evaluate two independently defined bit cases over
    # unbounded integers; source bit selection and no-wrap bounds proved above.
    Q,R,D=z.Ints('Q R D');b0=z.Int('selected_quotient_bit');rd=z.And(D>0,R>=0,R<D,Q>=1,z.Or(b0==0,b0==1),b0==z.If(2*R>=D,1,0))
    prove('integer_euclidean_recurrence_preserves_exact_scaled_ratio',(2*Q+b0)*D+(2*R-b0*D)==2*(Q*D+R),rd)
    prove('integer_euclidean_recurrence_preserves_remainder_bounds',z.And(2*R-b0*D>=0,2*R-b0*D<D),rd)
    # q after k steps is [2^k,2^(k+1)); cannot wrap, and n=55-k.
    for k in range(55):require(0<55-k<=55 and (1<<(k+1))<=1<<55 and 2*((1<<(k+1))-1)+1<(1<<(k+2)),'quotient induction arithmetic')
    (jam,returned_adj),_,_,_=eval_block('quotient_ext','done',[q,r,adj]);jd=z.And(z.UGE(q,1<<55),z.ULT(q,1<<56),z.UGE(den,1<<52),z.ULT(den,1<<53),z.ULT(r,den),z.ULE(adj,1));prove('actual_final_56bit_quotient_jam_and_adjustment',z.And(jam==q|z.If(r!=0,B(1),B(0)),z.UGE(jam,1<<55),z.ULT(jam,1<<56),returned_adj==adj),jd)
    # Full rational discarded remainder carries through extra underflow
    # shift. The quotient bits are exact floor(N*2^55/D); r!=0 means
    # nonzero fractional tail. This checks the actual reused shift_jam
    # equation for all extra distances, including >=64.
    d=z.BitVec('underflow_distance',64);(nested,),checks,_,_=eval_block('shift_jam','start',[jam,d]);(base_jam,),_,_,_=eval_block('shift_jam','start',[q,d]);prove('division_remainder_jam_composes_with_all_extra_shifts',z.And(*checks,nested==base_jam|z.If(r!=0,B(1),B(0))),z.And(jd,z.ULE(d,1076)))
    k=z.Int('floor_residue');tail=z.Real('fraction_tail');j=z.If(k%2==0,k+1,k);prove('nonzero_fractional_tail_preserves_round_half_side',(j>4)==(k+tail>4),z.And(k>=0,k<=7,tail>0,tail<1))
    _,_,dstate,t=eval_block('binary64_div_bits','divide',[am,bm,sign],'abstract');require(t['actual_calls']==[('normalize_sig',['ma'],['asig','ae']),('normalize_sig',['mb'],['bsig','be']),('quotient_ext',['asig','bsig'],['ext','adjust']),('finish_product',['ext','esum','msign'],['result'])],'actual divide call list differs')
    dd=z.And(z.UGE(dstate['ae'],13),z.ULE(dstate['ae'],2110),z.UGE(dstate['be'],13),z.ULE(dstate['be'],2110),z.ULE(dstate['adjust'],1))
    prove('actual_division_exponent_arithmetic_no_wrap_and_exact',z.And(z.UGE(dstate['base'],dstate['be']),z.UGE(dstate['unbiased'],dstate['adjust']),z.UGE(dstate['esum'],76),z.ULE(dstate['esum'],4271),dstate['esum']==dstate['ae']+2174-dstate['be']-dstate['adjust']),dd)
    # Same exact prior finish component applies under its prior domain
    # [26,4221]; new 4222..4271 tail lies wholly in overflow branch.
    E,X=z.BitVecs('finish_E finish_ext',64);S=z.BitVec('finish_sign',64);_,_,fe,t=eval_block('finish_product','start',[X,E,S]);_,_,no,t2=eval_block('finish_product','normal',[X,E,S]);require(t['actual_terminator']['else']['target']=='normal' and t2['actual_terminator']['then']['target']=='overflow','actual finish tail CFG differs')
    prove('all_quotient_exponents_outside_prior_domain_follow_overflow_only',z.And(z.Not(fe['is_subnormal']),no['too_large']),z.And(z.UGT(E,4221),z.ULE(E,4271)))
    (ov,),_,_,_=eval_block('finish_product','overflow',[S]);prove('same_actual_overflow_returns_signed_infinity',ov==S|B(INF),z.Or(S==0,S==SIGN))
    prove('all_underflow_division_distances_at_most_1076',z.And(z.UGE(B(1152)-E,1),z.ULE(B(1152)-E,1076)),z.And(z.UGE(E,76),z.ULT(E,1152)))
    report={'schema':'hepta.audit.binary64-div-source-obligations-1549.v1','exact_core':CORE,'source':pin(source),'verified_core':pin(checked.canonical_bytes),'actual_UNSAT_queries':reports,'exact_reused_prior_source_body_pins':reused,'prior_multiplication_actual_proof_report':pin(previous_raw),'quotient_induction':'q0=1,r0=N-den, normalized N in [den,2den). Each exact step uses b=1 iff 2r>=den. q_next=2q+b,r_next=2r-b*den. q_next*den+r_next=2(q*den+r), 0<=r_next<den; after k steps q in [2^k,2^(k+1)), n=55-k. Thus after 55 steps q=floor(N*2^55/den), remainder exact. No step wrap, no divide by zero.','exponent_argument':'Inputs normalized m*2^(offset-1139). Ratio mA/mB *2^(offsetA-offsetB); if mA<mB, double numerator and adjust exponent by -1. Effective encoded result exponent = offsetA-offsetB+1023-adjust; finish receives E=that+1151, range76..4271. Only novel prior out-of-domain tail4222..4271 is proven direct signed overflow.','rounding_argument':'exact rational remainder gives sticky; two-stage jam composition and strict half-side lemmas plus previous exact RNE round_pack.','full_all_pair_IEEE_division_or_machine_refinement_proved':False}
    _require_source_scope();raw=json.dumps(report,sort_keys=True,indent=2).encode()+b'\n';out.write_bytes(gzip.compress(raw,compresslevel=9,mtime=0));print(len(reports),pin(raw),pin(out.read_bytes()),flush=True)
if __name__=='__main__':main()
