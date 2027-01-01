"""Own the new source-only integration; each project command retains 180/90/3."""
from __future__ import annotations
import importlib.util, json, os, subprocess, sys, tarfile, tempfile, time, traceback
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
import source_integration_common as c
os.umask(0o077)
PLAN_PATH=Path(sys.argv[1]).resolve(strict=True)
PREPARATION_PATH=Path(sys.argv[2]).resolve(strict=True)
OUT=Path(sys.argv[3]).absolute()
PLAN,PLAN_PIN=c.read_json(PLAN_PATH)
PREP,PREP_PIN=c.read_json(PREPARATION_PATH)
SOURCE=Path(PREP["source"]).resolve(strict=True)
c.require(sys.flags.isolated and sys.dont_write_bytecode and sys.flags.optimize==0,"use -I -B")
c.require(not OUT.exists() and OUT.is_absolute(),"fresh absolute evidence directory required")
c.require(SOURCE!=OUT and SOURCE not in OUT.parents and OUT not in SOURCE.parents,"output/source overlap")
OUT.mkdir(mode=0o700)
TEMP=OUT/"temporary"; TEMP.mkdir(mode=0o700)
STEPS=OUT/"steps"; STEPS.mkdir(mode=0o700)
GENERATED=OUT/"generated"; GENERATED.mkdir(mode=0o700)
tempfile.tempdir=str(TEMP)
CONTROLS=Path(__file__).resolve().parent
CHILD=CONTROLS/"run_source_command.py"
control_pins={name:c.stable(CONTROLS/name) for name in PLAN["controls"]}
for name,pin in control_pins.items():
    c.require(pin["sha256"]==PLAN["controls"][name],"frozen control differs: "+name)
c.require(PREP["status"]=="PREPARED_SOURCE_TREE" and PREP["base_commit"]==PLAN["base_commit"]
          and PREP["base_tree"]==PLAN["base_tree"],"exact prepared source binding differs")
def git(*args):
    environment={"PATH":os.defpath,"LC_ALL":"C","GIT_OPTIONAL_LOCKS":"0",
                 "GIT_NO_REPLACE_OBJECTS":"1","GIT_NO_LAZY_FETCH":"1"}
    result=subprocess.run(["/usr/bin/git","-C",str(SOURCE),*args],stdin=subprocess.DEVNULL,
                          stdout=subprocess.PIPE,stderr=subprocess.PIPE,env=environment,timeout=30,check=False)
    c.require(result.returncode==0,"source provenance command failed: "+repr(args))
    return result.stdout
def check_git():
    c.require(git("rev-parse","HEAD").decode().strip()==PLAN["base_commit"],"base Git HEAD changed")
    c.require(c.digest(git("cat-file","commit",PLAN["base_commit"]))==PREP["raw_commit_sha256"],"base raw commit changed")
    c.require(c.digest(git("cat-file","tree",PLAN["base_tree"]))==PREP["raw_tree_sha256"],"base raw tree changed")
    c.require(git("rev-parse","--is-shallow-repository").decode().strip()==("true" if PREP["shallow"] else "false"),"shallow provenance changed")
    c.require(not (SOURCE/".git/objects/info/alternates").exists(),"alternates refused")
    c.require(not list((SOURCE/".git/objects/pack").glob("*.promisor")),"promisor objects refused")
def recheck_controls():
    for pin in control_pins.values(): c.recheck(pin)
    c.recheck(PLAN_PIN); c.recheck(PREP_PIN)
def runtime_pin(step):
    original=PREP["interpreters"][step["python_version"]]
    c.require(original["requested"]==step["python"],"interpreter path differs from preparation")
    current=c.stable(Path(step["python"]).resolve(strict=True))
    c.require(current==original["binary"],"interpreter binary/physical identity changed")
    for dependency in PREP["dependency_files"].values(): c.recheck(dependency)
    return current
def no_direct_children():
    try: pid,status=os.waitpid(-1,os.WNOHANG)
    except ChildProcessError: return True
    raise AssertionError("unexpected pending/reaped direct child: "+repr((pid,status)))
