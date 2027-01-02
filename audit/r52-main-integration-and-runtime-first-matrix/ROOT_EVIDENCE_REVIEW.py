import hashlib, json, pathlib, sys, time
ROOT = pathlib.Path("/tmp/hia-root-r52-a79e-r1")
START = time.monotonic()
EXPECTED = {
 "SOURCE_MAP_ORIGINALS.json": "5b59e6eeee2dba6dde0c5b87b2a692a33ecdd9f0",
 "CORE43_COMPLETE_ORIGINALS.json": "6e77627441eb4d8c222fbceaeddfa389aeee5a67",
 "RUNTIME_COMMON.log": "7dfb83ec3f7b2c3d8758293b2ff7771f670a1460",
 "RUNTIME_COMMON_ORIGINALS.json": "00ebfada6dd37b95461de840c818a840be99cde0",
 "RUNTIME_NATIVE_SELECTION_REVIEW.json": "94f14d3108fd2f3d13a3fe3e23af0b07fd997693",
 "RUNTIME_MAC_CANCEL_ORIGINAL.json": "fbf2b2ee45e72a8f034921e39c35d311f0b03af7",
 "CORE194_ARCHIVE_CUSTODY.json": "997b66c5d64b89c713d4a42abae63153b18c37d8",
 "CORE43_NATIVE_DOWNLOAD_UNKNOWN.json": "9d168801ef81723dce0cba88ee3a767fd75ee276",
 "MAIN_ONLY_SEMANTIC_REVIEW.json": "a405533acb1aea285bcf76829c2b88a66373ca56",
}
def require(condition, message):
 if not condition: raise ValueError(message)
def pin(data):
 return {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest(), "git_blob": hashlib.sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest()}
def read(name): return json.loads((ROOT/name).read_bytes())
raw_pins={}
for name, sha in EXPECTED.items():
 p=pin((ROOT/name).read_bytes())
 require(p["git_blob"]==sha, "original raw mismatch "+name)
 raw_pins[name]=p
def embedded(items, owner):
 seen=set(); out=[]
 for item in items:
  key=(item.get("repository"),item.get("ref"),item["path"])
  require(key not in seen, "duplicate embedded original "+repr(key)); seen.add(key)
  p=pin(item["utf8"].encode("utf-8"))
  for f in ("bytes","sha256","git_blob"):
   if f in item: require(item[f]==p[f], owner+" "+item["path"]+" "+f)
  out.append({"path":item["path"],"repository":item.get("repository"),"ref":item.get("ref"),**p})
 return out
sm=read("SOURCE_MAP_ORIGINALS.json")
sm_pins=embedded(sm["files"],"source map")
require(len(sm_pins)==39,"source map original count")
sm_files={x["path"]:x["utf8"] for x in sm["files"]}
sf=json.loads(sm_files["originals/FINAL.json"])
require(sm["status"]=="PASS" and sf["status"]=="PASS","source map original outcome")
require(sm["seed"]=="37c99dd3fcacce8b047c5881310be387fb480dae","source seed")
require(sm["child"]=="3d38a84b182ff83cc84b3385e6878b2311c7984a","source child")
require(sm["child_tree"]=="f6a508e85ef0c7a5eb75fba1fda602414152a90e","source child tree")
require(sf["related_natural_count"]==144 and sf["cli_source_natural_count"]==28 and sf["proof_source_natural_count"]==24 and sf["source_map_source_natural_count"]==69,"source control counts")
require(sf["source_map_native_discovered_count"]==22 and sf["cli_native_discovered_count"]==41,"native discovery counts")
require(not sf["native_execution_qualified"] and not sf["formal_qualified"] and not sf["release_qualified"],"source-only scope")
require(sf["whole_budget_seconds"]==2040 and sf["elapsed_seconds"]<2040,"original whole budget")
require(sf["closure_failures"]==[] and sf["historical_h4021_status"]=="UNKNOWN","closure and retained unknown")
cs=read("CORE43_COMPLETE_ORIGINALS.json")
cs_pins=embedded(cs["originals"],"Core43")
cf={x["path"]:x["utf8"] for x in cs["originals"]}
run=json.loads(cf["run-original.json"]); jobs=json.loads(cf["jobs-original.json"])["jobs"]
require(run["id"]==53263057690 and run["run_attempt"]==1,"Core43 first run")
require(run["head_sha"]==cs["head"]=="43f93b153cf2342e11b0e041eac1078a9b9d2107","Core43 identity")
require(run["status"]=="completed" and run["conclusion"]=="success","Core43 run outcome")
expected_jobs={164946228759:("native",146),164946228992:("source",79),164946228998:("compiler_object_service",13)}
require({j["id"] for j in jobs}==set(expected_jobs),"Core43 complete jobs")
job_summary=[]
for job in jobs:
 name,count=expected_jobs[job["id"]]
 require(job["name"]==name and job["conclusion"]=="success" and job["status"]=="completed","Core43 job terminal")
 require(len(job["steps"])==count and all(x["status"]=="completed" and x["conclusion"]=="success" for x in job["steps"]),"Core43 complete steps")
 job_summary.append({"id":job["id"],"name":name,"successful_steps":count})
