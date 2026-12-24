"""Independent supplied compact A64 byte proof, ordered zero/one/two results."""
import argparse,hashlib,json,struct
from pathlib import Path
import z3
from profile import admit,fixtures
sha=lambda b:hashlib.sha256(b).hexdigest()
def bv(x):return z3.BitVecVal(x,64)
def signed(v,w):return v-(1<<w) if v&(1<<(w-1)) else v
def check(a,b):
    s=z3.Solver();s.set(timeout=5000);s.add(a!=b);v=s.check()
    if v!=z3.unsat:raise ValueError('actual compact tuple proof '+str(v))
def prove(doc,text):
    core,_=admit(doc);fs=core.as_dict()['functions'];assert text and len(text)%4==0;words=struct.unpack('<'+'I'*(len(text)//4),text);ranges=[];start=0
    for i,w in enumerate(words):
        if w==0xd65f03c0:ranges.append((start,4*i+4));start=4*i+4
    assert start==len(text) and len(ranges)==len(fs);byname={f['name']:i for i,f in enumerate(fs)};byoff={lo:i for i,(lo,hi) in enumerate(ranges)};proved={};active=set()
    def semantic(fi,args):
        f=fs[fi];b=f['blocks'][0];assert len(args)==len(f['params']);env={p['name']:v for p,v in zip(f['params'],args)};calls=[]
        for op in b['ops']:
            k=op['op'];vs=[env[x] for x in op['args']]
            if k=='const':value=[bv(op['attrs']['value'])]
            elif k=='call':
                j=byname[op['attrs']['function']];calls.append((j,vs));value=semantic(j,vs)[0]
            else:value=[{'int.add.wrap':lambda a,b:a+b,'int.sub.wrap':lambda a,b:a-b,'int.mul.wrap':lambda a,b:a*b}[k](*vs)]
            assert len(op['out'])==len(value)
            for v,a in zip(op['out'],value):env[v['name']]=a
        return [env[x] for x in b['term']['values']],calls
    def verify(fi):
        if fi in proved:return
        assert fi not in active;active.add(fi);f=fs[fi];n=f['name'];lo,hi=ranges[fi];regs=[z3.BitVec(n+'_in_'+str(i),64) for i in range(31)];incoming=list(regs);expected,calls=semantic(fi,regs[:len(f['params'])]);stack={};saved=set();frame=0;seen=False;restored=False;observed=[];queries=0;returns=0
        for pc in range(lo,hi,4):
            w=words[pc//4];dst=w&31;src=(w>>5)&31;m=(w>>16)&31
            if w&0xffc003ff==0xd10003ff:
                assert pc==lo and not seen and frame==0;frame=(w>>10)&4095;assert 0<frame<=80 and frame%16==0;seen=True
            elif w&0xffc003ff==0x910003ff:
                assert frame and not restored and (w>>10)&4095==frame;frame=0;restored=True
            elif w&0xffc003e0 in (0xf90003e0,0xf94003e0):
                slot=(w>>10)&4095;assert frame and (slot+1)*8<=frame and dst in (*range(19,27),30)
                if w&0xffc003e0==0xf90003e0:
                    assert slot not in stack and not observed;stack[slot]=regs[dst];saved.add(dst)
                else:assert slot in stack;regs[dst]=stack[slot]
            elif w&0xffe0ffe0==0xaa0003e0:
                assert m<31 and dst in (*range(4),*range(9,15),*range(19,27));regs[dst]=regs[m]
            elif w&0xff800000 in (0xd2800000,0xf2800000):
                assert dst in (*range(9,13),*range(19,27));imm=(w>>5)&65535;j=16*((w>>21)&3)
                if w&0xff800000==0xd2800000:regs[dst]=bv(imm<<j)
                else:regs[dst]=(regs[dst]&bv(((1<<64)-1)^(65535<<j)))|bv(imm<<j)
            elif w&0xffe0fc00 in (0x8b000000,0xcb000000,0x9b007c00):
                assert src<31 and m<31 and dst in (*range(9,13),*range(19,27));regs[dst]={0x8b000000:lambda a,b:a+b,0xcb000000:lambda a,b:a-b,0x9b007c00:lambda a,b:a*b}[w&0xffe0fc00](regs[src],regs[m])
            elif w>>26==0b100101:
                assert frame and 30 in saved and len(observed)<len(calls);target=pc+4*signed(w&0x3ffffff,26);exp,expect_args=calls[len(observed)]
                if target not in byoff or byoff[target]!=exp:raise ValueError('actual compact tuple target mismatch')
                j=byoff[target];verify(j);args=regs[:len(expect_args)]
                for a,b in zip(args,expect_args):check(a,b);queries+=1
                result,_=semantic(j,args);observed.append({'actual_pc':pc,'actual_target':target,'callee':fs[j]['name'],'actual_arguments':len(args),'actual_ordered_result_count':len(result),'proven_callee':True})
                for i in range(18):regs[i]=z3.BitVec(n+'_call_'+str(len(observed))+'_clobber_'+str(i),64)
                for i,v in enumerate(result):regs[i]=v
                regs[30]=bv(pc+4)
            elif w==0xd65f03c0:
                assert pc+4==hi and frame==0 and (not seen or restored) and len(observed)==len(calls)
                for i,v in enumerate(expected):check(regs[i],v);queries+=1;returns+=1
                for i in range(18,31):check(regs[i],incoming[i]);queries+=1
            else:raise ValueError('unadmitted compact tuple instruction '+hex(w))
        active.remove(fi);proved[fi]={'function':n,'actual_start':lo,'actual_end':hi,'actual_words':(hi-lo)//4,'actual_saved_registers':sorted(saved),'actual_stack_slots':sorted(stack),'actual_call_targets':observed,'actual_ordered_return_UNSAT':returns,'all_input_UNSAT':queries}
    for i in range(len(fs)):verify(i)
    assert sum(r['actual_words'] for r in proved.values())==len(words)
    return {'actual_text_sha256':sha(text),'core_sha256':core.sha256,'actual_complete_function_ranges':sorted(proved.values(),key=lambda r:r['actual_start']),'all_input_UNSAT':sum(r['all_input_UNSAT'] for r in proved.values()),'actual_ordered_return_UNSAT':sum(r['actual_ordered_return_UNSAT'] for r in proved.values()),'actual_no_void_result_assumption':True,'actual_x18_x19_29_LR_SP_restored':True,'no_target_execution':True}
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('actual',type=Path);p.add_argument('output',type=Path);a=p.parse_args();a.output.write_text(json.dumps([{'fixture':f['name'],**prove(f['document'],(a.actual/f['name']/'actual.text').read_bytes())} for f in fixtures()],indent=2,sort_keys=True)+'\n')
