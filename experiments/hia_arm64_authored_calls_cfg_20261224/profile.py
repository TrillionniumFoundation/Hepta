"""Strict explicit HCFG6402 Core admission and representation-only packet."""
import struct,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from hepta.hia_program import verify_program
from hepta.hia_agent_assembly import assemble_program
if not __debug__:raise RuntimeError("explicit profile requires assertions enabled")
MAGIC=int.from_bytes(b"HCFG6402","little")
OPS={"const":1,"int.add.wrap":2,"int.sub.wrap":3,"int.mul.wrap":4,"compare.eq":5,"compare.ne":6,"compare.lt":7,"call":8}
def admit(document):
    p=verify_program(document);d=p.as_dict();fs=d["functions"];assert 1<=len(fs)<=4
    assert d["exports"]==[fs[0]["name"]]
    functions={f["name"]:i for i,f in enumerate(fs)};graph={}
    first=[];count=0
    for f in fs:
        assert len(f["params"])<=4 and all(x["type"]=="u64" for x in f["params"]) and f["effects"]==[] and f["returns"]==["u64"]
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
    for i,f in enumerate(fs):raw.extend(struct.pack("<4Q",first[i],len(f["blocks"]),len(f["params"]),ranks[f["name"]]))
    for fi,f in enumerate(fs):
        blocks=f["blocks"];ids={b["id"]:first[fi]+i for i,b in enumerate(blocks)}
        for b in blocks:
            params=b["params"];ops=b["ops"];assert len(params)<=4 and len(ops)<=4 and all(x["type"]=="u64" for x in params)
            slots={x["name"]:(i,"u64") for i,x in enumerate(params)};records=[]
            def slot(name,typ):
                i,t=slots[name];assert t==typ;return i
            for i,op in enumerate(ops):
                code=OPS[op["op"]];assert len(op["out"])==1
                x=op["out"][0];t="bool" if 5<=code<=7 else "u64";assert x["name"] not in slots and x["type"]==t
                if code==1:
                    assert op["args"]==[] and set(op["attrs"])=={"value"} and type(op["attrs"]["value"]) is int
                    v=op["attrs"]["value"];assert 0<=v<1<<64;rec=(code,0,0,v,0,0,0,0)
                elif code==8:
                    assert set(op["attrs"])=={"function"};name=op["attrs"]["function"];target=functions[name];argc=len(op["args"])
                    assert ranks[name]<ranks[f["name"]] and argc==len(fs[target]["params"])<=4
                    a=[slot(v,"u64") for v in op["args"]]+[0]*(4-argc)
                    rec=(code,a[0],a[1],0,target,argc,a[2],a[3])
                else:
                    assert len(op["args"])==2 and op["attrs"]=={}
                    rec=(code,slot(op["args"][0],"u64"),slot(op["args"][1],"u64"),0,0,0,0,0)
                records.extend(rec);slots[x["name"]]=(len(params)+i,t)
            def edge(e):
                idx=ids[e["target"]];args=e["args"];assert len(args)==len(blocks[idx-first[fi]]["params"])<=4
                args=[slot(v,"u64") for v in args];return idx,len(args),args+[0]*(4-len(args))
            term=b["term"];t0=a0=t1=a1=cond=0;v0=v1=[0]*4
            if term["op"]=="ret":
                kind=1;assert len(term["values"])==1;cond=slot(term["values"][0],"u64")
            elif term["op"]=="jump":
                kind=2;t0,a0,v0=edge(term)
            else:
                assert term["op"]=="branch";kind=3;cond=slot(term["cond"],"bool");t0,a0,v0=edge(term["then"]);t1,a1,v1=edge(term["else"])
            records += [0]*(32-len(records));raw.extend(struct.pack("<48Q",len(params),len(ops),kind,cond,t0,a0,t1,a1,*v0,*v1,*records))
    return p,bytes(raw)
def fixtures():
    src=ROOT/"tests/fixtures/hia_arm64_call_module/calls.hepta";d=assemble_program(src.read_bytes()).as_dict();original={f["name"]:f for f in d["functions"]}
    mask=(1<<64)-1
    def alpha(a,b):
        p=(a*b-a)&mask
        return (p+b*p)&mask
    vals=(0,1,2,3,255,1<<32,1<<63,mask-1,mask);rows1=[];rows2=[]
    for a in vals:
        for b in vals:
            rows1.append({"arguments":[a,b],"expected":alpha(a,b)})
            for c in (0,1,mask):
                rows2.append({"arguments":[a,b,c],"expected":(alpha(a,b)+c)&mask})
    return [{"name":name,"type":"u64","document":{"schema":d["schema"],"module":d["module"],"functions":[original[n] for n in closure],"exports":[name]},"cases":rows} for name,closure,rows in (("alpha",("alpha","beta","gamma"),rows1),("zeta",("zeta","alpha","beta","gamma"),rows2))]
