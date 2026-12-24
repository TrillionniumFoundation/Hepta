"""Independent supplied ARM64 bounded dynamic disjoint copy guard/leaf semantics."""
from __future__ import annotations
from hashlib import sha256
from pathlib import Path
import struct

from .hia_program import verify_program
from .hia_arm64_scalar_module_validation import bind_arm64_scalar_module_object
from .hia_arm64_object_validation import Budget, _checker_identity, _solver_identity, capture_regular

PROFILE="hepta.hia.arm64-bounded-dynamic-disjoint-copy-leaf-supplied-object.v1"
EXTENT=4096
COUNT_CAP=64
SCRATCH_BYTES=64
ABI_EXTENT=1
ABI_NULL=2
ABI_ADDRESS=3
ABI_ALIAS=4


class DynamicCopyRejected(ValueError):
    pass


def require(ok,why):
    if not ok:raise DynamicCopyRejected("E_HIA_ARM64_DYNAMIC_COPY_LEAF: "+why)


def admit(source):
    """Exact primitive v8 two-loan guarded bounded variable-count copy_range."""
    require(type(source) is bytes and 0<len(source)<=131072,"immutable bounded Core bytes required")
    checked=verify_program(source);doc=checked.as_dict()
    require(checked.structured_bytes is None and doc["schema"]=="hepta.hia.program.v8"
            and len(doc["functions"])==1,"one primitive v8 function required")
    fn=doc["functions"][0];types=["readbuf","mutbuf","usize","usize","usize"]
    require(set(fn)=={"name","params","returns","effects","entry","blocks"} and
            fn["name"] not in {"main","start","_start","_init","_fini","__gmon_start__","__cxa_finalize","__dso_handle"}
            and not fn["name"].startswith("__")
            and [p["type"] for p in fn["params"]]==types
            and fn["returns"]==["u32"] and fn["effects"]==["read","write","trap"] and len(fn["blocks"])==3,
            "exact readbuf/mutbuf/three usize guarded-copy shape required")
    blocks={b["id"]:b for b in fn["blocks"]}
    entry=blocks[fn["entry"]];src,dst,si,di,count=(p["name"] for p in entry["params"])
    require(entry["params"]==fn["params"] and len(entry["ops"])==14 and entry["term"]["op"]=="branch",
            "exact guarded entry/branch shape required")
    def single(op,name,args,typ,attrs):
        require(op["op"]==name and op["args"]==args and op["attrs"]==attrs
                and len(op["out"])==1 and op["out"][0]["type"]==typ,"exact operation/operand/type shape differs")
        return op["out"][0]["name"]
    slen=single(entry["ops"][0],"buffer.len",[src],"usize",{})
    dlen=single(entry["ops"][1],"buffer.len",[dst],"usize",{})
    cap=single(entry["ops"][2],"const",[],"usize",{"value":COUNT_CAP})
    cap_ok=single(entry["ops"][3],"compare.le",[count,cap],"bool",{})
    s_off=single(entry["ops"][4],"compare.le",[si,slen],"bool",{})
    d_off=single(entry["ops"][5],"compare.le",[di,dlen],"bool",{})
    s_rem=single(entry["ops"][6],"int.sub.wrap",[slen,si],"usize",{})
    d_rem=single(entry["ops"][7],"int.sub.wrap",[dlen,di],"usize",{})
    s_cnt=single(entry["ops"][8],"compare.le",[count,s_rem],"bool",{})
    d_cnt=single(entry["ops"][9],"compare.le",[count,d_rem],"bool",{})
    s_ok=single(entry["ops"][10],"bool.and",[s_off,s_cnt],"bool",{})
    d_ok=single(entry["ops"][11],"bool.and",[d_off,d_cnt],"bool",{})
    sd_ok=single(entry["ops"][12],"bool.and",[s_ok,d_ok],"bool",{})
    cond=single(entry["ops"][13],"bool.and",[cap_ok,sd_ok],"bool",{})
    term=entry["term"]
    require(term["cond"]==cond and term["then"]["args"]==term["else"]["args"]==[src,dst,si,di,count]
            and len({entry["id"],term["then"]["target"],term["else"]["target"]})==3,
            "guard must pass both original loans and index operands")
    good=blocks[term["then"]["target"]];miss=blocks[term["else"]["target"]]
    require([p["type"] for p in good["params"]]==[p["type"] for p in miss["params"]]==types
            and good["term"]["op"]==miss["term"]["op"]=="ret"
            and len(good["ops"])==2 and len(miss["ops"])==1,"exact bounded variable-count copy_range and no-access miss")
    source_view,target_view,source_at,target_at,n=(p["name"] for p in good["params"])
    require(good["ops"][0]=={"op":"buffer.copy_range","args":[target_view,source_view,target_at,source_at,n],"attrs":{},"out":[]},
            "exact original dynamic range copy operand order")
    result=single(good["ops"][1],"const",[],"u32",{"value":0})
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
    """Decode every supplied word, including loop/SP operations; roles checked separately."""
    require(type(text) is bytes and 0<len(text)<=512 and len(text)%4==0,"bounded aligned actual text")
    words={}
    for pc in range(0,len(text),4):
        w=struct.unpack_from("<I",text,pc)[0];rd=w&31;rn=(w>>5)&31;rm=(w>>16)&31
        if w&0xff00001f==0xf100001f:
            shift=(w>>22)&1
            require(not w&(1<<23),"unsupported compare immediate form")
            op,args="cmpi",(rn,((w>>10)&4095)<<(12 if shift else 0))
        elif w&0xffe0fc1f==0xeb00001f:
            op,args="cmpr",(rn,rm)
        elif w&0xffe0fc00 in (0xab000000,0x8b000000,0xcb000000):
            op,args={0xab000000:"adds",0x8b000000:"add",0xcb000000:"subr"}[w&0xffe0fc00],(rd,rn,rm)
        elif w&0xffc00000 in (0xd1000000,0x91000000):
            op,args=("subi" if w&0xffc00000==0xd1000000 else "addi"),(rd,rn,(w>>10)&4095)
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
            offset=(w>>10)&4095;require(offset==0,"only reviewed exact zero-offset byte access admitted")
            op,args=("strb" if w&0xffc00000==0x39000000 else "ldrb"),(rd,rn,offset)
        elif w&0xff800000==0xd2800000:
            op,args="movz",(rd,((w>>5)&65535)<<(((w>>21)&3)*16))
        elif w==0xd65f03c0:
            op,args="ret",()
        else:require(False,"unreviewed A64 word at "+str(pc))
        if op in ("bcond","cbz"):require(0<=args[-1]<len(text) and args[-1]!=pc and args[-1]%4==0,"bounded aligned actual branch required")
        words[pc]=(op,args)
    return words


