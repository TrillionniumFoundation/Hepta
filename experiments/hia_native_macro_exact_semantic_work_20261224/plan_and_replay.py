"""Exact finite semantic-work budget; check each known native query before issuing."""
from pathlib import Path
import ctypes,hashlib,json,math,os,sys
import z3
CORE,D,P,S,R=map(Path,sys.argv[1:6]);sys.path.insert(0,str(CORE.resolve()))
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program_native import emit_program_machine
from hepta.hia_program_selfhost import _sealed_executable
from hepta.native_mapping_identity import verify_loaded_symbols
sha=lambda b:hashlib.sha256(b).hexdigest();MASK=(1<<64)-1;BIAS=262144
live=[]
def load(path,ary):
 raw=path.read_bytes();fd,_=_sealed_executable(raw);assert os.pread(fd,len(raw)+1,0)==raw;dll=ctypes.CDLL('/proc/self/fd/'+str(fd),mode=os.RTLD_LOCAL|os.RTLD_NOW);fs={k:getattr(dll,k) for k in ary}
 for k,n in ary.items():fs[k].argtypes=[ctypes.c_uint64]*n;fs[k].restype=ctypes.c_uint64
 verify_loaded_symbols(fd,fs);live.append((fd,dll,fs,raw));return fs
cp=assemble_program((P/'portfolio.hepta').read_bytes());assert emit_program_machine(cp).object_bytes==(P/'portfolio.o').read_bytes()
f=load(P/'portfolio.so',{'choose':6})['choose'];s=load(S/'planner.so',{'back_step':5,'emit_part':6});r=load(R/'planner.so',{'frontier':4,'initial':0,'step':5,'finish':4})
work=json.loads((D/'WORK.json').read_bytes());traces={x['name']:x for x in json.loads((D/'TRACE.json').read_bytes())};cases={x['name']:x for x in work['cases']};base=json.loads((P/'PLAN.json').read_bytes())
def pack(xs):
 assert all(-32768<=v<=32767 for v in xs);return [sum((xs[j+i]+32768)<<(16*i) for i in range(4)) for j in (0,4)]
queries=0
def choose(costs,benefits,budget,allowed=255):
 global queries
 slack=budget-sum(x[0] for x in costs);delta=[x[1]-x[0] for x in costs];assert 0<=slack+BIAS<=524280
 got=f(*(pack(delta)+pack(benefits)+[slack+BIAS,allowed]));queries+=1
 rows=[(sum(benefits[i] for i in range(8) if m>>i&1),sum(delta[i] for i in range(8) if m>>i&1),m) for m in range(256) if m&allowed==m and sum(delta[i] for i in range(8) if m>>i&1)<=slack]
 if not rows:assert got==MASK;return None
 benefit,cost,m=min(rows,key=lambda v:(-v[0],v[1],v[2]));assert got==m|((benefit+BIAS)<<8)|((cost+BIAS)<<28);return m
# Known trace replay checks budget before every native query, verifies actual
# native return and emitted bytes. Only exact immutable fixed inputs, not a
# static bound for arbitrary new program or actual CPU/time/machine instructions.
def replay(names,mask,budget):
 remaining=budget;calls=0;completed=[];digest=hashlib.sha256()
 for i,name in enumerate(names):
  arm=(mask>>i)&1;key=['stack','register'][arm];fs=[s,r][arm];rows=traces[name][key];expected=cases[name]['trace_sha256'][arm];assert sha(json.dumps(rows,separators=(',',':')).encode())==expected
  code=bytearray()
  for fn,args,want,ticks in rows:
   if ticks>remaining:return {'status':'WORK_BUDGET_REFUSED_BEFORE_QUERY','actual_native_calls':calls,'used_ticks':budget-remaining,'next_query_cost_ticks':ticks,'remaining_ticks':remaining,'complete_objects':completed,'partial_not_executed':True}
   actual=fs[fn](*args);assert actual==want;remaining-=ticks;calls+=1;digest.update(json.dumps([fn,args,actual,ticks],separators=(',',':')).encode())
   if (fn=='emit_part' and args[-1]>0) or (fn=='step' and 1<=args[-1]<=7) or (fn=='finish' and args[-1]>0):code.append(actual)
  assert sha(code)==cases[name]['code_sha256'][arm];completed.append({'name':name,'arm':arm,'actual_code_sha256':sha(code),'exact_stock_vm_ticks':sum(x[3] for x in rows),'actual_native_calls':len(rows)})
 return {'status':'COMPLETE_EXACT_MODEL_BUDGET','actual_native_calls':calls,'used_ticks':budget-remaining,'remaining_ticks':remaining,'complete_objects':completed,'actual_trace_digest':digest.hexdigest()}