cli=cs["cli69"]
require(len(cli["actual_native_methods"])==41 and len(cli["actual_source_methods"])==28,"CLI method split")
require(len(set(cli["actual_natural_order"]))==69 and cli["all_methods_ok"] and cli["skips_observed"]==0,"CLI actual complete methods")
section=cf["cli69-original.log"]
require(section in cf["native-original.log"],"CLI exact section belongs to full native log")
require("Ran 69 tests in 57.137s" in section and "\n" in section,"CLI original terminal")
for test_id in cli["actual_natural_order"]:
 method=test_id.rsplit(".",1)[1]
 require(method in section,"missing original CLI method "+test_id)
peer=read("RUNTIME_NATIVE_SELECTION_REVIEW.json")
peer_pins=embedded(peer["files"],"native selection")
require(len(peer_pins)==8,"native selection source domain")
common=read("RUNTIME_COMMON_ORIGINALS.json")
require(common["head"]=="b5ef09d2ce8d73d14fdb6d1fb3fc1bcd8424293b" and common["core"]==cs["head"],"common pair")
cj=common["job"]
require(cj["id"]==164973186544 and cj["conclusion"]=="success" and len(cj["steps"])==23,"common steps")
require(all(x["conclusion"]=="success" for x in cj["steps"]),"common full original steps")
require(common["complete_original_log"]==raw_pins["RUNTIME_COMMON.log"],"common full log pin")
require(common["whole_product_matrix_qualified"] is False,"common scope")
cancel=read("RUNTIME_MAC_CANCEL_ORIGINAL.json")
require(cancel["runtime_commit"]==common["head"] and cancel["core_commit"]==common["core"],"cancel pair")
require(cancel["job"]["id"]==164973186698 and cancel["job"]["conclusion"]=="cancelled" and cancel["job"]["steps"] is None,"original cancellation")
unknown=read("CORE43_NATIVE_DOWNLOAD_UNKNOWN.json")
require(unknown["local_materialization_started"] is False and unknown["library_saves"]==0 and unknown["retries"]==0,"unknown untouched")
out={"schema":"hia.r52.root-original-evidence-review.v1","status":"PASS_METADATA_READ_ONLY","raw_files":raw_pins,"embedded_originals":{"source_map":sm_pins,"core43":cs_pins,"native_selection":peer_pins},"original_source_child":sm["child"],"source_only_control_counts":{"related":144,"cli_source":28,"proof_source":24,"source_map_source":69},"Core43_original_run":{"id":run["id"],"attempt":1,"conclusion":"success","jobs":job_summary,"CLI_native":41,"CLI_source":28,"CLI_total":69,"CLI_seconds":57.137},"Runtime_common_original":{"runtime":common["head"],"core":common["core"],"run":common["run"],"job":cj["id"],"steps":23,"conclusion":"success","whole_product_matrix_qualified":False},"native_selection_review_scope":"Full source bytes verified; no future-pair execution or qualification.","Mac_no_default_cancellation":{"job":cancel["job"]["id"],"reason_in_this_original":"not yet read","no_rerun":True},"large_native_download":{"artifact":unknown["artifact_id"],"status":"UNKNOWN","retries":0},"project_executions":0,"test_reruns":0,"native_executions":0,"source_gate_reruns":0,"formal_executions":0,"elapsed_seconds":time.monotonic()-START,"python":sys.version}
(ROOT/"ROOT_EVIDENCE_REVIEW.json").write_text(json.dumps(out,ensure_ascii=False,sort_keys=True,indent=2)+"\n",encoding="utf-8")
print(json.dumps({"status":out["status"],"raw_files":len(raw_pins),"embedded_originals":sum(len(x) for x in out["embedded_originals"].values()),"elapsed_seconds":out["elapsed_seconds"]}))

