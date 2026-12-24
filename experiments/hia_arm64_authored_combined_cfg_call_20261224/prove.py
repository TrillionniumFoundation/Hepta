"""Independent supplied A64 block-state simulation + ranked callee summaries."""
import argparse,hashlib,json,struct
from pathlib import Path
import z3
from fixture import admit,fixtures
sha=lambda b:hashlib.sha256(b).hexdigest()
def bv(x):return z3.BitVecVal(x,64)
def signed(v,n):return v-(1<<n) if v&(1<<(n-1)) else v
def obligation(a,b,guard=True):
    s=z3.Solver();s.set(timeout=5000);s.add(guard,z3.Not(a==b));v=s.check()
    if v!=z3.unsat:raise ValueError("machine semantic obligation "+str(v))
def logic(v):return z3.BoolVal(v) if type(v) is bool else v
def prove(document,text):
    p,_=admit(document);fs=p.as_dict()["functions"];words=struct.unpack("<"+"I"*(len(text)//4),text)
    assert len(text)==sum(32+256*len(f["blocks"]) for f in fs)
    names={f["name"]:i for i,f in enumerate(fs)};succ={f["name"]:{op["attrs"]["function"] for b in f["blocks"] for op in b["ops"] if op["op"]=="call"} for f in fs}
    ranking={};active=set()
    def rank(k):
        assert k not in active
        if k not in ranking:
            active.add(k);ranking[k]=max((1+rank(v) for v in succ[k]),default=0);active.remove(k)
        return ranking[k]
    rank(fs[0]["name"]);assert set(ranking)==set(names)
    u=z3.BitVecSort(64)
    summaries={f["name"]:z3.Function("summary_"+f["name"],*[u]*len(f["params"]),u) for f in fs}
    offsets={};targets={};starts={};expected_calls={};at=0
    for f in fs:
        name=f["name"];offsets[name]=at;n=len(f["params"])
        assert words[at//4]==0xd10143ff and words[at//4+1]==0xf90023fe
        for i in range(4):
            want=(0xf90003e0|(i<<10)|i) if i<n else 0xd503201f;assert words[at//4+2+i]==want
        assert words[at//4+6]==0x14000002 and words[at//4+7]==0xd503201f
        for i,b in enumerate(f["blocks"]):
            pc=at+32+256*i;targets[pc]=(name,b["id"]);starts[(name,b["id"])]=pc
            for j,op in enumerate(b["ops"]):
                if op["op"]=="call":expected_calls[pc+24*j+16]=op["attrs"]["function"]
        at+=32+256*len(f["blocks"])
    actual_calls={};rows=[]
    # Lower rank callees first. Calls are abstracted by arbitrary same
    # pure callee summary; prove actual arguments and exact target agree
    # before substituting summary in each caller block. Every callee's own
    # complete blocks/prologue are proved, so use induction on acyclic
    # rank and source block transitions; loops require no finite unroll.
    for f in sorted(fs,key=lambda f:ranking[f["name"]]):
        name=f["name"];rank0=ranking[name];frows=[]
        for bi,b in enumerate(f["blocks"]):
            params=[z3.BitVec(name+"b"+str(bi)+"p"+str(i),64) for i in range(len(b["params"]))]
            env={q["name"]:v for q,v in zip(b["params"],params)};core_calls=[]
            for op in b["ops"]:
                k=op["op"];a=[env[x] for x in op["args"]]
                if k=="const":v=bv(op["attrs"]["value"])
                elif k=="int.add.wrap":v=a[0]+a[1]
                elif k=="int.sub.wrap":v=a[0]-a[1]
                elif k=="int.mul.wrap":v=a[0]*a[1]
                elif k=="compare.eq":v=z3.If(a[0]==a[1],bv(1),bv(0))
                elif k=="compare.ne":v=z3.If(a[0]!=a[1],bv(1),bv(0))
                elif k=="compare.lt":v=z3.If(z3.ULT(a[0],a[1]),bv(1),bv(0))
                elif k=="call":
                    target=op["attrs"]["function"];assert ranking[target]<rank0
                    core_calls.append((target,a));v=summaries[target](*a)
                else:raise ValueError(k)
                env[op["out"][0]["name"]]=v
            start=starts[(name,b["id"])];lr0=0x100000000
            def machine(pc,slots,regs,trace,cmp=None,frame=80,guard=True,steps=0):
                while steps<64:
                    assert start<=pc<start+256 and pc%4==0;steps+=1
                    w=words[pc//4];reg=w&31
                    if w==0xd503201f:pass
                    elif w&0xffc003e0 in (0xf90003e0,0xf94003e0):
                        slot=(w>>10)&4095;assert slot<=8 and reg in (0,1,2,3,9,10,11,12,30) and frame==80 and (slot==8)==(reg==30)
                        if w&0xffc003e0==0xf90003e0:
                            assert slot!=8
                            slots[slot]=regs[reg]
                        else:regs[reg]=slots[slot]
                    elif w&0xff800000 in (0xd2800000,0xf2800000):
                        assert reg==11;imm=(w>>5)&65535;shift=16*((w>>21)&3)
                        if w&0xff800000==0xd2800000:regs[reg]=bv(imm<<shift)
                        else:regs[reg]=(regs[reg]&bv(((1<<64)-1)^(65535<<shift)))|bv(imm<<shift)
                    elif w in (0x8b0a012b,0xcb0a012b,0x9b0a7d2b):
                        regs[11]=({0x8b0a012b:lambda a,b:a+b,0xcb0a012b:lambda a,b:a-b,0x9b0a7d2b:lambda a,b:a*b}[w])(regs[9],regs[10])
                    elif w==0xeb0a013f:cmp=(regs[9],regs[10])
                    elif w in (0x9a9f17eb,0x9a9f07eb,0x9a9f27eb):
                        assert cmp is not None
                        a,b=cmp;q=(a==b if w==0x9a9f17eb else (a!=b if w==0x9a9f07eb else z3.ULT(a,b)));regs[11]=z3.If(q,bv(1),bv(0))
                    elif w>>26==37:
                        dest=pc+4*signed(w&0x3ffffff,26);target=expected_calls[pc]
                        assert dest==offsets[target] and ranking[target]<rank0 and slots[8]==lr0 and frame==80
                        actual_calls[pc]=dest;argc=len(fs[names[target]]["params"]);a=[regs[i] for i in range(argc)]
                        trace=trace+[(target,a)];regs={0:summaries[target](*a),30:pc+4};cmp=None
                    elif w&0xff000000==0xb4000000:
                        assert reg==9 and frame==80
                        dest=pc+4*signed((w>>5)&0x7ffff,19);cond=regs[reg]==bv(0)
                        return machine(dest,dict(slots),dict(regs),trace,cmp,frame,z3.And(guard,cond),steps)+machine(pc+4,dict(slots),dict(regs),trace,cmp,frame,z3.And(guard,z3.Not(cond)),steps)
                    elif w>>26==5:
                        dest=pc+4*signed(w&0x3ffffff,26);assert dest in targets and targets[dest][0]==name and frame==80 and slots[8]==lr0
                        return [{"kind":"edge","target":targets[dest][1],"slots":slots,"guard":guard,"trace":trace}]
                    elif w==0x910143ff:assert frame==80;frame=0
                    elif w==0xd65f03c0:
                        assert frame==0 and regs[30]==lr0
                        return [{"kind":"ret","value":regs[0],"guard":guard,"trace":trace}]
                    else:raise ValueError("unknown actual A64 instruction "+hex(w))
                    pc+=4
                raise ValueError("machine path bound")
            slots={i:v for i,v in enumerate(params)};slots[8]=lr0
            actual=machine(start,slots,{},[])
            term=b["term"]
            if term["op"]=="ret":expected=[{"kind":"ret","value":env[term["values"][0]],"guard":True}]
            elif term["op"]=="jump":expected=[{"kind":"edge","target":term["target"],"args":[env[x] for x in term["args"]],"guard":True}]
            else:
                q=env[term["cond"]]!=bv(0);expected=[{"kind":"edge","target":e["target"],"args":[env[x] for x in e["args"]],"guard":g} for e,g in ((term["else"],z3.Not(q)),(term["then"],q))]
            assert len(actual)==len(expected);count=0;call_obligations=0
            for a,e in zip(actual,expected):
                assert a["kind"]==e["kind"] and len(a["trace"])==len(core_calls)
                obligation(logic(a["guard"]),logic(e["guard"]));count+=1
                for (t,aa),(q,bb) in zip(a["trace"],core_calls):
                    assert t==q and len(aa)==len(bb)
                    for x,y in zip(aa,bb):obligation(x,y,a["guard"]);count+=1;call_obligations+=1
                if a["kind"]=="ret":obligation(a["value"],e["value"],a["guard"]);count+=1
                else:
                    assert a["target"]==e["target"]
                    for i,v in enumerate(e["args"]):obligation(a["slots"][i],v,a["guard"]);count+=1
            frows.append({"block":b["id"],"arbitrary_u64_parameters":len(params),"actual_paths":len(actual),"actual_call_sites":len(core_calls),"callee_argument_unsat_queries":call_obligations,"total_unsat_queries":count})
        rows.append({"function":name,"acyclic_rank":rank0,"blocks":frows})
    assert actual_calls=={site:offsets[target] for site,target in expected_calls.items()}
    return {"core_sha256":p.sha256,"actual_text_sha256":sha(text),"proof_functions":rows,"exact_actual_call_sites":[{"site":k,"target":v,"function":expected_calls[k],"direction":"forward" if k<v else "backward"} for k,v in sorted(actual_calls.items())],"ranked_callee_summary_congruence":True,"inductive_local_cfg_transition_refinement":True,"callee_argument_and_call_order_refinement":True,"frame80_LR_SP_restore_and_separate_stack_slots":True,"no_x18_or_x19_x29_writes":True,"divergence_scope":"same call and CFG state transition sequence under live stack ABI assumption, no universal termination claim"}
def main():
    a=argparse.ArgumentParser();a.add_argument("actual",type=Path);a.add_argument("output",type=Path);n=a.parse_args();rows=[];sat=bad=0
    for f in fixtures():
        text=(n.actual/f["name"]/"actual.text").read_bytes();r=prove(f["document"],text);rows.append({"name":f["name"],**r})
        b=bytearray(text);at=b.find(struct.pack("<I",0x9b0a7d2b));assert at>=0;struct.pack_into("<I",b,at,0x8b0a012b)
        try:prove(f["document"],bytes(b))
        except ValueError as e:assert "sat" in str(e);sat+=1
        else:raise AssertionError("wrong arithmetic accepted")
        b=bytearray(text);at=r["exact_actual_call_sites"][0]["site"];struct.pack_into("<I",b,at,0x94000000)
        try:prove(f["document"],bytes(b))
        except (AssertionError,ValueError):bad+=1
        else:raise AssertionError("wrong call target accepted")
    summary={"proof_rows":rows,"actual_all_input_queries_unsat":sum(b["total_unsat_queries"] for r in rows for f in r["proof_functions"] for b in f["blocks"]),"actual_callee_argument_queries_unsat":sum(b["callee_argument_unsat_queries"] for r in rows for f in r["proof_functions"] for b in f["blocks"]),"actual_semantic_mutants_sat":sat,"actual_wrong_BL_mutants_rejected":bad,"mutants_executed":False,"whole_language_or_absolute_safety":False}
    n.output.write_text(json.dumps(summary,indent=2,sort_keys=True)+"\n");print(json.dumps(summary,sort_keys=True))
if __name__=="__main__":main()