def structure(words):
    """Recognize exact decoded two-loop byte snapshot/restore contract."""
    alloc=[pc for pc,w in words.items() if w==("subi",(31,31,SCRATCH_BYTES))]
    require(len(alloc)==1,"one exact aligned scratch allocation required")
    start=alloc[0]-8
    require(start>0,"copy path must follow guard prefix")
    preamble=[("add",(9,0,4)),("add",(10,2,5)),("subi",(31,31,SCRATCH_BYTES)),
              ("addi",(14,31,0)),("movz",(11,0))]
    def exact(pc,rows):
        for i,row in enumerate(rows):
            require(words.get(pc+i*4)==row,"decoded operation/operand/control contract differs at "+str(pc+i*4))
        return pc+4*len(rows)
    read=exact(start,preamble)
    after_read=exact(read,[("add",(12,9,11)),("ldrb",(13,12,0)),("add",(12,14,11)),("strb",(13,12,0)),
                          ("addi",(11,11,1)),("cmpr",(11,6)),("bcond",(3,read))])
    write=exact(after_read,[("movz",(11,0))])
    restore=exact(write,[("add",(12,14,11)),("ldrb",(13,12,0)),("add",(12,10,11)),("strb",(13,12,0)),
                        ("addi",(11,11,1)),("cmpr",(11,6)),("bcond",(3,write))])
    success=exact(restore,[("addi",(31,31,SCRATCH_BYTES))])
    tail=exact(success,[("movz",(0,0)),("ret",())])
    # Return tails are ordinary symbolic prefix terminal paths; body is
    # completely bound by exact structure. No prefix may enter its interior.
    require(all(pc in words for pc in range(start,success,4)),"complete scratch and loop instruction region")
    return {"start":start,"read_loop":read,"write_loop":write,"restore":restore,"success":success,
            "tail":tail,"scratch_bytes":SCRATCH_BYTES}


