"""Independent actual A64 tail transfer and leaf decoding, arbitrary input words."""
import argparse,hashlib,json,struct
from pathlib import Path
import z3
from profile import admit,fixtures
sha=lambda b:hashlib.sha256(b).hexdigest()
def bv(v):return z3.BitVecVal(v,64)
def signed(v,w):return v-(1<<w) if v&(1<<(w-1)) else v
def check(a,b):
    s=z3.Solver();s.set(timeout=5000);s.add(a!=b);v=s.check()
    if v!=z3.unsat:raise ValueError('actual tail machine proof '+str(v))
def prove(doc,text):
    core,_=admit(doc);fs=core.as_dict()['functions'];assert text and len(text)%4==0;words=struct.unpack('<'+'I'*(len(text)//4),text);ranges=[];start=0
    for i,w in enumerate(words):
        if w==0xd65f03c0 or w>>26==5:ranges.append((start,4*i+4));start=4*i+4
    assert start==len(text) and len(ranges)==len(fs);byname={f['name']:i for i,f in enumerate(fs)};byoff={lo:i for i,(lo,hi) in enumerate(ranges)};proved={};active=set()
    def semantic(fi,args):
        f=fs[fi];b=f['blocks'][0];assert len(args)==len(f['params']);env={p['name']:v for p,v in zip(f['params'],args)};tail=None
        for op in b['ops']:
            k=op['op'];vs=[env[x] for x in op['args']]
            if k=='const':v=bv(op['attrs']['value'])
            elif k=='call':
                j=byname[op['attrs']['function']];tail=(j,vs);v=semantic(j,vs)[0]
            else:v={'int.add.wrap':lambda a,b:a+b,'int.sub.wrap':lambda a,b:a-b,'int.mul.wrap':lambda a,b:a*b}[k](*vs)
            env[op['out'][0]['name']]=v
        return env[b['term']['values'][0]],tail
    def verify(fi):
        if fi in proved:return
        assert fi not in active;active.add(fi);f=fs[fi];n=f['name'];lo,hi=ranges[fi];regs=[z3.BitVec(n+'_incoming_'+str(i),64) for i in range(31)];incoming=list(regs);expected,tail=semantic(fi,regs[:len(f['params'])]);queries=0;actual_tail=None
        for pc in range(lo,hi,4):
            w=words[pc//4];dst=w&31;src=(w>>5)&31;m=(w>>16)&31
            if w&0xffe0ffe0==0xaa0003e0:
                assert m<31 and dst in (*range(4),*range(9,13));regs[dst]=regs[m]
            elif w&0xff800000 in (0xd2800000,0xf2800000):
                assert tail is None and dst in range(9,13);imm=(w>>5)&65535;shift=16*((w>>21)&3)
                if w&0xff800000==0xd2800000:regs[dst]=bv(imm<<shift)
                else:regs[dst]=(regs[dst]&bv(((1<<64)-1)^(65535<<shift)))|bv(imm<<shift)
            elif w&0xffe0fc00 in (0x8b000000,0xcb000000,0x9b007c00):
                assert tail is None and src<31 and m<31 and dst in range(9,13);regs[dst]={0x8b000000:lambda a,b:a+b,0xcb000000:lambda a,b:a-b,0x9b007c00:lambda a,b:a*b}[w&0xffe0fc00](regs[src],regs[m])
            elif w>>26==5:
                assert tail is not None and pc+4==hi;dest=pc+4*signed(w&0x3ffffff,26)
                if dest not in byoff or byoff[dest]!=tail[0]:raise ValueError('actual tail target mismatch')
                j=byoff[dest];verify(j);args=regs[:len(tail[1])]
                for a,b in zip(args,tail[1]):check(a,b);queries+=1
                actual_tail={'pc':pc,'target':dest,'callee':fs[j]['name'],'actual_argument_count':len(args),'callee_summary_proved':True};check(semantic(j,args)[0],expected);queries+=1
                for i in range(18,31):check(regs[i],incoming[i]);queries+=1
            elif w==0xd65f03c0:
                assert tail is None and pc+4==hi;check(regs[0],expected);queries+=1
                for i in range(18,31):check(regs[i],incoming[i]);queries+=1
            else:raise ValueError('unadmitted actual tail instruction '+hex(w))
        active.remove(fi);proved[fi]={'function':n,'actual_start':lo,'actual_end':hi,'actual_words':(hi-lo)//4,'actual_tail_transfer':actual_tail,'all_input_UNSAT':queries}
    for fi in range(len(fs)):verify(fi)
    assert sum(r['actual_words'] for r in proved.values())==len(words)
    return {'actual_text_sha256':sha(text),'core_sha256':core.sha256,'actual_complete_ranges':sorted(proved.values(),key=lambda r:r['actual_start']),'all_input_UNSAT':sum(r['all_input_UNSAT'] for r in proved.values()),'actual_no_SP_memory_BL_or_LR_write':True,'actual_x18_x19_29_preserved':True,'actual_target_code_executed':False}
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('actual',type=Path);p.add_argument('output',type=Path);a=p.parse_args();rows=[{'fixture':f['name'],**prove(f['document'],(a.actual/f['name']/'actual.text').read_bytes())} for f in fixtures()];a.output.write_text(json.dumps(rows,indent=2,sort_keys=True)+'\n')
