import hashlib,json,time,zipfile
from pathlib import Path
START=time.monotonic();ROOT=Path(__file__).resolve().parent;Z=ROOT/"ORIGINALS.zip"
CORE="69ba20ce81f3145cccdcd785db3cbc18cae9a64c";RT="775fe613f04bc41fe3371b70491508762ef4993c"
def need(v,m):
 if not v:raise ValueError(m)
def sha(b):return hashlib.sha256(b).hexdigest()
def git(b):return hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
def pin(b):return {"bytes":len(b),"sha256":sha(b),"git_blob":git(b)}
def unique(pairs):
 d={}
 for k,v in pairs:
  need(k not in d,"duplicate JSON key "+k);d[k]=v
 return d
def doc(b):return json.loads(b,object_pairs_hook=unique)
def native(p):
 s=p.stat();return {k:getattr(s,k) for k in ("st_dev","st_ino","st_mode","st_nlink","st_uid","st_gid","st_size","st_mtime_ns","st_ctime_ns")}
before=native(Z);h=hashlib.sha256()
with Z.open("rb") as f:
 for b in iter(lambda:f.read(1048576),b""):h.update(b)
need(before["st_size"]==168265972 and h.hexdigest()=="4a80d140076b1dc66659850fb502595bd597413ae097e23e0dadff368bb0370a","whole GitHub artifact identity")
base=doc(Path("/tmp/hia-core69-582306-generation-success-a79e-r1/originals/source-pair-generation/CORE_BEFORE.json").read_bytes())
members=[];lookup={};selected={};images=[]
with zipfile.ZipFile(Z) as z:
 infos=z.infolist();need(len(infos)==10072 and len(set(x.filename for x in infos))==10072,"complete 10072 original members")
 for i in infos:
  n=i.filename;need(not n.startswith("/") and ".." not in Path(n).parts and not i.is_dir(),"safe original file name")
  h=hashlib.sha256();count=0
  with z.open(i) as f:
   for b in iter(lambda:f.read(1048576),b""):h.update(b);count+=len(b)
  need(count==i.file_size,"full ZIP member read")
  row={"path":n,"bytes":count,"sha256":h.hexdigest(),"crc32":i.CRC,"zip_external_mode":i.external_attr>>16};members.append(row);lookup[n]=row
 need(sum(x["bytes"] for x in members)==673957317,"full expanded original bytes")
 def read(n):
  b=z.read(n);need(len(b)==lookup[n]["bytes"] and sha(b)==lookup[n]["sha256"],"selected original bytes "+n);selected[n]=pin(b);return b
 stage=doc(read("hia-common-stage/stage-outcomes.json"));selection=doc(read("hia-common-stage/source-pair-selection.json"))
 need(stage["status"]=="PASS" and stage["hepta_source"]==CORE and stage["runtime_source"]==RT,"exact current source tuple")
 need(set(stage["original_stage_outcomes"].values())=={"success"} and set(stage["typed_stage_outcomes"].values())=={"success"},"all original stage results")
 need(not stage["production_activated"] and not stage["whole_worker_native"] and not stage["typed_target_execution_requested"],"original qualification boundaries")
 need(selection["hepta_source_sha"]==selection["manifest_hepta_source_sha"]==CORE and selection["default_source_pair_selected"] and not selection["qualification_inherited"],"same tracked source pair")
 for name,value in (("hepta-commit.txt",CORE),("runtime-commit.txt",RT),("hepta-tree.txt","33398686d46206fbc5cc370a81c83d6d8c8acfc0"),("runtime-tree.txt","e679f68dceeaafaeb521198e8e3fa5a966297d2f")):
  need(read("hia-common-stage/"+name).decode().strip()==value,"actual workflow identity "+name)
 cb=read("hia-common-cold.json");c=doc(cb);qb=read("hia-common-cold.cold/qualification.json");q=doc(qb)
 need(c["status"]=="COLD_SELFHOST_REPLAY_PASS" and c["returncode"]==0 and all(v is True for v in c["checks"].values()),"cold natural pass")
 need(c["qualification_wall_limit_seconds"]==180 and c["cleanup_wall_limit_seconds"]==3 and c["wall_elapsed_ns"]<183*10**9,"unchanged cold budget")
 need(sha(qb)==c["nested_report_sha256"] and q["status"]=="SELF_HOSTED_FIXED_CORE_PASS" and len(q["checks"])==5157 and all(v is True for v in q["checks"].values()),"same nested5157 checks")
 need(len(c["source_manifest"])==2915,"complete exported source domain")
 for name,digest in c["source_manifest"].items():
  need(name in base and base[name]["sha256"]==digest,"fixed Core69 exported source "+name)
  entry="hia-common-cold.cold/source/"+name;need(entry in lookup and lookup[entry]["sha256"]==digest and lookup[entry]["bytes"]==base[name]["bytes"],"actual archived exported source "+name)
 owner_raw=read("hia-common-cold.cold/process-owner.json");owner=doc(owner_raw);request_raw=read("hia-common-cold.cold/process-owner.json.request.json");request=doc(request_raw)
 need(sha(owner_raw)==c["process_owner"]["receipt_sha256"] and sha(request_raw)==owner["request_sha256"],"original cold owner/request binding")
 need(owner["returncode"]==0 and not owner["timed_out"] and owner["exit_observed_before_deadline"] and owner["cleanup"]["observed_echild"] and owner["cleanup"]["complete"] and owner["cleanup"]["errors"]==[],"cold actual owner terminal/cleanup")
 need(owner["qualification_seconds"]==180 and owner["cleanup_seconds"]==3,"original owner limits")
 for group in ("generations","modified_generations"):
  for r in q[group]:
   n="hia-common-cold.cold/qualification.evidence/"+Path(r["produced_image"]).name
   need(n in lookup and lookup[n]["sha256"]==r["produced_sha256"] and lookup[n]["bytes"]==r["produced_bytes"],"actual produced image "+r["case"])
   need(r["status"]=="returned" and type(r["abi_status"]) is int and r["abi_status"]==0 and r["forbidden_compiler_modules_loaded"]==[],"actual successor ABI/loader "+r["case"])
   images.append({"case":r["case"],"path":n,"bytes":lookup[n]["bytes"],"input_image_sha256":r["image_sha256"],"produced_sha256":r["produced_sha256"]})
 need([r["produced_sha256"] for r in q["generations"]]==c["generation_sha256"] and len(set(c["generation_sha256"]))==1,"B1=B2=B3 actual image bytes")
 mg=c["modified_generation_sha256"];need([r["produced_sha256"] for r in q["modified_generations"]]==mg and mg[0]!=mg[1]==mg[2],"M1 differs and M2=M3")
 lb=read("hia-common-language.json");lang=doc(lb);assertions=doc(read("hia-common-language.assertions.json"))
 need(lang["status"]=="SELFHOST_LANGUAGE_COVERAGE_PASS" and lang["counts"]["checks_total"]==lang["counts"]["checks_passed"]==1330 and len(lang["checks"])==1330 and all(v is True for v in lang["checks"].values()),"1330 actual language witnesses")
 need(assertions["passed"] and assertions["tests_run"]==10 and assertions["failures"]==assertions["errors"]==assertions["skipped"]==[] and assertions["report_sha256"]==sha(lb),"ten original native assertions")
 need(not assertions["additional_native_execution"],"assertions read same original native outcomes")
 nb=read("hia-common-native/report.json");nr=doc(nb)
 need(nr["status"]=="PASS" and nr["cleanup_errors"]==[] and len(nr["checks"])==15 and all(v is True for v in nr["checks"].values()),"actual native/MCP15 checks")
 need(nr["sources"]==nr["sources_after"]=={"hepta":{"commit":CORE,"tree":"33398686d46206fbc5cc370a81c83d6d8c8acfc0"},"runtime":{"commit":RT,"tree":"e679f68dceeaafaeb521198e8e3fa5a966297d2f"}},"native exact source bookends")
 need(nr["cold_report_sha256"]==sha(cb) and nr["cold_source_binding"]["nested_report_sha256"]==sha(qb) and nr["cold_source_binding"]["compiler_sha256"]==c["generation_sha256"][-1],"same cold native consumer")
 need(nr["cold_source_binding"]["support_contract_sha256"]==base["docs/HIA_SELFHOST_CORE_SUPPORT.json"]["sha256"],"same formal support contract source")
 need(not nr["original_github_qualification_inherited"] and not nr["scope"]["production_deployed"] and not nr["scope"]["whole_worker_native"],"new ordinary consumer and explicit host responsibilities")
 all_pairs=0;tool_calls=0;session_rows=[]
 for idx,s in enumerate(nr["transport_sessions"]):
  ids=[]
  for pair in s["protocol"]:
   rq,rp=pair["request"],pair["response"]
   need(rq["jsonrpc"]==rp["jsonrpc"]=="2.0" and rq["id"]==rp["id"],"actual JSON-RPC request/response binding")
   ids.append(rq["id"]);all_pairs+=1;tool_calls+=rq["method"]=="tools/call"
  need(len(ids)==len(set(ids)),"unique original session request ids")
  session_rows.append({"session":idx,"pairs":len(ids),"tool_calls":sum(p["request"]["method"]=="tools/call" for p in s["protocol"]),"stderr_bytes":len(s["stderr"].encode())})
 need(len(session_rows)==6 and len(nr["calls"])==39,"complete original transport/domain records")
 runtime_pin=read("hia-common-stage/runtime-binary.sha256").decode().split()[0];need(runtime_pin==nr["runtime_binary_sha256"],"reported actually invoked Runtime binary binding")
