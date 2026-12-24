"""Same pure conditional Core graphs to actual HIA-native AArch64 words."""
from pathlib import Path
import ctypes,hashlib,json,os,random,struct,sys,itertools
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
p=assemble_program((D/'conditional_dependency_a64.hepta').read_bytes());assert p.sha256=='d42ec6549fa93402fe4915998c0feb6e0443c2c5abb87d11470948576c20f4d1'
assert emit_program_machine(p).object_bytes==(D/'planner.x64.o').read_bytes() and emit_program_aarch64_direct(p).object_bytes==(D/'planner.a64.o').read_bytes()
raw=(D/'planner.so').read_bytes();fd,_=_sealed_executable(raw);assert os.pread(fd,len(raw)+1,0)==raw;dll=ctypes.CDLL('/proc/self/fd/'+str(fd),mode=os.RTLD_LOCAL|os.RTLD_NOW);f=dll.plan_word;f.argtypes=[ctypes.c_uint64]*2;f.restype=ctypes.c_uint64;verify_loaded_symbols(fd,{'plan_word':f})
queries=[]
def ask(desc,i):
 value=f(desc,i);queries.append((desc,i,value));return value
OP={1:'int.add.wrap',2:'int.sub.wrap',3:'int.mul.wrap',4:'bit.and',5:'bit.or',6:'bit.xor'};MASK=(1<<64)-1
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
def decode(words,values):
 regs=dict(zip(range(4),values));regs[31]=z3.BitVecVal(0,64);records=[];flags=None
 for j,w in enumerate(words):
  if w==0xd65f03c0:assert j==len(words)-1;return regs[0],records
  dst=w&31;ra=(w>>5)&31;rb=(w>>16)&31
  if w&0xffe0fc1f==0xeb00001f:
   assert ra in regs and rb in regs;flags=(regs[ra],regs[rb]);records.append(('cmp',ra,rb));continue
  if w&0xffe00c00==0x9a800000:
   cond=(w>>12)&15;assert cond in (3,11) and ra in regs and rb in regs and dst in (0,9,10,11) and flags is not None
   if dst==0:assert j==len(words)-2
   fa,fb=flags;regs[dst]=z3.If(z3.ULT(fa,fb) if cond==3 else fa<fb,regs[ra],regs[rb]);records.append(('csel',cond,dst,ra,rb));continue
  base=w&0xffe0fc00;op={0x8b000000:1,0xcb000000:2,0x9b007c00:3,0x8a000000:4,0xaa000000:5,0xca000000:6}[base];assert ra in regs and rb in regs
  if dst==0:assert j==len(words)-2
  else:assert dst in (9,10,11) and ra!=31 and rb!=31
  regs[dst]=calc(op,regs[ra],regs[rb]);records.append((op,dst,ra,rb))
 raise AssertionError('missing RET')
previous=json.loads((X64/'actual.json').read_bytes());baseline=json.loads((BASE/'generation.json').read_bytes());old={r['desc']:r for r in baseline['actual_cases']};cases=previous['actual_cases'];vars=z3.BitVecs('a b c d',64);report=[];data=[];invalid=set([0,7<<2]);valid=set();mutants=[]
for r in cases:
 name=r['name'];desc=r['desc'];rows=r['ops'];ret=r['result'];valid.add(desc);assert core(name,rows,ret).sha256==r['core_sha256']
 n=ask(desc,0);assert 1<=n<=8
 words=[ask(desc,i) for i in range(1,n+1)];assert all(0<=w<=0xffffffff for w in words) and ask(desc,n+1)==0xffffffff
 got,decoded=decode(words,vars);want=expected(rows,ret,vars);s=z3.Solver();s.set(timeout=10000);s.add(got!=want);assert s.check()==z3.unsat,name
 report.append({'name':name,'desc':desc,'core_sha256':r['core_sha256'],'words':[f'{w:08x}' for w in words],'decoded':decoded,'proof':'unsat','proof_sha256':sha(s.to_smt2().encode())})
 data.append((name,rows,ret,words))
 invalid.add(desc|(1<<(5+16*len(rows))));invalid.add((desc&~(15<<5))|(15<<5));invalid.add((desc&~(7<<9))|(7<<9))
 if rows[0][0]<=6:invalid.add(desc|(1<<15))
 else:invalid.add((desc&~(7<<15))|(7<<15))
 if len(rows)==1 and rows[0][0]>=7 and ret==4:
  bad=list(words);assert bad[1]&0xffe00c00==0x9a800000;cond=(bad[1]>>12)&15;bad[1]=(bad[1]&~(15<<12))|((11 if cond==3 else 3)<<12)
  got,_=decode(bad,vars);q=z3.Solver();q.add(got!=want);status=q.check()
  if status==z3.sat:mutants.append({'name':name,'words':[f'{w:08x}' for w in bad],'SAT':True})
