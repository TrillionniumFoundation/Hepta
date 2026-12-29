"""Opt-in removal of unused scalar prefixes from private loan projections.

The public author checks the original and expanded Core. An HIA candidate
produces bytes. Independently rebuild the exact intended AST and require
verified, byte-identical output before forwarding it to the emitter.
"""
from pathlib import Path
from copy import deepcopy
from struct import pack
import json
import sys
from hashlib import sha256

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(Path.cwd()))
sys.path.insert(0,str(HERE))
from fields import need, encode, invoke, digest, verify_program, UPDATED, FIRST, SECOND
from hepta.hia_agent_assembly import assemble_program

EDITOR = "8e8823b78bb58ee7c20633af0c17056aeddf44715a59f2c35533ad1130fb4176"
PLAN = "fbe2be9dbcac5a0af5705a90073eff50bd56fd7dcb545d4a94e8377b3aa734de"
PLAN_CORE = "9e33664fba48ea6ad6f17c4a649a030c88c941b3f8a36313ebd3c251598b91b4"
TAGS = {"u8":1,"u32":1,"u64":1,"usize":1,"readbuf":2,"mutbuf":3}


def build(tool,editor):
    raw = (HERE/"projection.hepta").read_bytes()
    need(digest(raw)==PLAN and assemble_program(raw).sha256==PLAN_CORE,"editor Core")
    need(digest(tool.read_bytes())==UPDATED,"assembler identity")
    rc,code = invoke(tool,raw)
    need(not rc and digest(code)==EDITOR,"editor identity")
    with editor.open("xb") as stream:
        stream.write(code)
    editor.chmod(0o500)


def eligible(program,helper):
    need(program["schema"]=="hepta.hia.program.v8" and
         helper not in program["exports"],"private v8 helper required")
    targets = [f for f in program["functions"] if f["name"]==helper]
    need(len(targets)==1,"one definition")
    fn = targets[0]
    params = fn["params"]
    need(2<=len(params)<=512 and len(fn["blocks"])==1 and fn["effects"]==[],"call shape")
    block = fn["blocks"][0]
    need(block["params"]==params and block["id"]==fn["entry"] and not block["ops"],
         "one empty entry")
    types = [TAGS.get(arg["type"],0) for arg in params]
    tail = params[-1]
    need(types[-1] in (2,3) and all(tag==1 for tag in types[:-1]),"leading scalars")
    need(fn["returns"]==[tail["type"]] and fn.get("return_loans")==[tail["name"]]
         and block["term"]=={"op":"ret","values":[tail["name"]]},"return origin")
    calls = []
    for caller in program["functions"]:
        for b in caller["blocks"]:
            for op in b["ops"]:
                if op["attrs"].get("function")==helper:
                    need(op["op"]=="call" and len(op["args"])==len(params),"direct call only")
                    calls.append(op)
    need(1<=len(calls)<=64,"call count")
    return fn,types,calls


def request(program,helper):
    fn,tags,calls = eligible(program,helper)
    # Resolve by list identity, not by searching text for a repeated name.
    selected = [fn["params"],fn["blocks"][0]["params"]]+[op["args"] for op in calls]
    target = {id(a) for a in selected}
    need(len(target)==len(selected),"unshared JSON lists")
    wire = bytearray()
    ranges = []
    def write(obj):
        if type(obj) is dict:
            wire.extend(b"{")
            for i,(name,value) in enumerate(obj.items()):
                if i:
                    wire.extend(b",")
                wire.extend(encode(name)+b":")
                write(value)
            wire.extend(b"}")
        elif type(obj) is list:
            wire.extend(b"[")
            begin = len(wire)
            for i,item in enumerate(obj):
                if i:
                    wire.extend(b",")
                if id(obj) in target and i==len(obj)-1:
                    ranges.append((begin,len(wire)))
                write(item)
            wire.extend(b"]")
        else:
            wire.extend(encode(obj))
    write(program)
    need(bytes(wire)==encode(program) and len(target)==len(ranges),"ordered regions")
    count = len(tags)
    packet = (pack("<8Q",count,count-1,count-1,0,len(calls),len(ranges),len(wire),tags[-1])
              +bytes(tags)+b"".join(pack("<QQ",a,b) for a,b in ranges)+bytes(wire))
    need(len(packet)<=1048576,"editor packet budget")
    return packet


def independent(program,helper):
    original = deepcopy(program)
    fn,_,calls = eligible(original,helper)
    for row in [fn,fn["blocks"][0]]:
        row["params"] = [row["params"][-1]]
    for call in calls:
        call["args"] = [call["args"][-1]]
    return encode(original)


def transform(editor,wire,helper):
    original = verify_program(wire)
    obj = json.loads(wire)
    need(original.as_dict()==obj and wire==encode(obj),"canonical admitted input")
    packet = request(obj,helper)
    need(digest(editor.read_bytes())==EDITOR,"known editor")
    rc,body = invoke(editor,packet)
    need(not rc and body==independent(obj,helper),"exact HIA edit")
    target = verify_program(body)
    need(json.loads(body)==target.as_dict() and obj["exports"]==target.as_dict()["exports"],
         "candidate admission")
    return target,body,packet
