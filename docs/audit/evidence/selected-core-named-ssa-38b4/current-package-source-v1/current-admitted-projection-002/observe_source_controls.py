#!/usr/bin/env python3
"""One bounded portable-Python source-control attempt, not a product gate."""
import errno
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

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / "source"
OUT = ROOT / "source-controls-attempt001"
CAP = 60
CLEANUP = 3
CHILD = r"""
import hashlib,json,os,pathlib,sys,unittest
root=pathlib.Path(sys.argv[1]);out=pathlib.Path(sys.argv[2])
sys.path.insert(0,str(root))
from hepta import hia_native_helpers as helpers
from hepta import hia_default_native_pin as pin
from hepta.hia_program import _VERIFIED_ADMISSION
def portable():
    return (pin.RELEASE_PIN is None and not helpers.native_helpers_scope_active()
            and _VERIFIED_ADMISSION.get() is None
            and not any(k.startswith('HEPTA_HIA_') for k in os.environ))
assert portable(), 'source-only attempt requires unselected portable authority'
sys.path.insert(0,str(root/'tests'))
suite=unittest.defaultTestLoader.loadTestsFromName('test_hia_admitted_core_projection.ReturnedLoanSignatureTests')
result=unittest.TextTestRunner(verbosity=2).run(suite)
loaded=[]
for name,module in sorted(sys.modules.items()):
    file=getattr(module,'__file__',None)
    if file:
        p=pathlib.Path(file)
        if p.is_relative_to(root):
            raw=p.read_bytes()
            loaded.append({'module':name,'path':str(p.relative_to(root)),
                'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()})
record={'testsRun':result.testsRun,'failures':len(result.failures),'errors':len(result.errors),
    'skipped':len(result.skipped),'portable_selection_before_and_after':portable(),
    'loaded_source_files':loaded,'executed_code_attested':False,
    'target_execution_requested':False,'native_product_gate':False}
(out/'UNIT_RESULT.json').write_text(json.dumps(record,indent=2)+'\n')
assert portable(), 'portable authority changed during source controls'
sys.exit(0 if result.wasSuccessful() and result.testsRun==1 and not result.skipped else 1)
"""

def pin(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
            "git_blob": hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()}


def snapshot():
    files, errors = {}, {}
    for path in sorted(SOURCE.rglob("*")):
        if path.is_dir():
            continue
        name = str(path.relative_to(SOURCE))
        try:
            before = path.lstat()
            if not stat.S_ISREG(before.st_mode) or before.st_nlink != 1:
                raise ValueError("nonregular or multilink source")
            raw = path.read_bytes()
            after = path.lstat()
            def stamp(s):
                return [s.st_dev,s.st_ino,s.st_mode,s.st_nlink,s.st_uid,s.st_gid,
                        s.st_size,s.st_mtime_ns,s.st_ctime_ns]
            if stamp(before) != stamp(after):
                raise ValueError("source changed during read")
            files[name] = {**pin(raw), "physical": stamp(after)}
        except BaseException as error:
            errors[name] = {"type":type(error).__name__,"message":str(error)}
    return {"files":files,"errors":errors}


def group_exists(pid):
    try:
        os.killpg(pid, 0)
    except ProcessLookupError:
        return False
    return True


def main():
    OUT.mkdir(mode=0o700)
    before = snapshot()
    (OUT/"BEFORE.json").write_text(json.dumps(before,indent=2)+"\n")
    row = {"schema":"hepta.current-projection-source-controls-process.v1",
           "budget_seconds":CAP,"term_seconds":CLEANUP,"kill_seconds":CLEANUP,
           "target_execution_requested":False,"product_gate":False}
    process = None
    started = time.monotonic_ns()
    try:
        if before["errors"]:
            raise ValueError("initial source observation failed")
        env = {k:v for k,v in os.environ.items() if not k.startswith("HEPTA_HIA_")}
        argv = [sys.executable,"-I","-S","-B","-c",CHILD,str(SOURCE),str(OUT)]
        row["argv"] = argv
        with (OUT/"stdout").open("xb") as stdout, (OUT/"stderr").open("xb") as stderr:
            process = subprocess.Popen(argv,cwd=str(SOURCE),env=env,stdin=subprocess.DEVNULL,
                                       stdout=stdout,stderr=stderr,start_new_session=True)
            row["pid"] = process.pid
            try:
                row["returncode"] = process.wait(timeout=CAP)
                row["timed_out"] = False
            except subprocess.TimeoutExpired:
                row["timed_out"] = True
            row["group_present_after_wait"] = group_exists(process.pid)
    except BaseException as error:
        row["exception"] = {"type":type(error).__name__,"message":str(error),
                            "traceback":traceback.format_exc()}
    finally:
        if process is not None:
            if group_exists(process.pid):
                try: os.killpg(process.pid, signal.SIGTERM)
                except ProcessLookupError: pass
                try: process.wait(timeout=CLEANUP)
                except subprocess.TimeoutExpired:
                    try: os.killpg(process.pid, signal.SIGKILL)
                    except ProcessLookupError: pass
                    try: process.wait(timeout=CLEANUP)
                    except subprocess.TimeoutExpired: row["cleanup_timeout"] = True
            row["returncode"] = process.poll()
            row["root_reaped"] = process.returncode is not None
            row["group_absent_after_cleanup"] = not group_exists(process.pid)
            try:
                waited = os.waitpid(-process.pid, os.WNOHANG)
                row["wait_after_reap"] = list(waited)
                row["echild_after_reap"] = False
            except ChildProcessError:
                row["echild_after_reap"] = True
        row["elapsed_ns"] = time.monotonic_ns() - started
        after = snapshot()
        (OUT/"AFTER.json").write_text(json.dumps(after,indent=2)+"\n")
        row["source_before"] = pin((OUT/"BEFORE.json").read_bytes())
        row["source_after"] = pin((OUT/"AFTER.json").read_bytes())
        row["source_unchanged"] = before == after and not before["errors"] and not after["errors"]
        for name in ("stdout","stderr","UNIT_RESULT.json"):
            path = OUT/name
            if path.exists(): row[name] = pin(path.read_bytes())
        row["success"] = (row.get("returncode")==0 and not row.get("timed_out",True)
            and "exception" not in row and not row.get("group_present_after_wait",True)
            and row.get("root_reaped",False) and row.get("group_absent_after_cleanup",False)
            and row.get("echild_after_reap",False) and row["source_unchanged"])
        (OUT/"RESULT.json").write_text(json.dumps(row,indent=2)+"\n")
    print(json.dumps({k:row.get(k) for k in ("success","returncode","timed_out","elapsed_ns","source_unchanged")},sort_keys=True))
    return 0 if row["success"] else 1

if __name__ == "__main__":
    raise SystemExit(main())
