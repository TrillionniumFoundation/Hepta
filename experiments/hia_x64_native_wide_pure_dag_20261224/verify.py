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
p=assemble_program((D/'wide_dag.hepta').read_bytes());assert p.sha256=='6ae1b20cf26a77cd995fe224c0891bfb63a2ea19beb955c4194abc1cb00d1a61'
assert emit_program_machine(p).object_bytes==(D/'planner.o').read_bytes()
live=[]
def load(path,names):
 raw=path.read_bytes();fd,_=_sealed_executable(raw);assert os.pread(fd,len(raw)+1,0)==raw;dll=ctypes.CDLL('/proc/self/fd/'+str(fd),mode=os.RTLD_LOCAL|os.RTLD_NOW);fs={n:getattr(dll,n) for n in names};verify_loaded_symbols(fd,fs);live.append((fd,dll,fs,raw));return fs
f=load(D/'planner.so',['plan_byte'])['plan_byte'];f.argtypes=[ctypes.c_uint64]*3;f.restype=ctypes.c_uint64;native_queries=0
def ask(desc,i):
 global native_queries
 native_queries+=1;return f(desc[0],desc[1],i)
OP={1:'int.add.wrap',2:'int.sub.wrap',3:'int.mul.wrap',4:'bit.and',5:'bit.or',6:'bit.xor'}
MASK=(1<<64)-1
def encode(ops,ret):
 n=len(ops);return (n|(ret<<4)|sum((op|(a<<3)|(b<<7))<<(8+11*i) for i,(op,a,b) in enumerate(ops[:5])),sum((op|(a<<3)|(b<<7))<<(11*i) for i,(op,a,b) in enumerate(ops[5:])))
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
  if mul:assert r in (0,1,2,6,7,8,9,10,11) and r in regs and s in regs;regs[r]=regs[r]*regs[s];ops.append(('imul',r,s));i+=4;continue
  assert s in (0,1,2,6,7,8,9,10,11)
  if opcode==49 and r==s:
   regs[s]=z3.BitVecVal(0,64);ops.append((opcode,s,r));i+=3;continue
  assert r in regs
  if opcode==137:regs[s]=regs[r]
  else:
   op={1:1,41:2,33:4,9:5,49:6}[opcode];assert s in regs;regs[s]=calc(op,regs[s],regs[r])
  ops.append((opcode,s,r));i+=3
 raise AssertionError('missing RET')
rng=random.Random(202612241834)
cases={}
previous=json.loads((BASE/'actual.json').read_bytes())
for row in previous['actual_cases']:
 ops=[tuple(op) for op in row['ops']];ret=row['result'];cases[encode(ops,ret)]=(ops,ret)
oldcount=len(cases)
for n in (5,6,7,8):
 for _ in range(100):
  ops=[(rng.randrange(1,7),rng.randrange(i+2),rng.randrange(i+2)) for i in range(n)];ret=rng.randrange(n+2);cases[encode(ops,ret)]=(ops,ret)
 # Long dependency and high live frontier; both order directions for noncommutative operations.
 for op in range(1,7):
  for rotate in range(2):
   ops=[(op,0,1)]
   for i in range(1,n):ops.append((op,i+1,rotate) if rotate==0 else (op,rotate,i+1))
   cases[encode(ops,n+1)]=(ops,n+1)
 # Independent partial values followed by reduction tree.
 for op in range(1,7):
  ops=[(op,0,1),(op,1,0),(op,0,0),(op,1,1)]
  for i in range(4,n):ops.append((op,2+(i-4),3+(i-4))) if i==4 else ops.append((op,i+1,2+(i-4)))
  cases[encode(ops,n+1)]=(ops,n+1)
old={encode([tuple(op) for op in r['ops']],r['result']):r for r in previous['actual_cases']}
a,b=z3.BitVecs('a b',64);report=[];text=bytearray();symbols=[];data=[]
# Independently check the only algebraic equivalences used by canonicalization.
# Canonical form is object-level AST with exact operator and width. Only binary
# commutative operand swaps are normalized; no reassociation, cancellation,
# weakening, or solver timeout reclassification.
COMM={z3.Z3_OP_BADD,z3.Z3_OP_BMUL,z3.Z3_OP_BAND,z3.Z3_OP_BOR,z3.Z3_OP_BXOR}
lemma=[]
for op in (1,3,4,5,6):
 q=z3.Solver();q.add(calc(op,a,b)!=calc(op,b,a));assert q.check()==z3.unsat
 lemma.append({'op':op,'status':'unsat','proof_sha256':sha(q.to_smt2().encode())})
