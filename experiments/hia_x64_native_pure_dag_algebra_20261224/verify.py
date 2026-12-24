"""Actual HIA native descriptor→register plan→machine bytes; independent exact decoder/proof then ABI."""
from pathlib import Path
import ctypes,hashlib,json,os,random,struct,subprocess,sys,itertools
import z3
CORE,D,BASE=map(Path,sys.argv[1:4]);sys.path.insert(0,str(CORE.resolve()))
from hepta.hia_program import verify_program
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program_native import emit_program_machine
from hepta.hia_machine_elf import write_elf_object
from hepta.hia_program_selfhost import _sealed_executable
from hepta.native_mapping_identity import verify_loaded_symbols
sha=lambda b:hashlib.sha256(b).hexdigest()
p=assemble_program((D/'dag_algebra_planner.hepta').read_bytes());assert p.sha256=='ec939d42534fe6a29a34f5ec47545dbe1465f98d67bbc1af0c9dcb8f5d781cb3'
assert emit_program_machine(p).object_bytes==(D/'planner.o').read_bytes()
live=[]
def load(path,names):
 raw=path.read_bytes();fd,_=_sealed_executable(raw);assert os.pread(fd,len(raw)+1,0)==raw;dll=ctypes.CDLL('/proc/self/fd/'+str(fd),mode=os.RTLD_LOCAL|os.RTLD_NOW);fs={n:getattr(dll,n) for n in names};verify_loaded_symbols(fd,fs);live.append((fd,dll,fs,raw));return fs
f=load(D/'planner.so',['plan_byte'])['plan_byte'];f.argtypes=[ctypes.c_uint64]*2;f.restype=ctypes.c_uint64;native_queries=0
def ask(desc,i):
 global native_queries
 native_queries+=1;return f(desc,i)
OP={1:'int.add.wrap',2:'int.sub.wrap',3:'int.mul.wrap',4:'bit.and',5:'bit.or',6:'bit.xor'}
MASK=(1<<64)-1
def encode(ops,ret):
 n=len(ops);return n|(ret<<3)|sum((op|(a<<3)|(b<<6))<<(6+9*i) for i,(op,a,b) in enumerate(ops))
def core_source(name,ops,ret):
 params=[{'name':'a','type':'u64'},{'name':'b','type':'u64'}];names=['a','b']+['v'+str(i) for i in range(len(ops))]
 doc={'schema':'hepta.hia.program.v8','module':'dag_fixture','exports':[name],'functions':[{'name':name,'params':params,'returns':['u64'],'effects':[],'entry':'entry','blocks':[{'id':'entry','params':params,'ops':[{'op':OP[op],'args':[names[a],names[b]],'out':[{'name':names[i+2],'type':'u64'}],'attrs':{}} for i,(op,a,b) in enumerate(ops)],'term':{'op':'ret','values':[names[ret]]}}]}]}
 return verify_program(doc)
def calc(op,a,b):
 return {1:lambda:a+b,2:lambda:a-b,3:lambda:a*b,4:lambda:a&b,5:lambda:a|b,6:lambda:a^b}[op]()
def expected(ops,ret,a,b):
 v=[a,b]
 for op,x,y in ops:v.append(calc(op,v[x],v[y]))
 return v[ret]
# Independent actual machine decode. Only register form 64-bit and ordinary RET.
def decode(code,a,b):
 regs={7:a,6:b};i=0;ops=[]
 while i<len(code):
  if code[i]==195:assert i==len(code)-1;return regs[0],ops
  rex=code[i];assert rex&0xf8==0x48 and i+2<len(code) and rex&2==0
  opcode=code[i+1];mul=opcode==15
  if mul:assert code[i+2]==175 and i+3<len(code)
  m=code[i+3 if mul else i+2];assert m>>6==3
  r=((m>>3)&7)+(8 if rex&4 else 0);s=(m&7)+(8 if rex&1 else 0)
  if mul:assert r in (0,1,2,6,7,8,9) and r in regs and s in regs;regs[r]=regs[r]*regs[s];ops.append(('imul',r,s));i+=4;continue
  assert s in (0,1,2,6,7,8,9)
  if opcode==49 and r==s:
   regs[s]=z3.BitVecVal(0,64);ops.append((opcode,s,r));i+=3;continue
  assert r in regs
  if opcode==137:regs[s]=regs[r]
  else:
   op={1:1,41:2,33:4,9:5,49:6}[opcode];assert s in regs;regs[s]=calc(op,regs[s],regs[r])
  ops.append((opcode,s,r));i+=3
 raise AssertionError('missing RET')
