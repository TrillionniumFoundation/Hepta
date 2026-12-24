from pathlib import Path
import base64,gzip,ctypes,hashlib,json,os,struct,subprocess,sys,random,itertools
import z3
CORE,D,PRIOR,OLD,COFF,SOURCE=map(Path,sys.argv[1:7]);sys.path.insert(0,str(CORE.resolve()));sys.path.insert(0,str(D.resolve().parent))
from source_join import join
from decoder import calc,expected,decode_part,REGS
from oracle import ordinary_descriptor
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program import verify_program
from hepta.hia_program_native import emit_program_machine
from hepta.hia_machine_elf import write_elf_object
from hepta.hia_windows_x64_scalar import _coff
sha=lambda b:hashlib.sha256(b).hexdigest();M=(1<<64)-1
p=assemble_program((D/'win64_pressure.hepta').read_bytes());assert emit_program_machine(p).object_bytes==(D/'planner.o').read_bytes()
c=assemble_program((COFF/'coff_container.hepta').read_bytes());assert emit_program_machine(c).object_bytes==(COFF/'container.o').read_bytes()
lib=ctypes.CDLL(str((D/'planner.so').resolve()));clib=ctypes.CDLL(str((COFF/'container.so').resolve()));f={}
for name,n,owner in [('row_word',7,lib),('frontier',4,lib),('initial',1,lib),('step',5,lib),('finish',5,lib),('coff_byte',3,clib),('name_emit',3,clib)]:
 fn=getattr(owner,name);fn.argtypes=[ctypes.c_uint64]*n;fn.restype=ctypes.c_uint64;f[name]=fn
queries={n:0 for n in f}
def ask(name,*args):queries[name]+=1;return f[name](*args)
actual_sources,fixtures,source_pin=join(SOURCE,PRIOR);report=json.loads(gzip.decompress((PRIOR/'report.json.gz').read_bytes()));assert len(actual_sources)==61
vals=[z3.BitVec('a'+str(i),64) for i in range(4)]
def all_values(rows):
 v=vals.copy()
 for op,a,b,c,d in rows:
  v.append(calc(op,v[a],v[b]) if op<=6 else z3.If(z3.ULT(v[a],v[b]) if op==7 else v[a]<v[b],v[c],v[d]))
 return v
