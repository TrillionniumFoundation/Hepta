"""Explicit ordinary Core u64 bitpattern semantics, two independent u32 lanes."""
import hashlib,itertools,random,struct,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(ROOT))
from hepta.hia_program import verify_program
from tools.qualify_hia_program import function,block,operation,ret,constant
MAGIC=int.from_bytes(b'HNEON201','little');OPS={'int.add.wrap':1,'int.sub.wrap':2,'bit.and':3,'bit.xor':4};M=(1<<32)-1;M64=(1<<64)-1
if not __debug__:raise RuntimeError('strict profile needs assertions')
def document(op):
    code=OPS[op];n={1:'add',2:'sub',3:'and',4:'xor'}[code];name='hia_neon_'+n+'2u32';p=[('a','u64'),('b','u64')]
    def cast(arg,result,t):return operation('int.cast',[arg],[(result,t)],mode='wrap')
    def ar(op,args,result,t):return operation(op,args,[(result,t)])
    ops=[constant('k','u64',32),cast('a','al','u32'),ar('int.shr.checked',['a','k'],'ah64','u64'),cast('ah64','ah','u32'),cast('b','bl','u32'),ar('int.shr.checked',['b','k'],'bh64','u64'),cast('bh64','bh','u32'),ar(op,['al','bl'],'l','u32'),ar(op,['ah','bh'],'h','u32'),cast('l','lo','u64'),cast('h','hi','u64'),ar('int.shl.checked',['hi','k'],'upper','u64'),ar('bit.or',['lo','upper'],'r','u64')]
    f=function(name,p,['u64'],['trap'],[block('entry',p,ops,ret('r'))]);return {'schema':'hepta.hia.program.v8','module':name+'_core','functions':[f],'exports':[name]}
def admit(doc):
    c=verify_program(doc);d=c.as_dict();f=d['functions'][0];found=[]
    for op,code in OPS.items():
        expected=verify_program(document(op))
        if c.canonical_bytes==expected.canonical_bytes:found.append((op,code))
    assert len(found)==1 and len(d['functions'])==1 and f['effects']==['trap'];op,code=found[0];digest=bytes.fromhex(c.sha256);wire=struct.pack('<9Q',MAGIC,1,32,2,code,*struct.unpack('<4Q',digest));return c,wire
def result(op,a,b):
    fn={'int.add.wrap':lambda x,y:x+y,'int.sub.wrap':lambda x,y:x-y,'bit.and':lambda x,y:x&y,'bit.xor':lambda x,y:x^y}[op];return ((fn(a&M,b&M)&M)|((fn((a>>32)&M,(b>>32)&M)&M)<<32))
def fixtures():
    vals=(0,M64,M,M<<32,0x100000001,0x800000007fffffff,0x7fffffff80000000,0xdeadbeef01234567);pairs=list(itertools.product(vals,repeat=2));rng=random.Random(0x20a64);pairs += [(rng.getrandbits(64),rng.getrandbits(64)) for _ in range(32)];rows=[]
    for op in OPS:
        d=document(op);rows.append({'name':d['exports'][0],'type':'u64','document':d,'operation':op,'cases':[{'arguments':[a,b],'expected':result(op,a,b)} for a,b in pairs]})
    return rows
