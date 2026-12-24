"""Independent supplied ARM64 disjoint four-byte copy guard/leaf semantics."""
from __future__ import annotations
from hashlib import sha256
from pathlib import Path
import struct

from .hia_program import verify_program
from .hia_arm64_scalar_module_validation import bind_arm64_scalar_module_object
from .hia_arm64_object_validation import Budget, _checker_identity, _solver_identity, capture_regular

PROFILE="hepta.hia.arm64-disjoint-four-byte-copy-leaf-supplied-object.v1"
EXTENT=4096
ABI_EXTENT=1
ABI_NULL=2
ABI_ADDRESS=3
ABI_ALIAS=4


class Copy4Rejected(ValueError):
    pass


def require(ok,why):
    if not ok:raise Copy4Rejected("E_HIA_ARM64_COPY4_LEAF: "+why)


def admit(source):
    """Exact primitive v8 two-loan guarded fixed-four-byte copy_range."""
    require(type(source) is bytes and 0<len(source)<=131072,"immutable bounded Core bytes required")
    checked=verify_program(source);doc=checked.as_dict()
    require(checked.structured_bytes is None and doc["schema"]=="hepta.hia.program.v8"
            and len(doc["functions"])==1,"one primitive v8 function required")
    fn=doc["functions"][0];types=["readbuf","mutbuf","usize","usize"]
    require(set(fn)=={"name","params","returns","effects","entry","blocks"} and
            fn["name"] not in {"main","start","_start","_init","_fini","__gmon_start__","__cxa_finalize","__dso_handle"}
            and not fn["name"].startswith("__")
            and [p["type"] for p in fn["params"]]==types
            and fn["returns"]==["u32"] and fn["effects"]==["read","write","trap"] and len(fn["blocks"])==3,
            "exact readbuf/mutbuf/two usize guarded-copy shape required")
    blocks={b["id"]:b for b in fn["blocks"]}
    entry=blocks[fn["entry"]];src,dst,si,di=(p["name"] for p in entry["params"])
    require(entry["params"]==fn["params"] and len(entry["ops"])==12 and entry["term"]["op"]=="branch",
            "exact guarded entry/branch shape required")
    def single(op,name,args,typ,attrs):
        require(op["op"]==name and op["args"]==args and op["attrs"]==attrs
                and len(op["out"])==1 and op["out"][0]["type"]==typ,"exact operation/operand/type shape differs")
        return op["out"][0]["name"]
    slen=single(entry["ops"][0],"buffer.len",[src],"usize",{})
    dlen=single(entry["ops"][1],"buffer.len",[dst],"usize",{})
    four=single(entry["ops"][2],"const",[],"usize",{"value":4})
    s_len=single(entry["ops"][3],"compare.ge",[slen,four],"bool",{})
    d_len=single(entry["ops"][4],"compare.ge",[dlen,four],"bool",{})
    s_rem=single(entry["ops"][5],"int.sub.wrap",[slen,four],"usize",{})
    d_rem=single(entry["ops"][6],"int.sub.wrap",[dlen,four],"usize",{})
    s_idx=single(entry["ops"][7],"compare.le",[si,s_rem],"bool",{})
    d_idx=single(entry["ops"][8],"compare.le",[di,d_rem],"bool",{})
    s_ok=single(entry["ops"][9],"bool.and",[s_len,s_idx],"bool",{})
    d_ok=single(entry["ops"][10],"bool.and",[d_len,d_idx],"bool",{})
    cond=single(entry["ops"][11],"bool.and",[s_ok,d_ok],"bool",{})
    term=entry["term"]
    require(term["cond"]==cond and term["then"]["args"]==term["else"]["args"]==[src,dst,si,di]
            and len({entry["id"],term["then"]["target"],term["else"]["target"]})==3,
            "guard must pass both original loans and index operands")
    good=blocks[term["then"]["target"]];miss=blocks[term["else"]["target"]]
    require([p["type"] for p in good["params"]]==[p["type"] for p in miss["params"]]==types
            and good["term"]["op"]==miss["term"]["op"]=="ret"
            and len(good["ops"])==3 and len(miss["ops"])==1,"exact four-byte copy_range and no-access miss")
    source_view,target_view,source_at,target_at=(p["name"] for p in good["params"])
    count=single(good["ops"][0],"const",[],"usize",{"value":4})
    require(good["ops"][1]=={"op":"buffer.copy_range","args":[target_view,source_view,target_at,source_at,count],"attrs":{},"out":[]},
            "exact original cross-owner four-byte range copy operand order")
    result=single(good["ops"][2],"const",[],"u32",{"value":0})
    require(good["term"]["values"]==[result],"successful copy must return zero")
    op=miss["ops"][0];sentinel=op["attrs"].get("value")
    require(type(sentinel) is int and 256<=sentinel<=65535,"Core miss sentinel must be nonzero in bounded u16 range")
    reject=single(op,"const",[],"u32",{"value":sentinel})
    require(miss["term"]["values"]==[reject],"miss must return exact source sentinel without memory access")
    return checked,fn["name"],sentinel


