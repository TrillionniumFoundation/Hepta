from pathlib import Path
import json,sys,random,struct,hashlib
D,BASE=map(Path,sys.argv[1:3]);new=json.loads((D/'actual.json').read_bytes());old={r['name']:r for r in json.loads((BASE/'actual.json').read_bytes())['actual_graphs']}
rng=random.Random(202612241741);selected=[]
for n in (1,4,5,8,12,16,24,32):
 pool=[r for r in [r for r in new['actual_cases'] if r['name'] in old] if len(r['ops'])==n];selected+=rng.sample(pool,6)
cpp=['#include <cstdint>'];rust=['#![allow(unused_variables)]']
def cexpr(op,a,b):return '('+a+{1:'+',2:'-',3:'*',4:'&',5:'|',6:'^'}[op]+b+')'
def rexpr(op,a,b):return a+{1:'.wrapping_add(',2:'.wrapping_sub(',3:'.wrapping_mul('}[op]+b+')' if op<4 else '('+a+{4:'&',5:'|',6:'^'}[op]+b+')'
mask=(1<<64)-1
def expect(ops,ret,a,b):
 v=[a,b]
 for op,x,y in ops:
  u,w=v[x],v[y];v.append({1:u+w,2:u-w,3:u*w,4:u&w,5:u|w,6:u^w}[op]&mask)
 return v[ret]
rows=[]
for r in selected:
 name=r['name'];ops=r['ops'];ret=r['result'];names=['a','b']+['v'+str(i) for i in range(len(ops))]
 cpp.append('extern "C" uint64_t '+name+'(uint64_t a,uint64_t b){')
 rust.append('#[no_mangle] pub extern "C" fn '+name+'(a:u64,b:u64)->u64{')
 for i,(op,a,b) in enumerate(ops):
  cpp.append('uint64_t '+names[i+2]+'='+cexpr(op,names[a],names[b])+';')
  rust.append('let '+names[i+2]+'='+rexpr(op,names[a],names[b])+';')
 cpp.append('return '+names[ret]+';}');rust.append(names[ret]+'}')
 vals=[(x,y) for x in (0,1,2,1<<63,mask) for y in (0,1,2,1<<63,mask)]+[(rng.getrandbits(64),rng.getrandbits(64)) for _ in range(39)]
 expected=b''.join(struct.pack('<QQQ',a,b,expect(ops,ret,a,b)) for a,b in vals)
 n=int(name.split('_')[-1]);oldcode=bytes.fromhex(old[r['name']]['variants']['pruned']['hex']);newcode=bytes.fromhex(r['machine_hex']);assert len(oldcode)<=1024 and len(newcode)<=1024
 rows.append(name.encode().ljust(16,b'\0')+struct.pack('<5Q',n*2//96*96,len(oldcode),len(newcode),len(vals),len(ops))+oldcode+newcode+expected)
(D/'reference.cpp').write_text('\n'.join(cpp)+'\n');(D/'reference.rs').write_text('\n'.join(rust)+'\n')
(D/'bench.bin').write_bytes(b'HIAREGB1'+struct.pack('<Q',len(rows))+b''.join(rows))
(D/'bench-fixture.json').write_text(json.dumps({'cases':len(rows),'fixture_sha256':hashlib.sha256((D/'bench.bin').read_bytes()).hexdigest(),'selection':[r['name'] for r in selected]},sort_keys=True,indent=2)+'\n')
