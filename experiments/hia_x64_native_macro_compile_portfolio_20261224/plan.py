"""Exact bounded native compile/run portfolio: calibration separated from held-out."""
from pathlib import Path
import csv,collections,ctypes,hashlib,json,os,random,statistics,struct,sys,math
import z3
CORE,D,R,S=map(Path,sys.argv[1:5]);sys.path.insert(0,str(CORE.resolve()))
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program_native import emit_program_machine
from hepta.hia_program_selfhost import _sealed_executable
from hepta.native_mapping_identity import verify_loaded_symbols
sha=lambda b:hashlib.sha256(b).hexdigest()
p=assemble_program((D/'portfolio.hepta').read_bytes());assert p.sha256=='520116046f89b95de0b1220dff4a20063af10419da1c620d27e1cb5ae7beca60';assert emit_program_machine(p).object_bytes==(D/'portfolio.o').read_bytes()
raw=(D/'portfolio.so').read_bytes();fd,_=_sealed_executable(raw);assert os.pread(fd,len(raw)+1,0)==raw;dll=ctypes.CDLL('/proc/self/fd/'+str(fd),mode=os.RTLD_LOCAL|os.RTLD_NOW);fun=dll.choose;fun.argtypes=[ctypes.c_uint64]*6;fun.restype=ctypes.c_uint64;verify_loaded_symbols(fd,{'choose':fun})
MASK=(1<<64)-1;BIAS=32768*8
def pack(values):
 assert len(values)==8 and all(-32768<=x<=32767 for x in values);a=[x+32768 for x in values];return [sum(a[j+i]<<(16*i) for i in range(4)) for j in (0,4)]
def oracle(c,b,slack,allowed):
 valid=[(sum(b[i] for i in range(8) if m>>i&1),sum(c[i] for i in range(8) if m>>i&1),m) for m in range(256) if m&allowed==m and sum(c[i] for i in range(8) if m>>i&1)<=slack]
 if not valid:return None
 gain,cost,m=min(valid,key=lambda r:(-r[0],r[1],r[2]));return (m,gain,cost)
calls=0
def ask(c,b,slack,allowed):
 global calls
 args=pack(c)+pack(b)+[slack+BIAS,allowed];got=fun(*args);calls+=1;want=oracle(c,b,slack,allowed)
 if want is None:assert got==MASK;return None
 m,gain,cost=want;assert got==(m|((gain+BIAS)<<8)|((cost+BIAS)<<28));return {'mask':m,'gain_units':gain,'cost_delta_units':cost}
def measured(files,armrange=(0,1)):
 groups=collections.defaultdict(lambda:[[],[]])
 for fn in files:
  for row in csv.DictReader(fn.open()):
   arm=int(row['arm'])
   if arm in armrange:
    value=int(row.get('cpu_ns',row.get('ns')))/int(row['reps']);groups[row['case']][arm].append(value)
 return {name:[statistics.median(v) for v in values] for name,values in groups.items()}
