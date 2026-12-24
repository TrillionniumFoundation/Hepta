"""Independent supplied ARM64 readonly borrowed-byte guard/leaf semantics."""
from __future__ import annotations
from hashlib import sha256
from pathlib import Path
import struct

from .hia_program import verify_program
from .hia_arm64_scalar_module_validation import bind_arm64_scalar_module_object
from .hia_arm64_object_validation import Budget, _checker_identity, _solver_identity, capture_regular

PROFILE="hepta.hia.arm64-readonly-byte-leaf-supplied-object.v1"
EXTENT=4096
ABI_EXTENT=1
ABI_NULL=2
ABI_ADDRESS=3


class ReadbufRejected(ValueError):
    pass


def require(ok,why):
    if not ok:raise ReadbufRejected("E_HIA_ARM64_READBUF_LEAF: "+why)


def admit(source):
    """Exact ordinary v8 readbuf guard, single byte or source-defined sentinel."""
    require(type(source) is bytes and 0<len(source)<=131072,"immutable bounded Core bytes required")
    checked=verify_program(source);doc=checked.as_dict()
    require(checked.structured_bytes is None and doc["schema"]=="hepta.hia.program.v8"
            and len(doc["functions"])==1,"one primitive v8 function required")
    fn=doc["functions"][0]
    require(set(fn)=={"name","params","returns","effects","entry","blocks"} and
            fn["name"] not in {"main","start","_start","_init","_fini","__gmon_start__","__cxa_finalize","__dso_handle"}
            and not fn["name"].startswith("__") and [p["type"] for p in fn["params"]]==["readbuf","usize"]
            and fn["returns"]==["u32"] and fn["effects"]==["read","trap"] and len(fn["blocks"])==3,
            "exact readbuf+usize to u32 guarded-read profile required")
    blocks={b["id"]:b for b in fn["blocks"]}
    entry=blocks[fn["entry"]];src,index=(p["name"] for p in entry["params"])
    require(entry["params"]==fn["params"] and len(entry["ops"])==2
            and entry["term"]["op"]=="branch","exact entry/branch shape required")
    length,condition=entry["ops"]
    def single(op,name,args,typ,attrs):
        require(op["op"]==name and op["args"]==args and op["attrs"]==attrs
                and len(op["out"])==1 and op["out"][0]["type"]==typ,"exact operation/operand/type shape differs")
        return op["out"][0]["name"]
    size=single(length,"buffer.len",[src],"usize",{})
    cond=single(condition,"compare.lt",[index,size],"bool",{})
    term=entry["term"]
    require(term["cond"]==cond and term["then"]["args"]==term["else"]["args"]==[src,index]
            and len({entry["id"],term["then"]["target"],term["else"]["target"]})==3,
            "guarded branch must preserve exact loan and index")
    good=blocks[term["then"]["target"]];miss=blocks[term["else"]["target"]]
    require([p["type"] for p in good["params"]]==[p["type"] for p in miss["params"]]==["readbuf","usize"]
            and good["term"]["op"]==miss["term"]["op"]=="ret"
            and len(good["ops"])==2 and len(miss["ops"])==1,"exact success/miss block domain")
    view,at=(p["name"] for p in good["params"])
    val=single(good["ops"][0],"buffer.load",[view,at],"u8",{})
    out=single(good["ops"][1],"int.cast",[val],"u32",{"mode":"wrap"})
    require(good["term"]["values"]==[out],"success must return exactly zero-extended loaded byte")
    op=miss["ops"][0];sentinel=op["attrs"].get("value")
    require(type(sentinel) is int and 256<=sentinel<=65535,"Core miss sentinel must be outside byte domain and fit u16")
    value=single(op,"const",[],"u32",{"value":sentinel})
    require(miss["term"]["values"]==[value],"miss must return exact Core constant without memory access")
    return checked,fn["name"],sentinel


def identity(budget):
    path=Path(__file__).absolute();binder=path.with_name("hia_arm64_scalar_module_validation.py")
    require(not path.is_symlink() and not binder.is_symlink(),"ordinary checker sources")
    return {"common":_checker_identity(budget),"checker":capture_regular(path,8*1024*1024,budget),
            "binder":capture_regular(binder,8*1024*1024,budget)}


