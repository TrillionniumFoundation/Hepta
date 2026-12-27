"""Differential tests only. This module is absent from the inspection command."""
from collections import Counter
from copy import deepcopy
from hashlib import sha256
from itertools import product
import allocate
import arithmetic
import driver
from hepta.hia_agent_assembly import assemble_program
from native import check,digest


def pair(program,plan,invoke):
    try:
        actual,_ = driver.emit(program,plan,invoke)
        rejection = None
    except driver.Refusal as failure:
        actual,rejection = None,str(failure)
    try:
        expected,_ = allocate.emit(program,plan)
        error = None
    except allocate.PlanError as failure:
        expected,error = None,str(failure)
    check(expected==actual,"native and frozen emitter differ")
    return actual,rejection,error


def controls(cases,invoke):
    checks = []
    def test(name,reason,change,case="weighted"):
        p = assemble_program(cases[case]["source"].encode())
        plan = deepcopy(cases[case]["plan"])
        change(plan)
        body,diagnostic,reference = pair(p,plan,invoke)
        check(body is None and diagnostic==reason and reference is not None,"unexpected refusal "+str((name,diagnostic,reference)))
        checks.append({"test":name,"case":case,"actual":diagnostic,"frozen_reference":reference})
    def edit(label,reason,index,case="weighted",**diff):
        test(label,reason,lambda p:p["steps"][index].update(diff),case)
    test("core_mismatch","host.identity",lambda p:p.update(core_sha256="0"*64))
    test("unreviewed_field","host.identity",lambda p:p.update(extra=1))
    test("missing_step","host.identity",lambda p:p["steps"].pop())
    edit("non_boolean","host.step",0,swap=1)
    edit("unknown_name","host.step",0,value="missing")
    edit("duplicate","hia.claim",1,value="product")
    edit("unknown_form","hia.claim",0,form="auto")
    for reg in ("rbx","rsp","rbp","r12","r13","r14","r15","r16"):
        edit("bad_"+reg,"hia.claim",0,target=reg)
    test("use_before_definition","hia.last",lambda p:p["steps"].reverse())
    edit("overwrite_live_parameter","hia.overlap",0,target="rdx")
    edit("overwrite_read_second","hia.overlap",0,target="rsi")
    edit("overwrite_reused_ssa","hia.overlap",1,"shared",target="rdi")
    edit("overwrite_first_still_needed","hia.overlap",0,"swap",target="rdi",swap=False)
    edit("swapped_sub","hia.operand",2,swap=True)
    edit("literal_instead_of_multiply","hia.alu",0,form="literal",target=None)
    edit("immediate_multiply","hia.alu",0,form="imm32")
    edit("literal_left","hia.alu",4,"bounds",swap=False,target="rax")
    edit("unexpected_register","hia.alu",4,"bounds",form="reg")
    edit("immediate_128","hia.imm",5,"bounds",form="imm8")
    edit("mov32_truncates","hia.const",0,"constant",form="mov32")
    edit("result_as_literal","hia.const",0,"constant",form="literal",target=None)
    edit("swapped_literal","hia.const",0,"constant",swap=True)
    test("wrong_result","hia.return",lambda p:p.update(return_from="r11"))
    test("identity_wrong_input","hia.return",lambda p:p.update(return_from="rax"),"identity")
    return checks


def variants(case,invoke):
    """All ordered 9^3 physical destinations and 2^3 swap vectors in the weighted fixture."""
    registers = tuple(sorted(allocate.REG,key=allocate.REG.get))
    p = assemble_program(case["source"].encode())
    n,expected = arithmetic.source(case)
    reasons = Counter()
    lengths = Counter()
    seen = set()
    ledger = sha256()
    for targets in product(registers,repeat=3):
        for swaps in product((False,True),repeat=3):
            plan = deepcopy(case["plan"])
            for st,d,s in zip(plan["steps"],targets,swaps,strict=True):
                st.update(target=d,swap=s)
            plan["return_from"] = targets[-1]
            data,why,_ = pair(p,plan,invoke)
            if data is None:
                reasons[why] += 1
            else:
                lengths[len(data)] += 1
                arithmetic.prove(data,n,expected)
                seen.add(data)
            entry = [*targets,*[str(int(x)) for x in swaps],why if why else data.hex()]
            ledger.update((" ".join(entry)+"\n").encode())
    count = sum(lengths.values())+sum(reasons.values())
    check(count==5832 and lengths and reasons,"incomplete schedule comparison")
    return {"case":"weighted","ordered_registers":registers,"plans":count,"accepted":sum(lengths.values()),
            "polynomial_identities":sum(lengths.values()),"expected_polynomial":expected.record(),
            "rejected":sum(reasons.values()),"reasons":dict(reasons),"distinct_texts":len(seen),
            "sizes":{str(k):v for k,v in lengths.items()},"ledger_sha256":ledger.hexdigest()}


