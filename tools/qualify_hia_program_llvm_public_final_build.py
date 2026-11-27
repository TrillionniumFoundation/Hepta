import sys,pathlib,os,hashlib,json,struct,shutil,ctypes as C,subprocess
sys.dont_write_bytecode=True
W=pathlib.Path("/run/media/qian-qi/TOSHIBA_DEV_1TB/hia-followthrough-working-20261126-620a/llvm-public");T=pathlib.Path("/tmp/hia-620a-llvm-public")
OLD=T/"public-whole-native-v7";FROZEN=pathlib.Path("/run/media/qian-qi/TOSHIBA_DEV_1TB/hia-followthrough-cold-evidence-20261126-620a/clang-native-typed-errors-checkpoint-v1")
ENGINE=pathlib.Path("/run/media/qian-qi/TOSHIBA_DEV_1TB/hia-followthrough-cold-evidence-20261126-620a/program-llvm-engine-fd-binding-checkpoint-v1")
B=T/"public-final-native-v3";B.mkdir();(B/"build").mkdir();(B/"source").mkdir()
sys.path[:0]=[str(W),"/home/qian-qi/hia-native-clang-followthrough-20261126-620a"]
from tools import generate_hia_program_llvm_public_final_packer as p
from tools.qualify_hia_program_llvm_budget_graph import Native
from tools.qualify_hia_program_llvm_native_build import native_run
pin=lambda b:dict(bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
old=json.loads((OLD/"build.json").read_text());oldrows={r["role"]:r for r in old["roles"]}
prior=json.loads((FROZEN/"package/build.json").read_text());prows={r["role"]:r for r in prior["roles"]}
mapping={
"tools":["program_llvm_public_tools"],"publish":["program_llvm_public_publish"],"diagnostics":["clang_compile_diagnostics"],
"receipt":["clang_compile_receipt"],"hash":["native_scalar_proof_hash"],"admission":["core_admission"],"canonical":["json_canonical"],
"which":["clang_which"],"path":["native_path_resolve_owned"],"file":["clang_stable_file","sha256_stream"],
"object":["clang_object_inventory"],"shared":["safe_core_elf_inventory"],"rmtree":["native_owned_directory_cleanup"],
"value_owner":["program_llvm_public_final_owner"],"value_coercion":["clang_value_coercion_windows"],
"value_transport":["program_llvm_public_transport"],"value_cleanup":["program_llvm_public_cleanup"],"value_buffers":["program_llvm_public_value_buffers"],
"fs_codec":["generation_lease_owner_tempdir_codec"],"value_exceptions":["clang_value_exceptions_error"],"value_path":["clang_value_path_windows"],
"error_prepare":["program_llvm_public_prepare"],"origin_location":["clang_origin_location"],"origin_buffers":["program_llvm_public_buffers"],
"error_transport":["clang_origin_log_transport"],"error_identity":["clang_origin_error_identity","clang_stable_file","sha256_stream","sha256_stream"],
"error_capture":["clang_origin_error_capture_owner","clang_origin_error_capture_admit","clang_origin_error_capture_child","clang_origin_error_capture_streams","clang_origin_error_capture_storage"],
"value_windows":["clang_value_windows"],"error_surface":["clang_value_error_surface"],"error_builder":["clang_value_error_builder"],
"string_repr":["native_string_repr"],"error_capture_value":["clang_value_error_capture"],"utf8_error":["native_utf8_error"],
"error_secondary":["clang_value_error_secondary"],"value_early_error":["clang_value_early_error"],"error_inventory":["clang_value_error_inventory"],
"inventory_text":["clang_inventory_error_text"],"error_fileflow":["clang_value_error_fileflow"],"error_execute":["clang_origin_error_execute"],
"error_cleanup_value":["clang_value_error_cleanup"],"error_cleanup_origin":["program_llvm_public_inner_cleanup"],
"log_origin_owner":["program_llvm_public_inner_owner"],"log_hooks":["clang_origin_log_hooks"],"log_failure":["clang_origin_log_failure"],
"log_retire":["clang_origin_log_retire"],"log_codec":["program_llvm_public_log_native_codec"],"log_owner":["clang_value_log_owner"],
"log_cwd":["generation_lease_owner_absolute"],"log_binding":["clang_value_log_binding"],"reap_text":["native_reap_timeout_text"],
"public_record":["program_llvm_public_record_fresh"],"public_output":["program_llvm_public_output"],
"engine_binding":["program_llvm_engine_binding","program_llvm_engine_catalog"],"native_mapping":["native_mapping"],
"public_build":["program_llvm_public_build"]}
assert set(mapping)==set(p.ROLES)-{"catalog"} and sum(map(len,mapping.values()))==64
engine_leaves=["program_llvm_"+x for x in ["owner","decode","analysis","flow","scalar","memory","bulk","vector","outline","module","metadata"]]
budget_leaves=["program_llvm_budget_"+x for x in ["values","owner","decode","graph","heap","report"]]+["native_scalar_proof_hash"]
bridges=["hia_program_llvm_public_final_bridge.S","hia_program_llvm_public_final_inner_bridge.S","hia_program_llvm_public_build_bridge.S",
"hia_program_llvm_public_record_fresh_bridge.S","hia_program_llvm_public_log_bridge.S",
"hia_program_llvm_public_root_binding.S","hia_clang_capture_bridge.S","hia_clang_implementation_identity_bridge.S",
"hia_clang_stable_file_bridge.S","hia_clang_which_bridge.S","hia_native_path_resolve_owned_bridge.S",
"hia_native_owned_directory_cleanup_bridge.S","hia_generation_lease_owner_absolute_bridge.S",
"hia_program_llvm_bridge.S","hia_program_llvm_engine_binding_bridge.S",
"hia_program_llvm_budget_bridge.S","hia_program_llvm_budget_values_bridge.S"]
oldinc=W/"tools/hia_program_llvm_public_root_offsets.inc";newinc=W/"tools/hia_program_llvm_public_root_binding.S"
if not newinc.exists():newinc.write_bytes(oldinc.read_bytes())
assert newinc.read_bytes()==oldinc.read_bytes()
fp=W/"tools/hia_program_llvm_public_final_bridge.S";s=fp.read_text();needle='tools/hia_program_llvm_public_root_offsets.inc'
assert s.count(needle)+s.count("tools/hia_program_llvm_public_root_binding.S")==1;s=s.replace(needle,'tools/hia_program_llvm_public_root_binding.S');fp.write_text(s)
names=sorted({"examples/hia_bootstrap/"+x+".hepta"for v in mapping.values()for x in v}|{"examples/hia_bootstrap/"+x+".hepta"for x in engine_leaves+budget_leaves}|{"tools/"+x for x in bridges})
source_files={};origin={}
for rel in names:
 choices=[W/rel,FROZEN/"source"/rel,OLD/"source"/rel,pathlib.Path("/home/qian-qi/hia-native-clang-followthrough-20261126-620a")/rel]
 found=[x for x in choices if x.is_file()]
 assert found,("missing_native_source",rel)
 src=found[0];raw=src.read_bytes();dst=B/"source"/rel;dst.parent.mkdir(parents=True,exist_ok=True);dst.write_bytes(raw)
 if not(W/rel).exists():(W/rel).parent.mkdir(parents=True,exist_ok=True);(W/rel).write_bytes(raw)
 source_files[rel]=pin(raw);origin[rel]=str(src)
tail=b"".join(struct.pack("<Q",len(n.encode()))+n.encode()for n in names)
catalog=b"HIACLST1"+struct.pack("<3Q",0,len(names),32+len(tail))+tail
resource=W/"resources/hia_program_llvm_public_catalog.hiadat";resource.parent.mkdir(exist_ok=True);resource.write_bytes(catalog)
closure=dict(schema="hia.program-llvm.public.native-source-files.v1",native_only=True,production_names=names,source_files=source_files,
 recursive_algorithm_leaves=64,role_leaves=mapping,external_products={"engine":engine_leaves,"budget":budget_leaves},
 data_catalog=dict(path="resources/hia_program_llvm_public_catalog.hiadat",**pin(catalog),self_pin="captured_by_outer_source_authority"),
 source_origins=origin,component_qualified=False,whole_public_llvm_qualified=False)
(W/"docs/HIA_PROGRAM_LLVM_PUBLIC_NATIVE_SOURCE_FILES.json").write_text(json.dumps(closure,indent=2,sort_keys=True)+"\n")
parts=[];rows=[]
changes={"error_transport":"clang_origin_log_transport.flat","error_surface":"clang_value_error_surface.flat","error_fileflow":"clang_value_error_fileflow.flat","error_capture":"error_capture.component"}
for role in p.ROLES:
 if role=="catalog":raw=catalog;src=str(resource)
 elif role=="value_owner":src=str(T/"public-final-policies-native-v1/program_llvm_public_final_owner.flat");raw=pathlib.Path(src).read_bytes()
 elif role=="public_build":src=str(T/"public-final-policies-native-v1/program_llvm_public_build.flat");raw=pathlib.Path(src).read_bytes()
 elif role=="engine_binding":src=str(T/"public-final-packer-author-v5/engine_binding.component");raw=pathlib.Path(src).read_bytes()
 elif role=="native_mapping":src=str(ENGINE/"binding/build/native_mapping.flat");raw=pathlib.Path(src).read_bytes()
 elif role in changes:
  src=str(FROZEN/"package/build"/changes[role]);raw=pathlib.Path(src).read_bytes();assert pin(raw)=={k:prows[role][k]for k in ["bytes","sha256"]}
 else:
  r=oldrows[role];src=r["path"];raw=pathlib.Path(src).read_bytes();assert pin(raw)=={k:r[k]for k in ["bytes","sha256"]}
 assert raw and len(raw)<=4194304
 dst=B/"build"/(role+".component");dst.write_bytes(raw);parts.append(raw);rows.append(dict(role=role,path=str(dst),source_product=src,**pin(raw),algorithm_leaves=mapping.get(role,[])))
packer=T/"public-final-packer-native-v2/program_llvm_public_final_packer.flat"
native=Native(packer);products={}
try:
 for mode,name,expected in [(0,"public-llvm.o",p.reference_object(parts)),(1,"public-llvm.flat",p.reference_flat(parts))]:
  frame=struct.pack("<"+str(len(parts)+3)+"Q",p.MAGIC,len(parts),*map(len,parts),mode)+b"".join(parts)
  sb=C.create_string_buffer(frame);out=C.create_string_buffer(len(expected));work=C.create_string_buffer(16384)
  n=int(native.fn(sb,len(frame),out,len(out),work,len(work)));actual=out.raw[:n]
  (B/"build"/(name+".actual")).write_bytes(actual)
  assert n==len(expected) and actual==expected,(name,n,len(expected),pin(actual),pin(expected))
  (B/"build"/name).write_bytes(actual);products[name]=pin(actual);print("NATIVE_PACK_PASS",name,pin(actual),flush=True)
finally:native.close()
linker=ENGINE/"binding/build/multiversion_runtime_linker.flat";actual=native_run(linker.read_bytes(),(B/"build/public-llvm.o").read_bytes())
(B/"build/public-llvm.so").write_bytes(actual);products["public-llvm.so"]=pin(actual)
os.link(B/"build/public-llvm.so",B/"hia-program-llvm-public.so")
for src,name,expected in [
(ENGINE/"child/build/hia-program-llvm-engine.so","hia-program-llvm-engine.so",dict(bytes=1434384,sha256="790b15fcbfa8e96068915ba500df5d511f384e2acda6d9248d60c09bfd55a82f")),
(T/"budget-values-shared-v1/hia-program-llvm-budget-values.so","hia-program-llvm-budget-values.so",dict(bytes=1102608,sha256="ff1214e5d76637f43c212e04dedd93ac25b72495d3cd21e631c540faebc9287e"))]:
 raw=src.read_bytes();assert pin(raw)==expected;(B/name).write_bytes(raw);products[name]=pin(raw)
report=dict(schema="hia.program-llvm.public-final.native-build.v1",roles=rows,products=products,top_level_slots=56,recursive_algorithm_leaves=64,
 source_catalog=names,source_files=source_files,source_origins=origin,compiler=old["compiler"],
 native_pack=True,native_link=True,independent_byte_equal=True,source_catalog_native_only=True,behavior_qualified=False,whole_public_llvm_qualified=False,
 external_children={"engine":11,"budget":7},fixed_catalog_ids={"engine":1,"budget":2})
(B/"build.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n");print("FINAL_CONSTRUCTION_PASS",products,flush=True)
