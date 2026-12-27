"""Source-bound transport for a strict subset of ordinary HIA call instructions."""
from hashlib import sha256
import json
from pathlib import Path
import struct
import sys

HERE = Path(__file__).resolve().parent
WIRE = "298b528ed2d028a8dde0df06a8010f16bc535938180473a887646bad45dd63af"
MOD = (1<<64)-1
WORK,OUT,MAX_IN = 7696,3824,17296
PLAN = "hia.external.call-object.plan.v1"


def digest(raw):
    return sha256(raw).hexdigest()


def require(ok,why):
    if not ok:
        raise ValueError(why)


def unique(pairs):
    value = dict(pairs)
    require(len(value)==len(pairs),"duplicate JSON key")
    return value


def bundle(value):
    return (json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()


def read(path,pin=None):
    require(path.is_file() and not path.is_symlink() and path.stat().st_size<=2**20,"bounded regular file")
    data = path.read_bytes()
    require(len(data)<=2**20 and (pin is None or digest(data)==pin),"source identity")
    return data


def leaf(doc,fn):
    from hepta.hia_program import verify_program
    require(not any(op["op"]=="call" for op in fn["blocks"][0]["ops"]),"nested leaf call")
    return verify_program({"schema":doc["schema"],"module":fn["name"],"functions":[fn]})


def adapter(module,plan):
    from hepta.hia_program_native import IMPORTS,_LOADER_HOOKS
    from hepta.hia_program import verify_program
    root = HERE.parent/"native-plan-loop"
    read(root/"wire.py",WIRE)
    if str(root) not in sys.path:
        sys.path.append(str(root))
    import wire
    require(Path(wire.__file__).resolve()==root/"wire.py","serializer origin")
    p = verify_program(module)
    d = p.as_dict()
    require(d["schema"]=="hepta.hia.program.v9" and set(d)=={"module","functions","schema","exports"}
            and p.structured_bytes is None and 1<=len(d["functions"])<=4 and d["exports"],"explicit exports required")
    names = [f["name"] for f in d["functions"]]
    require(type(plan) is dict and set(plan)=={"schema","core_sha256","members"}
            and plan["schema"]==PLAN and plan["core_sha256"]==p.sha256
            and type(plan["members"]) is dict and set(plan["members"])==set(names),"module identity")
    items = []
    for f in d["functions"]:
        name = f["name"]
        params = f["params"]
        form = plan["members"][name]
        require(name not in IMPORTS|_LOADER_HOOKS and not name.startswith("__hia_") and type(form) is dict
                and 1<=len(params)<=6 and all(v["type"]=="u64" for v in params)
                and f["returns"]==["u64"] and not f["effects"] and len(f["blocks"])==1,"pure u64 members")
        block, = f["blocks"]
        require(block["id"]==f["entry"] and block["params"]==params and block["term"]["op"]=="ret",
                "straight-line member")
        ops = block["ops"]
        row = dict(name=name,arity=len(params),public=name in d["exports"])
        if not ops or ops[0]["op"]!="call":
            raw = wire.pack(leaf(d,f),form)
            row.update(kind="leaf")
        else:
            require(len(ops) in (1,3) and ops[0]["args"]==[v["name"] for v in params],
                    "unaltered argument vector")
            target = ops[0]["attrs"]["function"]
            result = ops[0]["out"][0]["name"]
            delta,post = 0,0
            if len(ops)==3:
                c,add = ops[1:]
                require(c["op"]=="const" and c["out"][0]["type"]=="u64"
                        and add["op"]=="int.add.wrap" and add["args"]==[result,c["out"][0]["name"]],
                        "single post-call addition")
                delta,post = c["attrs"]["value"],1
                result = add["out"][0]["name"]
            require(block["term"]["values"]==[result],"return must use the computed value")
            kind = "call.add.wrap.imm32" if post else "call"
            require(form=={"form":kind,"callee":target},"call shape or callee")
            raw = struct.pack("<8s7Q128s",b"HCALL001",len(params),post,delta,0,0,0,len(target),
                               target.encode("ascii")).ljust(4160,b"\0")
            row.update(kind=kind,target=target,delta=delta)
        row["frame"] = raw+struct.pack("<Q128s",len(name),name.encode("ascii"))
        items.append(row)
    return items


def packet(items):
    require(1<=len(items)<=4,"function count")
    wire = bytearray(struct.pack("<8sQ",b"HBATCH01",len(items)))
    for item in items:
        require(len(item["frame"])==4296,"member extent")
        wire.extend(struct.pack("<QQQ",MOD,MOD,int(item["public"])))
        wire.extend(item["frame"])
    return bytes(wire)


def case(name,items,program,expected=None,source=None,plan=None):
    return {"name":name,"inputs":[packet(items),b"\xcc"*WORK,b"\xa5"*OUT],"items":items,
            "expected":expected,"module":program,"source":source,"plan":plan}


def bind(name,source,plan,expected=None):
    from hepta.hia_agent_assembly import assemble_program
    module = assemble_program(source)
    return case(name,adapter(module,json.loads(plan,object_pairs_hook=unique)),module,expected,source,plan)
