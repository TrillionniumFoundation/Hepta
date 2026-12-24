"""Independent supplied ARM64 nested disjoint byte-copy guard/leaf semantics."""
from __future__ import annotations
from hashlib import sha256
import json
from pathlib import Path
import struct

from .hia_program import verify_program
from .hia_arm64_copy_leaf_validation import admit as admit_leaf, decode, paths
from .hia_arm64_scalar_module_validation import bind_arm64_scalar_module_object
from .hia_arm64_object_validation import Budget, _checker_identity, _solver_identity, capture_regular

PROFILE="hepta.hia.arm64-nested-disjoint-byte-copy-leaf-supplied-object.v1"
EXTENT=4096
ABI_EXTENT=1
ABI_NULL=2
ABI_ADDRESS=3
ABI_ALIAS=4


class NestedCopyRejected(ValueError):
    pass


def require(ok,why):
    if not ok:raise NestedCopyRejected("E_HIA_ARM64_NESTED_COPY_LEAF: "+why)


def admit(source):
    """One public exact forwarding function and one closed guarded copy helper."""
    require(type(source) is bytes and 0<len(source)<=131072,"immutable bounded Core bytes required")
    checked=verify_program(source);doc=checked.as_dict()
    require(checked.structured_bytes is None and doc["schema"]=="hepta.hia.program.v8"
            and len(doc["functions"])==2,"two primitive v8 functions required")
    fns={fn["name"]:fn for fn in doc["functions"]}
    wrappers=[fn for fn in fns.values() if len(fn["blocks"])==1]
    require(len(wrappers)==1,"one exact straight-line forwarding wrapper")
    fn=wrappers[0];types=["readbuf","mutbuf","usize","usize"]
    require(set(fn)=={"name","params","returns","effects","entry","blocks"}
            and fn["name"] not in {"main","start","_start","_init","_fini","__gmon_start__","__cxa_finalize","__dso_handle"}
            and not fn["name"].startswith("__")
            and [p["type"] for p in fn["params"]]==types
            and fn["returns"]==["u32"] and fn["effects"]==["read","write","trap"],"exact forwarding loan ABI")
    block=fn["blocks"][0];names=[p["name"] for p in block["params"]]
    require(block["id"]==fn["entry"] and block["params"]==fn["params"] and len(block["ops"])==1
            and block["term"]["op"]=="ret","one call and return only")
    op=block["ops"][0]
    require(op["op"]=="call" and op["args"]==names and len(op["out"])==1
            and op["out"][0]["type"]=="u32" and set(op["attrs"])=={"function"}
            and block["term"]["values"]==[op["out"][0]["name"]],"original ordered loan forwarding and result")
    helper=op["attrs"]["function"]
    require(helper!=fn["name"] and helper in fns,"one closed nonrecursive private helper")
    # Recheck the exact helper's source shape with the existing independent
    # one-guarded-copy Core admission. Only the verified Core subdocument is
    # projected; the actual binary remains one complete, unsplit object.
    helper_doc={**doc,"functions":[fns[helper]]}
    _,leaf_name,sentinel=admit_leaf(json.dumps(helper_doc,sort_keys=True,separators=(",",":")).encode())
    require(leaf_name==helper,"exact private helper Core identity")
    return checked,fn["name"],helper,sentinel


def decode_whole(text):
    """Bind every supplied wrapper word and every private helper instruction."""
    require(type(text) is bytes and 20<=len(text)<=272 and len(text)%4==0,"bounded exact combined text")
    save,bl,restore,ret=struct.unpack_from("<4I",text)
    require(save==0xaa1e03ec and restore==0xaa0c03fe and ret==0xd65f03c0,
            "exact public LR save in X12, restore into X30 and RET required")
    require(bl&0xfc000000==0x94000000,"actual direct BL required")
    disp=bl&0x03ffffff
    if disp&0x02000000:disp-=1<<26
    target=4+disp*4
    require(target==16,"actual BL must reach exact private helper start, not interior or outside")
    return decode(text[target:]),target


def identity(budget):
    path=Path(__file__).absolute();binder=path.with_name("hia_arm64_scalar_module_validation.py");leaf=path.with_name("hia_arm64_copy_leaf_validation.py")
    require(not path.is_symlink() and not binder.is_symlink() and not leaf.is_symlink(),"ordinary checker sources")
    return {"common":_checker_identity(budget),"checker":capture_regular(path,8*1024*1024,budget),
            "binder":capture_regular(binder,8*1024*1024,budget),"helper_checker":capture_regular(leaf,8*1024*1024,budget)}


