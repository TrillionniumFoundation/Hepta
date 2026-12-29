"""Independent supplied-machine-code block simulation, all local input bitvectors."""
import argparse,hashlib,json,struct,sys
from pathlib import Path
import z3
from profile import admit,fixtures,W
sha=lambda b:hashlib.sha256(b).hexdigest()
def signed(v,n):return v-(1<<n) if v&(1<<(n-1)) else v
def bv(x):return z3.BitVecVal(x,64)
def mask(v,t):
    w=W[t]
    if w==64:return v
    low=z3.Extract(w-1,0,v)
    return z3.SignExt(64-w,low) if t.startswith('i') else z3.ZeroExt(64-w,low)
def decode_norm(w,reg,v):
    if w==0xd503201f:return v
    assert w&0xffc00000 in (0xd3400000,0x93400000) and (w&31)==reg and ((w>>5)&31)==reg and ((w>>16)&63)==0
    bits=((w>>10)&63)+1;assert bits in (8,32)
    return z3.SignExt(64-bits,z3.Extract(bits-1,0,v)) if w&0xffc00000==0x93400000 else v&bv((1<<bits)-1)
def obligation(a,b,guard=True):
    s=z3.Solver();s.set(timeout=5000);s.add(guard,z3.Not(a==b));v=s.check()
    if v!=z3.unsat:raise ValueError("machine semantic obligation "+str(v))
