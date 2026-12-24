"""Exact pure native machine-plan stream; independent stack-frame decoder and refinement."""
from pathlib import Path
import ctypes,hashlib,json,os,random,struct,subprocess,sys,itertools
import z3
CORE,D,BASE,PRESS=map(Path,sys.argv[1:5]);sys.path.insert(0,str(CORE.resolve()))
from hepta.hia_program import verify_program
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program_native import emit_program_machine
from hepta.hia_machine_elf import write_elf_object
from hepta.hia_program_selfhost import _sealed_executable
from hepta.native_mapping_identity import verify_loaded_symbols
sha=lambda b:hashlib.sha256(b).hexdigest()
p=assemble_program((D/'win64_stream_stack.hepta').read_bytes());assert p.sha256=='3cc5ad27fabd37c385825808b6c8a0f242812fc9e4908ab364b936afcaf37cc2';assert emit_program_machine(p).object_bytes==(D/'planner.o').read_bytes()
live=[]
def load(path,names):
 raw=path.read_bytes();fd,_=_sealed_executable(raw);assert os.pread(fd,len(raw)+1,0)==raw;dll=ctypes.CDLL('/proc/self/fd/'+str(fd),mode=os.RTLD_LOCAL|os.RTLD_NOW);fs={n:getattr(dll,n) for n in names};verify_loaded_symbols(fd,fs);live.append((fd,dll,fs,raw));return fs
fs=load(D/'planner.so',['back_step','emit_part']);back=fs['back_step'];emit=fs['emit_part'];back.argtypes=[ctypes.c_uint64]*5;emit.argtypes=[ctypes.c_uint64]*6;back.restype=emit.restype=ctypes.c_uint64
BACK=EMIT=0;MASK=(1<<64)-1;BAD=0xffffffff
def bq(*a):
 global BACK
 BACK+=1;return back(*a)
def eq(*a):
 global EMIT
 EMIT+=1;return emit(*a)
OP={1:'int.add.wrap',2:'int.sub.wrap',3:'int.mul.wrap',4:'bit.and',5:'bit.or',6:'bit.xor'}
def core_source(name,ops,ret):
 params=[{'name':'a','type':'u64'},{'name':'b','type':'u64'}];names=['a','b']+['v'+str(i) for i in range(len(ops))]
 return verify_program({'schema':'hepta.hia.program.v8','module':'dag_fixture','exports':[name],'functions':[{'name':name,'params':params,'returns':['u64'],'effects':[],'entry':'entry','blocks':[{'id':'entry','params':params,'ops':[{'op':OP[op],'args':[names[a],names[b]],'out':[{'name':names[i+2],'type':'u64'}],'attrs':{}} for i,(op,a,b) in enumerate(ops)],'term':{'op':'ret','values':[names[ret]]}}]}]})
def calc(op,a,b):return {1:lambda:a+b,2:lambda:a-b,3:lambda:a*b,4:lambda:a&b,5:lambda:a|b,6:lambda:a^b}[op]()
def expected(ops,ret,a,b):
 v=[a,b]
 for op,x,y in ops:v.append(calc(op,v[x],v[y]))
 return v[ret]
