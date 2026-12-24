from pathlib import Path
import ctypes,hashlib,json,sys,struct,random,itertools,subprocess
import z3
CORE,D,SOURCE,OLD,FRAME,ELF=map(Path,sys.argv[1:7]);sys.path.insert(0,str(CORE.resolve()))
from source_join import join
from decoder import expected
from oracle import ordinary_descriptor
from machine_decode import decode
from coff_reference import reference,inspect_coff,inspect_pe
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program_native import emit_program_machine
from hepta.hia_machine_elf import _reference_write_elf_object
sha=lambda b:hashlib.sha256(b).hexdigest();M=(1<<64)-1
p=assemble_program((D/'dense_stack.hepta').read_bytes());assert emit_program_machine(p).object_bytes==(D/'planner.o').read_bytes()
c=assemble_program((FRAME/'frame_coff.hepta').read_bytes());assert emit_program_machine(c).object_bytes==(FRAME/'container.o').read_bytes()
e=assemble_program((ELF/'elf_alias.hepta').read_bytes());assert emit_program_machine(e).object_bytes==(ELF/'container.o').read_bytes()
lib=ctypes.CDLL(str((D/'planner.so').resolve()));fl=ctypes.CDLL(str((FRAME/'container.so').resolve()));el=ctypes.CDLL(str((ELF/'container.so').resolve()));f={}
for name,n,owner in [('frontier',4,lib),('add_need',4,lib),('dense_frame',2,lib),('emit_frame',4,lib),('emit_param',5,lib),('emit_return',4,lib),('emit_row',6,lib),('frame_coff_byte',4,fl),('frame_check',4,fl),('name_emit',3,fl),('container_byte',5,el),('offset_step',3,el),('str_step',3,el),('symbol_byte',6,el)]:
 fn=getattr(owner,name);fn.argtypes=[ctypes.c_uint64]*n;fn.restype=ctypes.c_uint64;f[name]=fn
