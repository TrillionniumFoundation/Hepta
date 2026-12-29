#!/usr/bin/env python3
"""Actual-Core square-root finite-domain source/component proof obligations."""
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
    _require_source_scope();source=Path(__file__).with_name('binary64_sqrt.hepta').read_bytes();checked=assemble_program(source);functions={f['name']:f for f in checked.as_dict()['functions']};require(set(functions)=={'round_pack','normalize_sig','sqrt_ext','binary64_sqrt_bits'},'actual function inventory differs')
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
                elif call_policy=='abstract' and name in ('round_pack','normalize_sig','sqrt_ext'):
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



    old=git('show','ce517c09735437bd1db844a2fd83d29814cd6d8f:experiments/hia-binary64-div-bits-1549-20261224/binary64_div.hepta')
    def fn(src,name):return re.search(rb'(?ms)^fn '+name.encode()+rb'\(.*?^end\n',src)[0]
    reused={}
    for name in ('round_pack','normalize_sig'):
        require(fn(source,name)==fn(old,name),'exact reused source body differs '+name);reused[name]=pin(fn(source,name))
    previous_raw=gzip.decompress(git('show','ce517c09735437bd1db844a2fd83d29814cd6d8f:experiments/hia-binary64-div-bits-1549-20261224/ACTUAL_SOURCE_PROOFS.json.gz'))
    previous=json.loads(previous_raw);require(previous['source']==pin(old) and len(previous['actual_UNSAT_queries'])==19 and all(r['actual']=='unsat' for r in previous['actual_UNSAT_queries']),'prior source proof differs')
    a=z.BitVec('input_bits',64);_,_,x,t=eval_block('binary64_sqrt_bits','start',[a]);mag=a&B(SIGN-1);sg=a&B(SIGN)
    invalid=z.Or(z.UGT(mag,INF),z.And(sg!=0,mag!=0));prove('actual_square_root_invalid_selector',x['invalid']==invalid)
    require(t['actual_terminator']['then']['target']=='canonical_nan' and t['actual_terminator']['else']['target']=='special_check','actual invalid CFG differs')
    _,_,sp,t=eval_block('binary64_sqrt_bits','special_check',[a,mag]);require(t['actual_terminator']['then']['target']=='original' and t['actual_terminator']['else']['target']=='finite','actual special CFG differs')
    prove('actual_positive_finite_sqrt_path_domain',z.And(z.Not(x['invalid']),z.Not(sp['special']))==z.And(sg==0,z.UGT(mag,0),z.ULT(mag,INF)))
    (nan,),_,_,_=eval_block('binary64_sqrt_bits','canonical_nan',[]);(ret,),_,_,_=eval_block('binary64_sqrt_bits','original',[a]);prove('actual_nan_is_canonical_and_original_zero_or_infinity_preserved',z.And(nan==B(0x7ff8000000000000),ret==a))
    # Normalized positive input m*2^(offset-1139). Its unbiased exponent
    # offset-1087 parity decides whether mantissa is doubled. The desired
    # 56-bit extended significand is sqrt(m*2^(58+odd)).
    m,E=z.BitVecs('mantissa offset',64);dom=z.And(z.UGE(m,1<<52),z.ULT(m,1<<53),z.UGE(E,13),z.ULE(E,2110));_,checks,st,t=eval_block('sqrt_ext','start',[m,E]);require(t['actual_terminator']=={'args':['zero','zero','stream','iterations','exp'],'op':'jump','target':'loop'},'sqrt entry CFG differs')
    odd=(E+B(1))&B(1)
    prove('actual_exponent_parity_and_safe_input_stream_shift',z.And(*checks,st['odd']==odd,st['shift']==10+odd,z.LShR(st['stream'],st['shift'])==m),dom)
    N=z.ZeroExt(64,m)<<(z.ZeroExt(64,odd)+58);prove('actual_stream_represents_exact_112bit_integer_radicand',z.ZeroExt(64,st['stream'])<<48==N,dom)
    prove('actual_radicand_range_normalized_56bit_square_root',z.And(z.UGE(N,z.BitVecVal(1<<110,128)),z.ULT(N,z.BitVecVal(1<<112,128))),dom)
    prove('actual_output_exponent_exact_floor_and_normal',z.And(st['exp']==z.LShR(E-1,1)+480,z.UGE(st['exp'],486),z.ULE(st['exp'],1534),st['iterations']==56,st['zero']==0),dom)
    q,r,stream,n,e=z.BitVecs('q remainder stream count result_exp',64);_,_,lo,t=eval_block('sqrt_ext','loop',[q,r,stream,n,e]);require(t['actual_terminator']=={'cond':'more','else':{'args':['q','r','e'],'target':'done'},'op':'branch','then':{'args':['q','r','stream_loop','n','e'],'target':'step'}},'actual sqrt loop CFG differs')
    prove('actual_sqrt_loop_guard',lo['more']==(n!=0))
    _,checks,step,t=eval_block('sqrt_ext','step',[q,r,stream,n,e]);require(t['actual_terminator']=={'args':['next_q','next_r','next_stream','next_n','se'],'op':'jump','target':'loop'},'actual sqrt step CFG differs')
    sd=z.And(z.ULT(q,1<<55),z.ULT(r,(q<<1)+1),z.UGE(n,1),z.ULE(n,56))
    prove('actual_sqrt_digit_pair_and_stream_transition',z.And(step['pair']==z.LShR(stream,62),z.ULE(step['pair'],3),step['next_stream']==stream<<2))
    prove('actual_sqrt_step_safe_shift_counts_and_exact_nonwrapping_scaling',z.And(*checks,z.LShR(step['r4'],2)==r,z.LShR(step['q4'],2)==q,z.LShR(step['q2'],1)==q,step['extended']==4*r+step['pair'],step['trial']==4*q+1),sd)
    prove('actual_sqrt_step_exact_root_bit_and_remainder',z.And(step['bit']==z.If(z.UGE(4*r+step['pair'],4*q+1),B(1),B(0)),step['next_q']==2*q+step['bit'],step['next_r']==4*r+step['pair']-step['bit']*(4*q+1)),sd)
    prove('actual_sqrt_next_remainder_invariant_and_root_extent',z.And(z.ULT(step['next_r'],2*step['next_q']+1),z.ULT(step['next_q'],1<<56)),sd)
    prove('actual_sqrt_count_strict_descent',z.And(step['next_n']==n-1,z.ULT(step['next_n'],n)),sd)
    # Independent integer recurrence, two mutually exclusive bit cases.
    Q,R,D=z.Ints('Q R digit');bit=z.If(4*R+D>=4*Q+1,1,0);QQ=2*Q+bit;RR=4*R+D-bit*(4*Q+1);domain=z.And(Q>=0,R>=0,R<2*Q+1,D>=0,D<=3)
    prove('integer_root_recurrence_preserves_exact_prefix_identity',QQ*QQ+RR==4*(Q*Q+R)+D,domain)
    prove('integer_root_recurrence_preserves_remainder_range',z.And(RR>=0,RR<2*QQ+1),domain)
    for k in range(56):require(0<56-k<=56 and (1<<k)<=1<<55 and 2*((1<<k)-1)+1<(1<<(k+1)),'root induction arithmetic')
    # 64-bit stream interpreted as 32 consecutive two-bit digits; then
    # 24 zeros. The exact assembled radicand is stream*2^48. This bit
    # identity independently holds for every 64-bit stream.
    sv=z.BitVec('initial_stream',64);unrolled=sv;acc=z.BitVecVal(0,128)
    for i in range(56):
        acc=(acc<<2)|z.ZeroExt(64,z.LShR(unrolled,62));unrolled=unrolled<<2
    prove('exact_56_pair_stream_reconstructs_full_radicand',acc==z.ZeroExt(64,sv)<<48)
    (jam,de),_,_,_=eval_block('sqrt_ext','done',[q,r,e]);jd=z.And(z.UGE(q,1<<55),z.ULT(q,1<<56),z.ULT(r,2*q+1),z.UGE(e,486),z.ULE(e,1534));prove('actual_final_square_root_jam_normalized_and_round_pack_domain',z.And(jam==q|z.If(r!=0,B(1),B(0)),z.UGE(jam,1<<55),z.ULT(jam,1<<56),de==e),jd)
    # Remainder nonzero iff sqrt(N) has a strict fractional tail.
    # q=floor(sqrt(N)); jam preserves strict half side and exact tie.
    k=z.Int('floor_residue');tail=z.Real('fraction_tail');j=z.If(k%2==0,k+1,k);prove('sqrt_nonzero_tail_preserves_round_half_side',(j>4)==(k+tail>4),z.And(k>=0,k<=7,tail>0,tail<1))
    _,_,f,t=eval_block('binary64_sqrt_bits','finite',[mag],'abstract');require(t['actual_calls']==[('normalize_sig',['fm'],['sig','exp_offset']),('sqrt_ext',['sig','exp_offset'],['ext','exp']),('round_pack',['ext','exp','zero_sign'],['result'])],'actual sqrt composed call list differs');prove('actual_sqrt_round_pack_sign_is_positive',f['zero_sign']==0)
    report={'schema':'hepta.audit.binary64-sqrt-source-obligations-1549.v1','exact_core':CORE,'source':pin(source),'verified_core':pin(checked.canonical_bytes),'actual_UNSAT_queries':reports,'exact_reused_prior_source_body_pins':reused,'prior_division_actual_proof_report':pin(previous_raw),'sqrt_induction':'q0=r0=prefix0=0; each input pair digit d extends prefix by 4*prefix+d. Select bit iff 4r+d>=4q+1; q_next=2q+bit, r_next=4r+d-bit*(4q+1). Exact identity q_next^2+r_next=4*(q^2+r)+d; 0<=r_next<2q_next+1. q after k steps <2^k, n=56-k; exact stream reconstructs N. After56 q=floor(sqrt(N)), r=N-q^2. The radicand bound 2^110<=N<2^112 guarantees normalized q in [2^55,2^56).','exponent_argument':'Normalized finite m*2^(offset-1139); unbiased exponent offset-1087. odd parity via (offset+1)&1; sqrt significand ext via integer N=m*2^(58+odd). Output encoded exponent floor((offset-1087)/2)+1023 = floor((offset-1)/2)+480, always486..1534. No nonzero finite sqrt underflow or overflow.','rounding_argument':'nonzero integer remainder iff irrational strict fractional tail, jam preserves half side; exact zero remainder preserves exact halfway, then prior RNE round_pack once.','full_all_pair_IEEE_square_root_or_machine_refinement_proved':False}
    _require_source_scope();raw=json.dumps(report,sort_keys=True,indent=2).encode()+b'\n';out.write_bytes(gzip.compress(raw,compresslevel=9,mtime=0));print(len(reports),pin(raw),pin(out.read_bytes()),flush=True)
if __name__=='__main__':main()
