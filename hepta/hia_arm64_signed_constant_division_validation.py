"""Independent complete supplied ARM64 signed i64 positive-constant quotient proof."""
from __future__ import annotations
from hashlib import sha256
from pathlib import Path
import re,struct
from .hia_arm64_object_validation import Budget,capture_regular,_solver_identity
from .hia_arm64_constant_division_validation import TARGETS,identity as original_identity,selection,require
from .hia_arm64_scalar_module_validation import bind_arm64_scalar_module_object
from .hia_program import verify_program

PROFILE='hepta.hia.program.arm64-signed-constant-divide-leaf-explicit.v1'
WORD=1<<64;U64=WORD-1;MIN=-(1<<63);MAX=(1<<63)-1
_RESERVED=frozenset(('main','start','_start','_init','_fini','__gmon_start__','__cxa_finalize','__dso_handle'))


def core_contract(source,budget):
    selection();require(type(source)is bytes and 0<len(source)<=131072,'bounded immutable canonical signed Core required')
    checked=verify_program(source);require(checked.canonical_bytes==source and checked.structured_bytes is None,'exact primitive canonical Core required')
    doc=checked.as_dict();require(doc['schema']=='hepta.hia.program.v8' and len(doc['functions'])==1,'one exact primitive v8 function')
    fn=doc['functions'][0];name=fn['name'];require(re.fullmatch(r'[A-Za-z_][A-Za-z_0-9]{0,127}',name) is not None and name not in _RESERVED and not name.startswith('__')
        and checked.scalar_entrypoints==frozenset((name,)) and len(fn['params'])==1 and fn['params'][0]['type']=='i64' and fn['returns']==['i64']
        and fn['effects']==['trap'] and len(fn['blocks'])==1,'closed signed i64 checked quotient public ABI')
    block=fn['blocks'][0];require(block['id']==fn['entry'] and block['params']==fn['params'] and len(block['ops'])==2 and block['term']['op']=='ret','one exact checked-divide block')
    const,div=block['ops'];require(const['op']=='const' and const['args']==[] and set(const['attrs'])=={'value'} and len(const['out'])==1 and const['out'][0]['type']=='i64','signed literal divisor required')
    d=const['attrs']['value'];require(type(d)is int and 1<=d<=MAX,'positive nonzero signed divisor only; zero and all negative incl MIN/-1 unsupported, no fallback')
    require(div['op']=='int.div.checked' and div['attrs']=={} and div['args']==[fn['params'][0]['name'],const['out'][0]['name']]
        and len(div['out'])==1 and div['out'][0]['type']=='i64' and block['term']['values']==[div['out'][0]['name']],'full checked signed quotient must be sole return')
    budget.check();return checked,name,d