def prefix_paths(words,layout,z,ctx,initial,budget):
    bv=lambda v:z.BitVecVal(v,64,ctx=ctx)
    queue=[(0,list(initial),None,None,z.BoolVal(True,ctx=ctx),0)]
    result=[];seen=set();start=layout["start"];success=layout["success"]
    def reg(i):
        require(0<=i<18,"prefix must not access SP, reserved or nonvolatile/LR register")
        return i
    while queue:
        budget.check();pc,regs,carry,zero,where,steps=queue.pop()
        require(steps<=64 and len(queue)+len(result)<=128 and pc in words,"bounded complete prefix")
        if pc==start:
            result.append({"condition":where,"loop":True,"result":bv(0),"registers":regs});continue
        require(not start<=pc<success,"prefix cannot enter loop interior or scratch epilogue")
        seen.add(pc);op,args=words[pc];nxt=pc+4;steps+=1
        def push(dest,cond):
            require(dest>pc and (dest==start or not start<=dest<success),"prefix forward-only and no interior branch")
            queue.append((dest,list(regs),carry,zero,z.simplify(z.And(where,cond)),steps))
        if op=="ret":
            result.append({"condition":where,"loop":False,"result":regs[0],"registers":regs});continue
        if op in ("cmpi","cmpr"):
            a=regs[reg(args[0])];b=bv(args[1]) if op=="cmpi" else regs[reg(args[1])]
            carry=z.UGE(a,b);zero=a==b
        elif op in ("adds","add","subr"):
            dst,left,right=args;a,b=regs[reg(left)],regs[reg(right)]
            val=a-b if op=="subr" else a+b;regs[reg(dst)]=z.simplify(val)
            if op=="adds":carry=z.ULT(val,a);zero=val==bv(0)
        elif op=="movz":
            dst,val=args;regs[reg(dst)]=bv(val)
        elif op=="cbz":
            source,dest=args;cond=regs[reg(source)]==bv(0);push(dest,cond);push(nxt,z.Not(cond));continue
        elif op=="bcond":
            selector,dest=args;require(carry is not None and zero is not None,"defined prefix compare flags")
            cond=carry if selector==2 else (z.Not(carry) if selector==3 else z.And(carry,z.Not(zero)))
            push(dest,cond);push(nxt,z.Not(cond));continue
        else:require(False,"unreviewed prefix op including data or SP access")
        push(nxt,z.BoolVal(True,ctx=ctx))
    require(seen==set(words)-set(range(start,success,4)) and result,"all prefix/tails reached and all supplied loop words structurally bound")
    return result


