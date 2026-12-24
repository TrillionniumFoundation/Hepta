"""Actual HIA native constant DAG planner, independent machine decoder and ABI."""
from pathlib import Path
import ctypes,hashlib,json,os,random,struct,subprocess,sys,itertools
import z3
CORE,D,BASE,OLD=map(Path,sys.argv[1:5]);sys.path.insert(0,str(CORE.resolve()))
from hepta.hia_program import verify_program
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program_native import emit_program_machine
from hepta.hia_machine_elf import write_elf_object
from hepta.hia_program_selfhost import _sealed_executable
from hepta.native_mapping_identity import verify_loaded_symbols
sha=lambda b:hashlib.sha256(b).hexdigest()
p=assemble_program((D/'dag_compact_constant_planner.hepta').read_bytes());assert p.sha256=='6ab3ab74bb47b39a1f5c88647e1298d48f780258bdbe5b8e562ca5f57893565c'
assert emit_program_machine(p).object_bytes==(D/'planner.o').read_bytes()
live=[]
def load(path,names):
 raw=path.read_bytes();fd,_=_sealed_executable(raw);assert os.pread(fd,len(raw)+1,0)==raw;dll=ctypes.CDLL('/proc/self/fd/'+str(fd),mode=os.RTLD_LOCAL|os.RTLD_NOW);fs={n:getattr(dll,n) for n in names};verify_loaded_symbols(fd,fs);live.append((fd,dll,fs,raw));return fs
f=load(D/'planner.so',['plan_byte'])['plan_byte'];f.argtypes=[ctypes.c_uint64]*5;f.restype=ctypes.c_uint64;native_queries=0
def ask(desc,mode,x,y,i):
 global native_queries
 native_queries+=1;return f(desc,mode,x,y,i)
OP={1:'int.add.wrap',2:'int.sub.wrap',3:'int.mul.wrap',4:'bit.and',5:'bit.or',6:'bit.xor'};MASK=(1<<64)-1
def core_source(name,ops,ret,mode,x,y):
 params=[{'name':'a','type':'u64'},{'name':'b','type':'u64'}];names=['a','b']+['v'+str(i) for i in range(len(ops))];body=[]
 for i,v in enumerate((x,y)):
  if mode&(1<<i):names[i]='literal'+str(i);body.append({'op':'const','args':[],'out':[{'name':names[i],'type':'u64'}],'attrs':{'value':v}})
 body += [{'op':OP[op],'args':[names[a],names[b]],'out':[{'name':names[i+2],'type':'u64'}],'attrs':{}} for i,(op,a,b) in enumerate(ops)]
 return verify_program({'schema':'hepta.hia.program.v8','module':'dag_constant_fixture','exports':[name],'functions':[{'name':name,'params':params,'returns':['u64'],'effects':[],'entry':'entry','blocks':[{'id':'entry','params':params,'ops':body,'term':{'op':'ret','values':[names[ret]]}}]}]})
def calc(op,a,b):return {1:lambda:a+b,2:lambda:a-b,3:lambda:a*b,4:lambda:a&b,5:lambda:a|b,6:lambda:a^b}[op]()
def expected(ops,ret,mode,x,y,a,b):
 def const(v):return z3.BitVecVal(v,64) if isinstance(a,z3.BitVecRef) else v
 v=[const(x) if mode&1 else a,const(y) if mode&2 else b]
 for op,u,w in ops:v.append(calc(op,v[u],v[w]))
 return v[ret]