queries={n:0 for n in f}
def ask(name,*a):queries[name]+=1;return f[name](*a)
actual,fixtures,refusals,source_pin=join(SOURCE);vals=[z3.BitVec('a'+str(i),64) for i in range(4)]
rows={1:[],2:[]};comparison={}
for abi,folder in [(1,'sysv-stack'),(2,'ms-stack')]:
 previous={x['source']:x for x in json.loads((OLD/folder/'REPORT.json').read_bytes())['actual_cases']};assert len(previous)==57
 for i,(name,r) in enumerate(actual.items()):
  native=r['native_rows'];n=r['header']&63;ret=r['header']>>6
  core=assemble_program(bytes.fromhex(fixtures[name+'.hepta']));assert core.sha256==r['core_sha256'] and core.canonical_bytes==bytes.fromhex(fixtures[name+'.core.json']);desc,ops,rr=ordinary_descriptor(core);assert desc==native and rr==ret
  after=1<<ret;need=after;live={}
  for k in reversed(range(n)):
   before=ask('frontier',n,k+1,native[k],after);assert before!=M;live[k]=(before,after)
   oldneed=need;need=ask('add_need',n,need,before,after);assert need==oldneed|before|after;after=before
  assert [{'slot':k+1,'row':native[k],'after':live[k][1],'before':live[k][0]} for k in reversed(range(n))]==r['actual_backward_trace']
  frame=ask('dense_frame',n,need);assert frame==max(32,((need.bit_count()+1)//2)*16) and frame<=previous[name]['frame']
  def part(k,*args):
   size=ask(k,*args,0);assert size<100;code=bytes(ask(k,*args,q) for q in range(1,size+1));assert ask(k,*args,size+1)==0xffffffff;return code
  head=part('emit_frame',n,need,1);assert len(head)==7
  params=[part('emit_param',n,need,abi,k) for k in range(4)]
  body=[part('emit_row',n,k+1,native[k],live[k][1],need) for k in range(n)]
  tail=part('emit_return',n,need,ret);code=head+b''.join(params+body)+tail
  word,access,short=decode(code,vals,frame,abi);solver=z3.Solver();solver.set(timeout=10000);solver.add(word!=expected(ops,ret,vals));assert solver.check()==z3.unsat,name
  sym=f'dense_{abi}_{i}';row={'source':name,'symbol':sym,'actual_native_code_hex':code.hex(),'direct_unsat_sha256':sha(solver.to_smt2().encode()),'source_core_sha256':core.sha256,'native_needed_mask':need,'frame':frame,'stack_accesses':access,'disp8_accesses':short,'ops':ops,'ret':ret,'old_frame':previous[name]['frame'],'old_text_bytes':len(bytes.fromhex(previous[name]['actual_code_hex'])),'new_text_bytes':len(code),'old_stack_accesses':previous[name]['actual_stack_accesses'] if abi==2 else previous[name]['actual_stack_accesses'] if 'actual_stack_accesses' in previous[name] else None,'abi_specific_params_hex':b''.join(params).hex(),'portable_body_hex':(b''.join(body)+tail).hex()}
  rows[abi].append(row)
assert all(a['portable_body_hex']==b['portable_body_hex'] and a['frame']==b['frame'] for a,b in zip(rows[1],rows[2]))
# Exact native ELF output, partitioned only if original max bound requires it.
def elf_part(part,index):
 text=bytearray();symbols=[]
 for row in part:
  code=bytes.fromhex(row['actual_native_code_hex']);off=len(text);end=ask('offset_step',16384,off,len(code));text+=code;assert end==len(text);symbols.append({'name':row['symbol'],'offset':off,'size':len(code),'global':True})
 symbols.sort(key=lambda r:r['name'].encode());N=len(symbols);T=len(text);L=1+sum(len(r['name'])+1 for r in symbols);strings=bytearray(1);nameoffs=[]
 for r in symbols:
  raw=r['name'].encode();nameoffs.append(len(strings));end=ask('str_step',L,len(strings),len(raw));strings+=raw+b'\0';assert end==len(strings)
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
 op=D/f'sysv_dense_{index}.o';sp=D/f'sysv_dense_{index}.so';op.write_bytes(obj);subprocess.run(['cc','-shared','-o',str(sp),str(op)],check=True);dll=ctypes.CDLL(str(sp.resolve()))
 return {'text_bytes':T,'objects':len(part),'sha256':sha(obj),'linked_sha256':sha(sp.read_bytes())},{r['symbol']:getattr(dll,r['symbol']) for r in part}
parts=[];cur=[];size=0
for row in rows[1]:
 n=row['new_text_bytes']
 if size+n>16384:parts.append(cur);cur=[];size=0
 cur.append(row);size+=n
if cur:parts.append(cur)
modules=[];exports={}
for i,part in enumerate(parts):m,fns=elf_part(part,i);modules.append(m);exports.update(fns)
# Each MS framed native COFF object independently compared and static PE linked.
for row in rows[2]:
 code=bytes.fromhex(row['actual_native_code_hex']);frame=row['frame'];name=row['symbol'];nm=name.encode();assert ask('frame_check',len(code),frame,int.from_bytes(code[:7],'little'),int.from_bytes(code[-8:],'little'))==1
 n=ask('frame_coff_byte',len(code),len(nm),frame,0);out=bytearray()
 for pos in range(1,n+1):
  v=ask('frame_coff_byte',len(code),len(nm),frame,pos);tag=v>>32
  if tag==0:b=v
  elif tag==1:b=code[v&0xffffffff]
  elif tag==2:j=v&0xffffffff;b=ask('name_emit',len(nm),j,nm[j])
  else:raise AssertionError(tag)
  assert b<=255;out.append(b)
 raw=bytes(out);assert raw==reference(code,name,frame);inspect_coff(raw,code,name,frame)
 o=D/(name+'.obj');e=D/(name+'.exe');o.write_bytes(raw);subprocess.run(['ld','-mi386pep','--entry='+name,'--subsystem','console','-o',str(e),str(o)],check=True);row['actual_coff_sha256']=sha(raw);row['actual_pe_sha256']=sha(e.read_bytes());row['actual_pe_structure']=inspect_pe(e.read_bytes(),code,frame)
# MS diagnostic uses same native ELF writer, explicit same pure finite exact text,
# not running Windows PE. 
msmods=[];msexports={}
for i in range(0,len(rows[2]),20):
 m,fns=elf_part(rows[2][i:i+20],len(modules)+i);msmods.append(m);msexports.update(fns)
# Real SysV and Microsoft ABI observations, same exact input corpus.
ob=ctypes.CDLL(str((D/'observer.so').resolve())).check_entry;ob.argtypes=[ctypes.c_void_p]+[ctypes.c_uint64]*4+[ctypes.POINTER(ctypes.c_uint64)];ob.restype=ctypes.c_uint32
ms=ctypes.CDLL(str((Path('hia-native-win64-conditional-dag-prep')/'observer.so').resolve())).observe_ms
class Context(ctypes.Structure):
 _fields_=[('fn',ctypes.c_uint64),('args',ctypes.c_uint64*8),('result',ctypes.c_uint64),('sp0',ctypes.c_uint64),('sp1',ctypes.c_uint64),('gpr',ctypes.c_uint64*8),('xmm',ctypes.c_ubyte*160),('mx0',ctypes.c_uint32),('mx1',ctypes.c_uint32),('fp0',ctypes.c_uint16),('fp1',ctypes.c_uint16),('pad',ctypes.c_uint32),('flags',ctypes.c_uint64),('guard',ctypes.c_uint64)]
ms.argtypes=[ctypes.POINTER(Context)];ms.restype=None
gpre=[0x13579bdf24680000+i for i in range(1,9)];xmme=b''.join(struct.pack('<QQ',0x1234567800000000+i,0x89abcdef00000000+i) for i in range(6,16));counts={};digests={}
for abi,fs in [(1,exports),(2,msexports)]:
 rng=random.Random(202612242040);calls=0;digest=hashlib.sha256()
 for row in rows[abi]:
  ptr=ctypes.cast(fs[row['symbol']],ctypes.c_void_p).value;code=bytes.fromhex(row['actual_native_code_hex']);assert ctypes.string_at(ptr,len(code))==code
  inputs=[(a,b,0x123456789abcdef0,M) for a,b in itertools.product((0,1,2,1<<63,M),repeat=2)]+[tuple(rng.getrandbits(64) for _ in range(4)) for _ in range(487)]
  for v in inputs:
   want=expected(row['ops'],row['ret'],v)&M
   if abi==1:
    out=ctypes.c_uint64();ok=ob(ptr,*v,ctypes.byref(out));assert ok==1 and out.value==want
   else:
    ctx=Context();ctx.fn=ptr;ctx.args[:]=list(v)+[rng.getrandbits(64) for _ in range(4)];ms(ctypes.byref(ctx));assert ctx.result==want and ctx.sp0==ctx.sp1 and list(ctx.gpr)==gpre and bytes(ctx.xmm)==xmme and ctx.mx0==ctx.mx1 and ctx.fp0==ctx.fp1 and not(ctx.flags&(1<<10)) and ctx.guard==1
   calls+=1;digest.update(struct.pack('<5Q',*v,want))
  assert ctypes.string_at(ptr,len(code))==code
 counts[abi]=calls;digests[abi]=digest.hexdigest()
proof=z3.Solver();n=z3.Int('n');k=z3.Int('k');frame=16*((k+1)/2);proof.add(n>=9,n<=32,k>=1,k<=n+4,z3.Or(frame<k*8,frame>288));assert proof.check()==z3.unsat
metrics={}
for abi in (1,2):
 r=rows[abi];metrics[str(abi)]={'actual_direct_unsat':len(r),'text_before':sum(x['old_text_bytes'] for x in r),'text_after':sum(x['new_text_bytes'] for x in r),'frame_before':sum(x['old_frame'] for x in r),'frame_after':sum(x['frame'] for x in r),'short_disp_accesses':sum(x['disp8_accesses'] for x in r),'total_accesses':sum(x['stack_accesses'] for x in r)}
out={'schema':'hepta.audit.native-x64-dense-home-stack.v1','native_core_sha256':p.sha256,'native_object_sha256':sha((D/'planner.o').read_bytes()),'native_raw_source_join':source_pin,'native_queries':queries,'actual_semantic_frame_unsat_sha256':sha(proof.to_smt2().encode()),'actual_sysv_modules':modules,'actual_ms_diagnostic_modules':msmods,'actual_ms_native_coff_static_pe':len(rows[2]),'actual_abi_calls_by_target':counts,'actual_abi_digest_by_target':digests,'metrics':metrics,'actual_same_portable_body_pairs':57,'scope':'new explicit pure private stack dense homes and disp8 encoding, exact prior actual raw descriptor input and independent whole machine proof; actual Linux MS/SysV, static PE only, no default or fallback','cases':rows}
(D/'REPORT.json').write_text(json.dumps(out,sort_keys=True,indent=2)+'\n');print({k:v for k,v in out.items() if k!='cases'})
