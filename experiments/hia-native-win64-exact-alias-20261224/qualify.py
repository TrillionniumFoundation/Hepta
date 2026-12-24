"""Pure byte-identical candidate plan. Host only relays immutable known machine text."""
from pathlib import Path
import ctypes,json,hashlib,subprocess,sys,os,struct
import z3
CORE,D,OLD=map(Path,sys.argv[1:4]);sys.path.insert(0,str(CORE.resolve()))
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program_native import emit_program_machine
p=assemble_program((D/'alias.hepta').read_bytes());assert emit_program_machine(p).object_bytes==(D/'planner.o').read_bytes()
sha=lambda b:hashlib.sha256(b).hexdigest()
lib=ctypes.CDLL(str((D/'planner.so').resolve()));eq=lib.equal_words;eq.argtypes=[ctypes.c_uint64]*6;eq.restype=ctypes.c_uint64;first=lib.first_rep;first.argtypes=[ctypes.c_uint64]*3;first.restype=ctypes.c_uint64
old=json.loads((OLD/'actual.json').read_bytes());rows=old['actual_cases'];assert len(rows)==373 and old['actual_all_input_refinement_unsat']==373 and all(r['proof']=='unsat' for r in rows)
codes=[bytes.fromhex(r['code_hex']) for r in rows]
assert all(1<=len(b)<=21 for b in codes)
def pack(b):
 payload=b.ljust(23,b'\0')+bytes([len(b)]);return struct.unpack('<QQQ',payload)
words=list(map(pack,codes));reps=[];n=0;cases=[]
for i,code in enumerate(codes):
 chosen=i
 for j in range(i):
  matched=eq(*words[i],*words[j]);assert matched==int(code==codes[j]);chosen=first(chosen,j,matched);n+=1
 assert chosen==codes.index(code);reps.append(chosen);cases.append({'name':rows[i]['name'],'index':i,'representative':chosen,'code_sha256':sha(code),'size':len(code)})
# Prove exact packed payload is injective by fixed lengths, and
# distinct lengths cannot share the encoded high byte.
a,b=z3.BitVecs('a b',192);assertions=[]
for l in range(1,22):
 s=z3.Solver();s.add(z3.Extract(191,184,a)==l,z3.Extract(191,184,b)==l,z3.Extract(183,l*8,a)==0,z3.Extract(183,l*8,b)==0,z3.Extract(l*8-1,0,a)!=z3.Extract(l*8-1,0,b),a==b);assert s.check()==z3.unsat;assertions.append(sha(s.to_smt2().encode()))
s=z3.Solver();s.add(z3.Extract(191,184,a)!=z3.Extract(191,184,b),a==b);assert s.check()==z3.unsat;assertions.append(sha(s.to_smt2().encode()))
mutations=0
for packed,b in zip(words,codes):
 for k in (0,7,8,15,16,20,23):
  if k<len(b) or k==23:
   data=bytearray(struct.pack('<QQQ',*packed));data[k]^=1;assert eq(*packed,*struct.unpack('<QQQ',data))==0;mutations+=1
# Stock GNU assembler is only a detached byte/object packaging relay. Native target
# machine instructions already exist and are not assembled from HIA source here.
S=['.text']
for i,rep in enumerate(reps):
 if i!=rep:continue
 name=rows[i]['name'];S+=['.globl '+name,'.type '+name+', @function',name+':','.byte '+','.join(str(x) for x in codes[i]),'.size '+name+', .-'+name]
for i,rep in enumerate(reps):
 if i==rep:continue
 name,base=rows[i]['name'],rows[rep]['name'];S+=['.globl '+name,'.type '+name+', @function','.set '+name+', '+base,'.size '+name+', '+str(len(codes[i]))]
S+=['.section .note.GNU-stack,"",@progbits'];(D/'exact_aliases.S').write_text('\n'.join(S)+'\n')
subprocess.run(['gcc','-shared','-fPIC','-o',str(D/'alias.so'),str(D/'exact_aliases.S')],check=True)
aliased=ctypes.CDLL(str((D/'alias.so').resolve()));ptrs=[]
for i,row in enumerate(rows):
 ptr=ctypes.cast(getattr(aliased,row['name']),ctypes.c_void_p).value;assert ctypes.string_at(ptr,len(codes[i]))==codes[i];ptrs.append(ptr)
assert all(ptrs[i]==ptrs[j] if reps[i]==reps[j] else ptrs[i]!=ptrs[j] for i in range(len(rows)) for j in range(i))
report={'schema':'hepta.audit.native-exact-byte-alias-plan.v1','input_actual_sha256':sha((OLD/'actual.json').read_bytes()),'planner_core_sha256':p.sha256,'planner_object_sha256':sha((D/'planner.o').read_bytes()),'actual_native_pair_queries':n,'actual_native_first_choice_queries':n,'actual_mutation_queries':mutations,'abstract_pack_unsat':assertions,'exact_alias_symbols':len(ptrs),'unique_exact_native_text_spans':len(set(ptrs)),'logical_native_bytes':sum(map(len,codes)),'unique_native_bytes':sum(len(codes[i]) for i in set(reps)),'scope':'fixed known pure leaf bytes; native exact alias choice plus GNU assembler packaging only, not existing ordinary ELF alias writer or general linking, not Windows runtime','alias_so_sha256':sha((D/'alias.so').read_bytes()),'cases':cases}
(D/'ALIAS.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n');print({k:v for k,v in report.items() if k not in ('cases','abstract_pack_unsat')})
