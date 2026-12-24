"""Actual original fixed HIA linker, development-only provenance; no selection."""
from pathlib import Path
from hashlib import sha256
import argparse,ctypes,json,os,resource,struct,sys
SEED_SHA="b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96"
OBJ_GET="8926752fbad272d54500e932bbc06059816cbf52a8486c7146a28546167fc485"
OBJ_CORRECT="89a9fa87123ec6fdaed13c9385126726151b013db5a0b519496c14fb204c4e73"
OBJ_WRONG="8841983a6c08328423642ef0b6f0ce6e6e9b0966514e152727975ed170439d0c"
def digest(x):return sha256(x).hexdigest()
def req(ok,msg):
 if not ok:raise ValueError(msg)
def save(p,raw):
 with p.open("xb") as f:f.write(raw)
def jsonsave(p,v):save(p,(json.dumps(v,sort_keys=True,indent=2)+"\n").encode())
def child(root,out):
 resource.setrlimit(resource.RLIMIT_CORE,(0,0));libc=ctypes.CDLL(None,use_errno=True);libc.prctl.argtypes=[ctypes.c_int,*([ctypes.c_ulong]*4)];libc.prctl.restype=ctypes.c_int
 req(libc.prctl(4,0,0,0,0)==0 and libc.prctl(3,0,0,0,0)==0,"disable private dumps")
 resource.setrlimit(resource.RLIMIT_CPU,(10,10));resource.setrlimit(resource.RLIMIT_AS,(256<<20,256<<20));resource.setrlimit(resource.RLIMIT_STACK,(8<<20,8<<20))
 sys.path.insert(0,str(root));sys.path.insert(0,str(root/"experiments/hia_compiler_modules_v5"))
 from experiments.hia_compiler_modules_v5_workspace.owned_native import OwnedFlatCompiler
 from experiments.hia_compiler_modules_v5_workspace.owner_selection import ROLES
 import native_transport_v5 as transport
 selected=(out/"linker.image.bin").read_bytes()
 req(digest(selected)==ROLES["linker"][2] and len(selected)==ROLES["linker"][3],"original fixed linker identity")
 objs=tuple((out/p).read_bytes() for p in ("def.o","correct.o","wrong.o"))
 req(tuple(map(digest,objs))==(OBJ_GET,OBJ_CORRECT,OBJ_WRONG),"exact previously observed Direct candidate object bytes")
 obs=[];owned=OwnedFlatCompiler(out,"linker",selected,obs);symbol=transport.public_entry_symbol("f0")
 rows=[]
 for case,objects,accept in (("exact_effect",(objs[0],objs[1]),True),("forged_effect",(objs[0],objs[2]),False)):
  frame=struct.pack("<4Q",transport.LINK_MAGIC,len(objects),len(symbol),3)+symbol+b"".join(struct.pack("<Q",len(obj))+obj for obj in objects)
  status,raw,scratch=owned.invoke(frame,b"\xa5"*(8<<20),bytes(16<<20),output_limit=8<<20,workspace_limit=16<<20)
  if accept:
   req(4096+transport.ABI_BYTES<=status<=8<<20 and raw[status:]==b"\xa5"*((8<<20)-status),"original linker successful exact payload/tail")
   elf,descriptor,abi=transport.unpack_linked(raw[:status],objects,symbol)
   save(out/"exact-effect.linked",raw[:status]);save(out/"exact-effect.elf",elf)
   row={"case":case,"core_u32":status,"link_payload_sha256":digest(raw[:status]),"elf_sha256":digest(elf),"descriptor_sha256":digest(descriptor),"public_abi":abi}
  else:
   req(status==0xffffffff and raw==b"\xa5"*(8<<20),"original exact typed symbol refusal")
   row={"case":case,"core_u32":status,"output_unchanged":True}
  row.update({"guards_unchanged":obs[-1]["guards_unchanged"],"source_unchanged":obs[-1]["source_unchanged"],"RX_bytes_unchanged":obs[-1]["RX_bytes_unchanged"],"scratch_sha256":obs[-1]["workspace_sha256"],"physical_observation_sha256":digest((out/("call-"+str(len(obs)-1).zfill(3)+".observation.json")).read_bytes())})
  rows.append(row)
 print(json.dumps({"status":"ORIGINAL_FIXED_NATIVE_LINKER_EFFECT_BINDING_PASS","rows":rows,"linker_sha256":digest(selected),"actual_native_link_calls":2,"ordinary_selection_changed":False,"G3_owner_admission":False,"target_executed":False},sort_keys=True))
