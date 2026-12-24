"""Actual loaded byte/ABI differential and independent branch-pattern workload."""
from pathlib import Path
from contextlib import ExitStack
import ctypes,_ctypes,json,random,statistics,struct,os,subprocess,sys
ROOT=Path(sys.argv[1]).resolve(strict=True);D=Path(sys.argv[2]).resolve(strict=True)
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(ROOT))
from hepta.hia_program_selfhost import _sealed_executable
from hepta.native_mapping_identity import verify_loaded_symbols
from hepta.hia_x64_scalar_leaf_module_validation import bind_x64_leaf_module_object
from tests.test_hia_x64_scalar_leaf_module_plan import ABI_ASSEMBLY
from branch_validation import sha
prep=json.loads((D/"preparation.json").read_bytes());variants=("branch","cmov","ordinary","gcc","rust")
def sym_bytes(raw):
 shoff=struct.unpack_from("<Q",raw,40)[0];ss,num=struct.unpack_from("<HH",raw,58)
 secs=[struct.unpack_from("<II4QII2Q",raw,shoff+i*ss) for i in range(num)]
 for s in secs:
  if s[1]!=11:continue
  st=secs[s[6]];names=raw[st[4]:st[4]+st[5]]
  for a in range(s[4],s[4]+s[5],24):
   n,_,_,ix,v,sz=struct.unpack_from("<IBBHQQ",raw,a)
   if names[n:names.index(b"\0",n)]==b"branch_mix":
    assert ix and sz>0;section=secs[ix];off=section[4]+v-section[3];assert off>=section[4] and off+sz<=section[4]+section[5]
    return raw[off:off+sz]
 raise ValueError("missing symbol")
(D/"abi.S").write_text(ABI_ASSEMBLY);subprocess.run(["gcc","-shared","-fPIC","-O3",str(HERE/"observe.c"),str(D/"abi.S"),"-Wl,-z,noexecstack","-o",str(D/"observer.so")],check=True)
h=ctypes.CDLL(str(D/"observer.so"));P=ctypes.c_void_p;U=ctypes.c_uint64
h.check_entry.argtypes=[P,U,U,ctypes.POINTER(U)];h.check_entry.restype=ctypes.c_int
h.measure.argtypes=[P,ctypes.POINTER(U),ctypes.POINTER(U),ctypes.c_size_t,ctypes.c_size_t,ctypes.POINTER(U)];h.measure.restype=U
rng=random.Random(12342026);mask=(1<<64)-1
def expected(x,y):return ((x+y) if x<y else (x-y))&mask
with ExitStack() as stack:
 fs={};loaded={}
 for label in variants:
  so=(D/(label+".so")).read_bytes();want=sym_bytes(so)
  if label in ("branch","cmov"):
   o=(D/(label+".o")).read_bytes();assert sha(o)==prep["alternatives"][label]["object_sha"]
   text,binding=bind_x64_leaf_module_object(o,("branch_mix",));e=binding["exports"]["branch_mix"]
   assert text[e["offset"]:e["offset"]+e["size"]]==want and sha(so)==prep["alternatives"][label]["linked_sha"]
  fd,seals=_sealed_executable(so);stack.callback(os.close,fd);assert os.pread(fd,len(so)+1,0)==so
  lib=ctypes.CDLL("/proc/self/fd/"+str(fd),mode=os.RTLD_LOCAL|os.RTLD_NOW);stack.callback(_ctypes.dlclose,lib._handle)
  f=lib.branch_mix;verify_loaded_symbols(fd,{"branch_mix":f});addr=ctypes.cast(f,P);assert ctypes.string_at(addr.value,len(want))==want
  fs[label]=addr;loaded[label]={"bytes":len(want),"sha256":sha(want),"hex":want.hex(),"linked_sha256":sha(so)}
 edge=[0,1,2,(1<<63)-1,1<<63,mask-1,mask]
 vec=[(x,y) for x in edge for y in edge]+[(rng.getrandbits(64),rng.getrandbits(64)) for _ in range(8192)]
 count=0
 for label,f in fs.items():
  for x,y in vec:
   r=U();assert h.check_entry(f,x,y,ctypes.byref(r))==1 and r.value==expected(x,y),(label,x,y,r.value)
   count+=1
 cases={};n=4096;loops=256
 for kind in ("predictable_less","predictable_more","alternating","random"):
  rounds={v:[] for v in variants};counts=[]
  for i in range(11):
   vv=[]
   for j in range(n):
    x=rng.getrandbits(63)
    if kind=="predictable_less" or (kind=="alternating" and j%2==0):y=x+1
    elif kind=="predictable_more" or kind=="alternating":x+=1;y=x-1
    else:x=rng.getrandbits(64);y=rng.getrandbits(64)
    vv.append((x,y))
   counts.append(sum(x<y for x,y in vv))
   xbuf=(U*n)(*[x for x,y in vv]);ybuf=(U*n)(*[y for x,y in vv]);check=(sum(expected(x,y) for x,y in vv)*loops)&mask
   order=list(variants);rng.shuffle(order)
   for v in order:
    result=U();ns=h.measure(fs[v],xbuf,ybuf,n,loops,ctypes.byref(result));assert ns>0 and result.value==check
    rounds[v].append(ns)
  cases[kind]={"actual_less_inputs_per_corpus":counts,"rounds":11,"calls_per_round":n*loops,"cpu_ns":rounds,"median_ns_per_call":{v:statistics.median(x)/(n*loops) for v,x in rounds.items()}}
  print(json.dumps({"workload":kind,"median":cases[kind]["median_ns_per_call"]},sort_keys=True),flush=True)
 for label,f in fs.items():assert ctypes.string_at(f.value,loaded[label]["bytes"]).hex()==loaded[label]["hex"]
r={"schema":"hepta.audit.experimental.x64-acyclic-branch-plan-observation.v1","preparation":prep,"actual_abi_calls":count,
   "actual_less_cases_per_variant":sum(x<y for x,y in vec),"actual_greater_equal_cases_per_variant":sum(x>=y for x,y in vec),
   "loaded":loaded,"workloads":cases,"production_activated":False,
   "scope":"finite real x64 selected branch/Cmov proof and disjoint workload measurement, no native authorization, automatic choice or universal optimality"}
(D/"report.json").write_text(json.dumps(r,indent=2,sort_keys=True)+"\n")
print(json.dumps({"actual_abi_calls":count,"medians":{k:v["median_ns_per_call"] for k,v in cases.items()}},sort_keys=True))
