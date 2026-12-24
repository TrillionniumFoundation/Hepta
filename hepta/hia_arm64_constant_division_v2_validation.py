"""Independent supplied-byte ARM64 power-shift and add-back division v2 proof."""
from __future__ import annotations
from hashlib import sha256
from pathlib import Path
import struct
from .hia_arm64_object_validation import Budget,capture_regular,_solver_identity
from .hia_arm64_constant_division_validation import MASK,TARGETS,core_contract,identity as original_identity,require,selection
from .hia_arm64_scalar_module_validation import bind_arm64_scalar_module_object

PROFILE="hepta.hia.program.arm64-constant-divide-leaf-explicit.v2"


def decode_text(text):
    require(type(text) is bytes and len(text)%4==0,"complete aligned machine text required")
    words=struct.unpack("<"+"I"*(len(text)//4),text)
    if len(words)==2:
        shift=(words[0]>>16)&63
        require(words[0]&~(63<<16)==0xd340fc00 and words[1]==0xd65f03c0,"only exact LSR X0,X0,#s; RET X30")
        return "power_shift",None,shift,[{"op":"lsr","destination":0,"input":0,"shift":shift},{"op":"ret","input":30}]
    require(6<=len(words)<=9,"closed 6..9 instruction add-back leaf extent")
    magic,previous,operations=0,-1,[]
    for i,word in enumerate(words[:-5]):
        fixed=word&~((3<<21)|(0xffff<<5));lane=(word>>21)&3;imm=(word>>5)&0xffff
        require(fixed==(0xd2800009 if i==0 else 0xf2800009),"only MOVZ then MOVK X9")
        require(lane>previous and imm!=0,"exact ascending nonzero immediate lane sequence")
        previous=lane;magic|=imm<<(16*lane)
        operations.append({"op":"movz" if i==0 else "movk","destination":9,"lane":lane,"imm16":imm})
    # Exact A64 register fields, sf, shift type, S flag, and immediate fields.
    require(words[-5]==0x9bc97c0a,"only UMULH X10,X0,X9")
    require(words[-4]==0xcb0a0009,"only SUB X9,X0,X10 (no flags)")
    require(words[-3]==0x8b490540,"only ADD X0,X10,X9,LSR #1 (no flags)")
    shift=(words[-2]>>16)&63
    require(words[-2]&~(63<<16)==0xd340fc00 and words[-1]==0xd65f03c0,"only terminal LSR X0,X0,#s; RET X30")
    operations.extend(({"op":"umulh","destination":10,"inputs":[0,9]},
                       {"op":"sub","destination":9,"inputs":[0,10]},
                       {"op":"add_shifted","destination":0,"inputs":[10,9],"shift_kind":"lsr","shift":1},
                       {"op":"lsr","destination":0,"input":0,"shift":shift},{"op":"ret","input":30}))
    return "mulhi_add_shift",magic,shift,operations


def identity(budget):
    selection();p=Path(__file__).absolute();require(not p.is_symlink(),"regular independent v2 checker")
    return {"prior_arm64_core_and_object_checker":original_identity(budget),"v2_decoder":capture_regular(p,8*1024*1024,budget)}


def validate_arm64_constant_division_v2_object(source,object_bytes,*,target,timeout_ms=15000):
    import z3 as z
    budget=Budget(timeout_ms);require(type(target)is str and target in TARGETS,"explicit ARM64 target required")
    before=identity(budget);solver_before=_solver_identity(z,budget);checked,name,d=core_contract(source,budget)
    text,binding=bind_arm64_scalar_module_object(object_bytes,(name,),target)
    require(binding['exports'][name]['offset']==0 and binding['exports'][name]['size']==len(text),"one entire text export required")
    variant,magic,shift,ops=decode_text(text)
    ctx=z.Context();n=z.Int("incoming_x0",ctx=ctx)
    if variant=="power_shift":
        result=n/(1<<shift);bounds=z.And(result>=0,result<=MASK)
    else:
        product=n*magic;high=product/(1<<64);residual=n-high;half=residual/2;corrected=high+half;result=corrected/(1<<shift)
        # The actual decoded SUB/shifted ADD wrap in the ISA; prove each
        # intermediate corresponds to nonnegative exact integer arithmetic.
        bounds=z.And(product>=0,product<(1<<128),high>=0,high<=MASK,high<=n,
                     residual>=0,residual<=MASK,half>=0,half<=MASK,corrected>=0,corrected<=MASK,result>=0,result<=MASK)
    checks=(("caller_parameter_domain_satisfiable",z.BoolVal(True,ctx=ctx),"sat"),
            ("decoded_unsigned_intermediate_and_result_no_wrap",z.Not(bounds),"unsat"),
            ("decoded_full_x0_equals_original_checked_quotient",result!=n/d,"unsat"))
    obligations=[]
    for label,claim,expected in checks:
        solver=z.SolverFor('QF_LIA',ctx=ctx);solver.set(timeout=budget.remaining_ms());solver.add(n>=0,n<=MASK,claim)
        query=solver.to_smt2();result_value=str(solver.check());budget.check()
        row={"name":label,"expected":expected,"result":result_value,"smt2_sha256":sha256(query.encode()).hexdigest()}
        if result_value=='sat' and expected=='unsat':row['counterexample']=str(solver.model().eval(n,model_completion=True))
        if result_value=='unknown':row['reason']=solver.reason_unknown()
        obligations.append(row)
    writes=sorted({op['destination'] for op in ops if 'destination' in op});require(writes==([0] if variant=='power_shift' else [0,9,10]) and ops[-1]=={'op':'ret','input':30},'exact decoded effects')
    abi={"method":"complete-decoded-instruction-effect-check","gpr_writes":writes,
         "gpr_preserved":[i for i in range(31) if i not in writes],"sp_preserved":True,"lr_preserved_and_terminal_return":True,
         "nzcv_preserved":True,"fp_simd_untouched":True,"memory_accesses":0,"control_transfer_count":1}
    require(identity(budget)==before and _solver_identity(z,budget)==solver_before,"checker/solver identity changed");budget.check()
    ok=all(o['result']==o['expected'] for o in obligations)
    return {"schema":"hepta.hia.arm64-constant-divide-v2-object-proof.v1","profile":PROFILE,"target":target,"ok":ok,
            "status":"verified_object_not_executed" if ok else "refuted_or_unknown","core_sha256":checked.sha256,
            "artifact_sha256":sha256(object_bytes).hexdigest(),"divisor":d,"decoded_variant":variant,"decoded_magic":magic,"decoded_shift":shift,
            "object_binding":binding,"decoded_operations":ops,"obligations":obligations,"abi":abi,"checker":before,"solver":solver_before,
            "scope":{"supplied_object_only":True,"producer_used":False,"plan_used":False,"whole_abi_proved":False,"whole_isa_proved":False,
                     "caller_precondition":"valid aligned original LR, executable unchanged text, ordinary unsigned LP64 calling convention",
                     "execution_authorized":False,"native_execution_observed":False,"production_activated":False,"final_image_checked":False,"loaded_image_checked":False}}
