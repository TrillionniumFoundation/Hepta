"""Actual Direct-only HCL1 layout regression, linked private target values."""
from pathlib import Path
from contextlib import contextmanager
import ast,ctypes,_ctypes,hashlib,json,os,struct,subprocess,sys
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(ROOT))
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program_native import emit_program_machine,compile_program_machine
from hepta.hia_agent_runner import _sealed_native_functions
from hepta.hia_native_byte_abi import PROFILE
from hepta.hia_core_loan_module_object_native import module_packet,typed_symbol,LIMIT
from hepta.hia_core_loan_module_linker_native import link_packet,linked_descriptor
from hepta.hia_program_selfhost import _sealed_executable
from hepta.native_mapping_identity import verify_loaded_symbols
from hepta.hia_json_preflight_native import NativeHiaJsonImage
from tests.test_hia_core_loan_module_object_native import literal_slot_fixture,literal_import_fixture,object_rows,assembly
from tools import generate_hia_core_loan_module_object as generator
from tools import generate_hia_selfhost as base
def sha(b):return hashlib.sha256(b).hexdigest()
def canon(x):return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()
sig={"f0":{"params":["readbuf","mutbuf","mutbuf"],"returns":["u32"],"abi":PROFILE,"max_buffer_bytes":LIMIT}}
def producer(f,wire):
 guard=b"\xac"*32;values=[wire,b"\xa5"*LIMIT,bytes(LIMIT)]
 b=[ctypes.create_string_buffer(guard+x+guard,len(x)+64) for x in values]
 args=[v for a,x in zip(b,values) for v in (ctypes.addressof(a)+32,len(x))]
 raw=int(f(*args));assert raw>>32==0
 for a in b:assert a.raw[:32]==guard and a.raw[-32:]==guard
 assert b[0].raw[32:-32]==wire
 out=b[1].raw[32:-32];w=b[2].raw[32:-32];n=raw&0xffffffff
 row={"status":n,"reason":struct.unpack_from("<Q",w,40)[0],"packet_sha256":sha(wire),"scratch_sha256":sha(w),
      "old_import_word":struct.unpack_from("<Q",w,1022144)[0],"old_export_word":struct.unpack_from("<Q",w,1023168)[0],
      "new_import_word":struct.unpack_from("<Q",w,generator.IMPORTS)[0],"new_export_word":struct.unpack_from("<Q",w,generator.EXPORTS)[0]}
 if n in (0xffffffff,0xfffffffe):
  assert out==values[1];row["output_unchanged"]=True;return row,None
 assert 64<=n<=LIMIT and out[n:]==values[1][n:]
 obj=out[:n];row.update(object_sha256=sha(obj),output_tail_unchanged=True)
 return row,obj
def packet_for(code):
 if code=="max-export":return module_packet("literal_fixture",literal_slot_fixture(130,(1<<64)-1),exports=[("run","run")])
 if code=="import":return module_packet("caller",literal_import_fixture(),[("remote","other","echo",[1],1,0)],[("run","run")])
 raise ValueError("selected exact fixture")
def abort_mode(path,mode):
 raw=path.read_bytes();assert sha(raw)=="0aa6379949b575b406b356e7dfcb393c1ad9aa036b63f84280bf1afa39baf00d"
 wire=packet_for(mode)
 with _sealed_native_functions(raw,sig) as fs:
  print(json.dumps({"mode":mode,"packet_sha256":sha(wire),"old_linked_sha256":sha(raw),"about_to_enter":True}),flush=True)
  row,_=producer(fs["f0"],wire)
  print(json.dumps({"returned":row}),flush=True)
def call_link(f,wire):
 cap=8<<20;work=16<<20;guard=b"\xa9"*32;values=[wire,b"\xa5"*cap,bytes(work)]
 b=[ctypes.create_string_buffer(guard+x+guard,len(x)+64) for x in values]
 slots=(ctypes.c_uint64*6)(*[v for a,x in zip(b,values) for v in (ctypes.addressof(a)+32,len(x))])
 ret=(ctypes.c_uint64*2)(0xdeadbeef,0x1234);f(slots,ret);assert ret[1]==0x1234
 for a in b:assert a.raw[:32]==guard and a.raw[-32:]==guard
 assert b[0].raw[32:-32]==wire
 n=ret[0];out=b[1].raw[32:-32];assert 512<=n<=cap and out[n:]==values[1][n:]
 return out[:n]
