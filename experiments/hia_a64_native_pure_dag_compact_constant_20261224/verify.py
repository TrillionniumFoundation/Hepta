"""Actual HIA native A64 constant DAG word planner and independent supplied decoder."""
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
p=assemble_program((D/'dag_a64_compact_constant_planner.hepta').read_bytes());assert p.sha256=='f377a7ca61de0f458d7eba84dce6b36425975104d219957983d557a9c97082b0'
assert emit_program_machine(p).object_bytes==(D/'planner.x64.o').read_bytes() and emit_program_aarch64_direct(p).object_bytes==(D/'planner.a64.o').read_bytes()
raw=(D/'planner.so').read_bytes();fd,_=_sealed_executable(raw);assert os.pread(fd,len(raw)+1,0)==raw;dll=ctypes.CDLL('/proc/self/fd/'+str(fd),mode=os.RTLD_LOCAL|os.RTLD_NOW);f=dll.plan_word;f.argtypes=[ctypes.c_uint64]*5;f.restype=ctypes.c_uint64;verify_loaded_symbols(fd,{'plan_word':f})
queries=[]
def ask(desc,mode,x,y,i):
 value=f(desc,mode,x,y,i);queries.append((desc,mode,x,y,i,value));return value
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
def decode(words,a,b):
 regs={0:a,1:b,31:z3.BitVecVal(0,64)};records=[]
 for j,w in enumerate(words):
  if w==0xd65f03c0:assert j==len(words)-1;return regs[0],records
  imm_base=w&0xff800000;dst=w&31
  if imm_base in (0xd2800000,0xf2800000,0x92800000):
   assert dst in (0,1,9,10,11,12);shift=((w>>21)&3)*16;v=((w>>5)&65535)<<shift
   if imm_base==0xd2800000:regs[dst]=z3.BitVecVal(v,64)
   elif imm_base==0x92800000:regs[dst]=~z3.BitVecVal(v,64)
   else:assert dst in regs;regs[dst]=(regs[dst]&z3.BitVecVal(MASK^(65535<<shift),64))|z3.BitVecVal(v,64)
   records.append(('movz' if imm_base==0xd2800000 else ('movn' if imm_base==0x92800000 else 'movk'),dst,shift,v));continue
  base=w&0xffe0fc00;ra=(w>>5)&31;rb=(w>>16)&31
  op={0x8b000000:1,0xcb000000:2,0x9b007c00:3,0x8a000000:4,0xaa000000:5,0xca000000:6}[base]
  assert ra in regs and rb in regs and dst in (0,9,10,11,12)
  if dst==0:assert j==len(words)-2
  regs[dst]=calc(op,regs[ra],regs[rb]);records.append((op,dst,ra,rb))
 raise AssertionError('missing RET')
previous=json.loads((X64/'actual.json').read_bytes());old={x['name']:x for x in json.loads((BASE/'generation.json').read_bytes())['actual_cases']};a,b=z3.BitVecs('a b',64);report=[];data=[];invalid=[];mutants=[]
for row in previous['actual_cases']:
 name=row['name'];d=row['desc'];mode=row['mode'];x=row['literal_a'];y=row['literal_b'];ops=[((d>>(6+9*i))&7,(d>>(9+9*i))&7,(d>>(12+9*i))&7) for i in range(d&7)];ret=(d>>3)&7;core=core_source(name,ops,ret,mode,x,y);assert core.sha256==row['core_sha256']
 n=ask(d,mode,x,y,0);assert 1<=n<=24;words=[ask(d,mode,x,y,i) for i in range(1,n+1)];assert all(0<=w<=0xffffffff for w in words) and ask(d,mode,x,y,n+1)==0xffffffff
 got,decoded=decode(words,a,b);want=expected(ops,ret,mode,x,y,a,b);s=z3.Solver();s.set(timeout=10000);s.add(got!=want);assert s.check()==z3.unsat,name
 report.append({'name':name,'desc':d,'mode':mode,'literal_a':x,'literal_b':y,'core_sha256':core.sha256,'words':[f'{w:08x}' for w in words],'decoded':decoded,'proof':'unsat','proof_sha256':sha(s.to_smt2().encode())})
 data.append((name,ops,ret,mode,x,y,words))
 if mode==3:
  assert decoded[0][0] in ('movz','movn');bad=list(words);bad[0]^=1<<5;got,_=decode(bad,a,b);q=z3.Solver();q.add(got!=want);assert q.check()==z3.sat;mutants.append({'name':name,'mutant':[f'{w:08x}' for w in bad],'SAT':True})
 for opts in ((4,0,0),(mode|4,x,y),(0,1,0),(0,0,1)):
  assert ask(d,*opts,0)==0xffffffff and ask(d,*opts,1)==0xffffffff;invalid.append((d,*opts))
 bad=d|(1<<(6+9*len(ops)));assert ask(bad,mode,x,y,0)==0xffffffff and ask(bad,mode,x,y,1)==0xffffffff;invalid.append((bad,mode,x,y))
