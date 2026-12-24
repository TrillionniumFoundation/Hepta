"""Read immutable Git trees, exactly reconstruct stock current-G3 source map."""
from pathlib import Path
from hashlib import sha256
import argparse,ast,json,subprocess
parser=argparse.ArgumentParser(description=__doc__);parser.add_argument("--repo",type=Path,required=True);parser.add_argument("--output",type=Path,required=True);args=parser.parse_args()
repo=args.repo.resolve(strict=True)
old="804e19ddb20f96d9b4bcc5eac35ea0e561ba8701"
new="9a82b6d732ea3458b25f44ca1c5e7a611d092e07"
old_tree="616a1b9363df3b7d2a8a5d613d056f506a82f495"
new_tree="2db532e7d7aeb2adb1ca565801fc9e9afc00a695"
def git(*args):return subprocess.run(["git","-C",str(repo),*args],capture_output=True,check=True).stdout
def sha(raw):return sha256(raw).hexdigest()
def source(commit,path):return git("show",commit+":"+path)
def const(raw,name):
 n=next(n for n in ast.parse(raw).body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id==name for t in n.targets))
 return ast.literal_eval(n.value)
def tree(commit,expected):
 assert git("rev-parse",commit+"^{tree}").decode().strip()==expected
 data=git("ls-tree","-r","-z",commit)
 rows={}
 for row in data.split(b"\0"):
  if not row:continue
  metadata,path=row.split(b"\t",1);mode,kind,oid=metadata.decode().split()
  if kind=="blob":rows[path.decode()]=(mode,oid)
 return rows
