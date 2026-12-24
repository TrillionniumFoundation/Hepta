"""Finite 64-choice actual whole-portfolio plan search, independent proof for each.
Training selection uses complete six-call workload; held-out seeds never select.
"""
from pathlib import Path
from contextlib import ExitStack
from hashlib import sha256
import ctypes,_ctypes,json,os,random,statistics,subprocess,sys
ROOT=Path(sys.argv[1]).resolve(strict=True);BASE=Path(sys.argv[2]).resolve(strict=True);OUT=Path(sys.argv[3]).resolve();OUT.mkdir(exist_ok=False)
sys.path.insert(0,str(ROOT))
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_x64_scalar_leaf_module_validation import bind_x64_leaf_module_object
from hepta.hia_x64_scalar_leaf_module_plan import build_verified_x64_leaf_module_object
from hepta.hia_program_selfhost import _sealed_executable
from hepta.native_mapping_identity import verify_loaded_symbols
def sha(b):return sha256(b).hexdigest()
def canon(x):return json.dumps(x,sort_keys=True,separators=(",",":"),allow_nan=False).encode()
prep=json.loads((BASE/"preparation.json").read_bytes());prior=json.loads((BASE/"report.json").read_bytes());p=assemble_program((BASE/"affine.hepta").read_bytes())
assert p.sha256==prep["core_sha256"] and prep==prior["preparation"]
ks=prep["coefficients"];names=[f"affine{k}" for k in ks]
a=json.loads((BASE/"strength.plan.json").read_bytes());b=json.loads((BASE/"multiply.plan.json").read_bytes())
assert a["schema"]==b["schema"] and a["core_sha256"]==b["core_sha256"]==p.sha256
rows={}
for mask in range(1<<len(names)):
 label=f"portfolio-{mask:02x}";plan={**a,"functions":{n:(b if mask>>i&1 else a)["functions"][n] for i,n in enumerate(names)}}
 raw=canon(plan);(OUT/(label+".plan.json")).write_bytes(raw)
 obj=OUT/(label+".o")
 proof=build_verified_x64_leaf_module_object(p,obj,machine_plan=raw,timeout_ms=15000,timeout_seconds=60)
 assert proof["ok"] and proof["status"]=="verified_object_published_not_executed"
 proofraw=canon(proof);(OUT/(label+".proof.json")).write_bytes(proofraw)
 so=OUT/(label+".so");subprocess.run(["ld","-shared","-z","noexecstack","-o",str(so),str(obj)],check=True)
 rows[label]={"mask":mask,"object_sha256":sha(obj.read_bytes()),"proof_sha256":sha(proofraw),"plan_sha256":sha(raw),"linked_sha256":sha(so.read_bytes()),"object_bytes":len(obj.read_bytes()),"proof_ok":True}
 if mask%8==7:print(json.dumps({"qualified_complete_portfolios":mask+1},sort_keys=True),flush=True)
(OUT/"candidate-inventory.json").write_text(json.dumps(rows,indent=2,sort_keys=True)+"\n")
U=ctypes.c_uint64;P=ctypes.c_void_p
h=ctypes.CDLL(str(BASE/"bench.so"));h.measure_portfolio.argtypes=[ctypes.POINTER(P),U,U,ctypes.POINTER(U)];h.measure_portfolio.restype=U
h.check_entry.argtypes=[P,U,U,ctypes.POINTER(U)];h.check_entry.restype=ctypes.c_int
rng=random.Random(20261225);mask64=(1<<64)-1
affinity={"set":False}
try:
 original=os.sched_getaffinity(0);cpu=min(original);os.sched_setaffinity(0,{cpu});affinity={"set":True,"cpu":cpu}
except OSError as e:affinity={"set":False,"errno":e.errno}
def addr(f):return ctypes.cast(f,P)
def load(stack,path,objpath=None):
 raw=path.read_bytes();fd,seals=_sealed_executable(raw);stack.callback(os.close,fd);assert os.pread(fd,len(raw)+1,0)==raw
 lib=ctypes.CDLL("/proc/self/fd/"+str(fd),mode=os.RTLD_LOCAL|os.RTLD_NOW);stack.callback(_ctypes.dlclose,lib._handle)
 fs={n:getattr(lib,n) for n in names}
 for f in fs.values():f.argtypes=[U,U];f.restype=U
 verify_loaded_symbols(fd,fs)
 expected={}
 if objpath is not None:
  text,m=bind_x64_leaf_module_object(objpath.read_bytes(),tuple(names))
  for n in names:
   e=m["exports"][n];expected[n]=text[e["offset"]:e["offset"]+e["size"]]
   assert ctypes.string_at(addr(fs[n]).value,len(expected[n]))==expected[n]
 return fs,(P*len(names))(*[addr(fs[n]) for n in names]),expected
