"""Own the complete current-profile v8 benchmark and its independent readback."""
import argparse, ast, hashlib, importlib.util, json, os, resource, signal, stat, sys, time, traceback
from pathlib import Path
OVERLAY=Path(__file__).resolve().parents[1]
ROOT=OVERLAY.parent
SOURCE=ROOT/"source-D"
spec=importlib.util.spec_from_file_location("cpp_v8_owner",OVERLAY/"tools/cpp_v8_owned_process.py")
own=importlib.util.module_from_spec(spec);spec.loader.exec_module(own)
COMMIT="7cefea36b70420a8e9d69b0c36a6f013335c6f12"
TREE="262cb104d3fb16da4b7d6f5072371429cb018eff"
WORK_SECONDS=14400
def require(value,message):
    if not value:raise ValueError(message)
def exact_file(path,pin):
    observed=own.file_identity(path)
    require(all(observed[k]==pin[k]for k in ("bytes","sha256")),"frozen bytes differ: "+str(path))
    return observed
def source_check(stage,work,env,deadline,commands):
    began=time.monotonic_ns()
    p=ROOT/"source-hydration-v2/complete-physical-source.json"
    exact_file(p,{"bytes":3265976,"sha256":"fae4476a80a2b86f0ea27b966a301086e3b82db747d69665589c83f3aafeb7df"})
    inventory=json.loads(p.read_bytes());require(len(inventory)==8944,"complete D inventory required")
    total=0
    for relative,expected in inventory.items():
        if time.monotonic()>=deadline:raise TimeoutError("original complete owner deadline expired during source check")
        path=SOURCE/relative;before=path.lstat()
        require([before.st_dev,before.st_ino,before.st_size,before.st_mtime_ns,before.st_ctime_ns]==expected["identity"],"source identity changed: "+relative)
        if expected["mode"]=="120000":
            require(stat.S_ISLNK(before.st_mode),"source symbolic link type changed")
            payload=os.fsencode(os.readlink(path))
            require(len(payload)==expected["bytes"]and hashlib.sha256(payload).hexdigest()==expected["sha256"],"link bytes changed")
        else:
            require(stat.S_ISREG(before.st_mode)and before.st_nlink==1 and before.st_uid==os.getuid(),"ordinary owned source required")
            observed=own.file_identity(path)
            require(observed["mode"]==(0o755 if expected["mode"]=="100755"else 0o644),"source mode changed")
            require(all(observed[k]==expected[k]for k in ("bytes","sha256")),"source bytes changed")
        after=path.lstat()
        require((before.st_dev,before.st_ino,before.st_size,before.st_mtime_ns,before.st_ctime_ns,before.st_mode)==
                (after.st_dev,after.st_ino,after.st_size,after.st_mtime_ns,after.st_ctime_ns,after.st_mode),"source changed during read")
        total+=expected["bytes"]
    for name,args in [("git-identity",["rev-parse","HEAD","HEAD^{tree}"]),("git-status",["status","--porcelain=v1","--untracked-files=no"])]:
        row=own.run_owned(stage+"-"+name,["/usr/bin/git","--no-replace-objects",*args],SOURCE,env,min(deadline,time.monotonic()+30),work/"logs")
        commands.append(row);require(row["passed"],"source Git read failed")
        raw=Path(row["stdout"]["path"]).read_bytes()
        require(raw.decode().splitlines()==[COMMIT,TREE]if name=="git-identity"else raw==b"","source Git identity changed")
    result={"files":8944,"bytes":total,"commit":COMMIT,"tree":TREE,"all_physical_bytes_mode_identity_rechecked":True,"wall_ns":time.monotonic_ns()-began}
    own.write_json(work/(stage+"-source.json"),result);return result
