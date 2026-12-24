from pathlib import Path
import base64,gzip,ctypes,hashlib,json,os,struct,subprocess,sys,random,itertools
import z3
CORE,D,PRIOR,OLD,COFF=map(Path,sys.argv[1:6]);sys.path.insert(0,str(CORE.resolve()));sys.path.insert(0,str(D.resolve().parent))
from source_join import join
from decoder import calc,expected
from oracle import ordinary_descriptor
from machine_decode import decode
from coff_reference import reference,inspect_coff,inspect_pe
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program import verify_program
from hepta.hia_program_native import emit_program_machine
from hepta.hia_machine_elf import write_elf_object
sha=lambda b:hashlib.sha256(b).hexdigest();M=(1<<64)-1
p=assemble_program((D/'win64_wide_stack.hepta').read_bytes());assert emit_program_machine(p).object_bytes==(D/'planner.o').read_bytes()
c=assemble_program((COFF/'frame_coff.hepta').read_bytes());assert emit_program_machine(c).object_bytes==(COFF/'container.o').read_bytes()
lib=ctypes.CDLL(str((D/'planner.so').resolve()));clib=ctypes.CDLL(str((COFF/'container.so').resolve()));f={}
for name,n,owner in [('row_word',7,lib),('frontier',4,lib),('frame_size',1,lib),('emit_part',6,lib),('frame_coff_byte',4,clib),('name_emit',3,clib),('frame_check',4,clib)]:
 fn=getattr(owner,name);fn.argtypes=[ctypes.c_uint64]*n;fn.restype=ctypes.c_uint64;f[name]=fn
queries={n:0 for n in f}
def ask(name,*args):queries[name]+=1;return f[name](*args)
actual_sources,fixtures,source_refusals,source_pin=join(PRIOR);assert len(actual_sources)==57;report={'actual_pressure_refusals':source_refusals}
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
 assert ask('frame_check',len(code),frame,int.from_bytes(code[:7],'little'),int.from_bytes(code[-8:],'little'))==1
 symbol=f'ms_stack_conditional_{i}';nm=symbol.encode();length=ask('frame_coff_byte',len(code),len(nm),frame,0);out=bytearray()
 for pos in range(1,length+1):
  v=ask('frame_coff_byte',len(code),len(nm),frame,pos);tag=v>>32
  if tag==0:b=v
  elif tag==1:b=code[v&0xffffffff]
  elif tag==2:j=v&0xffffffff;b=ask('name_emit',len(nm),j,nm[j])
  else:raise AssertionError(tag)
  assert b<=255;out.append(b)
 raw=bytes(out);assert raw==reference(code,symbol,frame);structure=inspect_coff(raw,code,symbol,frame)
 obj=D/f'{symbol}.obj';exe=D/f'{symbol}.exe';obj.write_bytes(raw);subprocess.run(['ld','-mi386pep','--entry='+symbol,'--subsystem','console','-o',str(exe),str(obj)],check=True)
 actual_pe=inspect_pe(exe.read_bytes(),code,frame)
 data.append({'source':name,'symbol':symbol,'actual_ordinary_core':core.sha256,'actual_code_hex':code.hex(),'actual_native_coff_sha256':sha(raw),'actual_static_pe_sha256':sha(exe.read_bytes()),'proof_sha256':sha(solver.to_smt2().encode()),'rows':ops,'ret':ret,'frame':frame,'actual_stack_accesses':count,'native_parts':parts,'coff':structure,'pe':actual_pe})
assert len(data)==57 and sum(r['source'].startswith('pressure') for r in data)==10 and ask('frame_size',33)==0 and ask('frame_size',8)==0 and ask('emit_part',9,13,0,0,0,0)==0xffffffff
blob=bytearray();symbols=[]
for r in data:
 b=bytes.fromhex(r['actual_code_hex']);symbols.append({'name':r['symbol'],'offset':len(blob),'size':len(b),'global':True});blob.extend(b)
obj=write_elf_object(bytes(blob),symbols,[]);(D/'ms_diag.o').write_bytes(obj);subprocess.run(['cc','-shared','-Wl,-z,noexecstack','-o',str(D/'ms_diag.so'),str(D/'ms_diag.o')],check=True)
dll=ctypes.CDLL(str((D/'ms_diag.so').resolve()));obs=ctypes.CDLL(str((OLD/'observer.so').resolve())).observe_ms
class Context(ctypes.Structure):
 _fields_=[('fn',ctypes.c_uint64),('args',ctypes.c_uint64*8),('result',ctypes.c_uint64),('sp0',ctypes.c_uint64),('sp1',ctypes.c_uint64),('gpr',ctypes.c_uint64*8),('xmm',ctypes.c_ubyte*160),('mx0',ctypes.c_uint32),('mx1',ctypes.c_uint32),('fp0',ctypes.c_uint16),('fp1',ctypes.c_uint16),('pad',ctypes.c_uint32),('flags',ctypes.c_uint64),('guard',ctypes.c_uint64)]
obs.argtypes=[ctypes.POINTER(Context)];obs.restype=None
gpre=[0x13579bdf24680000+i for i in range(1,9)];xmme=b''.join(struct.pack('<QQ',0x1234567800000000+i,0x89abcdef00000000+i) for i in range(6,16));calls=0;digest=hashlib.sha256();rng=random.Random(202612242014)
for row in data:
 code=bytes.fromhex(row['actual_code_hex']);ptr=ctypes.cast(getattr(dll,row['symbol']),ctypes.c_void_p).value;assert ctypes.string_at(ptr,len(code))==code
 values=[(a,b,0x123456789abcdef0,M) for a,b in itertools.product((0,1,2,1<<63,M),repeat=2)]+[tuple(rng.getrandbits(64) for _ in range(4)) for _ in range(487)]
 for v in values:
  ctx=Context();ctx.fn=ptr;ctx.args[:]=list(v)+[rng.getrandbits(64) for _ in range(4)];obs(ctypes.byref(ctx));want=expected(row['rows'],row['ret'],v)&M
  assert ctx.result==want and ctx.sp0==ctx.sp1 and list(ctx.gpr)==gpre and bytes(ctx.xmm)==xmme and ctx.mx0==ctx.mx1 and ctx.fp0==ctx.fp1 and not(ctx.flags&(1<<10)) and ctx.guard==1
  calls+=1;digest.update(struct.pack('<5Q',*v,ctx.result))
 assert ctypes.string_at(ptr,len(code))==code
out={'schema':'hepta.audit.detached-ms-x64-conditional-stack-9-32.v1','exact_prior_source_receipt_sha256':sha((PRIOR/'output/report.json').read_bytes()),'actual_source_core':p.sha256,'actual_native_planner_object_sha256':sha((D/'planner.o').read_bytes()),'actual_source_rows':57,'exact_native_source_join':source_pin,'actual_native_framed_coff_objects':len(data),'actual_static_pe_links':len(data),'actual_direct_all_input_unsat':len(data),'actual_stack_accesses':stack_accesses,'actual_explicit_pressure_graphs':sum(r['source'].startswith('pressure') for r in data),'actual_native_queries':queries,'actual_abi_calls':calls,'actual_abi_digest':digest.hexdigest(),'actual_windows_execution':False,'scope':'exact prior actual native raw four-u64 9–32 source descriptors with separate explicit stack frame only; all native 57 COFF/unwind/PE static and actual Linux MS ABI. No real Windows runtime/unwind/default or automatic fallback.','actual_cases':data}
(D/'REPORT.json').write_text(json.dumps(out,indent=2,sort_keys=True)+'\n');print({k:v for k,v in out.items() if k!='actual_cases'})
