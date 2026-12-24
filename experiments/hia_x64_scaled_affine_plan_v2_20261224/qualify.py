"""Actual new complete supplied byte proof and same-source cross-compiler comparison."""
from pathlib import Path
from contextlib import ExitStack
import ctypes,_ctypes,hashlib,json,os,random,statistics,struct,subprocess,sys
ROOT=Path(sys.argv[1]).resolve(strict=True);BASE=Path(sys.argv[2]).resolve(strict=True);OUT=Path(sys.argv[3]).resolve();OUT.mkdir(exist_ok=False)
sys.path.insert(0,str(ROOT))
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_x64_scalar_leaf_module_validation import bind_x64_leaf_module_object,validate_x64_leaf_module_object
from hepta.hia_program_selfhost import _sealed_executable
from hepta.native_mapping_identity import verify_loaded_symbols
from explicit_v2 import SCHEMA,build,checker,canon,sha
p=assemble_program((BASE/"affine.hepta").read_bytes())
prep=json.loads((BASE/"preparation.json").read_bytes());assert p.sha256==prep["core_sha256"]
ks=prep["coefficients"];names=[f"affine{k}" for k in ks]
def lea(d,b,i,s):return {"op":"lea_scaled64","dst":d,"base":b,"index":i,"scale":s}
def ad(d,s):return {"op":"add64","dst":d,"src":s}
def mul(k):return {"op":"imul_imm8_64" if k<=127 else "imul_imm32_64","dst":"rax","src":"rdi","value":k}
tab={
 "affine3":[lea("rax","rdi","rdi",2),ad("rax","rsi"),{"op":"ret"}],
 "affine5":[lea("rax","rdi","rdi",4),ad("rax","rsi"),{"op":"ret"}],
 "affine10":[lea("rax","rdi","rdi",4),lea("rax","rsi","rax",2),{"op":"ret"}],
 "affine17":[mul(17),ad("rax","rsi"),{"op":"ret"}],
 "affine63":[mul(63),ad("rax","rsi"),{"op":"ret"}],
 "affine65537":[mul(65537),ad("rax","rsi"),{"op":"ret"}]}
plan={"schema":SCHEMA,"core_sha256":p.sha256,"functions":tab};raw=canon(plan);(OUT/"selected.plan.json").write_bytes(raw)
obj=OUT/"selected.o";result=build(p,obj,raw);assert result["ok"];(OUT/"proof.json").write_text(json.dumps(result,indent=2,sort_keys=True)+"\n")
# Old decoder must not accept the versioned scaled/immediate machine bytes.
old=validate_x64_leaf_module_object(p.canonical_bytes,obj.read_bytes());assert not old["ok"]
negative=[]
for name,fn in [("wrong-scale",lambda z:z["functions"]["affine3"][0].update(scale=4)),("wrong-immediate",lambda z:z["functions"]["affine65537"][0].update(value=65536)),("wrong-core",lambda z:z.update(core_sha256="f"*64)),("callee-save",lambda z:z["functions"]["affine3"][0].update(dst="rbx")),("bad-sib-scale",lambda z:z["functions"]["affine3"][0].update(scale=3))]:
 bad=json.loads(raw);fn(bad);dest=OUT/(name+".o")
 try:build(p,dest,canon(bad))
 except ValueError:assert not dest.exists();negative.append(name)
 else:raise RuntimeError(name+" admitted")
