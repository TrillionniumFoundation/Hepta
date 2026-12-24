"""Native HIA weighted finite profile choice on prior and fresh ordinary bounded DAGs."""
from pathlib import Path
import ctypes,hashlib,json,os,random,struct,subprocess,sys,time,copy
import z3
CORE,D,*P=map(Path,sys.argv[1:]);sys.path.insert(0,str(CORE.resolve()));assert len(P)==4
from hepta.hia_program import verify_program
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program_native import emit_program_machine
from hepta.hia_machine_elf import write_elf_object
from hepta.hia_program_selfhost import _sealed_executable
from hepta.native_mapping_identity import verify_loaded_symbols
sha=lambda b:hashlib.sha256(b).hexdigest()
p=assemble_program((D/'context_planner.hepta').read_bytes());assert p.sha256=='16673a9b3e3fac60e1827464007abe78c121eef55b0a0dc69c33eb7f7775c8f2' and emit_program_machine(p).object_bytes==(D/'planner.o').read_bytes()
source_files=['dag_planner.hepta','dag_live_planner.hepta','dag_dependency_planner.hepta','dag_algebra_planner.hepta'];fmap={f['name']:f for f in p.as_dict()['functions']};sources=[];exact_count=0
for i,(path,src) in enumerate(zip(P,source_files)):
 old=assemble_program((path/src).read_bytes()).as_dict();names={f['name']:f'profile{i}_'+f['name'] for f in old['functions']}
 for f in old['functions']:
  f=copy.deepcopy(f);f['name']=names[f['name']]
  for block in f['blocks']:
   for op in block['ops']:
    if op['op']=='call':op['attrs']['function']=names[op['attrs']['function']]
  assert fmap[f['name']]==f;exact_count+=1
 sources.append({'source':sha((path/src).read_bytes()),'exact_functions':len(old['functions'])})
live=[]
def load(path,names):
 raw=path.read_bytes();fd,_=_sealed_executable(raw);assert os.pread(fd,len(raw)+1,0)==raw;dll=ctypes.CDLL('/proc/self/fd/'+str(fd),mode=os.RTLD_LOCAL|os.RTLD_NOW);fs={n:getattr(dll,n) for n in names};verify_loaded_symbols(fd,fs);live.append((fd,dll,fs,raw));return fs
fs=load(D/'planner.so',['select_profile','selected_byte']);select=fs['select_profile'];select.argtypes=[ctypes.c_uint64]*3;select.restype=ctypes.c_uint64;query=fs['selected_byte'];query.argtypes=[ctypes.c_uint64]*4;query.restype=ctypes.c_uint64
planners=[]
for path in P:
 f=load(path/'planner.so',['plan_byte'])['plan_byte'];f.argtypes=[ctypes.c_uint64]*2;f.restype=ctypes.c_uint64;planners.append(f)
OP={1:'int.add.wrap',2:'int.sub.wrap',3:'int.mul.wrap',4:'bit.and',5:'bit.or',6:'bit.xor'};MASK=(1<<64)-1
def calc(op,a,b):return {1:lambda:a+b,2:lambda:a-b,3:lambda:a*b,4:lambda:a&b,5:lambda:a|b,6:lambda:a^b}[op]()
def expected(ops,ret,a,b):
 v=[a,b]
 for op,x,y in ops:v.append(calc(op,v[x],v[y]))
 return v[ret]
def encode(ops,ret):return len(ops)|(ret<<3)|sum((op|(a<<3)|(b<<6))<<(6+9*i) for i,(op,a,b) in enumerate(ops))
def checked(name,ops,ret):
 params=[{'name':'a','type':'u64'},{'name':'b','type':'u64'}];names=['a','b']+['v'+str(i) for i in range(len(ops))]
 return verify_program({'schema':'hepta.hia.program.v8','module':'dag_fixture','exports':[name],'functions':[{'name':name,'params':params,'returns':['u64'],'effects':[],'entry':'entry','blocks':[{'id':'entry','params':params,'ops':[{'op':OP[op],'args':[names[x],names[y]],'out':[{'name':names[i+2],'type':'u64'}],'attrs':{}} for i,(op,x,y) in enumerate(ops)],'term':{'op':'ret','values':[names[ret]]}}]}]})
