"""Strict explicit HCFG6405 Core admission and representation-only packet."""
import struct,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from hepta.hia_program import verify_program
from hepta.hia_agent_assembly import assemble_program
if not __debug__:raise RuntimeError("explicit profile requires assertions enabled")
MAGIC=int.from_bytes(b"HCFG6405","little")
OPS={"const":1,"int.add.wrap":2,"int.sub.wrap":3,"int.mul.wrap":4,"compare.eq":5,"compare.ne":6,"compare.lt":7,"call":8}
def admit(document):
    p=verify_program(document);d=p.as_dict();fs=d["functions"];assert 1<=len(fs)<=4
    assert d["exports"]==[fs[0]["name"]] and fs[0]["returns"]==["u64"]
    functions={f["name"]:i for i,f in enumerate(fs)};graph={}
    first=[];count=0
    for f in fs:
        assert len(f["params"])<=9 and all(x["type"]=="u64" for x in f["params"]) and f["effects"]==[] and len(f["returns"])<=2 and all(t=="u64" for t in f["returns"])
        assert 1<=len(f["blocks"])<=5 and f["blocks"][0]["id"]==f["entry"] and f["blocks"][0]["params"]==f["params"]
        first.append(count);count+=len(f["blocks"])
        graph[f["name"]]={op["attrs"]["function"] for b in f["blocks"] for op in b["ops"] if op["op"]=="call"}
    assert 1<=count<=5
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
            params=b["params"];ops=b["ops"];assert len(params)<=9 and len(ops)<=4 and all(x["type"]=="u64" for x in params)
            slots={x["name"]:(i,"u64") for i,x in enumerate(params)};records=[]
            def slot(name,typ):
                i,t=slots[name];assert t==typ;return i
            defined=len(params)
            for i,op in enumerate(ops):
                code=OPS[op["op"]];out=op["out"]
                if code==8:
                    assert set(op["attrs"])=={"function"};name=op["attrs"]["function"];target=functions[name];argc=len(op["args"]);returns=len(out)
                    assert ranks[name]<ranks[f["name"]] and argc==len(fs[target]["params"])<=9 and returns==len(fs[target]["returns"])<=2
                    assert all(x["type"]=="u64" for x in out)
                    a=[slot(v,"u64") for v in op["args"]]+[0]*(9-argc)
                    rec=(code,0,0,returns,target,argc,*a,0)
                else:
                    assert len(out)==1 and out[0]["type"]==("bool" if code>=5 else "u64")
                    if code==1:
                        assert op["args"]==[] and set(op["attrs"])=={"value"} and type(op["attrs"]["value"]) is int
                        v=op["attrs"]["value"];assert 0<=v<1<<64;rec=(code,0,0,v,0,0,*([0]*10))
                    else:
                        assert len(op["args"])==2 and op["attrs"]=={}
                        rec=(code,slot(op["args"][0],"u64"),slot(op["args"][1],"u64"),0,0,0,*([0]*10))
                assert defined+len(out)<=17
                for x in out:
                    assert x["name"] not in slots;slots[x["name"]]=(defined,x["type"]);defined+=1
                records.extend(rec)
            def edge(e):
                idx=ids[e["target"]];args=e["args"];assert len(args)==len(blocks[idx-first[fi]]["params"])<=9
                args=[slot(v,"u64") for v in args];return idx,len(args),args+[0]*(9-len(args))
            term=b["term"];t0=a0=t1=a1=cond=0;v0=v1=[0]*9
            if term["op"]=="ret":
                kind=1;assert len(term["values"])==len(f["returns"]);
                if term["values"]:cond=slot(term["values"][0],"u64")
                if len(term["values"])==2:t0=slot(term["values"][1],"u64")
            elif term["op"]=="jump":
                kind=2;t0,a0,v0=edge(term)
            else:
                assert term["op"]=="branch";kind=3;cond=slot(term["cond"],"bool");t0,a0,v0=edge(term["then"]);t1,a1,v1=edge(term["else"])
            records += [0]*(64-len(records));raw.extend(struct.pack("<90Q",len(params),len(ops),kind,cond,t0,a0,t1,a1,*v0,*v1,*records))
    return p,bytes(raw)
