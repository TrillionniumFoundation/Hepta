"""Independent exact persisted fresh package-chain source/text and container joins."""
if not __debug__:raise SystemExit("qualification requires active assertions")
import gzip,hashlib,json,sys
from pathlib import Path
D,L,C=map(lambda x:Path(x).resolve(),sys.argv[1:4]);sys.path.insert(0,str(D/"package"))
from hepta.hia_program import verify_program
from hepta.hia_arm64_scalar_module import emit_arm64_scalar_module_object
from hepta.hia_arm64_scalar_module_validation import bind_arm64_scalar_module_object
from hepta.hia_arm64_scalar import _package_source_snapshot
sha=lambda b:hashlib.sha256(b).hexdigest()
lo=gzip.decompress(L.read_bytes());co=gzip.decompress(C.read_bytes())
assert sha(lo)=="a40440f54ac48176fd246b00821a425a211948b040f769b12846c067144ded08" and sha(co)=="99cea3478ffe8b612ccca7b71572abdf4938a397e3574923b8800ecc64f3d63e"
native_l={x["name"]:x for x in json.loads(lo)["actual_native_modules"]}
native_c={(x["name"],x["target"]):x for x in json.loads(co)["objects"]}
raw=gzip.decompress((D/"REPORT_PUBLIC.json.gz").read_bytes());r=json.loads(raw);mp=(D/"images-compact-flat/manifest.json").read_bytes();assert sha(mp)==r["manifest_sha256"] and json.loads(mp)==r["manifest"] and r["manifest"]["package_snapshot_sha256"]==_package_source_snapshot()
assert r["prior_report_sha256"]==sha(lo) and not r["matching_cold"] and not r["generated_target_execution"];seen=set()
for x in r["rows"]:
 key=(x["name"],x["target"]);assert key not in seen;seen.add(key)
 a=native_l[x["name"]];b=native_c[key];receipt=x["receipt"];obj=bytes.fromhex(x["object_hex"])
 assert x["core_sha256"]==a["core_sha256"]==b["prior_core_sha256"] and sha(obj)==receipt["artifact_sha256"]==receipt["actual_object_sha256"]==b["actual_object_sha256"]
 assert obj==bytes.fromhex(b["actual_object_hex"]) and receipt["lowering_packet_sha256"]==a["packet_sha256"] and receipt["actual_lowering_output_sha256"]==sha(bytes.fromhex(a["output_prefix_hex"])) and receipt["container_packet_sha256"]==b["input_sha256"]
 assert receipt["selection"]["manifest_sha256"]==r["manifest_sha256"] and receipt["selection"]["package_snapshot_sha256"]==r["manifest"]["package_snapshot_sha256"] and receipt["flat_byte_abi"] and not receipt["elf_dso_loader_used"] and receipt["historical_B3_development"] and not receipt["hosted_lowering_used"] and not receipt["hosted_object_writer_used"] and not receipt["fallback_used"]
 p=verify_program(bytes.fromhex(a["core_hex"]));stock,ref=emit_arm64_scalar_module_object(p,target=x["target"]);assert stock==obj and ref["producer"]=="hosted-python"
 text,bound=bind_arm64_scalar_module_object(obj,tuple(s["name"] for s in a["symbols"]),x["target"]);assert text==bytes.fromhex(a["text_hex"]) and bound==receipt["object_binding"]==b["independent_binding"] and receipt["frame_bytes_by_export"]==a["frames"]
assert len(seen)==34==len(native_c)
old_ref=[("lowering",x) for x in json.loads(lo)["actual_refusals"]]+[("container",x) for x in json.loads(co)["refusals"]]
assert len(r["actual_original_raw_refusals"])==len(old_ref)==84
for x,(role,y) in zip(r["actual_original_raw_refusals"],old_ref):
 assert x["role"]==role and x["name"]==y["name"] and x["target"]==y.get("target") and x["input_sha256"]==sha(bytes.fromhex(y["packet_hex"])) and x["actual_status"]==0xfffffffd and x["input_unchanged"] and x["output_sha256"]==y["output_sha256"] and x["workspace_sha256"]==y["workspace_sha256"] and x["output_bytes"]==y["output_bytes"] and x["workspace_bytes"]==y["workspace_bytes"]
assert sha((D/"published.o").read_bytes())==r["actual_create_only_publication"]["artifact_sha256"] and not (D/"invalid.o").exists()
print(json.dumps({"report_sha256":sha(raw),"source_package_snapshot":_package_source_snapshot(),"fresh_chains_rechecked":len(seen),"exact_prior_native_lowering_and_container_hash_joins":2*len(seen),"controls":len(r["actual_controls"]),"actual_original_raw_refusals":84,"created_object_readback":True,"target_execution":False},sort_keys=True))