def decode(code,a,b):
 regs={7:a,6:b};i=0;ops=0
 while i<len(code):
  if code[i]==195:assert i==len(code)-1;return regs[0],ops+1
  rex=code[i];assert rex&0xf8==0x48 and i+2<len(code) and rex&2==0
  opcode=code[i+1];mul=opcode==15
  if mul:assert code[i+2]==175 and i+3<len(code)
  m=code[i+3 if mul else i+2];assert m>>6==3
  r=((m>>3)&7)+(8 if rex&4 else 0);s=(m&7)+(8 if rex&1 else 0);ops+=1
  if mul:assert r in (0,1,2,6,7,8,9) and r in regs and s in regs;regs[r]=regs[r]*regs[s];i+=4;continue
  assert s in (0,1,2,6,7,8,9)
  if opcode==49 and r==s:regs[s]=z3.BitVecVal(0,64);i+=3;continue
  assert r in regs
  if opcode==137:regs[s]=regs[r]
  else:assert s in regs;regs[s]=calc({1:1,41:2,33:4,9:5,49:6}[opcode],regs[s],regs[r])
  i+=3
 raise AssertionError('missing RET')
prior=[{r['descriptor']:r for r in json.loads((path/'actual.json').read_bytes())['actual_cases']} for path in P]
cases={d:(r['name'],r['ops'],r['result'],True) for d,r in prior[0].items()};rng=random.Random(202612241808)
while len(cases)<436:
 n=rng.randrange(1,5);ops=[(rng.randrange(1,7),rng.randrange(i+2),rng.randrange(i+2)) for i in range(n)];ret=rng.randrange(n+2);d=encode(ops,ret)
 if d not in cases:cases[d]=(f'fresh_{len(cases)}',ops,ret,False)
weights=[(1,0),(0,1),(1,1),(10,1),(1,10),(1024,1024)];a,b=z3.BitVecs('a b',64);reports=[];native_old_calls=select_calls=byte_calls=proofs=0;data=[];text_savings=0;strategy_counts=[0]*4;changed=0
def oldask(i,d,q):
 global native_old_calls
 native_old_calls+=1;return planners[i](d,q)
for idx,(d,(name,ops,ret,historical)) in enumerate(cases.items()):
 source=checked(name,ops,ret);want=expected(ops,ret,a,b);codes=[];costs=[];proof=[]
 if historical:assert source.sha256==prior[0][d]['core_sha256']
 for i in range(4):
  n=oldask(i,d,0);assert 1<=n<=32;code=bytes(oldask(i,d,q) for q in range(1,n+1));assert oldask(i,d,n+1)==0xffffffff
  if historical:assert code.hex()==prior[i][d]['code_hex']
  got,c=decode(code,a,b);s=z3.Solver();s.set(timeout=10000);s.add(got!=want);assert s.check()==z3.unsat,(d,i);proofs+=1;proof.append(sha(s.to_smt2().encode()));codes.append(code);costs.append((n,c))
 choices=[]
 for bw,iw in weights:
  expect=min(range(4),key=lambda i:(bw*costs[i][0]+iw*costs[i][1],i));actual=select(d,bw,iw);select_calls+=1;assert actual==expect,(d,bw,iw,actual,expect,costs)
  n=query(d,bw,iw,0);byte_calls+=1;assert n==len(codes[expect]);rendered=bytes(query(d,bw,iw,q) for q in range(1,n+1));byte_calls+=n;assert rendered==codes[expect] and query(d,bw,iw,n+1)==0xffffffff;byte_calls+=1
  choices.append({'weights':[bw,iw],'profile':actual,'cost':bw*costs[actual][0]+iw*costs[actual][1]})
 strategy_counts[choices[2]['profile']]+=1
 if len(set(x['profile'] for x in choices))>1:changed+=1
 selected=codes[choices[2]['profile']];text_savings+=len(codes[0])-len(selected)
 reports.append({'name':name,'desc':d,'ops':ops,'result':ret,'historical':historical,'source_sha256':source.sha256,'candidate_actual_bytes':[x.hex() for x in codes],'candidate_costs':costs,'proof_sha256':proof,'choices':choices})
 data.append((name,ops,ret,selected))
