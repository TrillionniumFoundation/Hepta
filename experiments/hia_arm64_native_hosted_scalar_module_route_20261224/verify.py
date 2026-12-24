"""Fresh explicit package entry on the compact exact baseline package overlay."""
if not __debug__:raise SystemExit("qualification requires active assertions")
import gzip,hashlib,json,os,struct,sys
from pathlib import Path
from unittest.mock import patch
D,PRIOR=map(lambda x:Path(x).resolve(),sys.argv[1:3]);sys.path.insert(0,str(D/"package"))
from hepta.hia_program import verify_program
from hepta.hia_arm64_scalar import _package_source_snapshot
from hepta.hia_arm64_scalar_module import emit_arm64_scalar_module_object,build_arm64_scalar_module_object,Arm64ScalarModuleRejected
from hepta.hia_arm64_scalar_module_native import NativeArm64ScalarModuleSelection,SCHEMA,PINS,SOURCE_HEAD
from hepta.hia_arm64_scalar_module_validation import bind_arm64_scalar_module_object
from hepta import hia_arm64_scalar_module as mod
assert Path(mod.__file__).resolve()==D/"package/hepta/hia_arm64_scalar_module.py"
sha=lambda b:hashlib.sha256(b).hexdigest()
prior_raw=gzip.decompress(PRIOR.read_bytes());assert sha(prior_raw)=="a40440f54ac48176fd246b00821a425a211948b040f769b12846c067144ded08";prior=json.loads(prior_raw)
build=json.loads((D/"images-exact/BUILD.json").read_bytes());assert build["baseline"]["public_head"]==SOURCE_HEAD and not build["matching_cold"]
manifest={"schema":SCHEMA,"source_head":SOURCE_HEAD,"package_snapshot_sha256":_package_source_snapshot(),**build["helpers"]}
def write_manifest(name,obj):
 p=D/"images-exact"/name;raw=(json.dumps(obj,sort_keys=True,indent=2)+"\n").encode();assert not p.exists();p.write_bytes(raw);return p,sha(raw)
mp,msha=write_manifest("manifest.json",manifest)
controls=[]
def refuse(label,fn,expected=(ValueError,OSError)):
 try:fn()
 except expected as e:controls.append({"name":label,"type":type(e).__name__,"message":str(e)});return
 raise AssertionError(label+" unexpectedly admitted")
refuse("wrong_manifest_sha",lambda:NativeArm64ScalarModuleSelection(str(mp),"0"*64))
for side in PINS:
 for field in ("source_sha256","object_sha256","image_sha256","core_sha256"):
  altered={**manifest,side:{**manifest[side],field:"0"*64}};p,d=write_manifest("bad_"+side+"_"+field+".json",altered);refuse(side+"_"+field,lambda:NativeArm64ScalarModuleSelection(str(p),d))