def identity(budget):
    path=Path(__file__).absolute();binder=path.with_name("hia_arm64_scalar_module_validation.py")
    require(not path.is_symlink() and not binder.is_symlink(),"ordinary checker sources")
    return {"common":_checker_identity(budget),"checker":capture_regular(path,8*1024*1024,budget),
            "binder":capture_regular(binder,8*1024*1024,budget)}


def decode(text):
    """Every supplied word: integer guards, byte load/store offsets 0..3 and RET."""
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
        elif w&0xffc00000==0xd1000000:
            op,args="subi",(rd,rn,(w>>10)&4095)
        elif w&0xff000010==0x54000000:
            imm=(w>>5)&0x7ffff
            if imm&0x40000:imm-=1<<19
            cond=w&15;require(cond in (2,3,8),"unreviewed conditional branch")
            op,args="bcond",(cond,pc+imm*4)
        elif w&0xff000000==0xb4000000:
            imm=(w>>5)&0x7ffff
            if imm&0x40000:imm-=1<<19
            op,args="cbz",(rd,pc+imm*4)
        elif w&0xffc00000 in (0x39000000,0x39400000):
            offset=(w>>10)&4095;require(0<=offset<4,"only reviewed four byte offsets admitted")
            op,args=("strb" if w&0xffc00000==0x39000000 else "ldrb"),(rd,rn,offset)
        elif w&0xff800000==0xd2800000:
            op,args="movz",(rd,((w>>5)&65535)<<(((w>>21)&3)*16))
        elif w==0xd65f03c0:
            op,args="ret",()
        else:require(False,"unreviewed A64 word at "+str(pc))
        if op in ("bcond","cbz"):require(pc<args[-1]<len(text) and args[-1]%4==0,"forward aligned in-body branch required")
        words[pc]=(op,args)
    return words


def paths(words,z,ctx,initial,memory,budget):
    """Symbolic complete supplied-byte execution including full caller memory and ordered access trace."""
    bv=lambda v:z.BitVecVal(v,64,ctx=ctx)
    queue=[(0,list(initial),None,None,z.BoolVal(True,ctx=ctx),memory,[],0)]
    result=[];seen=set()
    def reg(i):
        require(0<=i<18,"body must not read/write SP, reserved or nonvolatile/LR register")
        return i
    while queue:
        budget.check()
        pc,registers,carry,zero,condition,mem,accesses,count=queue.pop()
        require(pc in words and count<=64 and len(queue)+len(result)<=128,"bounded complete acyclic execution")
        seen.add(pc);op,args=words[pc];nxt=pc+4;count+=1
        def push(at,cond):
            queue.append((at,list(registers),carry,zero,z.simplify(z.And(condition,cond)),mem,list(accesses),count))
        if op=="ret":
            result.append({"condition":condition,"result":registers[0],"memory":mem,"accesses":accesses,
                           "registers":registers,"ret_lr":registers[30]})
            continue
        if op in ("cmpi","cmpr"):
            a=registers[reg(args[0])];b=bv(args[1]) if op=="cmpi" else registers[reg(args[1])]
            carry=z.UGE(a,b);zero=a==b
        elif op in ("adds","add"):
            dst,left,right=args;a=registers[reg(left)];b=registers[reg(right)]
            val=a+b;registers[reg(dst)]=z.simplify(val)
            if op=="adds":carry=z.ULT(val,a);zero=val==bv(0)
        elif op=="subi":
            dst,source,imm=args;registers[reg(dst)]=z.simplify(registers[reg(source)]-bv(imm))
        elif op=="movz":
            dst,val=args;registers[reg(dst)]=bv(val)
        elif op=="ldrb":
            data,base,offset=args;address=z.simplify(registers[reg(base)]+bv(offset),som=True)
            byte=z.Select(mem,address);registers[reg(data)]=z.ZeroExt(56,byte)
            accesses.append(("read",address,byte))
        elif op=="strb":
            data,base,offset=args;address=z.simplify(registers[reg(base)]+bv(offset),som=True)
            byte=z.Extract(7,0,registers[reg(data)])
            accesses.append(("write",address,byte));mem=z.Store(mem,address,byte)
        elif op=="cbz":
            source,target=args;cond=registers[reg(source)]==bv(0)
            push(target,cond);push(nxt,z.Not(cond));continue
        elif op=="bcond":
            selector,target=args;require(carry is not None and zero is not None,"branch reads undefined flags")
            cond=carry if selector==2 else (z.Not(carry) if selector==3 else z.And(carry,z.Not(zero)))
            push(target,cond);push(nxt,z.Not(cond));continue
        else:require(False,"unmodeled execution")
        queue.append((nxt,registers,carry,zero,condition,mem,accesses,count))
    require(seen==set(words) and result,"all supplied text explored, all paths return")
    return result


