"""Actual native raw step/finish machine plan and immutable table, exact corpus replay."""
from pathlib import Path
import sys,json,hashlib,ctypes,struct,subprocess,random
import z3
core,root,container,lookup,prior_d,prior_l,raw_d,raw_l=map(Path,sys.argv[1:9]);sys.path.insert(0,str(core.resolve()))
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program_native import emit_program_machine
from hepta.hia_machine_elf import _reference_write_elf_object
sha=lambda b:hashlib.sha256(b).hexdigest();M=(1<<64)-1
def load(file,name,n):
 f=getattr(ctypes.CDLL(str(file.resolve())),name);f.argtypes=[ctypes.c_uint64]*n;f.restype=ctypes.c_uint64;return f
ec=assemble_program((container/'elf_alias.hepta').read_bytes());assert emit_program_machine(ec).object_bytes==(container/'container.o').read_bytes()
cb=load(container/'container.so','container_byte',5);sb=load(container/'container.so','symbol_byte',6)
for name,count,terminal,old,corpus in [('diamond',634,633,raw_d,prior_d),('loop',695,694,raw_l,prior_l)]:
 d=root/name;ld=lookup/name
 p=assemble_program((d/'step_plan.hepta').read_bytes());assert emit_program_machine(p).object_bytes==(d/'plan.o').read_bytes()
 plan=load(d/'plan.so','plan_byte',1);length=plan(0);assert length==584
 code=bytes(plan(i) for i in range(1,length+1));assert plan(length+1)==0xffffffff
 table=(ld/'table.bin').read_bytes();lookup_report=json.load(open(ld/'REPORT.json'));assert sha(table)==lookup_report['native_table_sha256']
 reference=(d/'reference.bin').read_bytes();assert code==reference[:length] and len(reference)==length+len(table) and not any(reference[length:])
 text=code+table
 syms=[{'name':'raw_finish','offset':0x1d6,'size':0x243-0x1d6,'global':True},{'name':'raw_step','offset':0,'size':0x1d6,'global':True}]
 N=len(syms);T=len(text);strtab=b'\0';offs=[]
 for q in syms:offs.append(len(strtab));strtab+=q['name'].encode()+b'\0'
 L=len(strtab);size=cb(T,N,L,16,0);assert size>0
 out=bytearray()
 for pos in range(1,size+1):
  v=cb(T,N,L,16,pos);tag=v>>32
  if tag==0:x=v
  elif tag==1:x=text[v&0xffffffff]
  elif tag==2:
   i=(v>>16)&65535;j=v&65535;q=syms[i];x=sb(N|(i<<10)|(L<<20),T,q['offset'],q['size'],offs[i],j)
  elif tag==3:x=strtab[v&0xffffffff]
  else:raise ValueError(tag)
  assert x<=255;out.append(x)
 assert bytes(out)==_reference_write_elf_object(text,syms,[],text_alignment=16)
 (d/'full_step.o').write_bytes(out);subprocess.run(['cc','-shared','-o',str(d/'full_step.so'),str(d/'full_step.o')],check=True)
 step=load(d/'full_step.so','raw_step',2);finish=load(d/'full_step.so','raw_finish',1)
 oldstep=load(old/'parser.so','raw_step',2);oldfinish=load(old/'parser.so','raw_finish',1)
 ptr=ctypes.cast(step,ctypes.c_void_p).value;assert ctypes.string_at(ptr,len(text))==text
 calls=0;finishes=0;digest=hashlib.sha256()
 def parse(raw):
  global calls,finishes
  state=0
  for byte in raw:
   x=step(state,byte);assert x==oldstep(state,byte);calls+=1;state=x
   if state==M:return M
  v=finish(state);assert v==oldfinish(state);finishes+=1;return v
 sources=json.load(open(corpus/'FIXTURES.json'));rows=json.load(open(old/'REPORT.json'))['actual'];expected={r['source']:r['descriptor'] for r in rows}
 controls=0
 for tag,z in sources.items():
  raw=bytes.fromhex(z['source_hex']);assert parse(raw)==expected[tag];digest.update(struct.pack('<Q',expected[tag]))
  for other in (raw+b'\n',raw[:-1],raw.replace(tag.encode(),(tag.split('_')[0]+'_0'+tag.split('_')[1]).encode()),raw.replace(tag.encode(),(tag.split('_')[0]+'_256').encode()),raw.replace(b'fn '+tag.encode(),b'fn other'),raw.replace(b'block entry(',b'block wrong(')):
   assert parse(other)==M;controls+=1
 # Fresh arbitrary numerical states are comparative diagnostics, not new state authority.
 rng=random.Random(202612242208);numeric=0
 for i in range(100000):
  if i%4==0:state=rng.getrandbits(64)
  elif i%4==1:state=(rng.getrandbits(40)<<10)|rng.choice([1,2,terminal])
  else:state=rng.getrandbits(50)
  byte=rng.choice([rng.getrandbits(64),rng.getrandbits(8),ord('0'),ord('9'),40,41])
  a=step(state,byte);b=oldstep(state,byte);assert a==b,(name,state,byte,a,b);assert finish(state)==oldfinish(state)
  numeric+=1;digest.update(struct.pack('<4Q',state,byte,a,finish(state)))
 assert ctypes.string_at(ptr,len(text))==text
 # Independent exact bounded packed-state algebra for valid normal transitions and decimal field replacement.
 state,frag=z3.BitVecs('state v',64);phase=state&1023;desc=z3.LShR(state,10)&0xfffff;ex=z3.LShR(state,30)&255;fn=z3.LShR(state,38)&255;ne=z3.LShR(state,46)&3;nf=z3.LShR(state,48)&3
 valid=z3.ULT(state,1<<50);rebuilt=(frag&1023)|((desc|z3.LShR(frag,10))<<10)|(ex<<30)|(fn<<38)|(ne<<46)|(nf<<48)
 def prove(q):
  s=z3.Solver();s.set(timeout=10000);s.add(q);r=s.check();assert r==z3.unsat,(r,s.reason_unknown());return sha(s.to_smt2().encode())
 proofs={'normal_pack_unsat':prove(z3.And(valid,z3.ULT(frag,1<<30),rebuilt!=((state&(M^1023))|frag)))}
 value=z3.BitVec('decimal_new',64);num=z3.BitVec('decimal_count_new',64)
 for label,shift,cs,ex0,fn0,ne0,nf0 in [('export',30,46,value,fn,num,nf),('function',38,48,ex,value,ne,num)]:
  mask=M^((255<<shift)|(3<<cs))
  new=(state&mask)|(value<<shift)|(num<<cs)
  ref=phase|(desc<<10)|(ex0<<30)|(fn0<<38)|(ne0<<46)|(nf0<<48)
  proofs[label+'_field_replace_unsat']=prove(z3.And(valid,z3.ULE(value,255),z3.ULE(num,3),new!=ref))
 # Independently prove the phase/byte range guard and immutable table address bound under mapped-object assumption.
 b0=z3.BitVec('byte',64);ofs=phase*8
 proofs['normal_row_extent_unsat']=prove(z3.And(valid,z3.ULT(phase,count),z3.ULE(b0,255),z3.UGE(ofs+7,count*8)))
 report={'schema':'hepta.audit.native-fast-layout-finite-raw-step.v1','profile':name,'plan_core_sha256':p.sha256,'native_code_bytes':length,'immutable_table_bytes':len(table),'native_code_sha256':sha(code),'native_target_object_sha256':sha(out),'native_table_sha256':sha(table),'source_fixtures':len(sources),'actual_raw_controls':controls,'actual_sequential_native_transitions_pairwise':calls,'actual_raw_finish_checks_pairwise':finishes,'actual_arbitrary_numerical_state_comparisons':numeric,'numeric_digest':digest.hexdigest(),'source_field_algebra_proofs':proofs,'scope':'explicit finite canonical raw state step+finish, exact native byte and ELF emission, actual state parity, packed field proof and prior table bounds; not whole x86 semantics proof or arbitrary-state authority; ordinary frontend and default unchanged'}
 (d/'REPORT.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n');print(report,flush=True)