text,meta=bind_x64_leaf_module_object(obj.read_bytes(),tuple(names))
# Independent actual object bytes mutant: same legal scaled LEA but wrong scale.
data=bytearray(obj.read_bytes());at=obj.read_bytes().find(text);assert at>=64 and data[at:at+len(text)]==text
assert data[at+3]>>6==1
data[at+3]=(data[at+3]&63)|(2<<6) # scale2→4
wrong=checker(p.canonical_bytes,bytes(data));assert not wrong["ok"]
sat=[o for e in wrong["entries"] for o in e["obligations"] if o["name"]=="result_full_u64" and o["actual"]=="sat"];assert sat
(OUT/"mutant-proof.json").write_text(json.dumps(wrong,indent=2,sort_keys=True)+"\n")
so=OUT/"selected.so";subprocess.run(["ld","-shared","-z","noexecstack","-o",str(so),str(obj)],check=True)
h=ctypes.CDLL(str(BASE/"bench.so"));U=ctypes.c_uint64;P=ctypes.c_void_p
h.measure_portfolio.argtypes=[ctypes.POINTER(P),U,U,ctypes.POINTER(U)];h.measure_portfolio.restype=U
h.check_entry.argtypes=[P,U,U,ctypes.POINTER(U)];h.check_entry.restype=ctypes.c_int
rng=random.Random(20261226)
def load(stack,path):
 bytes_=path.read_bytes();fd,seals=_sealed_executable(bytes_);stack.callback(os.close,fd)
 assert os.pread(fd,len(bytes_)+1,0)==bytes_
 lib=ctypes.CDLL("/proc/self/fd/"+str(fd),mode=os.RTLD_LOCAL|os.RTLD_NOW);stack.callback(_ctypes.dlclose,lib._handle)
 funcs={n:getattr(lib,n) for n in names};verify_loaded_symbols(fd,funcs)
 for f in funcs.values():f.argtypes=[U,U];f.restype=U
 return funcs
def addr(f):return ctypes.cast(f,P)
with ExitStack() as stack:
 paths={"scaled_v2":so,"uniform_multiply":BASE/"multiply.so","local_mixed":BASE/"mixed.so","gcc":BASE/"gcc.so","rust":BASE/"rust.so","ordinary":BASE/"ordinary.so"}
 fs={k:load(stack,v) for k,v in paths.items()};exact_loaded={}
 for n in names:
  e=meta["exports"][n];raw_=text[e["offset"]:e["offset"]+e["size"]]
  assert ctypes.string_at(addr(fs["scaled_v2"][n]).value,len(raw_))==raw_
  exact_loaded[n]={"bytes":len(raw_),"sha256":sha(raw_),"hex":raw_.hex()}
 # Same independent corpus across every candidate; full callee-state ABI.
 edge=[0,1,2,(1<<63)-1,1<<63,(1<<64)-2,(1<<64)-1];v=[(a,b) for a in edge for b in edge]+[(rng.getrandbits(64),rng.getrandbits(64)) for _ in range(4096)]
 count=0
 for label,funcs in fs.items():
  for n,k in zip(names,ks):
   for x,y in v:
    ret=U();assert h.check_entry(addr(funcs[n]),x,y,ctypes.byref(ret))==1 and ret.value==(x*k+y)&((1<<64)-1)
    count+=1
 # No automatic selection: one predeclared candidate compared on fresh seeds.
 variants=list(paths);rounds={x:[] for x in variants};niter=1<<20
 for i in range(13):
  seed=rng.getrandbits(64);order=variants.copy();rng.shuffle(order);ret=[]
  for k in order:
   arr=(P*len(names))(*[addr(fs[k][n]) for n in names]);r=U();ns=h.measure_portfolio(arr,seed,niter,ctypes.byref(r));assert ns>0
   rounds[k].append(ns);ret.append(r.value)
  assert len(set(ret))==1
 for n,e in exact_loaded.items():assert ctypes.string_at(addr(fs["scaled_v2"][n]).value,e["bytes"]).hex()==e["hex"]
j={"schema":"hepta.audit.experimental.x64-scaled-affine-v2-observation.v1","core_sha256":p.sha256,"object_sha256":sha(obj.read_bytes()),"linked_sha256":sha(so.read_bytes()),
   "old_checker_refused":True,"invalid_plans_refused":negative,"actual_wrong_scaled_byte_sat_controls":len(sat),"proof":result["proof"],
   "actual_abi_calls":count,"exact_loaded":exact_loaded,"paired_cpu_ns":rounds,"rounds":13,"calls_per_round":niter*len(names),
   "median_cpu_ns_per_call":{k:statistics.median(v)/(niter*len(names)) for k,v in rounds.items()},"production_activated":False}
(OUT/"report.json").write_text(json.dumps(j,indent=2,sort_keys=True)+"\n")
print(json.dumps({k:v for k,v in j.items() if k in ("actual_abi_calls","object_sha256","median_cpu_ns_per_call","actual_wrong_scaled_byte_sat_controls")},sort_keys=True))
