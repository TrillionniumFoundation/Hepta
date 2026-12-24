"""Strict explicit HCFG6404 representation-only scalar stack-argument profile."""
import struct,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from hepta.hia_program import verify_program
from tools.qualify_hia_program import function,block,operation,ret
if not __debug__:raise RuntimeError("explicit profile requires assertions enabled")
MAGIC=int.from_bytes(b"HCFG6404","little")
OPS={"const":1,"int.add.wrap":2,"int.sub.wrap":3,"int.mul.wrap":4,"call":5}
def admit(document):
    p=verify_program(document);d=p.as_dict();fs=d["functions"];assert 1<=len(fs)<=4 and d["exports"]==[fs[0]["name"]]
    names={f["name"]:i for i,f in enumerate(fs)};graph={}
    for f in fs:
        assert len(f["params"])<=9 and all(x["type"]=="u64" for x in f["params"]) and f["returns"]==["u64"] and f["effects"]==[]
        assert len(f["blocks"])==1 and f["blocks"][0]["id"]==f["entry"] and f["blocks"][0]["params"]==f["params"]
        b=f["blocks"][0];assert len(b["ops"])<=8 and len(f["params"])+len(b["ops"])<=17 and b["term"]["op"]=="ret" and len(b["term"]["values"])==1
        graph[f["name"]]={op["attrs"]["function"] for op in b["ops"] if op["op"]=="call"}
    ranks={};active=set()
    def rank(k):
        assert k in names and k not in active
        if k not in ranks:
            active.add(k);ranks[k]=max((1+rank(x) for x in graph[k]),default=0);active.remove(k)
        return ranks[k]
    rank(fs[0]["name"]);assert set(ranks)==set(names)
    raw=bytearray(struct.pack("<4Q",MAGIC,len(fs),0,0))
    for f in fs:
        b=f["blocks"][0];params=b["params"];slots={x["name"]:i for i,x in enumerate(params)};records=[]
        for i,op in enumerate(b["ops"]):
            code=OPS[op["op"]];assert len(op["out"])==1 and op["out"][0]["type"]=="u64" and op["out"][0]["name"] not in slots
            if code==1:
                assert op["args"]==[] and set(op["attrs"])=={"value"} and type(op["attrs"]["value"]) is int and 0<=op["attrs"]["value"]<1<<64
                row=[code,0,0,op["attrs"]["value"],0,0]+[0]*10
            elif code==5:
                assert set(op["attrs"])=={"function"};t=op["attrs"]["function"];target=names[t];argc=len(op["args"]);assert ranks[t]<ranks[f["name"]] and argc==len(fs[target]["params"])<=9
                a=[slots[n] for n in op["args"]]+[0]*(9-argc);row=[code,0,0,0,target,argc]+a+[0]
            else:
                assert len(op["args"])==2 and op["attrs"]=={};row=[code,slots[op["args"][0]],slots[op["args"][1]],0,0,0]+[0]*10
            assert len(row)==16;records.extend(row);slots[op["out"][0]["name"]]=len(params)+i
        result=slots[b["term"]["values"][0]]
        raw.extend(struct.pack("<4Q",len(params),len(b["ops"]),ranks[f["name"]],result));raw.extend(struct.pack("<128Q",*(records+[0]*(128-len(records)))))
    return p,bytes(raw)
def fixtures():
    params=[("a"+str(i),"u64") for i in range(9)];ops=[];prev="a0"
    for i in range(1,9):
        out="r"+str(i);ops.append(operation("int.sub.wrap" if i%2 else "int.add.wrap",[prev,"a"+str(i)],[(out,"u64")]));prev=out
    leaf=function("hia_nine_alt",params,["u64"],[],[block("entry",params,ops,ret(prev))])
    swap=[x[0] for x in params];swap[1],swap[8]=swap[8],swap[1]
    wrapper=function("hia_call_nine_alt",params,["u64"],[],[block("entry",params,[
        operation("call",swap,[("inner","u64")],function="hia_nine_alt"),
        operation("int.add.wrap",["inner","a0"],[("result","u64")])],ret("result"))])
    doc1={"schema":"hepta.hia.program.v8","module":"hia_nine_pure_u64","functions":[leaf],"exports":["hia_nine_alt"]}
    doc2={"schema":"hepta.hia.program.v8","module":"hia_nine_stack_call","functions":[wrapper,leaf],"exports":["hia_call_nine_alt"]}
    mask=(1<<64)-1;inputs=[[0]*9,[mask]*9,list(range(9)),[1<<i for i in range(9)],[(1<<64)-1-i for i in range(9)]]
    for i in range(9):
        for x in (1,255,1<<63,mask):
            row=[0]*9;row[i]=x;inputs.append(row)
    import random
    rng=random.Random(6404);inputs.extend([[rng.getrandbits(64) for _ in range(9)] for _ in range(32)])
    def alt(v):return sum(x if i%2==0 else -x for i,x in enumerate(v))&mask
    a=[];b=[]
    for v in inputs:
        w=list(v);w[1],w[8]=w[8],w[1]
        a.append({"arguments":v,"expected":alt(v)});b.append({"arguments":v,"expected":(alt(w)+v[0])&mask})
    return [{"name":"hia_nine_alt","type":"u64","document":doc1,"cases":a},{"name":"hia_call_nine_alt","type":"u64","document":doc2,"cases":b}]