cal_compile=measured([D/'compile-0.csv']);hold_compile=measured([D/'compile-1.csv',D/'compile-2.csv']);cal_run=measured([R/'bench-0.csv']);hold_run=measured([R/'bench-1.csv',R/'bench-2.csv'])
names=json.loads((D/'FIXTURE.json').read_bytes())['names'];assert set(names)==set(cal_compile)==set(cal_run)==set(hold_compile)==set(hold_run)
unit=250;inv=[64,256,1024,4096,16384,65536,262144,1048576];groups=[]
for gi in range(6):
 ns=names[gi*8:gi*8+8];n=[inv[(i+gi)%8] for i in range(8)]
 raw_costs=[cal_compile[k][1]-cal_compile[k][0] for k in ns]
 raw_gains=[(cal_compile[k][0]-cal_compile[k][1])+n[i]*(cal_run[k][0]-cal_run[k][1]) for i,k in enumerate(ns)]
 unit=max(250,250*math.ceil(max(map(abs,raw_costs+raw_gains))/30000/250))
 costs=[round(x/unit) for x in raw_costs];gains=[round(x/unit) for x in raw_gains]
 assert max(map(abs,costs+gains))<32768
 slack=max(0,sum(max(0,c) for c in costs)//3)
 budgets=[sum(min(0,c) for c in costs),0,slack,sum(max(0,c) for c in costs)]
 variants=[{'slack_units':b,'result':ask(costs,gains,b,255)} for b in budgets]
 main=variants[2]['result'];assert main is not None
 # independent greedy comparator with a simple monotone improvement policy
 mask=0;cost=0
 for i in sorted(range(8),key=lambda i:(costs[i]>=0,-gains[i]/max(1,costs[i]),i)):
  if gains[i]>0 and cost+costs[i]<=slack:mask|=1<<i;cost+=costs[i]
 def objective(c,r,m):return sum(c[k][(m>>i)&1]+n[i]*r[k][(m>>i)&1] for i,k in enumerate(ns))
 def compile_time(c,m):return sum(c[k][(m>>i)&1] for i,k in enumerate(ns))
 arms={'stack':0,'register':255,'native_budget':main['mask'],'greedy':mask}
 cal_budget=sum(cal_compile[k][0] for k in ns)+slack*unit
 # Held-out exact observed cost estimate, not measured budget guarantee.
 observed={label:{'mask':m,'calibration_estimated_ns':objective(cal_compile,cal_run,m),'heldout_estimated_ns':objective(hold_compile,hold_run,m),'heldout_compile_ns':compile_time(hold_compile,m),'calibration_compile_ns':compile_time(cal_compile,m),'calibration_budget_feasible_exact_quantized':sum(costs[i] for i in range(8) if m>>i&1)<=slack} for label,m in arms.items()}
 groups.append({'group':gi,'cases':ns,'invocations':n,'unit_ns':unit,'raw_cost_delta_ns':raw_costs,'raw_benefit_ns':raw_gains,'cost_delta_units':costs,'benefit_delta_units':gains,'calibration_budget_ns':cal_budget,'budget_variants':variants,'arms':observed})
# Independent exact objective test over 192 varied signed deltas and feasibility masks.
rng=random.Random(202612241845);controls=[]
for _ in range(192):
 c=[rng.randrange(-32768,32768) for _ in range(8)];b=[rng.randrange(-32768,32768) for _ in range(8)];slack=rng.randrange(-200000,200001);allowed=rng.randrange(256);got=ask(c,b,slack,allowed);controls.append({'c':c,'b':b,'slack':slack,'allowed':allowed,'result':got})
for args in ([0,0,0,0,524281,255],[0,0,0,0,BIAS,256]):assert fun(*args)==MASK;calls+=1
# Arithmetic bounds of packed objective and exact decoding of possible outputs.
x=[z3.BitVec(f'x{i}',16) for i in range(8)];summ=sum([z3.ZeroExt(48,v) for v in x],z3.BitVecVal(0,64));s=z3.Solver();s.add(z3.UGT(summ,524280));assert s.check()==z3.unsat;proofs=[{'property':'sum8_u16_bound','sha256':sha(s.to_smt2().encode())}]
m=z3.BitVec('mask',64);b=z3.BitVec('benefit',64);c=z3.BitVec('cost',64);packed=m|(b<<8)|(c<<28)
for name,expr,val in [('mask',packed&255,m),('benefit',(packed>>8)&((1<<20)-1),b),('cost',(packed>>28)&((1<<20)-1),c)]:
 s=z3.Solver();s.add(z3.ULE(m,255),z3.ULE(b,524280),z3.ULE(c,524280),expr!=val);assert s.check()==z3.unsat;proofs.append({'property':name,'sha256':sha(s.to_smt2().encode())})
verify_loaded_symbols(fd,{'choose':fun});assert os.pread(fd,len(raw)+1,0)==raw
out={'schema':'hepta.audit.native-finite-macro-compile-portfolio.v1','exact_policy_source_sha256':sha((D/'portfolio.hepta').read_bytes()),'exact_policy_core_sha256':p.sha256,'exact_policy_object_sha256':sha((D/'portfolio.o').read_bytes()),'actual_native_policy_queries':calls,'actual_calibration_groups':groups,'actual_synthetic_controls':controls,'actual_bound_proofs':proofs,'unit_ns':'per-group deterministic calibration scale >=250ns, preserved raw costs; initial fixed scale overflow explicitly recorded','actual_compile_receipts_sha256':{q.name:sha(q.read_bytes()) for q in D.glob('compile-*.csv')},'actual_runtime_receipts_sha256':{q.name:sha(q.read_bytes()) for q in R.glob('bench-*.csv')},'scope':'exact finite eight-task exhaustive signed-quantized compile budget/expected total cost choice. Measured inputs from independent native compile and prior runtime calibration. Not general NDU or installation/ordinary execution authority.'}
(D/'PLAN.json').write_text(json.dumps(out,indent=2,sort_keys=True)+'\n');print(json.dumps({'calls':calls,'groups':[{k:g[k] for k in ('group','arms')} for g in groups]},sort_keys=True))
