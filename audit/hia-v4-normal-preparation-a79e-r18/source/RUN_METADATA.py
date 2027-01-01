#!/usr/bin/env python3
"""Bounded local inert Git/observer controls, not final-host tool qualification."""
import hashlib
import json
import os
from pathlib import Path
import signal
import stat
import subprocess
import sys
import time
import traceback
import zipfile

ROOT = Path(__file__).resolve().parent
OUTPUT = ROOT/"actual-metadata-r4"
START = time.monotonic_ns()
DEADLINE = START + 180_000_000_000
FIELDS=("st_dev","st_ino","st_mode","st_uid","st_gid","st_nlink","st_size","st_mtime_ns","st_ctime_ns")


def need(value,message):
    if not value:
        raise ValueError(message)


def wire(value):
    return (json.dumps(value,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()


def file(path):
    before=path.lstat();need(stat.S_ISREG(before.st_mode),"ordinary control input")
    raw=path.read_bytes();after=path.lstat()
    need(tuple(getattr(before,k) for k in FIELDS)==tuple(getattr(after,k) for k in FIELDS),"source changed")
    return {"path":str(path),"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),
            "native9":{k:getattr(before,k) for k in FIELDS}}


def save(path,raw):
    with path.open("xb") as output:
        output.write(raw);output.flush();os.fsync(output.fileno())
    need(path.read_bytes()==raw,"complete control evidence write")
    return file(path)


def main():
    need(not OUTPUT.exists(),"create-only metadata run")
    OUTPUT.mkdir(mode=0o700)
    source_paths=[ROOT/name for name in ("PREPARE.py","ADMIT_TOOLS.py","ASSEMBLE_REQUEST.py","BINDING.unbound.json","test_prepare.py","RUN_METADATA.py")]
    before={str(path):file(path) for path in source_paths}
    report={"schema":"hepta.audit.v4-create-only.actual-metadata.v1","status":"FAIL","actual_python":sys.version,
        "seconds":180,"cleanup_seconds":3,"outer_seconds":240,"started_ns":START,"deadline_ns":DEADLINE,
        "product_executions":0,"actual_final_host_tool_admission":False,"actual_core":None,"actual_runtime":None,
        "source_before":before,"source_after":{},"closure":[],"error":None,"command":None,
        "initial_development_run":{"tests":32,"errors":1,"reason":"inert Carrier remote was shallow; original strict fsck correctly refused missing history","qualification":False}}
    process=None
    cleanup_deadline=None
    def cleanup_live_child():
        nonlocal cleanup_deadline
        if cleanup_deadline is None:
            cleanup_deadline=time.monotonic_ns()+3_000_000_000
            command["cleanup_deadline_ns"]=cleanup_deadline
        need(time.monotonic_ns()<cleanup_deadline,"original control cleanup deadline expired")
        need(os.getpgid(process.pid)==process.pid,"original live process group")
        os.killpg(process.pid,signal.SIGKILL)
        remaining=(cleanup_deadline-time.monotonic_ns())/1e9
        need(remaining>0,"original control cleanup deadline expired after signal")
        process.wait(timeout=remaining)
    command={"argv":[sys.executable,"-I","-B",str(ROOT/"test_prepare.py")],"cwd":str(ROOT),
        "environment":{"HOME":os.environ.get("HOME","/tmp"),"PATH":os.environ["PATH"],"LANG":"C.UTF-8",
            "LC_ALL":"C.UTF-8","TMPDIR":str(ROOT/"fixtures"),"PYTHONDONTWRITEBYTECODE":"1","HIA_PREPARE_KEEP_FIXTURES":"1"},
        "timeout_seconds":180,"cleanup_seconds":3,"returncode":None,"timed_out":False,"cleanup":[]}
    save(OUTPUT/"REQUEST.json",wire(command))
    try:
        with (OUTPUT/"stdout").open("xb") as out,(OUTPUT/"stderr").open("xb") as err:
            process=subprocess.Popen(command["argv"],cwd=ROOT,env=command["environment"],stdout=out,stderr=err,
                stdin=subprocess.DEVNULL,start_new_session=True)
            command["pid"]=process.pid
            try:
                process.wait(timeout=max(.001,(DEADLINE-time.monotonic_ns())/1e9))
            except subprocess.TimeoutExpired:
                command["timed_out"]=True
                if process.poll() is None:
                    cleanup_live_child()
            command["returncode"]=process.returncode
        need(command["returncode"]==0 and not command["timed_out"],"actual inert metadata methods failed")
        report["status"]="PASS_METADATA_FIXTURES_ONLY"
    except BaseException as error:
        report["error"]={"type":type(error).__name__,"message":str(error),"traceback":traceback.format_exc()}
    finally:
        if process is not None:
            command["returncode"]=process.returncode
            try:
                if process.poll() is None:
                    cleanup_live_child()
                try:os.waitpid(process.pid,os.WNOHANG)
                except ChildProcessError:command["ECHILD"]=True
                else:raise ValueError("direct child still waitable")
            except BaseException as error:command["cleanup"].append({"reap":repr(error)})
            try:
                os.killpg(process.pid,0)
            except ProcessLookupError:command["group_absent"]=True
            except BaseException as error:command["cleanup"].append({"group_unconfirmed":repr(error)})
            else:command["cleanup"].append({"group_unconfirmed":"group exists, no late signal"})
        for name in ("stdout","stderr"):
            try:command[name]=file(OUTPUT/name)
            except BaseException as error:command["cleanup"].append({name:repr(error)})
        for path in source_paths:
            try:
                report["source_after"][str(path)]=file(path)
                need(report["source_after"][str(path)]==before[str(path)],"complete control source changed")
            except BaseException as error:report["closure"].append({"path":str(path),"error":repr(error)})
        report["command"]=command
        report["finished_ns"]=time.monotonic_ns();report["elapsed_seconds"]=(report["finished_ns"]-START)/1e9
        if report["closure"] or command["cleanup"] or report["finished_ns"]>=DEADLINE:report["status"]="FAIL"
        report_ref=save(OUTPUT/"REPORT.json",wire(report))
        final={"schema":report["schema"]+".terminal","status":report["status"],"report":report_ref,
               "finished_ns":time.monotonic_ns(),"deadline_ns":DEADLINE,"product_executions":0}
        save(OUTPUT/"FINAL.json",wire(final))
    print(wire(final).decode(),end="",flush=True)
    return 0 if report["status"]=="PASS_METADATA_FIXTURES_ONLY" and time.monotonic_ns()<DEADLINE else 1


if __name__=="__main__":
    raise SystemExit(main())
