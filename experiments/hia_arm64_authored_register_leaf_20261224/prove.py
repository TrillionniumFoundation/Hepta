"""Independent full decoder of supplied compact leaf text; all source SSA semantics."""
import argparse,hashlib,json,struct
from pathlib import Path
import z3
from profile import admit,fixtures
sha=lambda b:hashlib.sha256(b).hexdigest()
def bv(x):return z3.BitVecVal(x,64)
def prove(document,text):
    p,_=admit(document);f=p.as_dict()['functions'][0];b=f['blocks'][0];width=int(f['returns'][0][1:]);mask=(1<<width)-1
    assert 0<len(text)<=2464 and len(text)%4==0;words=struct.unpack('<'+'I'*(len(text)//4),text);assert words[-1]==0xd65f03c0 and 0xd65f03c0 not in words[:-1]
    args=[z3.BitVec('raw_arg'+str(i),64) for i in range(len(f['params']))];regs={i:v for i,v in enumerate(args)};env={x['name']:v&bv(mask) for x,v in zip(f['params'],args)}
    for op in b['ops']:
        k=op['op'];a=[env[x] for x in op['args']]
        if k=='const':result=bv(op['attrs']['value'])
        elif k=='int.add.wrap':result=a[0]+a[1]
        elif k=='int.sub.wrap':result=a[0]-a[1]
        elif k=='int.mul.wrap':result=a[0]*a[1]
        else:raise AssertionError(k)
        env[op['out'][0]['name']]=result&bv(mask)
    counts={'constant_words':0,'arithmetic_words':0,'normalization_words':0,'result_move_words':0,'return_words':1};writes=[]
    for w in words[:-1]:
        rd=w&31;assert rd<=17;writes.append(rd);kind=w&0x7f800000
        if kind in (0x12800000,0x52800000,0x72800000):
            shift=((w>>21)&3)*16;imm=(w>>5)&65535;bits=64 if w>>31 else 32;assert shift<bits;wmask=(1<<bits)-1
            if kind==0x52800000:v=bv(imm<<shift)
            elif kind==0x12800000:v=bv(wmask^(imm<<shift))
            else:v=(regs[rd]&bv(wmask^(65535<<shift)))|bv(imm<<shift)
            regs[rd]=v&bv(wmask);counts['constant_words']+=1
        elif w&0x7fe0fc00 in (0x0b000000,0x4b000000,0x1b007c00):
            rn=(w>>5)&31;rm=(w>>16)&31;assert rn<=17 and rm<=17;kind=w&0x7fe0fc00;a,c=regs[rn],regs[rm];v=a+c if kind==0x0b000000 else a-c if kind==0x4b000000 else a*c;regs[rd]=v&bv((1<<64)-1 if w>>31 else 0xffffffff);counts['arithmetic_words']+=1
        elif w&0xffc00000==0xd3400000:
            rn=(w>>5)&31;assert rn==rd and ((w>>16)&63)==0;bits=((w>>10)&63)+1;assert bits in (8,32);regs[rd]=regs[rn]&bv((1<<bits)-1);counts['normalization_words']+=1
        elif w&0xffe0ffff==0xaa0003e0:
            rm=(w>>16)&31;assert rd==0 and rm<=17;regs[0]=regs[rm];counts['result_move_words']+=1
        else:raise ValueError('unknown actual instruction '+hex(w))
    solver=z3.Solver();solver.set(timeout=5000);solver.add(regs[0]!=env[b['term']['values'][0]]);answer=solver.check()
    if answer!=z3.unsat:raise ValueError('machine semantic obligation '+str(answer))
    assert sum(counts.values())==len(words)
    return {'core_sha256':p.sha256,'actual_text_sha256':sha(text),'actual_complete_instruction_words':len(words),'actual_instruction_inventory':counts,'actual_only_caller_saved_registers_written':sorted(set(writes)),'all_arbitrary_raw_argument_bitpatterns_UNSAT':True,'actual_full_x0_result_normalized':True,'no_stack_memory_or_call_or_lr_write':True,'source_original_operations':len(b['ops'])}
def main():
    p=argparse.ArgumentParser();p.add_argument('actual',type=Path);p.add_argument('output',type=Path);a=p.parse_args();rows=[];mutants=[];g=json.loads((a.actual/'summary.json').read_bytes())
    for f,r in zip(fixtures(),g['actual_accepted_rows']):
        name=f['name'];text=(a.actual/name/'actual.text').read_bytes();assert sha(text)==r['actual_text_sha256'];x=prove(f['document'],text);rows.append({'name':name,**x,'prior_actual_stack_words':r['prior_actual_stack_text_bytes']//4,'actual_frame_bytes':0,'prior_actual_frame_bytes':r['prior_actual_stack_frame_bytes']})
        b=bytearray(text);words=struct.unpack('<'+'I'*(len(text)//4),text);op=next(((i,w) for i,w in enumerate(words) if w&0x7fe0fc00 in (0x0b000000,0x4b000000,0x1b007c00)),None)
        if op:
            i,w=op;typ=w&0x7fe0fc00;new=0x4b000000 if typ==0x0b000000 else 0x0b000000;w=(w&~0x7fe0fc00)|new;struct.pack_into('<I',b,i*4,w)
        else:
            i,w=next((i,w) for i,w in enumerate(words) if w&0x7f800000 in (0x12800000,0x52800000,0x72800000));struct.pack_into('<I',b,i*4,w ^ (1<<5))
        try:prove(f['document'],bytes(b))
        except ValueError as ex:assert 'sat' in str(ex);mutants.append(name)
        else:raise AssertionError('corrupt actual leaf semantics accepted')
    result={'actual_proof_rows':rows,'actual_all_input_UNSAT':len(rows),'actual_semantic_mutants_sat':mutants,'actual_complete_instruction_words':sum(r['actual_complete_instruction_words'] for r in rows),'prior_actual_stack_instruction_words':sum(r['prior_actual_stack_words'] for r in rows),'actual_code_size_comparison_only':True,'mutants_executed':False,'whole_abi_or_absolute_safety':False};a.output.write_text(json.dumps(result,indent=2,sort_keys=True)+'\n');print(json.dumps(result,sort_keys=True))
if __name__=='__main__':main()
