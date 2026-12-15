"""Observe one current-main mathematical-only binding attempt."""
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
SOURCE=ROOT/"candidate"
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
POSITIVE_FILES = (
    "raw.core.json", "canonical.core.json", "checked-document.json",
    "production-export.lean", "production-map.json", "named-source.json",
    "actual-target.json", "actual-target.lean", "retained-named-input.lean",
    "ssa-certificate.lean", "input.lean", "PROCESS.json", "stdout", "stderr",
)
NEGATIVE_FILES = (
    "derived-target.lean", "retained-raw.core.json",
    "retained-production-map.json", "retained-named-input.lean",
    "ssa-certificate.lean", "input.lean", "PROCESS.json", "stdout", "stderr",
)
ARTIFACT_PATHS = frozenset(
    [subject+"/"+name for subject in ("original","changed_source") for name in POSITIVE_FILES]
    +["intentional-target-mismatch/"+name for name in NEGATIVE_FILES]
    +["qualification.json"]
)
assert len(ARTIFACT_PATHS)==38

def observe_artifacts(root):
    """Observe every output separately; keep physical and content observations."""
    files,errors={},[]
    try:
        initial=root.lstat()
        assert stat.S_ISDIR(initial.st_mode) and not root.is_symlink()
        paths=sorted(root.rglob("*"))
    except BaseException as error:
        return {"files":files,"errors":[{"path":".","error":repr(error)}]}
    for path in paths:
        relative=path.relative_to(root).as_posix()
        try:
            before=path.lstat()
            if stat.S_ISDIR(before.st_mode):
                continue
            assert stat.S_ISREG(before.st_mode) and before.st_nlink==1
            digest=hashlib.sha256()
            git=hashlib.sha1(b"blob "+str(before.st_size).encode()+b"\0")
            size=0
            with path.open("rb") as stream:
                for block in iter(lambda:stream.read(65536),b""):
                    digest.update(block);git.update(block);size+=len(block)
            keys=("st_dev","st_ino","st_mode","st_size","st_mtime_ns","st_ctime_ns","st_uid","st_gid","st_nlink")
            stamp={key:str(getattr(before,key)) for key in keys}
            assert stamp=={key:str(getattr(path.lstat(),key)) for key in keys}
            assert size==before.st_size
            files[relative]={"bytes":size,"sha256":digest.hexdigest(),
                             "git_blob":git.hexdigest(),"physical":stamp}
        except BaseException as error:
            errors.append({"path":relative,"error":repr(error)})
    return {"files":files,"errors":errors}

def artifact_contents(observation):
    return {path:{key:row[key] for key in ("bytes","sha256","git_blob")}
            for path,row in observation["files"].items()}

def python_host():
    return {"executable":sys.executable,"version":sys.version,
            "implementation":sys.implementation.name,
            "cache_tag":sys.implementation.cache_tag,"platform":sys.platform}

