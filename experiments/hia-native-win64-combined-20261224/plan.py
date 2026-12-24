from pathlib import Path
import ctypes,json,hashlib,struct,sys
CORE,D,ALIAS,SIM=map(Path,sys.argv[1:5]);sys.path.insert(0,str(CORE.resolve()))
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program_native import emit_program_machine
sha=lambda b:hashlib.sha256(b).hexdigest()
p=assemble_program((ALIAS/'alias.hepta').read_bytes());assert emit_program_machine(p).object_bytes==(ALIAS/'planner.o').read_bytes()
lib=ctypes.CDLL(str((ALIAS/'planner.so').resolve()));eq=lib.equal_words;eq.argtypes=[ctypes.c_uint64]*6;eq.restype=ctypes.c_uint64;first=lib.first_rep;first.argtypes=[ctypes.c_uint64]*3;first.restype=ctypes.c_uint64
raw=(SIM/'SIMPLIFY.json').read_bytes();r=json.loads(raw);assert r['actual_direct_unsat']==len(r['cases'])==373
dll=ctypes.CDLL(str((SIM/'alias.so').resolve()));rows=r['cases'];codes=[bytes.fromhex(x['actual_code']) for x in rows]
for row,b in zip(rows,codes):assert row['all_input_unsat'] and ctypes.string_at(ctypes.cast(getattr(dll,row['name']),ctypes.c_void_p).value,len(b))==b
assert max(map(len,codes))<=21
words=[struct.unpack('<QQQ',b.ljust(23,b'\0')+bytes([len(b)])) for b in codes];cases=[];qs=0
for i,b in enumerate(codes):
 rep=i
 for j in range(i):
  hit=eq(*words[i],*words[j]);assert hit==int(b==codes[j]);rep=first(rep,j,hit);qs+=1
 assert rep==codes.index(b);cases.append({'index':i,'name':rows[i]['name'],'representative':rep,'size':len(b),'code_sha256':sha(b)})
unique={x['representative'] for x in cases};assert len(unique)==len(set(codes))
report={'schema':'hepta.audit.native-combined-simplification-alias.v1','input_simplified_sha256':sha(raw),'exact_native_alias_core':p.sha256,'exact_native_alias_object_sha256':sha((ALIAS/'planner.o').read_bytes()),'actual_native_equal_calls':qs,'actual_native_representative_calls':qs,'actual_names':len(cases),'actual_distinct_spans':len(unique),'actual_unique_text_bytes':sum(len(codes[i]) for i in unique),'actual_logical_text_bytes':sum(map(len,codes)),'cases':cases}
(D/'COMBINED.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n');print({k:v for k,v in report.items() if k!='cases'})
