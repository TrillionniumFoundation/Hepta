"""Independent exact native streaming register allocator and full decoded refinement."""
from pathlib import Path
import ctypes,hashlib,json,os,random,struct,subprocess,sys,itertools
import z3
CORE,D,BASE=map(Path,sys.argv[1:4]);sys.path.insert(0,str(CORE.resolve()))
from hepta.hia_program import verify_program
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program_native import emit_program_machine
from hepta.hia_machine_elf import write_elf_object
from hepta.hia_windows_x64_scalar import _coff
from hepta.hia_program_selfhost import _sealed_executable
from hepta.native_mapping_identity import verify_loaded_symbols
sha=lambda b:hashlib.sha256(b).hexdigest()
p=assemble_program((D/'win64_stream_register.hepta').read_bytes());assert p.sha256=='98aeabd4992fbe4108ceedbb9b388187758cf3d82a2bc181e493586e74c4ebc6';assert emit_program_machine(p).object_bytes==(D/'planner.o').read_bytes()
live=[]
def load(path,names):
 raw=path.read_bytes();fd,_=_sealed_executable(raw);assert os.pread(fd,len(raw)+1,0)==raw;dll=ctypes.CDLL('/proc/self/fd/'+str(fd),mode=os.RTLD_LOCAL|os.RTLD_NOW);fs={n:getattr(dll,n) for n in names};verify_loaded_symbols(fd,fs);live.append((fd,dll,fs,raw));return fs
f=load(D/'planner.so',['frontier','initial','step','finish']);Q={k:0 for k in f}
for name,arity in [('frontier',4),('initial',0),('step',5),('finish',4)]:f[name].argtypes=[ctypes.c_uint64]*arity;f[name].restype=ctypes.c_uint64
def ask(name,*args):Q[name]+=1;return f[name](*args)
OP={1:'int.add.wrap',2:'int.sub.wrap',3:'int.mul.wrap',4:'bit.and',5:'bit.or',6:'bit.xor'};MASK=(1<<64)-1;REGS=[0,1,2,8,9,10,11]
def core_source(name,ops,ret):
 params=[{'name':'a','type':'u64'},{'name':'b','type':'u64'}];names=['a','b']+['v'+str(i) for i in range(len(ops))]
 return verify_program({'schema':'hepta.hia.program.v8','module':'dag_fixture','exports':[name],'functions':[{'name':name,'params':params,'returns':['u64'],'effects':[],'entry':'entry','blocks':[{'id':'entry','params':params,'ops':[{'op':OP[op],'args':[names[a],names[b]],'out':[{'name':names[i+2],'type':'u64'}],'attrs':{}} for i,(op,a,b) in enumerate(ops)],'term':{'op':'ret','values':[names[ret]]}}]}]})
def calc(op,a,b):return {1:lambda:a+b,2:lambda:a-b,3:lambda:a*b,4:lambda:a&b,5:lambda:a|b,6:lambda:a^b}[op]()
def expected(ops,ret,a,b):
 v=[a,b]
 for op,x,y in ops:v.append(calc(op,v[x],v[y]))
 return v[ret]
def fields(m):return [(m>>(6*i))&63 for i in range(7)]
def bits(s):return sum(1<<x for x in s)
def enc(op,a,b):return op|(a<<3)|(b<<9)
a,b=z3.BitVecs('a b',64);ZERO=z3.BitVecVal(0,64);COMM={z3.Z3_OP_BADD,z3.Z3_OP_BMUL,z3.Z3_OP_BAND,z3.Z3_OP_BOR,z3.Z3_OP_BXOR};lemmas=[]
for op in (1,3,4,5,6):
 s=z3.Solver();s.add(calc(op,a,b)!=calc(op,b,a));assert s.check()==z3.unsat;lemmas.append({'op':op,'proof':sha(s.to_smt2().encode())})