def prove(document,text):
    core,_=admit(document);f=core.as_dict()["functions"][0];blocks=f["blocks"];words=struct.unpack("<"+"I"*(len(text)//4),text)
    assert len(text)==48+256*len(blocks)
    assert words[0]==0xd10103ff and words[9]==0x14000003 and words[10:12]==(0xd503201f,0xd503201f)
    prologue=0
    for i in range(4):
        if i<len(f['params']):
            arg=z3.BitVec('raw_arg'+str(i),64);v=decode_norm(words[1+i*2],i,arg);obligation(v,mask(arg,f['params'][i]['type']));prologue+=1
            assert words[2+i*2]==(0xf90003e0|(i<<10)|i)
        else:assert words[1+i*2:3+i*2]==(0xd503201f,0xd503201f)
    targets={48+i*256:b["id"] for i,b in enumerate(blocks)};records=[]
    for bi,b in enumerate(blocks):
        vars=[(z3.SignExt if p["type"].startswith("i") else z3.ZeroExt)(64-W[p["type"]],z3.BitVec("b"+str(bi)+"p"+str(i),W[p["type"]])) for i,p in enumerate(b["params"])]
        env={p["name"]:v for p,v in zip(b["params"],vars)};types={p["name"]:p["type"] for p in b["params"]}
        for op in b["ops"]:
            k=op["op"];args=[env[x] for x in op["args"]]
            if k=="const":v=bv(op["attrs"]["value"])
            elif k=="int.add.wrap":v=args[0]+args[1]
            elif k=="int.sub.wrap":v=args[0]-args[1]
            elif k=="int.mul.wrap":v=args[0]*args[1]
            elif k=="compare.eq":v=z3.If(args[0]==args[1],bv(1),bv(0))
            elif k=="compare.ne":v=z3.If(args[0]!=args[1],bv(1),bv(0))
            elif k=="compare.lt":v=z3.If(args[0]<args[1] if types[op["args"][0]].startswith("i") else z3.ULT(args[0],args[1]),bv(1),bv(0))
            elif k=="int.cast":v=args[0]
            else:raise ValueError(k)
            env[op["out"][0]["name"]]=mask(v,op["out"][0]["type"]);types[op["out"][0]["name"]]=op["out"][0]["type"]
        start=48+bi*256
        def machine(pc,slots,regs,cmp=None,frame=64,guard=True,steps=0):
            while steps<64:
                assert start<=pc<start+256 and pc%4==0;steps+=1
                w=words[pc//4];reg=w&31
                if w==0xd503201f:pass
                elif w&0xffc003e0 in (0xf90003e0,0xf94003e0):
                    slot=(w>>10)&4095
                    assert slot<8 and reg in (0,9,10,11,12) and frame==64
                    if w&0xffc003e0==0xf90003e0:slots[slot]=regs[reg]
                    else:regs[reg]=slots[slot]
                elif w&0xff800000 in (0xd2800000,0xf2800000):
                    assert reg==11
                    imm=(w>>5)&65535;shift=16*((w>>21)&3)
                    if w&0xff800000==0xd2800000:regs[reg]=bv(imm<<shift)
                    else:regs[reg]=(regs[reg]&bv(((1<<64)-1)^(65535<<shift)))|bv(imm<<shift)
                elif w in (0x8b0a012b,0xcb0a012b,0x9b0a7d2b):
                    regs[11]=({0x8b0a012b:lambda a,b:a+b,0xcb0a012b:lambda a,b:a-b,0x9b0a7d2b:lambda a,b:a*b}[w])(regs[9],regs[10])
                elif w&0xffc00000 in (0xd3400000,0x93400000):
                    assert reg==11;regs[reg]=decode_norm(w,reg,regs[reg])
                elif w==0xeb0a013f:cmp=(regs[9],regs[10])
                elif w in (0x9a9f17eb,0x9a9f07eb,0x9a9f27eb,0x9a9fa7eb):
                    assert cmp is not None
                    a,b=cmp
                    q=(a==b if w==0x9a9f17eb else (a!=b if w==0x9a9f07eb else (a<b if w==0x9a9fa7eb else z3.ULT(a,b))))
                    regs[11]=z3.If(q,bv(1),bv(0))
                elif w&0xff000000==0xb4000000:
                    assert reg==9 and frame==64
                    dest=pc+4*signed((w>>5)&0x7ffff,19);cond=regs[reg]==bv(0)
                    return machine(dest,dict(slots),dict(regs),cmp,frame,z3.And(guard,cond),steps)+machine(pc+4,dict(slots),dict(regs),cmp,frame,z3.And(guard,z3.Not(cond)),steps)
                elif w>>26==5:
                    dest=pc+4*signed(w&0x3ffffff,26);assert dest in targets and frame==64
                    return [{"kind":"edge","target":targets[dest],"slots":slots,"guard":guard}]
                elif w==0x910103ff:
                    assert frame==64;frame=0
                elif w==0xd65f03c0:
                    assert frame==0
                    return [{"kind":"ret","value":regs[0],"guard":guard}]
                else:raise ValueError("unknown actual A64 instruction "+hex(w))
                pc+=4
            raise ValueError("block machine path exceeded bound")
        actual=machine(start,{i:v for i,v in enumerate(vars)},{})
        term=b["term"];expected=[]
        if term["op"]=="ret":expected=[{"kind":"ret","value":env[term["values"][0]],"guard":True}]
        elif term["op"]=="jump":expected=[{"kind":"edge","target":term["target"],"args":[env[x] for x in term["args"]],"guard":True}]
        else:
            cond=env[term["cond"]]!=bv(0)
            expected=[{"kind":"edge","target":e["target"],"args":[env[x] for x in e["args"]],"guard":g} for e,g in ((term["else"],z3.Not(cond)),(term["then"],cond))]
        assert len(actual)==len(expected)
        count=0
        for a,e in zip(actual,expected):
            assert a["kind"]==e["kind"]
            obligation(z3.BoolVal(a["guard"]) if type(a["guard"]) is bool else a["guard"],z3.BoolVal(e["guard"]) if type(e["guard"]) is bool else e["guard"]);count+=1
            if a["kind"]=="ret":obligation(a["value"],e["value"],a["guard"]);count+=1
            else:
                assert a["target"]==e["target"]
                for i,v in enumerate(e["args"]):obligation(a["slots"][i],v,a["guard"]);count+=1
        records.append({"block":b["id"],"arbitrary_typed_block_parameters":[p["type"] for p in b["params"]],"actual_paths":len(actual),"unsat_counterexample_queries":count})
    return {"core_sha256":core.sha256,"actual_text_sha256":sha(text),"all_blocks":records,"all_path_refinement_unsat":True,"all_raw_argument_high_bits_prologue_unsat":prologue,"typed_result_full_x0_normalized":True,"fixed_64_byte_stack_prologue_each_return_restores":True,"actual_reachable_decoder_only_caller_clobbered_x0_x9_x10_x11_x12_sp":True,"no_new_calls_no_lr_write":True,"conditional_edge_parallel_slots":True,"formal_scope":"block inductive state simulation, same finite termination/divergence as admitted source under ABI preconditions"}
def main():
    p=argparse.ArgumentParser();p.add_argument('actual',type=Path);p.add_argument('output',type=Path);a=p.parse_args();reports=[];compare_mutants=0;normalization_mutants=0;entry_mutants=0
    def reject(doc,b):
        try:prove(doc,bytes(b))
        except ValueError as e:assert 'sat' in str(e)
        else:raise AssertionError('incorrect signed machine semantics accepted')
    for f in fixtures():
        text=(a.actual/f['name']/'actual.text').read_bytes();r=prove(f['document'],text);reports.append({'name':f['name'],**r})
        # Replace actual signed narrow prologue SBFM with UBFM: negative sign is lost.
        b=bytearray(text);at=next(i for i in range(4,36,8) if struct.unpack_from('<I',b,i)[0]&0xffc00000==0x93400000);w=struct.unpack_from('<I',b,at)[0];struct.pack_into('<I',b,at,w|0x40000000);reject(f['document'],b);entry_mutants+=1
        if f['name']=='hia_signed_branch':
            b=bytearray(text);at=b.find(struct.pack('<I',0x9a9fa7eb));assert at>=0;struct.pack_into('<I',b,at,0x9a9f27eb);reject(f['document'],b);compare_mutants+=1
            b=bytearray(text);sites=[i for i in range(48,len(b),4) if struct.unpack_from('<I',b,i)[0] in (0x93401d6b,0x93407d6b)];at=next(i for i in sites if i>=4 and struct.unpack_from('<I',b,i-4)[0] in (0x8b0a012b,0xcb0a012b));w=struct.unpack_from('<I',b,at)[0];struct.pack_into('<I',b,at,w|0x40000000);reject(f['document'],b);normalization_mutants+=1
    data={'actual_proven_objects':reports,'actual_all_input_UNSAT':sum(r['all_raw_argument_high_bits_prologue_unsat']+sum(b['unsat_counterexample_queries'] for b in r['all_blocks']) for r in reports),'actual_prologue_UNSAT':sum(r['all_raw_argument_high_bits_prologue_unsat'] for r in reports),'actual_signed_compare_mutants_sat':compare_mutants,'actual_sign_normalization_mutants_sat':normalization_mutants,'actual_entry_sign_bit_mutants_sat':entry_mutants,'mutants_executed':False,'whole_abi_or_absolute_safety':False}
    a.output.write_text(json.dumps(data,indent=2,sort_keys=True)+'\n');print(json.dumps(data,sort_keys=True))
if __name__=='__main__':main()