assert len(data)==394 and len(invalid)==1970
modules=[];rng=random.Random(202612241753)
for start in range(0,len(data),96):
 part=data[start:start+96];blob=bytearray();syms=[];fixtures=[]
 for idx,(name,ops,ret,mode,x,y,words) in enumerate(part):
  code=struct.pack('<'+'I'*len(words),*words);syms.append({'name':name,'offset':len(blob),'size':len(code),'global':True});blob.extend(code)
  for a in (0,1,2,1<<63,MASK):
   for b in (0,1,2,1<<63,MASK):fixtures.append((idx,a,b,0,0,0,expected(ops,ret,mode,x,y,a,b)&MASK))
  for _ in range(32):
   a=rng.getrandbits(64);b=rng.getrandbits(64);fixtures.append((idx,a,b,0,0,0,expected(ops,ret,mode,x,y,a,b)&MASK))
 obj=write_elf_object(bytes(blob),syms,[]);objpath=D/f'dag_module_{start}.o';objpath.write_bytes(obj)
 (D/f'dag_module_{start}.fixture').write_bytes(b'HIADAGA1'+struct.pack('<QQ',len(fixtures),len(part))+b''.join(struct.pack('<7Q',*r) for r in fixtures))
 header='\n'.join('extern uint64_t '+r[0]+'(uint64_t,uint64_t);' for r in part)+'\nstatic const uintptr_t funcs[]={'+','.join('(uintptr_t)'+r[0] for r in part)+'};\n';(D/f'dag_module_{start}.h').write_text(header)
 modules.append({'start':start,'symbols':len(part),'text_bytes':len(blob),'object_sha256':sha(obj),'fixture_sha256':sha((D/f'dag_module_{start}.fixture').read_bytes()),'calls':len(fixtures),'anchor':part[0][0]})
(D/'planner.fixture').write_bytes(b'HIAPLAN1'+struct.pack('<QQ',len(queries),1)+b''.join(struct.pack('<7Q',0,*r) for r in queries))
verify_loaded_symbols(fd,{'plan_word':f});assert os.pread(fd,len(raw)+1,0)==raw
v={'schema':'hepta.audit.aarch64-native-pure-dag-compact-constant-plan.v1','source_sha256':sha((D/'dag_a64_compact_constant_planner.hepta').read_bytes()),'planner_core_sha256':p.sha256,'planner_x64_object_sha256':sha((D/'planner.x64.o').read_bytes()),'planner_a64_object_sha256':sha((D/'planner.a64.o').read_bytes()),'actual_x64_native_planner_queries':len(queries),'actual_invalid_controls':len(invalid),'all_input_actual_direct_refinement_unsat':len(data),'actual_nonexecuted_mutants_sat':len(mutants),'actual_cases':report,'original_same_384_text_bytes':sum(4*len(r['words']) for r in old.values()),'new_same_384_text_bytes':sum(4*len(r['words']) for r in report if r['name'] in old),'same_384_smaller':sum(len(r['words'])<len(old[r['name']]['words']) for r in report if r['name'] in old),'same_384_larger':sum(len(r['words'])>len(old[r['name']]['words']) for r in report if r['name'] in old),'mutants':mutants,'modules':modules,'planner_fixture_sha256':sha((D/'planner.fixture').read_bytes()),'scope':'same exact 384 ordinary Core literal graphs +10 boundary graphs; HIA chooses minimal MOVZ/MOVN plus MOVK from exact unsigned source bits, independent actual machine proof.'}
(D/'generation.json').write_text(json.dumps(v,sort_keys=True,indent=2)+'\n');print(json.dumps({k:x for k,x in v.items() if k not in ('actual_cases','mutants')},sort_keys=True))
