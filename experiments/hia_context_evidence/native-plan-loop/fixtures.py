"""Fixed differential and contract tests. This is separate from the frame serializer."""
from copy import deepcopy
from hashlib import sha256
from struct import pack_into
import json
import allocate
import wire
from hepta.hia_agent_assembly import assemble_program


def digest(raw):
    return sha256(raw).hexdigest()


def check(ok,why):
    if not ok:
        raise ValueError(why)


def record(category,name,frame,expected=None,error=0,trim=None):
    return {"category":category,"name":name,"frame":frame,"expected":expected,"status":error,"trim":trim}


def positive(name,category,source,plan,old=None):
    program = assemble_program(source)
    packet = wire.pack(program,plan)
    body,_ = allocate.emit(program,plan)
    if old:
        check(program.sha256==old["core_sha256"] and body.hex()==old["text_hex"] and
              digest(source)==old["source_sha256"] and digest((json.dumps(plan,sort_keys=True,indent=2)+"\n").encode())
              ==old["plan_sha256"],"previous plan differs")
    row = record(category,name,packet,body)
    row.update(core_sha256=program.sha256,source_sha256=digest(source),symbol=plan["function"])
    if old:
        row.update(object_sha256=old["object_sha256"])
    return row


def standard(first,second,previous):
    rows = []
    pairs = {(r["suite"],r["case"]):r for r in previous["cases"]}
    for group,items in (("original",first["cases"]),("selected",second["cases"])):
        for entry in items:
            name = entry["case"] if group=="original" else entry["name"]
            old = pairs.pop((group,name))
            check(digest(bytes.fromhex(entry["object_hex"]))==old["object_sha256"],"original ELF")
            rows.append(positive(name,group,entry["source"].encode(),entry["plan"],old))
    check(len(rows)==96 and not pairs,"distinct paired inputs")
    return rows


def max_case():
    lines = ["hia-asm.v2 hepta.hia.program.v9 maximum",
             "fn maximum(x:u64) -> (u64) effects() entry(entry)","block entry(*)"]
    lines.extend(f"  k{i}:u64 = const {(1<<64)-1-i}" for i in range(64))
    source = "\n".join(lines+["  ret(k63)","end",""]).encode()
    plan = {"schema":allocate.PLAN,"function":"maximum","core_sha256":assemble_program(source).sha256,
            "return_from":"r10","steps":[dict(value=f"k{i}",form="mov64",target="r10",swap=False) for i in range(64)]}
    result = positive("maximum_644","boundary",source,plan)
    check(len(result["expected"])==644,"maximum not reached")
    return result


def exercises(first):
    fixed = {c["case"]:c for c in first["cases"]}
    sq = fixed["square"]
    square = deepcopy(sq["plan"])
    square["steps"][0]["target"] = "rdi"
    square["return_from"] = "rdi"
    rows = [max_case(),positive("same_final_read","boundary",sq["source"].encode(),square)]
    def edit(label,code,action,base="weighted"):
        item = fixed[base]
        original = assemble_program(item["source"].encode())
        plan = deepcopy(item["plan"])
        action(plan)
        frame = wire.pack(original,plan)
        try:
            allocate.emit(original,plan)
        except allocate.PlanError as error:
            row = record("rejected_plan",label,frame,error=code)
            row["reference_reason"] = str(error)
            rows.append(row)
        else:
            raise ValueError("negative plan accepted by reference")
    def change(label,code,index,base="weighted",**fields):
        edit(label,code,lambda p:p["steps"][index].update(fields),base)
    change("duplicate_definition",4,1,value="product")
    change("missing_name",4,0,value="unknown")
    change("parameter_destination",4,0,value="x")
    change("unknown_form",4,0,form="surprise")
    for reg in ("rbx","rsp","rbp","r12","r13","r14","r15","r16"):
        change("bad_"+reg,4,0,target=reg)
    change("swap_sub",5,2,swap=True)
    change("swap_literal",5,0,"constant",swap=True)
    edit("use_before_definition",6,lambda p:p["steps"].reverse())
    change("clobber_live_parameter",7,0,target="rdx")
    change("clobber_simultaneous_right",7,0,target="rsi")
    change("clobber_live_ssa",7,1,"shared",target="rdi")
    change("clobber_needed_left",7,0,"swap",target="rdi",swap=False)
    change("truncate_high_constant",8,0,"constant",form="mov32")
    change("fold_result",8,0,"constant",form="literal",target=None)
    change("immediate_multiply",9,0,form="imm32")
    change("left_literal",9,4,"bounds",swap=False,target="rax")
    change("rhs_form_mismatch",9,4,"bounds",form="reg")
    change("positive_128_imm8",10,5,"bounds",form="imm8")
    edit("wrong_return_after_writes",11,lambda p:p.update(return_from="r11"))
    edit("identity_wrong_return",11,lambda p:p.update(return_from="rax"),"identity")
    base = fixed["weighted"]
    frame = wire.pack(assemble_program(base["source"].encode()),base["plan"])
    for i,name in enumerate(("source","scratch","output")):
        rows.append(record("length","short_"+name,frame,error=1,trim=i))
    changes = [
        ("unknown_magic",0,0,2),("zero_args",8,0,2),("seven_args",8,7,2),("too_many_ops",16,65,2),
        ("missing_result",24,0,2),("unknown_result",24,8,2),("reserved_word",56,1,2),
        ("trailing_word",4152,1,3),("invalid_op",64,5,5),("future_core_id",72,6,5),
        ("zero_core_id",80,0,5),("nonzero_binary_payload",88,1,5),("nonbool_swap",120,2,5),
        ("id_u64_max",96,(1<<64)-1,4),("caller_u64_max",32,(1<<64)-1,11)]
    for name,offset,word,code in changes:
        bad = bytearray(frame)
        pack_into("<Q",bad,offset,word)
        rows.append(record("frame",name,bytes(bad),error=code))
    return rows


def transport_controls(first):
    row = first["cases"][0]
    subject = assemble_program(row["source"].encode())
    controls = []
    for name,action in (
            ("different_core",lambda p:p.update(core_sha256="0"*64)),
            ("unknown_field",lambda p:p.update(unchecked=True)),
            ("missing_step",lambda p:p["steps"].pop()),
            ("integer_as_boolean",lambda p:p["steps"][0].update(swap=1))):
        changed = deepcopy(row["plan"])
        action(changed)
        try:
            wire.pack(subject,changed)
        except ValueError as err:
            controls.append(dict(case=name,host_refusal=str(err)))
        else:
            raise ValueError("transport expected rejection")
    return controls