def main():
    output=ROOT/"attempt-001";output.mkdir(mode=0o700,exist_ok=False)
    input_raw=(ROOT/"INPUTS.json").read_bytes()
    inputs=json.loads(input_raw)
    observer_files=inputs["observer_files"]+[{"path":"INPUTS.json",**pin(input_raw)}]
    report={"schema":"hepta.audit.selected-main-model-bridge-profile-run.v1","passed":False,
            "source_candidate":inputs["source_commit"],"source_parent":inputs["parent_commit"],
            "source_subset_not_whole_checkout":True,"calls":{},
            "core_vm_execution":False,"native_execution":False,"new_workflow":False,
            "expected_lean_calls":3,"expected_theorem_outputs_per_positive":96,
            "expected_data_and_evidence_methods":8,
            "qualifier_outer_seconds":210,"controls_outer_seconds":60,
            "per_lean_seconds":60,
            "completed_stream_acceptance_bytes":1048576,
            "live_stream_hard_kill_claimed":False,
            "output_physical_identity_across_controls_claimed":False}
    failure=None
    qualification=output/"qualification"
    try:
        assert inputs["source_commit"]=="f15cb510f3a1d741c5f317e5a2cd0836d051b591"
        assert inputs["source_tree"]=="e878509bac4ada4cefbbecd41fb2e711e101a145"
        assert inputs["parent_commit"]=="9821f0f6e07612eab26e564580aa465ecda02eb0"
        assert len(inputs["files"])==43
        report["python_host_before"]=python_host()
        assert report["python_host_before"]==inputs["python_host"]
        assert sys.flags.isolated==sys.flags.no_site==sys.flags.ignore_environment==1
        assert sys.dont_write_bytecode and sys.pycache_prefix is None
        report["observer_before"]=observe(observer_files,ROOT)
        assert not report["observer_before"]["errors"]
        report["source_before"]=observe(inputs["files"],SOURCE)
        report["toolchain_before"]=tool()
        assert not report["source_before"]["errors"] and not report["toolchain_before"]["errors"]
        env={"PATH":"/usr/bin:/bin","LANG":"C.UTF-8"}
        row,log=run([sys.executable,"-I","-S","-B",str(SOURCE/"tools/qualify_hia_selected_main_model_bridge.py"),
                     "--lean",str(TOOL/"toolchain/bin/lean"),"--output-directory",str(qualification)],
                    output/"qualifier-process",env,210)
        report["calls"]["qualifier"]=row
        assert row["returncode"]==0 and not row["timeout"] and row["within_stream_bound"], "qualifier process rejected"
        product=json.loads((qualification/"qualification.json").read_bytes())
        assert product["ok"] is True and product["status"]=="kernel_checked_model_bridge"
        assert product["schema"]=="hepta.hia.selected-model-bridge.main.v1"
        assert product["claims"]["executed_python_code_attested"] is False
        assert product["checker_source_observation"]["executed_python_code_attested"] is False
        assert len(product["checker_source_observation"]["files"])==13
        assert set(product["subjects"])=={"original","changed_source"} and product["negative"]["derived_not_production"] is True
        assert len(product["theorems"])==len(set(product["theorems"]))==96
        actual=[product["subjects"]["original"]["process"],
                product["subjects"]["changed_source"]["process"],
                product["negative"]["process"]]
        assert [item["returncode"] for item in actual]==[0,0,1]
        assert all(item["timeout_seconds"]==60 and item["timeout"] is False
                   and "exception" not in item for item in actual)
        report["actual_lean_processes"]=[{"argv":item["argv"],"returncode":item["returncode"],
                                        "timeout_seconds":item["timeout_seconds"]} for item in actual]
        report["artifacts_before_controls"]=observe_artifacts(qualification)
        assert not report["artifacts_before_controls"]["errors"]
        assert set(report["artifacts_before_controls"]["files"])==ARTIFACT_PATHS
        testenv=dict(env,SELECTED_MAIN_MODEL_BRIDGE_EVIDENCE=str(qualification))
        row,log=run([sys.executable,"-I","-S","-B",str(ROOT/"run_data_tests.py")],
                    output/"data-evidence-controls",testenv,60)
        report["calls"]["data-evidence-controls"]=row
        assert row["returncode"]==0 and not row["timeout"] and row["within_stream_bound"], "data/evidence controls rejected"
        assert "Ran 8 tests" in log and "\nOK\n" in log and "skipped=" not in log
    except BaseException as error:
        failure={"type":type(error).__name__,"message":str(error)}
        report["exception"]=failure;traceback.print_exc()
    finally:
        # Output negative controls intentionally rewrite and restore data.
        # Require exact content restoration, while recording physical changes.
        report["artifacts_after_controls"]=observe_artifacts(qualification)
        before=report.get("artifacts_before_controls")
        after=report["artifacts_after_controls"]
        report["artifact_bytes_restored"]=(before is not None and not before["errors"]
            and not after["errors"] and set(before["files"])==set(after["files"])==ARTIFACT_PATHS
            and artifact_contents(before)==artifact_contents(after))
        report["output_physical_changes"]=(
            [path for path in sorted(set(before["files"])|set(after["files"]))
             if before["files"].get(path,{}).get("physical")!=after["files"].get(path,{}).get("physical")]
            if before is not None else None)
        report["python_host_after"]=python_host()
        report["python_host_unchanged"]=report.get("python_host_before")==report["python_host_after"]
        report["observer_after"]=observe(observer_files,ROOT)
        report["source_after"]=observe(inputs["files"],SOURCE)
        try: report["toolchain_after"]=tool()
        except BaseException as error: report["toolchain_after"]={"errors":[{"error":repr(error)}]}
        report["observer_unchanged"]=report.get("observer_before")==report["observer_after"]
        report["source_unchanged"]=report.get("source_before")==report["source_after"]
        report["toolchain_unchanged"]=report.get("toolchain_before")==report["toolchain_after"]
        report["passed"]=(failure is None and set(report["calls"])=={"qualifier","data-evidence-controls"}
                          and report["artifact_bytes_restored"] and report["python_host_unchanged"]
                          and report["observer_unchanged"] and not report["observer_after"]["errors"]
                          and report["source_unchanged"] and report["toolchain_unchanged"]
                          and not report["source_after"]["errors"] and not report["toolchain_after"].get("errors"))
        write(output/"RESULT.json",report)
    print(json.dumps({"passed":report["passed"],"output":str(output)}))
    return 0 if report["passed"] else 1
if __name__=="__main__":
    raise SystemExit(main())
