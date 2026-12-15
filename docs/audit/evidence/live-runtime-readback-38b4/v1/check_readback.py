from pathlib import Path
import hashlib,json
ROOT=Path(__file__).resolve().parent
def pin(b):
 return {"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest(),"git_blob":hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()}
def write(name,b):
 (ROOT/name).write_bytes(b);return pin(b)
raw=(ROOT/"OBSERVATIONS.json").read_bytes();doc=json.loads(raw)
assert b'"launch_nonce"' not in raw
rows=[]
for row in doc["observations"]:
 i=row["i"];wraw=bytes.fromhex(row["worker_stdout_hex"]);assert wraw==row["worker_stdout"].encode()
 assert len(wraw)==row["process_log_bounds"]["stdout"]["size"]
 assert row["process_log_bounds"]["stdout"]=={"offset":0,"next_offset":len(wraw),"size":len(wraw),"eof":True}
 assert row["process_log_bounds"]["stderr"]=={"offset":0,"next_offset":0,"size":0,"eof":True}
 assert row["worker_stderr"]==""
 worker=json.loads(wraw);before=row["before"];status=row["process_status_public_projection"];final=row["final_response"]
 assert status["job_id"]==before["operation"]["job_id"]
 assert worker["request_sha256"]==before["operation"]["request_sha256"]
 assert worker["complete"] is True and worker["response"]==final
 assert final["status"]=="completed"
 assert status["state"]=="succeeded" and status["exit_code"]==0
 assert status["output_complete"] is True and status["output_durable"] is True
 assert status["terminal_publication_confirmed"] is True and status["terminal_publication_protocol"]==1
 assert not status["timed_out"] and not status["cancelled"] and not status["automatic_retry"]
 out={"index":i,"initial_status":before["status"],"final_status":final["status"],"original_job_id":status["job_id"],"original_request_sha256":worker["request_sha256"],"process_terminal_at_unix_ms":status["at_unix_ms"],"original_stdout":write(f"job-{i}.stdout.json",wraw),"whole_response_equals_original_worker_response":True,"same_parameters_observed":row["request"],"stderr_empty":True}
 if i<2:
  assert before["status"]=="unknown" and before["error"]["retry_action"]=="observe_original"
  artifact=final["result"]["artifact"];content=final["result"]["content"].encode()
  assert artifact==row["request"]["artifact"]
  assert hashlib.sha256(content).hexdigest()==artifact["sha256"]
  assert final["result"]["encoding"]=="utf8" and final["result"]["next_cursor"] is None
  out["whole_artifact"]=write(("manifest" if i==0 else "backend")+".json",content)
 else:
  assert before["status"]=="accepted"
 rows.append(out)
backend=json.loads((ROOT/"backend.json").read_bytes())
manifest=json.loads((ROOT/"manifest.json").read_bytes())
assert backend["implementation"]==manifest["installation"]
assert backend["self_hosted"] is False
assert backend["object_emission_external_tool"] is False
result={"schema":"hepta.live-original-recovery-readback.v1","status":"PASS","input":pin(raw),"records":rows,"same_original_jobs_recovered":True,"replacement_requested":False,"report_covers_read_only_discovery_only":True,"current_native_installation_qualified":False,"whole_language_selfhost_qualified":False,"host_health_not_native_or_phone_qualification":True,"live_backend_profile":backend["profile"],"live_backend_self_hosted":backend["self_hosted"],"live_catalog_sha256":manifest["catalog_sha256"],"time_scope":"Historic original process timestamps are preserved; these observations do not assert new execution of historic read jobs."}
write("READBACK.json",(json.dumps(result,indent=2,ensure_ascii=False)+"\n").encode())
print(json.dumps({"status":"PASS","records":len(rows),"live_backend":backend["profile"],"self_hosted":backend["self_hosted"],"output_pins":{p.name:pin(p.read_bytes()) for p in sorted(ROOT.glob("*.json"))}},ensure_ascii=False))

