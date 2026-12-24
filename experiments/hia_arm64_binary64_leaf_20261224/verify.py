"""Independent exact ARM64 supplied-object guard + finite binary64 RNE model.

Model only the decoded instruction subset, architecturally valid FPCR/FPSR
readbacks and enabled scalar FP register access. No whole-ISA theorem.
"""
from __future__ import annotations
from hashlib import sha256
from pathlib import Path
import struct
from hepta.hia_arm64_scalar_module_validation import bind_arm64_scalar_module_object
from hepta.hia_arm64_object_validation import Budget,_checker_identity,_solver_identity,capture_regular

PROFILE="hepta.hia.experimental.arm64.binary64-add-finite-rne.v1"
EXPORT="binary64_add_bits_v1"
MAX_TEXT=256
# ARM FPCR relevant binary64 controls. RMode[23:22], FZ[24],
# AH/FIZ[1:0], exception trap enables IOE..IXE[12:8] + IDE[15].
# Do NOT overwrite other incoming bits (DN/AHP/FZ16 etc are not needed
# to change for admitted finite binary64 arithmetic). Public NEP must be zero.
CONTROL_MASK=0x01c09f03
FPREGS=(0,1)


class Rejected(ValueError):pass


def req(ok,why):
    if not ok:raise Rejected("E_ARM64_FP_LEAF: "+why)


def identity(budget):
    here=Path(__file__).absolute()
    req(not here.is_symlink(),"ordinary proof source")
    return {"common":_checker_identity(budget),"proof":capture_regular(here,8*1024*1024,budget)}


def decode(text):
    req(type(text) is bytes and 0<len(text)<=MAX_TEXT and len(text)%4==0,"bounded actual complete text")
    code={}
    for pc in range(0,len(text),4):
        w=struct.unpack_from("<I",text,pc)[0];rd=w&31;rn=(w>>5)&31;rm=(w>>16)&31
        if w&0xffc00000==0xd3400000:
            low=(w>>16)&63;high=(w>>10)&63
            req(low<=high,"only non-wrapping UBFM extract")
            op,args="extract",(rd,rn,low,high)
        elif w&0xff00001f==0xf100001f:
            req(not w&(1<<23),"unsupported CMP immediate")
            imm=((w>>10)&4095)<<(12 if (w>>22)&1 else 0)
            op,args="cmpi",(rn,imm)
        elif w&0xff000010==0x54000000:
            delta=(w>>5)&0x7ffff
            if delta&0x40000:delta-=1<<19
            req(w&15==0,"only defined B.EQ guard")
            op,args="beq",(pc+4*delta,)
            req(pc<args[0]<len(text),"forward aligned guard target")
        elif w&0xffffffe0 in (0xd53b4400,0xd53b4420):
            op,args="mrs",("fpcr" if w&0xffffffe0==0xd53b4400 else "fpsr",rd)
        elif w&0xffffffe0 in (0xd51b4400,0xd51b4420):
            op,args="msr",("fpcr" if w&0xffffffe0==0xd51b4400 else "fpsr",rd)
        elif w&0xff800000 in (0xd2800000,0xf2800000):
            op,args=("movz" if w&0xff800000==0xd2800000 else "movk"),(rd,(w>>5)&65535,((w>>21)&3)*16)
        elif w&0xffe0fc00==0x8a200000:
            op,args="bic",(rd,rn,rm)
        elif w==0xd5033fdf:
            op,args="isb",()
        elif w&0xfffffc00 in (0x9e670000,0x9e660000):
            op,args=("to_fp" if w&0xfffffc00==0x9e670000 else "from_fp"),(rd,rn)
        elif w&0xffe0fc00==0x1e602800:
            op,args="fadd",(rd,rn,rm)
        elif w==0xd65f03c0:
            op,args="ret",()
        else:req(False,"unreviewed ARM64 instruction at "+str(pc))
        code[pc]=(op,args)
    return code


