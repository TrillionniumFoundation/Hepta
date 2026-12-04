"""Capture the unchanged original source bootstrap gate and its own 1800/3 budget."""
from pathlib import Path
import hashlib,json,os,subprocess,sys,time
base=Path("/home/qian-qi/HeptaRuntimeTasks/hia-independent-vm-blocks-a0c846c577cc-v2")
source=base/"source";out=base/"source71-complete-v2"
out.mkdir(mode=0o700,exist_ok=False)
relation=json.loads((base/"source-relation.json").read_text())
expected={row["path"]:row["after"]["sha256"] for row in relation["files"]}
def sha(raw):return hashlib.sha256(raw).hexdigest()
def blob(raw):return hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()
def pin(path):
 raw=path.read_bytes()
 return {"bytes":len(raw),"sha256":sha(raw),"git_blob":blob(raw)}
def git(*args):return subprocess.check_output(["/usr/bin/git","-C",str(source),*args],text=True).strip()
def snapshot():return {name:sha((source/name).read_bytes()) for name in sorted(expected)}
head=git("rev-parse","HEAD")
assert head=="4f50c998f1f8495327e412fc7722f8fb7cdc7943"
assert git("rev-parse","HEAD^{tree}")=="ade2c874124a6720b7156908e053112d8cb516df"
assert set(git("diff","--name-only").splitlines())==set(expected)
before=snapshot();assert before==expected
names=(".github/workflows/hia-core.yml","tools/qualify_hia_service_bootstrap.py","tests/hia_service_bootstrap_suite.py","tests/test_hia_service_bootstrap_qualification.py","tests/test_hia_service_bootstrap_sources.py","tools/read_hia_service_bootstrap.py")
original_pins={}
for name in names:
 target=git("rev-parse","HEAD:"+name)
 assert blob((source/name).read_bytes())==target,(name,"original source differs")
 original_pins[name]=target
assert original_pins[".github/workflows/hia-core.yml"]=="1f87493e01f73856efe7cc89de99f8f5554f287a"
command=["/usr/bin/python3","-I","-B",str(source/"tools/qualify_hia_service_bootstrap.py"),"--suite","source","--output",str(out/"evidence")]
environment=dict(os.environ);environment["PYTHONDONTWRITEBYTECODE"]="1"
start={"schema":"hepta.hia.independent-vm-original-source71-start.v2","source_base_head":head,"source_before":before,"original_file_git_blobs":original_pins,"command":command,"cwd":str(source),"python":sys.version,"original_owned_suite_budget_seconds":1800,"original_owned_cleanup_seconds":3,"native_gate_selected":False,"declared_source_methods":8,"complete_derived_cases":15830,"environment_changes":{"PYTHONDONTWRITEBYTECODE":"1"},"start_time_ns":time.time_ns(),"start_monotonic_ns":time.monotonic_ns(),"pid":os.getpid()}
(out/"start.json").write_text(json.dumps(start,sort_keys=True,indent=2)+"\n")
print(json.dumps({"event":"START","output":str(out),"command":command,"original_owned_suite_seconds":1800,"original_cleanup_seconds":3,"same_eight_source_pins":True}),flush=True)
started=time.monotonic()
with (out/"stdout.log").open("xb",buffering=0) as stdout,(out/"stderr.log").open("xb",buffering=0) as stderr:
 completed=subprocess.run(command,cwd=source,env=environment,stdout=stdout,stderr=stderr,check=False)
elapsed=time.monotonic()-started;after=snapshot()
authoritative_path=out/"evidence/report.json"
authoritative=None if not authoritative_path.is_file() else json.loads(authoritative_path.read_bytes())
owner_path=out/"evidence/suite.result.json"
owner=None if not owner_path.is_file() else json.loads(owner_path.read_bytes())
if owner is not None:
 assert owner["timeout_seconds"]==1800 and owner["cleanup_seconds"]==3
status="PASS_COMPLETE_ORIGINAL_GATE" if completed.returncode==0 and after==before and authoritative is not None and authoritative.get("status")=="PASS_COMPLETE_SUITE" else "FAIL_COMPLETE_ORIGINAL_GATE"
report={"schema":"hepta.hia.independent-vm-original-source71-terminal.v2","start":start,"elapsed_seconds":elapsed,"returncode":completed.returncode,"source_after":after,"source_stable":before==after,"stdout":pin(out/"stdout.log"),"stderr":pin(out/"stderr.log"),"authoritative_report":None if authoritative is None else {"pin":pin(authoritative_path),"status":authoritative.get("status"),"suite":authoritative.get("suite")},"original_owner_result":owner,"native_gate_selected":False,"status":status,"original_Source72_reader_not_yet_run":True}
(out/"report.json").write_text(json.dumps(report,sort_keys=True,indent=2)+"\n")
print(json.dumps(report,sort_keys=True),flush=True)
raise SystemExit(0 if status=="PASS_COMPLETE_ORIGINAL_GATE" else 1)
