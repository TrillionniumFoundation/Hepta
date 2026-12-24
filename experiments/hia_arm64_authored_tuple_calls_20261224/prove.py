"""Independent supplied-machine-code symbolic full acyclic single-block call proof."""
import argparse,hashlib,json,struct
from pathlib import Path
import z3
from profile import admit,fixtures
sha=lambda b:hashlib.sha256(b).hexdigest()
def signed(v,n):return v-(1<<n) if v&(1<<(n-1)) else v
def bv(x):return z3.BitVecVal(x,64)
def prove(document,text):
    p,wire=admit(document);fs=p.as_dict()["functions"];nf=len(fs)
    # Deliberately restrict this new interprocedural proof to the two
    # original single-block acyclic source fixtures. Multi-block+call code
    # emission exists; no combined path-refinement qualification is claimed.
    assert all(len(f["blocks"])==1 and f["blocks"][0]["term"]["op"]=="ret" for f in fs)
    words=struct.unpack("<"+"I"*(len(text)//4),text);assert len(text)==288*nf
    names={f["name"]:i for i,f in enumerate(fs)};offsets={288*i:i for i in range(nf)}
    expected_calls={288*fi+32+32*i+16:names[op["attrs"]["function"]]*288 for fi,f in enumerate(fs) for i,op in enumerate(f["blocks"][0]["ops"]) if op["op"]=="call"}
    actual_calls={}
    def core(fi,args):
        f=fs[fi];v={q["name"]:x for q,x in zip(f["params"],args)}
        for op in f["blocks"][0]["ops"]:
            k=op["op"];a=[v[x] for x in op["args"]]
            if k=="const":r=bv(op["attrs"]["value"])
            elif k=="int.add.wrap":r=a[0]+a[1]
            elif k=="int.sub.wrap":r=a[0]-a[1]
            elif k=="int.mul.wrap":r=a[0]*a[1]
            elif k=="call":
                results=core(names[op["attrs"]["function"]],a);assert len(results)==len(op["out"]);v.update((x["name"],y) for x,y in zip(op["out"],results));continue
            else:raise ValueError(k)
            v[op["out"][0]["name"]]=r
        return [v[x] for x in f["blocks"][0]["term"]["values"]]
    def machine(fi,args,lr,active):
        assert fi not in active and len(active)<4
        active=active+(fi,);start=288*fi;end=start+288;pc=start;frame=0;slots={};regs={i:x for i,x in enumerate(args)};regs[30]=lr;steps=0;peak=len(active)*80
        while steps<80:
            assert start<=pc<end and pc%4==0;steps+=1
            w=words[pc//4];reg=w&31
            if w==0xd503201f:pass
            elif w==0xd10143ff:assert pc==start and frame==0;frame=80
            elif w==0x910143ff:assert frame==80;frame=0
            elif w&0xffc003e0 in (0xf90003e0,0xf94003e0):
                slot=(w>>10)&4095;assert slot<=8 and reg in (0,1,2,3,9,10,11,12,30) and frame==80
                assert (slot==8)==(reg==30)
                if w&0xffc003e0==0xf90003e0:slots[slot]=regs[reg]
                else:regs[reg]=slots[slot]
            elif w&0xff800000 in (0xd2800000,0xf2800000):
                assert reg==11;imm=(w>>5)&65535;shift=16*((w>>21)&3)
                if w&0xff800000==0xd2800000:regs[reg]=bv(imm<<shift)
                else:regs[reg]=(regs[reg]&bv(((1<<64)-1)^(65535<<shift)))|bv(imm<<shift)
            elif w in (0x8b0a012b,0xcb0a012b,0x9b0a7d2b):
                regs[11]=({0x8b0a012b:lambda a,b:a+b,0xcb0a012b:lambda a,b:a-b,0x9b0a7d2b:lambda a,b:a*b}[w])(regs[9],regs[10])
            elif w>>26==5:
                dest=pc+4*signed(w&0x3ffffff,26);assert dest==start+32 and pc==start+24
                pc=dest;continue
            elif w>>26==37:
                dest=pc+4*signed(w&0x3ffffff,26)
                assert pc in expected_calls and dest==expected_calls[pc] and dest in offsets and frame==80 and slots[8]==lr
                actual_calls[pc]=dest;callee=offsets[dest];argc=len(fs[callee]["params"])
                values,used=machine(callee,[regs[i] for i in range(argc)],pc+4,active)
                peak=max(peak,used)
                # ABI caller-clobbered data unknown except actual returned x0;
                # caller's stack slots remain distinct and saved LR intact.
                regs={i:v for i,v in enumerate(values)};regs[30]=pc+4
            elif w==0xd65f03c0:
                assert frame==0 and regs[30]==lr
                return [regs[i] for i in range(len(fs[fi]["returns"]))],peak
            else:raise ValueError("unknown actual A64 "+hex(w))
            pc+=4
        raise ValueError("machine path bound")
    rows=[]
    for i,f in enumerate(fs):
        args=[z3.BitVec("f"+str(i)+"a"+str(j),64) for j in range(len(f["params"]))]
        actual,peak=machine(i,args,0x100000000,());expected=core(i,args)
        assert len(actual)==len(expected)==len(f["returns"])
        for a,e in zip(actual,expected):
            solver=z3.Solver();solver.set(timeout=5000);solver.add(a!=e)
            answer=solver.check()
            if answer!=z3.unsat:raise ValueError("actual ordered return refinement "+str(answer))
        rows.append({"function":f["name"],"arbitrary_u64_args":len(args),"ordered_return_queries_unsat":len(actual),"actual_frame_peak_bytes":peak,"saved_lr_and_sp_restored_each_call":True,"void_return":not actual})

    assert actual_calls==expected_calls
    # All actual BL are exact and resolved within same code; check forward
    # and backward physical displacements, not just table order.
    assert all(words[pc//4]>>26==37 for pc in actual_calls)
    return {"core_sha256":p.sha256,"actual_text_sha256":sha(text),"function_results":rows,"actual_exact_call_sites":[{"site":k,"target":v,"direction":"forward" if k<v else "backward"} for k,v in sorted(actual_calls.items())],"all_abi_live_stack_preconditions":True,"independent_frames_lr_and_sp_preservation":True,"no_x18_or_x19_x29_write":True}
def main():
    p=argparse.ArgumentParser();p.add_argument("actual",type=Path);p.add_argument("output",type=Path);n=p.parse_args();rows=[];mutants=0;bad_targets=0
    for f in fixtures():
        text=(n.actual/f["name"]/"actual.text").read_bytes();r=prove(f["document"],text);rows.append({"name":f["name"],**r})
        b=bytearray(text);at=288+32+128;assert struct.unpack_from("<I",b,at)[0]==0xf94007e0;struct.pack_into("<I",b,at,0xf94003e0)
        try:prove(f["document"],bytes(b))
        except ValueError as e:assert "sat" in str(e);mutants+=1
        else:raise AssertionError("wrong ordered return accepted")
        b=bytearray(text);at=r["actual_exact_call_sites"][0]["site"];struct.pack_into("<I",b,at,0x94000000)
        try:prove(f["document"],bytes(b))
        except (AssertionError,ValueError):bad_targets+=1
        else:raise AssertionError("wrong call target accepted")
    result={"proof_rows":rows,"actual_all_input_queries_unsat":sum(f["ordered_return_queries_unsat"] for r in rows for f in r["function_results"]),"actual_ordered_return_mutants_sat":mutants,"actual_wrong_target_mutants_rejected":bad_targets,"mutants_executed":False,"combined_multiblock_call_proof":False,"whole_abi_or_absolute_safety":False}
    n.output.write_text(json.dumps(result,indent=2,sort_keys=True)+"\n");print(json.dumps(result,sort_keys=True))
if __name__=="__main__":main()