def decode(text):
    """Decode every actual instruction, refusing memory writes and hidden/indirect flow."""
    require(type(text) is bytes and 0<len(text)<=256 and len(text)%4==0,"bounded aligned actual text")
    words={}
    for pc in range(0,len(text),4):
        w=struct.unpack_from("<I",text,pc)[0];rd=w&31;rn=(w>>5)&31;rm=(w>>16)&31
        if w&0xff00001f==0xf100001f:
            shift=(w>>22)&1
            require(not w&(1<<23),"unsupported compare immediate form")
            op,args="cmpi",(rn,((w>>10)&4095)<<(12 if shift else 0))
        elif w&0xffe0fc1f==0xeb00001f:
            op,args="cmpr",(rn,rm)
        elif w&0xffe0fc00 in (0xab000000,0x8b000000):
            op,args=("adds" if w&0xffe0fc00==0xab000000 else "add"),(rd,rn,rm)
        elif w&0xff000010==0x54000000:
            imm=(w>>5)&0x7ffff
            if imm&0x40000:imm-=1<<19
            cond=w&15;require(cond in (2,8),"unreviewed conditional branch")
            op,args="bcond",(cond,pc+imm*4)
        elif w&0xff000000==0xb4000000:
            imm=(w>>5)&0x7ffff
            if imm&0x40000:imm-=1<<19
            op,args="cbz",(rd,pc+imm*4)
        elif w&0xffc00000==0x39400000:
            require((w>>10)&4095==0,"only exact zero-offset unsigned byte load")
            op,args="ldrb",(rd,rn)
        elif w&0xff800000==0xd2800000:
            op,args="movz",(rd,((w>>5)&65535)<<(((w>>21)&3)*16))
        elif w==0xd65f03c0:
            op,args="ret",()
        else:require(False,"unreviewed A64 word at "+str(pc))
        if op in ("bcond","cbz"):
            require(pc<args[-1]<len(text) and args[-1]%4==0,"only forward aligned branch into complete function")
        words[pc]=(op,args)
    return words


def paths(words,z,ctx,initial,memory,budget):
    """Independent finite symbolic execution of register/flag/byte-read effects."""
    bv=lambda v:z.BitVecVal(v,64,ctx=ctx)
    queue=[(0,list(initial),None,None,z.BoolVal(True,ctx=ctx),[],0)]
    result=[];seen=set()
    def reg(i):
        require(0<=i<18,"body must not read/write SP, reserved or nonvolatile/LR register")
        return i
    while queue:
        budget.check()
        pc,registers,carry,zero,condition,reads,count=queue.pop()
        require(pc in words and count<=64 and len(queue)+len(result)<=128,"bounded complete acyclic execution required")
        seen.add(pc);op,args=words[pc];nxt=pc+4;count+=1
        def push(at,cond):
            queue.append((at,list(registers),carry,zero,z.simplify(z.And(condition,cond)),list(reads),count))
        if op=="ret":
            result.append({"condition":condition,"result":registers[0],"reads":reads,"registers":registers,
                           "ret_lr":registers[30]})
            continue
        if op in ("cmpi","cmpr"):
            a=registers[reg(args[0])];b=bv(args[1]) if op=="cmpi" else registers[reg(args[1])]
            carry=z.UGE(a,b);zero=a==b
        elif op in ("adds","add"):
            dst,left,right=args;a=registers[reg(left)];b=registers[reg(right)]
            val=a+b;registers[reg(dst)]=z.simplify(val)
            if op=="adds":
                carry=z.ULT(val,a);zero=val==bv(0)
        elif op=="movz":
            dst,val=args;registers[reg(dst)]=bv(val)
        elif op=="ldrb":
            dst,base=args;address=registers[reg(base)]
            reads.append(address);registers[reg(dst)]=z.ZeroExt(56,z.Select(memory,address))
        elif op=="cbz":
            source,target=args;cond=registers[reg(source)]==bv(0)
            push(target,cond);push(nxt,z.Not(cond));continue
        elif op=="bcond":
            selector,target=args;require(carry is not None and zero is not None,"branch reads undefined condition flags")
            cond=carry if selector==2 else z.And(carry,z.Not(zero))
            push(target,cond);push(nxt,z.Not(cond));continue
        else:require(False,"unmodeled execution")
        queue.append((nxt,registers,carry,zero,condition,reads,count))
    require(seen==set(words) and result,"all supplied text must be explored, all paths return")
    return result


