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
    targets={48+i*256:b["id"] for i,b in enumerate(blocks)};records=[];guard_type=f['returns'][0];safe_op=blocks[1]['ops'][0]['op'];is_shift=safe_op in ('int.shl.checked','int.shr.checked')
    def guard_predicate(v):return z3.ULT(v,bv(W[guard_type])) if is_shift else v!=bv(0)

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
            elif k=='int.cast':v=args[0]
            elif k=='bit.and' or k=='bool.and':v=args[0]&args[1]
            elif k=='bit.or' or k=='bool.or':v=args[0]|args[1]
            elif k=='bit.xor':v=args[0]^args[1]
            elif k=='bit.not':v=~args[0]
            elif k=='bool.not':v=z3.If(args[0]==bv(0),bv(1),bv(0))
            elif k=='int.shl.checked':v=args[0]<<args[1]
            elif k=='int.shr.checked':v=args[0]>>args[1] if types[op['args'][0]].startswith('i') else z3.LShR(args[0],args[1])
            elif k=='select':v=z3.If(args[0]!=bv(0),args[1],args[2])
            elif k=='int.div.checked':v=z3.UDiv(args[0],args[1])
            elif k=='int.rem.checked':v=z3.URem(args[0],args[1])
            else:raise ValueError(k)
            env[op["out"][0]["name"]]=mask(v,op["out"][0]["type"]);types[op["out"][0]["name"]]=op["out"][0]["type"]
        start=48+bi*256;shift_checks=[];entry_precondition=guard_predicate(vars[1]) if bi==1 else True;edge_discharges=0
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
                elif w in (0x8a0a012b,0xaa0a012b,0xca0a012b):
                    regs[11]=({0x8a0a012b:lambda a,b:a&b,0xaa0a012b:lambda a,b:a|b,0xca0a012b:lambda a,b:a^b}[w])(regs[9],regs[10])
                elif w in (0xaa2903eb,0xaa0903eb):regs[11]=~regs[9] if w==0xaa2903eb else regs[9]
                elif w in (0x9aca212b,0x9aca252b,0x9aca292b):
                    idx=(pc-start)//24;assert pc==start+24*idx+8 and idx<len(b['ops']);op=b['ops'][idx];assert op['op'] in ('int.shl.checked','int.shr.checked');typ=op['out'][0]['type'];obligation(z3.ULT(regs[10],bv(W[typ])),z3.BoolVal(True),guard);shift_checks.append({'operation':idx,'width':W[typ]});count=regs[10]&bv(63)
                    regs[11]=regs[9]<<count if w==0x9aca212b else (z3.LShR(regs[9],count) if w==0x9aca252b else regs[9]>>count)
                elif w in (0x9aca092b,0x9aca092c):
                    assert bi==1 and safe_op in ('int.div.checked','int.rem.checked')
                    obligation(regs[10]!=bv(0),z3.BoolVal(True),guard);shift_checks.append({'operation':0,'kind':'nonzero unsigned divisor','width':W[guard_type]});regs[reg]=z3.UDiv(regs[9],regs[10])
                elif w in (0x9b0aa58b,0x9b0a258b):
                    assert bi==1 and safe_op=='int.rem.checked';regs[11]=regs[9]-regs[12]*regs[10] if w==0x9b0aa58b else regs[9]+regs[12]*regs[10]
                elif w==0xeb1f013f:cmp=(regs[9],bv(0))
                elif w in (0x9a8b114b,0x9a8b014b):
                    assert cmp is not None;regs[11]=z3.If(cmp[0]!=cmp[1] if w==0x9a8b114b else cmp[0]==cmp[1],regs[10],regs[11])
                elif w&0xffc00000 in (0xd3400000,0x93400000):
                    assert reg==11;regs[reg]=decode_norm(w,reg,regs[reg])
                elif w==0xeb0a013f:cmp=(regs[9],regs[10])
                elif w in (0x9a9f17eb,0x9a9f07eb,0x9a9f27eb,0x9a9fa7eb):
                    assert cmp is not None
                    cmp_a,cmp_b=cmp
                    q=(cmp_a==cmp_b if w==0x9a9f17eb else (cmp_a!=cmp_b if w==0x9a9f07eb else (cmp_a<cmp_b if w==0x9a9fa7eb else z3.ULT(cmp_a,cmp_b))))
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
        actual=machine(start,{i:v for i,v in enumerate(vars)},{},guard=entry_precondition)
        term=b["term"];expected=[]
        if term["op"]=="ret":expected=[{"kind":"ret","value":env[term["values"][0]],"guard":entry_precondition}]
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
                if bi==0 and a['target']==blocks[1]['id']:
                    obligation(guard_predicate(a['slots'][1]),z3.BoolVal(True),a['guard']);edge_discharges+=1;count+=1
        records.append({"block":b["id"],"arbitrary_typed_block_parameters":[p["type"] for p in b["params"]],"actual_paths":len(actual),"unsat_counterexample_queries":count+len(shift_checks),"actual_checked_guard_UNSAT":shift_checks,"actual_predecessor_guard_discharges":edge_discharges})
    return {"core_sha256":core.sha256,"actual_text_sha256":sha(text),"all_blocks":records,"all_path_refinement_unsat":True,"all_raw_argument_high_bits_prologue_unsat":prologue,"typed_result_full_x0_normalized":True,"fixed_64_byte_stack_prologue_each_return_restores":True,"actual_reachable_decoder_only_caller_clobbered_x0_x9_x10_x11_x12_sp":True,"no_new_calls_no_lr_write":True,"conditional_edge_parallel_slots":True,"formal_scope":"block inductive state simulation, same finite termination/divergence as admitted source under ABI preconditions"}
