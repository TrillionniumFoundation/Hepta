import ast,hashlib,json,re,time
from pathlib import Path
ROOT=Path(__file__).resolve().parent;P=Path("/tmp/hia-runtime775-macos-original-lanes-a79e-r1");START=time.monotonic()
def need(v,m):
 if not v:raise ValueError(m)
def sha(b):return hashlib.sha256(b).hexdigest()
def git(b,kind=b"blob"):return hashlib.sha1(kind+b" "+str(len(b)).encode()+b"\0"+b).hexdigest()
def pin(b):return {"bytes":len(b),"sha256":sha(b),"git_blob":git(b)}
def unique(pairs):
 d={}
 for k,v in pairs:
  need(k not in d,"duplicate JSON key "+k);d[k]=v
 return d
def doc(b):return json.loads(b,object_pairs_hook=unique)
def check(b,p,label):need(all(pin(b)[k]==p[k] for k in ("bytes","sha256","git_blob")),"complete original "+label)
def check_ref(b,p,label):need(len(b)==p["bytes"] and sha(b)==p["sha256"],label)
def body(r):
 if r.get("structuredContent"):
  x=r["structuredContent"];return x.get("result",x)
 return doc("\n".join(x["text"] for x in r.get("content",[]) if x["type"]=="text"))
raw=(P/"MAC775_TWO_INACTIVE_REQUESTS_HANDOFF.json").read_bytes()
check(raw,{"bytes":1255975,"sha256":"07129634f3db70fd2b1a9fe62e0a543f3c1ca10e390b551f60c7dff4b2f91cc0","git_blob":"675dc33a402d6305c793057d002ba8a905a2cee4"},"Mac775 full handoff")
m=doc(raw);need(not m["ready"] and not m["product_started"],"inactive source handoff")
files={}
for f in m["complete_originals"]:
 b=f["utf8"].encode();check(b,f,f["path"]);need(b==(P/f["path"]).read_bytes(),"exact retained local original "+f["path"]);files[f["path"]]=b
need(len(files)==40 and sum(map(len,files.values()))==1122520,"all 40 full originals")
basepacket=doc(Path("/workspace/scratch/a79e13f2080b/mac-all-root-r40/PACKET.json").read_bytes())
previous_run=next(x["text"].encode() for x in basepacket["originals"] if x["name"]=="RUN.py")
need(previous_run==files["before/rust/RUN.after.py"],"exact previously executed baseline Rust caller")
def fn_ast(b):
 return {n.name:ast.dump(n,include_attributes=False) for n in ast.parse(b).body if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef))}
derivations=[]
for label,count in (("dependencies",12),("rust",11)):
 d=doc((P/"candidate"/label/"DERIVATION.json").read_bytes())
 old=(P/"before"/label/"RUN.after.py").read_bytes();new=files["candidate/"+label+"/RUN.py"]
 check(old,d["before"],"before caller "+label);check(new,d["after"],"after caller "+label)
 x=old
 for span in d["spans"]:
  o=span["offset"];a=span["before_utf8"].encode();b=span["after_utf8"].encode()
  need(x[o:o+len(a)]==a,"exact caller span preimage");x=x[:o]+b+x[o+len(a):]
 need(x==new,"caller whole forward projection")
 for span in reversed(d["spans"]):
  o=span["offset"];a=span["before_utf8"].encode();b=span["after_utf8"].encode()
  need(x[o:o+len(b)]==b,"caller inverse postimage");x=x[:o]+a+x[o+len(b):]
 need(x==old,"caller exact inverse")
 a=fn_ast(old);b=fn_ast(new);need(a==b and len(a)==count and len(d["spans"])==3,"all original helper AST and three source identity edits")
 derivations.append({"label":label,"before":pin(old),"after":pin(new),"forward_inverse_spans":3,"all_original_functions_unchanged":count})
