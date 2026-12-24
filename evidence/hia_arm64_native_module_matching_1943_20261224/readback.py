"""Independent matching-current flat helper receipt readback; no fresh target code."""
if not __debug__:raise SystemExit("qualification requires active assertions")
import gzip,hashlib,json,struct,subprocess,sys
from pathlib import Path
R,D,LFILE,CFILE,COLD,B3=map(lambda x:Path(x).resolve(),sys.argv[1:7]);sys.path.insert(0,str(R))
from tools.build_hia_json_preflight import current_sources,admit_cold_build
from hepta.hia_program import verify_program
from hepta.hia_arm64_scalar_module import emit_arm64_scalar_module_object
from hepta.hia_arm64_scalar_module_validation import bind_arm64_scalar_module_object
sha=lambda b:hashlib.sha256(b).hexdigest()
raw=gzip.decompress((D/"REPORT.json.gz").read_bytes());r=json.loads(raw)
assert not (R/".git").exists()
assert sha(COLD.read_bytes())==r["cold_report_sha256"] and sha(B3.read_bytes())==r["admitted_B3_sha256"]
s=admit_cold_build(B3.read_bytes(),COLD.read_bytes());assert current_sources()==s and len(s)==r["source_files"]
for role,b in r["builds"].items():
 assert sha((R/b["source_path"]).read_bytes())==s[b["source_path"]]==b["source_sha256"] and sha((D/("compile-"+role+".image.bin")).read_bytes())==b["produced_sha256"]==b["repeat_receipt"]["produced_sha256"] and (D/("compile-"+role+".image.bin")).read_bytes()==(D/("repeat-"+role+".image.bin")).read_bytes()
lo=json.loads(gzip.decompress(LFILE.read_bytes()));co=json.loads(gzip.decompress(CFILE.read_bytes()))
L={x["name"]:x for x in lo["actual_native_modules"]};C={(x["name"],x["target"]):x for x in co["objects"]}
def read(rc,role):
 actual=(D/(rc["case"]+".output.bin")).read_bytes();inp=(D/(rc["case"]+".input.bin")).read_bytes();stored=json.loads((D/(rc["case"]+".receipt.json")).read_bytes())
 assert stored==rc and sha(actual)==rc["output_sha256"] and sha(inp)==rc["input_sha256"] and rc["artifact_sha256"]==r["builds"][role]["produced_sha256"] and rc["source_unchanged"] and rc["abi_status"]==0 and rc["forbidden_compiler_modules_loaded"]==[]
 return inp,actual
cases=0
for x in r["objects"]:
 a=L[x["name"]];inp,out=read(x["lowering_receipt"],"lowering");assert sha(inp)==a["packet_sha256"] and inp==bytes.fromhex(a["packet_hex"])
 n,tl=struct.unpack_from("<2Q",out);assert out[:256+tl]==bytes.fromhex(a["output_prefix_hex"]) and sha(out[:256+tl])==x["fresh_lowering_output_sha256"] and out[256+tl:]==b"\xa5"*(65536-tl)
 c=verify_program(bytes.fromhex(a["core_hex"]));assert c.sha256==x["core_sha256"]
 for z in x["targets"]:
  old=C[(x["name"],z["target"])];p,o=read(z["actual_receipt"],"container");assert p==bytes.fromhex(old["input_hex"]) and sha(p)==z["input_sha256"]
  size=struct.unpack_from("<Q",o)[0];obj=o[8:8+size];assert o[8+size:]==b"\xa5"*(65536-size) and obj==bytes.fromhex(z["object_hex"])==bytes.fromhex(old["actual_object_hex"])
  ref,receipt=emit_arm64_scalar_module_object(c,target=z["target"]);assert obj==ref and sha(obj)==z["object_sha256"]
  text,bound=bind_arm64_scalar_module_object(obj,tuple(y["name"] for y in a["symbols"]),z["target"]);assert text==out[256:256+tl] and bound==receipt["object_binding"]==old["independent_binding"];cases+=1
for q in r["refusals"]:
 inp,out=read(q["actual_receipt"],q["role"]);assert q["actual_receipt"]["core_u32"]==0xfffffffd and out==b"\xa5"*len(out) and sha(out)==q["prior_output_sha256"]
 if q["workspace_full_8_bytes_observed"]:assert q["actual_receipt"]["workspace_header"]=={"0":int.from_bytes(b"\x5a"*8,"little")}
assert cases==34 and current_sources()==s
print(json.dumps({"report_sha256":sha(raw),"actual_objects_rechecked":cases,"actual_refusals":len(r["refusals"]),"full_8_byte_workspace_refusals":sum(x["workspace_full_8_bytes_observed"] for x in r["refusals"]),"source_head":r["head"],"admitted_B3_sha256":r["admitted_B3_sha256"]},sort_keys=True))
