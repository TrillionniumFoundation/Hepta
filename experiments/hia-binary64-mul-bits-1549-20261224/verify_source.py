#!/usr/bin/env python3
"""Actual-Core multiplication finite-domain source/component proof obligations."""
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
    _require_source_scope();source=Path(__file__).with_name('binary64_mul.hepta').read_bytes();checked=assemble_program(source);functions={f['name']:f for f in checked.as_dict()['functions']};require(set(functions)=={'mul128','shift_jam','round_pack','normalize_sig','product_ext','finish_product','binary64_mul_bits'},'actual function inventory differs')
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
                elif call_policy=='abstract' and name in ('round_pack','normalize_sig','mul128','product_ext','finish_product'):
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

    old_mul=git('show','22ed6aae19ad8d011ebc2d3b12b1c6fa5e4763bb:experiments/hia-binary64-json-length-limbs-1549-20261224/binary64_decimal_limbs.hepta')
    old_round=git('show','28a9dccc03e08b52e19c42bedc703e229663528f:experiments/hia-binary64-add-sub-bits-1549-20261224/binary64_add_sub.hepta')
    def fn(src,name):return re.search(rb'(?ms)^fn '+name.encode()+rb'\(.*?^end\n',src)[0]
    reused={}
    for name,old in [('mul128',old_mul),('shift_jam',old_round),('round_pack',old_round)]:
        require(fn(source,name)==fn(old,name),'exact reused source body differs '+name);reused[name]=pin(fn(source,name))
    mul_raw=gzip.decompress(git('show','22ed6aae19ad8d011ebc2d3b12b1c6fa5e4763bb:experiments/hia-binary64-json-length-limbs-1549-20261224/ACTUAL_LIMB_TABLE_REPORT.json.gz'))
    round_raw=gzip.decompress(git('show','28a9dccc03e08b52e19c42bedc703e229663528f:experiments/hia-binary64-add-sub-bits-1549-20261224/ACTUAL_SOURCE_PROOFS_FINAL.json.gz'))
    mul_previous=json.loads(mul_raw);round_previous=json.loads(round_raw)
    require(mul_previous['source']==pin(old_mul) and round_previous['source']==pin(old_round) and len(mul_previous['actual_compositional_proofs'])==5 and len(round_previous['actual_UNSAT_queries'])==21 and all(r['actual']=='unsat' for r in mul_previous['actual_compositional_proofs']+round_previous['actual_UNSAT_queries']),'prior exact source proofs differ')
    # Actual special path selectors and returns.
    a,b=z.BitVecs('a b',64);_,checks,x,t=eval_block('binary64_mul_bits','start',[a,b]);am=a&B(SIGN-1);bm=b&B(SIGN-1);sign=(a^b)&B(SIGN)
    finite=z.And(z.UGT(am,0),z.ULT(am,INF),z.UGT(bm,0),z.ULT(bm,INF))
    invalid=z.Or(z.UGT(am,INF),z.UGT(bm,INF),z.And(z.Or(am==INF,bm==INF),z.Or(am==0,bm==0)))
    prove('actual_all_special_selectors_and_sign',z.And(x['invalid']==invalid,x['anyinf']==z.Or(am==INF,bm==INF),x['anyzero']==z.Or(am==0,bm==0),x['sign']==sign))
    prove('actual_finite_multiply_path_requires_nonzero_finite_magnitudes',z.And(z.Not(x['invalid']),z.Not(x['anyinf']),z.Not(x['anyzero']))==finite)
    require(t['actual_terminator']['then']['target']=='canonical_nan' and t['actual_terminator']['else']['target']=='special_check','invalid branch CFG differs')
    _,_,_,it=eval_block('binary64_mul_bits','special_check',[am,bm,sign,x['anyinf'],x['anyzero']]);require(it['actual_terminator']['then']['target']=='infinity' and it['actual_terminator']['else']['target']=='finite_check','inf CFG differs')
    _,_,_,zt=eval_block('binary64_mul_bits','finite_check',[am,bm,sign,x['anyzero']]);require(zt['actual_terminator']['then']['target']=='signed_zero' and zt['actual_terminator']['else']['target']=='multiply','zero CFG differs')
    (nan,),_,_,_=eval_block('binary64_mul_bits','canonical_nan',[]);(inf,),_,_,_=eval_block('binary64_mul_bits','infinity',[sign]);(zero,),_,_,_=eval_block('binary64_mul_bits','signed_zero',[sign])
    prove('actual_canonical_nan_signed_inf_signed_zero_return',z.And(nan==B(0x7ff8000000000000),inf==sign|B(INF),zero==sign))
    # Normalize actual finite nonzero magnitude, preserving exact integer scale.
    m=z.BitVec('magnitude',64);_,checks,n,nt=eval_block('normalize_sig','start',[m]);dom=z.And(z.UGT(m,0),z.ULT(m,INF));raw_e=z.LShR(m,52);raw_f=m&B(FRAC)
    prove('actual_decode_of_nonzero_finite_magnitude_and_offset',z.And(*checks,n['signif']==z.If(raw_e==0,raw_f,raw_f|B(1<<52)),n['offset']==z.If(raw_e==0,B(65),raw_e+64),z.UGE(n['signif'],1),z.ULT(n['signif'],1<<53),z.UGE(n['offset'],65),z.ULE(n['offset'],2110)),dom)
    require(nt['actual_terminator']=={'args':['signif','offset'],'op':'jump','target':'loop'},'normalization entry CFG differs')
    v,e=z.BitVecs('normalize_v normalize_e',64);_,_,nloop,t=eval_block('normalize_sig','loop',[v,e]);require(t['actual_terminator']=={'cond':'needs','else':{'args':['v','e'],'target':'done'},'op':'branch','then':{'args':['v','e'],'target':'step'}},'normalization loop CFG differs');prove('actual_normalization_guard',nloop['needs']==z.ULT(v,1<<52))
    _,checks,step,t=eval_block('normalize_sig','step',[v,e]);require(t['actual_terminator']=={'args':['doubled','decremented'],'op':'jump','target':'loop'},'normalize step CFG differs')
    prove('actual_positive_step_doubles_exactly_and_decreases_exponent',z.And(*checks,z.LShR(step['doubled'],1)==v,z.ULT(step['doubled'],1<<53),step['decremented']==e-1,z.ULT(step['decremented'],e)),z.And(z.UGT(v,0),z.ULT(v,1<<52),z.UGE(e,14)))
    (sv,se),_,_,_=eval_block('normalize_sig','done',[v,e]);prove('actual_normalization_done_returns_exact_state',z.And(sv==v,se==e))
    # Positivity and precise bound prove at most52 loop steps, hence
    # normalized exponent offsets 13..2110. No whole backend theorem.
    for k in range(53):
        require((1<<k)<=1<<52 and 65-k>=13,'normalization loop bound arithmetic')
    # Product of two normalized 53-bit significands exact via reused mul128.
    # Positive factor extrema suffice; no SMT multiplication blow-up is hidden.
    require((1<<52)**2==1<<104 and ((1<<53)-1)**2<1<<106,'normalized product integer bounds')
    hi,lo=z.BitVecs('product_hi product_lo',64);(ex,carry),checks,pe,t=eval_block('product_ext','start',[hi,lo]);p128=z.Concat(hi,lo);pdom=z.And(z.UGE(hi,1<<40),z.ULT(hi,1<<42));upper=z.UGE(p128,z.BitVecVal(1<<105,128));d=z.If(upper,z.BitVecVal(50,128),z.BitVecVal(49,128))
    independent_q=z.LShR(p128,d);ind_jam=independent_q|z.If((independent_q<<d)==p128,z.BitVecVal(0,128),z.BitVecVal(1,128))
    prove('actual_product_shift_count_safe_and_exact_49_or_50_shift',z.And(*checks,pe['shift']==z.If(upper,B(50),B(49)),carry==z.If(upper,B(1),B(0))),pdom)
    prove('actual_product_ext_is_exact_full_128bit_right_jam',z.ZeroExt(64,ex)==ind_jam,pdom)
    prove('actual_product_ext_is_normalized_56bit',z.And(z.UGE(ex,1<<55),z.ULT(ex,1<<56)),pdom)
    # Actual finish exponent/call path: all possible normalized exponent sums.
    E=z.BitVec('exponent_sum',64);X=z.BitVec('extended_sig',64);S=z.BitVec('source_sign',64);ed=z.And(z.UGE(E,26),z.ULE(E,4221),z.UGE(X,1<<55),z.ULT(X,1<<56),z.Or(S==0,S==SIGN))
    _,_,fe,t=eval_block('finish_product','start',[X,E,S]);require(t['actual_terminator']['then']['target']=='underflow' and t['actual_terminator']['else']['target']=='normal','finish initial CFG differs');prove('actual_subnormal_exponent_boundary',fe['is_subnormal']==z.ULT(E,1152),ed)
    _,_,no,t=eval_block('finish_product','normal',[X,E,S]);require(t['actual_terminator']['then']['target']=='overflow' and t['actual_terminator']['else']['target']=='pack','finish normal CFG differs');prove('actual_infinity_exponent_boundary',no['too_large']==z.UGE(E,3198),ed)
    (ov,),_,_,_=eval_block('finish_product','overflow',[S]);prove('actual_finite_overflow_signed_infinity',ov==S|B(INF),ed)
    _,checks,un,t=eval_block('finish_product','underflow',[X,E,S],'abstract');ud=z.And(ed,z.ULT(E,1152));require(t['actual_calls']==[('shift_jam',['uext','dist'],['shifted']),('round_pack',['shifted','one','usign'],['result'])],'actual subnormal call composition differs')
    prove('actual_underflow_distance_positive_bounded_and_round_pack_domain',z.And(*checks,un['dist']==1152-E,z.UGE(un['dist'],1),z.ULE(un['dist'],1126),z.ULT(un['shifted'],1<<56),un['one']==1),ud)
    _,_,pa,t=eval_block('finish_product','pack',[X,E,S],'abstract');require(t['actual_calls']==[('round_pack',['pext','exp','psign'],['result_pack'])],'actual normal call composition differs')
    prove('actual_normal_exponent_domain_for_existing_round_pack',z.And(pa['exp']==E-1151,z.UGE(pa['exp'],1),z.ULE(pa['exp'],2046)),z.And(ed,z.UGE(E,1152),z.ULT(E,3198)))
    # Direct fractional rounding equivalence for both initial product shifts
    # and all subnormal distances: shift-jam composes including d>=64.
    d2=z.BitVec('additional_underflow_shift',64);(nested,),checks,_,_=eval_block('shift_jam','start',[ex,d2]);D=d+z.ZeroExt(64,d2);q2=z.LShR(p128,D);ind2=q2|z.If((q2<<D)==p128,z.BitVecVal(0,128),z.BitVecVal(1,128))
    prove('actual_two_stage_jam_equals_full_128bit_single_jam_for_all_underflow_distances',z.And(*checks,z.ZeroExt(64,nested)==ind2),z.And(pdom,z.ULE(d2,1126)))
    # An odd jam residue means exact fraction never lies at halfway; exact
    # remainder zero preserves the genuine half and parity. Independent 8-grid.
    k=z.Int('floor_residue');tail=z.Real('tail');jam=z.If(k%2==0,k+1,k);prove('jam_preserves_strict_halfway_side_for_all_nonzero_fractional_tails',(jam>4)==(k+tail>4),z.And(k>=0,k<=7,tail>0,tail<1))
    _,_,mx,t=eval_block('binary64_mul_bits','multiply',[am,bm,sign],'abstract');require(t['actual_calls']==[('normalize_sig',['ma'],['asig','ae']),('normalize_sig',['mb'],['bsig','be']),('mul128',['asig','bsig'],['hi','lo']),('product_ext',['hi','lo'],['ext','carry']),('finish_product',['ext','esum','msign'],['result'])],'actual product source calls differ')
    esdom=z.And(z.UGE(mx['ae'],13),z.ULE(mx['ae'],2110),z.UGE(mx['be'],13),z.ULE(mx['be'],2110),z.ULE(mx['carry'],1))
    prove('actual_product_exponent_sum_nonwrapping_and_bounded',z.And(z.UGE(mx['esum'],26),z.ULE(mx['esum'],4221),mx['esum']==mx['ae']+mx['be']+mx['carry']),esdom)
    report={'schema':'hepta.audit.binary64-mul-source-obligations-1549.v1','exact_core':CORE,'source':pin(source),'verified_core':pin(checked.canonical_bytes),'actual_UNSAT_queries':reports,'exact_reused_prior_source_body_pins':reused,'prior_mul128_actual_proof_report':pin(mul_raw),'prior_shift_jam_round_pack_actual_proof_report':pin(round_raw),'normalization_bound':'positive significand<2^52 doubles exactly each active step; <=52, input offset≥65 hence every active e≥14, final e≥13; scale preserved','product_exponent_argument':'exact magnitudes m*2^(offset-1139), both normalized m in [2^52,2^53). Product p=mA*mB in [2^104,2^106); ext=jam(p>>49 or50). Effective result exponent field = offsetA+offsetB+carry-1151. Underflow distance 1-field; exact jam composition proven; existing round_pack valid domain.','rounding_argument':'for nonzero fractional discard, sticky changes only parity bit while preserving strict side of halfway; zero discard preserves genuine tie. Round once using existing all-input domain RNE proof.','full_all_pair_IEEE_multiplication_or_machine_refinement_proved':False}
    _require_source_scope();raw=json.dumps(report,sort_keys=True,indent=2).encode()+b'\n';out.write_bytes(gzip.compress(raw,compresslevel=9,mtime=0));print(len(reports),pin(raw),pin(out.read_bytes()),flush=True)
if __name__=='__main__':main()
