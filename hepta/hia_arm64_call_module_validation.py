"""Independent complete ARM64 internal-call module object semantics.

The original leaf-v1 decoder remains unchanged; this explicit checker adds a
separate bounded BL interpreter using actual symbol offsets, not producer maps.
"""
from __future__ import annotations

from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
import struct

from .hia_arm64_object_validation import Budget, _checker_identity, _solver_identity, capture_regular
from .hia_arm64_scalar_module_validation import bind_arm64_scalar_module_object
from .hia_arm64_object_machine import decode_arm64_scalar
from .hia_program import verify_program, HIAProgramRejected

PROFILE="hepta.hia.arm64-direct-internal-call-supplied-object.v1"
MAX_FUNCTIONS=4
MAX_PARAMS=3
MAX_OPS=8
MAX_CALLS=2
MAX_FRAME=96
MAX_STACK=MAX_FUNCTIONS*(MAX_FRAME+16)
OPS={"const","int.add.wrap","int.sub.wrap","int.mul.wrap","call"}


class CallModuleRejected(ValueError):
    pass


def require(ok,why):
    if not ok:
        raise CallModuleRejected("E_HIA_ARM64_CALL_MODULE: "+why)


def admit_call_module(source,budget):
    require(type(source) is bytes and 0<len(source)<=131072,"bounded immutable source required")
    budget.check()
    checked=verify_program(source);doc=checked.as_dict()
    require(checked.structured_bytes is None and doc["schema"]=="hepta.hia.program.v8"
            and 2<=len(doc["functions"])<=MAX_FUNCTIONS,"exact primitive v8 two-to-four functions required")
    functions={f["name"]:f for f in doc["functions"]}
    require(checked.scalar_entrypoints==frozenset(functions),"every body must be an ordinary public scalar export")
    graph={}
    for name,f in functions.items():
        budget.check()
        require(name not in {"main","start","_start","_init","_fini","__gmon_start__","__cxa_finalize","__dso_handle"}
                and not name.startswith("__") and not f["effects"] and len(f["params"])<=MAX_PARAMS
                and all(p["type"]=="u64" for p in f["params"]) and f["returns"]==["u64"]
                and len(f["blocks"])==1,"only closed effect-free unsigned u64 register entries admitted")
        b=f["blocks"][0]
        require(b["id"]==f["entry"] and b["params"]==f["params"] and b["term"]["op"]=="ret"
                and len(b["term"]["values"])==1 and len(b["ops"])<=MAX_OPS,"single straight-line block required")
        require(all(o["op"] in OPS and len(o["out"])==1 and o["out"][0]["type"]=="u64" for o in b["ops"]),
                "unsupported operation or result width")
        graph[name]=tuple(o["attrs"]["function"] for o in b["ops"] if o["op"]=="call")
        require(len(graph[name])<=MAX_CALLS and all(c in functions for c in graph[name]),
                "closed bounded internal call targets required")
    require(any(graph.values()),"explicit internal-call module, not leaf-only profile")
    def dfs(name,path):
        require(name not in path and len(path)<MAX_FUNCTIONS,"recursive or excessive-depth call graph refused")
        for target in graph[name]:dfs(target,path+(name,))
    for name in functions:dfs(name,())
    return checked,functions,graph


def _identity(budget):
    path=Path(__file__).absolute()
    binder=path.with_name("hia_arm64_scalar_module_validation.py")
    require(not path.is_symlink() and not binder.is_symlink(),"ordinary checker and binder source required")
    return {"common":_checker_identity(budget),"call_checker":capture_regular(path,8*1024*1024,budget),
            "module_binder":capture_regular(binder,8*1024*1024,budget)}


