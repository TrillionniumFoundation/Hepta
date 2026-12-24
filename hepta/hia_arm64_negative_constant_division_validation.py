"""Independent supplied-byte negative i64 constant quotient and MIN/-1 trap proof."""
from __future__ import annotations
from hashlib import sha256
from pathlib import Path
import re,struct
from .hia_arm64_object_validation import Budget,capture_regular,_solver_identity
from .hia_arm64_constant_division_validation import TARGETS,selection,require
from .hia_arm64_signed_constant_division_validation import identity as positive_identity,WORD,U64,MIN,MAX
from .hia_arm64_scalar_module_validation import bind_arm64_scalar_module_object
from .hia_program import verify_program
PROFILE='hepta.hia.program.arm64-negative-constant-divide-leaf-explicit.v1'
BRK_IMMEDIATE=0x4d49
NEG=0xcb0003e0
RET=0xd65f03c0
_RESERVED=frozenset(('main','start','_start','_init','_fini','__gmon_start__','__cxa_finalize','__dso_handle'))


def core_contract(source,budget):
    selection();require(type(source)is bytes and 0<len(source)<=131072,'bounded immutable canonical signed Core')
    checked=verify_program(source);require(checked.canonical_bytes==source and checked.structured_bytes is None,'exact primitive canonical Core')
    doc=checked.as_dict();require(doc['schema']=='hepta.hia.program.v8' and len(doc['functions'])==1,'one primitive v8 function')
    fn=doc['functions'][0];name=fn['name'];require(re.fullmatch(r'[A-Za-z_][A-Za-z_0-9]{0,127}',name) is not None and name not in _RESERVED and not name.startswith('__') and checked.scalar_entrypoints==frozenset((name,))
        and len(fn['params'])==1 and fn['params'][0]['type']=='i64' and fn['returns']==['i64'] and fn['effects']==['trap'] and len(fn['blocks'])==1,'closed signed i64 checked quotient ABI')
    block=fn['blocks'][0];require(block['id']==fn['entry'] and block['params']==fn['params'] and len(block['ops'])==2 and block['term']['op']=='ret','exact one block checked quotient')
    const,div=block['ops'];require(const['op']=='const' and const['args']==[] and set(const['attrs'])=={'value'} and len(const['out'])==1 and const['out'][0]['type']=='i64','signed literal divisor')
    d=const['attrs']['value'];require(type(d)is int and MIN<=d<=-1,'negative signed nonzero divisor only; zero and positive unsupported, no fallback')
    require(div['op']=='int.div.checked' and div['attrs']=={} and div['args']==[fn['params'][0]['name'],const['out'][0]['name']] and len(div['out'])==1 and div['out'][0]['type']=='i64' and block['term']['values']==[div['out'][0]['name']],'full original signed quotient return')
    budget.check();return checked,name,d


