"""Observe one mathematical-only formal-source integration attempt."""
from __future__ import annotations
import hashlib
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import time
import traceback

ROOT=Path(__file__).resolve().parent
SOURCE=ROOT/"source"
TOOL=Path("/dev/shm/hia-selected-ssa-proof-38b4")
def pin(raw):
    return {"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}
def write(path,value):
    path.write_text(json.dumps(value,sort_keys=True,indent=2)+"\n")
def observe(entries,root):
    result,errors={},[]
    for row in entries:
        try:
            p=root/row["path"]; a=p.lstat()
            assert stat.S_ISREG(a.st_mode) and a.st_nlink==1
            digest=hashlib.sha256(); count=0
            with p.open("rb") as stream:
                for block in iter(lambda:stream.read(65536),b""):
                    digest.update(block); count+=len(block)
            keys=("st_dev","st_ino","st_mode","st_size","st_mtime_ns","st_ctime_ns","st_uid","st_gid","st_nlink")
            stamp={k:str(getattr(a,k)) for k in keys}
            assert stamp=={k:str(getattr(p.lstat(),k)) for k in keys}
            assert count==row["bytes"] and digest.hexdigest()==row["sha256"]
            result[row["path"]]={"bytes":count,"sha256":digest.hexdigest(),"physical":stamp}
        except BaseException as error:
            errors.append({"path":row["path"],"error":repr(error)})
    return {"files":result,"errors":errors}
def tool():
    raw=(TOOL/"TOOLCHAIN.json").read_bytes()
    assert hashlib.sha256(raw).hexdigest()=="2ed4983afe0027c0c87086c504ad091f63f6d9a95d83f3860620e754d5da463e"
    rows=[{"path":name,"bytes":row["bytes"],"sha256":row["sha256"]}
          for name,row in json.loads(raw)["files"].items()]
    assert len(rows)==781
    complete=observe(rows,TOOL/"toolchain")
    return {"files":len(complete["files"]),"errors":complete["errors"],
            "sha256":hashlib.sha256(json.dumps(complete["files"],sort_keys=True,separators=(",",":")).encode()).hexdigest()}
def run(argv,folder,env,timeout):
    folder.mkdir(mode=0o700)
    row={"argv":argv,"environment":env,"cwd":str(SOURCE),"timeout_seconds":timeout,
         "returncode":None,"timeout":False}
    stdout=stderr=b""; start=time.monotonic_ns()
    try:
        child=subprocess.run(argv,cwd=SOURCE,env=env,capture_output=True,timeout=timeout)
        row["returncode"]=child.returncode;stdout,stderr=child.stdout,child.stderr
    except subprocess.TimeoutExpired as error:
        row["timeout"]=True;stdout,stderr=error.stdout or b"",error.stderr or b""
        row["exception"]={"type":type(error).__name__,"message":str(error)}
    except BaseException as error:
        row["exception"]={"type":type(error).__name__,"message":str(error)}
    finally:
        row["elapsed_ns"]=str(time.monotonic_ns()-start)
        (folder/"stdout").write_bytes(stdout);(folder/"stderr").write_bytes(stderr)
        row["stdout"],row["stderr"]=pin(stdout),pin(stderr)
        row["within_stream_bound"]=len(stdout)+len(stderr)<=1048576
        write(folder/"PROCESS.json",row)
    return row,(stdout+stderr).decode("utf-8")
def main():
    output=ROOT/"attempt-001";output.mkdir(mode=0o700,exist_ok=False)
    input_raw=(ROOT/"INPUTS.json").read_bytes()
    inputs=json.loads(input_raw)
    observer_files=inputs["observer_files"]+[{"path":"INPUTS.json",**pin(input_raw)}]
    report={"schema":"hepta.audit.named-profile-source-integration-run.v1","passed":False,
            "source_candidate":inputs["source_commit"],"source_parent":inputs["parent_commit"],
            "source_subset_not_whole_checkout":True,"calls":{},"product_execution":False,
            "core_vm_execution":False,"native_execution":False,"new_workflow":False}
    failure=None
    try:
        report["observer_before"]=observe(observer_files,ROOT)
        assert not report["observer_before"]["errors"]
        report["source_before"]=observe(inputs["files"],SOURCE)
        report["toolchain_before"]=tool()
        assert not report["source_before"]["errors"] and not report["toolchain_before"]["errors"]
        env={"PATH":"/usr/bin:/bin","LANG":"C.UTF-8"}
        row,log=run([sys.executable,"-I","-S","-B",str(SOURCE/"tools/qualify_hia_selected_named_translation.py"),
                     "--lean",str(TOOL/"toolchain/bin/lean"),"--output-directory",str(output/"qualification")],
                    output/"qualifier-process",env,210)
        report["calls"]["qualifier"]=row
        assert row["returncode"]==0 and not row["timeout"] and row["within_stream_bound"]
        product=json.loads((output/"qualification/qualification.json").read_bytes())
        assert product["ok"] is True and product["status"]=="kernel_checked_translation"
        assert set(product["subjects"])=={"original","changed_source"} and product["negative"]["derived_not_production"] is True
        assert len(product["theorems"])==28
        testenv=dict(env,SELECTED_NAMED_EVIDENCE=str(output/"qualification"))
        row,log=run([sys.executable,"-I","-S","-B",str(ROOT/"run_data_tests.py")],
                    output/"data-evidence-controls",testenv,60)
        report["calls"]["data-evidence-controls"]=row
        assert row["returncode"]==0 and not row["timeout"] and row["within_stream_bound"]
        assert "Ran 11 tests" in log and "\nOK\n" in log and "skipped=" not in log
    except BaseException as error:
        failure={"type":type(error).__name__,"message":str(error)}
        report["exception"]=failure;traceback.print_exc()
    finally:
        report["observer_after"]=observe(observer_files,ROOT)
        report["source_after"]=observe(inputs["files"],SOURCE)
        try: report["toolchain_after"]=tool()
        except BaseException as error: report["toolchain_after"]={"errors":[{"error":repr(error)}]}
        report["observer_unchanged"]=report.get("observer_before")==report["observer_after"]
        report["source_unchanged"]=report.get("source_before")==report["source_after"]
        report["toolchain_unchanged"]=report.get("toolchain_before")==report["toolchain_after"]
        report["passed"]=(failure is None and set(report["calls"])=={"qualifier","data-evidence-controls"}
                          and report["observer_unchanged"] and not report["observer_after"]["errors"]
                          and report["source_unchanged"] and report["toolchain_unchanged"]
                          and not report["source_after"]["errors"] and not report["toolchain_after"].get("errors"))
        write(output/"RESULT.json",report)
    print(json.dumps({"passed":report["passed"],"output":str(output)}))
    return 0 if report["passed"] else 1
if __name__=="__main__":
    raise SystemExit(main())