after=native(Z);need(before==after,"original archive exact native9 unchanged through read")
index={"schema":"hepta.audit.common775-complete-original-members.v1","artifact":18429325037,"run":53205142370,"job":164761093768,"artifact_bytes":168265972,"artifact_sha256":"4a80d140076b1dc66659850fb502595bd597413ae097e23e0dadff368bb0370a","members":members}
index_raw=(json.dumps(index,sort_keys=True,indent=2)+"\n").encode();(ROOT/"COMMON_MEMBERS.json").write_bytes(index_raw)
out={"schema":"hepta.audit.root-common-Core69-Runtime775-originals.v1","status":"PASS_COMPLETE_ORIGINAL_ARCHIVE_AND_REPORTED_GATES","reader_product_executions":0,"reader_subprocesses":0,"source_pair":{"core":CORE,"runtime":RT},"artifact":{"id":18429325037,"run":53205142370,"job":164761093768,"bytes":168265972,"sha256":"4a80d140076b1dc66659850fb502595bd597413ae097e23e0dadff368bb0370a","files":10072,"expanded_bytes":673957317,"all_original_CRC_and_SHA256":True,"index":pin(index_raw),"unchanged_exact_archive_native9":True},"source_export":{"actual_original_files":2915,"every_archived_byte_digest_and_size_matches_original_Core69":True,"whole_Core_files":7453,"full_Core_bytes_inside_this_archive_claimed":False},"cold":{"checks":len(c["checks"]),"nested_checks":5157,"wall_seconds":c["wall_elapsed_ns"]/1e9,"owner_seconds":180,"cleanup_seconds":3,"observed_ECHILD":True,"historical_descendant_inventory_complete":owner["historical_descendant_inventory_complete"],"images":images,"B1_B2_B3_equal":True,"M1_different_M2_M3_equal":True,"compiler_correctness_formally_proved":False},"language":{"checks":1330,"original_assertions":10,"counts":lang["counts"],"all_input_equivalence_proved":False},"native_consumer":{"checks":15,"whole_seconds":int(nr["elapsed_ns"])/1e9,"reported_domain_calls":39,"actual_sessions":6,"actual_JSON_RPC_pairs":all_pairs,"actual_tools_call_requests":tool_calls,"sessions":session_rows,"runtime_binary_sha256":runtime_pin,"runtime_binary_bytes_in_this_archive_verified":False,"scope":nr["scope"]},"stage_outcomes":stage,"selected_complete_originals":selected,"native9_handling":"Unchanged original integer identities parsed and compared exactly by Python; no JS rounded identity used.","reader_seconds":time.monotonic()-START}
(ROOT/"ROOT_COMMON_REVIEW.json").write_text(json.dumps(out,sort_keys=True,indent=2)+"\n")
print(json.dumps({"status":out["status"],"members":10072,"exported_source_files":2915,"cold_checks":5157,"language_checks":1330,"native_assertions":10,"actual_MCP_sessions":6,"actual_JSON_RPC_pairs":all_pairs,"reader_seconds":out["reader_seconds"]},sort_keys=True))
