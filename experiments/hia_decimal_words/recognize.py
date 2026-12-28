"""Identify single-block little-endian helpers by dataflow and bit-vector equivalence."""
from dataclasses import dataclass
from hashlib import sha256
import z3 as z

from register_core import WIDTH


@dataclass(frozen=True)
class Codec:
    write:bool
    size:int
    proof_sha256:str


def recognize(fn):
    params=fn["params"]
    types=[p["type"] for p in params]
    reading=types==["readbuf","usize"] and len(fn["returns"])==1 and fn["returns"][0] in WIDTH
    writing=len(types)==3 and types[:2]==["mutbuf","usize"] and types[2] in WIDTH and not fn["returns"]
    if not (reading or writing) or len(fn["blocks"])!=1:
        return
    b=fn["blocks"][0]
    if b["term"]["op"]!="ret" or b["params"]!=params or len(b["ops"])>96:
        return
    owner=params[0]["name"]
    width=WIDTH[fn["returns"][0] if reading else types[2]]
    if width not in (16,32,64):
        return
    ctx=z.Context()
    position=z.BitVec("offset",64,ctx)
    value=z.BitVec("value",width,ctx)
    env={params[1]["name"]:position}
    if writing:
        env[params[2]["name"]]=value
    stream=[]
    checks=[]
    for ins in b["ops"]:
        kind=ins["op"]
        args=ins["args"]
        out=ins["out"]
        if any(v["type"] not in WIDTH for v in out):
            return
        if kind in ("buffer.load","buffer.store"):
            if args[0]!=owner or reading!=(kind=="buffer.load") or len(stream)>=8:
                return
            checks.append(env[args[1]]==position+len(stream))
            if reading:
                v=z.BitVec("b"+str(len(stream)),8,ctx)
                stream.append(v)
            else:
                stream.append(env[args[2]])
                continue
        elif kind=="const":
            v=z.BitVecVal(int(ins["attrs"]["value"]),WIDTH[out[0]["type"]],ctx)
        elif kind=="int.cast" and ins["attrs"]=={"mode":"wrap"}:
            a=env[args[0]]
            w=WIDTH[out[0]["type"]]
            v=z.Extract(w-1,0,a) if w<a.size() else z.ZeroExt(w-a.size(),a)
        elif kind in ("int.add.wrap","int.mul.wrap","int.sub.wrap"):
            a,d=(env[k] for k in args)
            v={"int.add.wrap":a+d,"int.mul.wrap":a*d,"int.sub.wrap":a-d}[kind]
        elif kind=="int.shr.checked":
            a,d=(env[k] for k in args)
            # Restrict shifts to the nontrapping constant form admitted
            # by the fallback emitter, even in dead computations.
            if not z.is_bv_value(d) or d.as_long()>=a.size():
                return
            v=z.LShR(a,d)
        else:
            return
        if len(out)!=1 or v.size()!=WIDTH[out[0]["type"]]:
            return
        env[out[0]["name"]]=v
    size=len(stream)
    if size not in (2,4,8) or size*8>width or (writing and size*8!=width):
        return
    combined=z.ZeroExt(width-size*8,z.Concat(*reversed(stream)))
    checks.append(combined==(value if writing else env[b["term"]["values"][0]]))
    solver=z.SolverFor("QF_BV",ctx)
    solver.set(timeout=5000)
    solver.add(z.Not(z.And(*checks)))
    query=solver.to_smt2()
    if solver.check()!=z.unsat:
        return
    return Codec(writing,size,sha256(query.encode()).hexdigest())