p,d=write_manifest("bad_package.json",{**manifest,"package_snapshot_sha256":"0"*64});refuse("package_pin",lambda:NativeArm64ScalarModuleSelection(str(p),d))
# Actual file with wrong bytes but correct fixed pins, no mapping.
badfile=D/"images-exact"/"bad-image.so";badfile.write_bytes(b"not-an-image");p,d=write_manifest("bad_file.json",{**manifest,"container":{**manifest["container"],"image_path":badfile.name}})
refuse("wrong_image_bytes",lambda:NativeArm64ScalarModuleSelection(str(p),d))
# Duplicate manifest keys refused by exact parser.
p=D/"images-exact"/"duplicate.json";raw=mp.read_bytes().replace(b'"schema":',b'"schema":"duplicate", "schema":',1);p.write_bytes(raw);refuse("duplicate_manifest",lambda:NativeArm64ScalarModuleSelection(str(p),sha(raw)))
# Capture then alter only a fresh negative-control manifest (not the immutable
# qualification manifest or any helper file), proving pre-map identity recheck.
changed,change_sha=write_manifest("change-control.json",manifest)
temp_selection=NativeArm64ScalarModuleSelection(str(changed),change_sha)
changed.write_bytes(changed.read_bytes()+b" ")
refuse("manifest_changed_after_capture",lambda:temp_selection.__enter__())
selection=NativeArm64ScalarModuleSelection(str(mp),msha)
prog=verify_program(bytes.fromhex(prior["actual_native_modules"][0]["core_hex"]))
target=prior["actual_native_modules"][0]["stock_exact_objects"][0]["target"]
refuse("not_entered",lambda:emit_arm64_scalar_module_object(prog,target=target,native_selection=selection))
refuse("fake_selection",lambda:emit_arm64_scalar_module_object(prog,target=target,native_selection=object()))
rows=[];actual_stock=[]
with selection:
 for row in prior["actual_native_modules"]:
  c=verify_program(bytes.fromhex(row["core_hex"]));assert c.sha256==row["core_sha256"]
  for old in row["stock_exact_objects"]:
   target=old["target"]
   # Actual selected ordinary package entry; any hosted lowering or writer use
   # in the selected path is a hard failure. Independent stock reference runs
   # only after the selected output has been returned.
   with patch.object(mod,"_lower",side_effect=AssertionError("HOSTED LOWERING FORBIDDEN")),patch.object(mod,"write_elf_object",side_effect=AssertionError("HOSTED ELF WRITER FORBIDDEN")),patch.object(mod,"write_macho_object",side_effect=AssertionError("HOSTED MACHO WRITER FORBIDDEN")):
    obj,receipt=emit_arm64_scalar_module_object(c,target=target,native_selection=selection)
   assert not receipt["hosted_lowering_used"] and not receipt["hosted_object_writer_used"] and not receipt["fallback_used"] and receipt["native_helper_calls"]==2 and not receipt["matching_cold"] and receipt["producer"]=="native-hia-development"
   stock,host=emit_arm64_scalar_module_object(c,target=target)
   assert host["producer"]=="hosted-python" and obj==stock==bytes.fromhex(old["object_hex"]) and sha(obj)==old["sha256"] and receipt["object_binding"]==old["binding"] and receipt["frame_bytes_by_export"]==row["frames"]
   actual,bound=bind_arm64_scalar_module_object(obj,tuple(s["name"] for s in row["symbols"]),target);assert actual==bytes.fromhex(row["text_hex"]) and bound==receipt["object_binding"]
   assert receipt["lowering_packet_sha256"]==row["packet_sha256"] and receipt["actual_lowering_output_sha256"]==sha(bytes.fromhex(row["output_prefix_hex"]))
   rows.append({"name":row["name"],"target":target,"core_sha256":c.sha256,"object_hex":obj.hex(),"receipt":receipt})
 # Actual create-only publication and no-write on existing/invalid selected route.
 out=D/"published.o";badout=D/"invalid.o";assert not out.exists() and not badout.exists()
 with patch.object(mod,"_lower",side_effect=AssertionError("HOSTED LOWERING FORBIDDEN")),patch.object(mod,"write_elf_object",side_effect=AssertionError("HOSTED ELF WRITER FORBIDDEN")),patch.object(mod,"write_macho_object",side_effect=AssertionError("HOSTED MACHO WRITER FORBIDDEN")):
  receipt=build_arm64_scalar_module_object(prog.canonical_bytes,out,target=target,native_selection=selection)
  assert receipt["status"]=="native_development_arm64_scalar_module_object_published" and sha(out.read_bytes())==receipt["artifact_sha256"]
  oldout=out.read_bytes();refuse("existing_output",lambda:build_arm64_scalar_module_object(prog.canonical_bytes,out,target=target,native_selection=selection));assert out.read_bytes()==oldout
  refuse("unknown_target_no_write",lambda:build_arm64_scalar_module_object(prog.canonical_bytes,badout,target="wrong",native_selection=selection));assert not badout.exists()
  bad=prog.as_dict();bad["exports"]=[bad["functions"][0]["name"]]
  refuse("hidden_export_no_write",lambda:build_arm64_scalar_module_object(bad,badout,target=target,native_selection=selection));assert not badout.exists()
  # Real native malformed refusal under both exact helpers. _call verifies output/workspace unchanged.
  for name,cap in (("lowering",65792),("container",65544)):refuse(name+"_malformed_no_write",lambda:selection._call(name,bytes(384),cap))
 # Pin changes are refused *before subsequent native calls*, independently
 # of the immutable sealed mapping. Change only a new manifest copy used here.
 # The live manifest itself remains immutable; test a second invalid pin
 # via a separate selected-file mutation using a fresh extra file is not needed.
 selection.check()
refuse("closed_selection",lambda:emit_arm64_scalar_module_object(prog,target=target,native_selection=selection))
report={"prior_report_sha256":sha(prior_raw),"manifest_sha256":msha,"manifest":manifest,"build":build,"actual_package_selected_objects":len(rows),"fresh_native_helper_calls_for_objects":2*len(rows),"actual_create_only_publication":{**receipt,"output":out.name},"actual_controls":controls,"rows":rows,"ordinary_default_unchanged":True,"source_admission_hosted":True,"matching_cold":False,"generated_target_execution":False,"production":False}
(D/"REPORT_PUBLIC.json.gz").write_bytes(gzip.compress(json.dumps(report,sort_keys=True,separators=(",",":")).encode(),mtime=0));print(json.dumps({k:v for k,v in report.items() if k not in ("rows","actual_controls","manifest","build","actual_create_only_publication")},sort_keys=True))
