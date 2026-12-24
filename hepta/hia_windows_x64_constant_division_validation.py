"""Independent Win64 RCX -> RAX supplied COFF constant quotient proof, v1/v2."""
from __future__ import annotations
from hashlib import sha256
from pathlib import Path
import struct
from .hia_arm64_object_validation import Budget,capture_regular,_solver_identity
from .hia_arm64_constant_division_validation import MASK,core_contract as original_core_contract,identity as original_core_identity,selection,require
from .hia_windows_x64_scalar_validation import TARGET,bind_windows_x64_scalar_object,_identity as windows_checker_identity

PROFILES={1:'hepta.hia.program.windows-x64-coff-constant-divide-leaf-explicit.v1',2:'hepta.hia.program.windows-x64-coff-constant-divide-leaf-explicit.v2'}
_RESERVED=frozenset(('WinMain','wWinMain','DllMain','mainCRTStartup','WinMainCRTStartup','_DllMainCRTStartup'))

def core_contract(source,budget):
    checked,name,divisor=original_core_contract(source,budget)
    require(name not in _RESERVED,'Windows startup/reserved symbol refused')
    return checked,name,divisor


def decode_text(text,version):
    """Complete exact register encodings, independent of HIA emitter/plan."""
    require(type(version)is int and version in PROFILES and type(text)is bytes,'explicit version and immutable text required')
    if version==1:
        require(len(text)==21 and text[:2]==b'\x48\xb8' and text[10:13]==b'\x48\xf7\xe1' # MUL RCX
                and text[13:16]==b'\x48\x89\xd0' and text[16:19]==b'\x48\xc1\xe8' and text[20:]==b'\xc3',
                'only MOVABS RAX; MUL RCX; MOV RAX,RDX; SHR RAX; terminal RET')
        magic=struct.unpack_from('<Q',text,2)[0];shift=text[19];require(magic!=0 and shift<=63,'bounded actual magic/shift')
        return 'mulhi_shift',magic,shift,[{'op':'movabs','destination':'RAX','imm64':str(magic)},
            {'op':'mul','destinations':['RAX','RDX'],'inputs':['RAX','RCX']},{'op':'mov','destination':'RAX','input':'RDX'},
            {'op':'shr','destination':'RAX','shift':shift},{'op':'ret'}]
    if len(text)==8:
        require(text[:3]==b'\x48\x89\xc8' and text[3:6]==b'\x48\xc1\xe8' and text[7:]==b'\xc3' and text[6]<=63,
                'only MOV RAX,RCX; SHR RAX; terminal RET')
        return 'power_shift',None,text[6],[{'op':'mov','destination':'RAX','input':'RCX'}, {'op':'shr','destination':'RAX','shift':text[6]},{'op':'ret'}]
    require(len(text)==28 and text[:2]==b'\x48\xb8' and text[10:13]==b'\x48\xf7\xe1' # MUL RCX
            and text[13:16]==b'\x48\x29\xd1' # SUB RCX,RDX
            and text[16:19]==b'\x48\xd1\xe9' # SHR RCX,1
            and text[19:23]==b'\x48\x8d\x04\x0a' # LEA RAX,[RDX+RCX], address calculation only
            and text[23:26]==b'\x48\xc1\xe8' and text[27:]==b'\xc3',
            'only exact complete Microsoft RCX multiply-high, add-back, shift, terminal RET')
    magic=struct.unpack_from('<Q',text,2)[0];shift=text[26];require(magic!=0 and shift<=63,'actual bounded magic/shift')
    return 'mulhi_add_shift',magic,shift,[{'op':'movabs','destination':'RAX','imm64':str(magic)},
        {'op':'mul','inputs':['RAX','RCX'],'destinations':['RAX','RDX']},{'op':'sub','destination':'RCX','inputs':['RCX','RDX']},
        {'op':'shr','destination':'RCX','shift':1},{'op':'lea_integer_sum','destination':'RAX','inputs':['RDX','RCX']},
        {'op':'shr','destination':'RAX','shift':shift},{'op':'ret'}]


def identity(budget):
    selection();p=Path(__file__).absolute();require(not p.is_symlink(),'ordinary independent checker source required')
    return {'original_canonical_core_checker':original_core_identity(budget),'independent_coff_checker':windows_checker_identity(budget),
            'new_decoder':capture_regular(p,8*1024*1024,budget)}


