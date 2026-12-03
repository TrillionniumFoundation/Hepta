"""Read exact original D4 push formal journals; no native build or qualification."""
import ast,collections,hashlib,json,pathlib,resource,signal,struct,time,traceback,re
BASE=pathlib.Path(__file__).resolve().parent
OUT=BASE/"journal-forensics-01";OUT.mkdir(mode=0o700,exist_ok=False)
SOURCE_HELPER=BASE.parent/"hepta-ci-evidence/desktop-bootstrap-journal-forensics-01.py"
helper=SOURCE_HELPER.read_bytes()
assert hashlib.sha256(helper).hexdigest()=="37bc3d035e71844f8886f3551f14889d9d808aeca35aabb37c4af2484116b403"
codec=(BASE/"strict-codec-source.py").read_bytes()
assert len(codec)==15956 and hashlib.sha1(b"blob "+str(len(codec)).encode()+b"\0"+codec).hexdigest()=="5ee1ef7bf39559a083ce61c1777e4104442356b9"
PINS={"reference-signed":{"path":"examples/hia_bootstrap/cold_plans/reference-signed.hiacases","git_blob":"c197296071567adc612918b3d8ea16945b282840","bytes":980673},"base":{"path":"examples/hia_bootstrap/cold_plans/base.hiacases","git_blob":"e436af457cc3d4b9b1e13157e23cea2133ab5d60","bytes":1340550},"original-signed":{"path":"examples/hia_bootstrap/cold_plans/original-signed.hiacases","git_blob":"5c79f82c1d1185e93bda1fda9db7379db5c5fc88","bytes":1253233},"original-scalar-casts":{"path":"examples/hia_bootstrap/cold_plans/original-scalar-casts.hiacases","git_blob":"fe586032dbf8e607524566082e1bcc8927afbd25","bytes":1317875}}
resource.setrlimit(resource.RLIMIT_AS,(2<<30,2<<30));resource.setrlimit(resource.RLIMIT_CPU,(180,181));signal.alarm(235)
started=time.monotonic()
def sha(b):return hashlib.sha256(b).hexdigest()
def require(test,message):
 if not test:raise ValueError(message)
receipt_fields=('magic','exit_code','stop_reason','wait_status','child_pid','stdout_seen','stdout_stored','stderr_seen','stderr_stored','stdout_errno','stderr_errno','exec_errno','output_complete','output_durable','elapsed_ns','child_reaped')
tree=ast.parse(helper);selected=[n for n in tree.body if isinstance(n,(ast.FunctionDef,ast.ClassDef)) and n.name in ("parse_plan","arguments","Records")]
assert len(selected)==3
exec(compile(ast.Module(body=selected,type_ignores=[]),str(SOURCE_HELPER),"exec"),globals())
fn,=[n for n in ast.parse(codec).body if isinstance(n,ast.FunctionDef) and n.name=="decode"]
namespace={"struct":struct,"OLD":b"HIAQAZ01","NEW":b"HIAQAZ02","MAX_RAW":65504,"MAX_ENCODED":65536}
exec(compile(ast.Module(body=[fn],type_ignores=[]),"exact-D4-codec-decode","exec"),namespace);decode=namespace["decode"]
member_report=json.loads((BASE/"journals-01/report.json").read_bytes())
members={x["path"]:x for x in member_report["members"]}
report={"schema":"hepta.D4-original-push-cold-journal-forensics.v1","source_head":"445aca8deff3a7e753beca8370e811e57951da09","run_id":47162198557,"job_id":144452471462,"artifact_id":15754793805,"scope":"Read original physical journal and exact D4 plan only; no reexecution, no source mutation, no phase sealing or product qualification inferred.","reader_source_sha256":sha(helper),"codec_git_blob":"5ee1ef7bf39559a083ce61c1777e4104442356b9","elapsed_is_child_wall_not_cpu":True,"phases":[],"passed":False}
def save():
 report["analysis_elapsed_seconds"]=time.monotonic()-started
 (OUT/"report.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n")
try:
 for phase,wanted in PINS.items():
  pp="hia-formal-cold.native-cold/cold/source/"+wanted["path"];jp="hia-formal-cold.native-cold/cold/qualification/"+phase+"/evidence.hiaqj"
  plan_raw=(BASE/"journals-01"/pp).read_bytes();physical=(BASE/"journals-01"/jp).read_bytes()
  assert sha(plan_raw)==members[pp]["sha256"] and sha(physical)==members[jp]["sha256"]
  assert len(plan_raw)==wanted["bytes"] and hashlib.sha1(b"blob "+str(len(plan_raw)).encode()+b"\0"+plan_raw).hexdigest()==wanted["git_blob"]
  plan=parse_plan(plan_raw);records=Records(plan);at=0;normal={};chunks=0;refs=0;tail=None
  while at<len(physical):
   if len(physical)-at<32:tail={"reason":"partial-physical-header","offset":at,"remaining":len(physical)-at};break
   magic,size,payload,mode=struct.unpack_from("<8s3Q",physical,at);require(0<size<=65504 and 0<payload<=65504,"chunk limits")
   end=at+32+payload
   if end>len(physical):tail={"reason":"partial-physical-payload","offset":at,"expected_end":end,"remaining":len(physical)-at};break
   encoded=physical[at:end]
   if magic==b"HIAQAZ03":
    require(mode==3 and payload==8,"reference wire");prior,=struct.unpack_from("<Q",encoded,32)
    require(prior in normal and prior<at and at-prior>=64,"prior normal boundary");off,length,prior_size=normal[prior]
    require(length>=64 and off+length<=at and prior_size==size,"reference extent/size")
    encoded=physical[off:off+length];refs+=1
   else:
    require(magic in (b"HIAQAZ01",b"HIAQAZ02"),"chunk magic");normal[at]=(at,len(encoded),size)
   decoded=decode(encoded);require(len(decoded)==size,"decoded size");records.consume(decoded);at=end;chunks+=1
  item={"phase":phase,"plan":dict(members[pp],git_blob=wanted["git_blob"]),"journal":members[jp],"chunks":chunks,"references_independently_decoded":refs,"physical_tail":tail,"physical_consumed":at,"all_plan_records_observed":tail is None and not records.buffer and records.count==len(plan),"driver_success_receipt_available":False,"phase_sealing_claimed":False,**records.summary()}
  calls=item.pop("calls");raw=(json.dumps(calls,sort_keys=True,indent=2)+"\n").encode();call_path=OUT/(phase+"-calls.json");call_path.write_bytes(raw)
  item["calls_file"]={"path":str(call_path),"bytes":len(raw),"sha256":sha(raw)};report["phases"].append(item);save()
  print(json.dumps({"phase":phase,"records":records.count,"planned":len(plan),"calls":len(calls),"wall_seconds":item["subprocess_elapsed_ns_sum"]/1e9,"all_records":item["all_plan_records_observed"],"groups":[{"argv0":x["argv0"],"calls":x["calls"],"wall_seconds":x["elapsed_ns"]/1e9} for x in item["groups"]]}),flush=True)
 report["passed"]=True
except BaseException:report["error"]=traceback.format_exc()
finally:save();print(json.dumps({"passed":report["passed"],"elapsed_seconds":report["analysis_elapsed_seconds"],"report":str(OUT/"report.json"),"error":report.get("error")}),flush=True)
raise SystemExit(0 if report["passed"] else 1)