@contextmanager
def linker(raw):
 fd,seals=_sealed_executable(raw)
 try:
  assert os.pread(fd,len(raw)+1,0)==raw
  dll=ctypes.CDLL("/proc/self/fd/"+str(fd),mode=os.RTLD_LOCAL|os.RTLD_NOW)
  try:
   f=getattr(dll,"__hia_native_fn_0");f.argtypes=[ctypes.c_void_p,ctypes.c_void_p];f.restype=None
   verify_loaded_symbols(fd,{"__hia_native_fn_0":f});yield f
  finally:_ctypes.dlclose(dll._handle)
 finally:os.close(fd)
def target(payload,expected):
 desc=linked_descriptor(payload,mode="callable");img=payload[:desc["image_bytes"]]
 assert desc["parameters"]==() and desc["result"]==1 and desc["effects"]==0
 owner=NativeHiaJsonImage(img,sha(img));assert ctypes.string_at(owner._image_address,len(img))==img
 f=ctypes.CFUNCTYPE(ctypes.c_uint64,ctypes.c_void_p,ctypes.c_void_p)(owner._image_address+desc["entry_offset"])
 slots=(ctypes.c_uint64*2)(0x111,0x222);ret=(ctypes.c_uint64*2)(0xdeadbeef,0x1234)
 assert f(slots,ret)==0 and ret[0]==expected and ret[1]==0x1234 and tuple(slots)==(0x111,0x222)
 assert ctypes.string_at(owner._image_address,len(img))==img
 owner._mapping.close();return {"image_sha256":sha(img),"entry_offset":desc["entry_offset"],"actual_result":expected}
