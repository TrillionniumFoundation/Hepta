"""Static regression corpus. Reject any incomplete positive, missing refusal or unexpected error."""
from base64 import b64encode
from copy import deepcopy
from hashlib import sha256
import json
import zlib

from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program_native import emit_program_machine
from hepta.hia_safe_core_elf import SafeCoreELFRejected
from allocate import PlanError, propose, emit
import fixtures
from prove import Refuted, prove


def check(ok, desc):
    if not ok:
        raise ValueError(desc)


def digest(raw):
    return sha256(raw).hexdigest()


def run(weighted, build, pack, link):
    inputs = dict(fixtures.examples(weighted))
    examples = {name:assemble_program(raw) for name,raw in inputs.items()}
    check(len(set(p.sha256 for p in examples.values()))==47,"corpus size or uniqueness")
    cases = []
    retained = {}

    def record(label, name, plan, mode):
        program = examples[name]
        report,obj,shared,queries = build(program,plan)
        body,peak = emit(program,json.loads(json.dumps(plan)))
        check(body.hex()==report["text_hex"] and peak==report["peak_live_registers"] and
              pack(program,body)==obj and link(obj)==shared,"non-deterministic artifact")
        proof = report["proof"]
        check([digest(q) for q in queries]==[q["query_sha256"] for q in proof["checks"]]
              and [q["result"] for q in proof["checks"]]==["sat"]+["unsat"]*4,
              "obligation or query digest mismatch")
        original = emit_program_machine(program).text_bytes
        raw = inputs[name]
        cases.append({"case":label,"mode":mode,"source":raw.decode(),"source_sha256":digest(raw),
                      "canonical_core":program.canonical_bytes.decode(),"plan":plan,"assessment":report,
                      "object_hex":obj.hex(),"image_zlib_base64":b64encode(zlib.compress(shared,9)).decode(),
                      "default_program_text_bytes":len(original),"default_program_text_sha256":digest(original)})
        retained[label] = (body,obj,shared)

    for name,p in examples.items():
        plan = propose(p)
        check(propose(p)==plan,"non-deterministic plan")
        record(name,name,plan,"automatic")
    explicit = deepcopy(cases[0]["plan"])
    for step in explicit["steps"]:
        step["target"] = "rax"
    record("weighted_explicit","weighted",explicit,"agent_plan")
    record("bounds_registers","bounds",propose(examples["bounds"],inline=False),"register_constants")
    check(retained["weighted"][0]!=retained["weighted_explicit"][0] and
          len(retained["bounds"][0])<len(retained["bounds_registers"][0]),"alternatives ineffective")
    primary = cases[:len(inputs)]
    peaks = {item["case"]:item["assessment"]["peak_live_registers"] for item in primary}
    check(peaks["peak9"]==max(peaks.values())==9 and peaks["reschedule"]<=9,"pressure coverage")

    controls = []
    def decline(label, reason, action, error=PlanError):
        try:
            action()
        except error as failure:
            check(reason==str(failure),"wrong refusal for "+label+": "+str(failure))
            controls.append({"case":label,"reason":reason,"error":type(failure).__name__})
            return
        raise ValueError("unexpected acceptance: "+label)

    def edit(label, reason, change, name="weighted"):
        p = examples[name]
        bad = propose(p)
        change(bad)
        decline(label,reason,lambda:emit(p,bad))

    signature = "plan identity or extent"
    edit("wrong_core",signature,lambda d:d.update(core_sha256="0"*64))
    edit("unknown_key",signature,lambda d:d.update(extra=True))
    edit("missing_step",signature,lambda d:d["steps"].pop())
    edit("duplicate_definition","one step per distinct definition",
         lambda d:d["steps"].__setitem__(1,d["steps"][0]))
    edit("non_boolean_swap","one step per distinct definition",lambda d:d["steps"][0].update(swap=1))
    edit("bad_order","use before definition",lambda d:d["steps"].reverse())
    edit("forbidden_register","only SysV caller-clobbered general registers",
         lambda d:d["steps"][0].update(target="rbx"))
    edit("overwrite_live_parameter","live value or second operand clobbered",
         lambda d:d["steps"][0].update(target="rdx"))
    edit("swap_subtraction","noncommutative swap",lambda d:d["steps"][-1].update(swap=True))
    edit("wrong_return","return register differs",lambda d:d.update(return_from="r11"))
    edit("imm8_128","literal not preserved by sign extension",
         lambda d:next(s for s in d["steps"] if s["value"]=="b").update(form="imm8"),"bounds")
    edit("truncation","narrow literal loses bits",lambda d:d["steps"][0].update(form="mov32"),"constant")
    pressure = "register pressure: no legal ready operation without a spill"
    decline("peak10",pressure,lambda:propose(assemble_program(fixtures.pressure(4))))
    decline("unscheduled_pressure",pressure,lambda:propose(examples["reschedule"],source_order=True))
    decline("reserved_native_entry","reserved native entry",
            lambda:propose(assemble_program(fixtures.module("_init",1,[],"x0"))))
    decline("arity7","signature or export outside profile",
            lambda:propose(assemble_program(fixtures.module("seven",7,[],"x0"))))
    decline("bitwise","unsupported operation",
            lambda:propose(assemble_program(fixtures.module("xorbi",2,["r:u64 = bit.xor(x0,x1)"],"r"))))
    limit = inputs["limit64"].replace(b"  ret(t63)",b"  t64:u64 = int.mul.wrap(t63,x1)\n  ret(t64)")
    decline("operations65","single straight-line block required",lambda:propose(assemble_program(limit)))
    p = examples["weighted"]
    text,obj,image = retained["weighted"]
    decline("mixed_artifacts","E_HIA_SAFE_CORE_ELF: leaf object and final text must match without relocations",
            lambda:prove(p,obj,retained["weighted_explicit"][2]),SafeCoreELFRejected)
    unknown = pack(p,bytes.fromhex("4c89d8c3"))  # mov rax,r11 ; ret
    decline("undefined_input","uninitialized input or nonvolatile write",
            lambda:prove(p,unknown,link(unknown)),ValueError)

    # Both the object and final ELF agree here, but not the source semantics.
    before = bytes.fromhex("4829c8")
    check(text.count(before)==1,"weighted subtraction encoding changed")
    changed = text.replace(before,bytes.fromhex("4801c8"))
    altered = pack(p,changed)
    def validate(values,core,elf):
        x,gain,bias,charge = values
        check(core!=elf and core==(x*gain+bias-charge)%(1<<64)
              and elf==(x*gain+bias+charge)%(1<<64),"counterexample mismatch")
    try:
        prove(p,altered,link(altered))
    except Refuted as failure:
        witness = failure.witness
        validate(witness["arguments"],witness["core"],witness["elf"])
        # The solver may choose any witness. Also record one reproducible by hand.
        validate([7,6,9,2],49,53)
        controls.append({"case":"sub_to_add","error":"Refuted","reason":str(failure),
                         "solver_witness_checked":True,"changed_text_hex":changed.hex(),
                         "fixed_example":{"args":[7,6,9,2],"core":49,"changed":53}})
    else:
        raise ValueError("incorrect arithmetic accepted")
    return {"schema":"hia.external.u64-register-campaign.v1","cases":cases,"controls":controls,
            "summary":{"distinct_programs":len(primary),"artifact_pairs":len(cases),
                       "obligations":sum(len(r["assessment"]["proof"]["checks"]) for r in cases),
                       "negative_controls":len(controls),"max_live_registers":max(peaks.values()),
                       "arities":sorted({r["assessment"]["proof"]["arguments"] for r in cases}),
                       "automatic_text_total_bytes":sum(r["assessment"]["proof"]["text_bytes"] for r in primary),
                       "default_program_text_total_bytes":sum(r["default_program_text_bytes"] for r in primary)}}