def slotmap(m):return [(m>>(6*i))&63 for i in range(9)]
data=[];refusals=[];total_live=0;equal_live=0;proved_live=0;strategies={}
expected_pressure={(entry['source'],entry['slot']) for entry in report['actual_pressure_refusals']}
for i,(name,row) in enumerate(actual_sources.items()):
 native=row['native_rows'];n=row['header']&15;ret=row['header']>>4;assert len(native)==n
 core=assemble_program(base64.b64decode(fixtures[name+'.hepta']));assert core.sha256==row['core_sha256'] and core.canonical_bytes==base64.b64decode(fixtures[name+'.core.json']);desc,ops,ordinary_ret=ordinary_descriptor(core);assert desc==native and [list(x) for x in ops]==row['ordinary_ops'] and ordinary_ret==ret
 after=1<<ret;live={}
 for k in reversed(range(n)):
  before=ask('frontier',n,k+1,native[k],after);live[k]=(before,after);assert before!=M;after=before
 assert [{'slot':k+1,'row':native[k],'after':live[k][1],'before':live[k][0]} for k in reversed(range(n))]==row['actual_backward_trace']
 m=ask('initial',7);assert slotmap(m)==[63,0,1,2,3,63,63,63,63]
 regs=dict(zip((1,2,8,9),vals));ev=all_values(ops);code=b'';steps=[];failed=False
 for k in range(n):
  ctrl=n|((k+1)<<4)|(7<<8);after=live[k][1];size=ask('step',ctrl,native[k],m,after,0)
  if size==M:
   refusals.append({'source':name,'slot':k+1,'partial_code_hex':code.hex(),'native_step_refusal':M,'executed':False,'live_before':live[k][0],'live_after':after});failed=True;break
  assert size in (0,3,4,6,7,10)
  part=bytes(ask('step',ctrl,native[k],m,after,q) for q in range(1,size+1));assert ask('step',ctrl,native[k],m,after,size+1)==M
  strategy=ask('step',ctrl,native[k],m,after,257);new=ask('step',ctrl,native[k],m,after,256);assert 0<=strategy<=6 and new!=M
  if part:regs,decoded,returned=decode_part(part,regs);assert not returned
  else:decoded=[]
  sm=slotmap(new);assert sm[7:]==[63,63]
  for z in range(k+5):
   if not ((after>>z)&1):continue
   assert sm.count(z)==1;j=sm.index(z);assert j<7 and REGS[j] in regs
   total_live+=1
   if z3.simplify(regs[REGS[j]]).eq(z3.simplify(ev[z])):equal_live+=1
   else:
    solver=z3.Solver();solver.set(timeout=10000);solver.add(regs[REGS[j]]!=ev[z]);assert solver.check()==z3.unsat,(name,k,z);proved_live+=1
  steps.append({'row':native[k],'slot':k+1,'native_strategy':strategy,'before_map':slotmap(m),'after_map':sm,'machine_hex':part.hex(),'decoded':decoded});m=new;code+=part;strategies[str(strategy)]=strategies.get(str(strategy),0)+1
 if failed:continue
 q=ask('finish',n,ret,7,m,0);assert q in (1,4);end=bytes(ask('finish',n,ret,7,m,k) for k in range(1,q+1));assert ask('finish',n,ret,7,m,q+1)==M
 code+=end;regs,decoded,ret_ok=decode_part(code,dict(zip((1,2,8,9),vals)),allow_ret=True);assert ret_ok
 solver=z3.Solver();solver.set(timeout=10000);solver.add(regs[0]!=ev[ret]);assert solver.check()==z3.unsat,name
 symbol=f'ms_conditional_{i}';nm=symbol.encode();size=ask('coff_byte',len(code),len(nm),0);coff=bytearray()
 for q in range(1,size+1):
  v=ask('coff_byte',len(code),len(nm),q);tag=v>>32
  if tag==0:b=v
  elif tag==1:b=code[v&0xffffffff]
  elif tag==2:j=v&0xffffffff;b=ask('name_emit',len(nm),j,nm[j])
  else:raise AssertionError(tag)
  assert b<=255;coff.append(b)
 assert bytes(coff)==_coff(code,symbol)
 data.append({'source':name,'symbol':symbol,'actual_ordinary_core':core.sha256,'actual_code_hex':code.hex(),'actual_native_coff_hex':coff.hex(),'actual_native_coff_sha256':sha(coff),'proof_sha256':sha(solver.to_smt2().encode()),'rows':ops,'ret':ret,'map_steps':steps})
assert len(data)+len(refusals)==61 and len(refusals)==6
assert {(entry['source'],entry['slot']) for entry in refusals}==expected_pressure and all(entry['live_after'].bit_count()>7 for entry in refusals)
assert ask('initial',9)==M and ask('initial',0)==M and ask('row_word',3,1,1,0,1,0,0)==0 and ask('row_word',9,1,1,0,1,0,0)==0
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
out={'schema':'hepta.audit.detached-ms-x64-conditional-pressure-4-8.v1','exact_prior_source_receipt_sha256':sha((PRIOR/'report.json.gz').read_bytes()),'actual_native_source_core':p.sha256,'actual_native_planner_object_sha256':sha((D/'planner.o').read_bytes()),'actual_source_rows':61,'exact_native_source_join':source_pin,'actual_native_coff_objects':len(data),'actual_direct_all_input_unsat':len(data),'actual_pressure_refusals':refusals,'actual_native_queries':queries,'actual_live_rows':total_live,'live_exact_simplified':equal_live,'live_direct_unsat':proved_live,'native_strategy_counts':strategies,'actual_abi_calls':calls,'actual_abi_digest':digest.hexdigest(),'actual_diagnostic_dso_sha256':sha((D/'ms_diag.so').read_bytes()),'actual_windows_execution':False,'scope':'exact published prior actual native raw 4–8 source descriptors, independent ordinary oracle; direct native HIA Microsoft x64 seven volatile register profile, explicit pressure refusal/no fallback; prior native singleton COFF, actual Linux MS ABI; no real Windows OS/default/general parser','actual_cases':data}
(D/'REPORT.json').write_text(json.dumps(out,indent=2,sort_keys=True)+'\n');print({k:v for k,v in out.items() if k not in ('actual_cases','actual_pressure_refusals')},'pressure',len(refusals))
