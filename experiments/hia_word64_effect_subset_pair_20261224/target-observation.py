"""Fixed private slot target finite behavior from actual candidate's linked bytes."""
from pathlib import Path
from hashlib import sha256
import argparse,ctypes,json,os,random,resource,struct,sys
ELF="f14e92d8c6c7e1e68c24bdd1cf67e9e64120e146c3df8f6e63b2c7f676f59e3f"
LINK_RECEIPT="c62e06980bc9c790f40f4d677fe9f33ac8f0f8163f0c9dbc4234012f28e1e28d"
LINK_PAYLOAD="344aa515a35f78d34dbb42292a8d14bf7579d9c4c794b12120addc9827578093"
def digest(r):return sha256(r).hexdigest()
def req(x,m):
 if not x:raise ValueError(m)
def write(p,v):
 with p.open("xb") as f:f.write((json.dumps(v,sort_keys=True,separators=(",",":"))+"\n").encode())
def child(root,link,out,short):
 resource.setrlimit(resource.RLIMIT_CORE,(0,0));libc=ctypes.CDLL(None,use_errno=True);libc.prctl.argtypes=[ctypes.c_int,*([ctypes.c_ulong]*4)];libc.prctl.restype=ctypes.c_int
 req(libc.prctl(4,0,0,0,0)==0 and libc.prctl(3,0,0,0,0)==0,"disable private dumps")
 resource.setrlimit(resource.RLIMIT_CPU,(10,10));resource.setrlimit(resource.RLIMIT_AS,(256<<20,256<<20));resource.setrlimit(resource.RLIMIT_STACK,(8<<20,8<<20))
 sys.path.insert(0,str(root))
 from hepta.hia_json_preflight_native import NativeHiaJsonImage
 from experiments.hia_compiler_modules_v5_workspace.owned_native import disjoint
 raw=(link/"exact-effect.elf").read_bytes();rr=(link/"report.json").read_bytes()
 req(digest(raw)==ELF and digest(rr)==LINK_RECEIPT and digest((link/"exact-effect.linked").read_bytes())==LINK_PAYLOAD,"exact actual linked candidate receipt")
 info=json.loads(rr)["rows"][0]["public_abi"]
 req(info["image_sha256"]==ELF and info["callable_offset"]==1889 and info["parameters"]==["readbuf","mutbuf","mutbuf"] and info["returns"]==["u32"] and info["effects"]==["read","write","trap"],"exact original linked slot ABI")
 loaded=NativeHiaJsonImage(raw,ELF);addr=ctypes.cast(loaded._entry,ctypes.c_void_p).value
 entry=ctypes.CFUNCTYPE(ctypes.c_uint64,ctypes.c_void_p,ctypes.c_void_p)(addr+info["callable_offset"])
 def allocate(v):return ctypes.create_string_buffer(b"\xa7"*16+v+b"\x7a"*16)
 def invoke(body,fill):
  s=allocate(body);o=allocate(bytes([fill])*64);w=allocate(bytes([fill^255])*64);slots=allocate(bytes(48));result=allocate(b"\xa5"*8)
  struct.pack_into("<6Q",slots,16,ctypes.addressof(s)+16,len(body),ctypes.addressof(o)+16,64,ctypes.addressof(w)+16,64)
  before=[x.raw for x in (s,o,w,slots,result)]
  disjoint([(ctypes.addressof(x),len(x),str(i)) for i,x in enumerate((s,o,w,slots,result))]+[(addr,len(raw),"RX")])
  req(ctypes.string_at(addr,len(raw))==raw,"exact RX before call")
  if short>=0:write(out/"preentry.json",{"source_sha256":digest(body),"source_bytes":len(body),"output_sha256":digest(before[1]),"scratch_sha256":digest(before[2]),"RX_sha256":ELF,"slots_sha256":digest(before[3]),"allocations_disjoint":True,"preentry":True})
  status=entry(ctypes.addressof(slots)+16,ctypes.addressof(result)+16)
  if short>=0:raise ValueError("short body unexpectedly returned "+str(status))
  expected=int.from_bytes(body[:4],"little")
  value=struct.unpack_from("<Q",result.raw,16)[0]
  req(status==0 and value==expected and value<=0xffffffff,"independent little-endian low32 exact result")
  req([x.raw for x in (s,o,w,slots)]==before[:4] and result.raw[:16]==before[4][:16] and result.raw[24:]==before[4][24:] and ctypes.string_at(addr,len(raw))==raw,"actual source/output/work/slots/result/RX guards unchanged")
  return value
 if short>=0:invoke(bytes(range(short)),0x5a)
 else:
  rand=random.Random(0x1420);h=sha256();cases=[bytes(8),b"\xff"*8,bytes(range(8)),b"\x00\x00\x00\x80\xff\xff\xff\xff"]
  for i in range(4096):cases.append(rand.randbytes(8+i%9))
  for i,b in enumerate(cases):
   v=invoke(b,i&255);h.update(len(b).to_bytes(2,"little")+b+v.to_bytes(8,"little"))
  print(json.dumps({"status":"PRIVATE_TARGET_NORMAL_PASS","actual_normal_calls":len(cases),"result_transcript_sha256":h.hexdigest(),"source_output_work_slots_result_guards_and_RX_unchanged":True,"sole_actual_linked_elf_sha256":ELF},sort_keys=True))
