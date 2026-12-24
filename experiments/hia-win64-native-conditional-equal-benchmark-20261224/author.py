from pathlib import Path
import sys,json,hashlib
report,out=map(Path,sys.argv[1:3]);d=json.loads(report.read_bytes());rows=d['actual_cases'];assert len(rows)==373 and d['actual_all_input_refinement_unsat']==373
C=['#include <stdint.h>'];R=['#![allow(unused_variables)]']
for i,x in enumerate(rows):
 assert x['proof']=='unsat' and x['name']==f'conditional_{i}'
 n=x['name'];c=f'__attribute__((ms_abi,noinline,visibility("default"))) uint64_t {n}(uint64_t a,uint64_t b,uint64_t c,uint64_t d){{\n';r=f'#[unsafe(no_mangle)] #[inline(never)] pub extern "win64" fn {n}(a:u64,b:u64,c:u64,d:u64)->u64{{\n'
 names=['a','b','c','d']
 for j,(op,a,b,e,f) in enumerate(x['ops']):
  v='v'+str(j);a,b,e,f=[names[k] for k in (a,b,e,f)]
  if op<=6:
   sym={1:'+',2:'-',3:'*',4:'&',5:'|',6:'^'}[op]
   vc=f'({a} {sym} {b})';vr=f'{a}.wrapping_'+{1:'add',2:'sub',3:'mul'}[op]+f'({b})' if op<=3 else vc
  else:
   cc=f'{a}<{b}' if op==7 else f'({a}^UINT64_C(0x8000000000000000))<({b}^UINT64_C(0x8000000000000000))'
   rc=f'{a}<{b}' if op==7 else f'({a} as i64)<({b} as i64)'
   vc=f'({cc})?{e}:{f}';vr=f'if {rc} {{ {e} }} else {{ {f} }}'
  c+=f'uint64_t {v}={vc};\n';r+=f'let {v}:u64={vr};\n';names.append(v)
 c+=f'return {names[x["result"]]};\n}}';r+=f'{names[x["result"]]}\n}}';C.append(c);R.append(r)
(out/'baseline.c').write_text('\n'.join(C)+'\n');(out/'baseline.rs').write_text('\n'.join(R)+'\n')
print('author data SHA256',hashlib.sha256(report.read_bytes()).hexdigest())
