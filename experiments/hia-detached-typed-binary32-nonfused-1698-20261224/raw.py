"""Original pure FMA plus six explicit nonfused binary32 specialization helpers."""
import hashlib,subprocess
FMA='28e3fa7c5eff5a51c92629bb015230b3c005c715';PREFIX='experiments/hia-binary32-packed-fma-pure-1549-20261224/'
FMA_HASH='1cce78bdfb6e514ac3fa03cdc86e444f5d3b008e5570ade61824103db0ad61a6';FMA_CORE_HASH='a521e211b3887ee0a5235151ec79d4448e5daba27cf9c68db0888440da215542'
MASK=0xffffffff;SIGN=1<<31;ONE=0x3f800000
OPS=('add','sub','mul')
def sha(b):return hashlib.sha256(b).hexdigest()
def git(core,*args):return subprocess.check_output(['git','-C',str(core),*args])
def require(x,y):
 if not x:raise ValueError(y)
def construct(core):
 from hepta.hia_agent_assembly import assemble_program
 src=git(core,'show',FMA+':'+PREFIX+'binary32_packed_fma.hepta');require(sha(src)==FMA_HASH,'exact prior pure FMA');old=assemble_program(src);require(sha(old.canonical_bytes)==FMA_CORE_HASH,'exact prior FMA canonical');lines=src.decode().splitlines();exports=[]
 for packed in (False,True):
  prefix='packed_binary32_' if packed else 'binary32_';fma='packed_binary32_fma' if packed else 'fma32';one=ONE|(ONE<<32) if packed else ONE;sign=SIGN|(SIGN<<32) if packed else SIGN
  for op in OPS:
   name=prefix+op+'_bits';exports.append(name);lines+=['fn '+name+'(a:u64,b:u64) -> (u64) effects(trap) entry(start)','block start(a:u64,b:u64)']
   x,y='a','b'
   if not packed:lines+=['  mask:u64 = const() {"value":4294967295}','  x:u64 = bit.and(a,mask)','  y:u64 = bit.and(b,mask)'];x,y='x','y'
   if op=='add':lines += [f'  one:u64 = const() {{"value":{one}}}'];args=f'{x},one,{y}'
   elif op=='sub':lines += [f'  one:u64 = const() {{"value":{one}}}',f'  sign:u64 = const() {{"value":{sign}}}',f'  flipped:u64 = bit.xor({y},sign)'];args=f'{x},one,flipped'
   else:lines += [f'  sign:u64 = const() {{"value":{sign}}}',f'  both:u64 = bit.xor({x},{y})','  z:u64 = bit.and(both,sign)'];args=f'{x},{y},z'
   lines += [f'  r:u64 = call({args}) {{"function":"{fma}"}}','  ret(r)','end']
 lines[1]='exports('+','.join(exports)+')';out=('\n'.join(lines)+'\n').encode();checked=assemble_program(out);before={f['name']:f for f in old.as_dict()['functions']};after={f['name']:f for f in checked.as_dict()['functions']};require(len(before)==10 and all(after.get(k)==v for k,v in before.items()) and set(after)-set(before)==set(exports),'exact prior FMA canonical identity');return out,checked