def parent(root,seed,previous,out):
 root=root.resolve(strict=True);seed=seed.resolve(strict=True);previous=previous.resolve(strict=True);out=out.resolve();out.mkdir(mode=0o700)
 req(digest(seed.read_bytes())==SEED_SHA,"explicit known development image only")
 sys.path.insert(0,str(root))
 from tools.qualify_hia_selfhost import compile_stage
 from tools.hia_selfhost_process_owner import run_owned
 from experiments.hia_compiler_modules_v5_workspace.owner_selection import ROLES
 role=ROLES["linker"];source=(root/role[0]).read_bytes();req(digest(source)==role[1],"unchanged fixed source")
 image,receipt=compile_stage(out,"linker",seed,source)
 req(digest(image.read_bytes())==role[2] and image.stat().st_size==role[3],"actual fixed linker reproduction, no development alternate fallback")
 req(receipt["forbidden_compiler_modules_loaded"]==[],"no compiler implementation in selfhost output generation")
 for src,dst,pin in (("new_obj_retained.product.bin","def.o",OBJ_GET),("new_obj_import10.product.bin","correct.o",OBJ_CORRECT),("new_obj_import14.product.bin","wrong.o",OBJ_WRONG)):
  raw=(previous/src).read_bytes();req(digest(raw)==pin,"actual Direct object source custody");save(out/dst,raw)
 home=out/"home";home.mkdir(mode=0o700);temp=out/"tmp";temp.mkdir(mode=0o700);env={"PATH":os.defpath,"LANG":"C.UTF-8","HOME":str(home),"TMPDIR":str(temp),"HIA_COMPILER_MODULE_V4_OUTPUT":str(temp),"HIA_COMPILER_MODULE_V5_OUTPUT":str(temp),"PYTHONDONTWRITEBYTECODE":"1"}
 owner=run_owned([sys.executable,"-I","-B",str(Path(__file__).resolve()),"--child","--compiler-root",str(root),"--output",str(out)],cwd=out,env=env,stdout_path=out/"native.stdout",stderr_path=out/"native.stderr",receipt_path=out/"native-owner.json",qualification_seconds=20,cleanup_seconds=3)
 req(owner["status"]=="OWNED_PROCESS_COMPLETED" and owner["returncode"]==0 and owner["cleanup"]["complete"] and not owner["timed_out"],"actual original linker observation not complete")
 report=json.loads((out/"native.stdout").read_bytes());req(report["status"]=="ORIGINAL_FIXED_NATIVE_LINKER_EFFECT_BINDING_PASS","actual complete original linker result")
 report.update(development_seed_sha256=SEED_SHA,fixed_linker_source_sha256=role[1],linker_build_receipt_sha256=digest((out/"linker.receipt.json").read_bytes()),native_owner_sha256=digest((out/"native-owner.json").read_bytes()),cold_claim=False,previous_actual_Direct_receipt_sha256=digest((previous/"report.json").read_bytes()))
 jsonsave(out/"report.json",report);print(json.dumps({"status":report["status"],"report_sha256":digest((out/"report.json").read_bytes()),"actual_native_link_calls":2,"fixed_linker_sha256":report["linker_sha256"]},sort_keys=True))
if __name__=="__main__":
 p=argparse.ArgumentParser();p.add_argument("--compiler-root",type=Path,required=True);p.add_argument("--seed",type=Path);p.add_argument("--previous",type=Path);p.add_argument("--output",type=Path,required=True);p.add_argument("--child",action="store_true");a=p.parse_args()
 if a.child:child(a.compiler_root,a.output)
 else:parent(a.compiler_root,a.seed,a.previous,a.output)
