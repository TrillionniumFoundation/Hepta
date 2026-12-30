import base64, hashlib, json, os, stat, sys, time
from pathlib import Path
START=time.monotonic_ns()
ROOT=Path(sys.argv[1]).resolve(strict=True)
def pin(raw): return {"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}
def emit(name):
    path=ROOT/name
    if not path.exists(): return None
    before=path.lstat()
    if not stat.S_ISREG(before.st_mode): raise ValueError("ordinary artifact member required")
    raw=path.read_bytes();after=path.lstat()
    if (before.st_dev,before.st_ino,before.st_size,before.st_mtime_ns,before.st_ctime_ns)!=(after.st_dev,after.st_ino,after.st_size,after.st_mtime_ns,after.st_ctime_ns):
        raise ValueError("artifact changed during complete read")
    value=pin(raw);data=base64.b64encode(raw).decode()
    parts=[data[i:i+4096] for i in range(0,len(data),4096)] or [""]
    print("HIA_ARTIFACT_SOURCE_FILE "+json.dumps({"relative_path":name,"pin":value,"count":len(parts)},sort_keys=True),flush=True)
    for i,part in enumerate(parts):
        print("HIA_ARTIFACT_SOURCE_FILE_CHUNK "+json.dumps({"relative_path":name,"index":i,"count":len(parts),"base64":part},sort_keys=True),flush=True)
    return value
selected=["REPORT.json","INPUT.json","DERIVED.json","generation/REPORT.json",
          "generation/published-golden/REPORT.json","generation/published-golden/stdout.bin",
          "generation/published-golden/stderr.bin","generation/candidate-generation/REPORT.json",
          "generation/candidate-generation/stdout.bin","generation/candidate-generation/stderr.bin"]
for phase in ("generation-owner","authors-owner"):
    selected.extend(phase+"/"+name for name in ("owner.json","owner.json.request.json","owner.json.stdout.log",
        "owner.json.stderr.log","stdout.bin","stderr.bin","RETURNED.json"))
found={name:result for name in selected if (result:=emit(name)) is not None}
summary={"schema":"hepta.audit.retained-source-failure-readback.v1","source_run_id":52857142503,
         "source_job_id":163629192782,"source_conclusion":"failure","files":found,
         "project_executions":0,"native_calls":0,"elapsed_ns":time.monotonic_ns()-START}
if summary["elapsed_ns"]>60_000_000_000: raise ValueError("metadata readback60 elapsed")
print("HIA_ARTIFACT_SOURCE_READBACK "+json.dumps(summary,sort_keys=True),flush=True)
