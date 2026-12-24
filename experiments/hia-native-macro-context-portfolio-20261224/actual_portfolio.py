from pathlib import Path
import ctypes,hashlib,json,struct,sys
CORE,D,OLD,SIM,ALIAS=map(Path,sys.argv[1:6]);sys.path.insert(0,str(CORE.resolve()))
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program_native import emit_program_machine
sha=lambda b:hashlib.sha256(b).hexdigest()
model=json.loads((D/'PORTFOLIO.json').read_bytes());choice=next(r for r in model['solutions'] if r['budget']==1500);assert choice['status']=='FINITE_EXACT_MODEL_OPTIMUM' and choice['modeled_bytes']<=1500 and all(a in (1,2,4) for a in choice['chosen_arms'])
groups=json.loads((D/'GROUPS.json').read_bytes())['groups'];orig=json.loads((OLD/'actual.json').read_bytes())['actual_cases'];simp=json.loads((SIM/'SIMPLIFY.json').read_bytes())['cases']
rows=[]
for i,(r,s,g) in enumerate(zip(orig,simp,groups)):
 a=choice['chosen_arms'][g];assert r['proof']=='unsat' and s['all_input_unsat'] and r['name']==s['name']
 b=s['actual_code'] if a==4 else r['code_hex'];rows.append({'name':r['name'],'actual_code':b,'selected_arm':a,'group':g,'proof_sha256':s['proof_sha256'] if a==4 else r['proof_sha256']})
doc={'schema':'hepta.audit.finite-contextual-selected-code-input.v1','model_sha256':sha((D/'PORTFOLIO.json').read_bytes()),'original_source_sha256':sha((OLD/'actual.json').read_bytes()),'simplified_source_sha256':sha((SIM/'SIMPLIFY.json').read_bytes()),'cases':rows,'choices':choice['chosen_arms'],'model_budget':1500,'model_byte_cost':choice['modeled_bytes']}
path=D/'SIMPLIFY.json';path.write_text(json.dumps(doc,indent=2,sort_keys=True)+'\n')
p=assemble_program((ALIAS/'alias.hepta').read_bytes());assert emit_program_machine(p).object_bytes==(ALIAS/'planner.o').read_bytes()
lib=ctypes.CDLL(str((ALIAS/'planner.so').resolve()));eq=lib.equal_words;eq.argtypes=[ctypes.c_uint64]*6;eq.restype=ctypes.c_uint64;first=lib.first_rep;first.argtypes=[ctypes.c_uint64]*3;first.restype=ctypes.c_uint64
codes=[bytes.fromhex(r['actual_code']) for r in rows];words=[struct.unpack('<QQQ',b.ljust(23,b'\0')+bytes([len(b)])) for b in codes];cases=[];qs=0
for i,b in enumerate(codes):
 rep=i
 for j in range(i):
  hit=eq(*words[i],*words[j]);assert hit==int(b==codes[j]);rep=first(rep,j,hit);qs+=1
 assert rep==codes.index(b);cases.append({'index':i,'name':rows[i]['name'],'representative':rep,'size':len(b),'code_sha256':sha(b)})
unique={x['representative'] for x in cases};n=sum(len(codes[i]) for i in unique);assert n<=choice['modeled_bytes']
report={'schema':'hepta.audit.native-contextual-selected-code-alias.v1','input_simplified_sha256':sha(path.read_bytes()),'native_alias_core':p.sha256,'native_alias_object_sha256':sha((ALIAS/'planner.o').read_bytes()),'actual_equal_calls':qs,'actual_representative_calls':qs,'actual_names':len(cases),'actual_distinct_spans':len(unique),'actual_unique_text_bytes':n,'actual_logical_text_bytes':sum(map(len,codes)),'choices':choice['chosen_arms'],'cases':cases}
(D/'COMBINED.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n');print({k:v for k,v in report.items() if k!='cases'})