def decode(code,a,b):
 regs={7:a,6:b};i=0;ops=[]
 while i<len(code):
  if code[i]==195:assert i==len(code)-1;return regs[0],ops
  rex=code[i]
  if rex in (65,69) or 184<=rex<=191 or rex==49:
   pref=rex in (65,69);op=code[i+1] if pref else rex;high=8 if pref else 0
   if 184<=op<=191:
    assert not pref or rex==65
    dst=op-184+high;assert dst in (0,1,2,6,7,8);pos=i+2 if pref else i+1;assert pos+4<=len(code)
    v=int.from_bytes(code[pos:pos+4],'little');regs[dst]=z3.BitVecVal(v,64);ops.append(('mov32',dst,v));i=pos+4;continue
   assert op==49 and (not pref or rex==69)
   m=code[i+2 if pref else i+1];assert m>>6==3 and (m&7)==((m>>3)&7)
   dst=(m&7)+high;assert dst in (0,1,2,6,7,8);regs[dst]=z3.BitVecVal(0,64);ops.append(('xor32zero',dst,0));i+=3 if pref else 2;continue
  assert rex&0xf8==0x48 and i+2<len(code) and rex&2==0
  opcode=code[i+1]
  if opcode==199:
   assert rex&4==0 and i+7<=len(code);m=code[i+2];assert m>>6==3 and (m>>3)&7==0
   dst=(m&7)+(8 if rex&1 else 0);assert dst in (0,1,2,6,7,8);v=int.from_bytes(code[i+3:i+7],'little',signed=True)&MASK
   regs[dst]=z3.BitVecVal(v,64);ops.append(('movsign32',dst,v));i+=7;continue
  if 184<=opcode<=191:
   assert rex&4==0 and i+10<=len(code);dst=(opcode-184)+(8 if rex&1 else 0);assert dst in (0,1,2,6,7,8)
   v=int.from_bytes(code[i+2:i+10],'little');regs[dst]=z3.BitVecVal(v,64);ops.append(('movabs',dst,v));i+=10;continue
  mul=opcode==15
  if mul:assert code[i+2]==175 and i+3<len(code)
  m=code[i+3 if mul else i+2];assert m>>6==3
  r=((m>>3)&7)+(8 if rex&4 else 0);s=(m&7)+(8 if rex&1 else 0)
  if mul:assert r in (0,1,2,8) and r in regs and s in regs;regs[r]=regs[r]*regs[s];ops.append(('imul',r,s));i+=4;continue
  assert s in (0,1,2,8) and r in regs
  if opcode==137:regs[s]=regs[r]
  else:
   op={1:1,41:2,33:4,9:5,49:6}[opcode];assert s in regs;regs[s]=calc(op,regs[s],regs[r])
  ops.append((opcode,s,r));i+=3
 raise AssertionError('missing RET')
rng=random.Random(202612241752);prior=json.loads((BASE/'actual.json').read_bytes());old={r['name']:r for r in json.loads((OLD/'actual.json').read_bytes())['actual_cases']};pool=prior['actual_cases'];selected=[]
for n in (1,2,3,4):selected+=rng.sample([r for r in pool if len(r['ops'])==n],24)
a,b=z3.BitVecs('a b',64);report=[];data=[];invalid=[];mutants=[]
literals=[0,1,2,255,256,0xffffffff,1<<32,1<<63,MASK]
for j,r in enumerate(selected):
 for mode in range(4):
  x=rng.choice(literals) if mode&1 else 0;y=rng.choice(literals) if mode&2 else 0
  if mode&1 and j%2:x=rng.getrandbits(64)
  if mode&2 and j%3:y=rng.getrandbits(64)
  d=r['descriptor'];ops=r['ops'];ret=r['result'];name=f'const_{j}_{mode}';core=core_source(name,ops,ret,mode,x,y)
  assert old[name]['core_sha256']==core.sha256;n=ask(d,mode,x,y,0);assert 1<=n<=64;code=bytes(ask(d,mode,x,y,i) for i in range(1,n+1));assert ask(d,mode,x,y,n+1)==0xffffffff
  got,decoded=decode(code,a,b);want=expected(ops,ret,mode,x,y,a,b);s=z3.Solver();s.set(timeout=10000);s.add(got!=want);assert s.check()==z3.unsat,(name,d)
  report.append({'name':name,'desc':d,'mode':mode,'literal_a':x,'literal_b':y,'core_sha256':core.sha256,'source_bytes':len(core.canonical_bytes),'code_hex':code.hex(),'proof':'unsat','proof_sha256':sha(s.to_smt2().encode()),'decoded':decoded})
  data.append((name,ops,ret,mode,x,y,code))
  if mode==3:
   bad=bytearray(code);kind=decoded[0][0]
   if kind=='xor32zero':bad=bytearray(b'\xb8\x01\x00\x00\x00\xc3')
   elif kind=='mov32':bad[1]^=1
   elif kind=='movsign32':bad[3]^=1
   else:assert kind=='movabs';bad[2]^=1
   got2,_=decode(bad,a,b);q=z3.Solver();q.add(got2!=want);assert q.check()==z3.sat;mutants.append({'name':name,'mutant':bad.hex(),'SAT':True})
  for opts in ((4,0,0),(mode|4,x,y),(0,1,0),(0,0,1)):
   assert ask(d,*opts,0)==0xffffffff and ask(d,*opts,1)==0xffffffff;invalid.append((d,*opts))
  bad=d|(1<<(6+9*len(ops)));assert ask(bad,mode,x,y,0)==0xffffffff and ask(bad,mode,x,y,1)==0xffffffff;invalid.append((bad,mode,x,y))