def main():
 prior=Path(sys.argv[1]).resolve(strict=True);prior_link=Path(sys.argv[2]).resolve(strict=True);OUT=Path(sys.argv[3]).resolve();OUT.mkdir(exist_ok=False)
 report=json.loads((prior/"report.json").read_bytes());old= (prior/"old-hcl1-producer.so").read_bytes()
 assert sha(old)==report["old"]["linked"]=="0aa6379949b575b406b356e7dfcb393c1ad9aa036b63f84280bf1afa39baf00d"
 lk=(prior_link/"old-linker.so").read_bytes();lrep=json.loads((prior_link/"report.json").read_bytes())
 assert sha(lk)==lrep["old"]["linked_sha256"]=="325c34e6f674624c9b1ddafae76d3927462c0a8e79df8b2d77697406436f9b93"
 assert sha((ROOT/"examples/hia_bootstrap/core_loan_module_linker.hepta").read_bytes())==lrep["old"]["source"]
 # Independent static layout and retained original author address proof.
 nodes=ast.parse(generator.source_program()).body
 assert generator.MBASE==1010448 and generator.WRAPPERS+128*16==1017872<=base.LITERAL_VALUES
 refs={n.name:sorted(set(c.value for c in ast.walk(n) if isinstance(c,ast.Constant) and type(c.value) is int and 1010448<=c.value<1022128)) for n in nodes}
 refs={k:v for k,v in refs.items() if v}
 expected={"compile","core_export_wrapper","fix_all","module_exports","module_finish","module_frame","relocation"}
 assert set(refs)==expected
 source=(ROOT/"examples/hia_bootstrap/core_loan_module_object.hepta").read_bytes()
 p=assemble_program(source);img=emit_program_machine(p,foreign_buffer_exports=(("f0",LIMIT),))
 (OUT/"fixed.o").write_bytes(img.object_bytes);lib=OUT/"fixed.so";compile_program_machine(img,program=p,output=lib,kind="shared",linker="ld");new=lib.read_bytes()
 obs=[];new_objects={}
 with _sealed_native_functions(old,sig) as fs:
  for slot,accepted in ((0,True),(130,False)):
   w=module_packet("literal_fixture",literal_slot_fixture(slot,42),exports=[("run","run")]);r,o=producer(fs["f0"],w)
   assert (o is not None)==accepted
   if not accepted:assert r["reason"]==68 and r["old_export_word"]==42
   obs.append({"label":"old-slot"+str(slot),**r})
   if accepted:old_small=o
 for mode in ("max-export","import"):
  import resource
  def no_core():resource.setrlimit(resource.RLIMIT_CORE,(0,0))
  x=subprocess.run([sys.executable,"-B",str(Path(__file__).resolve()),"--old-abort",str(prior/"old-hcl1-producer.so"),mode],capture_output=True,timeout=30,preexec_fn=no_core)
  before=json.loads(x.stdout);assert x.returncode==-6 and before["packet_sha256"]==sha(packet_for(mode))
  obs.append({"label":"old-"+mode,"actual_returncode":x.returncode,"stdout_sha256":sha(x.stdout),"stderr_sha256":sha(x.stderr),"packet_sha256":before["packet_sha256"],"return_observed":False})
  (OUT/("old-"+mode+".json")).write_bytes(x.stdout)
 with _sealed_native_functions(new,sig) as fs:
  for slot,value in ((0,42),(130,42),(130,(1<<64)-1),(134,42)):
   w=module_packet("literal_fixture",literal_slot_fixture(slot,value),exports=[("run","run")])
   r,o=producer(fs["f0"],w);assert o is not None and r["reason"]==0
   if slot==130:assert r["old_export_word"]==value and r["new_export_word"]==79
   if slot==0:assert o==old_small
   _,syms,rs=object_rows(o);assert not rs and typed_symbol("literal_fixture","run",[],1,0) in [s["name"] for s in syms if s["section"]==1]
   label="fixed-slot"+str(slot)+"-"+str(value);new_objects[label]=(o,value,"literal_fixture")
   obs.append({"label":label,**r})
  w=packet_for("import");r,o=producer(fs["f0"],w);assert o is not None and r["old_import_word"]==42 and r["new_import_word"]==70
  _,syms,rs=object_rows(o);assert len(rs)==1 and syms[rs[0][1]>>32]["name"]==typed_symbol("other","echo",[1],1,0)
  new_objects["fixed-import"]=(o,42,"caller");obs.append({"label":"fixed-import",**r})
  echo=assembly("other","fn echo(x:u64) -> (u64) effects() entry(b0)\\nblock b0(x:u64)\\n  ret(x)\\nend\\n".replace("\\n","\n"))
  w=module_packet("other",echo,exports=[("echo","echo")]);r,provider=producer(fs["f0"],w);assert provider is not None
  obs.append({"label":"fixed-provider",**r})
 linked_obs=[]
 with linker(lk) as f:
  for label,(obj,value,module) in new_objects.items():
   wire=link_packet([provider,obj] if label=="fixed-import" else [obj],typed_symbol(module,"run",[],1,0),mode="callable")
   payload=call_link(f,wire);row=target(payload,value);linked_obs.append({"label":label,"payload_sha256":sha(payload),**row})
 report={"schema":"hepta.audit.hcl1-private-layout-repair-direct-observation.v1","source_sha256":sha(source),"core_sha256":p.sha256,"object_sha256":sha(img.object_bytes),"linked_producer_sha256":sha(new),"old_producer_sha256":sha(old),"original_linker_sha256":sha(lk),
         "native_producer_observations":obs,"actual_native_linker_calls":len(linked_obs),"actual_target_calls":len(linked_obs),"targets":linked_obs,"author_address_references":refs,"cold_qualified":False,"production_activated":False}
 (OUT/"report.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n")
 print(json.dumps(report,sort_keys=True))
if __name__=="__main__":
 if len(sys.argv)>1 and sys.argv[1]=="--old-abort":abort_mode(Path(sys.argv[2]),sys.argv[3])
 else:main()
