from pathlib import Path
import json,sys,random,struct,hashlib
D,BASE=map(Path,sys.argv[1:3]);new=json.loads((D/'actual.json').read_bytes());old=json.loads((BASE/'actual.json').read_bytes());before={r['name']:r for r in old['actual_cases']};indexes={r['name']:i for i,r in enumerate(old['actual_cases'])}
rng=random.Random(202612241758);selected=[]
for mode in (0,1,2,3):selected+=rng.sample([r for r in new['actual_cases'] if r['name'] in before and r['mode']==mode],12)
cpp=['#include <cstdint>'];rust=['#![allow(unused_variables,unused_parens)]']
def cexpr(op,a,b):return '('+a+{1:'+',2:'-',3:'*',4:'&',5:'|',6:'^'}[op]+b+')'
def rexpr(op,a,b):return a+{1:'.wrapping_add(',2:'.wrapping_sub(',3:'.wrapping_mul('}[op]+b+')' if op<4 else '('+a+{4:'&',5:'|',6:'^'}[op]+b+')'
mask=(1<<64)-1
def expect(ops,ret,mode,x,y,a,b):
 v=[x if mode&1 else a,y if mode&2 else b]
 for op,i,j in ops:
  u,w=v[i],v[j];v.append({1:u+w,2:u-w,3:u*w,4:u&w,5:u|w,6:u^w}[op]&mask)
 return v[ret]
rows=[]
for r in selected:
 name=r['name'];d=r['desc'];n=d&7;ret=(d>>3)&7;ops=[((d>>(6+9*i))&7,(d>>(9+9*i))&7,(d>>(12+9*i))&7) for i in range(n)];mode=r['mode'];x=r['literal_a'];y=r['literal_b']
 names=['a','b']+['v'+str(i) for i in range(len(ops))]
 cpp.append('extern "C" uint64_t '+name+'(uint64_t a,uint64_t b){');rust.append('#[no_mangle] pub extern "C" fn '+name+'(a:u64,b:u64)->u64{')
 for i,v in enumerate((x,y)):
  if mode&(1<<i):names[i]='literal'+str(i);cpp.append('uint64_t '+names[i]+'='+str(v)+'ULL;');rust.append('let '+names[i]+'='+str(v)+'u64;')
 for i,(op,a,b) in enumerate(ops):
  cpp.append('uint64_t '+names[i+2]+'='+cexpr(op,names[a],names[b])+';');rust.append('let '+names[i+2]+'='+rexpr(op,names[a],names[b])+';')
 cpp.append('return '+names[ret]+';}');rust.append(names[ret]+'}')
 vals=[(a,b) for a in (0,1,2,1<<63,mask) for b in (0,1,2,1<<63,mask)]+[(rng.getrandbits(64),rng.getrandbits(64)) for _ in range(39)]
 expected=b''.join(struct.pack('<QQQ',a,b,expect(ops,ret,mode,x,y,a,b)) for a,b in vals)
 oldcode=bytes.fromhex(before[name]['code_hex']);newcode=bytes.fromhex(r['code_hex']);assert len(oldcode)<=64 and len(newcode)<=64
 rows.append(name.encode().ljust(16,b'\0')+struct.pack('<5Q',indexes[name]//96,len(oldcode),len(newcode),len(vals),len(ops))+oldcode+newcode+expected)
(D/'reference.cpp').write_text('\n'.join(cpp)+'\n');(D/'reference.rs').write_text('\n'.join(rust)+'\n')
(D/'bench.bin').write_bytes(b'HIADAGB1'+struct.pack('<Q',len(rows))+b''.join(rows))
(D/'bench-fixture.json').write_text(json.dumps({'cases':len(rows),'fixture_sha256':hashlib.sha256((D/'bench.bin').read_bytes()).hexdigest(),'selection':[r['name'] for r in selected]},sort_keys=True,indent=2)+'\n')
