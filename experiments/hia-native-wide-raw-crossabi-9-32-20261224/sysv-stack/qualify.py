from pathlib import Path
import base64,gzip,ctypes,hashlib,json,struct,subprocess,sys,random,itertools
import z3
CORE,D,PRIOR,MS,ELF=map(Path,sys.argv[1:6]);sys.path.insert(0,str(CORE.resolve()));sys.path.insert(0,str(D.resolve().parent))
from source_join import join
from decoder import expected
from oracle import ordinary_descriptor
from machine_decode import decode
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program import verify_program
from hepta.hia_program_native import emit_program_machine
from hepta.hia_machine_elf import _reference_write_elf_object
sha=lambda b:hashlib.sha256(b).hexdigest();M=(1<<64)-1
p=assemble_program((D/'sysv_wide_stack.hepta').read_bytes());assert emit_program_machine(p).object_bytes==(D/'planner.o').read_bytes()
c=assemble_program((ELF/'elf_alias.hepta').read_bytes());assert emit_program_machine(c).object_bytes==(ELF/'container.o').read_bytes()
lib=ctypes.CDLL(str((D/'planner.so').resolve()));clib=ctypes.CDLL(str((ELF/'container.so').resolve()));f={}
for name,n,owner in [('row_word',7,lib),('frontier',4,lib),('frame_size',1,lib),('emit_part',6,lib),('container_byte',5,clib),('offset_step',3,clib),('str_step',3,clib),('symbol_byte',6,clib),('name_emit',3,clib)]:
 fn=getattr(owner,name);fn.argtypes=[ctypes.c_uint64]*n;fn.restype=ctypes.c_uint64;f[name]=fn
