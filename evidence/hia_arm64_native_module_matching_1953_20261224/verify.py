"""Exact current-source B3 cold admission and fresh flat native module helper chain."""
if not __debug__:raise SystemExit("qualification requires active assertions")
import gzip,hashlib,json,struct,subprocess,sys
from pathlib import Path
R,D,COLD,B3=map(lambda x:Path(x).resolve(),sys.argv[1:5]);HEAD=sys.argv[5];TREE=sys.argv[6];sys.path.insert(0,str(R))
from tools.build_hia_json_preflight import admit_cold_build,current_sources
from tools.qualify_hia_selfhost import compile_stage,invoke
from hepta.hia_program import verify_program
from hepta.hia_arm64_scalar_module import _admit,emit_arm64_scalar_module_object
from hepta.hia_arm64_scalar_module_native import _lowering_packet
from hepta.hia_arm64_scalar_module_validation import bind_arm64_scalar_module_object
sha=lambda b:hashlib.sha256(b).hexdigest()
def source():
 # Frozen outer cold export intentionally has no ancestor Git identity. Its
 # exact full declared current support manifest is independently rehashed.
 assert not (R/".git").exists()
 return current_sources()
cb=B3.read_bytes();cold=COLD.read_bytes();assert sha(cold)=="2dc1f9c63613afbaec21dbb18c008bc94c93a324e754cbf1a4086b9d4533631b" and sha(cb)=="b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96";sources=admit_cold_build(cb,cold);assert source()==sources and len(sources)==5365
paths={"lowering":"experiments/hia_arm64_native_hosted_scalar_module_lowering_20261224/module_lower.hepta","container":"experiments/hia_arm64_native_hosted_scalar_module_flat_route_20261224/container_compact.hepta"}
pins={"lowering":"e2f2c8fd7b39d713c23bd83b2a101e0ce925aad0574873c7e9ae38fa5100b1f7","container":"c95dc910568844e3759c37f9c7cc078f2fb9417ced56dd5e8c09cb6e6699d7b7"}
assert not D.exists();D.mkdir(mode=0o700);images={};builds={}
for role,path in paths.items():
 src=(R/path).read_bytes();assert sha(src)==sources[path]==pins[role]
 out,receipt=compile_stage(D,"compile-"+role,B3,src);repeat,rr=compile_stage(D,"repeat-"+role,B3,src)
 assert out.read_bytes()==repeat.read_bytes()==(Path(sys.argv[9])/("compile-"+role+".image.bin")).read_bytes() and receipt["produced_sha256"]==rr["produced_sha256"]=={"lowering":"58f192f6d974de02bc6641c82c0df7c6eb15c755a8389ceb66a90956ba83c7a2","container":"81581d6f470d112463bba57510ad81f4b40bb4ab2958e6a65ca39ecbd47c34b1"}[role]
 # Exact untouched original compile_stage receipt already enforces all status,
 # no forbidden host compiler module, source/artifact and output identities.
 images[role]=out;builds[role]={k:v for k,v in receipt.items() if k!="produced_image"}
 builds[role]["source_path"]=path;builds[role]["source_sha256"]=sha(src);builds[role]["repeat_receipt"]={k:v for k,v in rr.items() if k!="produced_image"}
 assert sha(out.read_bytes())==receipt["produced_sha256"]
assert B3.read_bytes()==cb and COLD.read_bytes()==cold and source()==sources
lp=Path(sys.argv[7]).resolve()
cp=Path(sys.argv[8]).resolve()
lr=gzip.decompress(lp.read_bytes());cr=gzip.decompress(cp.read_bytes());assert sha(lr)=="a40440f54ac48176fd246b00821a425a211948b040f769b12846c067144ded08" and sha(cr)=="99cea3478ffe8b612ccca7b71572abdf4938a397e3574923b8800ecc64f3d63e"
lo=json.loads(lr);co=json.loads(cr);old={(x["name"],x["target"]):x for x in co["objects"]}
rows=[];refusals=[];count=0
def call(role,label,packet,cap,workspace=8,expected=0):
 global count
 count+=1
 result,output=invoke(D,"native-"+str(count)+"-"+label,images[role],packet,capacity=cap,workspace_size=workspace,workspace_fill=0x5a)
 assert result["status"]=="returned" and result["abi_status"]==0 and result["core_u32"]==expected and result["source_unchanged"] is True and result["forbidden_compiler_modules_loaded"]==[] and result["input_sha256"]==sha(packet) and result["artifact_sha256"]==builds[role]["produced_sha256"] and result["output_sha256"]==sha(output) and len(output)==cap
 assert result["limits"]=={"cpu_seconds":10,"address_bytes":256<<20,"core_dumpable":False,"stack_bytes":8<<20,"output_capacity":cap,"workspace_bytes":workspace}
 if expected:
  assert result["output_unchanged"] and output==b"\xa5"*cap
  if workspace==8:assert result["workspace_header"]=={"0":int.from_bytes(b"\x5a"*8,"little")}
 return result,output