def main():
    p=argparse.ArgumentParser();p.add_argument('actual',type=Path);p.add_argument('output',type=Path);a=p.parse_args();reports=[];mutants=[]
    def reject(f,text,old,new,label):
        b=bytearray(text);at=b.find(struct.pack('<I',old));assert at>=0;struct.pack_into('<I',b,at,new)
        try:prove(f['document'],bytes(b))
        except ValueError as e:assert 'sat' in str(e);mutants.append({'fixture':f['name'],'control':label,'actual_machine_counterexample':'SAT'})
        else:raise AssertionError('incorrect guarded semantics accepted')
    for f in fixtures():
        text=(a.actual/f['name']/'actual.text').read_bytes();r=prove(f['document'],text);reports.append({'name':f['name'],**r})
        op=f['document']['functions'][0]['blocks'][1]['ops'][0]['op'];guard_word=0x9a9f27eb if 'sh' in op else 0x9a9f07eb;reject(f,text,guard_word,0x9a9f17eb,'wrong actual predecessor guard condition')
        if op=='int.shl.checked':reject(f,text,0x9aca212b,0x9aca252b,'wrong shift direction')
        elif op=='int.shr.checked':reject(f,text,0x9aca252b,0x9aca212b,'wrong shift direction')
        else:
            b=bytearray(text);at=48+256+4;assert struct.unpack_from('<I',b,at)[0]==0xf94007ea;struct.pack_into('<I',b,at,0xf94003ea)
            try:prove(f['document'],bytes(b))
            except ValueError as e:assert 'sat' in str(e);mutants.append({'fixture':f['name'],'control':'wrong actual divisor bypasses nonzero edge','actual_machine_counterexample':'SAT'})
            else:raise AssertionError('wrong guarded denominator accepted')
    data={'actual_proven_objects':reports,'actual_all_input_UNSAT':sum(r['all_raw_argument_high_bits_prologue_unsat']+sum(b['unsat_counterexample_queries'] for b in r['all_blocks']) for r in reports),'actual_prologue_UNSAT':sum(r['all_raw_argument_high_bits_prologue_unsat'] for r in reports),'actual_checked_operation_guard_UNSAT':sum(len(b['actual_checked_guard_UNSAT']) for r in reports for b in r['all_blocks']),'actual_predecessor_guard_discharges':sum(b['actual_predecessor_guard_discharges'] for r in reports for b in r['all_blocks']),'actual_semantic_mutants_sat':mutants,'mutants_executed':False,'whole_abi_or_absolute_safety':False}
    a.output.write_text(json.dumps(data,indent=2,sort_keys=True)+'\n');print(json.dumps(data,sort_keys=True))
if __name__=='__main__':main()
