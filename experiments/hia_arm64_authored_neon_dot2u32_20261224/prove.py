"""Independent actual full128-bit UMULL/ADDP two-u32 widening modulo proof."""
import argparse,hashlib,json,struct
from pathlib import Path
import z3
from profile import admit,fixtures,M,M64,MAX_EXACT,MAX_RESIDUE
sha=lambda b:hashlib.sha256(b).hexdigest()
def bv(v,w=64):return z3.BitVecVal(v,w)
def check(a,b):
    s=z3.Solver();s.set(timeout=5000);s.add(a!=b);v=s.check()
    if v!=z3.unsat:raise ValueError('actual unsigned dot proof '+str(v))
def bounds():
    x,y=z3.Ints('unsigned_u32_x unsigned_u32_y');s=z3.Solver();s.set(timeout=5000);s.add(x>=0,x<=M,y>=0,y<=M,x*y>M*M);v=s.check()
    if v!=z3.unsat:raise ValueError('unsigned lane mathematical product bound '+str(v))
    # Arbitrary full-width products: one discarded bit iff 64-bit sum
    # unsigned < either first operand. This distinguishes modulo from
    # saturation/invalid narrow lane arithmetic without assuming no carry.
    p,q=z3.BitVecs('arbitrary_u64_product_0 arbitrary_u64_product_1',64);wide=z3.ZeroExt(1,p)+z3.ZeroExt(1,q);low=p+q
    check(z3.Extract(64,64,wide)==bv(1,1),z3.ULT(low,p))
    assert M*M<1<<64 and (1<<64)<MAX_EXACT<1<<65 and MAX_RESIDUE==18446744056529682434
    return 2

def prove(doc,text):
    core,_=admit(doc);f=core.as_dict()['functions'][0];a,b=z3.BitVecs('a b',64);env={'a':a,'b':b};guards=0
    for op in f['blocks'][0]['ops']:
        k=op['op'];vs=[env[n] for n in op['args']];typ=op['out'][0]['type'];w={'u32':32,'u64':64}[typ]
        if k=='const':v=bv(op['attrs']['value'],w)
        elif k=='int.cast':v=z3.Extract(w-1,0,vs[0]) if vs[0].size()>w else z3.ZeroExt(w-vs[0].size(),vs[0])
        elif k=='int.shr.checked':check(z3.ULT(vs[1],bv(w,w)),z3.BoolVal(True));guards+=1;v=z3.LShR(*vs)
        else:v={'int.add.wrap':lambda x,y:x+y,'int.mul.wrap':lambda x,y:x*y}[k](*vs)
        env[op['out'][0]['name']]=v
    ref=env[f['blocks'][0]['term']['values'][0]];assert guards==2 and len(text)==24;words=struct.unpack('<6I',text);regs=[z3.BitVec('incoming_x'+str(i),64) for i in range(31)];regs[:2]=[a,b];original=list(regs);v=[z3.BitVec('incoming_v128_'+str(i),128) for i in range(32)];ov=list(v);cr=z3.BitVec('incoming_fpcr',64);sr=z3.BitVec('incoming_fpsr',64);oldcr,oldsr=cr,sr;ops=[]
    for i,w in enumerate(words):
        dst=w&31;src=(w>>5)&31;m=(w>>16)&31
        if w&0xfffffc00==0x9e670000:
            assert i in (0,1) and dst in (0,1) and src in (0,1);v[dst]=z3.ZeroExt(64,regs[src]);ops.append('FMOV D,X')
        elif w&0xffe0fc00 in (0x2ea0c000,0x0ea0c000):
            assert i==2 and dst in (0,1) and src in (0,1) and m in (0,1);unsigned=w&0xffe0fc00==0x2ea0c000;parts=[]
            for j in range(2):
                lo=j*32;xx=z3.Extract(lo+31,lo,v[src]);yy=z3.Extract(lo+31,lo,v[m]);ext=z3.ZeroExt if unsigned else z3.SignExt;parts.append(ext(32,xx)*ext(32,yy))
            v[dst]=z3.Concat(*reversed(parts));ops.append('UMULL .2D from .2S' if unsigned else 'SMULL .2D from .2S')
        elif w&0xfffffc00==0x5ef1b800:
            assert i==3 and dst==0 and src in (0,1);lo=z3.Extract(63,0,v[src]);hi=z3.Extract(127,64,v[src]);v[dst]=z3.ZeroExt(64,lo+hi);ops.append('ADDP D,V.2D modulo-u64 reduction')
        elif w&0xfffffc00==0x9e660000:
            assert i==4 and dst==0 and src in (0,1);regs[dst]=z3.Extract(63,0,v[src]);ops.append('FMOV X,D')
        elif w==0xd65f03c0:assert i==5;ops.append('RET')
        else:raise ValueError('unadmitted actual unsigned dot instruction '+hex(w))
    check(regs[0],ref)
    wide=z3.ZeroExt(1,env['product0'])+z3.ZeroExt(1,env['product1']);check(regs[0],z3.Extract(63,0,wide))
    for i in range(1,31):check(regs[i],original[i])
    for i in range(8,16):check(z3.Extract(63,0,v[i]),z3.Extract(63,0,ov[i]))
    check(cr,oldcr);check(sr,oldsr);bq=bounds()
    return {'core_sha256':core.sha256,'actual_text_sha256':sha(text),'actual_complete_opcode_words':[hex(w) for w in words],'actual_decoded_ops':ops,'source_fixed_shift_UNSAT':guards,'actual_full_u64_result_UNSAT':1,'actual_low64_of_65bit_source_sum_UNSAT':1,'independent_exact_lane_product_and_carry_bound_UNSAT':bq,'exact_max_unsigned_math_sum':MAX_EXACT,'wrapped_max_sum_residue':MAX_RESIDUE,'actual_preserved_x1_30_UNSAT':30,'actual_preserved_d8_d15_low64_UNSAT':8,'actual_FPCR_FPSR_identity_UNSAT':2,'actual_total_UNSAT':guards+2+bq+30+8+2,'actual_no_memory_SP_LR_or_nonvolatile_vector_write':True,'source_trap_declaration_preserved':True,'actual_full_128bit_widened_vector_model':True,'no_target_execution':True}
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('actual',type=Path);p.add_argument('output',type=Path);a=p.parse_args();f=fixtures()[0];a.output.write_text(json.dumps(prove(f['document'],(a.actual/f['name']/'actual.text').read_bytes()),indent=2,sort_keys=True)+'\n')
