"""Explicit HCFG6401 representation-only admission; no target machine words."""
if not __debug__:
    raise SystemExit("qualification requires active assertions")

import struct,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
from pure_custody import owner_guard
MAGIC=int.from_bytes(b"HCFG6401","little")
OPS={"const":1,"int.add.wrap":2,"int.sub.wrap":3,"int.mul.wrap":4,"compare.eq":5,"compare.ne":6,"compare.lt":7}
def admit(document):
    owner_guard()
    from hepta.hia_program import verify_program
    p=verify_program(document);d=p.as_dict()
    assert len(d["functions"])==1
    f=d["functions"][0];assert d["exports"]==[f["name"]] and f["effects"]==[] and f["returns"]==["u64"]
    assert len(f["params"])<=4 and all(x["type"]=="u64" for x in f["params"])
    blocks=f["blocks"];assert 1<=len(blocks)<=8 and blocks[0]["id"]==f["entry"] and blocks[0]["params"]==f["params"]
    ids={b["id"]:i for i,b in enumerate(blocks)}
    packet=bytearray(struct.pack("<4Q",MAGIC,len(blocks),len(f["params"]),0))
    for b in blocks:
        params=b["params"];ops=b["ops"];assert len(params)<=4 and len(ops)<=4 and all(x["type"]=="u64" for x in params)
        slots={x["name"]:(i,"u64") for i,x in enumerate(params)};records=[]
        def slot(name,typ):
            i,t=slots[name];assert t==typ;return i
        for i,op in enumerate(ops):
            code=OPS[op["op"]];assert len(op["out"])==1
            x=op["out"][0];t="bool" if code>=5 else "u64";assert x["name"] not in slots and x["type"]==t
            if code==1:
                assert op["args"]==[] and set(op["attrs"])=={"value"} and type(op["attrs"]["value"]) is int
                v=op["attrs"]["value"];assert 0<=v<1<<64;rec=(code,0,0,v)
            else:
                assert len(op["args"])==2 and op["attrs"]=={}
                rec=(code,slot(op["args"][0],"u64"),slot(op["args"][1],"u64"),0)
            records.extend(rec);slots[x["name"]]=(len(params)+i,t)
        def edge(e):
            target=ids[e["target"]];args=e["args"];assert len(args)==len(blocks[target]["params"])<=4
            args=[slot(x,"u64") for x in args]
            return target,len(args),args+[0]*(4-len(args))
        term=b["term"];target0=count0=target1=count1=cond=0;a0=a1=[0]*4
        if term["op"]=="ret":
            kind=1;assert len(term["values"])==1;cond=slot(term["values"][0],"u64")
        elif term["op"]=="jump":
            kind=2;target0,count0,a0=edge(term)
        else:
            assert term["op"]=="branch";kind=3;cond=slot(term["cond"],"bool");target0,count0,a0=edge(term["then"]);target1,count1,a1=edge(term["else"])
        records += [0]*(16-len(records))
        packet.extend(struct.pack("<32Q",len(params),len(ops),kind,cond,target0,count0,target1,count1,*a0,*a1,*records))
    return p,bytes(packet)
def fixtures():
    owner_guard()
    from tools.qualify_hia_program import function,block,branch,jump,constant,operation,ret
    from tests.test_hia_program_native import scalar_document
    base=scalar_document();edge=next(f for f in base["functions"] if f["name"]=="edge_swap")
    a={"schema":base["schema"],"module":base["module"],"functions":[edge],"exports":["edge_swap"]}
    params=[("a","u64"),("b","u64")]
    diamond=function("hia_cfg_diamond",params,["u64"],[],[
        block("entry",params,[operation("compare.lt",["a","b"],[("lt","bool")])],branch("lt","small",["a","b"],"large",["a","b"])),
        block("small",[("sa","u64"),("sb","u64")],[operation("int.add.wrap",["sa","sb"],[("sum","u64")])],jump("done","sum")),
        block("large",[("la","u64"),("lb","u64")],[operation("int.sub.wrap",["la","lb"],[("diff","u64")])],jump("done","diff")),
        block("done",[("v","u64")],[constant("k","u64",0x1000100020003),operation("int.mul.wrap",["v","k"],[("result","u64")])],ret("result"))])
    b={"schema":"hepta.hia.program.v8","module":"hia_explicit_cfg_diamond","functions":[diamond],"exports":["hia_cfg_diamond"]}
    mask=(1<<64)-1;rows1=[];rows2=[]
    for x,y in ((7,11),(0,0),(0,mask),(mask,3),(mask,mask),(0x123456789abcdef,0xfedcba9876543210)):
        for n in (0,1,2,3,17,64):
            first,second=(y,x) if n&1 else (x,y)
            rows1.append({"arguments":[x,y,n],"expected":(first*1000+second)&mask})
    vals=(0,1,2,127,128,255,256,1<<31,1<<32,1<<63,mask-1,mask)
    for x in vals:
        for y in vals:
            result=(x+y if x<y else x-y)*0x1000100020003
            rows2.append({"arguments":[x,y],"expected":result&mask})
    return [{"name":"edge_swap","type":"u64","document":a,"cases":rows1},{"name":"hia_cfg_diamond","type":"u64","document":b,"cases":rows2}]
