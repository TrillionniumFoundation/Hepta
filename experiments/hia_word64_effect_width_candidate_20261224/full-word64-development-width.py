"""Separate development-only original complete Word64 fixture private slot test.

New paired owners are built from exact HIA source by the explicitly pinned
historical development compiler; graph/linker use original exact fixed identities.
No original G3, classic bridge, ordinary or production selection is implied.
"""
from pathlib import Path
from hashlib import sha256
import argparse,ctypes,json,os,resource,struct,sys,signal
SEED="b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96"
PAIR={"frontend":"9fd7ba83508cf960d1debbd0025fc6a9f3497c973d1f31703ee4a35cf7e625c6","object":"6f0fe59ac3814280a9eb72f2207d615a8312dbb244b132d3c3f546630735c630"}
def digest(raw):return sha256(raw).hexdigest()
def req(ok,m):
 if not ok:raise ValueError(m)
def wire(v):return (json.dumps(v,sort_keys=True,indent=2)+"\n").encode()
def write(p,raw):
 with p.open("xb") as f:f.write(raw)
def child_limits():
 resource.setrlimit(resource.RLIMIT_CORE,(0,0));libc=ctypes.CDLL(None,use_errno=True);libc.prctl.argtypes=[ctypes.c_int,*([ctypes.c_ulong]*4)];libc.prctl.restype=ctypes.c_int
 req(libc.prctl(4,0,0,0,0)==0 and libc.prctl(3,0,0,0,0)==0,"disable diagnostic dumps")
 resource.setrlimit(resource.RLIMIT_CPU,(10,10));resource.setrlimit(resource.RLIMIT_AS,(256<<20,256<<20));resource.setrlimit(resource.RLIMIT_STACK,(8<<20,8<<20))
def imports(root):
 sys.path.insert(0,str(root));sys.path.insert(0,str(root/"experiments/hia_compiler_modules_v5"))
def compiler_child(root,build,out):
 child_limits();imports(root)
 from experiments.hia_compiler_modules_v5_workspace.owned_native import OwnedFlatCompiler
 from experiments.hia_compiler_modules_v5_workspace.owner_selection import ROLES
 from experiments.hia_word64_consumers import word64_pipeline as pipeline
 from experiments.hia_word64_behavior import behavior_cases as cases
 from experiments.hia_word64_consumers.word64_partition_binding import partition,bind_partition
 from hepta.hia_json_preflight_native import NativeHiaJsonImage
 import native_transport_v5 as transport
 manifest=json.loads((build/"build.json").read_bytes())
 req(manifest["seed_sha256"]==SEED and manifest["scope"]=="EXACT_DEVELOPMENT_ONLY_COMPLETE_SOURCE_BUILDS","explicit development selected pair")
 source,core,facts=cases.document("word64");raw,fact=partition(source,"behavior_word64",facts["parts"])
 req(facts["parts"]==3 and digest(source)=="8cf9673ddc2a5a0f3495bc430829a25b61a8d9ef58516e575aacf91c3518d655","exact original observed whole Word64 fixture")
 bind_partition(raw,fact,"behavior_word64",3)
 write(out/"input.hepta",source);write(out/"workspace.json",raw);write(out/"partition.json",fact)
 observations,events=[],[]
 class ExplicitDevelopmentOwner(OwnedFlatCompiler):
  def __init__(self,folder,role,image,obs):
   req(role in PAIR and manifest["roles"][role]["source_sha256"]==PAIR[role] and digest(image)==manifest["roles"][role]["image_sha256"],"only exact paired development role")
   self.folder,self.role,self.image,self.observations=folder,role,image,obs
   self.loaded=NativeHiaJsonImage(image,digest(image));self.address=ctypes.cast(self.loaded._entry,ctypes.c_void_p).value
   req(self.address and ctypes.string_at(self.address,len(image))==image,"exact RX selected development owner")
 def owners():
  result={}
  for role in ROLES:
   image=(build/(role+".image.bin")).read_bytes();row=manifest["roles"][role];receipt=json.loads((build/(role+".receipt.json")).read_bytes())
   req(digest(image)==row["image_sha256"]==receipt["produced_sha256"] and len(image)==row["image_bytes"]==receipt["produced_bytes"] and receipt["artifact_sha256"]==SEED and receipt["input_sha256"]==row["source_sha256"] and receipt["forbidden_compiler_modules_loaded"]==[],"actual complete source-produced image receipt")
   if role in PAIR:result[role]=ExplicitDevelopmentOwner(out,role,image,observations)
   else:
    req(row["source_sha256"]==ROLES[role][1] and row["image_sha256"]==ROLES[role][2],"original fixed graph/linker")
    result[role]=OwnedFlatCompiler(out,role,image,observations)
  return result
 # Original exact graph, whole-Core, frontend/object, original linker and output custody.
 result=None;error=None
 try:result=pipeline._compile_with_owner_factory(raw,"f0",out,transport,observations,events,owners)
 except pipeline.CompilationRefused as e:
  error={"phase":e.phase,"code":e.status,"message":str(e)}
 finally:
  write(out/"compile-observation.json",wire({"status":"COMPLETE_DEVELOPMENT_COMPILE_UNEXECUTED" if result else "HOLD","result":result,"error":error,"observations":observations,"events":events}))
 req(result is not None and len(observations)==8,"actual complete original word64 development compilation refused: "+str(error))
 print(json.dumps({"status":"COMPLETE_DEVELOPMENT_COMPILE_UNEXECUTED","actual_compiler_calls":len(observations),"image_sha256":result["linked_image_sha256"]},sort_keys=True))