rng=random.Random(202612241734)
cases={}
for op,a,b,ret in itertools.product(range(1,7),range(2),range(2),range(3)):
 ops=[(op,a,b)];cases[encode(ops,ret)]=(ops,ret)
for n in (2,3,4):
 for _ in range(100):
  ops=[(rng.randrange(1,7),rng.randrange(i+2),rng.randrange(i+2)) for i in range(n)];ret=rng.randrange(n+2);cases[encode(ops,ret)]=(ops,ret)
previous=json.loads((BASE/'actual.json').read_bytes());old={r['descriptor']:r for r in previous['actual_cases']};assert set(old)==set(cases)
a,b=z3.BitVecs('a b',64);report=[];text=bytearray();symbols=[];data=[]
for j,(d,(ops,ret)) in enumerate(cases.items()):
 name='dag_'+str(j);source=core_source(name,ops,ret);assert old[d]['core_sha256']==source.sha256;n=ask(d,0);assert 1<=n<=32
 code=bytes(ask(d,i) for i in range(1,n+1));assert ask(d,n+1)==0xffffffff
 got,decoded=decode(code,a,b);want=expected(ops,ret,a,b);s=z3.Solver();s.set(timeout=10000);s.add(got!=want);status=s.check();assert status==z3.unsat,(d,status)
 report.append({'name':name,'descriptor':d,'ops':ops,'result':ret,'core_sha256':source.sha256,'source_bytes':len(source.canonical_bytes),'code_hex':code.hex(),'proof':'unsat','proof_sha256':sha(s.to_smt2().encode()),'decoded_instructions':decoded})
 symbols.append({'name':name,'offset':len(text),'size':len(code),'global':True});text.extend(code);data.append((name,ops,ret,code))
invalid=set([0,5,6,7,1|(7<<3)])
for d,(ops,ret) in cases.items():
 n=len(ops);invalid.add(d|(1<<(6+9*n)));invalid.add((d&~(7<<3))|(7<<3));invalid.add(d&~(7<<6));invalid.add((d&~(7<<9))|(7<<9))
invalid-=set(cases)
for d in sorted(invalid):assert ask(d,0)==0xffffffff and ask(d,1)==0xffffffff,d
# Machine semantic negative: replace arithmetic opcode with another valid operation, independently prove a counterexample.
mutants=[]
for name,ops,ret,code in data:
 if len(ops)!=1 or ret!=2 or ops[0][0] not in (1,2,4,5,6):continue
 bad=bytearray(code);idx=4 if bad[1]==137 else 1
 if idx>=len(bad) or bad[idx] not in (1,41,33,9,49):continue
 bad[idx]=49 if bad[idx]!=49 else 1
 try:got,_=decode(bytes(bad),a,b)
 except (AssertionError,KeyError):continue
 s=z3.Solver();s.add(got!=expected(ops,ret,a,b));status=s.check()
 if status==z3.sat:mutants.append({'name':name,'mutant_hex':bad.hex(),'proof':'sat','a':s.model().eval(a,model_completion=True).as_long(),'b':s.model().eval(b,model_completion=True).as_long()})