invalid-=valid;assert len(invalid)==previous['actual_invalid_descriptors']
for desc in sorted(invalid):assert ask(desc,0)==0xffffffff and ask(desc,1)==0xffffffff
assert len(mutants)>=8
modules=[];rng=random.Random(202612241803)
for start in range(0,len(data),96):
 part=data[start:start+96];blob=bytearray();syms=[];fixtures=[]
 for idx,(name,rows,ret,words) in enumerate(part):
  code=struct.pack('<'+'I'*len(words),*words);syms.append({'name':name,'offset':len(blob),'size':len(code),'global':True});blob.extend(code)
  vals=[(a,b,0x123456789abcdef0,MASK) for a,b in itertools.product((0,1,2,1<<63,MASK),repeat=2)]+[tuple(rng.getrandbits(64) for _ in range(4)) for _ in range(32)]
  for v in vals:fixtures.append((idx,*v,0,expected(rows,ret,v)))
 obj=write_elf_object(bytes(blob),syms,[]);objpath=D/f'dag_module_{start}.o';objpath.write_bytes(obj)
 (D/f'dag_module_{start}.fixture').write_bytes(b'HIADAGA1'+struct.pack('<QQ',len(fixtures),len(part))+b''.join(struct.pack('<7Q',*r) for r in fixtures))
 header='\n'.join('extern uint64_t '+r[0]+'(uint64_t,uint64_t,uint64_t,uint64_t);' for r in part)+'\nstatic const uintptr_t funcs[]={'+','.join('(uintptr_t)'+r[0] for r in part)+'};\n';(D/f'dag_module_{start}.h').write_text(header)
 modules.append({'start':start,'symbols':len(part),'text_bytes':len(blob),'object_sha256':sha(obj),'fixture_sha256':sha((D/f'dag_module_{start}.fixture').read_bytes()),'calls':len(fixtures),'anchor':part[0][0]})
(D/'planner.fixture').write_bytes(b'HIAPLAN1'+struct.pack('<QQ',len(queries),1)+b''.join(struct.pack('<7Q',0,desc,q,0,0,0,value) for desc,q,value in queries))
verify_loaded_symbols(fd,{'plan_word':f});assert os.pread(fd,len(raw)+1,0)==raw
v={'schema':'hepta.audit.aarch64-native-conditional-dag-dependency.v1','source_sha256':sha((D/'conditional_dependency_a64.hepta').read_bytes()),'planner_core_sha256':p.sha256,'planner_x64_object_sha256':sha((D/'planner.x64.o').read_bytes()),'planner_a64_object_sha256':sha((D/'planner.a64.o').read_bytes()),'actual_x64_native_planner_queries':len(queries),'actual_invalid_descriptors':len(invalid),'all_input_actual_direct_refinement_unsat':len(data),'actual_nonexecuted_mutants_sat':len(mutants),'actual_cases':report,'old_text_bytes':sum(m['text_bytes'] for m in baseline['modules']),'new_text_bytes':sum(m['text_bytes'] for m in modules),'smaller':sum(len(r['words'])<len(old[r['desc']]['words']) for r in report),'larger':sum(len(r['words'])>len(old[r['desc']]['words']) for r in report),'mutants':mutants,'modules':modules,'planner_fixture_sha256':sha((D/'planner.fixture').read_bytes()),'scope':'same exact ordinary conditional Core graphs; actual HIA native backwards result dependency and direct X0 output with independent compare/condition/result proof. No generic backend or physical qualification.'}
(D/'generation.json').write_text(json.dumps(v,sort_keys=True,indent=2)+'\n');print(json.dumps({k:x for k,x in v.items() if k not in ('actual_cases','mutants')},sort_keys=True))
