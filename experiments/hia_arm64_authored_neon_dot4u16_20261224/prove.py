"""Independent supplied actual UMULL/UADDLV 128-bit lane model and exact bounds."""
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
    x,y=z3.Ints('unsigned_lane_x unsigned_lane_y');s=z3.Solver();s.set(timeout=5000);s.add(x>=0,x<=65535,y>=0,y<=65535,x*y>65535*65535);v=s.check()
    if v!=z3.unsat:raise ValueError('unsigned lane mathematical product bound '+str(v))
    # Stronger independent bound for arbitrary four u32 products, not an
    # assumed bound on actual source or actual machine arithmetic.
    p=[z3.BitVec('arbitrary_u32_product_'+str(i),32) for i in range(4)];total=sum([z3.ZeroExt(32,x) for x in p],bv(0));s=z3.Solver();s.set(timeout=5000);s.add(z3.UGE(total,bv(1<<34)));v=s.check()
    if v!=z3.unsat:raise ValueError('four widened u32 reduction bound '+str(v))
    assert 65535*65535<1<<32 and MAX_DOT==17179344900<1<<34
    return 2

def prove(doc,text):
    core,_=admit(doc);f=core.as_dict()['functions'][0];a,b=z3.BitVecs('a b',64);env={'a':a,'b':b};guards=0
    for op in f['blocks'][0]['ops']:
        k=op['op'];vs=[env[n] for n in op['args']];typ=op['out'][0]['type'];w={'u16':16,'u32':32,'u64':64}[typ]
        if k=='const':v=bv(op['attrs']['value'],w)
        elif k=='int.cast':v=z3.Extract(w-1,0,vs[0]) if vs[0].size()>w else z3.ZeroExt(w-vs[0].size(),vs[0])
        elif k=='int.shr.checked':check(z3.ULT(vs[1],bv(w,w)),z3.BoolVal(True));guards+=1;v=z3.LShR(*vs)
        else:v={'int.add.wrap':lambda x,y:x+y,'int.mul.wrap':lambda x,y:x*y}[k](*vs)
        env[op['out'][0]['name']]=v
    ref=env[f['blocks'][0]['term']['values'][0]];assert guards==6 and len(text)==24;words=struct.unpack('<6I',text);regs=[z3.BitVec('incoming_x'+str(i),64) for i in range(31)];regs[:2]=[a,b];original=list(regs);v=[z3.BitVec('incoming_v128_'+str(i),128) for i in range(32)];ov=list(v);cr=z3.BitVec('incoming_fpcr',64);sr=z3.BitVec('incoming_fpsr',64);oldcr,oldsr=cr,sr;ops=[]
    for i,w in enumerate(words):
        dst=w&31;src=(w>>5)&31;m=(w>>16)&31
        if w&0xfffffc00==0x9e670000:
            assert i in (0,1) and dst in (0,1) and src in (0,1);v[dst]=z3.ZeroExt(64,regs[src]);ops.append('FMOV D,X')
        elif w&0xffe0fc00 in (0x2e60c000,0x0e60c000):
            assert i==2 and dst in (0,1) and src in (0,1) and m in (0,1);unsigned=w&0xffe0fc00==0x2e60c000;parts=[]
            for j in range(4):
                lo=j*16;xx=z3.Extract(lo+15,lo,v[src]);yy=z3.Extract(lo+15,lo,v[m]);ext=z3.ZeroExt if unsigned else z3.SignExt;parts.append(ext(16,xx)*ext(16,yy))
            v[dst]=z3.Concat(*reversed(parts));ops.append('UMULL .4S from .4H' if unsigned else 'SMULL .4S from .4H')
        elif w in (0x6eb03800,0x4eb1b800):
            assert i==3;parts=[z3.Extract(32*j+31,32*j,v[0]) for j in range(4)]
            if w==0x6eb03800:
                total=sum([z3.ZeroExt(32,z) for z in parts],bv(0));v[0]=z3.ZeroExt(64,total);ops.append('UADDLV D0,V0.4S widened reduction')
            else:
                total=sum(parts,bv(0,32));v[0]=z3.ZeroExt(96,total);ops.append('ADDV S0,V0.4S narrow reduction')
        elif w&0xfffffc00==0x9e660000:
            assert i==4 and dst==0 and src in (0,1);regs[dst]=z3.Extract(63,0,v[src]);ops.append('FMOV X,D')
        elif w==0xd65f03c0:assert i==5;ops.append('RET')
        else:raise ValueError('unadmitted actual unsigned dot instruction '+hex(w))
    check(regs[0],ref)
    for i in range(1,31):check(regs[i],original[i])
    for i in range(8,16):check(z3.Extract(63,0,v[i]),z3.Extract(63,0,ov[i]))
    check(cr,oldcr);check(sr,oldsr);bq=bounds()
    return {'core_sha256':core.sha256,'actual_text_sha256':sha(text),'actual_complete_opcode_words':[hex(w) for w in words],'actual_decoded_ops':ops,'source_fixed_shift_UNSAT':guards,'actual_full_u64_result_UNSAT':1,'independent_exact_lane_product_and_widened_reduction_bound_UNSAT':bq,'exact_max_dot_unsigned':MAX_DOT,'actual_preserved_x1_30_UNSAT':30,'actual_preserved_d8_d15_low64_UNSAT':8,'actual_FPCR_FPSR_identity_UNSAT':2,'actual_total_UNSAT':guards+1+bq+30+8+2,'actual_no_memory_SP_LR_or_nonvolatile_vector_write':True,'source_trap_declaration_preserved':True,'actual_full_128bit_widened_vector_model':True,'no_target_execution':True}
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('actual',type=Path);p.add_argument('output',type=Path);a=p.parse_args();f=fixtures()[0];a.output.write_text(json.dumps(prove(f['document'],(a.actual/f['name']/'actual.text').read_bytes()),indent=2,sort_keys=True)+'\n')
