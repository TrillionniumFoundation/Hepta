"""Exact ordinary raw-u64 packed two-u32 unsigned widening dot modulo-u64."""
import itertools,random,struct,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(ROOT))
from hepta.hia_program import verify_program
from tools.qualify_hia_program import function,block,operation,ret,constant
MAGIC=int.from_bytes(b'HNDOT201','little');M=(1<<32)-1;M64=(1<<64)-1;MAX_EXACT=2*M*M;MAX_RESIDUE=MAX_EXACT&M64
if not __debug__:raise RuntimeError('strict source admission needs assertions')
def document():
    n='hia_neon_dot2u32';params=[('a','u64'),('b','u64')];ops=[]
    def cast(a,o,t):return operation('int.cast',[a],[(o,t)],mode='wrap')
    def ar(k,args,o,t):return operation(k,args,[(o,t)])
    for i in range(2):
        if i:ops.append(constant('k'+str(i),'u64',32*i))
        for x in ('a','b'):
            v=x
            if i:v=x+'shift'+str(i);ops.append(ar('int.shr.checked',[x,'k'+str(i)],v,'u64'))
            lane=x+'lane'+str(i);wide=x+'wide'+str(i);ops += [cast(v,lane,'u32'),cast(lane,wide,'u64')]
        prod='product'+str(i);ops += [ar('int.mul.wrap',['awide'+str(i),'bwide'+str(i)],prod,'u64')]
    ops += [ar('int.add.wrap',['product0','product1'],'r','u64')]
    f=function(n,params,['u64'],['trap'],[block('entry',params,ops,ret('r'))]);return {'schema':'hepta.hia.program.v8','module':n+'_core','functions':[f],'exports':[n]}
def admit(doc):
    c=verify_program(doc);expected=verify_program(document());assert c.canonical_bytes==expected.canonical_bytes and c.as_dict()['functions'][0]['effects']==['trap'];return c,struct.pack('<9Q',MAGIC,1,32,2,1,*struct.unpack('<4Q',bytes.fromhex(c.sha256)))
def exact_result(a,b):return sum(((a>>(32*i))&M)*((b>>(32*i))&M) for i in range(2))
def result(a,b):return exact_result(a,b)&M64
def fixtures():
    vals=(0,M64,0xffffffff00000000,0x00000000ffffffff,0x0000000100000001,0x800000007fffffff,0x7fffffff80000000,0xbeef0123dead4567);pairs=list(itertools.product(vals,repeat=2));rng=random.Random(0xd02a64);pairs += [(rng.getrandbits(64),rng.getrandbits(64)) for _ in range(32)];d=document();return [{'name':d['exports'][0],'type':'u64','document':d,'cases':[{'arguments':[a,b],'expected':result(a,b)} for a,b in pairs]}]