def main():
    parser=argparse.ArgumentParser();parser.add_argument("--output",type=Path,required=True)
    parser.add_argument("--freeze",type=Path,required=True);parser.add_argument("--freeze-sha256",required=True)
    args=parser.parse_args();started=time.monotonic();deadline=started+WORK_SECONDS
    work=args.output.absolute();work.mkdir(mode=0o700);(work/"logs").mkdir()
    report={"schema":"hia.cpp-v8.actual-owned-campaign.v1","passed":False,"commands":[],
            "work_seconds":WORK_SECONDS,"term_seconds":5,"kill_seconds":5,"host":"ai395","cpu":15,
            "scope":"full fresh D v7 plus declared current-toolchain C++ comparison",
            "source_commit":COMMIT,"source_tree":TREE,"expected_cases":3942,"expected_samples":82782,
            "historical_samples_imported":False,"experimental_model_calls":0,
            "development_model_cost":"unknown; not recorded as zero","performance_advantage_claimed":False,
            "cost_complete":False,"cost_boundary":"Metered from this owner before admission through commands, source-after and child cleanup. Final report persistence/process exit/provider readback require the authoritative external job receipt; development model and operator preparation remain separately unknown."}
    env=None;admitted=False;frozen=None
    try:
        resource.setrlimit(resource.RLIMIT_CORE,(0,0))
        report["owner_admission"]=own.enable_subreaper()
        env,report["environment_admission"]=own.admit_private_environment(dict(os.environ))
        env.update(PATH=str(ROOT/"python/bin")+":/home/qq/.cargo/bin:/usr/bin:/bin",
                   TMPDIR=str(ROOT/"tmp"),PYTHONDONTWRITEBYTECODE="1",GIT_OPTIONAL_LOCKS="0",
                   GIT_NO_LAZY_FETCH="1",GIT_CONFIG_NOSYSTEM="1",GIT_CONFIG_GLOBAL="/dev/null",
                   GIT_TERMINAL_PROMPT="0")
        require(15 in os.sched_getaffinity(0),"CPU 15 unavailable")
        os.sched_setaffinity(0,{15})
        require(os.sched_getaffinity(0)=={15},"affinity not applied")
        report["freeze_file"]=own.file_identity(args.freeze)
        require(report["freeze_file"]["sha256"]==args.freeze_sha256,"whole pre-execution freeze differs")
        frozen=json.loads(args.freeze.read_bytes())
        require(frozen["schema"]=="hia.cpp-v8.pre-execution-freeze.v1"and frozen["benchmark_executed"]is False,"pre-execution freeze required")
        report["inputs_before"]={row["path"]:exact_file(Path(row["path"]),row)for row in frozen["files"]}
        controls=Path(frozen["pre_timing_controls"]["path"])
        exact_file(controls,frozen["pre_timing_controls"])
        control=json.loads(controls.read_bytes())
        require(control["passed"]is True and control["performance_samples"]==0 and control["owner_function_sha256"]==own.OWNER_FUNCTION_SHA256,"actual same-owner pre-timing controls required")
        require(control["final_cleanup"]=={"observed_echild":True,"remaining":[],"signals":[],"reaped":[]},"controls left child custody")
        report["pre_timing_controls"]=frozen["pre_timing_controls"]
        report["preparation_cost_scope"]=frozen["preparation_cost_scope"]
        report["source_before"]=source_check("before",work,env,deadline,report["commands"])
        admitted=True
        executable=str(ROOT/"python/bin/python")
        output=work/"campaign"
        runner=[executable,"-I","-B",str(OVERLAY/"tools/benchmark_hia_verified_kernels_cpp_v8.py"),
                "--source",str(SOURCE),"--output",str(output),"--cpu","15","--cc","/usr/bin/gcc",
                "--cxx","/usr/bin/g++","--rustc","/home/qq/.cargo/bin/rustc"]
        row=own.run_owned("complete-v8-campaign",runner,SOURCE,env,deadline,work/"logs")
        report["commands"].append(row)
        report["campaign_result"]=own.file_identity(output/"RESULT.json")
        if not row["passed"]:raise RuntimeError("complete v8 campaign failed; original output preserved without retry")
        result=json.loads((output/"RESULT.json").read_bytes())
        require(result["ok"]is True and result["status"]=="completed"and result["total_cases"]==3942 and result["total_samples"]==82782,"full actual campaign inventory required")
        row=own.run_owned("independent-full-readback",[executable,"-I","-B",
            str(OVERLAY/"tools/read_hia_verified_kernel_cpp_campaign_v8.py"),
            "--root",str(SOURCE),"--result",str(output/"RESULT.json")],SOURCE,env,deadline,work/"logs")
        report["commands"].append(row);require(row["passed"],"complete independent raw-file readback failed")
        checked=json.loads(Path(row["stdout"]["path"]).read_bytes())
        require(checked["ok"]is True and checked["total_cases"]==3942 and checked["total_samples"]==82782,"independent inventory not complete")
        report["independent_readback"]=checked
        report["source_after"]=source_check("after",work,env,deadline,report["commands"])
        report["inputs_after"]={row["path"]:exact_file(Path(row["path"]),row)for row in frozen["files"]}
        require(report["inputs_after"]==report["inputs_before"],"frozen input identity changed")
        require(os.sched_getaffinity(0)=={15},"affinity changed")
        require(time.monotonic()<deadline,"original owner deadline exceeded")
        report["passed"]=True
    except BaseException as exc:
        report["error"]={"type":type(exc).__name__,"message":str(exc),"traceback":traceback.format_exc()}
        if admitted and time.monotonic()<deadline:
            try:report["source_after_failure"]=source_check("after-failure",work,env,deadline,report["commands"])
            except BaseException as nested:report["source_after_failure_error"]={"type":type(nested).__name__,"message":str(nested)}
    finally:
        signals=[];reaped=[];cleanup_error=None;end=time.monotonic()+5
        try:
            while not own.no_children()and time.monotonic()<end:
                for pid in own.direct_children():own.signal_direct_child(pid,signal.SIGKILL,signals)
                own.reap_adopted(None,reaped);time.sleep(0.025)
            echild=own.no_children();remaining=own.direct_children()
        except BaseException as exc:
            echild=False;remaining=None;cleanup_error={"type":type(exc).__name__,"message":str(exc)}
        report["final_cleanup"]={"observed_echild":echild,"remaining":remaining,"signals":signals,"reaped":reaped,"error":cleanup_error}
        if not echild or remaining or signals or cleanup_error:report["passed"]=False
        report["wall_seconds_before_terminal_persistence"]=time.monotonic()-started
        report["known_command_wall_ns"]=sum(row["wall_ns"]for row in report["commands"])
        pin=own.write_json(work/"REPORT.json",report)
        # This endpoint includes the fsynced main report; its own publication and
        # final process exit are explicitly left to the durable external owner.
        endpoint={"report":pin,"wall_seconds_through_report_persistence":time.monotonic()-started,
                  "external_terminal_and_development_costs_still_required":True}
        endpoint_pin=own.write_json(work/"endpoint.json",endpoint)
        print(json.dumps({"passed":report["passed"],"report":pin,"endpoint":endpoint_pin,"error":report.get("error")}),flush=True)
    return 0 if report["passed"]else 1
if __name__=="__main__":raise SystemExit(main())
