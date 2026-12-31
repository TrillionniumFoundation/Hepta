from __future__ import annotations
import hashlib, json, os
from pathlib import Path
import subprocess, sys, time, traceback

ROOT=Path(sys.argv[1]).resolve(strict=True)
OUT=Path(sys.argv[2]).resolve(strict=True)
START=time.monotonic_ns()
def wire(value):
    return (json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
def create(path,raw):
    fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
    with os.fdopen(fd,"wb") as stream:
        if stream.write(raw)!=len(raw): raise ValueError("short evidence write")
        stream.flush();os.fsync(stream.fileno())
def pin(path,raw):
    return {"path":str(path),"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}
report={"schema":"hepta.audit.official-support-write-check-child.v1",
        "status":"FAIL","commands":[],"source":str(ROOT)}
try:
    for ordinal,arguments in enumerate((
        ["tools/generate_hia_selfhost_contract.py"],
        ["tools/generate_hia_selfhost_contract.py","--check"],
    )):
        command=[sys.executable,"-B",*arguments]
        started=time.monotonic_ns()
        result=subprocess.run(command,cwd=ROOT,env=dict(os.environ),
            stdout=subprocess.PIPE,stderr=subprocess.PIPE,check=False)
        elapsed=time.monotonic_ns()-started
        stdout=OUT/(str(ordinal)+".stdout.bin")
        stderr=OUT/(str(ordinal)+".stderr.bin")
        create(stdout,result.stdout);create(stderr,result.stderr)
        report["commands"].append({"ordinal":ordinal,"command":command,
            "arguments":arguments,"cwd":str(ROOT),"returncode":result.returncode,
            "elapsed_ns":elapsed,"stdout":pin(stdout,result.stdout),"stderr":pin(stderr,result.stderr)})
        if result.returncode!=0:
            raise ValueError("official support command failed: "+repr(command))
    report["status"]="PASS_OFFICIAL_SUPPORT_WRITE_AND_CHECK"
except BaseException as error:
    report["error"]=repr(error);report["traceback"]=traceback.format_exc()
    traceback.print_exc()
finally:
    report["elapsed_ns"]=time.monotonic_ns()-START
    create(OUT/"REPORT.json",wire(report))
    print(json.dumps(report,sort_keys=True),flush=True)
raise SystemExit(0 if report["status"]=="PASS_OFFICIAL_SUPPORT_WRITE_AND_CHECK" else 1)