invalid=set([0,5,6,7,1|(7<<3)])
for d,(_,ops,ret,_) in cases.items():
 n=len(ops);invalid.add(d|(1<<(6+9*n)));invalid.add((d&~(7<<3))|(7<<3));invalid.add(d&~(7<<6));invalid.add((d&~(7<<9))|(7<<9))
invalid-=set(cases)
for d in sorted(invalid):assert select(d,1,1)==0xffffffff and query(d,1,1,0)==0xffffffff;select_calls+=1;byte_calls+=1
for d in list(cases)[:32]:
 for bw,iw in ((0,0),(1025,1),(1,1025),(MASK,1)):
  assert select(d,bw,iw)==0xffffffff and query(d,bw,iw,0)==0xffffffff;select_calls+=1;byte_calls+=1
exports={};modules=[]
for start in range(0,len(data),96):
 part=data[start:start+96];blob=bytearray();syms=[]
 for name,ops,ret,code in part:syms.append({'name':name,'offset':len(blob),'size':len(code),'global':True});blob.extend(code)
 obj=write_elf_object(bytes(blob),syms,[]);objpath=D/f'dag_module_{start}.o';objpath.write_bytes(obj);sopath=D/f'dag_module_{start}.so';subprocess.run(['cc','-shared','-Wl,-z,noexecstack','-o',str(sopath),str(objpath)],check=True,timeout=20);local=load(sopath,[r[0] for r in part]);exports.update(local);modules.append({'start':start,'symbols':len(local),'text_bytes':len(blob),'object_sha256':sha(obj),'linked_sha256':sha(sopath.read_bytes())})
obs=load(D/'observer.so',['check_entry'])['check_entry'];obs.argtypes=[ctypes.c_void_p,ctypes.c_uint64,ctypes.c_uint64,ctypes.c_uint64,ctypes.POINTER(ctypes.c_uint64)];obs.restype=ctypes.c_uint32
calls=0;digest=hashlib.sha256()
for name,ops,ret,code in data:
 ptr=ctypes.cast(exports[name],ctypes.c_void_p);assert ctypes.string_at(ptr,len(code))==code
 for x in (0,1,2,1<<63,MASK):
  for y in (0,1,2,1<<63,MASK):
   out=ctypes.c_uint64();want=expected(ops,ret,x,y)&MASK;assert obs(ptr,x,y,0x123456789abcdef0,ctypes.byref(out))==1 and out.value==want;calls+=1;digest.update(struct.pack('<QQQ',x,y,out.value))
 for _ in range(32):
  x=rng.getrandbits(64);y=rng.getrandbits(64);out=ctypes.c_uint64();want=expected(ops,ret,x,y)&MASK;assert obs(ptr,x,y,0x123456789abcdef0,ctypes.byref(out))==1 and out.value==want;calls+=1;digest.update(struct.pack('<QQQ',x,y,out.value))
 assert ctypes.string_at(ptr,len(code))==code
for fd,dll,fs,raw in live:verify_loaded_symbols(fd,fs);assert os.pread(fd,len(raw)+1,0)==raw
result={'schema':'hepta.audit.native-x64-dag-context-cost-selection.v1','core_sha256':p.sha256,'source_sha256':sha((D/'context_planner.hepta').read_bytes()),'source_profiles':sources,'exact_inherited_function_bodies_modulo_renaming':exact_count,'actual_original_native_profile_queries':native_old_calls,'actual_native_selection_calls':select_calls,'actual_native_selected_byte_calls':byte_calls,'actual_valid_context_selections':len(cases)*len(weights),'actual_invalid_descriptor_cases':len(invalid),'actual_invalid_weight_cases':32*4,'whole_machine_proof_unsat':proofs,'fresh_core_count':len(cases)-372,'all_core_count':len(cases),'actual_selected_ABI_calls':calls,'chosen_profile_counts_for_equal_weights':strategy_counts,'distinct_context_weight_selection_cases':changed,'selected_text_saved_vs_original':text_savings,'output_digest':digest.hexdigest(),'modules':modules,'actual_rows':reports,'scope':'exact finite native selection across four source variants, caller supplied bounded byte/instruction weights, true complete native-generated byte parity and independent proof; weights are not actual latency objective or general NDU/production claim'}
(D/'actual.json').write_text(json.dumps(result,sort_keys=True,indent=2)+'\n');print(json.dumps({k:v for k,v in result.items() if k!='actual_rows'},sort_keys=True))
