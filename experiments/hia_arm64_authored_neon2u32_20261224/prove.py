"""Independent actual A64 raw packed NEON semantics and scalar Core refinement."""
import argparse,hashlib,json,struct
from pathlib import Path
import z3
from profile import admit,fixtures
sha=lambda b:hashlib.sha256(b).hexdigest()
def bv(v,w=64):return z3.BitVecVal(v,w)
def check(a,b):
    s=z3.Solver();s.set(timeout=5000);s.add(a!=b);v=s.check()
    if v!=z3.unsat:raise ValueError('actual packed NEON proof '+str(v))
def prove(doc,text):
    core,_=admit(doc);f=core.as_dict()['functions'][0];a,b=z3.BitVecs('a b',64);env={'a':a,'b':b};source_guards=0
    for op in f['blocks'][0]['ops']:
        k=op['op'];vs=[env[x] for x in op['args']];w={'u32':32,'u64':64}[op['out'][0]['type']]
        if k=='const':v=bv(op['attrs']['value'],w)
        elif k=='int.cast':v=z3.Extract(w-1,0,vs[0]) if vs[0].size()>w else z3.ZeroExt(w-vs[0].size(),vs[0])
        elif k in ('int.shl.checked','int.shr.checked'):
            check(z3.ULT(vs[1],bv(w,w)),z3.BoolVal(True));source_guards+=1;v=vs[0]<<vs[1] if k=='int.shl.checked' else z3.LShR(*vs)
        else:v={'int.add.wrap':lambda x,y:x+y,'int.sub.wrap':lambda x,y:x-y,'bit.and':lambda x,y:x&y,'bit.xor':lambda x,y:x^y,'bit.or':lambda x,y:x|y}[k](*vs)
        env[op['out'][0]['name']]=v
    ref=env[f['blocks'][0]['term']['values'][0]];assert source_guards==3 and len(text)==20;words=struct.unpack('<5I',text);regs=[z3.BitVec('incoming_x'+str(i),64) for i in range(31)];regs[:2]=[a,b];gpr=list(regs);v=[z3.BitVec('incoming_d'+str(i),64) for i in range(32)];original_v=list(v);cr=z3.BitVec('incoming_fpcr',64);sr=z3.BitVec('incoming_fpsr',64);oldcr,oldsr=cr,sr;ops=[]
    for i,w in enumerate(words):
        dst=w&31;src=(w>>5)&31;m=(w>>16)&31
        if w&0xfffffc00==0x9e670000:
            assert i in (0,1) and dst in (0,1) and src in (0,1);v[dst]=regs[src];ops.append('FMOV D,X raw bits')
        elif w&0xfffffc00==0x9e660000:
            assert i==3 and dst==0 and src in (0,1);regs[dst]=v[src];ops.append('FMOV X,D raw bits')
        elif w&0xffe0fc00 in (0x0ea08400,0x2ea08400,0x0e608400,0x2e608400,0x0e201c00,0x2e201c00):
            assert i==2 and dst in (0,1) and src in (0,1) and m in (0,1);base=w&0xffe0fc00
            if base in (0x0e201c00,0x2e201c00):v[dst]=v[src]&v[m] if base==0x0e201c00 else v[src]^v[m];ops.append('AND .8B' if base==0x0e201c00 else 'EOR .8B')
            else:
                # Decode actual size bits. .4H is included for mutation
                # semantics; it is not admitted by this source contract.
                lane=32 if base in (0x0ea08400,0x2ea08400) else 16;add=base in (0x0ea08400,0x0e608400);out=[]
                for j in range(64//lane):
                    lo=j*lane;aa=z3.Extract(lo+lane-1,lo,v[src]);bb=z3.Extract(lo+lane-1,lo,v[m]);out.append(aa+bb if add else aa-bb)
                v[dst]=z3.Concat(*reversed(out));ops.append(('ADD' if add else 'SUB')+(' .2S' if lane==32 else ' .4H'))
        elif w==0xd65f03c0:assert i==4;ops.append('RET')
        else:raise ValueError('unadmitted actual packed NEON word '+hex(w))
    check(regs[0],ref)
    for i in range(1,31):check(regs[i],gpr[i])
    for i in range(8,16):check(v[i],original_v[i])
    check(cr,oldcr);check(sr,oldsr)
    return {'core_sha256':core.sha256,'actual_text_sha256':sha(text),'actual_opcode_words':[hex(w) for w in words],'actual_decoded_ops':ops,'actual_source_fixed_shift_guards_UNSAT':source_guards,'actual_all_input_result_UNSAT':1,'actual_preserved_x1_30_UNSAT':30,'actual_preserved_d8_15_UNSAT':8,'actual_FPCR_FPSR_identity_UNSAT':2,'actual_total_UNSAT':44,'actual_no_memory_SP_LR_or_nonvolatile_vector_write':True,'source_trap_declaration_preserved':True,'raw_u64_GPR_ABI_only':True,'no_target_execution':True}
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('actual',type=Path);p.add_argument('output',type=Path);a=p.parse_args();a.output.write_text(json.dumps([{'fixture':f['name'],**prove(f['document'],(a.actual/f['name']/'actual.text').read_bytes())} for f in fixtures()],indent=2,sort_keys=True)+'\n')
