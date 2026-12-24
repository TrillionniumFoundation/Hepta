"""Actual native HIA four-arg conditional DAG x64 bytes with flags decoder and ABI proof."""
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
p=assemble_program((D/'conditional_dependency.hepta').read_bytes());assert p.sha256=='68fa64617ea3e4e26ccfaaac2f7280c2b6a6ce5b08e96ac129904d29d4051879' and emit_program_machine(p).object_bytes==(D/'planner.o').read_bytes()
live=[]
def load(path,names):
 raw=path.read_bytes();fd,_=_sealed_executable(raw);assert os.pread(fd,len(raw)+1,0)==raw;dll=ctypes.CDLL('/proc/self/fd/'+str(fd),mode=os.RTLD_LOCAL|os.RTLD_NOW);fs={n:getattr(dll,n) for n in names};verify_loaded_symbols(fd,fs);live.append((fd,dll,fs,raw));return fs
f=load(D/'planner.so',['plan_byte'])['plan_byte'];f.argtypes=[ctypes.c_uint64]*2;f.restype=ctypes.c_uint64;queries=0
def ask(desc,i):
 global queries
 queries+=1;return f(desc,i)
OP={1:'int.add.wrap',2:'int.sub.wrap',3:'int.mul.wrap',4:'bit.and',5:'bit.or',6:'bit.xor'};MASK=(1<<64)-1
def encode(rows,ret):return len(rows)|(ret<<2)|sum((op|(a<<4)|(b<<7)|(c<<10)|(d<<13))<<(5+16*i) for i,(op,a,b,c,d) in enumerate(rows))
def core(name,rows,ret):
 params=[{'name':x,'type':'u64'} for x in ('a','b','c','d')];names=['a','b','c','d']+['v'+str(i) for i in range(len(rows))];body=[]
 for i,(op,a,b,c,d) in enumerate(rows):
  out=names[i+4]
  if op<=6:body.append({'op':OP[op],'args':[names[a],names[b]],'out':[{'name':out,'type':'u64'}],'attrs':{}})
  else:
   aa,bb=names[a],names[b]
   if op==8:
    for x,n in ((aa,'sa'+str(i)),(bb,'sb'+str(i))):body.append({'op':'int.cast','args':[x],'out':[{'name':n,'type':'i64'}],'attrs':{'mode':'wrap'}})
    aa,bb='sa'+str(i),'sb'+str(i)
   cond='cond'+str(i);body.extend([{'op':'compare.lt','args':[aa,bb],'out':[{'name':cond,'type':'bool'}],'attrs':{}},{'op':'select','args':[cond,names[c],names[d]],'out':[{'name':out,'type':'u64'}],'attrs':{}}])
 return verify_program({'schema':'hepta.hia.program.v8','module':'conditional_fixture','exports':[name],'functions':[{'name':name,'params':params,'returns':['u64'],'effects':[],'entry':'entry','blocks':[{'id':'entry','params':params,'ops':body,'term':{'op':'ret','values':[names[ret]]}}]}]})
def calc(op,a,b):return {1:lambda:a+b,2:lambda:a-b,3:lambda:a*b,4:lambda:a&b,5:lambda:a|b,6:lambda:a^b}[op]()
def expected(rows,ret,values):
 v=list(values);symbolic=isinstance(v[0],z3.BitVecRef)
 for op,a,b,c,d in rows:
  if op<=6:r=calc(op,v[a],v[b])
  elif symbolic:r=z3.If(z3.ULT(v[a],v[b]) if op==7 else v[a]<v[b],v[c],v[d])
  else:
   signed=lambda x:x if x<1<<63 else x-(1<<64)
   cond=v[a]<v[b] if op==7 else signed(v[a])<signed(v[b]);r=v[c] if cond else v[d]
  v.append(r if symbolic else r&MASK)
 return v[ret]