def validate_object(obj,*,target,timeout_ms=15000):
    budget=Budget(timeout_ms)
    report={"schema":PROFILE+".supplied-object-proof","profile":PROFILE,"ok":False,"status":"unknown",
            "authority":"DENY_ALL","ordinary_typed_Core":False,"standard_f64_ABI":False,
            "scope":{"supplied_object_only":True,"re_emission_used":False,"native_execution_observed":False,
                     "final_image_checked":False,"loaded_image_checked":False,"whole_isa_or_abi_proved":False},
            "assumptions":[
               "Little-endian AAPCS64 LP64 integer bitpatterns X0/X1; two uint64 return words X0 status, X1 bits. Valid public return LR, public NEP zero; FP registers enabled at EL0.",
               "Architecturally valid incoming FPCR and FPSR readback values, implemented control writes take effect; preserved readback bits and cleared FPCR RMode/FZ/AH/FIZ/exception enables (including implemented IDE) give finite scalar FADD round-nearest-even gradual binary64 semantics. DN/AHP/FZ16 and other untouched fields do not alter admitted finite double addition. No external trap, forced flush, signal or concurrent environment mutation.",
               "FPCR/MSR readback model preserves saved architectural register bits, not arbitrary invalid reserved-bit writes. FADD can alter FPSR status arbitrarily, but saved incoming FPSR reloaded; other bits of FPCR unchanged. ISB synchronization modeled. Only low64 of caller-clobbered D0/D1 computed; all other FP registers and integer nonvolatile X18..30 unchanged.",
               "Trust identified Python/Z3, decoded subset, valid code mapping and disclosed ARM instruction model; not a complete silicon or ISA/ABI theorem, no faults, timing or side channel claim."],
            "obligations":[]}
    try:
        report["checker_before"]=identity(budget)
        text,binding=bind_arm64_scalar_module_object(obj,(EXPORT,),target);code=decode(text)
        report.update(target=target,object_binding=binding,text_sha256=sha256(text).hexdigest(),decoded_words=len(code),fpcr_control_mask=CONTROL_MASK)
        import z3 as z
        req(z.get_version_string()=="4.15.4","exact reviewed solver version")
        report["solver_before"]=_solver_identity(z,budget);ctx=z.Context()
        bv=lambda v:z.BitVecVal(v,64,ctx=ctx)
        g0=tuple(z.BitVec("entry_x"+str(i),64,ctx=ctx) for i in range(31))
        f0=tuple(z.BitVec("entry_d"+str(i),64,ctx=ctx) for i in range(32))
        incoming_cr=z.BitVec("incoming_fpcr_readback",64,ctx=ctx)
        incoming_sr=z.BitVec("incoming_fpsr_readback",64,ctx=ctx)
        a,b=g0[:2];mask=bv(CONTROL_MASK);notmask=bv(~CONTROL_MASK&((1<<64)-1))
        finite=z.And(z.Extract(62,52,a)!=z.BitVecVal(0x7ff,11,ctx=ctx),
                     z.Extract(62,52,b)!=z.BitVecVal(0x7ff,11,ctx=ctx))
        expected_fp=z.fpAdd(z.RNE(ctx=ctx),z.fpBVToFP(a,z.Float64(ctx=ctx),ctx=ctx),z.fpBVToFP(b,z.Float64(ctx=ctx),ctx=ctx),ctx=ctx)
        expected_bits=z.fpToIEEEBV(expected_fp,ctx=ctx)
        public_valid=(incoming_cr&bv(4))==bv(0)
        q=[(0,list(g0),list(f0),incoming_cr,incoming_sr,True,None,z.BoolVal(True,ctx=ctx),0,0,[],[])]
        paths=[];seen=set()
        def reg(i):req(0<=i<18,"only caller-clobbered GPR operands");return i
        def fp(i):req(i in FPREGS,"only D0/D1 caller-clobbered scalar FP operands");return i
        while q:
            budget.check()
            pc,g,f,cr,sr,synced,zf,where,adds,fp_touches,controls,restores=q.pop()
            req(pc in code and len(q)+len(paths)<=8,"bounded complete acyclic execution")
            seen.add(pc);op,args=code[pc];nxt=pc+4
            def push(dest,cond):
                q.append((dest,list(g),list(f),cr,sr,synced,zf,z.simplify(z.And(where,cond)),
                          adds,fp_touches,list(controls),list(restores)))
            if op=="ret":
                paths.append({"condition":where,"g":g,"f":f,"fpcr":cr,"fpsr":sr,
                              "sync":synced,"adds":adds,"fp_touches":fp_touches,
                              "control_writes":controls,"status_writes":restores,"offset":pc})
                continue
            if op=="extract":
                dst,src,low,high=args;g[reg(dst)]=z.ZeroExt(63-high+low,z.Extract(high,low,g[reg(src)]))
            elif op=="cmpi":src,imm=args;zf=g[reg(src)]==bv(imm)
            elif op=="beq":
                req(zf is not None,"B.EQ must consume defined CMP")
                push(args[0],zf);push(nxt,z.Not(zf));continue
            elif op=="mrs":
                sysreg,dst=args;g[reg(dst)]=cr if sysreg=="fpcr" else sr;fp_touches+=1
            elif op=="msr":
                sysreg,src=args;v=g[reg(src)]
                if sysreg=="fpcr":
                    cr=v;controls.append(v)
                else:sr=v;restores.append(v)
                synced=False;fp_touches+=1
            elif op=="isb":synced=True
            elif op in ("movz","movk"):
                dst,imm,shift=args;val=bv(imm<<shift)
                if op=="movk":val=(g[reg(dst)]&bv(~(65535<<shift)&((1<<64)-1)))|val
                g[reg(dst)]=z.simplify(val)
            elif op=="bic":
                dst,left,right=args;g[reg(dst)]=z.simplify(g[reg(left)]&~g[reg(right)])
            elif op=="to_fp":
                dst,src=args;req(synced,"FP transfer only after synchronization");f[fp(dst)]=g[reg(src)];fp_touches+=1
            elif op=="from_fp":
                dst,src=args;req(synced,"FP transfer only after synchronization");g[reg(dst)]=f[fp(src)];fp_touches+=1
            elif op=="fadd":
                dst,l,r=args;req(synced,"FADD requires synchronized private FP control")
                # All relevant FPCR mode/trap fields exactly cleared. Retain
                # other readback bits and separately prove they were preserved.
                req(z.is_true(z.simplify((cr&mask)==bv(0))),"FADD requires exact masked RNE gradual FPCR control")
                adds+=1;req(adds==1,"one scalar FADD only")
                f[fp(dst)]=z.fpToIEEEBV(z.fpAdd(z.RNE(ctx=ctx),z.fpBVToFP(f[fp(l)],z.Float64(ctx=ctx),ctx=ctx),
                                                z.fpBVToFP(f[fp(r)],z.Float64(ctx=ctx),ctx=ctx),ctx=ctx),ctx=ctx)
                sr=z.BitVec("fadd_result_status_unconstrained",64,ctx=ctx)
                fp_touches+=1
            else:req(False,"unknown actual decoded operation")
            push(nxt,z.BoolVal(True,ctx=ctx))
        req(seen==set(code) and len(paths)==3 and sorted(p["adds"] for p in paths)==[0,0,1],"complete finite/refusal actual paths")
        faults_status=[];faults_result=[];faults_control=[];faults_state=[];faults_pres=[];faults_fp=[]
        for p in paths:
            w=p["condition"];g=p["g"];f=p["f"]
            faults_status.append(z.And(w,g[0]!=z.If(finite,bv(0),bv(1))))
            faults_result.append(z.And(w,g[1]!=z.If(finite,expected_bits,bv(0))))
            faults_fp.append(z.And(w,z.Or(z.And(finite,z.BoolVal(p["adds"]!=1,ctx=ctx)),
                z.And(z.Not(finite),z.BoolVal(p["fp_touches"]!=0,ctx=ctx)),
                z.And(finite,z.fpIsNaN(expected_fp,ctx=ctx)))))
            # All untouched FPCR bits preserved for every actual write.
            faults_control.extend(z.And(w,(val&notmask)!=(incoming_cr&notmask)) for val in p["control_writes"])
            # Return environment restores exact saved readbacks; require
            # post-write synchronization, no route enables flags/traps.
            faults_state.append(z.And(w,z.Or(p["fpcr"]!=incoming_cr,p["fpsr"]!=incoming_sr,z.BoolVal(not p["sync"],ctx=ctx))))
            faults_pres.append(z.And(w,z.Or(*(g[i]!=g0[i] for i in range(18,31)),*(f[i]!=f0[i] for i in range(2,32)))))
        # Every path condition is disjoint and complete, not just reachable samples.
        overlap=[z.And(x["condition"],y["condition"]) for i,x in enumerate(paths) for y in paths[i+1:]]
        checks=(
            ("complete_disjoint_return_partition",z.Or(z.Not(z.Or(*(p["condition"] for p in paths))),*overlap)),
            ("all_input_nonfinite_integer_status",z.Or(*faults_status)),
            ("all_finite_binary64_RNE_bits_and_nonfinite_zero",z.Or(*faults_result)),
            ("exactly_one_finite_FADD_no_FP_touch_on_nonfinite",z.Or(*faults_fp)),
            ("all_other_incoming_FPCR_bits_unchanged_on_every_write",z.Or(*faults_control)),
            ("exact_FPCR_FPSR_readback_restore_with_synchronization",z.Or(*faults_state)),
            ("integer_nonvolatile_LR_and_unmodified_D2_D31_no_SP_access",z.Or(*faults_pres)),
        )
        report["paths"]=[{"return_offset":p["offset"],"fadd":p["adds"],"fp_touches":p["fp_touches"]} for p in paths]
        for name,formula in checks:
            solver=z.Solver(ctx=ctx);solver.add(public_valid,z.simplify(formula));query=solver.to_smt2()
            req(len(query.encode())<=1024*1024,"bounded SMT query")
            row={"name":name,"expected":"unsat","smt2":query,"smt2_sha256":sha256(query.encode()).hexdigest()}
            report["obligations"].append(row);solver.set(timeout=budget.remaining_ms());status=str(solver.check());row["result"]=status;budget.check()
            if status!="unsat":
                report["status"]="refuted" if status=="sat" else "unknown";report["error"]={"obligation":name};return report
        report["solver_after"]=_solver_identity(z,budget);report["checker_after"]=identity(budget)
        req(report["solver_before"]==report["solver_after"] and report["checker_before"]==report["checker_after"],"stable independent proof identities")
        budget.check();report.update(ok=True,status="smt_validated_not_executed",claims={
           "complete_supplied_object_text":True,"finite_RNE_all_bitpatterns_under_explicit_model":True,
           "nonfinite_integer_refusal_before_FP_touch":True,"FPCR_untouched_bits_preserved":True,
           "exact_incoming_FPCR_FPSR_architectural_readback_restored":True,
           "integer_nonvolatile_LR_and_unmodified_fp_registers":True})
    except Exception as error:
        report.update(ok=False,status="unsupported" if isinstance(error,(Rejected,ValueError)) else "unknown",
                      error={"type":type(error).__name__,"message":str(error)})
    return report
