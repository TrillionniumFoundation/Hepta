"""Explicit dotprod-dependent ordinary raw-u64 packed 8×u8 dot."""
import itertools,random,struct,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(ROOT))
from hepta.hia_program import verify_program
from tools.qualify_hia_program import function,block,operation,ret,constant
MAGIC=int.from_bytes(b'HNDOT801','little');M=255;M64=(1<<64)-1;MAX_DOT=8*M*M
if not __debug__:raise RuntimeError('strict source admission needs assertions')
def document():
    n='hia_neon_dot8u8';params=[('a','u64'),('b','u64')];ops=[]
    def cast(a,o,t):return operation('int.cast',[a],[(o,t)],mode='wrap')
    def ar(k,args,o,t):return operation(k,args,[(o,t)])
    for i in range(8):
        if i:ops.append(constant('k'+str(i),'u64',8*i))
        for x in ('a','b'):
            v=x
            if i:v=x+'shift'+str(i);ops.append(ar('int.shr.checked',[x,'k'+str(i)],v,'u64'))
            lane=x+'lane'+str(i);wide=x+'wide'+str(i);ops += [cast(v,lane,'u8'),cast(lane,wide,'u32')]
        prod='product'+str(i);ops += [ar('int.mul.wrap',['awide'+str(i),'bwide'+str(i)],prod,'u32')]
    for g in range(2):
        v='product'+str(4*g)
        for i in range(4*g+1,4*g+4):out='s'+str(i);ops.append(ar('int.add.wrap',[v,'product'+str(i)],out,'u32'));v=out
        ops.append(cast(v,'wide'+str(g),'u64'))
    ops.append(ar('int.add.wrap',['wide0','wide1'],'r','u64'))
    f=function(n,params,['u64'],['trap'],[block('entry',params,ops,ret('r'))]);return {'schema':'hepta.hia.program.v8','module':n+'_core','functions':[f],'exports':[n]}
def admit(doc):
    c=verify_program(doc);expected=verify_program(document());assert c.canonical_bytes==expected.canonical_bytes and c.as_dict()['functions'][0]['effects']==['trap'];return c,struct.pack('<9Q',MAGIC,1,8,8,1,*struct.unpack('<4Q',bytes.fromhex(c.sha256)))
def result(a,b):return sum(((a>>(8*i))&M)*((b>>(8*i))&M) for i in range(8))
def fixtures():
    vals=(0,M64,0xff00ff00ff00ff00,0x00ff00ff00ff00ff,0x0101010101010101,0x807f807f807f807f,0x7f807f807f807f80,0xbeef0123dead4567);pairs=list(itertools.product(vals,repeat=2));rng=random.Random(0xd08a64);pairs += [(rng.getrandbits(64),rng.getrandbits(64)) for _ in range(32)];d=document();return [{'name':d['exports'][0],'type':'u64','document':d,'cases':[{'arguments':[a,b],'expected':result(a,b)} for a,b in pairs]}]