def decode(code,values):
 regs=dict(zip((7,6,2,1),values));i=0;ops=[];flags=None
 while i<len(code):
  if code[i]==195:assert i==len(code)-1;return regs[0],ops
  rex=code[i];assert rex&0xf8==0x48 and i+2<len(code) and rex&2==0
  opcode=code[i+1];multi=opcode==15;ext=code[i+2] if multi else 0
  if multi:assert ext in (175,66,76) and i+3<len(code)
  m=code[i+3 if multi else i+2];assert m>>6==3
  r=((m>>3)&7)+(8 if rex&4 else 0);s=(m&7)+(8 if rex&1 else 0)
  if multi:
   assert r in (0,1,2,6,7,8,9) and r in regs and s in regs
   if ext==175:regs[r]=regs[r]*regs[s];flags=None
   else:
    assert flags is not None;fa,fb=flags;regs[r]=z3.If(z3.ULT(fa,fb) if ext==66 else fa<fb,regs[s],regs[r])
   ops.append((ext,r,s));i+=4;continue
  if opcode==57:
   assert s in regs and r in regs;flags=(regs[s],regs[r]);ops.append(('cmp',s,r));i+=3;continue
  assert s in (0,1,2,6,7,8,9) and r in regs
  if opcode==137:regs[s]=regs[r]
  else:assert s in regs;regs[s]=calc({1:1,41:2,33:4,9:5,49:6}[opcode],regs[s],regs[r]);flags=None
  ops.append((opcode,s,r));i+=3
 raise AssertionError('RET absent')
rng=random.Random(202612241802);cases={}
for op in (7,8):
 for a,b in itertools.product(range(4),repeat=2):
  for c,d in ((0,1),(2,3),(3,0)):
   rows=[(op,a,b,c,d)];cases[encode(rows,4)]=(rows,4)
for n in (1,2,3):
 for _ in range(96):
  rows=[]
  for i in range(n):
   op=rng.randrange(1,9);a,b=rng.randrange(i+4),rng.randrange(i+4);c,d=(rng.randrange(i+4),rng.randrange(i+4)) if op>=7 else (0,0);rows.append((op,a,b,c,d))
  # Ensure mixed control coverage for multiple rows.
  if n>1 and all(x[0]<7 for x in rows):
   op=7+(n%2);rows[-1]=(op,0,1,2,3)
  ret=rng.randrange(n+4);cases[encode(rows,ret)]=(rows,ret)
prior=json.loads((BASE/'actual.json').read_bytes());old={r['desc']:r for r in prior['actual_cases']};assert set(old)==set(cases)
vars=z3.BitVecs('a b c d',64);report=[];data=[];invalid=set([0,7<<2]);mutants=[]
for idx,(desc,(rows,ret)) in enumerate(cases.items()):
 name=f'conditional_{idx}';source=core(name,rows,ret);assert source.sha256==old[desc]['core_sha256'];n=ask(desc,0);assert 1<=n<=34
 code=bytes(ask(desc,i) for i in range(1,n+1));assert ask(desc,n+1)==0xffffffff
 got,decode_ops=decode(code,vars);want=expected(rows,ret,vars);s=z3.Solver();s.set(timeout=10000);s.add(got!=want);assert s.check()==z3.unsat,(desc,s.check())
 report.append({'name':name,'desc':desc,'ops':rows,'result':ret,'core_sha256':source.sha256,'code_hex':code.hex(),'actual_decoded':decode_ops,'proof':'unsat','proof_sha256':sha(s.to_smt2().encode())});data.append((name,rows,ret,code))
 invalid.add(desc|(1<<(5+16*len(rows))));invalid.add((desc&~(15<<5))|(15<<5));invalid.add((desc&~(7<<9))|(7<<9))
 if rows[0][0]<=6:invalid.add(desc|(1<<15))
 else:invalid.add((desc&~(7<<15))|(7<<15))
 if len(rows)==1 and rows[0][0]>=7 and ret==4:
  bad=bytearray(code);i=code.find(b'\x0f\x42');i=i if i>=0 else code.find(b'\x0f\x4c');assert i>=0;bad[i+1]=76 if bad[i+1]==66 else 66
  got,_=decode(bytes(bad),vars);q=z3.Solver();q.add(got!=want);status=q.check()
  if status==z3.sat:mutants.append({'name':name,'machine':bad.hex(),'SAT':True})