s=z3.Solver();s.add((a^a)!=ZERO);assert s.check()==z3.unsat;lemmas.append({'op':'xor_self','proof':sha(s.to_smt2().encode())})
def canonical(e):
 assert z3.is_bv(e) and e.size()==64
 if z3.is_const(e):return ('leaf',e.sexpr())
 k=e.decl().kind();assert k in COMM|{z3.Z3_OP_BSUB} and e.num_args()==2
 ch=[canonical(c) for c in e.children()]
 if k in COMM:ch.sort(key=repr)
 if k==z3.Z3_OP_BXOR and ch[0]==ch[1]:return ('leaf',ZERO.sexpr())
 return (k,*ch)
def decode_part(code,regs,allow_ret=False):
 regs=dict(regs);i=0;records=[]
 while i<len(code):
  if code[i]==195:
   assert allow_ret and i==len(code)-1 and 0 in regs;return regs,records,True
  rex=code[i];assert rex&0xf8==0x48 and rex&2==0 and i+2<len(code)
  opcode=code[i+1];mul=opcode==15
  if mul:assert code[i+2]==175 and i+3<len(code)
  m=code[i+3 if mul else i+2];assert m>>6==3
  r=((m>>3)&7)+(8 if rex&4 else 0);v=(m&7)+(8 if rex&1 else 0)
  assert r in REGS and v in REGS
  if mul:assert r in regs and v in regs;regs[r]=regs[r]*regs[v];records.append(('mul',r,v));i+=4;continue
  if opcode==49 and r==v:regs[v]=ZERO;records.append(('xor_zero',v));i+=3;continue
  assert r in regs
  if opcode==137:regs[v]=regs[r]
  else:
   op={1:1,41:2,33:4,9:5,49:6}[opcode];assert v in regs;regs[v]=calc(op,regs[v],regs[r])
  records.append((opcode,v,r));i+=3
 return regs,records,False
previous=json.loads((BASE/'actual.json').read_bytes());cases=[(r['name'],[tuple(op) for op in r['ops']],r['result'],r['core_sha256']) for r in previous['actual_graphs']]
# Explicit independent live-frontier pressure, not silently treated as accepted.
for n in (9,10,11,12,13,14,15,16):
 ops=[(1+i%6,0,1) for i in range(n)]
 cur=2
 for i in range(1,n):ops.append((1+(i%6),cur,2+i));cur=len(ops)+1
 assert len(ops)<=32;cases.append((f'pressure_{n}',ops,cur,None))
