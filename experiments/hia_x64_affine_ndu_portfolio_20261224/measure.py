"""Measure actual proof-gated plans and qualify a held-out mixed portfolio."""
from pathlib import Path
from contextlib import ExitStack
import ctypes,_ctypes,hashlib,json,os,random,statistics,struct,subprocess,sys
ROOT=Path(sys.argv[1]).resolve(strict=True);D=Path(sys.argv[2]).resolve(strict=True)
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(ROOT))
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_x64_scalar_leaf_module_validation import bind_x64_leaf_module_object
from hepta.hia_x64_scalar_leaf_module_plan import build_verified_x64_leaf_module_object
from hepta.hia_program_selfhost import _sealed_executable
from hepta.native_mapping_identity import verify_loaded_symbols
from tests.test_hia_x64_scalar_leaf_module_plan import ABI_ASSEMBLY
def sha(x):return hashlib.sha256(x).hexdigest()
prep=json.loads((D/"preparation.json").read_bytes());source=(D/"affine.hepta").read_bytes();p=assemble_program(source)
assert p.sha256==prep["core_sha256"] and sha(source)==prep["source_sha256"]
coeffs=prep["coefficients"];names=[f"affine{k}" for k in coeffs];variants=["strength","multiply","ordinary","gcc","rust"]
MASK=(1<<64)-1
rng=random.Random(20261224)
def full_symbols(raw,names):
 assert raw[:6]==b"\x7fELF\x02\x01"
 shoff=struct.unpack_from("<Q",raw,40)[0];size,num,names_idx=struct.unpack_from("<HHH",raw,58);assert size==64
 secs=[struct.unpack_from("<II4QII2Q",raw,shoff+i*size) for i in range(num)]
 result={}
 for s in secs:
  if s[1]!=11:continue
  strings=secs[s[6]];st=raw[strings[4]:strings[4]+strings[5]]
  for a in range(s[4],s[4]+s[5],24):
   at,info,other,idx,va,sz=struct.unpack_from("<IBBHQQ",raw,a)
   n=st[at:st.index(b"\0",at)].decode(errors="replace")
   if n in names:
    assert idx!=0 and sz>0 and n not in result
    sec=secs[idx];fo=sec[4]+va-sec[3];assert sec[4]<=fo and fo+sz<=sec[4]+sec[5]
    result[n]=raw[fo:fo+sz]
 assert set(result)==set(names)
 return result
def load(stack,label):
 raw=(D/(label+".so")).read_bytes();expected=full_symbols(raw,names)
 fd,seals=_sealed_executable(raw);stack.callback(os.close,fd);assert os.pread(fd,len(raw)+1,0)==raw
 lib=ctypes.CDLL("/proc/self/fd/"+str(fd),mode=os.RTLD_LOCAL|os.RTLD_NOW);stack.callback(_ctypes.dlclose,lib._handle)
 f={n:getattr(lib,n) for n in names}
 for a in f.values():a.argtypes=[ctypes.c_uint64,ctypes.c_uint64];a.restype=ctypes.c_uint64
 verify_loaded_symbols(fd,f)
 for n in names:assert ctypes.string_at(ctypes.cast(f[n],ctypes.c_void_p).value,len(expected[n]))==expected[n]
 if label in ("strength","multiply","mixed"):
  text,m=bind_x64_leaf_module_object((D/(label+".o")).read_bytes(),tuple(names))
  for n in names:
   e=m["exports"][n];assert text[e["offset"]:e["offset"]+e["size"]]==expected[n]
 return f,expected
(D/"abi.S").write_text(ABI_ASSEMBLY)
subprocess.run(["gcc","-O3","-shared","-fPIC",str(HERE/"bench.c"),str(D/"abi.S"),"-Wl,-z,noexecstack","-o",str(D/"bench.so")],check=True)
h=ctypes.CDLL(str(D/"bench.so"))
U=ctypes.c_uint64;P=ctypes.c_void_p
h.measure_leaf.argtypes=[P,U,U,ctypes.POINTER(U)];h.measure_leaf.restype=U
h.measure_portfolio.argtypes=[ctypes.POINTER(P),U,U,ctypes.POINTER(U)];h.measure_portfolio.restype=U
h.check_entry.argtypes=[P,U,U,ctypes.POINTER(U)];h.check_entry.restype=ctypes.c_int
def addr(f):return ctypes.cast(f,P)
def verify(label,fs):
 rr=[]
 edge=[0,1,2,(1<<63)-1,1<<63,MASK-1,MASK]
 corpus=random.Random(20261224)
 samples=[(x,y) for x in edge for y in edge]+[(corpus.getrandbits(64),corpus.getrandbits(64)) for _ in range(4096)]
 for n,k in zip(names,coeffs):
  ret=U()
  for a,b in samples:
   status=h.check_entry(addr(fs[n]),a,b,ctypes.byref(ret))
   assert status==1 and ret.value==(a*k+b)&MASK,(label,n,a,b,status,ret.value)
  rr.append({"function":n,"calls":len(samples)})
 return rr
