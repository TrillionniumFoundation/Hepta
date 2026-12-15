import ast,difflib,hashlib,json,pathlib,stat,zipfile
R=pathlib.Path("/tmp/hia-aa912-cold-peer-review-38b4-v1")
P=pathlib.Path("/tmp/hia-aa912-full-cold-observer-38b4")
i=json.loads((R/"INPUTS.json").read_bytes())
old=i["old_runner"].encode();new=(P/"observe_native_cold_post.py").read_bytes()
workflow=(P/".github/workflows/hia-aa912-full-cold-post.yml").read_bytes()
def pin(b):return {"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest(),"git_blob":hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()}
assert pin(old)["git_blob"]=="3c0037dd47d1fde897a118abb092651adb30d94a"
assert pin(new)=={"bytes":40427,"sha256":"3705c08529571280683d17cae96c1e4588d77eed3af08ba1c9bd284633d021b0","git_blob":"7151cd5862b2df67e4f564e0e912f51f5fecfd76"}
assert pin(workflow)["sha256"]=="48d626237de4708ec4777c764f9e7784d9855e0c3b5b089efbd61e4feb82dd9d"
assert workflow==i["old_workflow"].replace("c75b466ed6ae1b80e7936fc54676198323be67ea","aa91273099b1b7e4b358d7e4e19bb2b3263753d3").replace("c75b","aa912").encode()
def definitions(raw):
 return {n.name:ast.get_source_segment(raw.decode(),n).encode() for n in ast.parse(raw).body if isinstance(n,ast.FunctionDef)}
a,b=definitions(old),definitions(new)
assert a.keys()==b.keys()
changed=[n for n in a if a[n]!=b[n]]
assert changed==["admit_original_inputs"]
addition=b"    assert preparation['ndu_construction_profile'] == 'current-composition-ndu-v1'\n    assert preparation['source_phase_recipe_profile'] == 'current-source-length-frame-v1'\n    assert preparation['qualification_factory_profile'] == 'current-word-factory-v1'\n"
restored=b["admit_original_inputs"];assert restored.count(addition)==1
restored=restored.replace(addition,b"")
for current,previous in [(b"build['installed_count'] == 48",b"build['installed_count'] == 47"),(b"build['total_nodes'] == 4751",b"build['total_nodes'] == 4750"),(b"exported['source_bytes'] == 350589660",b"exported['source_bytes'] == 350538157"),(b"installed_images=48",b"installed_images=47")]:
 assert restored.count(current)==1
 restored=restored.replace(current,previous)
assert restored==a["admit_original_inputs"]
marker=b"\ntry:\n    setup_runner()"
assert old.count(marker)==new.count(marker)==1
block=new[new.index(marker):]
assert block==old[old.index(marker):] and len(block)==9100 and hashlib.sha256(block).hexdigest()=="cc212414294a0055410cce7499246252a695945744ff0a0d537fcba4fb6f45a3"
diff="".join(difflib.unified_diff(old.decode().splitlines(True),new.decode().splitlines(True),fromfile="old/observe_native_cold_post.py",tofile="new/observe_native_cold_post.py"))
assert diff==(P/"SOURCE.diff").read_text()
def constants(raw):
 result={}
 for node in ast.parse(raw).body:
  if isinstance(node,ast.Assign) and len(node.targets)==1 and isinstance(node.targets[0],ast.Name):
   try:result[node.targets[0].id]=ast.literal_eval(node.value)
   except (ValueError,TypeError):pass
 return result
c,previous=constants(new),constants(old)
for name in ("AUTHORITY_SHA256","EXPECTED_PHASES","EXPECTED_NODES","AGGREGATE_OBSERVER_SECONDS","STAGES"):assert c[name]==previous[name]
assert c["STAGES"]==(("full-cold",360),("post-bootstrap",360),("ordinary-release",1830),("depot-install",360),("depot-verify",360),("installed-source-rebuild",1830))
assert c["AGGREGATE_OBSERVER_SECONDS"]==5400 and sum(v for _,v in c["STAGES"])==5100
assert c["CUSTODY_COMMIT"]=="2617070f5a52528e969efc893cb8011657e5d898"
assert c["CUSTODY_PREFIX"]=="docs/audit/evidence/native-aa912-construct-export-actions-38b4/"
B=pathlib.Path("/tmp/hia-aa912-artifact-readback-38b4-v1")
manifest_raw=(B/"MANIFEST.json").read_bytes();assert pin(manifest_raw)==c["MANIFEST_PIN"]
manifest=json.loads(manifest_raw);assert manifest["archive"]==c["ARTIFACT_PIN"]
assert len(manifest["members"])==c["ARCHIVE_MEMBERS"]==2037
assert sum(r["bytes"] for r in manifest["members"])==c["ARCHIVE_BYTES"]==444750157
members={r["path"]:r for r in manifest["members"]};assert len(members)==2037
for row in members.values():assert stat.S_ISREG(row["zip_mode"]) and stat.S_IMODE(row["zip_mode"]) in (0o400,0o500,0o644)
reports={}
for name,expected in c["ORIGINAL_PINS"].items():
 value=(B/"members"/name).read_bytes();assert {k:pin(value)[k] for k in ("bytes","sha256")}==expected;reports[name]=json.loads(value)
outer=reports["observation/RESULT.json"];build=reports["build/qualification.json"];export=reports["export/qualification.json"];prepare=reports["inputs/preparation/report.json"]
assert outer["runner_before"]["head"]==c["ORIGINAL_RUNNER"]
assert outer["source_head"]==build["source_head"]==export["source_head"]==c["HEAD"] and outer["source_tree"]==c["TREE"]
assert outer["source_before"]["files"]==c["COUNT"]==11239 and outer["source_before"]["source_bytes"]==c["SOURCE_BYTES"]==704286500
assert outer["source_before"]["path"]=="SOURCE_BEFORE.json.gz" and outer["source_after"]["path"]=="SOURCE_AFTER.json.gz"
assert {k:v for k,v in outer["source_after"].items() if k!="path"}=={k:v for k,v in outer["source_before"].items() if k!="path"}
assert prepare["ndu_construction_profile"]=="current-composition-ndu-v1"
assert prepare["source_phase_recipe_profile"]=="current-source-length-frame-v1"
assert prepare["qualification_factory_profile"]=="current-word-factory-v1"
source_pins=json.loads((B/"members/inputs/preparation/after-source-pins.json").read_bytes());plans={}
for name,row in i["plans"].items():
 value=row["content"].encode();assert pin(value)["git_blob"]==row["git_blob"]
 assert {k:pin(value)[k] for k in ("bytes","sha256")}=={k:source_pins[name][k] for k in ("bytes","sha256")}
 plans[name]=json.loads(value)
plan=plans["examples/hia_bootstrap/cold_build_plans/build-plan.json"];pub={r["path"]:r for r in plan["publications"] if r["flags"]==1}
assert len(pub)==build["installed_count"]==len(build["installed"])==48 and pub.keys()==build["installed"].keys()
for name,expected in build["installed"].items():
 row=members["build/toolchain/"+name];assert {k:row[k] for k in ("bytes","sha256")}==expected;assert stat.S_IMODE(row["zip_mode"])==pub[name]["mode"]
assert len(plan["stages"])==len(build["stages"])==7 and sum(r["nodes"] for r in build["stages"])==build["total_nodes"]==4751
for p,r in zip(plan["stages"],build["stages"]):
 assert all(p[k]==r[k] for k in ("id","name","nodes","plan_sha256"))
 for suffix,key in (("driver.receipt","receipt"),("evidence.hiaqj","journal")):
  row=members["build/toolchain/build-evidence/s"+str(r["id"])+"/"+suffix];assert {k:row[k] for k in ("bytes","sha256")}==r[key]
source=json.loads((B/"members/inputs/preparation/source-manifest.json").read_bytes())
exported={n[len("export/run/source/"):]:r for n,r in members.items() if n.startswith("export/run/source/")}
assert source.keys()==exported.keys() and len(source)==1913 and sum(r["bytes"] for r in exported.values())==export["source_bytes"]==350589660
for name,sha in source.items():assert exported[name]["sha256"]==sha and stat.S_IMODE(exported[name]["zip_mode"])==0o400
with zipfile.ZipFile("/tmp/hia-aa912-construct-original-38b4/original.zip") as z:
 contract_raw=z.read("export/run/source/docs/HIA_SELFHOST_CORE_SUPPORT.json");authority_raw=z.read("export/run/source/docs/HIA_NATIVE_SOURCE_AUTHORITY.json")
assert pin(authority_raw)["sha256"]==c["AUTHORITY_SHA256"]
authority=json.loads(authority_raw);assert set(authority["paths"])==set(source) and len(authority["paths"])==1913
native=json.loads(contract_raw)["native_cold_qualification"]
assert len(native["phase_plan_catalog"])==c["EXPECTED_PHASES"]==60 and sum(p["node_count"] for p in native["phase_plan_catalog"])==c["EXPECTED_NODES"]==479890
assert native["qualification_wall_limit_seconds"]==180 and native["cleanup_wall_limit_seconds"]==3
assert native["scheduler"]=={"phase_workers":2,"archive_workers":1,"max_pending_archives":2,"max_unsealed_phases":4}
post=plans["examples/hia_bootstrap/cold_source_bootstrap_plans/build-plan.json"]
assert post["release_format"]=="collection" and len(post["stages"])==1 and sum(r["flags"]==1 for r in post["publications"])==9
assert (P/"observe_native_cold_post.py").read_bytes()==new and (P/".github/workflows/hia-aa912-full-cold-post.yml").read_bytes()==workflow
report={"schema":"hepta.audit.independent-aa912-full-cold-observer-review.v1","status":"GO_FOR_ONE_BOUND_ORIGINAL_FULL_CHAIN","scope":"Static full-source preservation and exact actual-input compatibility only; no native/fullcold execution by this review.","runner":pin(new),"workflow":pin(workflow),"retained_runner":pin(old),"retained_workflow":pin(i["old_workflow"].encode()),"complete_diff_matches":True,"unchanged_top_level_functions":len(a)-1,"changed_function":changed,"changed_function_complete_inverse_matches":True,"execution_validation_finally":pin(block),"execution_validation_finally_identical":True,"workflow_complete_inverse_matches":True,"source_head":c["HEAD"],"source_tree":c["TREE"],"source_count":11239,"source_bytes":704286500,"manifest_commit":c["CUSTODY_COMMIT"],"manifest":pin(manifest_raw),"archive":c["ARTIFACT_PIN"],"archive_members":2037,"archive_expanded_bytes":444750157,"actual_preparation_profiles_checked":True,"actual_source_plans_pinned_to_original_preparation":True,"actual_products":48,"actual_build_stages":7,"actual_build_nodes":4751,"actual_native_source_files":1913,"actual_native_source_bytes":350589660,"actual_cold_phases":60,"actual_cold_nodes":479890,"actual_post_publications":9,"original_native_seconds":180,"original_cleanup_seconds":3,"original_stage_budgets":[list(r) for r in c["STAGES"]],"original_aggregate_observer_seconds":5400,"credentials_removed_before_original_chain_preserved":True,"per_input_and_source_finally_unchanged":True,"native_executed":False,"full_cold_pass_claimed":False,"installed_only_self_rebuild_qualified":False}
out=(json.dumps(report,sort_keys=True,indent=2)+"\n").encode();(R/"RESULT.json").write_bytes(out)
print(json.dumps({"status":report["status"],"report":str(R/"RESULT.json"),**pin(out)},sort_keys=True))
