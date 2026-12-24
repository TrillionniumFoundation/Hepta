"""Supplied-machine unified CFG/void/tuple/ninth-stack-argument refinement."""
import argparse,hashlib,json,struct
from pathlib import Path
import z3
from profile import admit,fixtures
sha=lambda b:hashlib.sha256(b).hexdigest()
def bv(x):return z3.BitVecVal(x,64)
def signed(v,n):return v-(1<<n) if v&(1<<(n-1)) else v
def logic(v):return z3.BoolVal(v) if type(v) is bool else v
def obligation(a,b,gate=True):
    s=z3.Solver();s.set(timeout=5000);s.add(gate,z3.Not(a==b));v=s.check()
    if v!=z3.unsat:raise ValueError("machine semantic obligation "+str(v))
def prove(document,text):
    p,_=admit(document);fs=p.as_dict()["functions"];words=struct.unpack("<"+"I"*(len(text)//4),text)
    assert len(text)==sum(64+416*len(f["blocks"]) for f in fs)
    names={f["name"]:i for i,f in enumerate(fs)}
    graph={f["name"]:{op["attrs"]["function"] for b in f["blocks"] for op in b["ops"] if op["op"]=="call"} for f in fs}
    ranks={};active=set()
    def rank(k):
        assert k not in active
        if k not in ranks:
            active.add(k);ranks[k]=max((1+rank(v) for v in graph[k]),default=0);active.remove(k)
        return ranks[k]
    rank(fs[0]["name"]);assert set(ranks)==set(names)
    u=z3.BitVecSort(64)
    summaries={f["name"]:[z3.Function("summary_"+f["name"]+"_"+str(i),*[u]*len(f["params"]),u) for i in range(len(f["returns"]))] for f in fs}
    offsets={};targets={};starts={};expected_calls={};at=0
    for f in fs:
        name=f["name"];offsets[name]=at;n=len(f["params"])
        assert words[at//4]==0xd10283ff and words[at//4+1]==0xf9004ffe
        for i in range(8):
            expect=(0xf90003e0|((i+2)<<10)|i) if i<n else 0xd503201f
            assert words[at//4+2+i]==expect
        assert words[at//4+10:at//4+12]==((0xf94053e9,0xf9002be9) if n==9 else (0xd503201f,)*2)
        assert words[at//4+12:at//4+14]==(0xd503201f,)*2 and words[at//4+14]==0x14000002 and words[at//4+15]==0xd503201f
        for i,b in enumerate(f["blocks"]):
            pc=at+64+416*i;targets[pc]=(name,b["id"]);starts[name,b["id"]]=pc
            for j,op in enumerate(b["ops"]):
                if op["op"]=="call":expected_calls[pc+56*j+40]=op["attrs"]["function"]
        at+=64+416*len(f["blocks"])
    actual_calls={};proof=[]
    for f in sorted(fs,key=lambda f:ranks[f["name"]]):
        name=f["name"];rank0=ranks[name];frows=[]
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
                    target=op["attrs"]["function"];assert ranks[target]<rank0
                    core_calls.append((target,a))
                    vals=[s(*a) for s in summaries[target]];assert len(vals)==len(op["out"])
                    env.update((x["name"],v) for x,v in zip(op["out"],vals));continue
                else:raise ValueError(k)
                env[op["out"][0]["name"]]=v
            start=starts[name,b["id"]];lr0=0x100000000
            def machine(pc,slots,regs,trace,cmp=None,frame=160,guard=True,steps=0):
                while steps<104:
                    assert start<=pc<start+416 and pc%4==0;steps+=1
                    w=words[pc//4];reg=w&31
                    if w==0xd503201f:pass
                    elif w&0xffc003e0 in (0xf90003e0,0xf94003e0):
                        slot=(w>>10)&4095;load=w&0xffc003e0==0xf94003e0
                        assert reg in (*range(18),30) and frame==160
                        if slot==0:
                            assert not load and reg==9 and pc+4 in expected_calls
                            slots[slot]=regs[reg]
                        else:
                            assert 2<=slot<=19 and (slot==19)==(reg==30)
                            if load:regs[reg]=slots[slot]
                            else:
                                assert slot!=19
                                slots[slot]=regs[reg]
                    elif w&0xff800000 in (0xd2800000,0xf2800000):
                        assert reg==11;imm=(w>>5)&65535;shift=16*((w>>21)&3)
                        if w&0xff800000==0xd2800000:regs[reg]=bv(imm<<shift)
                        else:regs[reg]=(regs[reg]&bv(((1<<64)-1)^(65535<<shift)))|bv(imm<<shift)
                    elif w in (0x8b0a012b,0xcb0a012b,0x9b0a7d2b):
                        regs[11]=({0x8b0a012b:lambda a,b:a+b,0xcb0a012b:lambda a,b:a-b,0x9b0a7d2b:lambda a,b:a*b}[w])(regs[9],regs[10])
                    elif w==0xeb0a013f:cmp=(regs[9],regs[10])
                    elif w in (0x9a9f17eb,0x9a9f07eb,0x9a9f27eb):
                        assert cmp is not None
                        a,b=cmp;q=(a==b if w==0x9a9f17eb else (a!=b if w==0x9a9f07eb else z3.ULT(a,b)))
                        regs[11]=z3.If(q,bv(1),bv(0))
                    elif w>>26==37:
                        dest=pc+4*signed(w&0x3ffffff,26);target=expected_calls[pc]
                        assert dest==offsets[target] and ranks[target]<rank0 and slots[19]==lr0 and frame==160
                        argc=len(fs[names[target]]["params"]);a=[regs[i] for i in range(min(argc,8))]
                        if argc==9:
                            assert words[pc//4-1]==0xf90003e9;a.append(slots[0])
                        vals=[s(*a) for s in summaries[target]]
                        actual_calls[pc]={"target":dest,"argc":argc,"returns":len(vals)}
                        trace=trace+[(target,a)];regs={i:v for i,v in enumerate(vals)};regs[30]=pc+4;cmp=None
                    elif w&0xff000000==0xb4000000:
                        assert reg==9 and frame==160
                        dest=pc+4*signed((w>>5)&0x7ffff,19);cond=regs[reg]==bv(0)
                        return machine(dest,dict(slots),dict(regs),trace,cmp,frame,z3.And(guard,cond),steps)+machine(pc+4,dict(slots),dict(regs),trace,cmp,frame,z3.And(guard,z3.Not(cond)),steps)
                    elif w>>26==5:
                        dest=pc+4*signed(w&0x3ffffff,26);assert dest in targets and targets[dest][0]==name and frame==160 and slots[19]==lr0 and 1 not in slots
                        return [{"kind":"edge","target":targets[dest][1],"slots":slots,"guard":guard,"trace":trace}]
                    elif w==0x910283ff:assert frame==160;frame=0
                    elif w==0xd65f03c0:
                        assert frame==0 and regs[30]==lr0 and 1 not in slots
                        return [{"kind":"ret","values":[regs[i] for i in range(len(f["returns"]))],"guard":guard,"trace":trace}]
                    else:raise ValueError("unknown actual A64 "+hex(w))
                    pc+=4
                raise ValueError("machine path bound")
            slots={i+2:v for i,v in enumerate(params)};slots[19]=lr0
            actual=machine(start,slots,{},[])
            term=b["term"]
            if term["op"]=="ret":expected=[{"kind":"ret","values":[env[x] for x in term["values"]],"guard":True}]
            elif term["op"]=="jump":expected=[{"kind":"edge","target":term["target"],"args":[env[x] for x in term["args"]],"guard":True}]
            else:
                q=env[term["cond"]]!=bv(0);expected=[{"kind":"edge","target":e["target"],"args":[env[x] for x in e["args"]],"guard":g} for e,g in ((term["else"],z3.Not(q)),(term["then"],q))]
            assert len(actual)==len(expected);count=0;calls=0;ninth=0;rets=0
            for a,e in zip(actual,expected):
                assert a["kind"]==e["kind"] and len(a["trace"])==len(core_calls)
                obligation(logic(a["guard"]),logic(e["guard"]));count+=1
                for (t,aa),(q,bb) in zip(a["trace"],core_calls):
                    assert t==q and len(aa)==len(bb)
                    for i,(x,y) in enumerate(zip(aa,bb)):
                        obligation(x,y,a["guard"]);count+=1;calls+=1;ninth+=int(i==8)
                if a["kind"]=="ret":
                    assert len(a["values"])==len(e["values"])
                    for x,y in zip(a["values"],e["values"]):obligation(x,y,a["guard"]);count+=1;rets+=1
                else:
                    assert a["target"]==e["target"]
                    for i,v in enumerate(e["args"]):obligation(a["slots"][i+2],v,a["guard"]);count+=1
            frows.append({"block":b["id"],"arbitrary_u64_params":len(params),"actual_paths":len(actual),"actual_call_sites":len(core_calls),"argument_unsat":calls,"ninth_argument_unsat":ninth,"ordered_return_unsat":rets,"total_unsat":count})
        proof.append({"function":name,"acyclic_rank":rank0,"public_or_internal_arity":len(f["params"]),"returns":len(f["returns"]),"blocks":frows})
    assert {k:v["target"] for k,v in actual_calls.items()}=={k:offsets[t] for k,t in expected_calls.items()}
    return {"core_sha256":p.sha256,"actual_text_sha256":sha(text),"proof_functions":proof,"exact_actual_call_sites":[{"site":k,"function":expected_calls[k],**v} for k,v in sorted(actual_calls.items())],"ranked_call_argument_and_ordered_result_summary_refinement":True,"inductive_CFG_local_transition_refinement":True,"actual_incoming_stack_ninth_prologue":True,"actual_outgoing_stack_ninth_and_disjoint_160B_frame":True,"saved_LR_SP_and_reserved_padding_preserved":True,"no_x18_or_x19_x29_write":True,"termination_scope":"same source block/call transition relation under live stack; no universal termination"}
def main():
    a=argparse.ArgumentParser();a.add_argument("actual",type=Path);a.add_argument("output",type=Path);n=a.parse_args();rows=[];alu=arg=ret=target=0
    for f in fixtures():
        text=(n.actual/f["name"]/"actual.text").read_bytes();r=prove(f["document"],text);rows.append({"name":f["name"],**r})
        b=bytearray(text);at=b.find(struct.pack("<I",0xcb0a012b));assert at>=0;struct.pack_into("<I",b,at,0x8b0a012b)
        try:prove(f["document"],bytes(b))
        except ValueError as e:assert "sat" in str(e);alu+=1
        else:raise AssertionError("wrong arithmetic accepted")
        call=r["exact_actual_call_sites"][0];b=bytearray(text);at=call["site"]-8;w=struct.unpack_from("<I",b,at)[0];assert w&0xffc003ff==0xf94003e9;slot=(w>>10)&4095;new=3 if slot!=3 else 2;struct.pack_into("<I",b,at,0xf94003e9|(new<<10))
        try:prove(f["document"],bytes(b))
        except ValueError as e:assert "sat" in str(e);arg+=1
        else:raise AssertionError("wrong ninth argument accepted")
        call=next(c for c in r["exact_actual_call_sites"] if c["returns"]==2)
        b=bytearray(text);at=call["site"]+8;w=struct.unpack_from("<I",b,at)[0];assert w&31==1;struct.pack_into("<I",b,at,w&~31)
        try:prove(f["document"],bytes(b))
        except ValueError as e:assert "sat" in str(e);ret+=1
        else:raise AssertionError("wrong tuple result register accepted")
        b=bytearray(text);struct.pack_into("<I",b,call["site"],0x94000000)
        try:prove(f["document"],bytes(b))
        except (AssertionError,ValueError):target+=1
        else:raise AssertionError("wrong BL target accepted")
    blocks=[b for r in rows for f in r["proof_functions"] for b in f["blocks"]]
    summary={"proof_rows":rows,"actual_all_input_queries_unsat":sum(b["total_unsat"] for b in blocks),"actual_callee_argument_queries_unsat":sum(b["argument_unsat"] for b in blocks),"actual_ninth_arg_queries_unsat":sum(b["ninth_argument_unsat"] for b in blocks),"actual_ordered_return_queries_unsat":sum(b["ordered_return_unsat"] for b in blocks),"actual_arithmetic_mutants_sat":alu,"actual_ninth_arg_mutants_sat":arg,"actual_tuple_result_mutants_sat":ret,"actual_wrong_BL_target_mutants_rejected":target,"mutants_executed":False,"whole_abi_or_absolute_safety":False}
    n.output.write_text(json.dumps(summary,indent=2,sort_keys=True)+"\n");print(json.dumps(summary,sort_keys=True))
if __name__=="__main__":main()
