import hashlib,json,os,pathlib,subprocess,sys,time
BASE=pathlib.Path("/home/qian-qi/HeptaRuntimeTasks/hia-independent-vm-blocks-a0c846c577cc-v2")
SOURCE=BASE/"source"
EVIDENCE=BASE/"source71-complete-v2/evidence"
OUTPUT=BASE/"source72-complete-v2"
EXPECTED=json.loads("{\"tests/hia_bootstrap_observer_recovery_history.py\":\"5cd5b4b6b38fa33341f9f59f4e7a4b62083c49ce5041f861d8ed5893499ecb00\",\"tests/hia_independent_vm.py\":\"c32c0ada051583acfd82673739c5cb379569ca4eb620b263dab99a343ea98aee\",\"tests/hia_service_bootstrap_observer.py\":\"878e2bbaea75d68191535e4aad97cae98062cbed65e99176fa125dbb1e7dc884\",\"tests/hia_service_bootstrap_support.py\":\"4ac2456767750fe837d79905d705763db31c2ae111426495c31a218c2a567dab\",\"tests/hia_slot_operations_observer.py\":\"2ebde93fb80a04e0ab0456e5c1e00f937bafc4b844f8d39c4cfd0e9029a7568c\",\"tests/test_hia_bootstrap_observer_exception_retention.py\":\"be1fa98719c13d9becd8ef0e37b3c330134db480da488a5026b649d9cbf3b82d\",\"tests/test_hia_slot_vm_oracle_independence.py\":\"76b706fc85ff468602617dfe1f97e54ee30908a21db97dbf7842f3399cd8f871\",\"tools/build_hia_slot_operations.py\":\"30aee808d6a1ab1f09ca86fae3cbf95ddf90dfd4c133af0e662f00c7086108b0\"}")
BODY="import hashlib, pathlib, subprocess, sys\nroot = pathlib.Path(sys.argv[1])\nreport = root / \"report.json\"\nraw = report.read_bytes()\ncommand = [sys.executable, \"-I\", \"-B\", \"tools/read_hia_service_bootstrap.py\",\n           \"--evidence\", str(root), \"--report-bytes\", str(len(raw)),\n           \"--report-sha256\", hashlib.sha256(raw).hexdigest(),\n           \"--output\", str(root / \"independent-readback.json\")]\nsubprocess.run(command, check=True)\nif report.read_bytes() != raw:\n    raise ValueError(\"bootstrap producer report changed during independent readback\")\n"
def pin(raw):
    return {"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),"git_blob":hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()}
def snapshot():
    return {name:hashlib.sha256((SOURCE/name).read_bytes()).hexdigest() for name in sorted(EXPECTED)}
wf=(SOURCE/".github/workflows/hia-core.yml").read_bytes()
reader=(SOURCE/"tools/read_hia_service_bootstrap.py").read_bytes()
if pin(wf)["git_blob"]!="1f87493e01f73856efe7cc89de99f8f5554f287a":raise ValueError("original workflow changed")
if pin(reader)["git_blob"]!="7c9d7cb74a8840ec82471dc5dfa5fed21e1bf65b":raise ValueError("original reader changed")
text=wf.decode(); marker='      - name: Read complete bootstrap Source original-first evidence\n'
section=text.split(marker,1)[1].split("\n      - name:",1)[0]
if "        timeout-minutes: 30\n" not in section:raise ValueError("original reader budget changed")
part=section.split('          python -I -B - "$RUNNER_TEMP/hia-service-bootstrap-runtime-source" <<\'PY\'\n',1)[1]
lines=part.split("\n");end=lines.index("          PY")
if any(not line.startswith("          ") for line in lines[:end]):raise ValueError("body indentation")
original="\n".join(line[10:] for line in lines[:end])+"\n"
if original!=BODY:raise ValueError("original heredoc body changed")
before=snapshot()
if before!=EXPECTED:raise ValueError("candidate source changed before original reader")
raw=(EVIDENCE/"report.json").read_bytes()
if pin(raw)["bytes"]!=154659 or pin(raw)["sha256"]!="2f9bf8d72ebb8a607b270565c6e917b8672f963f944754043d7ad773d2e4e233":raise ValueError("original Source71 producer report differs")
OUTPUT.mkdir(exist_ok=False)
start={"schema":"hepta.hia.independent-vm-original-source72-start.v2","base_head":"4f50c998f1f8495327e412fc7722f8fb7cdc7943","source_before":before,"original_workflow":pin(wf),"original_reader":pin(reader),"original_heredoc":pin(BODY.encode()),"original_timeout_minutes":30,"wrapper_cleanup_grace_seconds":3,"native_execution":False,"producer_report":pin(raw),"python":sys.version,"cwd":str(SOURCE),"started_time_ns":time.time_ns()}
command=["/usr/bin/timeout","--signal=TERM","--kill-after=3s","1800s",sys.executable,"-I","-B","-",str(EVIDENCE)]
start["command"]=command
(OUTPUT/"start.json").write_text(json.dumps(start,sort_keys=True,indent=2)+"\n")
(OUTPUT/"original-body.py").write_text(BODY)
print(json.dumps({"event":"START","start":start},sort_keys=True),flush=True)
env=dict(os.environ);env["PYTHONDONTWRITEBYTECODE"]="1"
t=time.monotonic()
with (OUTPUT/"stdout.log").open("wb") as out,(OUTPUT/"stderr.log").open("wb") as err:
    completed=subprocess.run(command,input=BODY.encode(),cwd=SOURCE,env=env,stdout=out,stderr=err,check=False)
elapsed=time.monotonic()-t
after=snapshot(); producer_unchanged=(EVIDENCE/"report.json").read_bytes()==raw
readback_path=EVIDENCE/"independent-readback.json"
readback_raw=readback_path.read_bytes() if readback_path.is_file() else None
readback=json.loads(readback_raw) if readback_raw is not None else None
result={"schema":"hepta.hia.independent-vm-original-source72-terminal.v2","start":start,"returncode":completed.returncode,"elapsed_seconds":elapsed,"source_after":after,"source_stable":after==before,"producer_report_unchanged":producer_unchanged,"original_heredoc_executed_unchanged":True,"stdout":pin((OUTPUT/"stdout.log").read_bytes()),"stderr":pin((OUTPUT/"stderr.log").read_bytes()),"readback":None if readback is None else {"pin":pin(readback_raw),"status":readback.get("status"),"suite":readback.get("suite"),"method_count":readback.get("method_count"),"ordered_ids":readback.get("ordered_ids"),"construction_scope":readback.get("construction_scope"),"whole_native_stack_qualified":readback.get("whole_native_stack_qualified")},"ended_time_ns":time.time_ns()}
passed=completed.returncode==0 and after==before and producer_unchanged and readback is not None and readback.get("status")=="PASS_READBACK_ONLY"
result["status"]="PASS_COMPLETE_ORIGINAL_READER" if passed else "FAIL_OR_HOLD"
(OUTPUT/"report.json").write_text(json.dumps(result,sort_keys=True,indent=2)+"\n")
print(json.dumps(result,sort_keys=True),flush=True)
raise SystemExit(0 if passed else (completed.returncode if completed.returncode else 1))