normal_raw=files["normal-r2/originals/REPORT.json"];normal=doc(normal_raw);dependency_raw=files["candidate/dependencies/originals/REPORT.json"];dependency=doc(dependency_raw)
CORE="69ba20ce81f3145cccdcd785db3cbc18cae9a64c";RT="775fe613f04bc41fe3371b70491508762ef4993c"
need(normal["status"]=="PASS" and normal["closure"]==[] and normal["ECHILD"] and normal["metadata_only"] and normal["ordinary_git_checkout"] and not normal["project_execution"] and not normal["qualification_inherited"],"actual ordinary source preparation")
need(normal["head"]==RT and normal["core"]==CORE and normal["tree"]=="e679f68dceeaafaeb521198e8e3fa5a966297d2f" and normal["source_files"]==12530 and normal["source_bytes"]==496460291,"whole exact new Runtime")
need(normal["whole_seconds"]==300 and normal["cleanup_seconds"]==3 and normal["elapsed_seconds"]<300,"normal original budget")
need(normal["actual_imported_objects"]==62 and not normal["complete_history_claimed"] and normal["shallow_boundaries"]==["db57d18fba2ea3b3cee3cc5a97ab5467a6d32d2f"],"real retained Git source boundary")
rawcommit=files["normal-r2/originals/RAW_COMMIT.bin"];need(git(rawcommit,b"commit")==RT and sha(rawcommit)==m["runtime"]["raw_commit_sha256"],"actual unassembled raw new commit")
need(normal["parent"]=="58230646810409baaad107788fabd91f45f61633" and b"parent 58230646810409baaad107788fabd91f45f61633\n" in rawcommit,"original sole parent")
for c in normal["commands"]:
 r=c["record"];need(r["returncode"]==0 and not r["timed_out"],"original source command")
need(dependency["status"]=="PASS_LOCKED_OFFLINE_DEPENDENCIES_FOR_MACOS_ARM64" and dependency["closure"]==[] and dependency["ECHILD"] and dependency["build_or_test_commands"]==0 and dependency["compiled_artifacts_copied"]==0 and dependency["offline_enforced"],"actual fresh offline source cache")
need(dependency["whole_seconds"]==180 and dependency["cleanup_seconds"]==3 and dependency["elapsed_seconds"]<180 and dependency["runtime"]==m["runtime"] and dependency["core"]==m["core"],"exact new dependency pair and limits")
need(len(dependency["commands"])==10,"ten original dependency commands")
for c in dependency["commands"]:need(c["returncode"]==0 and not c["timed_out"] and c["cleanup"]==[] and c["cleanup_seconds"]==3,"dependency actual command")
for name,p in m["dependency_bookends"].items():
 need(p["before"]["bytes"]==p["after"]["bytes"] and p["before"]["sha256"]==p["after"]["sha256"],"complete bookend reference "+name)
 for side in ("before","after"):need(all(dependency[name+"_"+side][k]==v for k,v in p[side].items()),"actual dependency report reference "+name)
status_pins=[]
for label,job in (("normal_status","1a2d3584684-5600-271e"),("dependency_status","1a2d35f0e22-5600-27a9")):
 b=(ROOT/("MAC775_"+label.upper()+".json")).read_bytes();r=body(doc(b))
 need(r["job_id"]==job and r["state"]=="succeeded" and r["exit_code"]==0 and not r["timed_out"] and not r["cancelled"] and r["output_complete"] and r["output_durable"] and r["terminal_publication_confirmed"],"live original prerequisite terminal")
 status_pins.append({"job":job,**pin(b)})