def target_child(root,compiled,out,group):
 child_limits();imports(root)
 from experiments.hia_word64_behavior import behavior_cases as cases
 from experiments.hia_compiler_modules_v5_workspace.owned_native import disjoint
 from hepta.hia_json_preflight_native import NativeHiaJsonImage
 import native_transport_v5 as transport
 obs=json.loads((compiled/"compile-observation.json").read_bytes())
 req(obs["status"]=="COMPLETE_DEVELOPMENT_COMPILE_UNEXECUTED" and len(obs["observations"])==8,"actual original complete compiler observation")
 objects=tuple((compiled/("module-"+str(i).zfill(3)+".o")).read_bytes() for i in range(3))
 image,descriptor,abi=transport.unpack_linked((compiled/"compiled.linked").read_bytes(),objects,transport.public_entry_symbol("f0"))
 req(image==(compiled/"compiled.elf").read_bytes() and abi==obs["result"]["entry"] and abi["parameters"]==["readbuf","mutbuf","mutbuf"] and abi["returns"]==["u32"] and abi["effects"]==["read","write","trap"],"valid actual original complete linked ABI")
 loaded=NativeHiaJsonImage(image,digest(image));address=ctypes.cast(loaded._entry,ctypes.c_void_p).value
 entry=ctypes.CFUNCTYPE(ctypes.c_uint64,ctypes.c_void_p,ctypes.c_void_p)(address+abi["callable_offset"])
 rows,groupraw=cases.group_document("word64",group);write(out/"group.json",groupraw)
 observations=[]
 for i,case in enumerate(rows):
  def allocate(v):return ctypes.create_string_buffer(b"\xa7"*16+v+b"\x7a"*16)
  s=allocate(case.source);o=allocate(case.output);w=allocate(case.workspace);slots=allocate(bytes(48));result=allocate(b"\xa5"*8)
  struct.pack_into("<6Q",slots,16,ctypes.addressof(s)+16,len(case.source),ctypes.addressof(o)+16,len(case.output),ctypes.addressof(w)+16,len(case.workspace))
  initial=[x.raw for x in (s,o,w,slots,result)]
  disjoint([(ctypes.addressof(x),len(x),str(n)) for n,x in enumerate((s,o,w,slots,result))]+[(address,len(image),"RX")])
  req(ctypes.string_at(address,len(image))==image,"source-pinned RX before")
  row={"sequence":i,"case":case.name,"source_sha256":digest(case.source),"output_initial_sha256":digest(case.output),"workspace_initial_sha256":digest(case.workspace),"RX_sha256":digest(image),"expected_signal":case.expected_signal,"disjoint":True}
  if case.expected_signal is not None:write(out/"preentry.json",wire(row))
  status=entry(ctypes.addressof(slots)+16,ctypes.addressof(result)+16)
  req(case.expected_signal is None and case.expected is not None,"expected trap returned")
  got=struct.unpack_from("<Q",result.raw,16)[0];out_bytes=o.raw[16:16+len(case.output)];work_bytes=w.raw[16:16+len(case.workspace)]
  req(status==0 and got<=0xffffffff and (got,out_bytes,work_bytes)==case.expected,"exact independent byte oracle changed: "+case.name)
  req(s.raw==initial[0] and slots.raw==initial[3] and all(x.raw[:16]==v[:16] and x.raw[-17:]==v[-17:] for x,v in ((o,initial[1]),(w,initial[2]),(result,initial[4]))) and ctypes.string_at(address,len(image))==image,"actual slot/source/RX/guards")
  row.update(core_u32=got,output_sha256=digest(out_bytes),workspace_sha256=digest(work_bytes),C_status=0,source_slots_result_guards_RX=True)
  observations.append(row)
 write(out/"target-results.json",wire({"status":"PRIVATE_ORIGINAL_WORD64_SLOT_GROUP_PASS","kind":"word64","group":group,"rows":observations,"group_sha256":digest(groupraw)}))
 print(json.dumps({"status":"PRIVATE_ORIGINAL_WORD64_SLOT_GROUP_PASS","entries":len(rows)},sort_keys=True))
