"""Closed explicit ownership-check wire; no ordinary Core/target selection."""
from __future__ import annotations
from dataclasses import dataclass
from hashlib import sha256
import json,struct
from author import HEADER,STRIDE,MAX_BLOCKS,MAX_VALUES,MAX_OPS,MAX_PARAMS,NONE,MAGIC

TYPES={"u64":1,"usize":2,"u32":3,"u8":4,"bool":5,"readbuf":6,"mutbuf":7,"buffer":8}
OPERATIONS={"const":1,"buffer.new":2,"buffer.try_new":3,"owner.move":4,"owner.drop":5,
            "borrow.read":6,"borrow.mut":7,"loan.end":8,"buffer.load":9,"buffer.store":10}
ARITIES={1:(0,1),2:(1,1),3:(1,2),4:(1,1),5:(1,0),6:(1,1),7:(1,1),8:(1,0),9:(2,1),10:(3,0)}
RESULT_TYPES={2:("buffer",),3:("buffer","bool"),4:("buffer",),5:(),6:("readbuf",),7:("mutbuf",),8:(),9:("u8",),10:()}

class ScopeRejected(ValueError):pass

def require(ok,msg):
    if not ok:raise ScopeRejected(msg)
def wire(x):return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False).encode()
def digest(x):return sha256(x).hexdigest()

@dataclass(frozen=True)
class BoundPacket:
    core:bytes
    packet:bytes
    core_sha256:str
    packet_sha256:str

def capture(raw):
    from hepta.hia_program import _decode,_reference_primitive_structure
    require(type(raw) is bytes,"explicit immutable canonical Core bytes required")
    d,canonical=_decode(raw)
    require(canonical==raw,"explicit canonical Core identity required")
    fs,maps=_reference_primitive_structure(d)
    require(set(d)=={"schema","module","functions"} and d["schema"]=="hepta.hia.program.v9"
        and list(fs)==["f0"],"explicit single v9 non-exported source entry required")
    fn=fs["f0"]
    require(set(fn)=={"name","params","returns","effects","entry","blocks"} and fn["returns"]==["u32"]
        and [p["type"] for p in fn["params"]]==["readbuf","mutbuf","mutbuf"]
        and set(fn["effects"])=={"alloc","read","write","trap"},"exact bounded owner candidate function signature required")
    blocks=fn["blocks"]
    require(1<=len(blocks)<=MAX_BLOCKS and blocks[0]["id"]==fn["entry"],"bounded topological CFG entry required")
    bids={b["id"]:i for i,b in enumerate(blocks)}
    values={}
    def define(p):
        require(p["type"] in TYPES and p["name"] not in values,"bounded value definition/type required")
        values[p["name"]]=len(values)
    for b in blocks:
        require(3<=len(b["params"])<=MAX_PARAMS and len(b["ops"])<=MAX_OPS
            and [p["type"] for p in b["params"][:3]]==["readbuf","mutbuf","mutbuf"],"exact old formal prefix and bounded block required")
        for p in b["params"]:define(p)
        for ins in b["ops"]:
            require(ins["op"] in OPERATIONS,"unsupported operation: "+ins["op"])
            code=OPERATIONS[ins["op"]]
            require((len(ins["args"]),len(ins["out"]))==ARITIES[code],"closed operation arity required")
            if code==1:
                require(set(ins["attrs"])=={"value"} and ins["out"][0]["type"] in ("u64","usize","u32","u8","bool"),"closed constant")
                val=ins["attrs"]["value"]; typ=ins["out"][0]["type"]
                require(type(val) is bool if typ=="bool" else type(val) is int and 0<=val<1<<64,"closed constant wire value")
            else:
                require(ins["attrs"]=={} and tuple(p["type"] for p in ins["out"])==RESULT_TYPES[code],"closed operation result/attributes")
            for p in ins["out"]:define(p)
    require(3<=len(values)<=MAX_VALUES,"bounded SSA inventory")
    def value(name):
        # Undefined global names cannot be encoded. A globally defined but
        # out-of-block/consumed name is still encoded; native checker refuses.
        require(name in values,"argument has no declared SSA definition")
        return values[name]
    packet=bytearray(HEADER+len(blocks)*STRIDE)
    struct.pack_into("<8Q",packet,0,MAGIC,1,len(blocks),len(values),15,0,0,0)
    for bid,b in enumerate(blocks):
        base=HEADER+bid*STRIDE;term=b["term"]
        head=[len(b["params"]),len(b["ops"]),0,NONE,0,0,0,0]
        if term["op"]=="ret":
            require(len(term["values"])==1,"exact scalar result")
            head[2:4]=[1,value(term["values"][0])];edges=[]
        elif term["op"]=="jump":
            head[2]=2;edges=[term]
        elif term["op"]=="branch":
            head[2:4]=[3,value(term["cond"])];edges=[term["then"],term["else"]]
        else:raise ScopeRejected("unsupported terminator")
        for arm,edge in enumerate(edges):
            t=bids[edge["target"]]
            require(t>bid and len(edge["args"])<=MAX_PARAMS,"acyclic forward-only closed CFG")
            head[4+arm*2:6+arm*2]=[t,len(edge["args"])]
            for i,v in enumerate(edge["args"]):struct.pack_into("<Q",packet,base+192+arm*64+i*8,value(v))
        struct.pack_into("<8Q",packet,base,*head)
        for i,p in enumerate(b["params"]):struct.pack_into("<2Q",packet,base+64+i*16,value(p["name"]),TYPES[p["type"]])
        for i,ins in enumerate(b["ops"]):
            c=OPERATIONS[ins["op"]]; row=[c]+[NONE]*7
            for j,p in enumerate(ins["out"]):row[j+1]=value(p["name"])
            for j,v in enumerate(ins["args"]):row[j+3]=value(v)
            if c==1:row[6:]=[TYPES[ins["out"][0]["type"]],int(ins["attrs"]["value"])]
            struct.pack_into("<8Q",packet,base+320+i*64,*row)
    result=bytes(packet)
    return BoundPacket(raw,result,digest(raw),digest(result))

def verify_binding(raw, bound):
    require(type(bound) is BoundPacket,"explicit source-derived bound packet")
    again=capture(raw)
    require(again==bound,"exact canonical Core-to-packet binding mismatch")
    return again