def validate_arm64_nested_copy_leaf_object(source,obj,*,target,timeout_ms=15000):
    budget=Budget(timeout_ms)
    report={"schema":"hepta.hia.arm64-nested-disjoint-byte-copy-leaf-object-proof.v1","profile":PROFILE,
            "ok":False,"status":"unknown","claims":{},"obligations":[],
            "scope":{"supplied_object_only":True,"re_emission_used":False,"native_execution_observed":False,
                     "final_image_checked":False,"loaded_image_checked":False,"whole_abi_proved":False,
                     "execution_authorized":False,"pointer_liveness_or_exclusive_ownership_proved":False},
            "assumptions":["AAPCS64 X0=read-only source pointer,X1=LP64 source length,X2=exclusive destination pointer,X3=destination length,X4=source usize index,X5=destination usize index; packed ABI status high32/Core u32 low32 in X0.",
                           "Numerically admitted source range must be live readable/immutable and destination range live writable/exclusive for the entire synchronous call. Half-open address disjointness is numeric only; no physical aliases, concurrent accesses, ownership transfer or lifetime authentication.",
                           "Arbitrary byte-array memory model, valid public return LR and unchanged complete executable text mapping; valid synchronous call boundary; numeric checks alone cannot authenticate actual native pointer provenance, liveness, tags, mapping or exclusivity.",
                           "Trusted identified Python/Z3/Core/object and instruction models only, no full ISA/ABI theorem, speculative effects, faults, FFI or process safety claim."]}
    try:
        report["checker_before"]=identity(budget)
        checked,name,helper,sentinel=admit(source)
        text,binding=bind_arm64_scalar_module_object(obj,(name,),target)
        report.update(core_sha256=checked.sha256,input_sha256=sha256(source).hexdigest(),object_binding=binding,
                      extent=EXTENT,core_miss_sentinel=sentinel)
        words,target_offset=decode_whole(text)
        import z3 as z
        report["solver_before"]=_solver_identity(z,budget)
        ctx=z.Context();initial=tuple(z.BitVec("entry_x"+str(i),64,ctx=ctx) for i in range(31))
        src,slen,dst,dlen,si,di=initial[:6]
        memory=z.Array("caller_bytes",z.BitVecSort(64,ctx=ctx),z.BitVecSort(8,ctx=ctx))
        bv=lambda v:z.BitVecVal(v,64,ctx=ctx)
        image_base=z.BitVec("actual_text_base",64,ctx=ctx)
        # These assignments model the decoded exact MOV X12,LR and BL
        # wrapper words. No arbitrary external callee is assumed.
        callee_entry=list(initial);callee_entry[12]=initial[30]
        callee_entry[30]=image_base+bv(8)
        outcomes=paths(words,z,ctx,tuple(callee_entry),memory,budget)
        def descriptor(p,n):
            return z.If(z.UGT(n,bv(EXTENT)),bv(ABI_EXTENT<<32),
                   z.If(z.And(n!=bv(0),p==bv(0)),bv(ABI_NULL<<32),
                   z.If(z.And(n!=bv(0),z.ULT(p+n,p)),bv(ABI_ADDRESS<<32),bv(0))))
        s_status=descriptor(src,slen);d_status=descriptor(dst,dlen)
        alias=z.And(slen!=bv(0),dlen!=bv(0),z.ULT(src,dst+dlen),z.ULT(dst,src+slen))
        inrange=z.And(z.ULT(si,slen),z.ULT(di,dlen))
        copy=z.And(s_status==bv(0),d_status==bv(0),z.Not(alias),inrange)
        expected=z.If(s_status!=bv(0),s_status,z.If(d_status!=bv(0),d_status,
                     z.If(alias,bv(ABI_ALIAS<<32),z.If(inrange,bv(0),bv(sentinel)))))
        byte=z.Select(memory,src+si)
        expected_memory=z.If(copy,z.Store(memory,dst+di,byte),memory)
        result_fault=[];memory_fault=[];access_fault=[];abi_fault=[];continuation_fault=[]
        for r in outcomes:
            where=r["condition"]
            result_fault.append(z.And(where,r["result"]!=expected))
            memory_fault.append(z.And(where,r["memory"]!=expected_memory))
            trace=r["accesses"]
            if len(trace)==2 and trace[0][0]=="read" and trace[1][0]=="write":
                _,ra,rv=trace[0];_,wa,wv=trace[1]
                bad=z.Or(z.Not(copy),ra!=src+si,wa!=dst+di,rv!=byte,wv!=byte,
                         z.ULT(ra,src),z.UGE(ra,src+slen),z.ULT(wa,dst),z.UGE(wa,dst+dlen),ra==wa)
            elif len(trace)==0:bad=copy
            else:bad=z.BoolVal(True,ctx=ctx)
            access_fault.append(z.And(where,bad))
            # Private helper RET must return to the actual decoded BL
            # continuation. The exact public MOV X30,X12 then restores
            # original LR; RET uses that restored X30. Preserve X18..X29.
            continuation_fault.append(z.And(where,z.Or(r["ret_lr"]!=image_base+bv(8),
                                          r["registers"][12]!=initial[30])))
            abi_fault.append(z.And(where,z.Or(*(r["registers"][i]!=initial[i] for i in range(18,30)),
                                               r["registers"][12]!=initial[30])))
        report["decoded_words"]=len(words)+4;report["symbolic_return_paths"]=len(outcomes);report["private_helper"]={"core_name":helper,"target_offset":target_offset,"call_site":4,"continuation_offset":8,"public_wrapper_bytes":16,"stack_accesses":0}
        obligations=(
            ("complete_all_numeric_input_path_coverage",z.Not(z.Or(*(r["condition"] for r in outcomes)))),
            ("all_input_packed_return_matches_guarded_Core_and_ABI",z.Or(*result_fault)),
            ("full_caller_memory_equals_single_Core_copy_or_unchanged",z.Or(*memory_fault)),
            ("ordered_exactly_one_in_range_read_and_write_or_zero_accesses",z.Or(*access_fault)),
            ("integer_callee_state_and_public_LR_preserved_no_SP_access",z.Or(*abi_fault)),
            ("private_BL_continuation_and_saved_LR_survive_every_helper_path",z.Or(*continuation_fault)),
        )
        for label,formula in obligations:
            solver=z.Solver(ctx=ctx);solver.add(formula);query=solver.to_smt2()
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
                       "exact_one_bounds_checked_read_then_store_or_zero_accesses":True,
                       "modeled_integer_callee_state_and_return_preserved":True,"direct_private_BL_exact_target_continuation_and_saved_LR_proved":True})
    except Exception as error:
        report.update(ok=False,claims={},status="unsupported" if isinstance(error,(NestedCopyRejected,ValueError)) else "unknown",
                      error={"type":type(error).__name__,"message":str(error)})
    return report