queries={n:0 for n in f}
def ask(name,*args):queries[name]+=1;return f[name](*args)
actual_sources,fixtures,refusals,source_pin=join(PRIOR);prior_ms={r['source']:r for r in json.loads((MS/'REPORT.json').read_bytes())['actual_cases']};assert len(actual_sources)==len(prior_ms)==57;report={'actual_pressure_refusals':refusals}
vals=[z3.BitVec('a'+str(i),64) for i in range(4)];data=[];stack_accesses=0
for i,(name,row) in enumerate(actual_sources.items()):
 native=row['native_rows'];n=row['header']&63;ret=row['header']>>6;assert len(native)==n
 core=assemble_program(bytes.fromhex(fixtures[name+'.hepta']));assert core.sha256==row['core_sha256'] and core.canonical_bytes==bytes.fromhex(fixtures[name+'.core.json']);desc,ops,ordinary_ret=ordinary_descriptor(core);assert desc==native and ordinary_ret==ret
 after=1<<ret;live={}
 for k in reversed(range(n)):
  before=ask('frontier',n,k+1,native[k],after);live[k]=(before,after);assert before!=M;after=before
 assert [{'slot':k+1,'row':native[k],'after':live[k][1],'before':live[k][0]} for k in reversed(range(n))]==row['actual_backward_trace']
 frame=ask('frame_size',n);assert frame==((n+5)//2)*16 and frame>=8*(n+4)
 code=b'';parts=[]
 for slot in range(n+2):
  w=native[slot-1] if 1<=slot<=n else 0;m=live[slot-1][1] if 1<=slot<=n else 0
  length=ask('emit_part',n,ret,slot,w,m,0);assert length in (0,16,27,28,39,47)
  b=bytes(ask('emit_part',n,ret,slot,w,m,q) for q in range(1,length+1));assert ask('emit_part',n,ret,slot,w,m,length+1)==0xffffffff
  parts.append({'slot':slot,'native_row':w,'live_after':m,'code_hex':b.hex()});code+=b
 actual,count=decode(code,vals,frame);stack_accesses+=count;solver=z3.Solver();solver.set(timeout=10000);solver.add(actual!=expected(ops,ret,vals));assert solver.check()==z3.unsat,name
 ms=bytes.fromhex(prior_ms[name]['actual_code_hex']);assert code[:7]==ms[:7] and code[39:]==ms[39:] and len(code)==len(ms) and code[7:39]!=ms[7:39]
 data.append({'source':name,'symbol':f'sysv_conditional_{i}','actual_ordinary_core':core.sha256,'actual_code_hex':code.hex(),'proof_sha256':sha(solver.to_smt2().encode()),'rows':ops,'ret':ret,'frame':frame,'actual_stack_accesses':count,'native_parts':parts,'same_ms_body_after_parameter_stores':True})
assert len(data)==57 and sum(r['source'].startswith('pressure') for r in data)==10 and ask('frame_size',33)==0 and ask('frame_size',8)==0
# Native detached ELF byte/geometry profile, no aliases for this variant.
whole_text=sum(len(bytes.fromhex(r['actual_code_hex'])) for r in data)
assert whole_text>16384 and ask('container_byte',whole_text,len(data),1+sum(len(r['symbol'])+1 for r in data),16,0)==M
modules=[];exports={}
for index,start in enumerate(range(0,len(data),20)):
 part=data[start:start+20]
 text=bytearray();symbols=[]
 for r in part:
  code=bytes.fromhex(r['actual_code_hex']);off=len(text);end=ask('offset_step',16384,off,len(code));text+=code;assert end==len(text);symbols.append({'name':r['symbol'],'offset':off,'size':len(code),'global':True})
 symbols.sort(key=lambda r:r['name'].encode());N=len(symbols);T=len(text);L=1+sum(len(r['name'])+1 for r in symbols);strings=bytearray(1);nameoffs=[]
 assert T<=16384
 for r in symbols:
  nm=r['name'].encode();nameoffs.append(len(strings));end=ask('str_step',L,len(strings),len(nm))
  for i,b in enumerate(nm):strings.append(ask('name_emit',len(nm),i,b))
  strings.append(ask('name_emit',len(nm),len(nm),256));assert end==len(strings)
 length=ask('container_byte',T,N,L,16,0);out=bytearray()
 for i in range(1,length+1):
  v=ask('container_byte',T,N,L,16,i);tag=v>>32
  if tag==0:b=v
  elif tag==1:b=text[v&0xffffffff]
  elif tag==2:
   idx=(v>>16)&65535;q=v&65535;r=symbols[idx];ctrl=N|(idx<<10)|(L<<20);b=ask('symbol_byte',ctrl,T,r['offset'],r['size'],nameoffs[idx],q)
  elif tag==3:b=strings[v&0xffffffff]
  else:raise AssertionError(tag)
  assert b<=255;out.append(b)
 assert ask('container_byte',T,N,L,16,length+1)==M
 obj=bytes(out);assert obj==_reference_write_elf_object(bytes(text),symbols,[],text_alignment=16)
 op=D/f'sysv_stack_{index}.o';sp=D/f'sysv_stack_{index}.so';op.write_bytes(obj);subprocess.run(['cc','-shared','-o',str(sp),str(op)],check=True)
 dll=ctypes.CDLL(str(sp.resolve()))
 for r in part:exports[r['symbol']]=getattr(dll,r['symbol'])
 modules.append({'functions':N,'text_bytes':T,'native_elf_sha256':sha(obj),'linked_dso_sha256':sha(sp.read_bytes())})
obs=ctypes.CDLL(str((D/'observer.so').resolve())).check_entry;obs.argtypes=[ctypes.c_void_p]+[ctypes.c_uint64]*4+[ctypes.POINTER(ctypes.c_uint64)];obs.restype=ctypes.c_uint32
calls=0;digest=hashlib.sha256();rng=random.Random(202612242014)
for row in data:
 code=bytes.fromhex(row['actual_code_hex']);ptr=ctypes.cast(exports[row['symbol']],ctypes.c_void_p).value;assert ctypes.string_at(ptr,len(code))==code
 values=[(a,b,0x123456789abcdef0,M) for a,b in itertools.product((0,1,2,1<<63,M),repeat=2)]+[tuple(rng.getrandbits(64) for _ in range(4)) for _ in range(487)]
 for v in values:
  got=ctypes.c_uint64();ok=obs(ptr,*v,ctypes.byref(got));want=expected(row['rows'],row['ret'],v)&M;assert ok==1 and got.value==want;calls+=1;digest.update(struct.pack('<5Q',*v,want))
 assert ctypes.string_at(ptr,len(code))==code
out={'schema':'hepta.audit.detached-sysv-x64-conditional-stack-9-32.v1','actual_source_core':p.sha256,'actual_native_planner_object_sha256':sha((D/'planner.o').read_bytes()),'actual_native_elf_container_core':c.sha256,'actual_native_elf_modules':modules,'original_single_object_text_bound_refused':whole_text,'explicit_separate_object_count':len(modules),'exact_prior_source_receipt_sha256':sha((PRIOR/'output/report.json').read_bytes()),'exact_ms_stack_receipt_sha256':sha((MS/'REPORT.json').read_bytes()),'actual_source_rows':57,'exact_native_source_join':source_pin,'actual_direct_all_input_unsat':len(data),'actual_explicit_pressure_graphs':10,'actual_full9_pressure_graphs':5,'actual_stack_accesses':stack_accesses,'actual_native_queries':queries,'actual_abi_calls':calls,'actual_abi_digest':digest.hexdigest(),'native_body_identical_after_abi_param_stores':57,'scope':'separate explicit SysV pure frame alternative for 9–32 exact ordinary graphs, native HIA machine bytes and ELF object, independent full proof and actual SysV ABI result/callee-GPR/SP; not automatic fallback/default or raw source parser qualification','actual_cases':data}
(D/'REPORT.json').write_text(json.dumps(out,sort_keys=True,indent=2)+'\n');print({k:v for k,v in out.items() if k!='actual_cases'})
