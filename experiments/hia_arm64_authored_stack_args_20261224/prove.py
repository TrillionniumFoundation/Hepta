"""Independent supplied-machine code full acyclic stack-argument refinement."""
import argparse,hashlib,json,struct
from pathlib import Path
import z3
from profile import admit,fixtures
sha=lambda b:hashlib.sha256(b).hexdigest()
def signed(v,n):return v-(1<<n) if v&(1<<(n-1)) else v
def bv(x):return z3.BitVecVal(x,64)
def prove(document,text):
    p,_=admit(document);fs=p.as_dict()["functions"];nf=len(fs);words=struct.unpack("<"+"I"*(len(text)//4),text);assert len(text)==544*nf
    names={f["name"]:i for i,f in enumerate(fs)};offsets={544*i:i for i in range(nf)}
    expected_calls={544*fi+64+56*i+40:names[op["attrs"]["function"]]*544 for fi,f in enumerate(fs) for i,op in enumerate(f["blocks"][0]["ops"]) if op["op"]=="call"}
    actual_calls={}
    def core(fi,args):
        f=fs[fi];v={q["name"]:x for q,x in zip(f["params"],args)}
        for op in f["blocks"][0]["ops"]:
            k=op["op"];a=[v[x] for x in op["args"]]
            if k=="const":r=bv(op["attrs"]["value"])
            elif k=="int.add.wrap":r=a[0]+a[1]
            elif k=="int.sub.wrap":r=a[0]-a[1]
            elif k=="int.mul.wrap":r=a[0]*a[1]
            elif k=="call":r=core(names[op["attrs"]["function"]],a)
            else:raise ValueError(k)
            v[op["out"][0]["name"]]=r
        return v[f["blocks"][0]["term"]["values"][0]]
    def machine(fi,args,lr,active):
        assert fi not in active and len(active)<4
        active=active+(fi,);start=544*fi;end=start+544;pc=start;frame=0;slots={};regs={i:x for i,x in enumerate(args[:8])};regs[30]=lr;steps=0;peak=len(active)*160;incoming=args[8] if len(args)==9 else None;incoming_reads=0;outgoing_writes=0
        while steps<140:
            assert start<=pc<end and pc%4==0;steps+=1
            w=words[pc//4];reg=w&31
            if w==0xd503201f:pass
            elif w==0xd10283ff:assert pc==start and frame==0;frame=160
            elif w==0x910283ff:assert frame==160;frame=0
            elif w&0xffc003e0 in (0xf90003e0,0xf94003e0):
                slot=(w>>10)&4095;load=w&0xffc003e0==0xf94003e0
                assert reg in (*range(12),30) and frame==160
                if slot==20:
                    assert load and reg==9 and pc==start+40 and incoming is not None
                    regs[reg]=incoming;incoming_reads+=1
                elif slot==0:
                    assert not load and reg==9 and pc+4 in expected_calls
                    slots[slot]=regs[reg];outgoing_writes+=1
                else:
                    assert 2<=slot<=19 and (slot==19)==(reg==30)
                    if load:regs[reg]=slots[slot]
                    else:slots[slot]=regs[reg]
            elif w&0xff800000 in (0xd2800000,0xf2800000):
                assert reg==11;imm=(w>>5)&65535;shift=16*((w>>21)&3)
                if w&0xff800000==0xd2800000:regs[reg]=bv(imm<<shift)
                else:regs[reg]=(regs[reg]&bv(((1<<64)-1)^(65535<<shift)))|bv(imm<<shift)
            elif w in (0x8b0a012b,0xcb0a012b,0x9b0a7d2b):
                regs[11]=({0x8b0a012b:lambda a,b:a+b,0xcb0a012b:lambda a,b:a-b,0x9b0a7d2b:lambda a,b:a*b}[w])(regs[9],regs[10])
            elif w>>26==5:
                dest=pc+4*signed(w&0x3ffffff,26);assert dest==start+64 and pc==start+56
                pc=dest;continue
            elif w>>26==37:
                dest=pc+4*signed(w&0x3ffffff,26);assert pc in expected_calls and dest==expected_calls[pc] and dest in offsets and frame==160 and slots[19]==lr
                callee=offsets[dest];argc=len(fs[callee]["params"]);a=[regs[i] for i in range(min(argc,8))]
                if argc==9:
                    assert outgoing_writes>0 and words[pc//4-1]==0xf90003e9
                    a.append(slots[0])
                actual_calls[pc]={"target":dest,"arg_count":argc,"outgoing_ninth_stack_word":argc==9}
                value,used=machine(callee,a,pc+4,active);peak=max(peak,used);regs={0:value,30:pc+4}
            elif w==0xd65f03c0:
                assert frame==0 and regs[30]==lr and incoming_reads==int(incoming is not None) and 1 not in slots
                return regs[0],peak
            else:raise ValueError("unknown actual A64 "+hex(w))
            pc+=4
        raise ValueError("machine path bound")
    rows=[]
    for i,f in enumerate(fs):
        args=[z3.BitVec("f"+str(i)+"a"+str(j),64) for j in range(len(f["params"]))]
        actual,peak=machine(i,args,0x100000000,());expected=core(i,args)
        solver=z3.Solver();solver.set(timeout=5000);solver.add(actual!=expected);answer=solver.check()
        if answer!=z3.unsat:raise ValueError("stack ABI machine refinement "+str(answer))
        rows.append({"function":f["name"],"arbitrary_u64_args":len(args),"ninth_stack_word_readonly":len(args)==9,"unsat_result_counterexample":True,"actual_frame_peak_bytes":peak,"saved_lr_sp_and_reserved_stack_padding_preserved":True})
    assert {k:v["target"] for k,v in actual_calls.items()}==expected_calls
    return {"core_sha256":p.sha256,"actual_text_sha256":sha(text),"function_results":rows,"actual_exact_call_sites":[{"site":k,**v} for k,v in sorted(actual_calls.items())],"independent_live_160B_frames_and_caller_outgoing_area":True,"actual_incoming_ninth_argument_from_entry_SP":True,"actual_internal_ninth_argument_from_caller_SP":bool(actual_calls),"no_x18_or_x19_x29_write":True}
def main():
    p=argparse.ArgumentParser();p.add_argument("actual",type=Path);p.add_argument("output",type=Path);n=p.parse_args();rows=[];mutants=0;stack_mutants=0
    for f in fixtures():
        text=(n.actual/f["name"]/"actual.text").read_bytes();r=prove(f["document"],text);rows.append({"name":f["name"],**r})
        b=bytearray(text);at=b.find(struct.pack("<I",0xcb0a012b));assert at>=0;struct.pack_into("<I",b,at,0x8b0a012b)
        try:prove(f["document"],bytes(b))
        except ValueError as e:assert "sat" in str(e);mutants+=1
        else:raise AssertionError("wrong subtract accepted")
        if r["actual_exact_call_sites"]:
            b=bytearray(text);at=r["actual_exact_call_sites"][0]["site"]-8;w=struct.unpack_from("<I",b,at)[0];assert w==0xf9400fe9
            struct.pack_into("<I",b,at,0xf9402be9)
            try:prove(f["document"],bytes(b))
            except ValueError as e:assert "sat" in str(e);stack_mutants+=1
            else:raise AssertionError("wrong stack argument accepted")
    result={"proof_rows":rows,"actual_all_input_queries_unsat":sum(len(r["function_results"]) for r in rows),"actual_semantic_mutants_sat":mutants,"actual_wrong_ninth_stack_arg_mutant_sat":stack_mutants,"mutants_executed":False,"whole_abi_or_absolute_safety":False}
    n.output.write_text(json.dumps(result,indent=2,sort_keys=True)+"\n");print(json.dumps(result,sort_keys=True))
if __name__=="__main__":main()
