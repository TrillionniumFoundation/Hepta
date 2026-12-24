"""Supplied actual 128-bit UDOT/UADDLV proof with explicit upper-input zeros."""
import argparse,hashlib,json,struct
from pathlib import Path
import z3
from profile import admit,fixtures,MAX_DOT
sha=lambda b:hashlib.sha256(b).hexdigest()
def bv(v,w=64):return z3.BitVecVal(v,w)
def check(a,b):
    s=z3.Solver();s.set(timeout=5000);s.add(a!=b);v=s.check()
    if v!=z3.unsat:raise ValueError('actual unsigned dot proof '+str(v))
def bounds():
    x,y=z3.Ints('unsigned_byte_x unsigned_byte_y');s=z3.Solver();s.set(timeout=5000);s.add(x>=0,x<=255,y>=0,y<=255,x*y>255*255);v=s.check()
    if v!=z3.unsat:raise ValueError('unsigned byte product bound '+str(v))
    # Independent stronger bounds on arbitrary u16 products, not assumptions
    # about the supplied actual packed words or source arithmetic.
    p=[z3.BitVec('arbitrary_u16_product_'+str(i),16) for i in range(8)]
    for i,n in ((4,1<<18),(8,1<<19)):
        s=z3.Solver();s.set(timeout=5000);s.add(z3.UGE(sum([z3.ZeroExt(16,z) for z in p[:i]],bv(0,32)),bv(n,32)));r=s.check()
        if r!=z3.unsat:raise ValueError('independent widened grouped bound '+str(r))
    assert MAX_DOT==520200<1<<19
    return 3

def prove(doc,text):
    core,_=admit(doc);f=core.as_dict()['functions'][0];a,b=z3.BitVecs('a b',64);env={'a':a,'b':b};guards=0
    for op in f['blocks'][0]['ops']:
        k=op['op'];vs=[env[n] for n in op['args']];typ=op['out'][0]['type'];w={'u8':8,'u32':32,'u64':64}[typ]
        if k=='const':v=bv(op['attrs']['value'],w)
        elif k=='int.cast':v=z3.Extract(w-1,0,vs[0]) if vs[0].size()>w else z3.ZeroExt(w-vs[0].size(),vs[0])
        elif k=='int.shr.checked':check(z3.ULT(vs[1],bv(w,w)),z3.BoolVal(True));guards+=1;v=z3.LShR(*vs)
        else:v={'int.add.wrap':lambda x,y:x+y,'int.mul.wrap':lambda x,y:x*y}[k](*vs)
        env[op['out'][0]['name']]=v
    ref=env[f['blocks'][0]['term']['values'][0]];assert guards==14 and len(text)==28;words=struct.unpack('<7I',text);regs=[z3.BitVec('incoming_x'+str(i),64) for i in range(31)];regs[:2]=[a,b];original=list(regs);vectors=[z3.BitVec('incoming_v128_'+str(i),128) for i in range(32)];ov=list(vectors);cr=z3.BitVec('incoming_fpcr',64);sr=z3.BitVec('incoming_fpsr',64);oldcr,oldsr=cr,sr;ops=[];upper=None
    for i,w in enumerate(words):
        dst=w&31;src=(w>>5)&31;m=(w>>16)&31
        if w&0xfffffc00==0x9e670000:
            assert i in (0,1) and dst in (1,2) and src in (0,1);vectors[dst]=z3.ZeroExt(64,regs[src]);ops.append('FMOV D,X zero upper64')
        elif w in (0x4f000400,0x4f000420):
            assert i==2;imm=0 if w==0x4f000400 else 1;vectors[0]=z3.Concat(*[bv(imm,32) for _ in range(4)]);ops.append('MOVI .4S accumulator '+str(imm))
        elif w&0xffe0fc00 in (0x6e809400,0x4e809400):
            assert i==3 and dst==0 and src in (1,2) and m in (1,2);unsigned=w&0xffe0fc00==0x6e809400;parts=[];ext=z3.ZeroExt if unsigned else z3.SignExt
            for j in range(4):
                total=z3.Extract(j*32+31,j*32,vectors[dst])
                for k in range(4):
                    lo=(j*4+k)*8;xx=z3.Extract(lo+7,lo,vectors[src]);yy=z3.Extract(lo+7,lo,vectors[m]);total=total+ext(24,xx)*ext(24,yy)
                parts.append(total)
            vectors[dst]=z3.Concat(*reversed(parts));upper=z3.Extract(127,64,vectors[dst]);ops.append('UDOT .4S from .16B' if unsigned else 'SDOT .4S from .16B')
        elif w&0xfffffc00==0x6eb03800:
            assert i==4 and dst==0 and src in (0,1,2);parts=[z3.Extract(j*32+31,j*32,vectors[src]) for j in range(4)];vectors[dst]=z3.ZeroExt(64,sum([z3.ZeroExt(32,z) for z in parts],bv(0)));ops.append('UADDLV D,V.4S')
        elif w&0xfffffc00==0x9e660000:
            assert i==5 and dst==0 and src in (0,1,2);regs[dst]=z3.Extract(63,0,vectors[src]);ops.append('FMOV X,D')
        elif w==0xd65f03c0:assert i==6;ops.append('RET')
        else:raise ValueError('unadmitted actual unsigned dot instruction '+hex(w))
    check(regs[0],ref);assert upper is not None;check(upper,bv(0))
    for i in range(1,31):check(regs[i],original[i])
    for i in range(8,16):check(z3.Extract(63,0,vectors[i]),z3.Extract(63,0,ov[i]))
    check(cr,oldcr);check(sr,oldsr);bq=bounds()
    return {'core_sha256':core.sha256,'actual_text_sha256':sha(text),'actual_complete_opcode_words':[hex(w) for w in words],'actual_decoded_ops':ops,'source_fixed_shift_UNSAT':guards,'actual_full_u64_result_UNSAT':1,'actual_upper_two_UDOT_groups_zero_UNSAT':1,'independent_product_group_total_bounds_UNSAT':bq,'exact_max_dot_unsigned':MAX_DOT,'actual_preserved_x1_30_UNSAT':30,'actual_preserved_d8_d15_low64_UNSAT':8,'actual_FPCR_FPSR_identity_UNSAT':2,'actual_total_UNSAT':guards+2+bq+30+8+2,'actual_no_memory_SP_LR_or_nonvolatile_vector_write':True,'source_trap_declaration_preserved':True,'actual_full_128bit_widened_vector_model':True,'explicit_required_guest_hwcap_mask':0x100003,'no_target_execution':True}
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('actual',type=Path);p.add_argument('output',type=Path);a=p.parse_args();f=fixtures()[0];a.output.write_text(json.dumps(prove(f['document'],(a.actual/f['name']/'actual.text').read_bytes()),indent=2,sort_keys=True)+'\n')