def records(invoke):
    """Compare field encodings with a separately implemented, frozen emitter."""
    values = [0,1,127,128,129,(1<<31)-1,1<<31,(1<<32)-1,1<<32,(1<<63)-1,1<<63,
              (1<<64)-(1<<31)-1,(1<<64)-(1<<31),(1<<64)-129,(1<<64)-128,(1<<64)-1]
    results = Counter()
    def compare(key,word,build,literal=None):
        try:
            expected = build()
        except allocate.PlanError:
            expected = None
        if expected is None:
            check(word==0,"width refusal expected")
            results[key+"_refused"] += 1
        else:
            code = bytearray()
            driver.append(code,word,key,literal)
            check(bytes(code)==expected,key+" field mismatch")
            results[key+"_matched"] += 1
    for dst,d in allocate.REG.items():
        for src,s in allocate.REG.items():
            for i,op in enumerate(("mov","add","sub","imul"),1):
                compare("rr",invoke("rr",i,d,s),
                        lambda:b"" if op=="mov" and dst==src else allocate.rr(op,dst,src))
        for value in values:
            for form,f in (("mov32",1),("mov64",2)):
                compare("load",invoke("const",f,d,0,value,1,2),lambda:allocate.load(dst,value,form),value)
            for op,k in (("add",2),("sub",3)):
                for form,f in (("imm8",4),("imm32",5)):
                    compare("immediate",invoke("imm",k,d,value,f),lambda:allocate.immediate(op,dst,value,form),value)
        for claimed in range(17):
            value = invoke("return",d,claimed)
            if claimed!=d:
                check(value==0,"invalid claimed return accepted")
                results["return_refused"] += 1
            else:
                compare("return",value,lambda:(allocate.rr("mov","rax",dst) if d else b"")+b"\xc3")
    check(results["rr_matched"]==324,"register census")
    return {"boundary_u64":values,"counts":dict(results),"total":sum(results.values())}


def extra(cases,invoke):
    """Right and left coincide. Dead definitions still write and must not overwrite live arguments."""
    square = cases["square"]
    p = assemble_program(square["source"].encode())
    plan = deepcopy(square["plan"])
    plan["steps"][0]["target"] = "rdi"
    plan["return_from"] = "rdi"
    data,_,_ = pair(p,plan,invoke)
    check(data is not None,"double read at last use")
    source = square["source"].replace("  sq:u64","  dead:u64 = const 0\n  sq:u64")
    q = assemble_program(source.encode())
    plan["core_sha256"] = q.sha256
    plan["steps"].insert(0,dict(value="dead",target="r10",form="mov32",swap=False))
    good,_,_ = pair(q,plan,invoke)
    check(good is not None,"dead write to free register")
    plan["steps"][0].update(target="rdi")
    _,bad,_ = pair(q,plan,invoke)
    check(bad=="hia.overlap","dead definition overwrote argument")
    plan["steps"][0].update(target=None,form="literal")
    _,lit,_ = pair(q,plan,invoke)
    check(lit=="hia.const","unused literal")
    return {"square_both_operands_last_read":data.hex(),"dead_write_to_free":good.hex(),
            "dead_write_to_live":bad,"unused_literal":lit}


def trials(initial,selected,invoke,inspect):
    pairs = []
    values = {x["case"]:x for x in initial}
    for suite,rows in (("original",initial),("selected",selected)):
        for item in rows:
            raw = item["source"].encode()
            plan = item["plan"]
            row = inspect(raw,plan,invoke)
            name = item["case"] if suite=="original" else item["name"]
            assessment = item["assessment"] if suite=="original" else item["candidate_assessment"]
            program = assemble_program(raw)
            reference,peak = allocate.emit(program,plan)
            check(reference.hex()==row["text_hex"]==assessment["text_hex"]
                  and row["object_hex"]==item["object_hex"] and assessment["peak_live_registers"]==peak
                  and row["core_sha256"]==assessment["proof"]["core_sha256"]
                  and row["peak_registers"]==peak,"retained plan or live ranges changed: "+name)
            arity,expected = arithmetic.source({"case":row["function"],"source":item["source"]})
            poly = arithmetic.prove(bytes.fromhex(row["text_hex"]),arity,expected)
            pairs.append(dict(suite=suite,case=name,function=row["function"],source_sha256=digest(raw),
                polynomial=poly["polynomial"],
                core_sha256=row["core_sha256"],plan_sha256=row["plan_sha256"],
                object_sha256=row["object_sha256"],text_hex=row["text_hex"],peak_registers=peak,
                lifetime_sha256=row["lifetime_sha256"],same_as_reference=True))
    check(len(pairs)==96,"fixture count")
    return {"cases":pairs,"negative_controls":controls(values,invoke),"extra":extra(values,invoke),
            "encoding_checks":records(invoke),"destination_and_swap_sweep":variants(values["weighted"],invoke)}
