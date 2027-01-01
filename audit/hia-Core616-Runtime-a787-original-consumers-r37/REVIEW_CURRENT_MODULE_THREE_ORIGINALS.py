import os,sys,json,hashlib,zipfile,time,urllib.request,traceback
from pathlib import Path
from collections import Counter
START=time.monotonic();DEADLINE=START+300
SPEC=json.loads(sys.stdin.buffer.read(1048576))
ROOT=Path.home()/"HeptaRuntimeTasks"/SPEC["root_name"]
os.umask(0o077);ROOT.mkdir(mode=0o700,parents=True,exist_ok=False)
(ROOT/"INPUT.json").write_text(json.dumps(SPEC,sort_keys=True,indent=2)+"\n")
REPORT={"schema":"hepta.audit.current-module-remote-original-review.v1","metadata_only":True,"product_executions":0,"status":"FAIL","archives":[],"host":{"uid":os.getuid(),"home":str(Path.home()),"python":sys.version},"qualification_inherited":False}
def sha(b):return hashlib.sha256(b).hexdigest()
def check(v,m):
 if time.monotonic()>=DEADLINE:raise TimeoutError("metadata deadline")
 if not v:raise ValueError(m)
def wire(v):return json.dumps(v,sort_keys=True,separators=(",",":"),ensure_ascii=False)
def write(p,v):
 b=(json.dumps(v,sort_keys=True,indent=2)+"\n").encode()
 with p.open("xb") as f:f.write(b)
 return {"path":str(p),"bytes":len(b),"sha256":sha(b)}
def terminal(v):
 check(v["state"]=="succeeded" and v["exit_code"]==0 and v["output_complete"] is True and v["output_durable"] is True and v["timed_out"] is False and v["terminal_publication_confirmed"] is True and v["automatic_retry"] is False and v["cancelled"] is False,"original terminal state")
 check(all(x is False for x in v["log_truncated"].values()) and all(x is True for x in v["log_synced"].values()) and all(x is None for x in v["log_errors"].values()),"original full durable logs")
