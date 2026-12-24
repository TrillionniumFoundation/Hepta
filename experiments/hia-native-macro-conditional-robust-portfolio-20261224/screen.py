from pathlib import Path
import ctypes,json,csv,itertools,hashlib,sys
import z3
CORE,D,PRE=map(Path,sys.argv[1:4]);sys.path.insert(0,str(CORE.resolve()))
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program_native import emit_program_machine
sha=lambda b:hashlib.sha256(b).hexdigest();M=(1<<64)-1
p=assemble_program((D/'screen.hepta').read_bytes());assert emit_program_machine(p).object_bytes==(D/'screen.o').read_bytes();lib=ctypes.CDLL(str((D/'screen.so').resolve()))
f={}
for name,n in [('screen_step',3),('screen_finish',1),('advance',4),('better',2)]:fn=getattr(lib,name);fn.argtypes=[ctypes.c_uint64]*n;fn.restype=ctypes.c_uint64;f[name]=fn
counts={n:0 for n in f}
def ask(n,*a):counts[n]+=1;return f[n](*a)
prev=json.loads((PRE/'PORTFOLIO.json').read_bytes());sizes=prev['explicit_conservative_group_code_bytes'];cost=prev['exact_train_group_cost_ps'];samples={}
for r in csv.reader((PRE/'RUN.csv').open()):
 if r[0]!='sample':continue
 run,g,a,_,n,cpu,wall,ck=map(int,r[1:]);samples[run,g,a]=round(cpu*1000/n)
eligible=[];witness=[]
for g in range(6):
 row=[]
 for a in range(5):
  state=0;wins=0
  for run in range(5):
   x=samples[run,g,a];y=samples[run,g,4];wins+=int(x*100<=y*99);state=ask('screen_step',state,x,y);assert state==(run+1)|(wins<<3)
  allowed=ask('screen_finish',state);assert allowed==int(wins>=4);row.append(bool(allowed) or a==4);witness.append({'group':g,'arm':a,'actual_threshold_wins':wins,'eligible':bool(allowed) or a==4})
 eligible.append(row)
def pack(c,b,path):return c|(b<<24)|(path<<36)
def unpack(v):return v&16777215,(v>>24)&4095,(v>>36)&262143
budget=1500;dp={0:0}
for g in range(6):
 nxt={}
 for state in dp.values():
  for a in range(5):
   if not eligible[g][a]:continue
   out=ask('advance',state,pack(cost[g][a],sizes[g][a],a),g,budget)
   if out==M:continue
   b=unpack(out)[1];nxt[b]=ask('better',nxt.get(b,M),out)
 dp=nxt
winner=M
for x in dp.values():winner=ask('better',winner,x)
def obj(ch):return sum(cost[g][a] for g,a in enumerate(ch)),sum(sizes[g][a] for g,a in enumerate(ch)),sum(a<<(3*g) for g,a in enumerate(ch))
feas=[obj(ch) for ch in itertools.product(range(5),repeat=6) if all(eligible[g][a] for g,a in enumerate(ch)) and sum(sizes[g][a] for g,a in enumerate(ch))<=budget]
assert unpack(winner)==min(feas);score,bytes_,path=unpack(winner);choice=[(path>>(3*g))&7 for g in range(6)]
for args in [(7,100,100),(0,0,100),(0,100,0),(0,16777216,100)]:assert ask('screen_step',*args)==M
assert ask('screen_finish',0)==M
# Independent proof of bounded threshold arithmetic using 64-bit unsigned words.
a,b=z3.BitVecs('observed incumbent',64);s=z3.Solver();s.add(z3.ULE(a,16777215),z3.ULE(b,16777215),z3.Or(z3.UGT(a*100,1677721500),z3.UGT(b*99,1660944285)));assert s.check()==z3.unsat
out={'schema':'hepta.audit.native-context-stability-screen.v1','native_core_sha256':p.sha256,'native_object_sha256':sha((D/'screen.o').read_bytes()),'training_source_sha256':sha((PRE/'RUN.csv').read_bytes()),'previous_model_sha256':sha((PRE/'PORTFOLIO.json').read_bytes()),'rule':'known all-combined incumbent; require >=4/5 paired training observations with >=1% improvement; then exact median-cost DP within 1500 modeled bytes','actual_native_queries':counts,'actual_guard_refusals':5,'abstract_threshold_no_overflow_unsat_sha256':sha(s.to_smt2().encode()),'screen':witness,'eligible_matrix':eligible,'independent_feasible_configurations':len(feas),'selected_arms':choice,'training_cost_ps':score,'modeled_bytes':bytes_,'scope':'pre-registered finite risk-aware observed cost screen, not universal NDU theory or hard CPU guarantee'}
(D/'SCREEN.json').write_text(json.dumps(out,sort_keys=True,indent=2)+'\n');print(choice,bytes_,len(feas),counts)
