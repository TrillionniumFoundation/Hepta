from pathlib import Path
import hashlib,json,os,re,subprocess,sys,textwrap,time
root=Path("/home/qian-qi/HeptaRuntimeTasks/hia-independent-vm-blocks-a0c846c577cc-v2")
source=root/"source"
output=root/"source48-complete-v2"
output.mkdir(mode=0o700,exist_ok=False)
relation=json.loads((root/"source-relation.json").read_text())
files={row["path"]:row["after"]["sha256"] for row in relation["files"]}
def sha(raw):return hashlib.sha256(raw).hexdigest()
def blob(raw):return hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()
def git(*args):return subprocess.check_output(["/usr/bin/git","-C",str(source),*args],text=True).strip()
def snapshot():return {name:sha((source/name).read_bytes()) for name in sorted(files)}
assert git("rev-parse","HEAD")=="4f50c998f1f8495327e412fc7722f8fb7cdc7943"
assert set(git("diff","--name-only").splitlines())==set(files)
before=snapshot()
assert before==files
pins={".github/workflows/hia-core.yml":"1f87493e01f73856efe7cc89de99f8f5554f287a",
"tests/test_hia_slot_operations_native.py":"7fd11cf37b52f9e4a9f94f627ee9b4af4d25a2a9",
"tools/run_hia_unittest_gate.py":"e3fd4bd38f16ae32c8b6e2c403d15f24f9a8d08d"}
for name,expected in pins.items():assert blob((source/name).read_bytes())==expected,(name,"original source changed")
workflow=(source/".github/workflows/hia-core.yml").read_text()
match=re.search(r"(?m)^          python -B - <<'PYSLOT'[^\n]*\n(.*?)^          PYSLOT$",workflow,re.S)
assert match is not None
body=textwrap.dedent(match.group(1))
expected_body="from tools.run_hia_unittest_gate import load_declared_suite, run_suite\nexpected = (\n    'tests.test_hia_slot_operations_native.SlotOperationsSourceTests.test_00_original_methods_actual_public_bindings_and_generated_profile',\n    'tests.test_hia_slot_operations_native.SlotOperationsSourceTests.test_01_complete_original248_and_derived7574_via_independent_VM',\n    'tests.test_hia_slot_operations_native.SlotOperationsSourceTests.test_02_complete_unselected_public_and_handled_traceback_originals',\n)\nsuite, planned = load_declared_suite(('tests.test_hia_slot_operations_native.SlotOperationsSourceTests',))\nif planned != expected or suite.countTestCases() != len(expected):\n    raise SystemExit('complete Slot gate identities differ')\nraise SystemExit(0 if run_suite(suite) else 1)\n"
assert body==expected_body,"exact original workflow Python payload differs"
(output/"original-workflow-payload.py.txt").write_bytes(body.encode())
command=["/usr/bin/timeout","--signal=INT","--kill-after=5s","1800s","/usr/bin/python3","-B","-"]
for name in ("/usr/bin/timeout","/usr/bin/python3"):assert Path(name).is_file() and os.access(name,os.X_OK)
environment=dict(os.environ)
environment["HEPTA_HIA_SLOT_OPERATIONS_SOURCE_EVIDENCE"]=str(output/"evidence")
environment["PYTHONDONTWRITEBYTECODE"]="1"
start={"schema":"hepta.hia.independent-vm-original-source48-start.v2","source_head":git("rev-parse","HEAD"),"source_before":before,"original_file_git_blobs":pins,"command":command,"stdin_sha256":sha(body.encode()),"cwd":str(source),"python":sys.version,"outer_budget_seconds":1800,"cleanup_seconds":5,"environment_changes":{"HEPTA_HIA_SLOT_OPERATIONS_SOURCE_EVIDENCE":environment["HEPTA_HIA_SLOT_OPERATIONS_SOURCE_EVIDENCE"],"PYTHONDONTWRITEBYTECODE":"1"},"native_gate_selected":False,"test_method_count":3,"derived_cases":7574,"original_cases":248,"start_monotonic_ns":time.monotonic_ns(),"start_time_ns":time.time_ns(),"pid":os.getpid()}
(output/"start.json").write_text(json.dumps(start,sort_keys=True,indent=2)+"\n")
print(json.dumps({"event":"START","output":str(output),"command":command,"original_three_methods":True,"outer_seconds":1800,"cleanup_seconds":5}),flush=True)
t=time.monotonic()
with (output/"complete.log").open("xb",buffering=0) as stream:
    completed=subprocess.run(command,input=body.encode(),cwd=source,env=environment,stdout=stream,stderr=subprocess.STDOUT,check=False)
elapsed=time.monotonic()-t
after=snapshot()
raw=(output/"complete.log").read_bytes()
report={"schema":"hepta.hia.independent-vm-original-source48-terminal.v2","start":start,"elapsed_seconds":elapsed,"returncode":completed.returncode,"source_after":after,"source_stable":after==before,"complete_log":{"bytes":len(raw),"sha256":sha(raw),"git_blob":blob(raw)},"native_gate_selected":False,"original_three_method_gate":True,"status":"PASS_COMPLETE_ORIGINAL_GATE" if completed.returncode==0 and after==before else "FAIL_COMPLETE_ORIGINAL_GATE"}
(output/"report.json").write_text(json.dumps(report,sort_keys=True,indent=2)+"\n")
print(json.dumps(report,sort_keys=True),flush=True)
raise SystemExit(0 if report["status"]=="PASS_COMPLETE_ORIGINAL_GATE" else 1)