def validate_arm64_copy4_leaf_object(source,obj,*,target,timeout_ms=15000):
    budget=Budget(timeout_ms)
    report={"schema":"hepta.hia.arm64-disjoint-four-byte-copy-leaf-object-proof.v1","profile":PROFILE,
            "ok":False,"status":"unknown","claims":{},"obligations":[],
            "scope":{"supplied_object_only":True,"re_emission_used":False,"native_execution_observed":False,
                     "final_image_checked":False,"loaded_image_checked":False,"whole_abi_proved":False,
                     "execution_authorized":False,"pointer_liveness_or_exclusive_ownership_proved":False},
            "assumptions":["AAPCS64 X0=read-only source pointer,X1=LP64 source length,X2=exclusive destination pointer,X3=destination length,X4=source usize index,X5=destination usize index; packed ABI status high32/Core u32 low32 in X0.",
                           "Numerically admitted source range must be live readable/immutable and destination range live writable/exclusive for the entire synchronous call. Half-open address disjointness is numeric only; no physical aliases, concurrent accesses, ownership transfer or lifetime authentication.",
                           "Arbitrary byte-array memory model, valid return LR and unchanged complete executable text mapping; numeric checks alone cannot authenticate actual native pointer provenance, liveness, tags, mapping or exclusivity.",
                           "Trusted identified Python/Z3/Core/object and instruction models only, no full ISA/ABI theorem, speculative effects, faults, FFI or process safety claim."]}
    try:
        report["checker_before"]=identity(budget)
        checked,name,sentinel=admit(source)
        text,binding=bind_arm64_scalar_module_object(obj,(name,),target)
        report.update(core_sha256=checked.sha256,input_sha256=sha256(source).hexdigest(),object_binding=binding,
                      extent=EXTENT,core_miss_sentinel=sentinel)
        words=decode(text)
        import z3 as z
        report["solver_before"]=_solver_identity(z,budget)
        ctx=z.Context();initial=tuple(z.BitVec("entry_x"+str(i),64,ctx=ctx) for i in range(31))
        src,slen,dst,dlen,si,di=initial[:6]
        memory=z.Array("caller_bytes",z.BitVecSort(64,ctx=ctx),z.BitVecSort(8,ctx=ctx))
        bv=lambda v:z.BitVecVal(v,64,ctx=ctx)
        outcomes=paths(words,z,ctx,initial,memory,budget)
        def descriptor(p,n):
            return z.If(z.UGT(n,bv(EXTENT)),bv(ABI_EXTENT<<32),
                   z.If(z.And(n!=bv(0),p==bv(0)),bv(ABI_NULL<<32),
                   z.If(z.And(n!=bv(0),z.ULT(p+n,p)),bv(ABI_ADDRESS<<32),bv(0))))
        s_status=descriptor(src,slen);d_status=descriptor(dst,dlen)
        alias=z.And(slen!=bv(0),dlen!=bv(0),z.ULT(src,dst+dlen),z.ULT(dst,src+slen))
        inrange=z.And(z.UGE(slen,bv(4)),z.UGE(dlen,bv(4)),z.ULE(si,slen-bv(4)),z.ULE(di,dlen-bv(4)))
        copy=z.And(s_status==bv(0),d_status==bv(0),z.Not(alias),inrange)
        expected=z.If(s_status!=bv(0),s_status,z.If(d_status!=bv(0),d_status,
                     z.If(alias,bv(ABI_ALIAS<<32),z.If(inrange,bv(0),bv(sentinel)))))
        values=[z.Select(memory,z.simplify(src+si+bv(i),som=True)) for i in range(4)]
        changed=memory
        for i,value in enumerate(values):changed=z.Store(changed,dst+di+bv(i),value)
        expected_memory=z.If(copy,changed,memory)
        result_fault=[];memory_fault=[];access_fault=[];abi_fault=[]
        for r in outcomes:
            where=r["condition"]
            result_fault.append(z.And(where,r["result"]!=expected))
            memory_fault.append(z.And(where,r["memory"]!=expected_memory))
            trace=r["accesses"]
            if len(trace)==8 and [a[0] for a in trace]==["read"]*4+["write"]*4:
                faults=[z.Not(copy)]
                for i in range(4):
                    _,ra,rv=trace[i];_,wa,wv=trace[4+i]
                    faults.extend((ra!=src+si+bv(i),wa!=dst+di+bv(i),rv!=values[i],wv!=values[i]))
                bad=z.Or(*faults)
            elif len(trace)==0:bad=copy
            else:bad=z.BoolVal(True,ctx=ctx)
            access_fault.append(z.And(where,bad))
            abi_fault.append(z.And(where,z.Or(*(r["registers"][i]!=initial[i] for i in range(18,31)),
                                               r["ret_lr"]!=initial[30])))
        # Independently prove the common range arithmetic lemma for every
        # uint64 pointer/length/index and any of the four byte offsets.
        # Combined with exact address trace and copy predicate above, this
        # covers both descriptors without a duplicated bit-blasted address
        # inequality for every symbolic branch/access pair.
        p,n,i,k=(z.BitVec("bounded_"+name,64,ctx=ctx) for name in ("ptr","len","index","byte"))
        end=p+n;a=p+i+k
        range_assumptions=z.And(p!=bv(0),z.UGE(n,bv(4)),z.ULE(n,bv(EXTENT)),
                                z.UGE(end,p),z.ULE(i,n-bv(4)),z.ULE(k,bv(3)))
        range_fault=z.And(range_assumptions,z.Or(z.ULT(a,p),z.UGE(a,end)))
        report["decoded_words"]=len(words);report["symbolic_return_paths"]=len(outcomes)
        obligations=(
            ("complete_all_numeric_input_path_coverage",z.Not(z.Or(*(r["condition"] for r in outcomes)))),
            ("all_input_packed_return_matches_guarded_Core_and_ABI",z.Or(*result_fault)),
            ("full_caller_memory_equals_fixed_four_byte_Core_copy_or_unchanged",z.Or(*memory_fault)),
            ("ordered_exactly_four_reads_then_four_stores_or_zero_accesses",z.Or(*access_fault)),
            ("common_all_uint64_descriptor_four_byte_address_range_lemma",range_fault),
            ("integer_callee_state_and_LR_preserved_no_SP_access",z.Or(*abi_fault)),
        )
        for label,formula in obligations:
            solver=z.Solver(ctx=ctx);solver.add(z.simplify(formula,som=True));query=solver.to_smt2()
            require(len(query.encode())<=1024*1024,"bounded proof query")
            row={"name":label,"expected":"unsat","smt2":query,"smt2_sha256":sha256(query.encode()).hexdigest()}
            report["obligations"].append(row);solver.set(timeout=budget.remaining_ms())
            status=str(solver.check());row["result"]=status;budget.check()
            if status!="unsat":
                report["status"]="refuted" if status=="sat" else "unknown"
                report["error"]={"obligation":label};return report
        report["solver_after"]=_solver_identity(z,budget);report["checker_after"]=identity(budget)
        require(report["solver_before"]==report["solver_after"] and report["checker_before"]==report["checker_after"],"stable proof identities")
        budget.check()
        report.update(ok=True,status="smt_validated_not_executed",claims={"complete_object_and_text_bound":True,
                       "all_numeric_inputs_validated":True,"exact_guarded_core_status_and_ABI_status":True,
                       "full_caller_memory_exact_update_or_unchanged":True,
                       "exact_four_bounds_checked_reads_then_four_stores_or_zero_accesses":True,
                       "modeled_integer_callee_state_and_return_preserved":True})
    except Exception as error:
        report.update(ok=False,claims={},status="unsupported" if isinstance(error,(Copy4Rejected,ValueError)) else "unknown",
                      error={"type":type(error).__name__,"message":str(error)})
    return report
