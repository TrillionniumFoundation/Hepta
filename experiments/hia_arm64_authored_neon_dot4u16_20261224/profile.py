"""Exact ordinary raw-u64 4×u16 unsigned widened dot product Core."""
import itertools,random,struct,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(ROOT))
from hepta.hia_program import verify_program
from tools.qualify_hia_program import function,block,operation,ret,constant
MAGIC=int.from_bytes(b'HNDOT401','little');M=65535;M64=(1<<64)-1;MAX_DOT=4*M*M
if not __debug__:raise RuntimeError('strict source admission needs assertions')
def document():
    n='hia_neon_dot4u16';params=[('a','u64'),('b','u64')];ops=[]
    def cast(a,o,t):return operation('int.cast',[a],[(o,t)],mode='wrap')
    def ar(k,args,o,t):return operation(k,args,[(o,t)])
    for i in range(4):
        if i:ops.append(constant('k'+str(i),'u64',16*i))
        for x in ('a','b'):
            v=x
            if i:v=x+'shift'+str(i);ops.append(ar('int.shr.checked',[x,'k'+str(i)],v,'u64'))
            lane=x+'lane'+str(i);wide=x+'wide'+str(i);ops += [cast(v,lane,'u16'),cast(lane,wide,'u32')]
        prod='product'+str(i);ops += [ar('int.mul.wrap',['awide'+str(i),'bwide'+str(i)],prod,'u32'),cast(prod,'p'+str(i),'u64')]
    ops += [ar('int.add.wrap',['p0','p1'],'s01','u64'),ar('int.add.wrap',['s01','p2'],'s012','u64'),ar('int.add.wrap',['s012','p3'],'r','u64')]
    f=function(n,params,['u64'],['trap'],[block('entry',params,ops,ret('r'))]);return {'schema':'hepta.hia.program.v8','module':n+'_core','functions':[f],'exports':[n]}
def admit(doc):
    c=verify_program(doc);expected=verify_program(document());assert c.canonical_bytes==expected.canonical_bytes and c.as_dict()['functions'][0]['effects']==['trap'];return c,struct.pack('<9Q',MAGIC,1,16,4,1,*struct.unpack('<4Q',bytes.fromhex(c.sha256)))
def result(a,b):return sum(((a>>(16*i))&M)*((b>>(16*i))&M) for i in range(4))
def fixtures():
    vals=(0,M64,0xffff0000ffff0000,0x0000ffff0000ffff,0x0001000100010001,0x80007fff80007fff,0x7fff80007fff8000,0xbeef0123dead4567);pairs=list(itertools.product(vals,repeat=2));rng=random.Random(0xd04a64);pairs += [(rng.getrandbits(64),rng.getrandbits(64)) for _ in range(32)];d=document();return [{'name':d['exports'][0],'type':'u64','document':d,'cases':[{'arguments':[a,b],'expected':result(a,b)} for a,b in pairs]}]
