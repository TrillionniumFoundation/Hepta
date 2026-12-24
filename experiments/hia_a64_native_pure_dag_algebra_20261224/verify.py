"""Native HIA AArch64 word planner and actual supplied-code independent direct proof."""
from pathlib import Path
import ctypes,hashlib,json,os,random,struct,sys
import z3
CORE,D,X64,BASE=map(Path,sys.argv[1:5]);sys.path.insert(0,str(CORE.resolve()))
from hepta.hia_program import verify_program
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program_native import emit_program_machine
from hepta.hia_program_aarch64_direct import emit_program_aarch64_direct
from hepta.hia_machine_aarch64_elf import write_elf_object
from hepta.hia_program_selfhost import _sealed_executable
from hepta.native_mapping_identity import verify_loaded_symbols
sha=lambda b:hashlib.sha256(b).hexdigest()
p=assemble_program((D/'dag_a64_algebra_planner.hepta').read_bytes());assert p.sha256=='3011b028cb0ca8e2363312e5112d8715f946f69a8e07bc4149318107bdd21e0a'
assert emit_program_machine(p).object_bytes==(D/'planner.x64.o').read_bytes() and emit_program_aarch64_direct(p).object_bytes==(D/'planner.a64.o').read_bytes()
raw=(D/'planner.so').read_bytes();fd,_=_sealed_executable(raw);assert os.pread(fd,len(raw)+1,0)==raw;dll=ctypes.CDLL('/proc/self/fd/'+str(fd),mode=os.RTLD_LOCAL|os.RTLD_NOW);f=dll.plan_word;f.argtypes=[ctypes.c_uint64]*2;f.restype=ctypes.c_uint64;verify_loaded_symbols(fd,{'plan_word':f})
queries=[]
def ask(desc,i):
 result=f(desc,i);queries.append((desc,i,result));return result
OP={1:'int.add.wrap',2:'int.sub.wrap',3:'int.mul.wrap',4:'bit.and',5:'bit.or',6:'bit.xor'};MASK=(1<<64)-1
def core_source(name,ops,ret):
 params=[{'name':'a','type':'u64'},{'name':'b','type':'u64'}];names=['a','b']+['v'+str(i) for i in range(len(ops))]
 return verify_program({'schema':'hepta.hia.program.v8','module':'dag_fixture','exports':[name],'functions':[{'name':name,'params':params,'returns':['u64'],'effects':[],'entry':'entry','blocks':[{'id':'entry','params':params,'ops':[{'op':OP[op],'args':[names[a],names[b]],'out':[{'name':names[i+2],'type':'u64'}],'attrs':{}} for i,(op,a,b) in enumerate(ops)],'term':{'op':'ret','values':[names[ret]]}}]}]})
def calc(op,a,b):return {1:lambda:a+b,2:lambda:a-b,3:lambda:a*b,4:lambda:a&b,5:lambda:a|b,6:lambda:a^b}[op]()
def expected(ops,ret,a,b):
 v=[a,b]
 for op,x,y in ops:v.append(calc(op,v[x],v[y]))
 return v[ret]
def decode(words,a,b):
 regs={0:a,1:b,31:z3.BitVecVal(0,64) if isinstance(a,z3.BitVecRef) else 0};records=[]
 for j,w in enumerate(words):
  if w==0xd65f03c0:assert j==len(words)-1;return regs[0],records
  base=w&0xffe0fc00;dst=w&31;ra=(w>>5)&31;rb=(w>>16)&31
  op={0x8b000000:1,0xcb000000:2,0x9b007c00:3,0x8a000000:4,0xaa000000:5,0xca000000:6}[base]
  assert ra in regs and rb in regs
  if dst==0:assert j==len(words)-2
  else:assert dst in (9,10,11,12) and dst not in regs
  regs[dst]=calc(op,regs[ra],regs[rb]);records.append((op,dst,ra,rb))
 raise AssertionError('missing RET')
previous=json.loads((X64/'actual.json').read_bytes());baseline=json.loads((BASE/'generation.json').read_bytes());old={r['descriptor']:r for r in baseline['actual_cases']};cases=previous['actual_cases'];a,b=z3.BitVecs('a b',64);report=[];data=[];valid=set()
for r in cases:
 name=r['name'];d=r['descriptor'];ops=r['ops'];ret=r['result'];valid.add(d);assert core_source(name,ops,ret).sha256==r['core_sha256']
 n=ask(d,0);assert 1<=n<=6
 words=[ask(d,i) for i in range(1,n+1)];assert all(0<=w<=0xffffffff for w in words) and ask(d,n+1)==0xffffffff
 got,decoded=decode(words,a,b);want=expected(ops,ret,a,b);s=z3.Solver();s.set(timeout=10000);s.add(got!=want);assert s.check()==z3.unsat,d
 report.append({'name':name,'descriptor':d,'core_sha256':r['core_sha256'],'words':[f'{w:08x}' for w in words],'decoded':decoded,'proof':'unsat','proof_sha256':sha(s.to_smt2().encode())})
 data.append((name,ops,ret,words))
