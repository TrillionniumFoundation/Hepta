"""Bounded external serialization. Source and plan order stay separate."""
from hepta.hia_program_native import IMPORTS, _LOADER_HOOKS
from struct import pack_into

MAGIC = int.from_bytes(b"HPLAN001","little")
IN,WORK,OUT = 4160,4800,656
OPS = {"const":1,"int.add.wrap":2,"int.sub.wrap":3,"int.mul.wrap":4}
REGS = {name:i for i,name in enumerate(("rax","rcx","rdx","rbx","rsp","rbp","rsi","rdi",
                                        "r8","r9","r10","r11","r12","r13","r14","r15"))}
FORMS = {"literal":0,"mov32":1,"mov64":2,"reg":3,"imm8":4,"imm32":5}


def check(ok,reason):
    if not ok:
        raise ValueError(reason)


def pack(program,plan):
    doc = program.as_dict()
    check(program.structured_bytes is None and doc["schema"] in ("hepta.hia.program.v8","hepta.hia.program.v9")
          and len(doc["functions"])==1,"profile")
    fn, = doc["functions"]
    symbol = fn["name"]
    args = fn["params"]
    check(symbol not in IMPORTS|_LOADER_HOOKS and not symbol.startswith("__hia_") and
          doc.get("exports",[symbol])==[symbol] and fn["returns"]==["u64"] and fn["effects"]==[] and
          1<=len(args)<=6 and all(p["type"]=="u64" for p in args) and len(fn["blocks"])==1,"signature")
    block, = fn["blocks"]
    ops = block["ops"]
    check(block["params"]==args and block["id"]==fn["entry"] and block["term"]["op"]=="ret"
          and len(ops)<=64 and all(op["op"] in OPS and len(op["out"])==1 and op["out"][0]["type"]=="u64"
          for op in ops),"operation profile")
    check(type(plan) is dict and set(plan)=={"schema","function","core_sha256","steps","return_from"}
          and plan["schema"]=="hia.external.u64-register-plan.v1" and plan["function"]==symbol
          and plan["core_sha256"]==program.sha256 and type(plan["steps"]) is list and
          len(plan["steps"])==len(ops) and type(plan["return_from"]) is str,"identity")
    names = [p["name"] for p in args]+[op["out"][0]["name"] for op in ops]
    ids = {v:i+1 for i,v in enumerate(names)}
    data = bytearray(IN)
    pack_into("<8Q",data,0,MAGIC,len(args),len(ops),ids[block["term"]["values"][0]],
              REGS.get(plan["return_from"],255),0,0,0)
    for i,op in enumerate(ops,1):
        operands = [ids[x] for x in op["args"]] or [0,0]
        pack_into("<4Q",data,i*64,OPS[op["op"]],*operands,op["attrs"].get("value",0))
    for i,item in enumerate(plan["steps"],1):
        check(type(item) is dict and set(item)=={"value","target","form","swap"} and
              type(item["value"]) is str and type(item["form"]) is str and type(item["swap"]) is bool
              and (type(item["target"]) is str or item["target"] is None),"step fields")
        dst = 16 if item["target"] is None else REGS.get(item["target"],255)
        pack_into("<4Q",data,i*64+32,ids.get(item["value"],0),FORMS.get(item["form"],255),dst,int(item["swap"]))
    return bytes(data)
