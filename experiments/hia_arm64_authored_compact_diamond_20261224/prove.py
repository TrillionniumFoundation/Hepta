"""Independent supplied actual branch decoding against both original Core paths."""
import argparse,hashlib,json,struct
from pathlib import Path
import z3
from profile import admit,fixtures
sha=lambda b:hashlib.sha256(b).hexdigest()
def bv(x):return z3.BitVecVal(x,64)
def signed(v,w):return v-(1<<w) if v&(1<<(w-1)) else v
def check(a,b,guard=True):
    s=z3.Solver();s.set(timeout=5000);s.add(guard,a!=b);v=s.check()
    if v!=z3.unsat:raise ValueError('actual compact diamond proof '+str(v))
def prove(doc,text):
    core,_=admit(doc);f=core.as_dict()['functions'][0];blocks={b['id']:b for b in f['blocks']};args=[z3.BitVec('a',64),z3.BitVec('b',64)]
    def source(block,values,guard,path):
        b=blocks[block];env={p['name']:v for p,v in zip(b['params'],values)}
        for op in b['ops']:
            k=op['op'];a=[env[n] for n in op['args']]
            if k=='const':r=bv(op['attrs']['value'])
            elif k=='compare.lt':r=z3.ULT(*a)
            else:r={'int.add.wrap':lambda x,y:x+y,'int.sub.wrap':lambda x,y:x-y,'int.mul.wrap':lambda x,y:x*y}[k](*a)
            env[op['out'][0]['name']]=r
        term=b['term'];path=path+[block]
        if term['op']=='ret':return [{'guard':guard,'value':env[term['values'][0]],'path':path}]
        if term['op']=='jump':return source(term['target'],[env[n] for n in term['args']],guard,path)
        cond=env[term['cond']];return source(term['then']['target'],[env[n] for n in term['then']['args']],z3.And(guard,cond),path)+source(term['else']['target'],[env[n] for n in term['else']['args']],z3.And(guard,z3.Not(cond)),path)
    expected=source(f['entry'],args,z3.BoolVal(True),[]);assert len(expected)==2
    assert len(text)==44;words=struct.unpack('<11I',text);initial=[z3.BitVec('incoming_'+str(i),64) for i in range(31)];initial[:2]=args;visited=set()
    def machine(pc,regs,guard,path,cmp=None):
        while len(path)<12:
            assert 0<=pc<len(text) and pc%4==0 and pc not in path;visited.add(pc);path=path+[pc];w=words[pc//4];dst=w&31;src=(w>>5)&31;m=(w>>16)&31
            if w&0xffe0fc1f==0xeb00001f:
                assert src<2 and m<2;cmp=(regs[src],regs[m])
            elif w&0xff000010==0x54000000:
                assert cmp is not None and (w&15) in (2,3);cond=z3.UGE(*cmp) if w&15==2 else z3.ULT(*cmp);dest=pc+4*signed((w>>5)&0x7ffff,19)
                return machine(dest,list(regs),z3.And(guard,cond),path,cmp)+machine(pc+4,list(regs),z3.And(guard,z3.Not(cond)),path,cmp)
            elif w>>26==5:pc+=4*signed(w&0x3ffffff,26);continue
            elif w&0xffe0fc00 in (0x8b000000,0xcb000000,0x9b007c00):
                assert src<4 and m<4 and dst in (0,2);regs[dst]={0x8b000000:lambda a,b:a+b,0xcb000000:lambda a,b:a-b,0x9b007c00:lambda a,b:a*b}[w&0xffe0fc00](regs[src],regs[m])
            elif w&0xff800000 in (0xd2800000,0xf2800000):
                assert dst==3;imm=(w>>5)&65535;j=16*((w>>21)&3)
                if w&0xff800000==0xd2800000:regs[dst]=bv(imm<<j)
                else:regs[dst]=(regs[dst]&bv(((1<<64)-1)^(65535<<j)))|bv(imm<<j)
            elif w==0xd65f03c0:return [{'guard':guard,'value':regs[0],'path':path,'regs':regs}]
            else:raise ValueError('unknown actual diamond instruction '+hex(w))
            pc+=4
        raise ValueError('actual acyclic path bound')
    actual=machine(0,list(initial),z3.BoolVal(True),[]);assert len(actual)==2 and visited==set(range(0,len(text),4));queries=0
    check(z3.Or(*[a['guard'] for a in actual]),z3.BoolVal(True));queries+=1;check(z3.And(*[a['guard'] for a in actual]),z3.BoolVal(False));queries+=1
    reports=[];expected_value=z3.If(expected[0]['guard'],expected[0]['value'],expected[1]['value'])
    for a in actual:
        matches=[]
        for e in expected:
            s=z3.Solver();s.set(timeout=5000);s.add(a['guard']!=e['guard']);v=s.check();assert v in (z3.sat,z3.unsat)
            if v==z3.unsat:matches.append(e)
        assert len(matches)==1;check(a['guard'],matches[0]['guard']);queries+=1;check(a['value'],expected_value,a['guard']);queries+=1
        for i in range(18,31):check(a['regs'][i],initial[i],a['guard']);queries+=1
        reports.append({'actual_pc_path':a['path'],'source_path':matches[0]['path'],'actual_guard_and_return_UNSAT':True,'actual_x18_x19_29_LR_preserved_UNSAT':13})
    return {'core_sha256':core.sha256,'actual_text_sha256':sha(text),'actual_complete_decoded_words':len(words),'actual_paths':reports,'actual_all_input_UNSAT':queries,'actual_complete_branch_partition':True,'actual_no_SP_memory_LR_write':True,'no_target_execution':True}
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('actual',type=Path);p.add_argument('output',type=Path);a=p.parse_args();f=fixtures()[0];a.output.write_text(json.dumps(prove(f['document'],(a.actual/f['name']/'actual.text').read_bytes()),indent=2,sort_keys=True)+'\n')