assert len(data)==384
# Exact boundary source substitutions in an ordinary graph, result is literal parameter 0.
for j,x in enumerate((0,1,0x7fffffff,0x80000000,0xffffffff,0x100000000,0xffffffff7fffffff,0xffffffff80000000,0xffffffff80000001,MASK)):
 d=1|(1<<6);ops=[(1,0,0)];ret=0;mode=1;y=0;name=f'edge_{j}'
 core=core_source(name,ops,ret,mode,x,y);n=ask(d,mode,x,y,0);code=bytes(ask(d,mode,x,y,i) for i in range(1,n+1));assert ask(d,mode,x,y,n+1)==0xffffffff
 got,decoded=decode(code,a,b);s=z3.Solver();s.add(got!=z3.BitVecVal(x,64));assert s.check()==z3.unsat
 report.append({'name':name,'desc':d,'mode':mode,'literal_a':x,'literal_b':y,'core_sha256':core.sha256,'source_bytes':len(core.canonical_bytes),'code_hex':code.hex(),'proof':'unsat','proof_sha256':sha(s.to_smt2().encode()),'decoded':decoded});data.append((name,ops,ret,mode,x,y,code))
assert len(data)==394
exports={};modules=[]
for start in range(0,len(data),96):
 part=data[start:start+96];blob=bytearray();syms=[]
 for name,ops,ret,mode,x,y,code in part:syms.append({'name':name,'offset':len(blob),'size':len(code),'global':True});blob.extend(code)
 obj=write_elf_object(bytes(blob),syms,[]);objpath=D/f'dag_module_{start}.o';objpath.write_bytes(obj);sopath=D/f'dag_module_{start}.so';subprocess.run(['cc','-shared','-Wl,-z,noexecstack','-o',str(sopath),str(objpath)],check=True,timeout=20);local=load(sopath,[r[0] for r in part]);exports.update(local);modules.append({'start':start,'exports':len(local),'text_bytes':len(blob),'object_sha256':sha(obj),'linked_sha256':sha(sopath.read_bytes())})
obs=load(D/'observer.so',['check_entry'])['check_entry'];obs.argtypes=[ctypes.c_void_p,ctypes.c_uint64,ctypes.c_uint64,ctypes.c_uint64,ctypes.POINTER(ctypes.c_uint64)];obs.restype=ctypes.c_uint32
calls=0;digest=hashlib.sha256()
for name,ops,ret,mode,x,y,code in data:
 ptr=ctypes.cast(exports[name],ctypes.c_void_p);assert ctypes.string_at(ptr,len(code))==code
 for a,b in list(itertools.product((0,1,2,1<<63,MASK),repeat=2))+[(rng.getrandbits(64),rng.getrandbits(64)) for _ in range(32)]:
  out=ctypes.c_uint64(0xa5a5a5a5a5a5a5a5);want=expected(ops,ret,mode,x,y,a,b)&MASK
  assert obs(ptr,a,b,0x123456789abcdef0,ctypes.byref(out))==1 and out.value==want;calls+=1;digest.update(struct.pack('<QQQ',a,b,out.value))
 assert ctypes.string_at(ptr,len(code))==code
for fd,dll,fs,raw in live:verify_loaded_symbols(fd,fs);assert os.pread(fd,len(raw)+1,0)==raw
result={'schema':'hepta.audit.x64-pure-native-dag-compact-constant-plan.v1','source_sha256':sha((D/'dag_compact_constant_planner.hepta').read_bytes()),'core_sha256':p.sha256,'planner_object_sha256':sha((D/'planner.o').read_bytes()),'actual_native_queries':native_queries,'actual_invalid_controls':len(invalid),'actual_constant_mode_cases':len(data),'actual_all_input_refinement_unsat':len(data),'actual_semantic_mutants_sat':len(mutants),'actual_target_ABI_calls':calls,'actual_output_digest':digest.hexdigest(),'independent_modules':modules,'actual_cases':report,'original_same_384_text_bytes':sum(len(bytes.fromhex(r['code_hex'])) for r in old.values()),'new_same_384_text_bytes':sum(len(bytes.fromhex(r['code_hex'])) for r in report if r['name'] in old),'same_384_smaller':sum(len(bytes.fromhex(r['code_hex']))<len(bytes.fromhex(old[r['name']]['code_hex'])) for r in report if r['name'] in old),'same_384_larger':sum(len(bytes.fromhex(r['code_hex']))>len(bytes.fromhex(old[r['name']]['code_hex'])) for r in report if r['name'] in old),'mutants_not_executed':mutants,'scope':'explicit bounded pure two-parameter Core DAG with zero/one/two full u64 literal substitutions; native constant propagation, minimal zero/zero-extended32/sign-extended32/full64 immediate encoding. Not general syntax/backend, no installation.'}
(D/'actual.json').write_text(json.dumps(result,sort_keys=True,indent=2)+'\n');print(json.dumps({k:v for k,v in result.items() if k not in ('actual_cases','mutants_not_executed')},sort_keys=True))