def _decode(text,binding,graph):
    starts={v["offset"]:name for name,v in binding["exports"].items()}
    decoded={};calls=[]
    for name,span in binding["exports"].items():
        code=[];actual=[]
        begin=span["offset"];end=begin+span["size"]
        for pc in range(begin,end,4):
            word=struct.unpack_from("<I",text,pc)[0]
            if word&0xfc000000==0x94000000:
                immediate=word&0x03ffffff
                if immediate&0x02000000:immediate-=1<<26
                target=pc+4*immediate
                require(target in starts,"BL target is not an exact module function entry")
                callee=starts[target];actual.append(callee)
                calls.append({"caller":name,"callee":callee,"site":pc,"target_offset":target})
                code.append((pc,"bl",(callee,target)))
            else:
                row,=decode_arm64_scalar(text[pc:pc+4])
                code.append((pc,row.operation,row.arguments))
        require(tuple(actual)==graph[name],"actual ordered direct BL target sequence differs from Core")
        require(len(code)>=5 and code[0][1:]==("stp_pre",(29,30,31,-16))
                and code[1][1:]==("add_imm",(29,31,0))
                and code[-3][1:]==("add_imm",(31,29,0))
                and code[-2][1:]==("ldp_post",(29,30,31,16))
                and code[-1][1:]==("ret",(30,)),"exact frame and restored-LR envelope required")
        decoded[name]=code
    return decoded,calls


@dataclass(frozen=True)
class Address:
    offset:int


def _model(text,binding,functions,graph,decoded,name,z,ctx,initial,initial_sp,image_base,budget):
    registers=list(initial)
    memory={}
    accesses=[];alignments=[];preservation=[];returns=[];dynamic_calls=[]
    peak=0;steps=0
    bv=lambda x:z.BitVecVal(x&((1<<64)-1),64,ctx=ctx)
    def equal(left,right):
        if isinstance(left,Address) or isinstance(right,Address):
            return z.BoolVal(isinstance(left,Address) and isinstance(right,Address) and left.offset==right.offset,ctx=ctx)
        return left==right
    def execute(entry,entry_sp,path):
        nonlocal peak,steps
        require(entry not in path and len(path)<MAX_FUNCTIONS,"actual dynamic recursion refused")
        code=decoded[entry];start=2;frame=0
        if len(code)>5 and code[2][1]=="sub_imm" and code[2][2][:2]==(31,31):
            frame=code[2][2][2]
            require(0<frame<=MAX_FRAME and frame%16==0,"bounded aligned local frame required")
            start=3
        live_sp=entry_sp-16-frame
        require(-MAX_STACK<=live_sp and entry_sp%16==0 and live_sp%16==0,"bounded nested stack frame required")
        peak=max(peak,-live_sp);alignments.extend((entry_sp,live_sp))
        incoming=list(registers)
        # Call entry's saved FP and LR occupy their own frame record, not caller locals.
        require(entry_sp-16 not in memory and entry_sp-8 not in memory,"callee frame overlaps active caller")
        memory[entry_sp-16]=registers[29];memory[entry_sp-8]=registers[30]
        accesses.extend((entry_sp-16,entry_sp-8))
        registers[29]=Address(entry_sp-16)
        steps+=start
        def read(reg,*,address=False,zero=False):
            if reg==31:
                require(address or zero,"register 31 has no admitted role")
                return Address(live_sp) if address else bv(0)
            require(0<=reg<18 or address and reg==29,"body accesses protected GPR")
            return registers[reg]
        def data(reg):
            val=read(reg,zero=True)
            require(not isinstance(val,Address),"u64 computation/call argument cannot use stack address")
            return val
        def write(reg,val):
            require(0<=reg<18,"body must preserve SP/x18/nonvolatile/LR")
            registers[reg]=val if isinstance(val,Address) else z.simplify(val)
        def local(reg,imm):
            addr=read(reg,address=True)
            require(isinstance(addr,Address),"memory base not a modeled stack address")
            offset=addr.offset+imm
            require(offset%8==0 and live_sp<=offset and offset+8<=entry_sp-16,
                    "local read/write outside own live local frame or into saved FP/LR")
            accesses.append(offset);return offset
        for pc,operation,args in code[start:-3]:
            budget.check();steps+=1
            if operation=="mov":
                dst,src=args;write(dst,read(src,zero=True))
            elif operation in ("movz","movk"):
                dst,imm,shift=args;value=bv(imm<<shift)
                if operation=="movk":value=(data(dst)&bv(~(65535<<shift)))|value
                write(dst,value)
            elif operation in ("add_imm","sub_imm"):
                dst,src,imm=args;value=read(src,address=True);delta=imm if operation=="add_imm" else -imm
                write(dst,Address(value.offset+delta) if isinstance(value,Address) else value+bv(delta))
            elif operation in ("adds","subs","mul"):
                dst,left,right=args;left,right=data(left),data(right)
                write(dst,left+right if operation=="adds" else left-right if operation=="subs" else left*right)
            elif operation in ("ldr","str"):
                reg,base,imm=args;offset=local(base,imm)
                if operation=="str":memory[offset]=data(reg)
                else:
                    require(offset in memory,"local load before initialization");write(reg,memory[offset])
            elif operation=="bl":
                callee,target=args
                for idx in range(len(functions[callee]["params"])):data(idx)
                require(target==binding["exports"][callee]["offset"] and pc+4<binding["exports"][entry]["offset"]+binding["exports"][entry]["size"],
                        "exact BL target or returning instruction outside caller")
                registers[30]=image_base+bv(pc+4)
                dynamic_calls.append({"caller":entry,"callee":callee,"site":pc,"return_offset":pc+4,
                                      "stack_offset":live_sp})
                alignments.append(live_sp)
                restored=execute(callee,live_sp,path+(entry,))
                preservation.append(z.BoolVal(restored==live_sp,ctx=ctx))
                returns.append(equal(registers[30],image_base+bv(pc+4)))
            else:
                require(False,"unreviewed body instruction or additional control transfer")
        require(registers[29]==Address(entry_sp-16),"frame pointer changed within body")
        accesses.extend((entry_sp-16,entry_sp-8))
        restored_sp=registers[29].offset+16  # decoded MOV SP,FP then LDP post-index 16
        registers[29]=memory[entry_sp-16];registers[30]=memory[entry_sp-8]
        for offset in list(memory):
            if live_sp<=offset<entry_sp:del memory[offset]
        preservation.extend(equal(registers[i],incoming[i]) for i in range(18,30))
        preservation.append(z.BoolVal(restored_sp==entry_sp,ctx=ctx))
        returns.append(equal(registers[30],incoming[30]))
        alignments.append(entry_sp);steps+=3
        require(not isinstance(registers[0],Address),"returned value cannot be stack address")
        return restored_sp
    restored=execute(name,0,())
    preservation.append(z.BoolVal(restored==0,ctx=ctx))
    require(not memory and steps<=4096 and all(-MAX_STACK<=off<=-8 and off%8==0 for off in accesses),
            "complete bounded nested execution and exact stack accesses required")
    faults=[]
    for off in set(accesses):
        address=initial_sp+bv(off);end=address+bv(8)
        faults.extend((z.ULT(address,initial_sp-bv(MAX_STACK)),z.UGT(end,initial_sp),
                       z.ULT(end,address),address&bv(7)!=bv(0)))
    return {"value":registers[0],"stack_fault":z.Or(*faults),
            "abi_fault":z.Or(*(z.Not(item) for item in preservation),
                             *((initial_sp+bv(off))&bv(15)!=bv(0) for off in set(alignments))),
            "return_fault":z.Or(*(z.Not(item) for item in returns)),
            "peak_stack_bytes":peak,"steps":steps,"dynamic_calls":dynamic_calls,"stack_access_count":len(accesses)}