WORKER_STATUSES={"hepta.audit.current-v9-module-installed-worker-local.v1":"ACTUAL_INSTALLED_CURRENT_V9_MODULE_WORKER_TOOL_PATH_PASS","hepta.audit.current-v9-module-native-core-installed-worker-local.v1":"ACTUAL_INSTALLED_CURRENT_V9_MODULE_NATIVE_CORE_WORKER_TOOL_PATH_PASS","hepta.audit.current-v9-generation-installed-worker-local.v1":"ACTUAL_INSTALLED_CURRENT_V9_GENERATION_WORKER_TOOL_PATH_PASS","hepta.audit.current-v9-generation-native-core-installed-worker-local.v1":"ACTUAL_INSTALLED_CURRENT_V9_GENERATION_NATIVE_CORE_WORKER_TOOL_PATH_PASS","hepta.audit.current-v9-generation-native-json-core-installed-worker-local.v1":"ACTUAL_INSTALLED_CURRENT_V9_GENERATION_NATIVE_JSON_CORE_WORKER_TOOL_PATH_PASS"}
def review(z,folder):
 names=set(z.namelist());pins={};counts=Counter();out={"status":"INCOMPLETE","counts":{},"source_bookends":[],"generation_stages":[],"worker_profiles":[],"mcp_profiles":[]}
 def read(n):
  b=z.read(n);pins[n]={"bytes":len(b),"sha256":sha(b)};return b
 def load(n):return json.loads(read(n))
 def owner(e,p,rc,seconds):
  b=read(p);o=json.loads(b)
  check(all(e.get(k)==v for k,v in o.items()),"original owner projection "+p)
  if "receipt_sha256" in e:check(e["receipt_sha256"]==sha(b),"owner receipt identity")
  check(o["request_sha256"]==sha(read(p+".request.json")),"owner request identity")
  check(o["returncode"]==rc and o["qualification_seconds"]==seconds and o["cleanup_seconds"]==3,"owner original status/budget")
  check(o["implementation_sha256"]=="415fc329ce3feae64dc6d3dc10aa1863a992d7b6ac1e83bc0df6a4fbaf72ceea" and o["timed_out"] is False and o["exit_observed_before_deadline"] is True and o["event_overflow"] is False,"owner implementation/exit")
  c=o["cleanup"];check(c["complete"] is True and c["observed_echild"] is True and c["leader_reaped"] is True and c["remaining_direct_children"]==[] and c["errors"]==[] and c["deadline_exceeded"] is False,"owner cleanup")
  counts["owner_receipts"]+=1
 def native(f,row):
  check(type(row["native_started_ns"]) is int and type(row["native_finished_ns"]) is int and row["native_finished_ns"]>=row["native_started_ns"],"native interval")
  for k in ("guards_unchanged","source_unchanged","actual_backings_disjoint"):check(row.get(k) is True,"native guard "+k)
  for k in ("Core_result_zero_extended_u32","full_RAX_zero_extended_u32","slots_unchanged","RX_bytes_unchanged"):
   if k in row:check(row[k] is True,"native ABI "+k)
  if "C_status" in row:check(row["C_status"]==0,"native C status")
  payload={}
  for k in ("output","workspace"):
   if k+"_storage" not in row:continue
   b=read(f+"/"+row[k+"_storage"]);check(b[:16]==b"\xa7"*16 and b[-16:]==b"\x7a"*16,"physical retained guards")
   check(len(b)==row[k+"_identity"]["size"] and sha(b[16:-16])==row[k+"_sha256"],"full backing identity")
   payload[k]=b[16:-16];counts["guarded_backings"]+=1
  n=f+"/invoke-"+row.get("name","")+".observation.json"
  if n in names:check(load(n)==row,"original invocation observation")
  counts["native_observations"]+=1;return payload
 core=SPEC["core"];runtime=SPEC["runtime"]
 check(read("hepta-source.txt").decode().splitlines()[:2]==[core["head"],core["tree"]],"Core original commit/tree")
 check(read("runtime-source.txt").decode().splitlines()[:2]==[runtime["head"],runtime["tree"]],"Runtime original commit/tree")
 for n in sorted(names):
  if n.endswith("/source-before.json"):
   a=n[:-len("source-before.json")]+"source-after.json"
   if a in names:check(read(n)==read(a),"complete source bookends "+n);out["source_bookends"].append({"before":n,"after":a,"sha256":sha(read(n))})
 if "generation-run/report.json" in names:
  g=load("generation-run/report.json");r=load("generation-run/result.json");inp=sha(read("generation-run/inputs.json"))
  check(len(g["plan"])==len(g["stages"])==19 and g["completed_native_calls"]==r["completed_native_calls"]==175 and g["completed_transitions"]==r["completed_transitions"]==3,"full M0-M3 domain")
  check(r["report_sha256"]==sha(read("generation-run/report.json")) and g["inputs_sha256"]==inp,"generation input/output")
  owner(r["owner"],"generation-run/controller-owner.json",0,180);seen=set()
  for sp,st in zip(g["plan"],g["stages"]):
   f="generation-run/"+sp["stage"];a=load(f+"/admission.json");interrupt=sp["kind"]=="interruption";np=f+("/interrupted-call.json" if interrupt else "/native-result.json");n=load(np)
   check(st["stage"]==sp["stage"] and st["native_calls"]==sp["native_calls"]==len(n["observations"]) and st["native_calls_reconciled"] is True,"actual stage domain")
   check(all(d in seen for d in sp["dependencies"]) and (sp["predecessor"] is None or sp["predecessor"] in seen),"actual stage dependencies")
   check(sha(read(f+"/admission.json"))==st["admission_sha256"] and sha(read(np))==a["native_sha256"] and a["inputs_sha256"]==inp,"stage complete admission identity")
   check(a["owner"]==st["owner"] and n["request_sha256"]==a["request_sha256"]==sha(read(f+"/request.json")),"stage owner/request")
   owner(st["owner"],f+"/owner.json",-15 if interrupt else 0,20)
   if interrupt:check(n["product_admitted"] is False and f+"/compiler.image.bin" not in names and f+"/native-result.json" not in names and st["status"]=="INTERRUPTION_OBSERVED_NOT_ADMITTED","expected interruption did not publish")
   else:check(n["source_unchanged"] is True and st["status"]=="ADMITTED","admitted stage original")
   obs={row.get("name",str(i)):(row,native(f,row)) for i,row in enumerate(n["observations"])}
   check("pairs" in st or sp["kind"]=="modules","classic paired domain")
   for pair in st.get("pairs",[]):
    left,lb=obs[pair["case"]+"-candidate"];right,rb=obs[pair["case"]+"-reference"]
    check(lb==rb and left["core_u32"]==right["core_u32"]==pair["core_u32"],"whole candidate/reference buffers")
    check(sha(lb["output"])==pair["output_sha256"] and sha(lb["workspace"])==pair["workspace_sha256"],"paired original payload SHA")
   for name,pin in st["artifacts"].items():
    b=read(f+"/"+name);check(len(b)==pin["bytes"] and sha(b)==pin["sha256"],"actual admitted product")
   seen.add(sp["stage"]);out["generation_stages"].append({"stage":sp["stage"],"native_calls":len(n["observations"]),"status":st["status"],"predecessor":sp["predecessor"]})
  for i in range(4):
   v=load("generation-run/generation-"+str(i)+".json");check(v["generation"]==i and v["inputs_sha256"]==inp and v["stages"]==[s for s,p in zip(g["stages"],g["plan"]) if p["generation"]==i],"complete M generation record")
 for f,nativefile,rc,publish in [("generation-interruption","interrupted-installation.json",-15,False),("generation-build","native-result.json",0,True)]:
  if f+"/installation-result.json" not in names:continue
  b=load(f+"/installation-result.json");n=load(f+"/native/"+nativefile);check(b["installation_native_calls_reconciled"]==len(n["observations"])==n["completed_native_calls"]==16 and b["original_generation_native_calls_reconciled"]==175 and b["original_guarded_storage_reconciled_after_ECHILD"] is True,"16 original interrupted/recovery calls")
  check(b["manifest_published"] is publish and b["controlled_interrupt_requested"] is (not publish) and n["request_sha256"]==sha(read(f+"/native/request.json")),"controlled publication boundary")
  owner(b["owner"],f+"/native/owner.json",rc,20);obs={row["name"]:(row,native(f+"/native",row)) for row in n["observations"]}
  for p in n["result"]["bridge_pairs"]:
   a,ap=obs["slot-"+p["case"]];c,cp=obs["bridge-"+p["case"]];check(ap==cp and a["core_u32"]==c["core_u32"]==p["core_u32"],"actual bridge/slot payload identity")

 for rp in sorted(n for n in names if n.endswith("-worker/report.json")):
  p=rp[:-len("/report.json")];w=load(rp);actual=[]
  check(w["schema"] in WORKER_STATUSES and w["status"]==WORKER_STATUSES[w["schema"]] and w["harness_sha256"]==SPEC["worker_harness_sha256"] and all(v is True for v in w["checks"].values()),"ordinary Worker original complete checks")
  for call in w["worker_calls"]:
   f=p+"/"+call["directory"];owner(call["owner"],f+"/owner.json",0,45)
   rawin=read(f+"/stdin.bin");rawout=read(f+"/stdout.raw");rawerr=read(f+"/stderr.raw")
   check(sha(rawin)==call["stdin_sha256"] and sha(rawout)==call["stdout_sha256"] and sha(rawerr)==call["stderr_sha256"],"ordinary Worker complete raw streams")
   response=json.loads(rawout)
   if call["name"]!="installation-manifest":
    request=json.loads(rawin);body={k:v for k,v in request.items() if k!="request_sha256"}
    check(response["complete"] is True and response["request_sha256"]==request["request_sha256"]==sha(wire(body).encode()),"actual ordinary request envelope/body identity")
    check(response["tool"]==request["tool"] and response["profile_sha256"]==request["profile_sha256"]==sha(wire(w["local_observer_profile"]).encode()),"actual ordinary tool/profile identity")
    check(all(response[k]==v for k,v in w["installation"].items()),"ordinary complete installation identity")
    actual.append(wire({"tool":response["tool"],"response":response["response"]}))
  wanted=Counter(wire({"tool":x["tool"],"response":x["response"]}) for x in w["tool_calls"])
  check(not (wanted-Counter(actual)),"ordinary report responses must all occur in actual output")
  cc=w["complete_compiler"];obj=read(p+"/complete-compiler.o")
  check(len(obj)==cc["object_bytes"] and sha(obj)==cc["object_sha256"] and cc["native_target_executions"]==0,"actual complete compiler object-only output")
  check(cc["functions"]==126 and cc["blocks"]==1520 and cc["operations"]==8057 and cc["all_original_function_bodies_retained"] is True,"complete original compiler domain")
  check(cc["borrowed_export_refusal"]["status"]=="rejected" and cc["borrowed_export_refusal"]["error"]["code"]=="E_HIA_TYPE" and cc["compiler_entry_f0_exported"] is False,"actual borrowed public ABI refusal")
  out["worker_profiles"].append({"path":p,"worker_calls":len(w["worker_calls"]),"tool_calls":len(w["tool_calls"]),"installation":w["installation"],"complete_object":pins[p+"/complete-compiler.o"],"full_compiler_native_execution":False})

 for rp in sorted(n for n in names if n.endswith("-mcp/report.json")):
  p=rp[:-len("/report.json")];m=load(rp)
  check(m["status"]=="PASS" and m["cleanup_errors"]==[] and all(v is True for v in m["checks"].values()),"MCP original final checks")
  expected={"hepta":{"commit":core["head"],"tree":core["tree"]},"runtime":{"commit":runtime["head"],"tree":runtime["tree"]}}
  check(m["sources"]==m["sources_after"]==expected and m["catalog_and_complete_sources_finally_unchanged"] is True,"actual full source final identity")
  wp=p[:-len("-mcp")]+"-worker";w=load(wp+"/report.json")
  check(m["client_sha256"]==SPEC["mcp_qualifier_sha256"] and m["reused_runtime_fixture_sha256"]==SPEC["runtime_helper_sha256"],"exact actual qualifier/helper source")
  check(m["installation"]==w["installation"],"ordinary Worker and MCP same complete installation")
  rows=[json.loads(x) for x in read(p+"/calls.jsonl").splitlines()]
  intents=[x for x in rows if x["phase"]=="intent"];responses=[x for x in rows if x["phase"]=="response"]
  check(len(intents)==len(responses)==len(m["calls"]),"all public original calls paired")
  check([x["sequence"] for x in intents]==list(range(1,len(intents)+1)) and [x["sequence"] for x in responses]==list(range(1,len(responses)+1)),"public sequence full unique domain")
  for a,b,c in zip(intents,responses,m["calls"]):
   check(a["tool"]==b["tool"]==c["tool"] and a["arguments"]==b["arguments"]==c["arguments"],"public call original input identity")
   check({k:v for k,v in b.items() if k not in ("phase","sequence")}==c,"complete public response original")
  pending=None;api_statuses=[];api_reads=[];api_counts=Counter()
  for row in rows:
   if row["phase"]=="owner_intent":
    check(pending is None,"one original owner API intent");pending=row
   elif row["phase"]=="owner_response":
    check(pending is not None and pending["tool"]==row["tool"],"owner API response matches original intent")
    result=row["result"];check(result.get("isError") is False,"owner API original non-error response")
    texts=[x["text"] for x in result["content"] if x.get("type")=="text"]
    check(len(texts)==1,"one original owner API JSON payload");value=json.loads(texts[0])
    api_counts[row["tool"]]+=1
    if row["tool"]=="process_status":
     check(value["job_id"]==pending["arguments"]["job_id"],"owner API exact requested job");api_statuses.append(value)
    if row["tool"]=="process_read":
     check(value["job_id"]==pending["arguments"]["job_id"],"original API read job");api_reads.append((pending["arguments"],value))
    pending=None
  check(pending is None,"all original owner API intents completed")
  statuses=m["original_controller_terminal_jobs"]+m["final_owned_jobs"]
  for st in statuses:
   terminal(st);check(st in api_statuses,"each complete terminal is retained original API payload")

  captures={}
  for label,entry in m["owner_observations"].items():
   jid=entry["owner"]["id"];check(entry["status"]["job_id"]==entry["capture"]["job_id"]==jid,"one physical owner identity")
   terminal(entry["status"]);check(entry["status"] in api_statuses,"captured Worker status from actual API")
   f=p+"/owner-"+label+"/"+jid
   capture=load(f+".json");check(capture==entry["capture"],"full retained capture metadata")
   outputs={}
   for stream in ("stdout","stderr"):
    b=read(f+"."+stream);meta=capture["streams"][stream]
    check(len(b)==meta["retained_bytes"] and sha(b)==meta["sha256"] and meta["observation"]["eof"] is True and meta["observation"]["size"]==meta["observation"]["next_offset"]==len(b),"full original captured Worker "+stream)
    outputs[stream]=b
   check(json.loads(outputs["stdout"])==entry["worker"] and entry["worker"]["complete"] is True,"actual Worker JSON receipt")
   check(all(entry["worker"][k]==v for k,v in m["installation"].items()),"captured Worker exact installation")
   captures[label]=outputs["stdout"]
  for label in ("word","complete"):
   original=m["owner_observations"][label+"-emission-original"]
   restart=m["owner_observations"][label+"-emission-controller-restart"]
   fresh=m["owner_observations"][label+"-emission-fresh-worker"]
   check(original["owner"]["id"]==restart["owner"]["id"] and fresh["owner"]["id"]!=original["owner"]["id"],"controller replay vs actual fresh owner")
   check(captures[label+"-emission-original"]==captures[label+"-emission-controller-restart"]==captures[label+"-emission-fresh-worker"],"complete original receipt bytes unchanged across replays")
  for label,subject in m["subjects"].items():
   raw=read(p+"/inputs/"+label+".json");obj=read(p+"/"+label+".o")
   check(len(raw)==subject["canonical_core_bytes"] and sha(raw)==subject["canonical_core_sha256"],"actual MCP complete input")
   check(len(obj)==subject["object_bytes"] and sha(obj)==subject["object_sha256"] and subject["generated_object_invocations"]==0,"actual MCP full object")
   ordinary=read(wp+("/complete-compiler.o" if label=="complete" else "/candidate.o"))
   check(obj==ordinary,"ordinary Worker and actual MCP emitted identical whole object")
   check(subject["expected_object"]=={"bytes":len(obj),"sha256":sha(obj)} and subject["build_receipt"]["object_sha256"]==sha(obj),"original expected object/receipt exact identity")
  for n in sorted(x for x in names if x.startswith(p+"/closed-worker-state/artifacts/") and not x.endswith("/")):
   check(sha(read(n))==n.rsplit("/",1)[1],"full closed retained state artifact SHA")

  for label,entry in m["owner_observations"].items():
   jid=entry["owner"]["id"]
   for stream in ("stdout","stderr"):
    full=read(p+"/owner-"+label+"/"+jid+"."+stream);intervals=set()
    for arguments,value in api_reads:
     if value["job_id"]!=jid:continue
     v=value[stream];chunk=bytes.fromhex(v["bytes_hex"]);off=v["offset"]
     check(off==arguments[stream+"_offset"] and v["next_offset"]==off+len(chunk) and v["size"]==len(full),"actual API lossless cursor")
     check(full[off:off+len(chunk)]==chunk and (not v["eof"] or v["next_offset"]==len(full)),"captured bytes equal original owner API read")
     intervals.add((off,off+len(chunk)))
    end=0
    for start,finish in sorted(intervals):
     check(start<=end,"complete API captured interval coverage");end=max(end,finish)
    check(end==len(full) and intervals,"all retained Worker bytes from original read API")
  for label,e in m.get("generation_selection_refusals",{}).items():
   candidates=[p+"/"+base+label+".owner.json" for base in ("generation-refusal-","generation-core-refusal-","generation-json-core-refusal-")]
   found=[x for x in candidates if x in names];check(len(found)==1,"original exact mixed-selection refusal owner")
   owner(e["owner"],found[0],2,45);stem=found[0][:-len(".owner.json")]
   stdout=read(stem+".stdout.raw");stderr=read(stem+".stderr.raw")
   check(stdout==b"" and stderr.startswith(e["expected_reason"].encode()) and sha(stdout)==e["stdout_sha256"] and sha(stderr)==e["stderr_sha256"] and e["mcp_call"] is False and e["admission_succeeded"] is False,"original rc2 negative boundary")

  protocol_counts=[]
  for session in m["transport_sessions"]:
   check(type(session["pid"]) is int and session["returncode"]==0 and type(session["stderr"]) is str,"actual Rust transport normal exit: "+repr({"pid":session["pid"],"returncode":session["returncode"]}))
   protocol=session["protocol"];check(protocol and type(session["initialize"]["serverInfo"]) is dict,"actual MCP initialize")
   for rec in protocol:
    request,response=rec["request"],rec["response"]
    check(request["jsonrpc"]==response["jsonrpc"]=="2.0" and request["id"]==response["id"],"full original Rust JSON-RPC identity")
   first=protocol[0]
   check(first["request"]["method"]=="initialize" and first["response"]["result"]==session["initialize"],"original actual initialize response")
   protocol_counts.append(len(protocol))
  check(len(m["transport_sessions"])==3 and len({x["pid"] for x in m["transport_sessions"]})==3,"three separate actual Rust controller processes")
  gs=m.get("generation_selection")
  if gs is not None:
   g=gs["generation"]
   check(g["head"]==core["head"] and g["tree"]==core["tree"] and g["generation"]==3 and g["native_calls"]==175,"selected exact M3 origin")
   for key,path in [("inputs_sha256","generation-run/inputs.json"),("report_sha256","generation-run/report.json"),("result_sha256","generation-run/result.json")]:
    check(g[key]==sha(read(path)),"selected M3 full original relation "+key)
   manifests=[n for n in names if n.endswith("manifest.json") and sha(read(n))==gs["manifest_sha256"]]
   check(bool(manifests),"selected M3 manifest full bytes actually retained")

  check(m["scope"]["generated_object_invocations"]==0 and m["scope"]["object_only"] is True and m["scope"]["development_only"] is True and m["scope"]["full_cold_qualification_passed"] is False,"original limited MCP scope")
  out["mcp_profiles"].append({"path":p,"public_calls":len(m["calls"]),"owner_api_calls":dict(api_counts),"terminal_observations":len(statuses),"captured_owners":len(captures),"transport_protocol_records":protocol_counts,"transport_stderr_original_utf8":[x["stderr"] for x in m["transport_sessions"]],"transport_pids":[x["pid"] for x in m["transport_sessions"]],"installation":m["installation"],"runtime_binary_sha256_recorded":m["runtime_binary_sha256"],"scope":m["scope"],"subjects":{label:{"object_bytes":v["object_bytes"],"object_sha256":v["object_sha256"],"canonical_core_sha256":v["canonical_core_sha256"],"generated_object_invocations":v["generated_object_invocations"]} for label,v in m["subjects"].items()}})
 out["status"]="PASS";out["counts"]=dict(counts);out["read_original_members"]=len(pins)
 out["read_member_pins"]=write(folder/"REVIEWED_MEMBERS.json",pins)
 return out