def parent(root,link,out):
 root=root.resolve(strict=True);link=link.resolve(strict=True);out=out.resolve();out.mkdir(mode=0o700)
 sys.path.insert(0,str(root))
 from tools.hia_selfhost_process_owner import run_owned
 env={"PATH":os.defpath,"LANG":"C.UTF-8","PYTHONDONTWRITEBYTECODE":"1"}
 def run(kind,short):
  directory=out/kind;directory.mkdir(mode=0o700)
  r=run_owned([sys.executable,"-I","-B",str(Path(__file__).resolve()),"--child","--compiler-root",str(root),"--link",str(link),"--output",str(directory),"--short",str(short)],cwd=directory,env=env,stdout_path=directory/"native.stdout",stderr_path=directory/"native.stderr",receipt_path=directory/"owner.json",qualification_seconds=20,cleanup_seconds=3)
  req(r["cleanup"]["complete"] and r["exit_observed_before_deadline"] and not r["timed_out"],"original native process cleanup/deadline")
  return r,directory
 normal,p=run("normal",-1);req(normal["returncode"]==0 and normal["status"]=="OWNED_PROCESS_COMPLETED","actual normal completion")
 info=json.loads((p/"native.stdout").read_text());req(info["status"]=="PRIVATE_TARGET_NORMAL_PASS" and info["actual_normal_calls"]==4100,"complete finite native normal result")
 traps=[]
 for n in range(8):
  r,p=run("short-"+str(n),n);req(r["returncode"]==-4 and (p/"preentry.json").is_file(),"actual owned raw SIGILL expected")
  t=json.loads((p/"preentry.json").read_text());req(t["source_bytes"]==n and t["preentry"],"exact pre-entry extent")
  traps.append({"source_bytes":n,"actual_signal":"SIGILL","returncode":r["returncode"],"owner_sha256":digest((p/"owner.json").read_bytes()),"preentry_sha256":digest((p/"preentry.json").read_bytes()),"no_post_return_claim":True,"cleanup_complete":True})
 report={"status":"PRIVATE_LINKED_SLOT_TARGET_FINITE_PASS","normal":info,"traps":traps,"target_executions":4108,"actual_link_payload_sha256":LINK_PAYLOAD,"actual_link_receipt_sha256":LINK_RECEIPT,"ordinary_selection_changed":False,"G3_compile_or_slot_bridge_qualification":False,"whole_original_word64_behavior_fixture_passed":False,"all_input_proof":False}
 write(out/"report.json",report);print(json.dumps({"status":report["status"],"actual_target_calls":report["target_executions"],"report_sha256":digest((out/"report.json").read_bytes())},sort_keys=True))
if __name__=="__main__":
 p=argparse.ArgumentParser();p.add_argument("--compiler-root",type=Path,required=True);p.add_argument("--link",type=Path,required=True);p.add_argument("--output",type=Path,required=True);p.add_argument("--short",type=int,default=-1);p.add_argument("--child",action="store_true");a=p.parse_args()
 if a.child:child(a.compiler_root,a.link,a.output,a.short)
 else:parent(a.compiler_root,a.link,a.output)