lemma_xor=z3.Solver();lemma_xor.add((a^a)!=z3.BitVecVal(0,64));assert lemma_xor.check()==z3.unsat
lemma.append({'op':'xor_self','status':'unsat','proof_sha256':sha(lemma_xor.to_smt2().encode())})
def canonical(e):
 assert z3.is_bv(e) and e.size()==64
 if z3.is_const(e):return ('leaf',e.sexpr())
 k=e.decl().kind();assert k in COMM|{z3.Z3_OP_BSUB} and e.num_args()==2
 args=[canonical(x) for x in e.children()]
 if k in COMM:args.sort(key=repr)
 if k==z3.Z3_OP_BXOR and args[0]==args[1]:return ('leaf',z3.BitVecVal(0,64).sexpr())
 return (k,*args)
direct_unknown=[]

for j,(d,(ops,ret)) in enumerate(cases.items()):
 name='dag_'+str(j);source=core_source(name,ops,ret);n=ask(d,0);assert 1<=n<=60
 code=bytes(ask(d,i) for i in range(1,n+1));assert ask(d,n+1)==0xffffffff
 got,decoded=decode(code,a,b);want=expected(ops,ret,a,b)
 normal_got=canonical(got);normal_want=canonical(want);assert normal_got==normal_want,(d,normal_got,normal_want)
 s=z3.Solver();s.set(timeout=1500);s.add(got!=want);status=s.check();assert status in (z3.unsat,z3.unknown),(d,status)
 if status==z3.unknown:direct_unknown.append({'descriptor':list(d),'reason':s.reason_unknown(),'proof_sha256':sha(s.to_smt2().encode()),'canonical_ast_sha256':sha(repr(normal_got).encode())})
 if d in old:assert old[d]['core_sha256']==source.sha256
 report.append({'name':name,'descriptor':list(d),'ops':ops,'result':ret,'core_sha256':source.sha256,'source_bytes':len(source.canonical_bytes),'code_hex':code.hex(),'proof':str(status),'equal_independent_commutative_normal_form':True,'normal_form_sha256':sha(repr(normal_got).encode()),'proof_sha256':sha(s.to_smt2().encode()),'decoded_instructions':decoded})
 symbols.append({'name':name,'offset':len(text),'size':len(code),'global':True});text.extend(code);data.append((name,ops,ret,code))
invalid={(0,0),(9,0),(15,0),(1|(15<<4),0),(1,1)}
for d,(ops,ret) in cases.items():
 lo,hi=d;n=len(ops)
 if n<=5:invalid.add((lo|(1<<(8+11*n)),hi))
 else:invalid.add((lo,hi|(1<<(11*(n-5)))))
 invalid.add(((lo&~(15<<4))|(15<<4),hi));invalid.add((lo&~(7<<8),hi));invalid.add(((lo&~(15<<11))|(15<<11),hi))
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
result={'schema':'hepta.audit.x64-pure-native-wide-dag.v1','actual_source_sha256':sha((D/'wide_dag.hepta').read_bytes()),'actual_planner_core_sha256':p.sha256,'planner_object_sha256':sha((D/'planner.o').read_bytes()),'actual_native_queries':native_queries,'actual_invalid_descriptors':len(invalid),'actual_machine_cases':len(data),'actual_all_input_direct_refinement_unsat':len(data)-len(direct_unknown),'actual_direct_refinement_unknown':len(direct_unknown),'direct_unknown_receipts':direct_unknown,'actual_independent_structural_all_input_equivalent':len(data),'commutative_lemma_proofs':lemma,'actual_semantic_mutants_sat':len(mutants),'actual_target_ABI_calls':calls,'actual_output_digest':digest.hexdigest(),'actual_generated_text_bytes':len(text),'independent_modules':modules,'previous_cases_reverified':oldcount,'new_wider_cases':len(data)-oldcount,'max_operations':8,'previous_original_scope_unchanged':True,'actual_cases':report,'semantic_mutants_not_executed':mutants,'scope':'separate two-word bounded pure scalar descriptor 1..8 SSA ops; HIA native dependency pruning and caller register allocation; actual independent decoded machine proof and ABI. No general parser/default backend/production.'}
(D/'actual.json').write_text(json.dumps(result,sort_keys=True,indent=2)+'\n');print(json.dumps({k:v for k,v in result.items() if k not in ('actual_cases','semantic_mutants_not_executed')},sort_keys=True))