def median(xs):return statistics.median(xs)
def measure_leaf(fs,n,i,count):
 ret=U();ns=h.measure_leaf(addr(fs[n]),i,count,ctypes.byref(ret));assert ns>0
 return ns,ret.value
with ExitStack() as stack:
 libs={label:load(stack,label) for label in variants}
 qualification={label:verify(label,libs[label][0]) for label in variants}
 train={n:{v:[] for v in ("strength","multiply")} for n in names}
 train_n=1<<20
 for n in names:
  for k in range(7):
   seed=rng.getrandbits(64);order=["strength","multiply"];rng.shuffle(order);checks=[]
   for v in order:
    ns,ret=measure_leaf(libs[v][0],n,seed,train_n);train[n][v].append(ns);checks.append(ret)
   assert checks[0]==checks[1]
 choices={n:min(("strength","multiply"),key=lambda v:(median(train[n][v]),v)) for n in names}
 a=json.loads((D/"strength.plan.json").read_bytes());b=json.loads((D/"multiply.plan.json").read_bytes())
 mixed={**a,"functions":{n:(a if choices[n]=="strength" else b)["functions"][n] for n in names}}
 raw=json.dumps(mixed,sort_keys=True,separators=(",",":")).encode();(D/"mixed.plan.json").write_bytes(raw)
 proof=build_verified_x64_leaf_module_object(p,D/"mixed.o",machine_plan=raw,timeout_ms=15000,timeout_seconds=60)
 assert proof["ok"] and proof["status"]=="verified_object_published_not_executed"
 (D/"mixed.proof.json").write_text(json.dumps(proof,indent=2,sort_keys=True)+"\n")
 subprocess.run(["ld","-shared","-z","noexecstack","-o",str(D/"mixed.so"),str(D/"mixed.o")],check=True)
 libs["mixed"]=load(stack,"mixed");qualification["mixed"]=verify("mixed",libs["mixed"][0])
 variants.append("mixed")
 # Held-out workload uses fresh seeds and no choice based on these values.
 held={v:[] for v in variants};niter=1<<20
 for round in range(11):
  seed=rng.getrandbits(64);order=variants.copy();rng.shuffle(order);returns=[]
  for v in order:
   arr=(P*len(names))(*[addr(libs[v][0][n]) for n in names]);ret=U()
   ns=h.measure_portfolio(arr,seed,niter,ctypes.byref(ret));assert ns>0
   held[v].append(ns);returns.append(ret.value)
  assert len(set(returns))==1
 loaded={}
 for v,(fs,expected) in libs.items():
  for n in names:assert ctypes.string_at(addr(fs[n]).value,len(expected[n]))==expected[n]
  loaded[v]={n:{"bytes":len(b),"sha256":sha(b)} for n,b in expected.items()}
 report={"schema":"hepta.audit.experimental.x64-affine-portfolio-observation.v1","preparation":prep,"choices":choices,
         "mixed_object_sha256":sha((D/"mixed.o").read_bytes()),"mixed_plan_sha256":sha(raw),"mixed_proof_ok":True,
         "qualification":qualification,"actual_abi_quotient_arithmetic_calls":sum(x["calls"] for q in qualification.values() for x in q),
         "training":{"rounds":7,"calls_per_round":train_n,"cpu_ns":train,"selection":"minimum training median per leaf; no holdout lookahead"},
         "heldout":{"rounds":11,"calls_per_round":niter*6,"cpu_ns":held,"median_ns_per_call":{v:median(x)/(niter*6) for v,x in held.items()}},
         "loaded_code":loaded,"production_activated":False}
 (D/"report.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n")
 print(json.dumps({"choices":choices,"actual_abi_calls":report["actual_abi_quotient_arithmetic_calls"],"heldout":report["heldout"]["median_ns_per_call"]},sort_keys=True))