def decode_text(text):
    require(type(text)is bytes and len(text)%4==0,'complete aligned immutable text required')
    words=struct.unpack('<'+'I'*(len(text)//4),text)
    if words==(0xd65f03c0,):return 'identity',None,None,None,[{'op':'ret','input':30}]
    if len(words)==5:
        b=(words[1]>>16)&63;s=(words[3]>>16)&63
        require(words[0]==0x937ffc09 and words[1]&~(63<<16)==0xd340fd29 and 1<=b<=63
            and words[2]==0x8b090000 and words[3]&~(63<<16)==0x9340fc00 and 1<=s<=62 and words[4]==0xd65f03c0,
            'only exact ASR sign X9; LSR X9 bias; ADD X0; ASR X0; RET power leaf')
        return 'power_bias_shift',None,s,b,[{'op':'asr','destination':9,'input':0,'shift':63}, {'op':'lsr','destination':9,'input':9,'shift':b},
            {'op':'add','destination':0,'inputs':[0,9]},{'op':'asr','destination':0,'input':0,'shift':s},{'op':'ret','input':30}]
    require(9<=len(words)<=14 and words[:3]==(0x937ffc0b,0xca0b0000,0xcb0b0000) and words[-3:]==(0xca0b0000,0xcb0b0000,0xd65f03c0),
            'exact signed sign-mask/magnitude prefix and two-instruction sign restore/RET suffix required')
    inner=words[3:-3];s=(inner[-1]>>16)&63;require(inner[-1]&~(63<<16)==0xd340fc00,'exact unsigned magnitude LSR X0')
    if inner[-2]==0x9bc97c00:
        variant='abs_mulhi_shift';literals=inner[:-2];arithmetic=[{'op':'umulh','destination':0,'inputs':[0,9]}]
    else:
        require(len(inner)>=5 and inner[-4:-1]==(0x9bc97c0a,0xcb0a0009,0x8b490540),'exact UMULH X10; SUB X9,X0,X10; ADD X0,X10,X9,LSR #1')
        variant='abs_mulhi_add_shift';literals=inner[:-4];arithmetic=[{'op':'umulh','destination':10,'inputs':[0,9]}, {'op':'sub','destination':9,'inputs':[0,10]},
            {'op':'add_shifted','destination':0,'inputs':[10,9],'shift_kind':'lsr','shift':1}]
    require(1<=len(literals)<=4,'exact bounded magic lane construction')
    magic=0;previous=-1;ops=[{'op':'asr','destination':11,'input':0,'shift':63},{'op':'eor','destination':0,'inputs':[0,11]}, {'op':'sub','destination':0,'inputs':[0,11]}]
    for i,w in enumerate(literals):
        lane=(w>>21)&3;imm=(w>>5)&0xffff;require(w&~((3<<21)|(0xffff<<5))==(0xd2800009 if i==0 else 0xf2800009) and lane>previous and imm!=0,'exact strictly ascending nonzero MOVZ/MOVK X9 lanes')
        previous=lane;magic|=imm<<(16*lane);ops.append({'op':'movz' if i==0 else 'movk','destination':9,'lane':lane,'imm16':imm})
    ops.extend(arithmetic+ [{'op':'lsr','destination':0,'input':0,'shift':s},{'op':'eor','destination':0,'inputs':[0,11]}, {'op':'sub','destination':0,'inputs':[0,11]}, {'op':'ret','input':30}])
    return variant,magic,s,None,ops


def identity(budget):
    selection();p=Path(__file__).absolute();require(not p.is_symlink(),'ordinary signed checker source')
    return {'existing_core_object_checker':original_identity(budget),'new_signed_decoder':capture_regular(p,8*1024*1024,budget)}


def validate_arm64_signed_constant_division_object(source,object_bytes,*,target,timeout_ms=15000):
    import z3 as z
    budget=Budget(timeout_ms);require(type(target)is str and target in TARGETS,'explicit reviewed ARM64 target needed');before=identity(budget);solver_before=_solver_identity(z,budget)
    checked,name,d=core_contract(source,budget);text,binding=bind_arm64_scalar_module_object(object_bytes,(name,),target)
    require(binding['exports'][name]['offset']==0 and binding['exports'][name]['size']==len(text),'one full exact export text extent')
    variant,magic,s,b,ops=decode_text(text);ctx=z.Context();n=z.Int('signed_incoming_x0',ctx=ctx);domain=(n>=MIN,n<=MAX)
    absn=z.If(n<0,-n,n);reference=z.If(n<0,-((-n)/d),n/d);checks=[]
    checks.append(('nonnegative_caller_partition_satisfiable',n>=0,'sat'))
    checks.append(('negative_caller_partition_satisfiable',n<0,'sat'))
    if variant=='identity':
        result=n;checks.append(('signed_identity_result_range',z.Not(z.And(result>=MIN,result<=MAX)),'unsat'))
    elif variant=='power_bias_shift':
        # ASR #63 yields all ones for negative, zero otherwise. LSR of that
        # unsigned mask is the actual immediate-dependent bias. ADD is wrapping
        # but prove signed intermediate no overflow; ASR floors a signed word.
        mask=z.If(n<0,U64,0);bias=mask/(1<<b);biased=n+bias;result=biased/(1<<s)
        checks.append(('decoded_power_bias_signed_add_and_asr_no_wrap',z.Not(z.And(bias>=0,bias<=MAX,biased>=MIN,biased<=MAX,result>=MIN,result<=MAX)),'unsat'))
    else:
        # Model exact wrapping EOR/SUB with the two possible ASR sign masks.
        # MIN magnitude is the unsigned word 2**63, not a signed abs overflow.
        bits=z.If(n<0,n+WORD,n);mask=z.If(n<0,U64,0);xor=z.If(n<0,U64-bits,bits);decoded_abs=(xor-mask)%WORD
        checks.append(('decoded_sign_mask_xor_sub_equals_unsigned_magnitude',z.Or(decoded_abs!=absn,decoded_abs<0,decoded_abs>(1<<63)),'unsat'))
        # Prefix lemma justifies substituting absn for decoded magnitude.
        product=absn*magic;high=product/WORD
        if variant=='abs_mulhi_shift':
            q=high/(1<<s);bounds=z.And(product>=0,product<(1<<128),high>=0,high<=U64,q>=0,q<=absn)
        else:
            residual=absn-high;half=residual/2;corrected=high+half;q=corrected/(1<<s)
            bounds=z.And(product>=0,product<(1<<128),high>=0,high<=U64,high<=absn,residual>=0,residual<=U64,half>=0,half<=U64,corrected>=0,corrected<=U64,q>=0,q<=absn)
        checks.append(('decoded_unsigned_magnitude_intermediate_and_result_extent',z.Not(bounds),'unsat'))
        # Prove the actual suffix for *any* admissible unsigned magnitude
        # quotient, independently of reciprocal arithmetic. No signed ABS of MIN.
        q0=z.Int('arbitrary_unsigned_magnitude_quotient',ctx=ctx);xor2=z.If(n<0,U64-q0,q0);outbits=(xor2-mask)%WORD
        outint=z.If(outbits>MAX,outbits-WORD,outbits);suffix_expected=z.If(n<0,-q0,q0)
        checks.append(('decoded_sign_restore_wrap_full_signed_result',z.And(q0>=0,q0<=absn,z.Or(outint!=suffix_expected,outint<MIN,outint>MAX)),'unsat'))
        # Prefix, no-wrap and sign-restore lemmas compose with the actual quotient.
        result=z.If(n<0,-q,q)
    checks.append(('decoded_full_signed_x0_equals_original_trunc_toward_zero',result!=reference,'unsat'))
    obligations=[]
    for label,claim,expected in checks:
        solver=z.SolverFor('QF_LIA',ctx=ctx);solver.set(timeout=budget.remaining_ms());solver.add(*domain,claim);query=solver.to_smt2();outcome=str(solver.check());budget.check()
        row={'name':label,'expected':expected,'result':outcome,'smt2_sha256':sha256(query.encode()).hexdigest()}
        if outcome=='sat' and expected=='unsat':row['counterexample_signed_decimal']=str(solver.model().eval(n,model_completion=True))
        if outcome=='unknown':row['reason']=solver.reason_unknown()
        obligations.append(row)
    writes=sorted({o['destination'] for o in ops if 'destination' in o});expected={'identity':[],'power_bias_shift':[0,9],'abs_mulhi_shift':[0,9,11],'abs_mulhi_add_shift':[0,9,10,11]}[variant]
    require(writes==expected and ops[-1]=={'op':'ret','input':30},'complete exact decoded state effect')
    abi={'method':'complete-decoded-instruction-effect-check','gpr_writes':writes,'gpr_preserved':[i for i in range(31) if i not in writes],
         'sp_preserved':True,'lr_preserved_and_terminal_return':True,'nzcv_preserved':True,'fp_simd_untouched':True,'memory_accesses':0,'control_transfer_count':1}
    require(identity(budget)==before and _solver_identity(z,budget)==solver_before,'checker and solver identity unchanged');budget.check();ok=all(o['result']==o['expected'] for o in obligations)
    return {'schema':'hepta.hia.arm64-signed-constant-divide-object-proof.v1','profile':PROFILE,'target':target,'ok':ok,'status':'verified_object_not_executed' if ok else 'refuted_or_unknown',
            'core_sha256':checked.sha256,'artifact_sha256':sha256(object_bytes).hexdigest(),'divisor_i64_decimal':str(d),'decoded_variant':variant,'decoded_magic_u64_decimal':str(magic) if magic is not None else None,
            'decoded_shift':s,'decoded_bias_shift':b,'object_binding':binding,'decoded_operations':ops,'obligations':obligations,'abi':abi,'checker':before,'solver':solver_before,
            'scope':{'supplied_object_only':True,'producer_used':False,'plan_used':False,'positive_denominator_only':True,'negative_zero_denominator_unsupported_no_fallback':True,
                'caller_precondition':'valid aligned caller LR; executable unchanged text; signed two-complement LP64 register ABI','whole_abi_proved':False,'whole_isa_proved':False,
                'execution_authorized':False,'native_execution_observed':False,'production_activated':False,'final_image_checked':False,'loaded_image_checked':False}}