reports=[];data=[];refusals=[];unknown=[];mutants=[];neg=0;oldcount=len(previous['actual_graphs']);rng=random.Random(202612241846)
for name,ops,ret,pin in cases:
 n=len(ops);src=core_source(name,ops,ret);assert pin is None or src.sha256==pin;desc=[enc(*x) for x in ops]
 afters={};needed={ret};mask=bits(needed)
 for slot in range(n,0,-1):
  afters[slot]=mask
  if slot+1 in needed:needed.remove(slot+1);needed.update(ops[slot-1][1:])
  got=ask('frontier',n,slot,desc[slot-1],mask);assert got==bits(needed);mask=got
 m=ask('initial');assert fields(m)==[63,0,1,63,63,63,63]
 regs={1:a,2:b};values=[a,b];trace=[];blob=bytearray();refusal=None
 for slot in range(1,n+1):
  op,x,y=ops[slot-1];values.append(calc(op,values[x],values[y]));after=afters[slot]
  oldm=m;vmap=fields(m);control=n|(slot<<6);row=desc[slot-1]
  length=ask('step',control,row,m,after,0);nextmap=ask('step',control,row,m,after,256)
  if length==MASK:
   assert nextmap==MASK and (after>>(slot+1))&1
   ia=vmap.index(x);ib=vmap.index(y)
   cannot_reuse=((after>>x)&1)!=0 and (op==2 or ((after>>y)&1)!=0)
   free=[i for i,v in enumerate(vmap) if i not in (ia,ib) and (v==63 or ((after>>v)&1)==0)]
   assert cannot_reuse and not free,(name,slot)
   refusal={'slot':slot,'after':after,'before_map':vmap,'x':x,'y':y,'op':op,'reason':'no free register under explicit two-address policy','partial_not_executed':True};break
  assert nextmap!=MASK and 0<=length<=7;code=bytes(ask('step',control,row,m,after,q) for q in range(1,length+1));assert ask('step',control,row,m,after,length+1)==MASK
  regs,inst,ended=decode_part(code,regs);assert not ended;newfields=fields(nextmap);assert len([v for v in newfields if v!=63])==len({v for v in newfields if v!=63})
  for v in range(slot+2):
   if (after>>v)&1:
    assert v in newfields;phys=REGS[newfields.index(v)];assert phys in regs and canonical(regs[phys])==canonical(values[v]),(name,slot,v)
  trace.append({'slot':slot,'before_map':vmap,'after_live':after,'after_map':newfields,'machine_hex':code.hex(),'decoded':inst});m=nextmap;blob.extend(code)
  for badrow,badm,badafter in [(row&~7,oldm,after),(row|(1<<15),oldm,after),(row,oldm|(1<<42),after),(row,oldm,after|(1<<63))]:
   assert ask('step',control,badrow,badm,badafter,0)==MASK;neg+=1
 if refusal:
  refusals.append({'name':name,'core_sha256':src.sha256,'ops':ops,'result':ret,'actual_refusal':refusal,'frontier_peak':max(v.bit_count() for v in afters.values()),'partial_bytes_not_executed':len(blob)});continue
 tail_len=ask('finish',n,ret,m,0);assert tail_len in (1,4)
 tail=bytes(ask('finish',n,ret,m,q) for q in range(1,tail_len+1));assert ask('finish',n,ret,m,tail_len+1)==MASK;blob.extend(tail)
 regs,_,ended=decode_part(tail,regs,True);assert ended;want=expected(ops,ret,a,b);normal=canonical(regs[0]);assert normal==canonical(want)
 code=bytes(blob);regs0,_,ended=decode_part(code,{1:a,2:b},True);assert ended and canonical(regs0[0])==normal
 s=z3.Solver();s.set(timeout=1500);s.add(regs0[0]!=want);status=s.check();assert status in (z3.unsat,z3.unknown)
 if status==z3.unknown:unknown.append({'name':name,'reason':s.reason_unknown(),'query_sha256':sha(s.to_smt2().encode()),'normal_sha256':sha(repr(normal).encode())})
 if len(ops)==1 and ret==2 and len(mutants)<16:
  for i,c in enumerate(code):
   if c not in (1,41,33,9,49) or i==0 or code[i-1]&0xf8!=0x48:continue
   bad=bytearray(code);bad[i]=49 if c!=49 else 1
   try:rr,_,end=decode_part(bytes(bad),{1:a,2:b},True)
   except (AssertionError,KeyError,IndexError):continue
   ss=z3.Solver();ss.add(rr[0]!=want)
   if end and ss.check()==z3.sat:mutants.append({'name':name,'hex':bad.hex(),'a':ss.model().eval(a,model_completion=True).as_long(),'b':ss.model().eval(b,model_completion=True).as_long()});break
 reports.append({'name':name,'core_sha256':src.sha256,'ops':ops,'result':ret,'native_frontier_peak':max(v.bit_count() for v in afters.values()),'trace':trace,'tail_hex':tail.hex(),'machine_hex':code.hex(),'proof':str(status),'normal_sha256':sha(repr(normal).encode()),'proof_sha256':sha(s.to_smt2().encode())});data.append((name,ops,ret,code))
