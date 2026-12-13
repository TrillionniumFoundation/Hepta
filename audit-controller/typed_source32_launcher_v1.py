from __future__ import annotations
import hashlib,json,os,sys,time
from pathlib import Path
os.umask(0o077)
binding_path=Path(sys.argv[1])
raw=binding_path.read_bytes()
if hashlib.sha256(raw).hexdigest()!=sys.argv[2]:raise SystemExit("binding SHA differs")
binding=json.loads(raw)
source=Path(binding["source"])
output=Path(binding["output"])
if output.exists():raise SystemExit("attempt output already exists")
for row in binding["methods"]:
    data=Path(row["path"]).read_bytes()
    if len(data)!=row["bytes"] or hashlib.sha256(data).hexdigest()!=row["sha256"]:
        raise SystemExit("frozen method differs")
owner=source/"tools/hia_selfhost_process_owner.py"
if hashlib.sha256(owner.read_bytes()).hexdigest()!=binding["owner_sha256"]:
    raise SystemExit("official owner identity differs")
output.mkdir(mode=0o700)
(output/"tmp").mkdir()
(output/"binding-original.json").write_bytes(raw)
sys.path.insert(0,str(source))
from tools.hia_selfhost_process_owner import run_owned
if Path(sys.modules["tools.hia_selfhost_process_owner"].__file__).resolve()!=owner.resolve():
    raise SystemExit("official owner import location differs")
if any(key.startswith("HEPTA_HIA_") and key.endswith("_MANIFEST") for key in os.environ):
    raise SystemExit("ambient owner selection is not silently cleared")
environment=dict(os.environ,PYTHONDONTWRITEBYTECODE="1",TMPDIR=str(output/"tmp"))
started=time.monotonic()
result=run_owned([sys.executable,"-I","-B",binding["workload"],str(binding_path),sys.argv[2]],
    cwd=source,env=environment,stdout_path=output/"workload.stdout",
    stderr_path=output/"workload.stderr",receipt_path=output/"process-owner.json",
    qualification_seconds=120,cleanup_seconds=3)
(output/"owned-result.json").write_text(json.dumps(result,indent=2,sort_keys=True)+"\n")
summary_path=output/"qualification-summary.json"
summary=json.loads(summary_path.read_text()) if summary_path.is_file() else None
passed=(result.get("status")=="OWNED_PROCESS_COMPLETED" and result.get("returncode")==0
    and result.get("exit_observed_before_deadline") is True and result.get("timed_out") is False
    and result.get("supervisor_returncode")==0 and result.get("cleanup",{}).get("complete") is True
    and result.get("cleanup",{}).get("observed_echild") is True
    and result.get("cleanup",{}).get("leader_reaped") is True
    and type(summary) is dict and summary.get("status")=="passed"
    and summary.get("tests_run")==binding["test_count"]
    and summary.get("source_unchanged") is True
    and summary.get("raw_head_index_and_semantic_tree_unchanged") is True
)
receipt={"schema":"hepta.audit.typed-module-integration-source-owned-result.v1",
    "status":"passed" if passed else "failed","source_tree":binding["source_tree"],
    "test_count":binding["test_count"],"qualification_seconds":120,"cleanup_seconds":3,
    "owner_status":result.get("status"),"owner_returncode":result.get("returncode"),
    "summary_sha256":hashlib.sha256(summary_path.read_bytes()).hexdigest() if summary_path.is_file() else None,
    "owned_result_sha256":hashlib.sha256((output/"owned-result.json").read_bytes()).hexdigest(),
    "wall_seconds":time.monotonic()-started,"native_qualification_performed":False,
    "source_manifest_sha256":binding["source_manifest"]["sha256"]}
(output/"launcher-summary.json").write_text(json.dumps(receipt,indent=2,sort_keys=True)+"\n")
print(json.dumps(receipt,sort_keys=True),flush=True)
raise SystemExit(0 if passed else 1)
