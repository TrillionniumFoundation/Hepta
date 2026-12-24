"""Independent all-input supplied A64 machine decoding for compact ranked calls.
Every actual function is discovered by exact RET boundaries; no source-emitter
layout formula used. Callee summaries are established before caller use.
"""
import argparse,hashlib,json,struct
from pathlib import Path
import z3
from profile import admit,fixtures
sha=lambda b:hashlib.sha256(b).hexdigest()
def bv(x):return z3.BitVecVal(x,64)
def signed(v,w):return v-(1<<w) if v&(1<<(w-1)) else v
def check(a,b):
    s=z3.Solver();s.set(timeout=5000);s.add(a!=b);v=s.check()
    if v!=z3.unsat:raise ValueError('actual compact machine proof '+str(v))
def prove(document,text):
    core,_=admit(document);d=core.as_dict();fs=d['functions'];assert text and len(text)%4==0;words=struct.unpack('<'+'I'*(len(text)//4),text);ranges=[];start=0
    for i,w in enumerate(words):
        if w==0xd65f03c0:ranges.append((start,4*i+4));start=4*i+4
    assert start==len(text) and len(ranges)==len(fs)
    byname={f['name']:i for i,f in enumerate(fs)};byoff={lo:i for i,(lo,hi) in enumerate(ranges)};proved={};active=set();records=[]
    def semantic(fi,args):
        f=fs[fi];b=f['blocks'][0];assert len(args)==len(f['params']);env={p['name']:v for p,v in zip(f['params'],args)};calls=[]
        for op in b['ops']:
            k=op['op'];vs=[env[x] for x in op['args']]
            if k=='const':v=bv(op['attrs']['value'])
            elif k=='call':
                j=byname[op['attrs']['function']];calls.append((j,vs));v=semantic(j,vs)[0]
            else:v={'int.add.wrap':lambda a,b:a+b,'int.sub.wrap':lambda a,b:a-b,'int.mul.wrap':lambda a,b:a*b}[k](*vs)
            env[op['out'][0]['name']]=v
        return env[b['term']['values'][0]],calls
    def prove_function(fi):
        if fi in proved:return
        assert fi not in active;active.add(fi);f=fs[fi];n=f['name'];lo,hi=ranges[fi];regs=[z3.BitVec(n+'_incoming_'+str(i),64) for i in range(31)];incoming=list(regs);expected,expected_calls=semantic(fi,regs[:len(f['params'])]);stack={};saved=set();frame=0;calls=0;obligations=0;sp_seen=False;restored=False;call_targets=[]
        for pc in range(lo,hi,4):
            w=words[pc//4];dst=w&31;src=(w>>5)&31;m=(w>>16)&31
            if w&0xffc003ff==0xd10003ff:
                assert pc==lo and not sp_seen and frame==0;frame=(w>>10)&4095;assert 0<frame<=80 and frame%16==0;sp_seen=True
            elif w&0xffc003ff==0x910003ff:
                assert frame and not restored and (w>>10)&4095==frame;frame=0;restored=True
            elif w&0xffc003e0 in (0xf90003e0,0xf94003e0):
                slot=(w>>10)&4095;assert frame and (slot+1)*8<=frame and dst in (*range(19,27),30)
                if w&0xffc003e0==0xf90003e0:
                    assert slot not in stack and calls==0;stack[slot]=regs[dst];saved.add(dst)
                else:
                    assert slot in stack;regs[dst]=stack[slot]
            elif w&0xffe0ffe0==0xaa0003e0:
                assert m<31 and dst in (*range(4),*range(9,13),*range(19,27));regs[dst]=regs[m]
            elif w&0xff800000 in (0xd2800000,0xf2800000):
                assert dst in (*range(9,13),*range(19,27));imm=(w>>5)&65535;shift=16*((w>>21)&3)
                if w&0xff800000==0xd2800000:regs[dst]=bv(imm<<shift)
                else:regs[dst]=(regs[dst]&bv(((1<<64)-1)^(65535<<shift)))|bv(imm<<shift)
            elif w&0xffe0fc00 in (0x8b000000,0xcb000000,0x9b007c00):
                assert src<31 and m<31 and dst in (*range(9,13),*range(19,27));regs[dst]={0x8b000000:lambda a,b:a+b,0xcb000000:lambda a,b:a-b,0x9b007c00:lambda a,b:a*b}[w&0xffe0fc00](regs[src],regs[m])
            elif w>>26==0b100101:
                assert frame and 30 in saved and calls<len(expected_calls);target=pc+4*signed(w&0x3ffffff,26)
                if target not in byoff or byoff[target]!=expected_calls[calls][0]:raise ValueError('actual direct call target mismatch')
                j=byoff[target];prove_function(j);arg_expect=expected_calls[calls][1];args=regs[:len(arg_expect)]
                for a,b in zip(args,arg_expect):check(a,b);obligations+=1
                value,_=semantic(j,args);call_targets.append({'actual_pc':pc,'actual_target':target,'callee':fs[j]['name'],'proven_callee':True,'actual_arguments':len(args)});calls+=1
                for i in range(18):regs[i]=z3.BitVec(n+'_call_clobber_'+str(calls)+'_'+str(i),64)
                regs[0]=value;regs[30]=bv(pc+4)
            elif w==0xd65f03c0:
                assert pc+4==hi and frame==0 and (not sp_seen or restored) and calls==len(expected_calls)
                check(regs[0],expected);obligations+=1
                for i in range(18,31):check(regs[i],incoming[i]);obligations+=1
            else:raise ValueError('unknown supplied compact instruction '+hex(w))
        active.remove(fi);r={'function':n,'actual_start':lo,'actual_end':hi,'actual_words':(hi-lo)//4,'actual_saved_registers':sorted(saved),'actual_stack_slots':sorted(stack),'actual_call_targets':call_targets,'all_input_UNSAT':obligations};proved[fi]=r;records.append(r)
    for fi in range(len(fs)):prove_function(fi)
    assert sum(r['actual_words'] for r in records)==len(words)
    return {'actual_text_sha256':sha(text),'core_sha256':core.sha256,'actual_complete_function_ranges':sorted(records,key=lambda r:r['actual_start']),'all_input_UNSAT':sum(r['all_input_UNSAT'] for r in records),'all_actual_direct_calls_bound':True,'all_callee_saved_and_x18_lr_sp_restored':True,'no_target_execution':True}
def main():
    p=argparse.ArgumentParser();p.add_argument('actual',type=Path);p.add_argument('output',type=Path);a=p.parse_args();r=[]
    for f in fixtures():
        b=(a.actual/f['name']/'actual.text').read_bytes();r.append({'fixture':f['name'],**prove(f['document'],b)})
    a.output.write_text(json.dumps({'actual_objects':r,'target_execution':False},indent=2,sort_keys=True)+'\n')
if __name__=='__main__':main()
