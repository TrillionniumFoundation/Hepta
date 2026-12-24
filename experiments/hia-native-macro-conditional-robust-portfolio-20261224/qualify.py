from pathlib import Path
import ctypes,json,csv,hashlib,statistics,itertools,sys
import z3
CORE,D,OLD,SIM=map(Path,sys.argv[1:5]);sys.path.insert(0,str(CORE.resolve()))
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program_native import emit_program_machine
sha=lambda b:hashlib.sha256(b).hexdigest();M=(1<<64)-1
p=assemble_program((D/'portfolio.hepta').read_bytes());assert emit_program_machine(p).object_bytes==(D/'planner.o').read_bytes()
lib=ctypes.CDLL(str((D/'planner.so').resolve()));advance=lib.advance;advance.argtypes=[ctypes.c_uint64]*4;advance.restype=ctypes.c_uint64;better=lib.better;better.argtypes=[ctypes.c_uint64]*2;better.restype=ctypes.c_uint64
groups=json.load(open(D/'GROUPS.json'))['groups'];old=json.load(open(OLD/'actual.json'))['actual_cases'];simplified=json.load(open(SIM/'SIMPLIFY.json'))['cases'];assert len(old)==len(simplified)==len(groups)==373
code0=[r['code_hex'] for r in old];code1=[r['actual_code'] for r in simplified];samples=list(csv.reader((D/'RUN.csv').open()));assert len(samples)==302
# Independent exact integer oracle for actual correctness checksum and group sums.
mask=M;seed=202612242011
def mix():
 global seed
 seed=(seed+0x9e3779b97f4a7c15)&mask;z=seed;z=((z^(z>>30))*0xbf58476d1ce4e5b9)&mask;z=((z^(z>>27))*0x94d049bb133111eb)&mask;return z^(z>>31)