def collect(commit,expected):
 files=tree(commit,expected)
 scope=const(source(commit,"experiments/hia_compiler_modules_v5_workspace/compile_workspace.py"),"SOURCE_DIRECTORIES")
 roles=const(source(commit,"experiments/hia_compiler_modules_v5_workspace/owner_selection.py"),"ROLES")
 names={p for p in files if p.endswith(".py") and any(p.startswith(d+"/") for d in scope)}
 names|={x[0] for x in roles.values()}
 prefix="experiments/hia_compiler_owners_modular/"
 names|={p for p in files if p.startswith(prefix) and "/" not in p[len(prefix):] and Path(p).suffix in (".py",".hepta",".json")}
 assert all(files[p][0] in ("100644","100755") for p in names)
 proc=subprocess.Popen(["git","-C",str(repo),"cat-file","--batch"],stdin=subprocess.PIPE,stdout=subprocess.PIPE)
 out={}
 try:
  for p in sorted(names):
   oid=files[p][1];proc.stdin.write((oid+"\n").encode());proc.stdin.flush()
   h=proc.stdout.readline().decode().split();assert len(h)==3 and h[0]==oid and h[1]=="blob"
   size=int(h[2]);raw=proc.stdout.read(size);assert len(raw)==size and proc.stdout.read(1)==b"\n"
   out[p]={"bytes":size,"sha256":sha(raw)}
 finally:
  proc.stdin.close();assert proc.wait(timeout=20)==0
 raw=(json.dumps({"schema":"hepta.audit.explicit-workspace-source-map.v1","files":out},sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
 return files,out,raw
oldfiles,om,oraw=collect(old,old_tree);newfiles,nm,nraw=collect(new,new_tree)
assert sha(oraw)=="792d08795dacb7e22c9b91a8c4b849b1df3964be14bc98174ca4a1b934514fa4" and len(oraw)==174496
assert sha(nraw)!=sha(oraw)
roles=const(source(old,"tools/hia_mcp_author_closure.py"),"ROLE_PATHS")
assert roles==const(source(new,"tools/hia_mcp_author_closure.py"),"ROLE_PATHS") and len(roles)==64 and len(set(roles.values()))==62
rrows={p:{"old_sha256":sha(source(old,p)),"new_sha256":sha(source(new,p))} for p in sorted(set(roles.values()))}
changed={p:x for p,x in rrows.items() if x["old_sha256"]!=x["new_sha256"]}
assert set(changed)=={"examples/hia_bootstrap/agent_response_schema.hepta","examples/hia_bootstrap/mcp_input_diagnostic.hepta","examples/hia_bootstrap/mcp_service_bootstrap.hepta"}
packers={k:{"path":p,"old_sha256":rrows[p]["old_sha256"],"new_sha256":rrows[p]["new_sha256"]} for k,p in roles.items() if k.endswith(":packer")}
assert len(packers)==3 and all(x["old_sha256"]==x["new_sha256"] for x in packers.values())
adapters={p:{"old_sha256":sha(source(old,p)),"new_sha256":sha(source(new,p))} for p in ("tools/hia_mcp_job_bridge_syscalls.S","tools/hia_mcp_request_audit_syscalls.S","tools/hia_mcp_service_syscalls.S")}
drivers={}
for p in ("experiments/hia_current_mcp_package/package_admission.py","experiments/hia_word64_consumers/word64_admission.py","experiments/hia_word64_slot_bridge/word64_slot_bridge_admission.py",
          "experiments/hia_current_g3_consumers/current_consumer_admission.py","experiments/hia_compiler_modules_v5_workspace/compile_workspace.py","experiments/hia_compiler_owners_modular/run_recursive_bool_chain.py",
          "examples/hia_bootstrap/selfhost.hepta","examples/hia_bootstrap/core_module_graph.hepta"):
 assert oldfiles[p][1]==newfiles[p][1];drivers[p]=sha(source(old,p))
map_changes={p:{"old":om.get(p),"new":nm.get(p)} for p in sorted(set(om)|set(nm)) if om.get(p)!=nm.get(p)}
# Pin exact original refusal predicates as source, not fabricated native reports.
preds={}
for p,names in {
 "experiments/hia_word64_consumers/word64_admission.py":("validate_request","context_bindings","admit_consumer"),
 "experiments/hia_current_mcp_package/package_admission.py":("validate_manifest","prepare","admit_package"),
 "experiments/hia_current_g3_consumers/current_consumer_admission.py":("validate_request","validate_child"),
 "experiments/hia_word64_slot_bridge/word64_slot_bridge_admission.py":("admit_bridge",)
}.items():
 raw=source(new,p).decode();nodes=ast.parse(raw).body
 preds[p]={n.name:sha(ast.get_source_segment(raw,n).encode()) for n in nodes if isinstance(n,ast.FunctionDef) and n.name in names}
 assert set(preds[p])==set(names)
report={"schema":"hepta.audit.immutable-git-current-g3-successor-source-map-delta.v1","scope":"source-only exact Git inventory comparison; no fresh current cold/native owner or consumer execution",
 "old":{"commit":old,"tree":old_tree,"files":len(om),"source_map_bytes":len(oraw),"source_map_sha256":sha(oraw),"matches_actual_old_original_G3_source_map":True},
 "new":{"commit":new,"tree":new_tree,"files":len(nm),"source_map_bytes":len(nraw),"source_map_sha256":sha(nraw),"actual_current_G3_source_map_observed":False},
 "source_map_changes":map_changes,"changed_source_map_file_count":len(map_changes),"role_sources":62,"unchanged_role_source_count":59,"changed_role_sources":changed,"original_packers":packers,"assembly_adapters":adapters,"unchanged_original_admission_driver_sha256":drivers,"original_refusal_predicate_source_sha256":preds,
 "old_receipt_admissible_as_current_under_original_gate":False,"reason":["old complete source map digest differs from candidate snapshot even though selected owner source bodies are unchanged","current_context.root and actual predecessor/report/owner request pins explicitly bound","old report actual native calls belong only to old source root/lineage; no cross-lineage migration profile exists"],"fresh_matching_cold_required":True,"fresh_current_G3_and_all62_pairs_required_by_stock_admission":True,"fresh_packers_required":35,"old_raw_evidence_deleted_or_rewritten":False}
p=args.output.resolve()
with p.open("x") as f:json.dump(report,f,sort_keys=True,indent=2);f.write("\n")
print(json.dumps({k:report[k] for k in ("old","new","changed_source_map_file_count","changed_role_sources","original_packers","reason","fresh_current_G3_and_all62_pairs_required_by_stock_admission")},sort_keys=True))