def fixtures():
    from tools.qualify_hia_program import function,block,operation,ret,branch,jump,constant
    def params(prefix,n=9):return [(prefix+str(i),"u64") for i in range(n)]
    def args(prefix,n=9):return [prefix+str(i) for i in range(n)]
    kp=params("k")
    pair=function("pair9",kp,["u64","u64"],[],[block("entry",kp,[
        operation("int.sub.wrap",["k8","k1"],[("kleft0","u64")]),operation("int.add.wrap",["kleft0","k4"],[("kleft","u64")]),
        operation("int.add.wrap",["k0","k7"],[("kright0","u64")]),operation("int.sub.wrap",["kright0","k6"],[("kright","u64")])],ret("kleft","kright"))])
    vp=params("v")
    void=function("void9",vp,[],[],[block("entry",vp,[],ret())])
    ap=params("a");sa=args("s");la=args("l");la[1],la[8]=la[8],la[1]
    branch_fn=function("hia_unified_branch",ap,["u64"],[],[
        block("entry",ap,[operation("call",args("a"),[],function="void9"),operation("compare.lt",["a0","a8"],[("bc","bool")])],branch("bc","small",args("a"),"large",args("a"))),
        block("small",params("s"),[operation("call",sa,[("sl","u64"),("sr","u64")],function="pair9"),operation("int.add.wrap",["sl","sr"],[("sm0","u64")]),operation("int.add.wrap",["sm0","s2"],[("sm1","u64")]),operation("int.sub.wrap",["sm1","s3"],[("sm","u64")])],ret("sm")),
        block("large",params("l"),[operation("call",la,[("ll","u64"),("lr","u64")],function="pair9"),operation("int.sub.wrap",["ll","lr"],[("lg0","u64")]),operation("int.add.wrap",["lg0","l5"],[("lg1","u64")]),operation("int.add.wrap",["lg1","l3"],[("lg","u64")])],ret("lg"))])
    loop_fn=function("hia_unified_loop",ap,["u64"],[],[
        block("entry",ap,[],jump("loop",*args("a"))),
        block("loop",params("q"),[constant("z","u64",0),operation("compare.ne",["q8","z"],[("more","bool")])],branch("more","body",args("q"),"done",["q0"])),
        block("body",params("b"),[operation("call",args("b"),[("pl","u64"),("pr","u64")],function="pair9"),constant("one","u64",1),operation("int.sub.wrap",["b8","one"],[("next","u64")]),operation("int.add.wrap",["pl","pr"],[("sum","u64")])],jump("loop","sum","pr",*args("b")[2:8],"next")),
        block("done",[("finish","u64")],[],ret("finish"))])
    doc1={"schema":"hepta.hia.program.v8","module":"hia_unified_branch_source","functions":[branch_fn,pair,void],"exports":["hia_unified_branch"]}
    doc2={"schema":"hepta.hia.program.v8","module":"hia_unified_loop_source","functions":[loop_fn,pair],"exports":["hia_unified_loop"]}
    mask=(1<<64)-1
    def value(v):return ((v[8]-v[1]+v[4])&mask,(v[0]+v[7]-v[6])&mask)
    samples=[[0]*9,[mask]*9,list(range(9)),list(reversed(range(9)))]
    for i in range(9):
        for x in (1,mask):
            row=[0]*9;row[i]=x;samples.append(row)
    import random
    rng=random.Random(6405);samples.extend([[rng.getrandbits(64) for _ in range(9)] for _ in range(16)])
    a=[];b=[]
    for v in samples:
        w=list(v)
        if v[0]<v[8]:
            l,r=value(w);ans=l+r+v[2]-v[3]
        else:
            w[1],w[8]=w[8],w[1];l,r=value(w);ans=l-r+v[5]+v[3]
        a.append({"arguments":v,"expected":ans&mask})
    for v in samples[:12]:
        for n in (0,1,2,3,17):
            q=list(v);q[8]=n;w=list(q)
            while w[8]:
                l,r=value(w);w[0]=(l+r)&mask;w[1]=r;w[8]-=1
            b.append({"arguments":q,"expected":w[0]})
    return [{"name":"hia_unified_branch","type":"u64","document":doc1,"cases":a},{"name":"hia_unified_loop","type":"u64","document":doc2,"cases":b}]