def validate_arm64_readbuf_leaf_object(source,obj,*,target,timeout_ms=15000):
    budget=Budget(timeout_ms)
    report={"schema":"hepta.hia.arm64-readonly-byte-leaf-object-proof.v1","profile":PROFILE,
            "ok":False,"status":"unknown","claims":{},"obligations":[],
            "scope":{"supplied_object_only":True,"re_emission_used":False,"native_execution_observed":False,
                     "final_image_checked":False,"loaded_image_checked":False,"whole_abi_proved":False,
                     "execution_authorized":False,"pointer_provenance_or_liveness_proved":False},
            "assumptions":["AAPCS64 x0=readonly pointer,x1=LP64 uint64 extent,x2=usize index; x0 result is packed ABI/Core u32.",
                           "For numerically admitted nonempty range the caller actually supplies live readable immutable bytes for the synchronous call; numeric guards do not authenticate provenance, liveness, concurrency, tags or mapping.",
                           "Model memory is an arbitrary byte array; valid caller return LR and unchanged complete input code mapping assumed.",
                           "Trusted identified Python/Z3/Core decoder and symbolic byte-array model only; no full ISA, whole ABI, speculation, concurrent writes, faults, FFI ownership, or execution safety theorem."]}
    try:
        report["checker_before"]=identity(budget)
        checked,name,sentinel=admit(source)
        text,binding=bind_arm64_scalar_module_object(obj,(name,),target)
        report.update(core_sha256=checked.sha256,input_sha256=sha256(source).hexdigest(),object_binding=binding,
                      extent=EXTENT,core_miss_sentinel=sentinel)
        words=decode(text)
        import z3 as z
        report["solver_before"]=_solver_identity(z,budget)
        ctx=z.Context();initial=tuple(z.BitVec("entry_x"+str(i),64,ctx=ctx) for i in range(31));ptr,length,index=initial[:3]
        memory=z.Array("caller_bytes",z.BitVecSort(64,ctx=ctx),z.BitVecSort(8,ctx=ctx))
        bv=lambda v:z.BitVecVal(v,64,ctx=ctx)
        outcomes=paths(words,z,ctx,initial,memory,budget)
        over_extent=z.UGT(length,bv(EXTENT))
        null=z.And(length!=bv(0),ptr==bv(0))
        wrap=z.And(length!=bv(0),z.ULT(ptr+length,ptr))
        read=z.And(z.Not(over_extent),z.Not(null),z.Not(wrap),z.ULT(index,length))
        expected=z.If(over_extent,bv(ABI_EXTENT<<32),
                    z.If(null,bv(ABI_NULL<<32),z.If(wrap,bv(ABI_ADDRESS<<32),
                        z.If(z.ULT(index,length),z.ZeroExt(56,z.Select(memory,ptr+index)),bv(sentinel)))))
        output_faults=[];access_faults=[];abi_faults=[]
        for r in outcomes:
            where=r["condition"]
            output_faults.append(z.And(where,r["result"]!=expected))
            if len(r["reads"])==1:
                a=r["reads"][0];bad=z.Or(z.Not(read),a!=ptr+index,z.ULT(a,ptr),z.UGE(a,ptr+length))
            elif len(r["reads"])==0:bad=read
            else:bad=z.BoolVal(True,ctx=ctx)
            access_faults.append(z.And(where,bad))
            abi_faults.append(z.And(where,z.Or(*(r["registers"][i]!=initial[i] for i in range(18,31)),
                                               r["ret_lr"]!=initial[30])))
        report["decoded_words"]=len(words);report["symbolic_return_paths"]=len(outcomes)
        obligations=(
            ("complete_all_numeric_input_path_coverage",z.Not(z.Or(*(r["condition"] for r in outcomes)))),
            ("all_input_packed_return_matches_guarded_Core_and_ABI",z.Or(*output_faults)),
            ("exactly_one_in_range_read_or_zero_reads_no_caller_writes",z.Or(*access_faults)),
            ("integer_callee_state_and_LR_preserved_no_SP_access",z.Or(*abi_faults)),
        )
        for label,formula in obligations:
            solver=z.Solver(ctx=ctx);solver.add(formula);query=solver.to_smt2()
            require(len(query.encode())<=1024*1024,"bounded proof query")
            row={"name":label,"expected":"unsat","smt2":query,"smt2_sha256":sha256(query.encode()).hexdigest()}
            report["obligations"].append(row);solver.set(timeout=budget.remaining_ms());status=str(solver.check())
            row["result"]=status;budget.check()
            if status!="unsat":
                report["status"]="refuted" if status=="sat" else "unknown"
                report["error"]={"obligation":label};return report
        report["solver_after"]=_solver_identity(z,budget);report["checker_after"]=identity(budget)
        require(report["solver_before"]==report["solver_after"] and report["checker_before"]==report["checker_after"],"stable proof identities required")
        budget.check()
        report.update(ok=True,status="smt_validated_not_executed",claims={"complete_object_and_text_bound":True,
                       "all_numeric_inputs_validated":True,"exact_guarded_core_byte_or_sentinel_and_ABI_status":True,
                       "zero_or_one_bounds_checked_caller_byte_read_no_caller_writes":True,
                       "modeled_integer_callee_state_and_return_preserved":True})
    except Exception as error:
        report.update(ok=False,claims={},status="unsupported" if isinstance(error,(ReadbufRejected,ValueError)) else "unknown",
                      error={"type":type(error).__name__,"message":str(error)})
    return report
