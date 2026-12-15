"""Observe one frozen Lean-only bridge input and its original dependencies."""
from __future__ import annotations
import hashlib
import json
from pathlib import Path
import re
import stat
import subprocess
import sys
import time
import traceback

ROOT=Path(__file__).resolve().parent
TOOL=Path("/dev/shm/hia-selected-ssa-proof-38b4")
ALLOWED={"propext","Quot.sound","Classical.choice"}
STAMP=("st_dev","st_ino","st_mode","st_size","st_mtime_ns","st_ctime_ns","st_uid","st_gid","st_nlink")

def pin(raw):
    return {"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}

def write(path,value):
    path.write_text(json.dumps(value,sort_keys=True,indent=2)+"\n")

def observe(entries,root):
    files,errors={},[]
    for row in entries:
        try:
            path=root/row["path"]
            before=path.lstat()
            assert stat.S_ISREG(before.st_mode) and before.st_nlink==1
            digest=hashlib.sha256();count=0
            with path.open("rb") as stream:
                for block in iter(lambda:stream.read(65536),b""):
                    digest.update(block);count+=len(block)
            stamp={key:str(getattr(before,key)) for key in STAMP}
            assert stamp=={key:str(getattr(path.lstat(),key)) for key in STAMP}
            assert count==row["bytes"] and digest.hexdigest()==row["sha256"]
            files[row["path"]]={"bytes":count,"sha256":digest.hexdigest(),"physical":stamp}
        except BaseException as error:
            errors.append({"path":row["path"],"type":type(error).__name__,"error":str(error)})
    return {"files":files,"errors":errors}

def support():
    raw=(TOOL/"TOOLCHAIN.json").read_bytes()
    assert pin(raw)=={"bytes":164748,"sha256":"2ed4983afe0027c0c87086c504ad091f63f6d9a95d83f3860620e754d5da463e"}
    table=json.loads(raw)["files"]
    rows=[{"path":name,"bytes":p["bytes"],"sha256":p["sha256"]} for name,p in table.items()]
    assert len(rows)==781
    actual=observe(rows,TOOL/"toolchain")
    digest=hashlib.sha256(json.dumps(actual["files"],sort_keys=True,separators=(",",":")).encode()).hexdigest()
    return {"manifest":pin(raw),"files":len(actual["files"]),"errors":actual["errors"],
            "observations_sha256":digest}

def axioms(text):
    result={}
    for name,used in re.findall(r"^'([^']+)' depends on axioms: \[([^\]]*)\]$",text,re.M):
        if name in result:raise ValueError("duplicate theorem: "+name)
        result[name]=[p.strip() for p in used.split(",") if p.strip()]
    for name in re.findall(r"^'([^']+)' does not depend on any axioms$",text,re.M):
        if name in result:raise ValueError("duplicate theorem: "+name)
        result[name]=[]
    return result

def run_kernel(path,output):
    argv=[str(TOOL/"toolchain/bin/lean"),str(path)]
    env={"PATH":"/usr/bin:/bin","LANG":"C.UTF-8","LEAN_SYSROOT":str(TOOL/"toolchain")}
    row={"argv":argv,"cwd":str(output),"environment":env,"timeout_seconds":60,
         "returncode":None,"timeout":False}
    stdout=stderr=b"";started=time.monotonic_ns()
    try:
        child=subprocess.run(argv,cwd=output,env=env,capture_output=True,timeout=60)
        row["returncode"]=child.returncode
        stdout,stderr=child.stdout,child.stderr
    except subprocess.TimeoutExpired as error:
        row["timeout"]=True
        stdout,stderr=error.stdout or b"",error.stderr or b""
        row["exception"]={"type":type(error).__name__,"message":str(error)}
    except BaseException as error:
        row["exception"]={"type":type(error).__name__,"message":str(error)}
    finally:
        row["elapsed_ns"]=str(time.monotonic_ns()-started)
        (output/"stdout").write_bytes(stdout);(output/"stderr").write_bytes(stderr)
        row["stdout"],row["stderr"]=pin(stdout),pin(stderr)
        row["within_stream_bound"]=len(stdout)+len(stderr)<=1048576
        write(output/"PROCESS.json",row)
    return row,(stdout+stderr).decode("utf-8")

def main():
    if len(sys.argv)!=2 or sys.argv[1]!="2":
        raise ValueError("this frozen observer admits only bridge attempt 002")
    output=ROOT/"attempt-002"
    output.mkdir(mode=0o700,exist_ok=False)
    input_raw=(ROOT/"INPUTS.json").read_bytes()
    inputs=json.loads(input_raw)
    entries=inputs["source_files"]+[inputs["observer"],{"path":"INPUTS.json",**pin(input_raw)}]
    report={"schema":"hepta.audit.selected-ssa-model-bridge-kernel.v1","attempt":2,"passed":False,
            "source_commits":inputs["source_commits"],"source_inputs":pin(input_raw),
            "original_theorem_count":58,"bridge_theorem_count":31,
            "expected_theorems":inputs["theorems"],"native_hia_execution":False,
            "vm_execution":False,"product_workflow":False,"python_exporter_proved":False,
            "json_parser_proved":False,"ISA_or_loaded_image_proved":False,
            "native_decide_used":False,"call":None}
    failure=None
    try:
        report["inputs_before"]=observe(entries,ROOT)
        report["toolchain_before"]=support()
        assert not report["inputs_before"]["errors"] and not report["toolchain_before"]["errors"]
        parts=[];names=[]
        copied=output/"inputs";copied.mkdir(mode=0o700)
        for row in inputs["source_files"]:
            raw=(ROOT/row["path"]).read_bytes()
            assert pin(raw)=={key:row[key] for key in ("bytes","sha256")}
            destination=copied/row["path"]
            destination.parent.mkdir(parents=True,exist_ok=True)
            destination.write_bytes(raw)
        for row in inputs["lean_sources"]:
            raw=(ROOT/row["path"]).read_bytes();source=raw.decode("utf-8")
            clean=re.sub(r"/\-.*?\-/","",source,flags=re.S)
            assert not re.search(r"\b(sorry|admit|axiom|unsafe|opaque|native_decide)\b",clean)
            assert not re.search(r"(?m)^\s*(#eval|run_cmd|initialize)\b",clean)
            declared=[row["namespace"]+"."+name for name in re.findall(r"^theorem\s+(\w+)",source,re.M)]
            assert declared==row["theorems"]
            names.extend(declared);parts.append(raw)
        assert names==inputs["theorems"] and len(names)==89 and len(set(names))==89
        assert names[:58]==inputs["original_theorems"]
        parts.append(("\n".join("#print axioms "+name for name in names)+"\n").encode())
        combined=b"\n".join(parts)
        assert pin(combined)==inputs["kernel_input"]
        (output/"input.lean").write_bytes(combined)
        report["kernel_input"]=pin(combined)
        row,log=run_kernel(output/"input.lean",output)
        report["call"]=row
        report["theorem_axioms"]=axioms(log)
        report["printed_exactly_all_theorems"]=set(report["theorem_axioms"])==set(names)
        report["only_standard_axioms"]=all(set(x)<=ALLOWED for x in report["theorem_axioms"].values())
        report["no_elaboration_errors"]="error:" not in log and "sorryAx" not in log
        assert row["returncode"]==0 and not row["timeout"] and row["within_stream_bound"], "Lean did not complete successfully"
        assert report["printed_exactly_all_theorems"] and report["only_standard_axioms"]
        assert report["no_elaboration_errors"]
    except BaseException as error:
        failure={"type":type(error).__name__,"message":str(error)}
        report["exception"]=failure
        traceback.print_exc()
    finally:
        report["inputs_after"]=observe(entries,ROOT)
        try:report["toolchain_after"]=support()
        except BaseException as error:
            report["toolchain_after"]={"errors":[{"type":type(error).__name__,"message":str(error)}]}
        report["inputs_unchanged"]=report.get("inputs_before")==report["inputs_after"]
        report["toolchain_unchanged"]=report.get("toolchain_before")==report["toolchain_after"]
        report["passed"]=(failure is None and report["call"] is not None
            and report["inputs_unchanged"] and not report["inputs_after"]["errors"]
            and report["toolchain_unchanged"] and not report["toolchain_after"].get("errors"))
        write(output/"RESULT.json",report)
    print(json.dumps({"passed":report["passed"],"output":str(output),
        "theorems":len(report.get("theorem_axioms",{})),"native_execution":False}))
    return 0 if report["passed"] else 1

if __name__=="__main__":
    raise SystemExit(main())