def parent(root,seed,auth,out):
 root=root.resolve(strict=True);seed=seed.resolve(strict=True);auth=auth.resolve(strict=True);out=out.resolve();out.mkdir(mode=0o700);imports(root)
 from tools.qualify_hia_selfhost import compile_stage
 from tools.hia_selfhost_process_owner import run_owned
 from experiments.hia_compiler_modules_v5_workspace.owner_selection import ROLES
 from experiments.hia_word64_behavior import behavior_cases as cases
 req(digest(seed.read_bytes())==SEED,"explicit historical development seed")
 build=out/"owners";build.mkdir(mode=0o700)
 roles={}
 for role in ROLES:
  source=(auth/(role+".hepta")).read_bytes() if role in PAIR else (root/ROLES[role][0]).read_bytes()
  req(digest(source)==(PAIR[role] if role in PAIR else ROLES[role][1]),"complete selected source")
  image,receipt=compile_stage(build,role,seed,source)
  if role not in PAIR:req(digest(image.read_bytes())==ROLES[role][2] and image.stat().st_size==ROLES[role][3],"unchanged fixed owner reproduction")
  roles[role]={"source_sha256":digest(source),"image_sha256":digest(image.read_bytes()),"image_bytes":image.stat().st_size,"receipt_sha256":digest((build/(role+".receipt.json")).read_bytes())}
 write(build/"build.json",wire({"scope":"EXACT_DEVELOPMENT_ONLY_COMPLETE_SOURCE_BUILDS","seed_sha256":SEED,"roles":roles}))
 env={"PATH":os.defpath,"LANG":"C.UTF-8","PYTHONDONTWRITEBYTECODE":"1","HIA_COMPILER_MODULE_V4_OUTPUT":str(out),"HIA_COMPILER_MODULE_V5_OUTPUT":str(out)}
 def invoke(mode,folder,extra):
  folder.mkdir(mode=0o700);command=[sys.executable,"-I","-B",str(Path(__file__).resolve()),"--compiler-root",str(root),"--output",str(folder),"--"+mode,*extra]
  r=run_owned(command,cwd=folder,env=env,stdout_path=folder/"native.stdout",stderr_path=folder/"native.stderr",receipt_path=folder/"owner.json",qualification_seconds=20,cleanup_seconds=3)
  req(r["cleanup"]["complete"] and not r["timed_out"] and r["exit_observed_before_deadline"],"actual original native owner bound")
  return r
 compiled=out/"compiled";r=invoke("compile-child",compiled,["--owners",str(build)])
 req(r["returncode"]==0 and r["status"]=="OWNED_PROCESS_COMPLETED","actual retained compiler refusal")
 c=json.loads((compiled/"compile-observation.json").read_bytes());print(json.dumps({"status":c["status"],"actual_native_compiler_calls":len(c["observations"]),"image_sha256":c["result"]["linked_image_sha256"]}),flush=True)
 groups=[];returns=traps=0
 for name,rows in cases.groups("word64"):
  folder=out/("target-"+name);r=invoke("target-child",folder,["--compiled",str(compiled),"--group",name])
  if rows[0].expected_signal is None:
   req(r["returncode"]==0 and r["status"]=="OWNED_PROCESS_COMPLETED","actual group refusal "+name)
   v=json.loads((folder/"target-results.json").read_bytes());req(v["status"]=="PRIVATE_ORIGINAL_WORD64_SLOT_GROUP_PASS" and len(v["rows"])==len(rows),"complete actual group result")
   returns+=len(rows);f=digest((folder/"target-results.json").read_bytes())
  else:
   req(len(rows)==1 and r["returncode"]==-rows[0].expected_signal and (folder/"preentry.json").exists(),"actual expected short/full-width bound SIGILL")
   traps+=1;f=digest((folder/"preentry.json").read_bytes())
  groups.append({"name":name,"entries":len(rows),"actual_exit":r["returncode"],"receipt_sha256":digest((folder/"owner.json").read_bytes()),"target_or_preentry_sha256":f,"no_post_return_claim":rows[0].expected_signal is not None})
 req(returns+traps==1027 and traps==68,"complete exact original Word64 test input roster")
 report={"status":"PRIVATE_COMPLETE_ORIGINAL_WORD64_SOURCE_AND_SLOT_TARGET_DEVELOPMENT_PASS","actual_source_builds":4,"actual_compile_native_calls":8,"actual_target_entries":returns+traps,"actual_returns":returns,"actual_expected_signals":traps,"actual_linked_image_sha256":c["result"]["linked_image_sha256"],"actual_compile_receipt_sha256":digest((compiled/"compile-observation.json").read_bytes()),"roles":roles,"groups":groups,"whole_original_classic_word64_behavior_passed":False,"matching_current_G3_admission":False,"ordinary_selection_changed":False,"cold_claim":False}
 write(out/"report.json",wire(report));print(json.dumps({"status":report["status"],"actual_target_entries":returns+traps,"actual_returns":returns,"actual_signals":traps,"report_sha256":digest((out/"report.json").read_bytes())},sort_keys=True))
if __name__=="__main__":
 p=argparse.ArgumentParser();p.add_argument("--compiler-root",type=Path,required=True);p.add_argument("--seed",type=Path);p.add_argument("--authored",type=Path);p.add_argument("--output",type=Path,required=True);p.add_argument("--compile-child",action="store_true");p.add_argument("--owners",type=Path);p.add_argument("--target-child",action="store_true");p.add_argument("--compiled",type=Path);p.add_argument("--group");a=p.parse_args()
 if a.compile_child:compiler_child(a.compiler_root,a.owners,a.output)
 elif a.target_child:target_child(a.compiler_root,a.compiled,a.output,a.group)
 else:parent(a.compiler_root,a.seed,a.authored,a.output)