def save_stream(path,raw):
    c.require(type(raw) is bytes,"capture must supply exact bytes")
    return c.put(path,raw)
def retention_error(row,stage,error,primary):
    row.setdefault("retention_errors",[]).append({"stage":stage,"type":type(error).__name__,"message":str(error)})
    if primary is None: return error
    primary.add_note("Retention "+stage+" failed: "+repr(error))
    return primary
def retain_streams(folder,pairs,row,primary):
    # Each stream is attempted even if a preceding evidence write fails.
    for key,filename,raw in pairs:
        try:
            c.require(type(raw) is bytes,"capture must supply exact bytes")
            row[key+"_observed"]={"bytes":len(raw),"sha256":c.digest(raw)}
            row[key]=save_stream(folder/filename,raw)
        except BaseException as error: primary=retention_error(row,filename,error,primary)
    return primary
source_before=c.snapshot(SOURCE)
c.require(c.digest(c.canonical(source_before))==PREP["source_snapshot_sha256"],"prepared full source custody changed")
c.put(OUT/"SOURCE_BEFORE.json",source_before)
check_git(); recheck_controls(); no_direct_children()
c.require(PLAN["phase"] in ("A","B"),"explicit source-only phase required")
input_before=OUT/"candidate-inputs-before"; input_before.mkdir(mode=0o700)
input_before_pins={}
for item in PLAN["candidate_and_metadata_inputs"]:
    relative=item["path"]; original=c.stable(SOURCE/relative)
    c.require((original["bytes"],original["sha256"],original["git_blob"])==
              (item["bytes"],item["sha256"],item["git_blob"]),"frozen input differs before dispatch")
    path=input_before/relative; path.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
    copied=c.put(path,(SOURCE/relative).read_bytes()); c.recheck(original)
    c.require((copied["bytes"],copied["sha256"])==(original["bytes"],original["sha256"]),
              "input preimage copy differs")
    input_before_pins[relative]={"source":original,"copy":copied}
c.put(input_before/"INPUTS.json",input_before_pins)
helper_path=SOURCE/PLAN["owner_helper"]["path"]
helper_pin=c.stable(helper_path)
c.require(helper_pin["sha256"]==PLAN["owner_helper"]["sha256"],"original process owner differs")
spec=importlib.util.spec_from_file_location("_core_call_original_source_owner",helper_path)
owner=importlib.util.module_from_spec(spec); sys.modules[spec.name]=owner; spec.loader.exec_module(owner)
c.recheck(helper_pin)
before=source_before
results=[]; generated_by_version={}; failure=None; started=time.monotonic()
overall={"schema":"hepta.audit.core-call-current1865-source-integration.v1","status":"STARTED",
 "base_commit":PLAN["base_commit"],"base_tree":PLAN["base_tree"],
 "plan_sha256":PLAN_PIN["sha256"],"preparation_sha256":PREP_PIN["sha256"],
 "phase":PLAN["phase"],"complete_integration_plan":False,
 "limits":PLAN["source_profile"],"source_tree_scope":True,"clean_Git_native_qualification":False,
 "reference_VM_replayed":False,"native_qualification":False,"results":results}