def _reference(functions,name,args,z,ctx,budget):
    fn=functions[name];block=fn["blocks"][0]
    vals={p["name"]:value for p,value in zip(fn["params"],args,strict=True)}
    for op in block["ops"]:
        budget.check()
        key=op["op"]
        values=[vals[arg] for arg in op["args"]]
        if key=="const":value=z.BitVecVal(op["attrs"]["value"],64,ctx=ctx)
        elif key=="call":value=_reference(functions,op["attrs"]["function"],values,z,ctx,budget)
        else:
            a,b=values;value=a+b if key=="int.add.wrap" else a-b if key=="int.sub.wrap" else a*b
        vals[op["out"][0]["name"]]=z.simplify(value)
    return vals[block["term"]["values"][0]]


def validate_arm64_call_module_object(source,obj,*,target,timeout_ms=15000):
    """Separate all-input complete-object model; never links, loads or executes."""
    budget=Budget(timeout_ms)
    result={"schema":"hepta.hia.arm64-direct-internal-call-object-proof.v1","profile":PROFILE,
            "ok":False,"status":"unknown","entries":{},"claims":{},
            "scope":{"supplied_object_only":True,"re_emission_used":False,"final_image_checked":False,
                     "loaded_image_checked":False,"native_execution_observed":False,"whole_abi_proved":False,
                     "whole_isa_proved":False,"execution_authorized":False},
            "assumptions":["A valid caller supplies a private disjoint writable 448-byte stack below aligned SP and an aligned nonzero LR.",
                           "Complete inspected code is mapped unchanged at a four-byte aligned base; no concurrent modification, faults or pointer authentication.",
                           "Independent Python/Z3 integer/frame/BL/Core models and identified CPython/Z3 are trusted; not a formal full ISA theorem.",
                           "Callee-preserved integer state only; no FP/SIMD, unwind, exceptions, side-channel, complete ABI or loader claim."]}
    try:
        result["checker_before"]=_identity(budget)
        checked,functions,graph=admit_call_module(source,budget)
        text,binding=bind_arm64_scalar_module_object(obj,tuple(functions),target)
        result.update(core_sha256=checked.sha256,input_sha256=sha256(source).hexdigest(),object_binding=binding)
        decoded,calls=_decode(text,binding,graph)
        result["static_calls"]=calls
        import z3 as z
        result["solver_before"]=_solver_identity(z,budget)
        for name,fn in functions.items():
            budget.check();ctx=z.Context()
            initial=tuple(z.BitVec("entry_x"+str(i),64,ctx=ctx) for i in range(31))
            sp=z.BitVec("entry_sp",64,ctx=ctx);base=z.BitVec("code_base",64,ctx=ctx)
            bv=lambda value:z.BitVecVal(value,64,ctx=ctx)
            assume=z.And(z.UGE(sp,bv(MAX_STACK)),sp&bv(15)==bv(0),
                         z.ULE(base,bv((1<<64)-1-len(text))),base&bv(3)==bv(0),
                         initial[30]!=bv(0),initial[30]&bv(3)==bv(0),
                         z.Or(z.ULE(sp,base),z.ULE(base+bv(len(text)),sp-bv(MAX_STACK))))
            observed=_model(text,binding,functions,graph,decoded,name,z,ctx,initial,sp,base,budget)
            expected=_reference(functions,name,initial[:len(fn["params"])],z,ctx,budget)
            report={k:v for k,v in observed.items() if k in ("peak_stack_bytes","steps","dynamic_calls","stack_access_count")}
            report["obligations"]=[];result["entries"][name]=report
            for label,formula,wanted in (
                ("valid_caller_precondition_satisfiable",assume,"sat"),
                ("all_nested_stack_accesses_owned_aligned_nonwrapping",z.And(assume,observed["stack_fault"]),"unsat"),
                ("all_dynamic_call_and_return_integer_callee_state_preserved",z.And(assume,observed["abi_fault"]),"unsat"),
                ("every_nested_return_uses_restored_LR",z.And(assume,observed["return_fault"]),"unsat"),
                ("full_x0_equals_source_call_graph_result",z.And(assume,observed["value"]!=expected),"unsat")):
                solver=z.Solver(ctx=ctx);solver.add(formula);query=solver.to_smt2()
                require(len(query.encode())<=1024*1024,"bounded retained SMT query")
                row={"name":label,"expected":wanted,"smt2":query,"smt2_sha256":sha256(query.encode()).hexdigest()}
                report["obligations"].append(row);solver.set(timeout=budget.remaining_ms())
                outcome=str(solver.check());row["result"]=outcome;budget.check()
                if outcome!=wanted:
                    result["status"]="refuted" if outcome=="sat" and wanted=="unsat" else "unknown"
                    result["error"]={"entry":name,"obligation":label};return result
        result["solver_after"]=_solver_identity(z,budget);result["checker_after"]=_identity(budget)
        require(result["solver_before"]==result["solver_after"] and result["checker_before"]==result["checker_after"],
                "proof identity changed")
        budget.check()
        result.update(ok=True,status="smt_validated_not_executed",
                      claims={"complete_text_partition":True,"exact_ordered_internal_BL_targets":True,
                              "all_public_entries_modeled":True,"nested_stack_and_integer_state_validated":True,
                              "full_argument_result_equivalence_validated":True})
    except Exception as error:
        result.update(ok=False,claims={},status="unsupported" if isinstance(error,(CallModuleRejected,HIAProgramRejected)) else "unknown",
                      error={"type":type(error).__name__,"message":str(error)})
    return result