invalid-=set(cases)
for d in sorted(invalid):assert ask(d,0)==0xffffffff and ask(d,1)==0xffffffff
assert len(mutants)>=8
exports={};modules=[]
for start in range(0,len(data),96):
 part=data[start:start+96];blob=bytearray();syms=[]
 for name,rows,ret,code in part:syms.append({'name':name,'offset':len(blob),'size':len(code),'global':True});blob.extend(code)
 obj=write_elf_object(bytes(blob),syms,[]);objpath=D/f'dag_module_{start}.o';objpath.write_bytes(obj);sopath=D/f'dag_module_{start}.so';subprocess.run(['cc','-shared','-Wl,-z,noexecstack','-o',str(sopath),str(objpath)],check=True,timeout=20);local=load(sopath,[r[0] for r in part]);exports.update(local);modules.append({'start':start,'exports':len(local),'text_bytes':len(blob),'object_sha256':sha(obj),'linked_sha256':sha(sopath.read_bytes())})
obs=load(D/'observer.so',['check_entry'])['check_entry'];obs.argtypes=[ctypes.c_void_p]+[ctypes.c_uint64]*4+[ctypes.POINTER(ctypes.c_uint64)];obs.restype=ctypes.c_uint32
calls=0;digest=hashlib.sha256()
for name,rows,ret,code in data:
 ptr=ctypes.cast(exports[name],ctypes.c_void_p);assert ctypes.string_at(ptr,len(code))==code
 vals=[(a,b,0x123456789abcdef0,MASK) for a,b in itertools.product((0,1,2,1<<63,MASK),repeat=2)]+[tuple(rng.getrandbits(64) for _ in range(4)) for _ in range(32)]
 for v in vals:
  out=ctypes.c_uint64(0xa5a5a5a5a5a5a5a5);want=expected(rows,ret,v);assert obs(ptr,*v,ctypes.byref(out))==1 and out.value==want,(name,v,out.value,want)
  calls+=1;digest.update(struct.pack('<5Q',*v,out.value))
 assert ctypes.string_at(ptr,len(code))==code
for fd,dll,fs,raw in live:verify_loaded_symbols(fd,fs);assert os.pread(fd,len(raw)+1,0)==raw
result={'schema':'hepta.audit.native-x64-conditional-dag-dependency.v1','source_sha256':sha((D/'conditional_dependency.hepta').read_bytes()),'core_sha256':p.sha256,'planner_object_sha256':sha((D/'planner.o').read_bytes()),'actual_native_queries':queries,'actual_invalid_descriptors':len(invalid),'actual_machine_cases':len(data),'actual_all_input_refinement_unsat':len(data),'actual_semantic_mutants_sat':len(mutants),'actual_ABI_calls':calls,'output_digest':digest.hexdigest(),'modules':modules,'actual_cases':report,'old_text_bytes':sum(len(bytes.fromhex(r['code_hex'])) for r in old.values()),'new_text_bytes':sum(len(bytes.fromhex(r['code_hex'])) for r in report),'smaller':sum(len(bytes.fromhex(r['code_hex']))<len(bytes.fromhex(old[r['desc']]['code_hex'])) for r in report),'larger':sum(len(bytes.fromhex(r['code_hex']))>len(bytes.fromhex(old[r['desc']]['code_hex'])) for r in report),'mutants_not_executed':mutants,'scope':'four u64 params,1–3 total pure arithmetic or explicit signed/unsigned comparison+select operations, no memory/control flow. Actual native HIA backward dependency pruning and condition-aware liveness register reuse; independent conditional flags/machine proof.'}
(D/'actual.json').write_text(json.dumps(result,sort_keys=True,indent=2)+'\n');print(json.dumps({k:v for k,v in result.items() if k not in ('actual_cases','mutants_not_executed')},sort_keys=True))
