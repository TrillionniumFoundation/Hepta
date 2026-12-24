"""Budget robustness experiment: use only prior phase0 calibration, freeze before next macro runs."""
from pathlib import Path
import collections,csv,ctypes,hashlib,json,math,os,statistics,sys
P,D,CORE=map(Path,sys.argv[1:4]);sys.path.insert(0,str(CORE.resolve()))
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program_native import emit_program_machine
from hepta.hia_program_selfhost import _sealed_executable
from hepta.native_mapping_identity import verify_loaded_symbols
sha=lambda b:hashlib.sha256(b).hexdigest();source=assemble_program((P/'portfolio.hepta').read_bytes());assert emit_program_machine(source).object_bytes==(P/'portfolio.o').read_bytes()
raw=(P/'portfolio.so').read_bytes();fd,_=_sealed_executable(raw);assert os.pread(fd,len(raw)+1,0)==raw;dll=ctypes.CDLL('/proc/self/fd/'+str(fd),mode=os.RTLD_LOCAL|os.RTLD_NOW);f=dll.choose;f.argtypes=[ctypes.c_uint64]*6;f.restype=ctypes.c_uint64;verify_loaded_symbols(fd,{'choose':f})
p=json.loads((P/'PLAN.json').read_bytes());cal=collections.defaultdict(lambda:[[],[]])
for r in csv.DictReader((P/'compile-0.csv').open()):cal[r['case']][int(r['arm'])].append(int(r['cpu_ns'])/int(r['reps']))
macro=collections.defaultdict(list)
for r in csv.DictReader((P/'macro-0.csv').open()):macro[int(r['group'])].append(r)
def pack(xs):
 assert len(xs)==8 and all(-32768<=x<=32767 for x in xs);return [sum((xs[j+i]+32768)<<(16*i) for i in range(4)) for j in (0,4)]
def choose(c,b,slack):
 args=pack(c)+pack(b)+[262144+slack,255];assert 0<=args[-2]<=524280
 got=f(*args);valid=[(sum(b[i] for i in range(8) if m>>i&1),sum(c[i] for i in range(8) if m>>i&1),m) for m in range(256) if sum(c[i] for i in range(8) if m>>i&1)<=slack]
 if not valid:assert got==(1<<64)-1;return None
 benefit,cost,m=min(valid,key=lambda x:(-x[0],x[1],x[2]));assert got==m|((benefit+262144)<<8)|((cost+262144)<<28);return m
groups=[];calls=0
for g in p['actual_calibration_groups']:
 ns=g['cases'];gi=g['group'];ratios=[]
 for row in macro[gi]:
  mask=int(row['mask']);estimated=sum(statistics.median(cal[k][(mask>>i)&1]) for i,k in enumerate(ns));ratios.append(int(row['compile_cpu_ns'])/estimated)
 cold_factor=max(1,max(ratios));options=[]
 for margin in (1.0,1.05,1.10,1.25):
  factor=cold_factor*margin;robust=[[max(cal[k][a])*factor for a in range(2)] for k in ns];unit=g['unit_ns'];absolute=[[math.ceil(x/unit) for x in c] for c in robust];budget_units=math.floor(g['calibration_budget_ns']/unit);slack=budget_units-sum(x[0] for x in absolute);delta=[x[1]-x[0] for x in absolute];benefit=g['benefit_delta_units'];mask=choose(delta,benefit,slack);calls+=1
  assert mask is None or sum(absolute[i][(mask>>i)&1] for i in range(8))<=budget_units
  options.append({'margin':margin,'cold_factor':cold_factor,'total_factor':factor,'robust_estimated_ns':robust,'absolute_rounded_units':absolute,'slack_units':slack,'native_mask':mask,'estimated_compile_total_ns':None if mask is None else sum(robust[i][(mask>>i)&1] for i in range(8))})
 main=options[1];absolute=main['absolute_rounded_units'];minimum=sum(min(x) for x in absolute);maximum=sum(max(x) for x in absolute);unit=g['unit_ns']
 # Separate explicitly enlarged experimental budget, never claim original complied.
 revised_units=max(math.floor(g['calibration_budget_ns']/unit),minimum+((maximum-minimum)//4))
 revised_slack=revised_units-sum(x[0] for x in absolute);delta=[x[1]-x[0] for x in absolute];revised=choose(delta,g['benefit_delta_units'],revised_slack);calls+=1
 assert revised is not None and sum(absolute[i][(revised>>i)&1] for i in range(8))<=revised_units
 groups.append({'group':gi,'cases':ns,'invocations':g['invocations'],'original_budget_ns':g['calibration_budget_ns'],'revised_experimental_budget_ns':revised_units*unit,'minimum_robust_budget_ns':minimum*unit,'original_mask':g['arms']['native_budget']['mask'],'greedy_mask':g['arms']['greedy']['mask'],'robust_original_mask':main['native_mask'],'robust_revised_mask':revised,'margin_options':options,'calibration_only_ratios':ratios})
verify_loaded_symbols(fd,{'choose':f});assert os.pread(fd,len(raw)+1,0)==raw
result={'schema':'hepta.audit.native-macro-robust-budget.v1','base_policy_plan_sha256':sha((P/'PLAN.json').read_bytes()),'only_macro_phase0_calibration_sha256':sha((P/'macro-0.csv').read_bytes()),'only_compile_phase0_calibration_sha256':sha((P/'compile-0.csv').read_bytes()),'actual_native_queries':calls,'primary_margin':1.05,'groups':groups,'native_primary_feasible_groups':sum(g['robust_original_mask'] is not None for g in groups),'no_feasible_mask_means_zero_execution':True,'scope':'finite conservative estimated compile resource selection with independent exact enumeration, max observed calibration plus cold factor; not a hard budget or future upper bound.'}
(D/'ROBUST_PLAN.json').write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
print([(g['group'],g['original_mask'],g['robust_original_mask'],g['robust_revised_mask'],round(g['margin_options'][1]['cold_factor'],3)) for g in groups])