def measure(key,lib,seed,count):
 r=U();ns=h.measure_portfolio(lib[1],seed,count,ctypes.byref(r));assert ns>0
 return ns,r.value
with ExitStack() as stack:
 libs={}
 for label,r in rows.items():
  path=OUT/(label+".so");assert sha(path.read_bytes())==r["linked_sha256"]
  libs[label]=load(stack,path,OUT/(label+".o"))
 for key in ("ordinary","gcc","rust","mixed"):
  path=BASE/(key+".so");libs[key]=load(stack,path,BASE/"mixed.o" if key=="mixed" else None)
  expect=(prior.get("mixed_object_sha256") if key=="mixed" else prep[key+"_linked_sha256"])
  if key!="mixed":assert sha(path.read_bytes())==expect
 # Same fixed correctness corpus per six-leaf candidate; each checked actual ABI.
 vec=[(0,0),(mask64,mask64),(1<<63,1)]+[(rng.getrandbits(64),rng.getrandbits(64)) for _ in range(128)]
 checks=0
 for label in rows:
  fs=libs[label][0]
  for n,k in zip(names,ks):
   for x,y in vec:
    r=U();assert h.check_entry(addr(fs[n]),x,y,ctypes.byref(r))==1 and r.value==(k*x+y)&mask64
    checks+=1
 train_keys=list(rows)+["ordinary"]
 train={k:[] for k in train_keys};train_n=1<<18
 for rnd in range(7):
  seed=rng.getrandbits(64);order=train_keys.copy();rng.shuffle(order);ret=[]
  for k in order:
   ns,r=measure(k,libs[k],seed,train_n);train[k].append(ns);ret.append(r)
  assert len(set(ret))==1
  print(json.dumps({"training_round":rnd+1},sort_keys=True),flush=True)
 median={k:statistics.median(v) for k,v in train.items()}
 selected=min(rows,key=lambda x:(median[x],x))
 # Heldout includes extra baselines; none influences selection.
 uniform_a="portfolio-00";uniform_b=f"portfolio-{(1<<len(names))-1:02x}"
 hs=list(dict.fromkeys([selected,uniform_a,uniform_b,"mixed","ordinary","gcc","rust"]))
 hold={k:[] for k in hs};hold_n=1<<20
 for rnd in range(11):
  seed=rng.getrandbits(64);order=hs.copy();rng.shuffle(order);ret=[]
  for k in order:
   ns,r=measure(k,libs[k],seed,hold_n);hold[k].append(ns);ret.append(r)
  assert len(set(ret))==1
 for label,(fs,_,expected) in libs.items():
  for n,raw in expected.items():assert ctypes.string_at(addr(fs[n]).value,len(raw))==raw
 result={"schema":"hepta.audit.experimental.x64-affine-global-portfolio-observation.v1","core_sha256":p.sha256,"candidate_inventory_sha256":sha((OUT/"candidate-inventory.json").read_bytes()),
         "actual_proved_complete_portfolios":len(rows),"actual_abi_calls":checks,"training":{"rounds":7,"calls_per_round":train_n*len(names),"cpu_ns":train,"median":median},
         "selected":selected,"selected_plan":rows[selected],"affinity":affinity,
         "heldout":{"rounds":11,"calls_per_round":hold_n*len(names),"cpu_ns":hold,"median_ns_per_call":{k:statistics.median(x)/(hold_n*len(names)) for k,x in hold.items()}},
         "production_activated":False,"scope":"finite 64 portfolios, explicit measured six-leaf workload, train/held-out separation, no universal or automatic adoption"}
 (OUT/"report.json").write_text(json.dumps(result,indent=2,sort_keys=True)+"\n")
 print(json.dumps({"selected":selected,"actual_abi_calls":checks,"heldout":result["heldout"]["median_ns_per_call"]},sort_keys=True),flush=True)