def validate_arm64_dynamic_copy_leaf_object(source,obj,*,target,timeout_ms=15000):
    """Exact supplied-word guard proof and complete bounded two-loop induction."""
    budget=Budget(timeout_ms)
    report={"schema":"hepta.hia.arm64-bounded-dynamic-disjoint-copy-leaf-object-proof.v1","profile":PROFILE,
            "ok":False,"status":"unknown","claims":{},"obligations":[],
            "scope":{"supplied_object_only":True,"re_emission_used":False,"native_execution_observed":False,
                     "final_image_checked":False,"loaded_image_checked":False,"whole_abi_proved":False,
                     "execution_authorized":False,"pointer_liveness_or_exclusive_ownership_proved":False,
                     "generic_loop_proved":False},
            "assumptions":["AAPCS64 X0=src,X1=slen,X2=dst,X3=dlen,X4=src index,X5=dst index,X6=usize count; packed status high32/Core u32 low32.",
                           "Actual caller supplies live immutable readable source and exclusive writable destination ranges, and valid aligned 64-byte private stack scratch below SP, disjoint in physical and numerical address space from both caller ranges, with no concurrent modifications/interference.",
                           "Unchanged actual executable text mapping, valid public LR; arbitrary caller byte-array and independent stack scratch byte-array, identified Python/Z3/Core/instruction models. Numeric checks do not authenticate mapping, pointer/owner provenance, memory liveness or physical alias.",
                           "No complete ISA/ABI, faults, unwind, speculation, FP/SIMD, FFI, generic loop or arbitrary memory safety claim."]}
    try:
        report["checker_before"]=identity(budget);checked,name,sentinel=admit(source)
        text,binding=bind_arm64_scalar_module_object(obj,(name,),target);words=decode(text);layout=structure(words)
        report.update(core_sha256=checked.sha256,input_sha256=sha256(source).hexdigest(),
                      object_binding=binding,extent=EXTENT,count_cap=COUNT_CAP,core_miss_sentinel=sentinel,loop_layout=layout,decoded_words=len(words))
        import z3 as z
        report["solver_before"]=_solver_identity(z,budget);ctx=z.Context()
        bv=lambda v:z.BitVecVal(v,64,ctx=ctx)
        initial=tuple(z.BitVec("entry_x"+str(i),64,ctx=ctx) for i in range(31))
        src,slen,dst,dlen,si,di,c=initial[:7]
        def desc(p,n):
            return z.If(z.UGT(n,bv(EXTENT)),bv(ABI_EXTENT<<32),
                   z.If(z.And(n!=bv(0),p==bv(0)),bv(ABI_NULL<<32),
                   z.If(z.And(n!=bv(0),z.ULT(p+n,p)),bv(ABI_ADDRESS<<32),bv(0))))
        ss=desc(src,slen);ds=desc(dst,dlen)
        alias=z.And(slen!=bv(0),dlen!=bv(0),z.ULT(src,dst+dlen),z.ULT(dst,src+slen))
        core_ok=z.And(z.ULE(c,bv(COUNT_CAP)),z.ULE(si,slen),z.ULE(di,dlen),
                      z.ULE(c,slen-si),z.ULE(c,dlen-di))
        numeric_ok=z.And(ss==bv(0),ds==bv(0),z.Not(alias))
        loop_ok=z.And(numeric_ok,core_ok,c!=bv(0))
        expected=z.If(ss!=bv(0),ss,z.If(ds!=bv(0),ds,z.If(alias,bv(ABI_ALIAS<<32),z.If(core_ok,bv(0),bv(sentinel)))))
        paths=prefix_paths(words,layout,z,ctx,initial,budget)
        report["symbolic_prefix_return_or_loop_paths"]=len(paths)
        result_fault=[];reach_fault=[];arg_fault=[];pres_fault=[]
        for path in paths:
            where=path["condition"];rr=path["registers"]
            result_fault.append(z.And(where,path["result"]!=expected))
            reach_fault.append(z.And(where,z.Not(loop_ok) if path["loop"] else loop_ok))
            if path["loop"]:arg_fault.append(z.And(where,z.Or(*(rr[i]!=initial[i] for i in range(7)))))
            pres_fault.append(z.And(where,z.Or(*(rr[i]!=initial[i] for i in range(18,31)))))
        # The structurally decoded loops are proved by induction on the
        # arbitrary uint64 index and arbitrary observed array index/address.
        # No producer source or candidate execution is used in these lemmas.
        count,index,j=(z.BitVec("loop_"+k,64,ctx=ctx) for k in ("count","index","j"))
        nxt=index+bv(1)
        count_ok=z.And(z.UGT(count,bv(0)),z.ULE(count,bv(COUNT_CAP)))
        iter_ok=z.And(count_ok,z.ULT(index,count))
        term_fault=z.Or(z.And(count_ok,z.Not(z.ULT(bv(0),count))),
                        z.And(iter_ok,z.Or(z.ULE(nxt,index),z.UGT(nxt,count),z.UGT(nxt,bv(COUNT_CAP)),
                        z.And(z.Not(z.ULT(nxt,count)),nxt!=count))))
        p,n,o,k,sk,sp=(z.BitVec("range_"+t,64,ctx=ctx) for t in ("ptr","len","offset","caller_byte","scratch_byte","sp"))
        end=p+n;begin=p+o;finish=begin+count;address=begin+k
        range_ok=z.And(p!=bv(0),z.UGT(n,bv(0)),z.ULE(n,bv(EXTENT)),
                       z.UGE(end,p),z.ULE(o,n),z.ULE(count,n-o),count_ok)
        interval_fault=z.And(range_ok,z.Or(z.ULT(begin,p),z.ULT(finish,begin),z.UGT(finish,end)))
        address_fault=z.And(range_ok,z.ULT(k,count),z.Or(z.ULT(address,p),z.UGE(address,end)))
        stack_start=sp-bv(SCRATCH_BYTES);stack_addr=stack_start+sk
        stack_ok=z.And(z.UGE(sp,bv(SCRATCH_BYTES)),sp&bv(15)==bv(0),count_ok,z.ULT(sk,count))
        stack_fault=z.And(stack_ok,z.Or(z.ULT(stack_addr,stack_start),z.UGE(stack_addr,sp),
                                        stack_start&bv(15)!=bv(0),stack_start+bv(SCRATCH_BYTES)!=sp))
        stack_sep=z.Or(z.ULE(end,stack_start),z.UGE(p,sp))
        separation_fault=z.And(range_ok,z.ULT(k,count),stack_ok,stack_sep,address==stack_addr)
        word_sort=z.BitVecSort(64,ctx=ctx);byte_sort=z.BitVecSort(8,ctx=ctx)
        original=z.Array("caller_initial",word_sort,byte_sort)
        scratch=z.Array("private_scratch_before",word_sort,byte_sort)
        current=z.Array("caller_before_write_step",word_sort,byte_sort)
        sb,db,observed=(z.BitVec("array_"+t,64,ctx=ctx) for t in ("src_start","dst_start","address"))
        # Read-loop invariant: every j<index in scratch equals the entry
        # caller source byte. Caller memory is unchanged by this loop
        # structurally; exact actual STRB targets private scratch only.
        snap_hyp=z.Implies(z.ULT(j,index),z.Select(scratch,j)==z.Select(original,sb+j))
        scratch_next=z.Store(scratch,index,z.Select(original,sb+index))
        snapshot_fault=z.Or(z.ULT(j,bv(0)),
            z.And(iter_ok,z.ULT(j,nxt),snap_hyp,z.Select(scratch_next,j)!=z.Select(original,sb+j)))
        # At second-loop entry snapshot is complete by the first loop's
        # unit increment termination. Inductively, for any observed
        # address, all copied prefix bytes come from original source and
        # all other caller bytes equal their original value.
        before_inside=z.And(z.UGE(observed,db),z.ULT(observed,db+index))
        after_inside=z.And(z.UGE(observed,db),z.ULT(observed,db+nxt))
        expected_before=z.If(before_inside,z.Select(original,sb+(observed-db)),z.Select(original,observed))
        expected_after=z.If(after_inside,z.Select(original,sb+(observed-db)),z.Select(original,observed))
        write_hyp=z.And(z.Select(current,observed)==expected_before,
                        z.Select(scratch,index)==z.Select(original,sb+index))
        caller_next=z.Store(current,db+index,z.Select(scratch,index))
        no_wrap=z.And(z.UGE(sb+count,sb),z.UGE(db+count,db))
        write_fault=z.And(iter_ok,no_wrap,write_hyp,z.Select(caller_next,observed)!=expected_after)
        base_fault=z.And(count_ok,no_wrap,z.And(z.UGE(observed,db),z.ULT(observed,db+bv(0))))
        obligations=(
            ("complete_numeric_prefix_path_coverage",z.Not(z.Or(*(r["condition"] for r in paths)))),
            ("packed_status_matches_original_Core_and_descriptor_precedence",z.Or(*result_fault)),
            ("exact_nonzero_admitted_copy_path_only_all_refused_or_zero_skip_scratch",z.Or(*reach_fault)),
            ("original_seven_words_preserved_until_copy_loop",z.Or(*arg_fault)),
            ("prefix_preserves_nonvolatile_and_public_LR",z.Or(*pres_fault)),
            ("bounded_positive_unit_counter_termination_64",term_fault),
            ("all_uint64_admitted_source_and_destination_interval_lemma",interval_fault),
            ("all_uint64_admitted_each_dynamic_byte_in_range",address_fault),
            ("bounded_aligned_private_scratch_and_exact_SP_restore",stack_fault),
            ("numerically_disjoint_private_scratch_and_actual_caller_byte",separation_fault),
            ("snapshot_first_loop_arbitrary_index_induction",snapshot_fault),
            ("copy_second_loop_arbitrary_address_full_memory_induction",z.Or(base_fault,write_fault)),
        )
        for name,formula in obligations:
            solver=z.Solver(ctx=ctx);solver.add(z.simplify(formula,som=True));query=solver.to_smt2()
            require(len(query.encode())<=1024*1024,"bounded proof query")
            row={"name":name,"expected":"unsat","smt2":query,"smt2_sha256":sha256(query.encode()).hexdigest()}
            report["obligations"].append(row);solver.set(timeout=budget.remaining_ms())
            status=str(solver.check());row["result"]=status;budget.check()
            if status!="unsat":
                report["status"]="refuted" if status=="sat" else "unknown";report["error"]={"obligation":name};return report
        report["solver_after"]=_solver_identity(z,budget);report["checker_after"]=identity(budget)
        require(report["solver_before"]==report["solver_after"] and report["checker_before"]==report["checker_after"],"stable supplied-object proof identities")
        budget.check()
        report.update(ok=True,status="smt_validated_not_executed",claims={
            "complete_object_and_text_bound":True,"exact_descriptor_alias_bounds_zero_precedence":True,
            "exact_nonzero_only_scratch_allocation":True,"bounded_two_loops_each_at_most_64_iterations":True,
            "source_snapshot_all_reads_before_caller_writes":True,
            "full_caller_memory_pointwise_induction":True,"stack_scratch_bounds_disjoint_given_external_premise":True,
            "modeled_integer_callee_state_LR_and_SP_restored":True})
    except Exception as error:
        report.update(ok=False,claims={},status="unsupported" if isinstance(error,(DynamicCopyRejected,ValueError)) else "unknown",
                      error={"type":type(error).__name__,"message":str(error)})
    return report
