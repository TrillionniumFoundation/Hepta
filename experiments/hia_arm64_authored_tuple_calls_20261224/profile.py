"""Strict explicit HCFG6403 Core admission and representation-only packet."""
import struct,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from hepta.hia_program import verify_program
from hepta.hia_agent_assembly import assemble_program
if not __debug__:raise RuntimeError("explicit profile requires assertions enabled")
MAGIC=int.from_bytes(b"HCFG6403","little")
OPS={"const":1,"int.add.wrap":2,"int.sub.wrap":3,"int.mul.wrap":4,"compare.eq":5,"compare.ne":6,"compare.lt":7,"call":8}
def admit(document):
    p=verify_program(document);d=p.as_dict();fs=d["functions"];assert 1<=len(fs)<=4
    assert d["exports"]==[fs[0]["name"]] and fs[0]["returns"]==["u64"]
    functions={f["name"]:i for i,f in enumerate(fs)};graph={}
    first=[];count=0
    for f in fs:
        assert len(f["params"])<=4 and all(x["type"]=="u64" for x in f["params"]) and f["effects"]==[] and len(f["returns"])<=2 and all(t=="u64" for t in f["returns"])
        assert 1<=len(f["blocks"])<=8 and f["blocks"][0]["id"]==f["entry"] and f["blocks"][0]["params"]==f["params"]
        first.append(count);count+=len(f["blocks"])
        graph[f["name"]]={op["attrs"]["function"] for b in f["blocks"] for op in b["ops"] if op["op"]=="call"}
    assert 1<=count<=8
    ranks={};active=set()
    def rank(name):
        assert name in functions and name not in active
        if name not in ranks:
            active.add(name);ranks[name]=max((1+rank(k) for k in graph[name]),default=0);active.remove(name)
        return ranks[name]
    rank(fs[0]["name"]);assert set(ranks)==set(functions) and all(r<len(fs) for r in ranks.values())
    raw=bytearray(struct.pack("<4Q",MAGIC,len(fs),count,0))
    for i,f in enumerate(fs):raw.extend(struct.pack("<6Q",first[i],len(f["blocks"]),len(f["params"]),ranks[f["name"]],len(f["returns"]),0))
    for fi,f in enumerate(fs):
        blocks=f["blocks"];ids={b["id"]:first[fi]+i for i,b in enumerate(blocks)}
        for b in blocks:
            params=b["params"];ops=b["ops"];assert len(params)<=4 and len(ops)<=4 and all(x["type"]=="u64" for x in params)
            slots={x["name"]:(i,"u64") for i,x in enumerate(params)};records=[]
            def slot(name,typ):
                i,t=slots[name];assert t==typ;return i
            defined=len(params)
            for i,op in enumerate(ops):
                code=OPS[op["op"]];out=op["out"]
                if code==8:
                    assert set(op["attrs"])=={"function"};name=op["attrs"]["function"];target=functions[name];argc=len(op["args"]);returns=len(out)
                    assert ranks[name]<ranks[f["name"]] and argc==len(fs[target]["params"])<=4 and returns==len(fs[target]["returns"])<=2
                    assert all(x["type"]=="u64" for x in out)
                    a=[slot(v,"u64") for v in op["args"]]+[0]*(4-argc)
                    rec=(code,a[0],a[1],returns,target,argc,a[2],a[3])
                else:
                    assert len(out)==1 and out[0]["type"]==("bool" if code>=5 else "u64")
                    if code==1:
                        assert op["args"]==[] and set(op["attrs"])=={"value"} and type(op["attrs"]["value"]) is int
                        v=op["attrs"]["value"];assert 0<=v<1<<64;rec=(code,0,0,v,0,0,0,0)
                    else:
                        assert len(op["args"])==2 and op["attrs"]=={}
                        rec=(code,slot(op["args"][0],"u64"),slot(op["args"][1],"u64"),0,0,0,0,0)
                assert defined+len(out)<=8
                for x in out:
                    assert x["name"] not in slots;slots[x["name"]]=(defined,x["type"]);defined+=1
                records.extend(rec)
            def edge(e):
                idx=ids[e["target"]];args=e["args"];assert len(args)==len(blocks[idx-first[fi]]["params"])<=4
                args=[slot(v,"u64") for v in args];return idx,len(args),args+[0]*(4-len(args))
            term=b["term"];t0=a0=t1=a1=cond=0;v0=v1=[0]*4
            if term["op"]=="ret":
                kind=1;assert len(term["values"])==len(f["returns"]);
                if term["values"]:cond=slot(term["values"][0],"u64")
                if len(term["values"])==2:t0=slot(term["values"][1],"u64")
            elif term["op"]=="jump":
                kind=2;t0,a0,v0=edge(term)
            else:
                assert term["op"]=="branch";kind=3;cond=slot(term["cond"],"bool");t0,a0,v0=edge(term["then"]);t1,a1,v1=edge(term["else"])
            records += [0]*(32-len(records));raw.extend(struct.pack("<48Q",len(params),len(ops),kind,cond,t0,a0,t1,a1,*v0,*v1,*records))
    return p,bytes(raw)
def fixtures():
    from tests.test_hia_program_native import scalar_document
    from tools.qualify_hia_program import function,block,operation,ret
    d=scalar_document();original={f["name"]:f for f in d["functions"]}
    first={"schema":d["schema"],"module":d["module"],"functions":[original[n] for n in ("tuple_call","pair","no_result")],"exports":["tuple_call"]}
    params=[("a","u64"),("b","u64")]
    wrapper=function("hia_pair_recombine",params,["u64"],[],[
        block("entry",params,[operation("call",["a","b"],[("left","u64"),("right","u64")],function="pair"),operation("int.mul.wrap",["left","right"],[("product","u64")]),operation("int.add.wrap",["product","left"],[("result","u64")])],ret("result"))])
    second={"schema":"hepta.hia.program.v8","module":"hia_ordered_pair_recombine","functions":[wrapper,original["pair"]],"exports":["hia_pair_recombine"]}
    mask=(1<<64)-1;vals=(0,1,2,3,255,1<<32,1<<63,mask-1,mask);a=[];b=[]
    for x in vals:
        for y in vals:
            a.append({"arguments":[x,y],"expected":(y-x)&mask});b.append({"arguments":[x,y],"expected":(x*y+y)&mask})
    return [{"name":"tuple_call","type":"u64","document":first,"cases":a},{"name":"hia_pair_recombine","type":"u64","document":second,"cases":b}]