import stat
def version(s):return ":".join(map(str,(s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns)))
def native9(s):return (s.st_dev,s.st_ino,s.st_mode,s.st_nlink,s.st_uid,s.st_gid,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
def stream_sha(f):
 h=hashlib.sha256();f.seek(0)
 while True:
  b=f.read(1048576)
  if not b:break
  check(True,"archive read deadline");h.update(b)
 return h.hexdigest()
try:
 script=SPEC["runner_source"].encode();check(sha(script)==SPEC["runner_sha256"],"review complete source")
 (ROOT/"RUN.py").write_bytes(script)
 for spec in SPEC["archives"]:
  item={"artifact_id":spec["artifact_id"],"job_id":spec["job_id"],"lane":spec["lane"],"path":spec["path"],"status":"FAIL"};REPORT["archives"].append(item)
  folder=ROOT/spec["lane"];folder.mkdir(mode=0o700)
  try:
   path=Path(spec["path"]);initial=path.lstat()
   check(stat.S_ISREG(initial.st_mode) and initial.st_nlink==1 and initial.st_size==spec["bytes"] and version(initial)==spec["version"],"fresh archive complete physical identity")
   with path.open("rb") as f:
    check(native9(os.fstat(f.fileno()))==native9(initial),"same opened original file")
    check(stream_sha(f)==spec["sha256"],"complete original ZIP SHA before review")
    try:
     with zipfile.ZipFile(f) as z:item["review"]=review(z,folder)
    finally:
     check(stream_sha(f)==spec["sha256"] and native9(os.fstat(f.fileno()))==native9(initial) and native9(path.lstat())==native9(initial),"complete original ZIP SHA/native finally")
   item["status"]="PASS"
  except BaseException as e:
   item["error"]={"type":type(e).__name__,"message":str(e),"traceback":traceback.format_exc()}
  item["elapsed_seconds"]=time.monotonic()-START
 REPORT["status"]="PASS" if all(x["status"]=="PASS" for x in REPORT["archives"]) else "FAIL"
except BaseException as e:
 REPORT["error"]={"type":type(e).__name__,"message":str(e),"traceback":traceback.format_exc()}
REPORT["elapsed_seconds"]=time.monotonic()-START
if time.monotonic()>=DEADLINE:REPORT["status"]="FAIL";REPORT["final_deadline_exceeded"]=True
pin=write(ROOT/"REPORT.json",REPORT)
final={"status":REPORT["status"],"report":pin,"metadata_only":True,"product_executions":0,"elapsed_seconds":time.monotonic()-START}
write(ROOT/"FINAL.json",final);print(json.dumps(final,sort_keys=True),flush=True)
if time.monotonic()>=DEADLINE:
 write(ROOT/"LATE_RETURN.json",{"status":"FAIL","reason":"final publication deadline"});raise SystemExit(1)
raise SystemExit(0 if REPORT["status"]=="PASS" else 1)