assert any(x['name'].startswith('pressure') for x in refusals) and len(mutants)>=4
# Pure pre-proved caller-register code; stock deterministic COFF container,
# independently parsed, not a Windows loader or Windows execution.
coffdir=D/'coff';coffdir.mkdir(exist_ok=True);byname={r['name']:r for r in reports}
for name,ops,ret,code in data:
 obj=_coff(code,name);h=struct.unpack_from('<HHIIIHH',obj,0);assert h[:3]==(0x8664,1,0) and h[4:]==(1,0,0)
 sy=h[3];row=struct.unpack_from('<8sIIIIIIHHI',obj,20);assert row==(bytes.fromhex('2e74657874000000'),0,0,len(code),60,0,0,0,0,0x60500020)
 assert obj[60:60+len(code)]==code and obj[60+len(code):sy]==bytes(sy-60-len(code))
 rawname,val,sec,typ,sc,aux=struct.unpack_from('<8sIhHBB',obj,sy);assert (val,sec,typ,sc,aux)==(0,1,0x20,2,0)
 stlen=struct.unpack_from('<I',obj,sy+18)[0];assert sy+18+stlen==len(obj)
 actualname=rawname.rstrip(bytes(1)).decode() if rawname[:4]!=bytes(4) else obj[sy+22:].rstrip(bytes(1)).decode()
 assert actualname==name
 (coffdir/(name+'.obj')).write_bytes(obj);byname[name]['actual_coff_object_sha256']=sha(obj);byname[name]['actual_coff_object_hex']=obj.hex();byname[name]['coff_exact_pure_text_sha256']=sha(code)
exports={};modules=[]

for start in range(0,len(data),96):
 part=data[start:start+96];blob=bytearray();syms=[]
 for name,ops,ret,code in part:syms.append({'name':name,'offset':len(blob),'size':len(code),'global':True});blob.extend(code)
 obj=write_elf_object(bytes(blob),syms,[]);op=D/f'module_{start}.o';op.write_bytes(obj);so=D/f'module_{start}.so';subprocess.run(['cc','-shared','-Wl,-z,noexecstack','-o',str(so),str(op)],check=True,timeout=20);local=load(so,[x[0] for x in part]);assert not set(exports)&set(local);exports.update(local);modules.append({'start':start,'symbols':len(part),'text_bytes':len(blob),'object_sha256':sha(obj),'linked_sha256':sha(so.read_bytes())})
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
old={r['name']:r for r in previous['actual_graphs']};common=[r for r in reports if r['name'] in old]
result={'schema':'hepta.audit.native-win64-stream-register-dag.v1','source_sha256':sha((D/'win64_stream_register.hepta').read_bytes()),'planner_core_sha256':p.sha256,'planner_object_sha256':sha((D/'planner.o').read_bytes()),'actual_native_queries':Q,'actual_invalid_controls':neg,'actual_source_graphs':len(cases),'actual_prior_stream_inputs':oldcount,'actual_pressure_controls':len(cases)-oldcount,'actual_accepted':len(data),'actual_explicit_register_pressure_refusals':len(refusals),'actual_refusals':refusals,'actual_direct_unsat':len(data)-len(unknown),'actual_direct_unknown':unknown,'actual_structural_equal':len(data),'canonical_lemmas':lemmas,'actual_semantic_mutants_sat_not_executed':mutants,'actual_linux_microsoft_abi_calls':calls,'actual_coff_objects':len(data),'windows_execution':False,'native_coff_serializer':False,'actual_digest':digest.hexdigest(),'actual_text_bytes':sum(len(x[3]) for x in data),'common_prior_cases':len(common),'common_prior_stack_pruned_text_bytes':sum(old[r['name']]['variants']['pruned']['bytes'] for r in common),'common_register_text_bytes':sum(len(bytes.fromhex(r['machine_hex'])) for r in common),'modules':modules,'actual_cases':reports,'scope':'separate bounded pure ordinary SSA 1–32 ops, actual HIA-native Microsoft x64 7 caller-volatile GPR planner. Explicit pressure refusal, no Windows stack/unwind fallback. Actual independent stock COFF object and exact text Linux Microsoft ABI diagnostic via ELF relay, not Windows OS/loader/CI or native COFF serializer. No memory/calls/default/admission/production.'}
(D/'actual.json').write_text(json.dumps(result,indent=2,sort_keys=True)+'\n');print(json.dumps({k:v for k,v in result.items() if k not in ('actual_cases','modules','actual_refusals','actual_semantic_mutants_sat_not_executed')},sort_keys=True))
