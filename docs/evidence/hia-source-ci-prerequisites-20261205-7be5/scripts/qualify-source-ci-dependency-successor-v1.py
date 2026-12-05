#!/usr/bin/env python3
from pathlib import Path
from hashlib import sha256
import ast,json,os,re,shlex,subprocess,sys,time,traceback
ROOT=Path("/home/qq/hia-release-7be5b2c0120d")
WORK=ROOT/"source-ci-dependencies-v1";SOURCE=WORK/"source"
OUT=WORK/"controls-v1";OUT.mkdir(mode=0o700)
VENV=WORK/"clean-ci-venv-v1"
PYTHON=str(ROOT/"python-3.12.14-relocated-v2/runtime/bin/python3.12")
VP=str(VENV/"bin/python3.12")
env=os.environ.copy()
for k in ("PYTHONPATH","PYTHONHOME","LD_LIBRARY_PATH"):env.pop(k,None)
env.update(PYTHONDONTWRITEBYTECODE="1",PIP_DISABLE_PIP_VERSION_CHECK="1",GIT_OPTIONAL_LOCKS="0")
changed=(".github/workflows/hia-native-source-derivation.yml","tools/hia_c2_source_history.py","tests/fixtures/hia_c2_source_history/successor_v1.json","tests/test_hia_c2_source_history.py")
before={name:(SOURCE/name).read_bytes() for name in changed}
def pin(raw):return {"bytes":len(raw),"sha256":sha256(raw).hexdigest()}
report={"schema":"hia.source-ci-pinned-dependency-controls.v1","passed":False,"qualification_granted":False,"started_unix_ns":time.time_ns(),"steps":[],"source":str(SOURCE),"source_before":{k:pin(v) for k,v in before.items()}}
def save():(OUT/"report.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n")
def call(name,argv,required=True):
 started=time.monotonic_ns()
 p=subprocess.run(argv,cwd=SOURCE,env=env,capture_output=True,timeout=300)
 (OUT/(name+".stdout")).write_bytes(p.stdout);(OUT/(name+".stderr")).write_bytes(p.stderr)
 row={"name":name,"argv":argv,"returncode":p.returncode,"wall_ns":time.monotonic_ns()-started,"stdout":pin(p.stdout),"stderr":pin(p.stderr)}
 report["steps"].append(row);save();print("CI_DEPENDENCY_CONTROL",name,p.returncode,flush=True)
 if required:assert p.returncode==0,(name,p.returncode,p.stderr.decode(errors="replace"))
 return p
save()
try:
 assert not VENV.exists()
 call("create-clean-venv",[PYTHON,"-I","-B","-m","venv",str(VENV)])
 original_selector="tests.test_hia_service_bootstrap_current_callers.ServiceBootstrapCurrentCallerTests.test_full_runtime_loader_retains_original_ids_and_all_nine_additions"
 gate=str(SOURCE/"tools/run_hia_unittest_gate.py")
 command=[VP,"-B",gate,original_selector]
 refused=call("before-setup-original-discovery",command,required=False)
 assert refused.returncode==1 and b"No module named 'jsonschema'" in refused.stderr
 assert re.search(rb"Ran 1 test in ",refused.stderr) and b"FAILED (errors=1)" in refused.stderr
 raw=(SOURCE/changed[0]).read_bytes()
 marker=b"      - name: Install pinned source test prerequisites\n"
 assert raw.count(marker)==1
 start=raw.index(marker);end=raw.index(b"      - ",start+len(marker))
 step=raw[start:end]
 run=step.split(b"        run: >\n",1)[1]
 args=shlex.split(b" ".join(line.strip() for line in run.splitlines()).decode())
 assert args[:6]==["python","-B","-m","pip","install","--no-deps"]
 expected=json.loads((ROOT/"source-workflow-prerequisites-v1/report.json").read_bytes())["pinned_versions"]
 assert {name:version for name,version in (x.split("==") for x in args[6:])}==expected
 args[0]=VP
 call("actual-workflow-pinned-setup",args)
 probe="import sys,json,importlib.metadata,z3; expected="+repr(expected)+"; actual={k:importlib.metadata.version(k) for k in expected}; assert sys.version_info[:3]==(3,12,14); assert actual==expected; assert z3.get_version_string()=='4.15.4'; print(json.dumps({'python':sys.version,'executable':sys.executable,'packages':actual,'z3_runtime':z3.get_version_string()}))"
 observed=call("actual-installed-pin-probe",[VP,"-I","-B","-c",probe])
 report["actual_environment"]=json.loads(observed.stdout)
 admitted=call("after-setup-original-discovery",command)
 assert re.search(rb"Ran 1 test in ",admitted.stderr) and re.search(rb"\nOK\s*$",admitted.stderr)
 control=call("full-original-history-workflow-and-new-controls",[VP,"-B",gate,"tests.test_hia_c2_source_history","tests.test_hia_front_word_c2_workflow"])
 counts=re.findall(rb"Ran ([0-9]+) tests in ",control.stderr)
 assert len(counts)==1 and re.search(rb"\nOK\s*$",control.stderr)
 report["history_workflow_controls"]=int(counts[0])
 assert report["history_workflow_controls"]>=18
 assert {name:(SOURCE/name).read_bytes() for name in changed}==before
 report["source_after"]={name:pin((SOURCE/name).read_bytes()) for name in changed}
 report["clean_environment_red_then_green_original_discovery"]=True
 report["actual_exact_yaml_setup_command_executed"]=True
 report["all_original_controls_retained"]=True
 report["source_unchanged_during_controls"]=True
 report["passed"]=True;save()
 print(json.dumps(report,sort_keys=True),flush=True)
except BaseException:
 report["error"]=traceback.format_exc();save();raise
