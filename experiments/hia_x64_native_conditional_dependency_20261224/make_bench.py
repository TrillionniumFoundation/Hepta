from pathlib import Path
import json,sys,random,struct,hashlib,itertools
D,BASE=map(Path,sys.argv[1:3]);new=json.loads((D/'actual.json').read_bytes());old=json.loads((BASE/'actual.json').read_bytes());before={r['name']:r for r in old['actual_cases']};indexes={r['name']:i for i,r in enumerate(old['actual_cases'])}
rng=random.Random(202612241810);selected=[]
for pred in (lambda r:len(r['ops'])==1 and r['ops'][0][0]>=7,lambda r:len(r['ops'])==1 and r['ops'][0][0]<=6,lambda r:len(r['ops'])==2,lambda r:len(r['ops'])==3):selected+=rng.sample([r for r in new['actual_cases'] if pred(r)],12)
cpp=['#include <cstdint>'];rust=['#![allow(unused_variables,unused_parens)]']
def cexpr(op,a,b,c,d):
 if op<=6:return '('+a+{1:'+',2:'-',3:'*',4:'&',5:'|',6:'^'}[op]+b+')'
 return '('+(''+a+'<'+b if op==7 else '(int64_t)'+a+'<(int64_t)'+b)+'?'+c+':'+d+')'
def rexpr(op,a,b,c,d):
 if op<4:return a+{1:'.wrapping_add(',2:'.wrapping_sub(',3:'.wrapping_mul('}[op]+b+')'
 if op<=6:return '('+a+{4:'&',5:'|',6:'^'}[op]+b+')'
 return 'if '+(a+'<'+b if op==7 else '('+a+' as i64)<('+b+' as i64)')+' { '+c+' } else { '+d+' }'
mask=(1<<64)-1
def expect(rows,ret,values):
 v=list(values);signed=lambda x:x if x<1<<63 else x-(1<<64)
 for op,a,b,c,d in rows:
  u,w=v[a],v[b]
  if op<=6:r={1:u+w,2:u-w,3:u*w,4:u&w,5:u|w,6:u^w}[op]
  else:r=v[c] if (u<w if op==7 else signed(u)<signed(w)) else v[d]
  v.append(r&mask)
 return v[ret]
rows=[]
for r in selected:
 name=r['name'];ops=r['ops'];ret=r['result'];names=['a','b','c','d']+['v'+str(i) for i in range(len(ops))]
 cpp.append('extern "C" uint64_t '+name+'(uint64_t a,uint64_t b,uint64_t c,uint64_t d){');rust.append('#[no_mangle] pub extern "C" fn '+name+'(a:u64,b:u64,c:u64,d:u64)->u64{')
 for i,(op,a,b,c,d) in enumerate(ops):
  cpp.append('uint64_t '+names[i+4]+'='+cexpr(op,names[a],names[b],names[c],names[d])+';');rust.append('let '+names[i+4]+'='+rexpr(op,names[a],names[b],names[c],names[d])+';')
 cpp.append('return '+names[ret]+';}');rust.append(names[ret]+'}')
 vals=[(a,b,0x123456789abcdef0,mask) for a,b in itertools.product((0,1,2,1<<63,mask),repeat=2)]+[tuple(rng.getrandbits(64) for _ in range(4)) for _ in range(39)]
 expected=b''.join(struct.pack('<5Q',*v,expect(ops,ret,v)) for v in vals)
 oldcode=bytes.fromhex(before[name]['code_hex']);newcode=bytes.fromhex(r['code_hex']);assert len(oldcode)<=64 and len(newcode)<=64
 rows.append(name.encode().ljust(16,b'\0')+struct.pack('<5Q',indexes[name]//96,len(oldcode),len(newcode),len(vals),len(ops))+oldcode+newcode+expected)
(D/'reference.cpp').write_text('\n'.join(cpp)+'\n');(D/'reference.rs').write_text('\n'.join(rust)+'\n');(D/'bench.bin').write_bytes(b'HIADAGB1'+struct.pack('<Q',len(rows))+b''.join(rows))
(D/'bench-fixture.json').write_text(json.dumps({'cases':len(rows),'fixture_sha256':hashlib.sha256((D/'bench.bin').read_bytes()).hexdigest(),'selection':[r['name'] for r in selected]},sort_keys=True,indent=2)+'\n')