invalid=set([0,5,6,7,1|(7<<3)])
for r in cases:
 d=r['descriptor'];n=len(r['ops']);invalid.add(d|(1<<(6+9*n)));invalid.add((d&~(7<<3))|(7<<3));invalid.add(d&~(7<<6));invalid.add((d&~(7<<9))|(7<<9))
invalid-=valid;assert len(invalid)==previous['actual_invalid_descriptors']
for d in sorted(invalid):assert ask(d,0)==0xffffffff and ask(d,1)==0xffffffff
mutants=[]
for name,ops,ret,words in data:
 if len(ops)!=1 or ret!=2 or ops[0][0] not in (1,2,4,5,6):continue
 bad=list(words)
 if len(bad)<2:continue
 orig=bad[0]&0x001f03ff;bad[0]=orig|(0xca000000 if ops[0][0]!=6 else 0x8b000000)
 try:got,_=decode(bad,a,b)
 except (AssertionError,KeyError):continue
 s=z3.Solver();s.add(got!=expected(ops,ret,a,b));status=s.check()
 if status==z3.sat:mutants.append({'name':name,'words':[f'{w:08x}' for w in bad],'proof':'sat','a':s.model().eval(a,model_completion=True).as_long(),'b':s.model().eval(b,model_completion=True).as_long()})
assert len(mutants)>=4
modules=[]
rng=random.Random(202612241737)
for start in range(0,len(data),96):
 part=data[start:start+96];blob=bytearray();syms=[];fixtures=[]
 for idx,(name,ops,ret,words) in enumerate(part):
  code=struct.pack('<'+'I'*len(words),*words);syms.append({'name':name,'offset':len(blob),'size':len(code),'global':True});blob.extend(code)
  for x in (0,1,2,1<<63,MASK):
   for y in (0,1,2,1<<63,MASK):fixtures.append((idx,x,y,expected(ops,ret,x,y)&MASK))
  for _ in range(32):
   x=rng.getrandbits(64);y=rng.getrandbits(64);fixtures.append((idx,x,y,expected(ops,ret,x,y)&MASK))
 obj=write_elf_object(bytes(blob),syms,[]);objpath=D/f'dag_module_{start}.o';objpath.write_bytes(obj)
 (D/f'dag_module_{start}.fixture').write_bytes(b'HIADAGA1'+struct.pack('<QQ',len(fixtures),len(part))+b''.join(struct.pack('<4Q',*r) for r in fixtures))
 header='\n'.join('extern uint64_t '+x[0]+'(uint64_t,uint64_t);' for x in part)+'\nstatic const leaf_fn funcs[]={'+','.join(x[0] for x in part)+'};\n'
 (D/f'dag_module_{start}.h').write_text(header)
 modules.append({'start':start,'symbols':len(part),'text_bytes':len(blob),'object_sha256':sha(obj),'fixture_sha256':sha((D/f'dag_module_{start}.fixture').read_bytes()),'calls':len(fixtures),'anchor':part[0][0]})
(D/'planner.fixture').write_bytes(b'HIAPLAN1'+struct.pack('<QQ',len(queries),1)+b''.join(struct.pack('<4Q',0,d,q,result) for d,q,result in queries))
verify_loaded_symbols(fd,{'plan_word':f});assert os.pread(fd,len(raw)+1,0)==raw
v={'schema':'hepta.audit.aarch64-native-pure-dag-algebra-plan.v1','source_sha256':sha((D/'dag_a64_algebra_planner.hepta').read_bytes()),'planner_core_sha256':p.sha256,'planner_x64_object_sha256':sha((D/'planner.x64.o').read_bytes()),'planner_a64_object_sha256':sha((D/'planner.a64.o').read_bytes()),'actual_x64_native_planner_queries':len(queries),'actual_invalid_descriptors':len(invalid),'all_input_actual_direct_refinement_unsat':len(data),'actual_nonexecuted_mutants_sat':len(mutants),'actual_cases':report,'mutants':mutants,'modules':modules,'planner_fixture_sha256':sha((D/'planner.fixture').read_bytes()),'previous_text_bytes':sum(m['text_bytes'] for m in baseline['modules']),'actual_text_bytes':sum(m['text_bytes'] for m in modules),'strictly_smaller_cases':sum(len(r['words'])<len(old[r['descriptor']]['words']) for r in report),'strictly_larger_cases':sum(len(r['words'])>len(old[r['descriptor']]['words']) for r in report),'scope':'same exact 372 pure Core DAG source descriptors; native HIA pure identity/zero propagation, canonical aliases, backward dependency elimination of unreachable total operations, direct final result register, independent actual machine proof and guest.'}
(D/'generation.json').write_text(json.dumps(v,sort_keys=True,indent=2)+'\n')
print(json.dumps({k:x for k,x in v.items() if k not in ('actual_cases','mutants')},sort_keys=True))
