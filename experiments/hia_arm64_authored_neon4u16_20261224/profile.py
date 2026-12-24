"""Explicit ordinary raw-u64 scalar semantics: four independent u16 lanes."""
import itertools,random,struct,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(ROOT))
from hepta.hia_program import verify_program
from tools.qualify_hia_program import function,block,operation,ret,constant
MAGIC=int.from_bytes(b'HNEON401','little');OPS={'mul':1,'uqadd':2};M=65535;M64=(1<<64)-1
if not __debug__:raise RuntimeError('strict profile needs assertions')
def document(op):
    assert op in OPS;n='hia_neon_'+op+'4u16';params=[('a','u64'),('b','u64')];ops=[]
    def cast(a,o,t):return operation('int.cast',[a],[(o,t)],mode='wrap')
    def ar(k,args,o,t):return operation(k,args,[(o,t)])
    if op=='uqadd':ops.append(constant('limit','u32',M))
    for i in range(4):
        if i:ops.append(constant('k'+str(i),'u64',16*i))
        for x in ('a','b'):
            v=x
            if i:
                v=x+'shift'+str(i);ops.append(ar('int.shr.checked',[x,'k'+str(i)],v,'u64'))
            ops.append(cast(v,x+'lane'+str(i),'u16'))
        l='alane'+str(i);r='blane'+str(i);result='lane'+str(i)
        if op=='mul':ops.append(ar('int.mul.wrap',[l,r],result,'u16'))
        else:
            la='aw'+str(i);rb='bw'+str(i);summed='sum'+str(i);overflow='overflow'+str(i);clamped='clamp'+str(i)
            ops += [cast(l,la,'u32'),cast(r,rb,'u32'),ar('int.add.wrap',[la,rb],summed,'u32'),ar('compare.lt',['limit',summed],overflow,'bool'),ar('select',[overflow,'limit',summed],clamped,'u32'),cast(clamped,result,'u16')]
        wide='wide'+str(i);ops.append(cast(result,wide,'u64'))
        if i:ops.append(ar('int.shl.checked',[wide,'k'+str(i)],'packed'+str(i),'u64'))
    ops += [ar('bit.or',['wide0','packed1'],'p01','u64'),ar('bit.or',['p01','packed2'],'p012','u64'),ar('bit.or',['p012','packed3'],'r','u64')]
    f=function(n,params,['u64'],['trap'],[block('entry',params,ops,ret('r'))]);return {'schema':'hepta.hia.program.v8','module':n+'_core','functions':[f],'exports':[n]}
def admit(doc):
    core=verify_program(doc);matches=[]
    for op,code in OPS.items():
        c=verify_program(document(op))
        if core.canonical_bytes==c.canonical_bytes:matches.append((op,code))
    assert len(matches)==1 and core.as_dict()['functions'][0]['effects']==['trap'];_,code=matches[0];wire=struct.pack('<9Q',MAGIC,1,16,4,code,*struct.unpack('<4Q',bytes.fromhex(core.sha256)));return core,wire
def result(op,a,b):
    result=0
    for i in range(4):
        x=(a>>(16*i))&M;y=(b>>(16*i))&M;v=(x*y)&M if op=='mul' else min(M,x+y);result|=v<<(16*i)
    return result
def saturated(a,b):return any(((a>>(16*i))&M)+((b>>(16*i))&M)>M for i in range(4))
def fixtures():
    vals=(0,M64,0xffff0000ffff0000,0x0000ffff0000ffff,0x0001000100010001,0x80007fff80007fff,0x7fff80007fff8000,0xbeef0123dead4567);pairs=list(itertools.product(vals,repeat=2));rng=random.Random(0x40a64);pairs += [(rng.getrandbits(64),rng.getrandbits(64)) for _ in range(32)];rows=[]
    for op in OPS:
        d=document(op);rows.append({'name':d['exports'][0],'type':'u64','operation':op,'document':d,'cases':[{'arguments':[a,b],'expected':result(op,a,b)} for a,b in pairs]})
    return rows
