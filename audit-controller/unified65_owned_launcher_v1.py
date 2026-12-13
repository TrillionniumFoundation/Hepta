"""One fixed materialization/Core owner. Capture is a separate outer observation."""
from __future__ import annotations
import hashlib,importlib.util,json,os,sys,time
from pathlib import Path
os.umask(0o077)
path=Path(sys.argv[1]);raw=path.read_bytes()
if hashlib.sha256(raw).hexdigest()!=sys.argv[2]:raise SystemExit("exact phase binding SHA differs")
b=json.loads(raw);phase=b["phase"];source=Path(b["source"]);output=Path(b["output"])
if phase not in ("materialize","core") or b["qualification_seconds"]!=180 or b["cleanup_seconds"]!=3:
    raise SystemExit("fixed independent phase and180+3 required")
if output.exists():raise SystemExit("new phase output required")
for row in b["methods"]:
    data=Path(row["path"]).read_bytes()
    if len(data)!=row["bytes"] or hashlib.sha256(data).hexdigest()!=row["sha256"]:
        raise SystemExit("frozen method differs")
owner=Path(b["owner_path"])
if hashlib.sha256(owner.read_bytes()).hexdigest()!=b["owner_sha256"]:
    raise SystemExit("original owner bytes differ")
if any(k.startswith("HEPTA_HIA_") and k.endswith("_MANIFEST") for k in os.environ):
    raise SystemExit("ambient native selection is rejected")
output.mkdir(mode=0o700);(output/"tmp").mkdir();(output/"binding-original.json").write_bytes(raw)
spec=importlib.util.spec_from_file_location("unified65_original_process_owner",owner)
module=importlib.util.module_from_spec(spec);sys.modules[spec.name]=module;spec.loader.exec_module(module)
env=dict(b["expected_environment"],PYTHONDONTWRITEBYTECODE="1",TMPDIR=str(output/"tmp"))
started=time.monotonic()
owned=module.run_owned([sys.executable,"-I","-B",b["workload"],str(path),sys.argv[2]],
    cwd=source,env=env,stdout_path=output/"workload.stdout",stderr_path=output/"workload.stderr",
    receipt_path=output/"process-owner.json",qualification_seconds=180,cleanup_seconds=3)
(output/"owned-result.json").write_text(json.dumps(owned,indent=2,sort_keys=True)+"\n")
summary_path=output/"qualification-summary.json"
summary=json.loads(summary_path.read_bytes()) if summary_path.is_file() else None
accepted=(owned.get("status")=="OWNED_PROCESS_COMPLETED" and owned.get("returncode")==0
    and owned.get("supervisor_returncode")==0 and owned.get("timed_out") is False
    and owned.get("exit_observed_before_deadline") is True
    and owned.get("qualification_seconds")==180 and owned.get("cleanup_seconds")==3
    and owned.get("cleanup",{}).get("complete") is True
    and owned.get("cleanup",{}).get("leader_reaped") is True
    and owned.get("cleanup",{}).get("observed_echild") is True
    and type(summary) is dict and summary.get("status")=="passed"
    and summary.get("binding_sha256")==sys.argv[2])
if phase=="materialize":
    accepted=accepted and summary.get("subject_tree")==b["subject"]["tree"] and summary.get("donor_unchanged") is True and summary.get("generation_commands")==9 and summary.get("qualification_pass") is False
else:
    accepted=accepted and summary.get("tree")==b["source_tree"] and summary.get("full_core_command_exit")==0 and summary.get("full_core_result",{}).get("status")=="PASS" and summary.get("source_unchanged") is True and summary.get("raw_head_index_and_semantic_tree_unchanged") is True
result={"schema":"hepta.audit.unified65-owned-launcher.v1","status":"passed" if accepted else "failed",
    "phase":phase,"qualification_seconds":180,"cleanup_seconds":3,"binding_sha256":sys.argv[2],
    "summary_sha256":hashlib.sha256(summary_path.read_bytes()).hexdigest() if summary_path.is_file() else None,
    "owned_result_sha256":hashlib.sha256((output/"owned-result.json").read_bytes()).hexdigest(),
    "owner_status":owned.get("status"),"owner_returncode":owned.get("returncode"),
    "seconds":time.monotonic()-started,"scope":"BYTE_EXACT_MATERIALIZATION_ONLY" if phase=="materialize" else "FULL_CORE_SOURCE_CHECK_ONLY",
    "native_module_tests_executed":0,"solver_executed":False}
(output/"launcher-summary.json").write_text(json.dumps(result,indent=2,sort_keys=True)+"\n")
print(json.dumps(result,sort_keys=True),flush=True)
raise SystemExit(0 if accepted else 1)