assert len(mutants)>=4
# The over-cap single image is retained only as a refusal observation and never loaded here.
# Each separate module contains independently closed subjects, and all its symbols
# are checked simultaneously by unchanged native mapping identity.
exports={};modules=[]
for start in range(0,len(data),96):
 part=data[start:start+96];blob=bytearray();syms=[]
 for name,ops,ret,code in part:
  syms.append({'name':name,'offset':len(blob),'size':len(code),'global':True});blob.extend(code)
 obj=write_elf_object(bytes(blob),syms,[]);objpath=D/f'dag_module_{start}.o';objpath.write_bytes(obj)
 sopath=D/f'dag_module_{start}.so';subprocess.run(['cc','-shared','-Wl,-z,noexecstack','-o',str(sopath),str(objpath)],check=True,timeout=20)
 local=load(sopath,[x[0] for x in part]);assert not set(exports)&set(local);exports.update(local)
 modules.append({'start':start,'symbols':len(local),'text_bytes':len(blob),'object_sha256':sha(obj),'linked_sha256':sha(sopath.read_bytes())})
obs=load(D/'observer.so',['check_entry'])['check_entry'];obs.argtypes=[ctypes.c_void_p,ctypes.c_uint64,ctypes.c_uint64,ctypes.c_uint64,ctypes.POINTER(ctypes.c_uint64)];obs.restype=ctypes.c_uint32
calls=0;digest=hashlib.sha256()
for name,ops,ret,code in data:
 fn=exports[name];ptr=ctypes.cast(fn,ctypes.c_void_p);assert ctypes.string_at(ptr,len(code))==code
 vals=[(x,y) for x,y in itertools.product((0,1,2,1<<63,MASK),repeat=2)]+[(rng.getrandbits(64),rng.getrandbits(64)) for _ in range(32)]
 for x,y in vals:
  out=ctypes.c_uint64(0xa5a5a5a5a5a5a5a5);want=expected(ops,ret,x,y)&MASK
  assert obs(ptr,x,y,0x123456789abcdef0,ctypes.byref(out))==1 and out.value==want,(name,x,y,out.value,want)
  calls+=1;digest.update(struct.pack('<QQQ',x,y,out.value))
 assert ctypes.string_at(ptr,len(code))==code
for fd,dll,fs,raw in live:verify_loaded_symbols(fd,fs);assert os.pread(fd,len(raw)+1,0)==raw
result={'schema':'hepta.audit.x64-pure-native-dag-algebra-plan.v1','actual_source_sha256':sha((D/'dag_algebra_planner.hepta').read_bytes()),'actual_planner_core_sha256':p.sha256,'planner_object_sha256':sha((D/'planner.o').read_bytes()),'actual_native_queries':native_queries,'actual_invalid_descriptors':len(invalid),'actual_machine_cases':len(data),'actual_all_input_direct_refinement_unsat':len(data),'actual_semantic_mutants_sat':len(mutants),'actual_target_ABI_calls':calls,'actual_output_digest':digest.hexdigest(),'actual_generated_text_bytes':len(text),'independent_modules':modules,'prior_initial_monolithic_mapping_refused':True,'monolithic_executed':False,'previous_generated_text_bytes':previous['actual_generated_text_bytes'],'strictly_smaller_cases':sum(len(bytes.fromhex(r['code_hex']))<len(bytes.fromhex(old[r['descriptor']]['code_hex'])) for r in report),'strictly_larger_cases':sum(len(bytes.fromhex(r['code_hex']))>len(bytes.fromhex(old[r['descriptor']]['code_hex'])) for r in report),'byte_identical_cases':sum(r['code_hex']==old[r['descriptor']]['code_hex'] for r in report),'actual_cases':report,'semantic_mutants_not_executed':mutants,'scope':'same ordinary scalar DAG descriptor, HIA pure algebraic identity and zero propagation, canonical aliases, result dependency elimination and liveness register reuse; actual independent machine proof and ABI. No memory/call. Not a general parser/default backend/production.'}
(D/'actual.json').write_text(json.dumps(result,sort_keys=True,indent=2)+'\n');print(json.dumps({k:v for k,v in result.items() if k not in ('actual_cases','semantic_mutants_not_executed')},sort_keys=True))