c.put(OUT/"START.json",overall)
try:
    for step in PLAN["sequence"]:
        recheck_controls(); check_git(); c.recheck(helper_pin); runtime=runtime_pin(step)
        current=c.snapshot(SOURCE); c.compare_sources(before,current)
        folder=STEPS/step["label"]; folder.mkdir(mode=0o700)
        temporary=TEMP/step["label"]; temporary.mkdir(mode=0o700)
        argv=[step["python"],"-I","-B",str(CHILD),str(SOURCE),str(folder),str(PLAN_PATH),step["label"],PLAN_PIN["sha256"]]
        environment={"PATH":str(Path(step["python"]).parent)+os.pathsep+os.defpath,
                     "LC_ALL":"C","TMPDIR":str(temporary),"PYTHONDONTWRITEBYTECODE":"1"}
        row={"label":step["label"],"kind":step["kind"],"python_version":step["python_version"],
             "argv":argv,"cwd":str(SOURCE),"environment":environment,"status":"DISPATCH_INTENT",
             "limits":PLAN["source_profile"],"interpreter":runtime,"parent_dispatch_attempted":False,
             "direct_child_pid":None,"original_returncode":None,"child_result":None}
        c.put(folder/"owner-intent.json",row)
        phase_error=None; output=None; start=time.monotonic()
        original_popen=subprocess.Popen
        def observe_popen(*args,**kwargs):
            row["parent_dispatch_attempted"]=True
            child=original_popen(*args,**kwargs)
            row["direct_child_pid"]=child.pid
            return child
        try:
            with patch.object(subprocess,"Popen",observe_popen):
                output=owner.run_bounded(argv,cwd=SOURCE,timeout=180,stdout_limit=16<<20,
                                         stderr_limit=16<<20,stdin_limit=0,env=environment)
            row["original_returncode"]=output.returncode
            row["owner_returned_after_original_cleanup"]=True
            if output.returncode!=0:
                phase_error=AssertionError("original guarded source command returned nonzero: "+str(output.returncode))
            phase_error=retain_streams(folder,(
                ("stdout","original.stdout",output.raw_stdout),
                ("stderr","original.stderr",output.raw_stderr)),row,phase_error)
            if phase_error is not None: raise phase_error
            row["direct_children_ECHILD"]=no_direct_children()
            child_result,child_pin=c.read_json(folder/"child-result.json")
            row["child_result"]=child_pin
            row["forbidden_attempts"]=child_result["counts"]
            c.require(output.returncode==0,"original guarded source command returned nonzero")
            c.require(child_result["status"]=="ORIGINAL_COMMAND_RETURNED"
                      and child_result["raw_original_exit"]==0
                      and child_result["guards_installed_before_target"] is True
                      and child_result["dependency_checks_complete"] is True,
                      "child original return or guarded evidence incomplete")
            c.require(set(child_result["counts"])==set(PLAN["zero_attempt_counters"])
                      and all(type(v) is int and v==0 for v in child_result["counts"].values()),
                      "forbidden child operation attempted or missing counter")
            c.require(child_result["plan_sha256"]==PLAN_PIN["sha256"] and child_result["label"]==step["label"],
                      "child result belongs to another dispatch")
            for dependency in child_result["dependencies"].values(): c.recheck(dependency)
            if step.get("capture_hia_shape"):
                shape=child_result["produced_hia_shape"]
                shape_record=child_result["produced_hia_shape_record"]
                c.recheck(shape_record)
                actual_shape,_shape_pin=c.read_json(folder/"produced-hia-shape.json")
                c.require(actual_shape==shape and _shape_pin==shape_record,"produced shape record differs")
                actual_hia=c.stable(SOURCE/"examples/hia_bootstrap/core_call_result.hepta")
                c.require(actual_hia==shape["source"] and shape["host_assembly_and_verification_only"] is True
                          and shape["VM"] is False and shape["native"] is False,"actual generated source binding differs")
                row["produced_hia_shape"]=shape
            if step["kind"]=="source_gate":
                actual=child_result["observed_runs"]
                c.require(len(actual)==1,"exactly one original strict gate execution required")
                run=actual[0]
                c.require(run["loaded_ids"]==step["expected_ids"] and run["testsRun"]==step["method_count"]
                          and run["wasSuccessful"] is True
                          and all(run[k]==[] for k in ("failures","errors","skipped","expectedFailures","unexpectedSuccesses")),
                          "complete zero-skip original source gate required")
                row["source_methods"]=run
            row["status"]="ORIGINAL_COMMAND_PASS"
        except BaseException as error:
            phase_error=error
            row["status"]="HOLD"
            row["error"]={"type":type(error).__name__,"message":str(error),"code":getattr(error,"code",None),
                          "capture_error":getattr(error,"capture_error",None)}
            retained_capture=getattr(error,"capture",None)
            if retained_capture is not None:
                row["original_returncode"]=retained_capture.returncode
                streams=[]
                for name in ("stdout","stderr"):
                    raw=getattr(retained_capture,name)
                    row[name+"_total_bytes"]=getattr(retained_capture,name+"_total_bytes")
                    row[name+"_prefix_only"]=len(raw)!=row[name+"_total_bytes"]
                    streams.append((name,"failure."+name,raw))
                phase_error=retain_streams(folder,streams,row,phase_error)
            if (folder/"child-result.json").exists() and row["child_result"] is None:
                try: row["child_result"]=c.stable(folder/"child-result.json")
                except BaseException as retention_failed:
                    phase_error=retention_error(row,"child-result identity",retention_failed,phase_error)
        finally:
            row["elapsed_seconds"]=time.monotonic()-start
            try:
                after=c.snapshot(SOURCE)
                row["source_check"]=c.compare_sources(before,after,step["writable"],PLAN["same_byte_outputs"])
                before=after
                recheck_controls(); c.recheck(helper_pin); runtime_pin(step); check_git()
                row["source_and_runtime_after_checked"]=True
            except BaseException as error:
                row["source_and_runtime_after_checked"]=False
                row["after_error"]={"type":type(error).__name__,"message":str(error)}
                row["status"]="HOLD"
                if phase_error is None: phase_error=error
                else: phase_error.add_note("After-check failed: "+repr(error))
            results.append(row)
            try: c.put(folder/"owner-result.json",row)
            except BaseException as retention_failed:
                row["status"]="HOLD"
                phase_error=retention_error(row,"owner-result write",retention_failed,phase_error)
        if phase_error is not None: raise phase_error
        if step.get("retain_generated"):
            target=GENERATED/step["python_version"]; target.mkdir(mode=0o700)
            pins={}
            for relative in PLAN["generated_outputs"]:
                original=c.stable(SOURCE/relative)
                data=(SOURCE/relative).read_bytes()
                c.require(c.digest(data)==original["sha256"],"generated output read drift")
                c.recheck(original)
                path=target/relative; path.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
                copy=c.put(path,data)
                pins[relative]={"source":original,"copy":copy}
            generated_by_version[step["python_version"]]=pins
            c.put(target/"OUTPUTS.json",pins)
    c.require(len(results)==len(PLAN["sequence"]) and all(row["status"]=="ORIGINAL_COMMAND_PASS" for row in results),
              "complete fixed source sequence required")
    c.require(set(generated_by_version)==set(PLAN["python_versions"]),"every actual interpreter output set required")
    first=generated_by_version[PLAN["python_versions"][0]]
    for version in PLAN["python_versions"][1:]:
        other=generated_by_version[version]
        for name in PLAN["generated_outputs"]:
            a,b=first[name]["copy"],other[name]["copy"]
            c.require((a["bytes"],a["sha256"])==(b["bytes"],b["sha256"]),"cross-version generated bytes differ: "+name)
    expected_ids=[test for step in PLAN["sequence"] for test in step.get("expected_ids",[])]
    actual_ids=[test for row in results for test in row.get("source_methods",{}).get("loaded_ids",[])]
    c.require(actual_ids==expected_ids,"actual strict source method order differs")
    c.require(len(actual_ids)==PLAN["expected_source_occurrences"]
              and len(set(actual_ids))==PLAN["expected_unique_source_methods"],
              "actual phase-specific source denominator differs")
    final=c.snapshot(SOURCE); c.compare_sources(before,final)
    c.put(OUT/"SOURCE_AFTER.json",final)
    recheck_controls(); check_git(); c.recheck(helper_pin); no_direct_children()
    overall.update(status="CHECKS_PASS_PENDING_RETENTION",elapsed_seconds=time.monotonic()-started,
       source_before_sha256=c.digest(c.canonical(source_before)),source_after_sha256=c.digest(c.canonical(final)),
       generated_by_version=generated_by_version,source_unique_methods=len(set(actual_ids)),
       source_compatibility_occurrences=len(actual_ids),source_method_ids=sorted(set(actual_ids)),
       interpreter_versions=PLAN["python_versions"],phase=PLAN["phase"],
       current_source_only=True,HIA_VM_attempts=0,HIA_native_attempts=0,forbidden_project_subprocess_attempts=0,
       parent_owned_project_processes=len(results),direct_child_reaping_confirmed=True,
       all_descendant_quiescence_asserted=False,original_native_budgets_changed=False)
    c.put(OUT/"RESULT.json",overall)
    copies=OUT/"control-copies"; copies.mkdir(mode=0o700)
    for name,pin in control_pins.items():
        c.recheck(pin); c.put(copies/name,(CONTROLS/name).read_bytes())
    c.put(copies/"PLAN.json",PLAN_PATH.read_bytes())
    c.put(copies/"PREPARATION.json",PREPARATION_PATH.read_bytes())
    input_copies=OUT/"candidate-inputs-after"; input_copies.mkdir(mode=0o700)
    for item in PLAN["candidate_and_metadata_inputs"]:
        relative=item["path"]; original=c.stable(SOURCE/relative)
        c.require(original==final["files"][relative],"final input identity changed before retention")
        if relative not in PLAN["generated_outputs"]:
            c.require(original["sha256"]==item["sha256"],"nongenerated frozen input changed before retention")
        path=input_copies/relative; path.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
        c.put(path,(SOURCE/relative).read_bytes()); c.recheck(original)
    members={}
    for path in sorted(OUT.rglob("*")):
        if path.is_file():
            c.require(not path.is_relative_to(TEMP),"unexpected remaining temporary file")
            members[path.relative_to(OUT).as_posix()]=c.stable(path)
    c.require(sum(row["bytes"] for row in members.values())<=128<<20,"source evidence archive input bound exceeded")
    c.put(OUT/"ARCHIVE_MEMBERS.json",members)
    members["ARCHIVE_MEMBERS.json"]=c.stable(OUT/"ARCHIVE_MEMBERS.json")
    archive=OUT/"source-integration-evidence.tar.gz"
    with tarfile.open(archive,"x:gz") as tar:
        for name,row in members.items():
            c.recheck(row); tar.add(row["path"],arcname=name,recursive=False)
    seen=set()
    with tarfile.open(archive,"r:gz") as tar:
        for member in tar:
            c.require(member.isfile() and member.name in members and member.name not in seen,"archive member inventory differs")
            seen.add(member.name); row=members[member.name]
            c.require(member.size==row["bytes"],"archive member extent differs")
            data=tar.extractfile(member).read(member.size+1)
            c.require(len(data)==row["bytes"] and c.digest(data)==row["sha256"],"archive member bytes differ")
    c.require(seen==set(members),"archive is incomplete")
    for row in members.values(): c.recheck(row)
    after_archive=c.snapshot(SOURCE); c.compare_sources(final,after_archive)
    recheck_controls(); check_git(); c.recheck(helper_pin)
    retention={"status":"ARCHIVE_VERIFIED","archive":c.stable(archive),"members":len(members),
               "scope":"Original source-only records, controls, exact input preimages and final inputs; not a full checkout or inode restoration",
               "source_after_archive_sha256":c.digest(c.canonical(after_archive))}
    c.put(OUT/"RETENTION.json",retention)
    c.compare_sources(after_archive,c.snapshot(SOURCE)); recheck_controls(); check_git(); no_direct_children()
    completion={"status":"SOURCE_GENERATION_PASS" if PLAN["phase"]=="A" else "SOURCE_INTEGRATION_PASS",
                "phase":PLAN["phase"],"complete_integration_plan":False,"result":c.stable(OUT/"RESULT.json"),
                "retention":c.stable(OUT/"RETENTION.json"),"source_after_archive_equal":True,
                "methods_unique":len(set(actual_ids)),"compatibility_occurrences":len(actual_ids),
                "VM_qualification":False,"native_qualification":False}
    c.put(OUT/"COMPLETION.json",completion)
    print(json.dumps(completion,sort_keys=True),flush=True)
except BaseException as error:
    failure=error
    overall.update(status="HOLD",elapsed_seconds=time.monotonic()-started,
                   error={"type":type(error).__name__,"message":str(error)},
                   counts_scope="Only retained successful child results establish completed counts; missing results are unknown")
    traceback.print_exc()
    try: c.put(OUT/"FAILURE.json",overall)
    except BaseException as retention_error: error.add_note("Failure retention also failed: "+repr(retention_error))
if failure is not None: raise failure