def validate_windows_x64_constant_division_object(source,object_bytes,*,target,version,timeout_ms=15000):
    import z3 as z
    budget=Budget(timeout_ms);require(type(target)is str and target==TARGET and type(version)is int and version in PROFILES,'explicit reviewed Win64 target/version required')
    before=identity(budget);solver_before=_solver_identity(z,budget);checked,name,d=core_contract(source,budget)
    text,binding=bind_windows_x64_scalar_object(object_bytes,export=name,target=target)
    require(binding['exports'][name]['offset']==0 and binding['exports'][name]['size']==len(text),'one complete object text symbol')
    variant,magic,shift,ops=decode_text(text,version);ctx=z.Context();n=z.Int('incoming_rcx',ctx=ctx)
    if variant=='power_shift':result=n/(1<<shift);bounds=z.And(result>=0,result<=MASK)
    else:
        product=n*magic;high=product/(1<<64)
        if variant=='mulhi_shift':
            result=high/(1<<shift);bounds=z.And(product>=0,product<(1<<128),high>=0,high<=MASK,result>=0,result<=MASK)
        else:
            residual=n-high;half=residual/2;corrected=high+half;result=corrected/(1<<shift)
            # Actual SUB and LEA wrap in the ISA; prove the exact integer
            # correspondence of all actual unsigned intermediate values.
            bounds=z.And(product>=0,product<(1<<128),high>=0,high<=MASK,high<=n,residual>=0,residual<=MASK,
                         half>=0,half<=MASK,corrected>=0,corrected<=MASK,result>=0,result<=MASK)
    checks=(("caller_parameter_domain_satisfiable",z.BoolVal(True,ctx=ctx),'sat'),
            ('decoded_unsigned_intermediate_and_result_no_wrap',z.Not(bounds),'unsat'),
            ('full_rax_equals_original_checked_quotient',result!=n/d,'unsat'))
    obligations=[]
    for label,claim,expected in checks:
        solver=z.SolverFor('QF_LIA',ctx=ctx);solver.set(timeout=budget.remaining_ms());solver.add(n>=0,n<=MASK,claim)
        query=solver.to_smt2();status=str(solver.check());budget.check()
        row={'name':label,'expected':expected,'result':status,'smt2_sha256':sha256(query.encode()).hexdigest()}
        if status=='sat' and expected=='unsat':row['counterexample']=str(solver.model().eval(n,model_completion=True))
        if status=='unknown':row['reason']=solver.reason_unknown()
        obligations.append(row)
    writes=sorted({reg for op in ops for reg in op.get('destinations',([op['destination']] if 'destination' in op else []))})
    expected_writes={'power_shift':['RAX'],'mulhi_shift':['RAX','RDX'],'mulhi_add_shift':['RAX','RCX','RDX']}[variant]
    require(writes==expected_writes and ops[-1]=={'op':'ret'},'complete decoded register and return effects')
    abi={'method':'complete-decoded-instruction-effect-check','integer_argument_register':'RCX','result_register':'RAX',
         'gpr_writes_before_ret':writes,'nonvolatile_gprs_preserved':['RBX','RBP','RDI','RSI','R12','R13','R14','R15'],
         'rsp_preserved_before_terminal_ret':True,'terminal_ret_consumes_valid_8byte_caller_return_address':True,
         'explicit_memory_accesses_except_ret':0,'caller_home_space_untouched':True,'xmm6_to_xmm15_untouched':True,
         'mxcsr_x87_control_untouched':True,'direction_flag_untouched':True,'arithmetic_flags_are_volatile_not_preserved':True}
    require(identity(budget)==before and _solver_identity(z,budget)==solver_before,'checker/solver identity changed');budget.check()
    ok=all(o['result']==o['expected'] for o in obligations)
    return {'schema':'hepta.hia.windows-x64-constant-divide-object-proof.v'+str(version),'profile':PROFILES[version],'target':target,'version':version,
            'ok':ok,'status':'verified_object_not_executed' if ok else 'refuted_or_unknown','core_sha256':checked.sha256,'artifact_sha256':sha256(object_bytes).hexdigest(),
            'divisor_u64_decimal':str(d),'decoded_variant':variant,'decoded_magic_u64_decimal':str(magic) if magic is not None else None,'decoded_shift':shift,
            'object_binding':binding,'decoded_operations':ops,'obligations':obligations,'abi':abi,'checker':before,'solver':solver_before,
            'scope':{'supplied_object_only':True,'producer_used':False,'plan_used':False,'caller_precondition':'valid Win64 caller stack, home space, return address and unchanged executable text',
                     'whole_abi_proved':False,'whole_isa_proved':False,'execution_authorized':False,'native_windows_execution_observed':False,
                     'final_image_checked':False,'loaded_image_checked':False,'production_activated':False}}
