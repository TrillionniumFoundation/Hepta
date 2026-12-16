"""Independent binding of the already completed original owner and phase streams."""
from pathlib import Path
import hashlib,json
P=Path(__file__).resolve().parent;A=P/"attempt001"
def pin(b):return {"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest(),"git_blob":hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()}
def read(p):
 b=p.read_bytes();return json.loads(b),b
request,reqraw=read(A/"owner.json.request.json")
owner,ownerraw=read(A/"owner.json")
outer,outerraw=read(A/"RESULT.json")
phase,phaseraw=read(A/"phase/RESULT.json")
assert pin(phaseraw)["git_blob"]=="7979021a8b22ca1ff8887096349cac8309c050af"
assert pin(outerraw)["git_blob"]=="cfeb57ba95c0f11badaef54a2f84940852747fdc"
assert owner["request_sha256"]==hashlib.sha256(reqraw).hexdigest()
assert request["implementation_sha256"]==owner["implementation_sha256"]==hashlib.sha256((P/"process_owner.py").read_bytes()).hexdigest()
assert request["command"][1:]==["-I","-S","-B",str(P/"phase_entry.py"),str(A/"phase"),hashlib.sha256((P/"INPUTS.json").read_bytes()).hexdigest()]
assert request["cwd"]==str(P) and request["stdout_path"]==str(A/"phase.stdout") and request["stderr_path"]==str(A/"phase.stderr") and request["receipt_path"]==str(A/"owner.json")
assert (request["qualification_seconds"],request["cleanup_seconds"])==(180,3)
assert request["deadline_ns"]-request["started_ns"]==180000000000
assert request["env"]=={"LANG":"C","LC_ALL":"C","PATH":"/usr/bin:/bin","PYTHONDONTWRITEBYTECODE":"1"}
assert owner["events"][0]["kind"]=="qualification_started" and owner["events"][0]["pid"]==owner["qualification_pid"]
assert owner["parent_pid"]==request["parent_pid"] and request["started_ns"]<=owner["events"][0]["monotonic_ns"]<request["deadline_ns"]
assert owner["exit_observed_before_deadline"] and not owner["event_overflow"] and not owner["interrupted_signals"]
assert outer["owner"]==dict(owner,receipt_sha256=pin(ownerraw)["sha256"],supervisor_returncode=0)
stdout=(A/"phase.stdout").read_bytes()
assert json.loads(stdout)=={"status":phase["status"],"calls":4,"wall_ns":phase["wall_ns"],"error":None}
for name in ("owner.json.stdout.log","owner.json.stderr.log","phase.stderr"):assert not (A/name).read_bytes()
report={"status":"ORIGINAL_OWNER_REQUEST_STREAM_RELATION_PASS","reader_product_calls":0,"project_imports":0,
 "request":pin(reqraw),"owner":pin(ownerraw),"outer":pin(outerraw),"phase":pin(phaseraw),"phase_stdout":pin(stdout),
 "exact_request_source_deadline_argv_environment_and_result_relations":True,
 "historical_descendant_inventory_complete":False,"executed_python_code_attested":False}
target=P/"OWNER_ORIGINAL_READBACK.json";assert not target.exists();target.write_text(json.dumps(report,indent=2,sort_keys=True)+"\n")
print(json.dumps(report,sort_keys=True))