groups=[]
for g in base['actual_calibration_groups']:
 names=g['cases'];raw=[cases[k]['stock_vm_steps'] for k in names];minsum=sum(min(x) for x in raw);maxsum=sum(max(x) for x in raw);budget=minsum+(maxsum-minsum)//3
 unit=max(1,math.ceil(max(max(x) for x in raw)/30000));costs=[[math.ceil(v/unit) for v in x] for x in raw];budget_units=budget//unit
 # Explicit ceil/floor conservative quantization may make the tightest min
 # infeasible. Independent original raw tick costs retained.
 b=g['benefit_delta_units'];selected=choose(costs,b,budget_units);assert selected is not None
 prediction=sum(raw[i][(selected>>i)&1] for i in range(8));assert prediction<=budget
 actual=replay(names,selected,budget);assert actual['status']=='COMPLETE_EXACT_MODEL_BUDGET' and actual['used_ticks']==prediction
 # Prove actual per-query guard refuses exact insufficient budget before issuing next call.
 first=traces[names[0]][['stack','register'][selected&1]][0][3];negative=replay(names,selected,first-1);assert negative['actual_native_calls']==0 and negative['status']=='WORK_BUDGET_REFUSED_BEFORE_QUERY'
 minimum_native=choose(costs,b,minsum//unit,255);infeasible=choose(costs,b,(minsum-1)//unit,255);assert infeasible is None
 groups.append({'group':g['group'],'cases':names,'raw_stock_vm_ticks':raw,'quantum':unit,'upper_cost_units':costs,'budget_ticks':budget,'native_choice_mask':selected,'raw_exact_predicted_ticks':prediction,'actual_selected_native_replay':actual,'actual_budget_prequery_negative':negative,'minimum_raw_budget_native_result':minimum_native,'below_minimum_native_refusal':True,'calibration_benefit_units':b})
# Quantization conservative bound proof for any nonnegative selected costs.
q=z3.Int('q');actuals=[z3.Int(f'a{i}') for i in range(8)];ceil=[z3.Int(f'c{i}') for i in range(8)];budget=z3.Int('budget');bu=z3.Int('bu')
solver=z3.Solver();solver.add(q>=1,budget>=0,bu*q<=budget,*[z3.And(a>=0,c>=0,c*q>=a) for a,c in zip(actuals,ceil)],sum(ceil)<=bu,sum(actuals)>budget);solver.set(timeout=10000);res=solver.check();assert res==z3.unsat,res
for fd,dll,fs,raw in live:verify_loaded_symbols(fd,fs);assert os.pread(fd,len(raw)+1,0)==raw
result={'schema':'hepta.audit.native-macro-exact-semantic-work-budget.v1','actual_native_policy_queries':queries,'actual_groups':groups,'actual_complete_selected_groups':len(groups),'actual_budget_overruns':sum(g['actual_selected_native_replay']['used_ticks']>g['budget_ticks'] for g in groups),'actual_budget_prequery_zero_call_refusals':sum(g['actual_budget_prequery_negative']['actual_native_calls']==0 for g in groups),'actual_positive_native_replay_calls':sum(g['actual_selected_native_replay']['actual_native_calls'] for g in groups),'actual_conservative_cost_quantization_smt_unsat_sha256':sha(solver.to_smt2().encode()),'scope':'exact finite known HIA semantic VM tick budget for replay of previously observed immutable compiler query arguments, actual native results match. Not native wall time, machine instructions, arbitrary input/static security/admission or general NDU.'}
(D/'BUDGET.json').write_text(json.dumps(result,indent=2,sort_keys=True)+'\n');print(json.dumps({k:v for k,v in result.items() if k!='actual_groups'},sort_keys=True))
