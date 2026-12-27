"""Fixed positive source modules, raw call-record rejections, and host transport controls."""
from copy import deepcopy
import json
import struct
from binding import HERE,MOD,adapter,bind,bundle,digest,read,require,unique

PINS = {
    "cascade.hepta":"5ea9831580ae88a32daf2fa8010b59219dfdb849cb169615f654d2dd8428c944",
    "cascade.plan.json":"e1133900e1111ccf968ce51c8e9f975c084a3472cdd1473ba331d0f454904848",
    "dispatch.hepta":"5cbf12905fdfb55209f065268cd8fc7a5e78ae7a8c8e1f5506ac412a4d3a4bf0",
    "dispatch.plan.json":"4b74e1a62555123a7a149b6476106ecd04ca4ad38205150a999cfe216854f560",
    "plain.hepta":"711c6ae312fb290426e341620f2908dbf7d60aad843a5e019a61331d58e7b451",
    "plain.plan.json":"a4071fc66a5834f307106196973507b2d9b3f70279c01abae2ff36b29b576aaa",
    "pricing.hepta":"043a4219e087e0b8f00c2c6effc8e4833f78d3a2174d9850a95c432a10c2e6a6",
    "pricing.plan.json":"e0b1bc473ddf88839de3777581f1de199b8ea5071cc3c9aa7bb7346fd03b9e74",
    "six.hepta":"fb746c84b5eb336a7744981234c20be34cf2e355db1b39b33dce403238706b12",
    "six.plan.json":"8de3551467dd145ab9253c5dbb44959ae9c6c61a80dac918feb0e53ef74b3e11",
}


def capture():
    return {k:read(HERE/"example"/k,pin) for k,pin in PINS.items()}


def fixed(data):
    modules = {name:bind(name,data[name+".hepta"],data[name+".plan.json"],0)
               for name in ("pricing","cascade","dispatch","six","plain")}
    tests = list(modules.values())
    def change(label,status,field,value,*,which="pricing",index=0):
        original = modules[which]
        offset = 40+4320*index+field
        edited = bytearray(original["inputs"][0])
        raw = struct.pack("<Q",value) if type(value) is int else value
        edited[offset:offset+len(raw)] = raw
        require(bytes(edited)!=original["inputs"][0],"unchanged mutation")
        tests.append(dict(name=label,inputs=[bytes(edited),*original["inputs"][1:]],
                          expected=status,base=which,items=original["items"]))
    def rename(label,status,target,member):
        change(label,status,56,struct.pack("<Q128s",len(target),target.encode()),which="cascade",index=member)
    change("unresolved",21,64,b"W")
    change("target_padding",21,191,b"x")
    change("target_width_mismatch",21,56,7)
    change("public_destination",22,-8,1,index=2)
    change("different_arity",23,8,5,index=1)
    rename("self_recursion",24,"step1",1)
    rename("reverse_edge",24,"step1",2)
    change("empty_name",20,56,0)
    change("too_long",20,56,129)
    change("empty_signature",20,8,0)
    change("arity_seven",20,8,7)
    change("unknown_form",20,16,2)
    change("hidden_payload",20,24,1,index=1)
    change("positive_overflow",20,24,1<<31)
    change("negative_overflow",20,24,MOD-(1<<31))
    change("reserved_input",20,48,1)
    change("end_padding",20,4152,1)
    change("last_bad_plan",11,32,11,index=2)
    change("conflicting_range",17,-24,0,index=2)
    change("duplicate_symbol",16,4160,struct.pack("<Q128s",5,b"score"),index=2)
    return tests


def host_controls(module):
    from hepta.hia_agent_assembly import assemble_program
    original = json.loads(module["plan"],object_pairs_hook=unique)
    rejected = []
    def reject(name,program,action):
        plan = deepcopy(original)
        plan["core_sha256"] = program.sha256
        action(plan)
        try:
            adapter(program,plan)
        except ValueError as e:
            rejected.append(dict(name=name,reason=str(e),core_sha256=program.sha256))
        else:
            raise ValueError("transport accepted "+name)
    p = module["module"]
    reject("unbound",p,lambda x:x.update(core_sha256="0"*64))
    reject("wrong_callee",p,lambda x:x["members"]["score"].update(callee="forward"))
    reject("foreign_member",p,lambda x:x["members"].update(other={}))
    reject("extra_bytes",p,lambda x:x["members"]["score"].update(code="00"))
    for label,old,new in (("reordered_arguments",b"call weighted(x,gain",b"call weighted(gain,x"),
                          ("unsupported_op",b"int.add.wrap(call_result,fee)",b"int.sub.wrap(call_result,fee)"),
                          ("return_wrong_value",b"ret(result)",b"ret(call_result)")):
        changed = assemble_program(module["source"].replace(old,new,1))
        require(changed.sha256!=p.sha256,"unchanged source control")
        reject(label,changed,lambda x:None)
    return rejected