requests=[];roots=set();keys=set()
allowed={"core","dependency_report","donor","inputs","offline_cache","preparation_report","preparation_source_rows","ready","root","runner_sha256","runtime","schema","sdk_binding"}
for feature in ("all-features","no-default-features"):
 qraw=files["candidate/rust/"+feature+".REQUEST.json"];request=doc(qraw);inpraw=request["stdin"].encode();s=doc(inpraw)
 need(inpraw==files["candidate/rust/"+feature+".INPUT.json"],"exact immutable input string")
 old=doc(files["before/rust/"+feature+".INPUT.json"])
 need({k for k in set(s)|set(old) if s.get(k)!=old.get(k)}==allowed,"only explicit source/ready/cache binding fields changed")
 for k in ("clang","header","sdk"):need(s["sdk_binding"][k]==old["sdk_binding"][k],"original SDK byte identity")
 check_ref(dependency_raw,s["sdk_binding"]["observation"],"same actual new SDK observation")
 need(request["host"]=="mac" and request["timeout_seconds"]==9060 and request["args"][:3]==["-I","-B","-c"] and request["args"][-1].encode()==files["candidate/rust/RUN.py"],"exact original executable/script limits")
 need(s["ready"] is False and s["features"]==feature and s["job_seconds"]==9000 and s["nextest_seconds"]==3600 and s["cleanup_seconds"]==3,"strict original two configurations")
 need(s["runtime"]==m["runtime"] and s["core"]==m["core"] and not s["old_qualification_inherited"],"exact fixed new pair")
 need(s["runner_sha256"]==sha(files["candidate/rust/RUN.py"]) and s["source_capture_sha256"]==sha(s["source_capture_script"].encode()),"exact executed source content")
 need(s["donor"]==normal["source"],"fresh normal donor")
 check_ref(normal_raw,s["preparation_report"],"full actual normal source report")
 check_ref(dependency_raw,s["dependency_report"],"full actual fresh dependency report")
 need(all(dependency["source_after"][k]==v for k,v in s["preparation_source_rows"].items()),"same final source capture input")
 need(request["idempotency_key"] not in keys and s["root"] not in roots,"independent product roots and launch keys");keys.add(request["idempotency_key"]);roots.add(s["root"])
 need(s["minimum_available_bytes"]==26843545600,"original 25GiB admission")
 oldtext=request["stdin"];newtext,n=re.subn(r'("ready"\s*:\s*)false\b',lambda x:x.group(1)+"true",oldtext)
 need(n==1,"one ready literal")
 activated=dict(request,stdin=newtext)
 after=doc(newtext);need(after==dict(s,ready=True),"sole semantic ready activation")
 outpath=ROOT/("MAC775_"+("ALL" if feature=="all-features" else "NONE")+"_ACTIVATED_REQUEST.json")
 outbytes=(json.dumps(activated,sort_keys=True,indent=2)+"\n").encode();outpath.write_bytes(outbytes)
 requests.append({"feature":feature,"source_request":pin(qraw),"source_input":pin(inpraw),"activated_request":pin(outbytes),"activated_input":pin(newtext.encode()),"root":s["root"],"idempotency_key":request["idempotency_key"],"sole_input_change":"ready false to true","original_job_seconds":9000,"original_nextest_seconds":3600,"original_cleanup_seconds":3,"H_timeout":9060,"release_stage":"original all-features success required" if feature=="all-features" else "original skipped","path":str(outpath)})
out={"schema":"hepta.audit.root-mac775-original-rust-activation.v1","status":"READY_FOR_TWO_ORIGINAL_PRODUCT_JOBS","source_pair":{"core":CORE,"runtime":RT},"packet":pin(raw),"complete_originals":40,"original_bytes":1122520,"caller_projections":derivations,"actual_prerequisites":{"normal_job":"1a2d3584684-5600-271e","normal_source_files":12530,"normal_commands":len(normal["commands"]),"raw_commit":pin(rawcommit),"ordinary_source_report":pin(normal_raw),"dependency_job":"1a2d35f0e22-5600-27a9","dependency_commands":10,"dependency_report":pin(dependency_raw),"complete_bookend_reference_pairs":5,"raw_bookend_originals_reviewed_here":False,"current_live_original_terminals":status_pins},"requests":requests,"root_review_product_executions":0,"root_review_subprocesses":0,"cloud_cancelled_jobs_reclassified":False,"old_qualification_inherited":False,"product_started_by_this_reader":False,"whole_worker_native":False,"cross_boot_recovery":False,"native9_handling":"Original stdin strings preserved; only ready boolean is changed. Python exact integers for all original metadata.","reader_seconds":time.monotonic()-START}
(ROOT/"MAC775_ACTIVATION_REVIEW.json").write_text(json.dumps(out,sort_keys=True,indent=2)+"\n")
print(json.dumps({"status":out["status"],"two_original_configurations":2,"normal_commands":len(normal["commands"]),"dependency_commands":10,"source_files":12530,"review_product_executions":0,"reader_seconds":out["reader_seconds"]},sort_keys=True))
