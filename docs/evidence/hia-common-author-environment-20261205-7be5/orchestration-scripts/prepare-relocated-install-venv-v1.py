#!/usr/bin/env python3
from pathlib import Path
from hashlib import sha256
import json,os,subprocess,sys,time,traceback
ROOT=Path("/home/qq/hia-release-7be5b2c0120d")
OUT=ROOT/"native-install-prerequisites-relocated-v1"
OUT.mkdir(mode=0o700)
VENV=ROOT/"native-install-venv-relocated-v1"
CONFIG=ROOT/"python-3.12.14-relocated-v2/report.json"
config=json.loads(CONFIG.read_bytes())
assert config["passed"] and config["original_files_unchanged"]
assert all(c["all_executable_load_segment_bytes_identical"] for c in config["changes"])
PYTHON=config["python_executable"]
ENV=os.environ.copy();ENV.pop("PYTHONHOME",None);ENV.pop("PYTHONPATH",None);ENV.pop("LD_LIBRARY_PATH",None)
ENV["PYTHONDONTWRITEBYTECODE"]="1";ENV["PIP_DISABLE_PIP_VERSION_CHECK"]="1"
expected={"attrs":"26.1.0","jsonschema":"4.26.0","jsonschema-specifications":"2025.9.1",
 "packaging":"26.4","pip":"25.0.1","referencing":"0.37.0","rpds-py":"2026.9.1",
 "setuptools":"78.1.1","typing_extensions":"4.16.0","wheel":"0.46.3"}
report={"schema":"hia.exact-relocated-python-install-prerequisites.v1","passed":False,
 "python_runtime_report":str(CONFIG),"python_runtime_report_sha256":sha256(CONFIG.read_bytes()).hexdigest(),
 "venv":str(VENV),"pinned_versions":expected,"qualification_performed":False,"steps":[],"started_unix_ns":time.time_ns()}
def pin(b):return {"bytes":len(b),"sha256":sha256(b).hexdigest()}
def save():(OUT/"report.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n")
def call(name,args,env=ENV):
 p=subprocess.run(args,env=env,capture_output=True,timeout=240)
 (OUT/(name+".stdout")).write_bytes(p.stdout);(OUT/(name+".stderr")).write_bytes(p.stderr)
 report["steps"].append({"name":name,"argv":list(map(str,args)),"returncode":p.returncode,"stdout":pin(p.stdout),"stderr":pin(p.stderr)})
 save();assert p.returncode==0,(name,p.returncode,p.stderr.decode(errors="replace"))
 return p.stdout
save()
try:
 assert not VENV.exists()
 call("venv",[PYTHON,"-I","-B","-m","venv",str(VENV)])
 VP=str(VENV/"bin/python3.12")
 call("install",[VP,"-I","-B","-m","pip","install","--no-input","--disable-pip-version-check","--no-deps","--report",str(OUT/"pip-report.json"),*[name+"=="+version for name,version in expected.items()]])
 code="import sys,json,importlib.metadata; expected="+repr(expected)+"; actual={k:importlib.metadata.version(k) for k in expected}; assert sys.version_info[:3]==(3,12,14); assert actual==expected; print(json.dumps({'python':sys.version,'executable':sys.executable,'prefix':sys.prefix,'packages':actual}))"
 out=call("probe",[VP,"-I","-B","-c",code],{"PATH":""})
 report["probe"]=json.loads(out);report["python_executable"]=VP
 assert report["probe"]["prefix"]==str(VENV)
 call("freeze",[VP,"-I","-B","-m","pip","freeze","--all"],{"PATH":""})
 report["passed"]=True;save()
 print(json.dumps(report,sort_keys=True),flush=True)
except BaseException:
 report["error"]=traceback.format_exc();save();raise