for x in lo["actual_native_modules"]:
 core=verify_program(bytes.fromhex(x["core_hex"]));checked,functions=_admit(core);assert checked.sha256==x["core_sha256"]
 packet=_lowering_packet(checked,functions);assert sha(packet)==x["packet_sha256"] and packet==bytes.fromhex(x["packet_hex"])
 receipt,out=call("lowering",x["name"],packet,65792);n,tl=struct.unpack_from("<2Q",out);assert n==len(functions) and out[:256+tl]==bytes.fromhex(x["output_prefix_hex"]) and out[256+tl:]==b"\xa5"*(65536-tl) and receipt["workspace_header"]=={"0":256+tl}
 text=out[256:256+tl];names=bytearray();records=bytearray();symbols=[];frames={};cursor=0
 for i,f in enumerate(functions):
  off,sz,frame=struct.unpack_from("<3Q",out,16+24*i);assert off==cursor and sz>0 and sz%4==0 and frame==x["frames"][f["name"]]
  nb=f["name"].encode("ascii");names+=nb;records+=struct.pack("<3Q",len(nb),sz,off);cursor+=sz
  symbols.append({"name":f["name"],"offset":off,"size":sz,"global":True});frames[f["name"]]=frame
 assert cursor==tl and symbols==x["symbols"] and sha(text)==x["text_sha256"]
 targets=[]
 for target,cmd in (("aarch64-linux-android",1),("arm64-apple-macos13",2)):
  packet2=struct.pack("<8Q",int.from_bytes(b"HIAMODO1","little"),cmd,n,16,tl,len(names),0,0)+records+names+text
  prior=old[(x["name"],target)];assert sha(packet2)==prior["input_sha256"] and packet2==bytes.fromhex(prior["input_hex"])
  rc,ob=call("container",x["name"]+"-"+str(cmd),bytes(packet2),65544);size=struct.unpack_from("<Q",ob)[0];obj=ob[8:8+size]
  assert rc["workspace_header"]=={"0":8+size} and ob[8+size:]==b"\xa5"*(65536-size) and obj==bytes.fromhex(prior["actual_object_hex"])
  stock,sr=emit_arm64_scalar_module_object(core,target=target);assert obj==stock and sr["frame_bytes_by_export"]==frames
  actual,bound=bind_arm64_scalar_module_object(obj,tuple(s["name"] for s in symbols),target);assert actual==text and bound==sr["object_binding"]==prior["independent_binding"]
  targets.append({"target":target,"input_sha256":sha(packet2),"object_sha256":sha(obj),"object_hex":obj.hex(),"actual_receipt":rc})
 rows.append({"name":x["name"],"core_sha256":core.sha256,"input_sha256":sha(packet),"fresh_lowering_output_sha256":sha(out[:256+tl]),"lowering_receipt":receipt,"targets":targets})
for role,rows0 in (("lowering",lo["actual_refusals"]),("container",co["refusals"])):
 for x in rows0:
  packet=bytes.fromhex(x["packet_hex"]);cap=x["output_bytes"];ws=x["workspace_bytes"]
  receipt,out=call(role,x["name"],packet,cap,ws,0xfffffffd)
  refusals.append({"role":role,"name":x["name"],"actual_receipt":receipt,"prior_output_sha256":x["output_sha256"],"workspace_full_8_bytes_observed":ws==8})
  assert sha(out)==x["output_sha256"]
assert B3.read_bytes()==cb and COLD.read_bytes()==cold and source()==sources
report={"head":HEAD,"tree":TREE,"source_files":len(sources),"cold_report_sha256":sha(cold),"admitted_B3_sha256":sha(cb),"builds":builds,"actual_fresh_flat_helper_calls":count,"actual_native_module_objects":34,"fresh_modules":17,"refusals":refusals,"objects":rows,"matching_current_1953_cold_admission":True,"flat_chain_only":True,"DSO_package_selection_claim":False,"target_execution":False,"production":False}
(D/"REPORT.json.gz").write_bytes(gzip.compress(json.dumps(report,sort_keys=True,separators=(",",":")).encode(),mtime=0));print(json.dumps({k:v for k,v in report.items() if k not in ("builds","refusals","objects")},sort_keys=True))