def enc(op,a,b):return op|(a<<3)|(b<<9)
def decode(code,n,a,b):
 # Whole supplied code decode, no expected op/slot list used to perform decoding.
 # Frame allocation/restoration is exact. Every private stack access width8,
 # aligned and wholly within frame. Initial stores, subsequent SSA writes and
 # defined-before-use memory semantics checked independently.
 frame=((n+3)//2)*16;assert code[:3]==bytes.fromhex('4881ec') and struct.unpack_from('<I',code,3)[0]==frame
 i=7;stack={};regs={1:a,2:b};seen=[];reads=0;writes=0
 while i<len(code):
  if code[i:i+3]==bytes.fromhex('4881c4'):
   assert struct.unpack_from('<I',code,i+3)[0]==frame and code[i+7:]==b'\xc3' and 0 in regs;return regs[0],{'frame':frame,'reads':reads,'writes':writes,'records':seen}
  if code[i:i+2] in (b'\x48\x8b',b'\x48\x89'):
   assert i+8<=len(code) and code[i+3]==0x24;mod=code[i+2];assert mod&0xc7==0x84;reg=(mod>>3)&7;off=struct.unpack_from('<I',code,i+4)[0]
   assert off%8==0 and off+8<=frame and off//8<n+2
   if code[i+1]==0x89:
    assert reg in regs and off not in stack;stack[off]=regs[reg];writes+=1;seen.append(('store',reg,off))
   else:
    assert off in stack and reg in (0,1);regs[reg]=stack[off];reads+=1;seen.append(('load',reg,off))
   i+=8;continue
  if code[i:i+4]==bytes.fromhex('480fafc1'):op=3;step=4
  else:
   assert code[i]==0x48 and code[i+2]==0xc8
   op={1:1,41:2,33:4,9:5,49:6}[code[i+1]];step=3
  assert 0 in regs and 1 in regs;regs[0]=calc(op,regs[0],regs[1]);seen.append(('calc',op));i+=step
 raise AssertionError('missing balanced epilogue')
previous=json.loads((BASE/'actual.json').read_bytes());pressure=json.loads((PRESS/'actual.json').read_bytes())
rows=[(r['name'],[tuple(x) for x in r['ops']],r['result'],r['core_sha256']) for r in previous['actual_graphs']]
rows.extend((r['name'],[tuple(x) for x in r['ops']],r['result'],r['core_sha256']) for r in pressure['actual_refusals'])
rng=random.Random(202612242030)
a,b=z3.BitVecs('a b',64);reports=[];data=[];neg=[];prevcount=len(previous['actual_graphs']);structural_bad=0
for name,ops,ret,pin in rows:
 n=len(ops);source=core_source(name,ops,ret);assert pin is None or source.sha256==pin
 desc=[enc(*x) for x in ops]
 l=1<<ret;independent={ret};trace=[]
 for j in range(n,0,-1):
  got=bq(n,ret,j,desc[j-1],l)
  if j+1 in independent:independent.update(ops[j-1][1:])
  want=sum(1<<k for k in independent);assert got==want;trace.append((j,l,got));l=got
 variants={}
 for variant,mask in [('baseline',(1<<(n+2))-1),('pruned',l)]:
  text=bytearray();lengths=[]
  for slot in range(n+2):
   row=0 if slot in (0,n+1) else desc[slot-1]
   size=eq(n,ret,slot,row,mask,0);assert size==((23 if slot==0 else 16) if slot in (0,n+1) else (28 if ops[slot-1][0]==3 else 27) if ((mask>>(slot+1))&1) else 0)
   bs=bytes(eq(n,ret,slot,row,mask,i) for i in range(1,size+1));assert eq(n,ret,slot,row,mask,size+1)==BAD
   text.extend(bs);lengths.append(size)
  code=bytes(text);got,geometry=decode(code,n,a,b);want=expected(ops,ret,a,b)
  s=z3.Solver();s.set(timeout=5000);s.add(got!=want);assert s.check()==z3.unsat,(name,variant)
  key=name+('_b' if variant=='baseline' else '_p');data.append((key,ops,ret,code))
  variants[variant]={'bytes':len(code),'hex':code.hex(),'lengths':lengths,'geometry':geometry,'proof':'unsat','proof_sha256':sha(s.to_smt2().encode())}
  # Independent decoder rejects out-of-frame and unaligned storage, unbalanced frame;
  # these mutant bytes are NEVER executed.
  if name in ('dag_0','dag_844','pressure_9'):
   for offset,new in ((10,0x7f),(11,0x7f),(3,0x00)):
    bad=bytearray(code);bad[offset]=new
    if bad==code:continue
    try:decode(bytes(bad),n,a,b)
    except (AssertionError,KeyError,IndexError,struct.error):structural_bad+=1
    else:raise AssertionError('malformed frame accepted')
 reports.append({'name':name,'core_sha256':source.sha256,'ops':ops,'result':ret,'native_backward_trace':trace,'native_live_mask':l,'variants':variants})
 # malformed descriptors/indices in actual native profile only, not execution.
 for slot,row,mask in [(1,desc[0]&~7,l),(1,desc[0]|(1<<15),l),(1,desc[0]|(63<<3),l),(0,desc[0],l),(n+2,0,l),(1,desc[0],l|(1<<(n+2)))]:
  assert eq(n,ret,slot,row,mask,0)==BAD;neg.append((n,ret,slot,row,mask))
# Explicit malformed backward queries.
for args in [(0,0,1,1,1),(33,0,1,1,1),(1,3,1,1,8),(1,2,0,1,4),(1,2,1,0,4),(1,2,1,1,0),(1,2,1,1,12)]:
 assert bq(*args)==MASK
# Native ELF objects batch exactly <=96 exports, independently prove first.
exports={};mods=[]
for start in range(0,len(data),96):
 part=data[start:start+96];blob=bytearray();syms=[]
 for name,ops,ret,code in part:syms.append({'name':name,'offset':len(blob),'size':len(code),'global':True});blob.extend(code)
 obj=write_elf_object(bytes(blob),syms,[]);op=D/f'module_{start}.o';op.write_bytes(obj);so=D/f'module_{start}.so';subprocess.run(['cc','-shared','-Wl,-z,noexecstack','-o',str(so),str(op)],check=True,timeout=20)
 local=load(so,[x[0] for x in part]);assert not set(exports)&set(local);exports.update(local);mods.append({'start':start,'symbols':len(part),'text_bytes':len(blob),'object_sha256':sha(obj),'linked_sha256':sha(so.read_bytes())})
class Context(ctypes.Structure):
 _fields_=[('fn',ctypes.c_uint64),('args',ctypes.c_uint64*8),('result',ctypes.c_uint64),('sp0',ctypes.c_uint64),('sp1',ctypes.c_uint64),('gpr',ctypes.c_uint64*8),('xmm',ctypes.c_ubyte*160),('mx0',ctypes.c_uint32),('mx1',ctypes.c_uint32),('fp0',ctypes.c_uint16),('fp1',ctypes.c_uint16),('pad',ctypes.c_uint32),('flags',ctypes.c_uint64),('guard',ctypes.c_uint64)]
assert ctypes.sizeof(Context)==352 and Context.xmm.offset==160 and Context.flags.offset==336
obs=load(D/'observer.so',['observe_ms'])['observe_ms'];obs.argtypes=[ctypes.POINTER(Context)];obs.restype=None
gpr_expected=[0x13579bdf24680000+i for i in range(1,9)]
xmm_expected=b''.join(struct.pack('<QQ',0x1234567800000000+i,0x89abcdef00000000+i) for i in range(6,16))
calls=0;digest=hashlib.sha256()
for name,ops,ret,code in data:
 ptr=ctypes.cast(exports[name],ctypes.c_void_p);assert ctypes.string_at(ptr,len(code))==code
 for x,y in list(itertools.product((0,1,2,1<<63,MASK),repeat=2))+[(rng.getrandbits(64),rng.getrandbits(64)) for _ in range(32)]:
  ctx=Context();ctx.fn=ptr.value;ctx.args[:]=[x,y]+[rng.getrandbits(64) for _ in range(6)];obs(ctypes.byref(ctx))
  assert ctx.result==expected(ops,ret,x,y)&MASK and ctx.sp0==ctx.sp1 and list(ctx.gpr)==gpr_expected and bytes(ctx.xmm)==xmm_expected and ctx.mx0==ctx.mx1 and ctx.fp0==ctx.fp1 and not(ctx.flags&(1<<10)) and ctx.guard==1
  calls+=1;digest.update(struct.pack('<QQQ',x,y,ctx.result))
 assert ctypes.string_at(ptr,len(code))==code
for fd,dll,fs,raw in live:verify_loaded_symbols(fd,fs);assert os.pread(fd,len(raw)+1,0)==raw
result={'schema':'hepta.audit.native-win64-stream-stack-dag.v1','source_sha256':sha((D/'win64_stream_stack.hepta').read_bytes()),'planner_core_sha256':p.sha256,'planner_object_sha256':sha((D/'planner.o').read_bytes()),'actual_native_back_calls':BACK,'actual_native_emit_calls':EMIT,'actual_invalid_forward_controls':len(neg),'actual_invalid_backward_controls':7,'actual_structural_mutants_refused_without_execution':structural_bad,'actual_source_graphs':len(reports),'actual_previous_graphs':prevcount,'actual_new_graphs':len(reports)-prevcount,'actual_machine_variants':len(data),'actual_all_input_direct_unsat':len(data),'actual_linux_microsoft_abi_calls':calls,'actual_windows_execution':False,'native_coff_frame_object':False,'actual_output_digest':digest.hexdigest(),'baseline_machine_text_bytes':sum(r['variants']['baseline']['bytes'] for r in reports),'pruned_machine_text_bytes':sum(r['variants']['pruned']['bytes'] for r in reports),'actual_smaller_variants':sum(r['variants']['pruned']['bytes']<r['variants']['baseline']['bytes'] for r in reports),'actual_larger_variants':sum(r['variants']['pruned']['bytes']>r['variants']['baseline']['bytes'] for r in reports),'actual_modules':mods,'actual_graphs':reports,'scope':'pure integer 1–32 SSA native Microsoft x64 private aligned stack frame RCX/RDX inputs, same source rows and eight pressure graphs. Exact machine proof and Linux MS ABI only via ELF diagnostic, not Windows COFF frame object/unwind/OS/loader. No automatic register fallback, default/general frontend/production.'}
(D/'actual.json').write_text(json.dumps(result,indent=2,sort_keys=True)+'\n');print(json.dumps({k:v for k,v in result.items() if k not in ('actual_graphs','actual_modules')},sort_keys=True))