ins=[];boundary=[0,1,2,(1<<63)-1,1<<63,M]
for j in range(4096):
 a,b,c,d=[mix() for _ in range(4)]
 if j<36:a=boundary[j//6];b=boundary[j%6]
 ins.append((a,b,c,d))
def expected(r,v):
 v=list(v)
 for op,a,b,c,d in r['ops']:
  a,b,c,d=v[a],v[b],v[c],v[d]
  if op==1:x=a+b
  elif op==2:x=a-b
  elif op==3:x=a*b
  elif op==4:x=a&b
  elif op==5:x=a|b
  elif op==6:x=a^b
  elif op==7:x=c if a<b else d
  else:x=c if (a^(1<<63))<(b^(1<<63)) else d
  v.append(x&M)
 return v[r['result']]
digest=0;sums=[0]*6
for row,k in zip(old,groups):
 for inp in ins:
  v=expected(row,inp);digest=(((digest<<7)|(digest>>57))&M)^v;sums[k]=(sums[k]+v)&M
assert samples[1][0]=='correctness' and int(samples[1][1])==373*4096 and int(samples[1][2])==digest
actual={}
for row in samples[2:]:
 assert row[0]=='sample';run,g,a,order,count,cpu,wall,checksum=map(int,row[1:]);assert count==groups.count(g)*4096*12 and checksum==(sums[g]*12)&M
 assert (run,g,a) not in actual;actual[run,g,a]=(count,cpu,wall)
assert len(actual)==300
sizes=[];train=[];hold=[];counts=[]
for g in range(6):
 ids=[i for i,x in enumerate(groups) if x==g];counts.append(len(ids))
 all_old=[code0[i] for i in ids];all_new=[code1[i] for i in ids];b0=sum(len(bytes.fromhex(x)) for x in all_old);b1=sum(len(bytes.fromhex(x)) for x in set(all_old));b3=sum(len(bytes.fromhex(x)) for x in all_new);b4=sum(len(bytes.fromhex(x)) for x in set(all_new))
 sizes.append([b0,b1,b1,b3,b4])
 def costs(runs):return [round(statistics.median(actual[r,g,a][1]/actual[r,g,a][0] for r in runs)*1000*len(ids)) for a in range(5)]
 train.append([round(max(actual[r,g,a][1]/actual[r,g,a][0] for r in range(5))*1000*len(ids))+10*sizes[g][a] for a in range(5)]);hold.append(costs(range(5,10)))
def pack(c,b,path):assert 0<=c<1<<24 and 0<=b<4096 and 0<=path<1<<18;return c|(b<<24)|(path<<36)
def unpack(v):return v&16777215,(v>>24)&4095,(v>>36)&262143
def tuple_choice(path):return [(path>>(3*g))&7 for g in range(6)]
def objective(ch):return sum(train[g][a] for g,a in enumerate(ch)),sum(sizes[g][a] for g,a in enumerate(ch)),sum(a<<(3*g) for g,a in enumerate(ch))
all_choices=[objective(ch) for ch in itertools.product(range(5),repeat=6)]
calls={'advance':0,'better':0}
def adv(*a):calls['advance']+=1;return advance(*a)
def best(*a):calls['better']+=1;return better(*a)
def solve(budget):
 dp={0:0};stages=[]
 for g in range(6):
  nxt={}
  for state in dp.values():
   c,b,path=unpack(state)
   for a in range(5):
    v=adv(state,pack(train[g][a],sizes[g][a],a),g,budget)
    if b+sizes[g][a]>budget:assert v==M;continue
    assert unpack(v)==(c+train[g][a],b+sizes[g][a],path|(a<<(3*g)))
    key=unpack(v)[1];old=nxt.get(key,M);picked=best(old,v)
    assert picked==(v if old==M or unpack(v)<unpack(old) else old);nxt[key]=picked
  stages.append(len(nxt));dp=nxt
 win=M
 for state in dp.values():win=best(win,state)
 feasible=[x for x in all_choices if x[1]<=budget]
 if not feasible:assert win==M;return {'budget':budget,'status':'INFEASIBLE_MODEL','stage_counts':stages}
 assert unpack(win)==min(feasible);cost,b,path=unpack(win);ch=tuple_choice(path)
 return {'budget':budget,'chosen_arms':ch,'train_robust_score_ps':cost,'modeled_bytes':b,'holdout_cost_ps':sum(hold[g][a] for g,a in enumerate(ch)),'stage_counts':stages,'feasible_configurations':len(feasible),'status':'FINITE_EXACT_MODEL_OPTIMUM'}
sol=[solve(b) for b in (1300,1323,1500,1800,2100,2622)]
# Independent all-input packing isolation and bounded sum field proofs.
c,b,o,q=z3.BitVecs('cost bytes optioncost optionbytes',64);s=z3.Solver();s.add(z3.ULE(c,16777215),z3.ULE(b,4095),z3.ULE(o,16777215),z3.ULE(q,4095),z3.ULE(c+o,16777215),z3.ULE(b+q,4095));packed=(c+o)|((b+q)<<24);s.add(z3.Or((packed&16777215)!=c+o,(z3.LShR(packed,24)&4095)!=b+q));assert s.check()==z3.unsat
baseline=[{'arm':i,'model_bytes':sum(row[i] for row in sizes),'train_robust_score_ps':sum(row[i] for row in train),'holdout_cost_ps':sum(row[i] for row in hold)} for i in range(5)]
out={'schema':'hepta.audit.native-contextual-robust-portfolio.v1','native_core_sha256':p.sha256,'native_object_sha256':sha((D/'planner.o').read_bytes()),'actual_correctness_calls':373*4096*5,'actual_independent_oracle_rows':373*4096,'actual_timed_calls':sum(x[0] for x in actual.values()),'actual_group_samples':len(actual),'actual_native_dp_queries':calls,'independent_exhaustive_configurations_per_budget':len(all_choices),'field_packing_unsat_sha256':sha(s.to_smt2().encode()),'exact_train_group_robust_score_ps':train,'exact_holdout_group_cost_ps':hold,'explicit_conservative_group_code_bytes':sizes,'groups_counts':counts,'baseline':baseline,'solutions':sol,'scope':'finite robust utility proxy: per-group maximum training CPU cost from runs0–4 plus fixed10 ps/byte size penalty, native DP exact global finite model under conservative size budgets; prior holdout5–9 retained as known old data, new independent replay not yet used for selection'}
(D/'PORTFOLIO.json').write_text(json.dumps(out,sort_keys=True,indent=2)+'\n');print(json.dumps(out,sort_keys=True))