def decode_text(text):
    require(type(text)is bytes and len(text)%4==0,'complete immutable aligned text');w=struct.unpack('<'+'I'*(len(text)//4),text)
    if len(w)==6 and w[0]==0xd2f00009 and w[1]==0xca090009 and w[2]&~(0x7ffff<<5)==0xb4000009:
        imm=(w[2]>>5)&0x7ffff;disp=imm if imm<1<<18 else imm-(1<<19);target_index=2+disp
        require(target_index==5 and w[3]==NEG and w[4]==RET and w[5]==(0xd4200000|(BRK_IMMEDIATE<<5)),
                'exact CBZ target must be sole terminal overflow BRK, nontrap NEG/RET')
        return 'checked_negate_minus_one',None,None,None,[{'op':'movz','destination':9,'immediate_u64_decimal':str(1<<63)},
          {'op':'eor','destination':9,'inputs':[0,9]},{'op':'cbz','input':9,'source_offset':8,'taken_offset':20,'fallthrough_offset':12},
          {'op':'neg','destination':0,'input':0},{'op':'ret','input':30},{'op':'brk','immediate':BRK_IMMEDIATE,'offset':20,'kind':'checked_signed_overflow'}]
    if len(w)==6:
        b=(w[1]>>16)&63;s=(w[3]>>16)&63
        require(w[0]==0x937ffc09 and w[1]&~(63<<16)==0xd340fd29 and 1<=b<=63 and w[2]==0x8b090000
            and w[3]&~(63<<16)==0x9340fc00 and 1<=s<=63 and w[4]==NEG and w[5]==RET,'exact power bias/ASR/NEG/RET leaf')
        return 'negated_power_bias_shift',None,s,b,[{'op':'asr','destination':9,'input':0,'shift':63},{'op':'lsr','destination':9,'input':9,'shift':b},
           {'op':'add','destination':0,'inputs':[0,9]},{'op':'asr','destination':0,'input':0,'shift':s},{'op':'neg','destination':0,'input':0},{'op':'ret','input':30}]
    require(10<=len(w)<=15 and w[:3]==(0x937ffc0b,0xca0b0000,0xcb0b0000) and w[-4:]==(0xca0b0000,0xcb0b0000,NEG,RET),'exact unsigned magnitude/sign-restore/negative quotient suffix')
    inner=w[3:-4];s=(inner[-1]>>16)&63;require(inner[-1]&~(63<<16)==0xd340fc00,'actual unsigned magnitude LSR')
    if inner[-2]==0x9bc97c00:variant='negated_abs_mulhi_shift';literals=inner[:-2];math=[{'op':'umulh','destination':0,'inputs':[0,9]}]
    else:
        require(len(inner)>=5 and inner[-4:-1]==(0x9bc97c0a,0xcb0a0009,0x8b490540),'exact UMULH/SUB/shifted ADD')
        variant='negated_abs_mulhi_add_shift';literals=inner[:-4];math=[{'op':'umulh','destination':10,'inputs':[0,9]},{'op':'sub','destination':9,'inputs':[0,10]}, {'op':'add_shifted','destination':0,'inputs':[10,9],'shift_kind':'lsr','shift':1}]
    require(1<=len(literals)<=4,'bounded exact literal construction');magic=0;previous=-1
    ops=[{'op':'asr','destination':11,'input':0,'shift':63},{'op':'eor','destination':0,'inputs':[0,11]},{'op':'sub','destination':0,'inputs':[0,11]}]
    for i,word in enumerate(literals):
        lane=(word>>21)&3;imm=(word>>5)&0xffff;require(word&~((3<<21)|(0xffff<<5))==(0xd2800009 if i==0 else 0xf2800009) and lane>previous and imm!=0,'exact strictly ascending nonzero MOVZ/MOVK X9')
        previous=lane;magic|=imm<<(16*lane);ops.append({'op':'movz' if i==0 else 'movk','destination':9,'lane':lane,'imm16':imm})
    ops+=math+[{'op':'lsr','destination':0,'input':0,'shift':s},{'op':'eor','destination':0,'inputs':[0,11]},{'op':'sub','destination':0,'inputs':[0,11]},{'op':'neg','destination':0,'input':0},{'op':'ret','input':30}]
    return variant,magic,s,None,ops


def identity(budget):
    selection();p=Path(__file__).absolute();require(not p.is_symlink(),'ordinary negative independent checker');return {'positive_checker_and_original_core_object_checker':positive_identity(budget),'new_negative_decoder':capture_regular(p,8*1024*1024,budget)}


def validate_arm64_negative_constant_division_object(source,object_bytes,*,target,timeout_ms=15000):
    import z3 as z
    budget=Budget(timeout_ms);require(type(target)is str and target in TARGETS,'explicit ARM64 target');before=identity(budget);solver_before=_solver_identity(z,budget)
    checked,name,d=core_contract(source,budget);text,binding=bind_arm64_scalar_module_object(object_bytes,(name,),target);require(binding['exports'][name]['offset']==0 and binding['exports'][name]['size']==len(text),'entire one export')
    variant,magic,s,b,ops=decode_text(text);require((d==-1)==(variant=='checked_negate_minus_one'),'only -1 admits exact checked overflow branch; other negative denominators must be nontrapping variants')
    ctx=z.Context();n=z.Int('signed_incoming_x0',ctx=ctx);domain=(n>=MIN,n<=MAX);absn=z.If(n<0,-n,n);magd=-d
    checks=[('nonnegative_caller_partition_satisfiable',n>=0,'sat'),('negative_caller_partition_satisfiable',n<0,'sat')];obligations=[]
    if variant=='checked_negate_minus_one':
        # Independent bitvector obligation of actual MOVZ literal, EOR and
        # CBZ predicate. Exact decoded displacement binds taken PC to BRK.
        x=z.BitVec('incoming_word',64,ctx=ctx);literal=z.BitVecVal(1<<63,64,ctx=ctx);zero=z.BitVecVal(0,64,ctx=ctx)
        solver=z.SolverFor('QF_BV',ctx=ctx);solver.set(timeout=budget.remaining_ms());solver.add(((x^literal)==zero)!=(x==literal));query=solver.to_smt2();outcome=str(solver.check());budget.check()
        obligations.append({'name':'decoded_xor_cbz_is_exact_min_bitpattern','expected':'unsat','result':outcome,'smt2_sha256':sha256(query.encode()).hexdigest()})
        # Signed-domain mapping of the actual input word to that exact guard.
        bits=z.If(n<0,n+WORD,n);trap=bits==(1<<63);neg_bits=(-bits)%WORD;result=z.If(neg_bits>MAX,neg_bits-WORD,neg_bits)
        checks.extend((('actual_overflow_branch_partition_satisfiable',trap,'sat'),('actual_normal_return_partition_satisfiable',z.Not(trap),'sat'),
            ('decoded_trap_partition_iff_original_signed_min_over_minus_one',trap!=(n==MIN),'unsat'),
            ('normal_negation_result_is_signed_representable',z.And(z.Not(trap),z.Or(-n<MIN,-n>MAX)),'unsat'),
            ('normal_decoded_negate_wrap_equals_original_checked_quotient',z.And(z.Not(trap),result!=-n),'unsat')))
    else:
        reference=z.If(n<0,(-n)/magd,-(n/magd))
        if variant=='negated_power_bias_shift':
            mask=z.If(n<0,U64,0);bias=mask/(1<<b);biased=n+bias;positive=biased/(1<<s)
            checks.append(('decoded_power_bias_add_asr_and_negate_intermediate_no_overflow',z.Not(z.And(bias>=0,bias<=MAX,biased>=MIN,biased<=MAX,positive>MIN,positive<=MAX)),'unsat'))
        else:
            bits=z.If(n<0,n+WORD,n);mask=z.If(n<0,U64,0);xor=z.If(n<0,U64-bits,bits);magnitude=(xor-mask)%WORD
            checks.append(('decoded_sign_mask_xor_sub_equals_unsigned_magnitude_including_min',z.Or(magnitude!=absn,magnitude<0,magnitude>1<<63),'unsat'))
            product=absn*magic;high=product/WORD
            if variant=='negated_abs_mulhi_shift':
                q=high/(1<<s);bounds=z.And(product>=0,product<(1<<128),high>=0,high<=U64,q>=0,q<=absn,q<=MAX)
            else:
                residual=absn-high;half=residual/2;corrected=high+half;q=corrected/(1<<s)
                bounds=z.And(product>=0,product<(1<<128),high>=0,high<=U64,high<=absn,residual>=0,residual<=U64,half>=0,half<=U64,corrected>=0,corrected<=U64,q>=0,q<=absn,q<=MAX)
            checks.append(('decoded_unsigned_magnitude_intermediate_and_negate_safe_extent',z.Not(bounds),'unsat'))
            q0=z.Int('arbitrary_allowed_magnitude_quotient',ctx=ctx);scaled=(z.If(n<0,U64-q0,q0)-mask)%WORD;outint=z.If(scaled>MAX,scaled-WORD,scaled)
            checks.append(('decoded_sign_restore_wrap_signed_result',z.And(q0>=0,q0<=absn,q0<=MAX,z.Or(outint!=z.If(n<0,-q0,q0),outint<=MIN,outint>MAX)),'unsat'))
            positive=z.If(n<0,-q,q)
        # Separate exact two's-complement NEG lemma for every representable
        # intermediate except MIN; prior bounds justify its application.
        v=z.Int('arbitrary_negate_safe_signed_intermediate',ctx=ctx);bits=z.If(v<0,v+WORD,v);neg=(-bits)%WORD;outint=z.If(neg>MAX,neg-WORD,neg)
        checks.append(('decoded_neg_wrap_equals_signed_negate_without_overflow',z.And(v>MIN,v<=MAX,outint!=-v),'unsat'))
        result=-positive;checks.append(('decoded_full_signed_x0_equals_original_negative_denominator_truncation',result!=reference,'unsat'))
    for label,claim,expected in checks:
        solver=z.SolverFor('QF_LIA',ctx=ctx);solver.set(timeout=budget.remaining_ms());solver.add(*domain,claim);query=solver.to_smt2();status=str(solver.check());budget.check()
        row={'name':label,'expected':expected,'result':status,'smt2_sha256':sha256(query.encode()).hexdigest()}
        if status=='sat' and expected=='unsat':row['counterexample_signed_decimal']=str(solver.model().eval(n,model_completion=True))
        if status=='unknown':row['reason']=solver.reason_unknown()
        obligations.append(row)
    writes=sorted({o['destination'] for o in ops if 'destination' in o});expected={'checked_negate_minus_one':[0,9],'negated_power_bias_shift':[0,9],'negated_abs_mulhi_shift':[0,9,11],'negated_abs_mulhi_add_shift':[0,9,10,11]}[variant]
    require(writes==expected,'complete exact decoded effects');trap_profile=variant=='checked_negate_minus_one'
    abi={'method':'complete-decoded-instruction-effect-check','gpr_writes':writes,'gpr_preserved':[i for i in range(31) if i not in writes],'sp_preserved':True,
         'lr_preserved_and_terminal_return_on_defined_nontrap_path':True,'nzcv_preserved':True,'fp_simd_untouched':True,'memory_accesses':0,
         'control_paths':2 if trap_profile else 1,'trap_site_offset':20 if trap_profile else None,'trap_kind':'signed_checked_overflow' if trap_profile else None,
         'trap_brk_immediate':BRK_IMMEDIATE if trap_profile else None,'trap_machine_exception_not_os_delivery_theorem':trap_profile}
    require(identity(budget)==before and _solver_identity(z,budget)==solver_before,'checker or solver identity changed');budget.check();ok=all(o['result']==o['expected'] for o in obligations)
    return {'schema':'hepta.hia.arm64-negative-constant-divide-object-proof.v1','profile':PROFILE,'target':target,'ok':ok,'status':'verified_object_not_executed' if ok else 'refuted_or_unknown',
       'core_sha256':checked.sha256,'artifact_sha256':sha256(object_bytes).hexdigest(),'divisor_i64_decimal':str(d),'decoded_variant':variant,'decoded_magic_u64_decimal':str(magic) if magic is not None else None,'decoded_shift':s,'decoded_bias_shift':b,
       'object_binding':binding,'decoded_operations':ops,'obligations':obligations,'abi':abi,'checker':before,'solver':solver_before,
       'scope':{'supplied_object_only':True,'producer_used':False,'plan_used':False,'negative_denominator_only':True,'zero_positive_refused_no_fallback':True,
         'caller_precondition':'valid aligned return LR; executable unchanged text; normal signed two-complement LP64 ABI; trap is terminal abstract machine exception (OS handling separate)',
         'whole_isa_proved':False,'whole_abi_proved':False,'execution_authorized':False,'native_execution_observed':False,'production_activated':False,'final_image_checked':False,'loaded_image_checked':False}}
