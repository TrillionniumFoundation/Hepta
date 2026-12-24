"""Independent supplied A64 packed four-u16 arithmetic and actual QC model."""
import argparse,hashlib,json,struct
from pathlib import Path
import z3
from profile import admit,fixtures
sha=lambda b:hashlib.sha256(b).hexdigest()
def bv(v,w=64):return z3.BitVecVal(v,w)
def check(a,b):
    s=z3.Solver();s.set(timeout=5000);s.add(a!=b);v=s.check()
    if v!=z3.unsat:raise ValueError('actual packed u16 proof '+str(v))
def prove(doc,text):
    core,_=admit(doc);f=core.as_dict()['functions'][0];sat=f['name']=='hia_neon_uqadd4u16';a,b=z3.BitVecs('a b',64);env={'a':a,'b':b};guards=0;widened=0
    for op in f['blocks'][0]['ops']:
        k=op['op'];vs=[env[n] for n in op['args']];typ=op['out'][0]['type'];w={'u16':16,'u32':32,'u64':64,'bool':1}[typ];name=op['out'][0]['name']
        if k=='const':v=bv(op['attrs']['value'],w)
        elif k=='int.cast':v=z3.Extract(w-1,0,vs[0]) if vs[0].size()>w else z3.ZeroExt(w-vs[0].size(),vs[0])
        elif k in ('int.shl.checked','int.shr.checked'):
            check(z3.ULT(vs[1],bv(w,w)),z3.BoolVal(True));guards+=1;v=vs[0]<<vs[1] if k=='int.shl.checked' else z3.LShR(*vs)
        elif k=='compare.lt':v=z3.ULT(*vs)
        elif k=='select':v=z3.If(*vs)
        else:v={'int.add.wrap':lambda x,y:x+y,'int.mul.wrap':lambda x,y:x*y,'bit.or':lambda x,y:x|y}[k](*vs)
        if sat and name.startswith('sum'):
            check(z3.ULE(v,bv(131070,32)),z3.BoolVal(True));widened+=1
        env[name]=v
    ref=env[f['blocks'][0]['term']['values'][0]];assert guards==9 and widened==(4 if sat else 0) and len(text)==(32 if sat else 20);words=struct.unpack('<'+'I'*(len(text)//4),text);regs=[z3.BitVec('x'+str(i),64) for i in range(31)];regs[:2]=[a,b];original=list(regs);v=[z3.BitVec('d'+str(i),64) for i in range(32)];ov=list(v);cr=z3.BitVec('fpcr',64);sr=z3.BitVec('fpsr',64);oldcr,oldsr=cr,sr;ops=[];qc_pred=None
    for i,w in enumerate(words):
        dst=w&31;src=(w>>5)&31;m=(w>>16)&31
        if w==0xd53b4422:
            assert sat and i==0;regs[2]=sr;ops.append('MRS X2,FPSR saved observable value')
        elif w==0xd51b4422:
            assert sat and i==4;sr=regs[2];ops.append('MSR FPSR,X2 exact saved value')
        elif w==0xd5033fdf:
            assert sat and i==5;ops.append('ISB')
        elif w==0xd503201f:
            # NOP remains decodable to expose a lost FPSR restore as a
            # semantic SAT counterexample, never admitted as native plan.
            assert sat and i==4;ops.append('NOP')
        elif w&0xfffffc00==0x9e670000:
            assert i in ((1,2) if sat else (0,1)) and dst in (0,1) and src in (0,1);v[dst]=regs[src];ops.append('FMOV D,X')
        elif w&0xfffffc00==0x9e660000:
            assert i==len(words)-2 and dst==0 and src in (0,1);regs[dst]=v[src];ops.append('FMOV X,D')
        elif w&0xffe0fc00 in (0x0e609c00,0x0e209c00,0x2e600c00,0x0e608400):
            assert i==(3 if sat else 2) and dst in (0,1) and src in (0,1) and m in (0,1);base=w&0xffe0fc00;lane=8 if base==0x0e209c00 else 16;out=[];sats=[]
            for j in range(64//lane):
                lo=j*lane;x=z3.Extract(lo+lane-1,lo,v[src]);y=z3.Extract(lo+lane-1,lo,v[m])
                if base in (0x0e609c00,0x0e209c00):r=x*y
                elif base==0x0e608400:r=x+y
                else:
                    total=z3.ZeroExt(1,x)+z3.ZeroExt(1,y);over=z3.UGT(total,bv((1<<lane)-1,lane+1));sats.append(over);r=z3.If(over,bv((1<<lane)-1,lane),z3.Extract(lane-1,0,total))
                out.append(r)
            v[dst]=z3.Concat(*reversed(out))
            if base==0x2e600c00:
                qc_pred=z3.Or(*sats);sr=sr|z3.If(qc_pred,bv(1<<27),bv(0));ops.append('UQADD .4H with actual FPSR.QC side effect')
            elif base==0x0e608400:ops.append('ADD .4H')
            else:ops.append('MUL .4H' if lane==16 else 'MUL .8B')
        elif w==0xd65f03c0:assert i==len(words)-1;ops.append('RET')
        else:raise ValueError('unadmitted actual packed u16 instruction '+hex(w))
    check(regs[0],ref)
    for i in range(1,31):
        if sat and i==2:continue
        check(regs[i],original[i])
    for i in range(8,16):check(v[i],ov[i])
    check(cr,oldcr);check(sr,oldsr)
    if sat:assert qc_pred is not None and ops[0]=='MRS X2,FPSR saved observable value' and ops[4]=='MSR FPSR,X2 exact saved value' and ops[5]=='ISB'
    return {'core_sha256':core.sha256,'actual_text_sha256':sha(text),'actual_complete_opcode_words':[hex(w) for w in words],'actual_decoded_ops':ops,'actual_source_fixed_shift_UNSAT':guards,'actual_unsigned_widened_sum_bound_UNSAT':widened,'actual_full_x0_result_UNSAT':1,'actual_preserved_other_GPR_UNSAT':29 if sat else 30,'actual_preserved_d8_d15_UNSAT':8,'actual_FPCR_FPSR_restore_UNSAT':2,'actual_total_UNSAT':guards+widened+1+(29 if sat else 30)+8+2,'actual_UQADD_QC_modeled_and_exactly_restored':sat,'actual_allowed_caller_clobber_X2':sat,'actual_no_memory_SP_LR_write':True,'source_trap_declaration_preserved':True,'no_target_execution':True}
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('actual',type=Path);p.add_argument('output',type=Path);a=p.parse_args();a.output.write_text(json.dumps([{'fixture':f['name'],**prove(f['document'],(a.actual/f['name']/'actual.text').read_bytes())} for f in fixtures()],indent=2,sort_keys=True)+'\n')
