"""Two unchanged unittest methods under a private fixed4m reference-VM diagnostic."""
from __future__ import annotations
import hashlib, importlib.util, json, os, stat, subprocess, sys, time, traceback, unittest
from unittest import mock
from pathlib import Path

binding_path=Path(sys.argv[1])
binding_raw=binding_path.read_bytes()
if hashlib.sha256(binding_raw).hexdigest()!=sys.argv[2]:
    raise SystemExit("source binding SHA differs")
B=json.loads(binding_raw)
SOURCE=Path(B["source"])
OUT=Path(B["output"])
STARTED=time.monotonic()
os.umask(0o077)

def digest(data): return hashlib.sha256(data).hexdigest()
def blob(data): return hashlib.sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest()
def save(name,value): (OUT/name).write_text(json.dumps(value,indent=2,sort_keys=True)+"\n")

def read_regular(path):
    info=path.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_nlink!=1 or info.st_uid!=os.geteuid() or info.st_mode&0o022:
        raise ValueError("not an owned ordinary file: "+str(path))
    with path.open("rb") as stream:
        opened=os.fstat(stream.fileno())
        if (opened.st_dev,opened.st_ino)!=(info.st_dev,info.st_ino):raise ValueError("file replaced")
        raw=stream.read()
        after=os.fstat(stream.fileno())
    final=path.lstat()
    state=lambda x:(x.st_dev,x.st_ino,x.st_size,x.st_mode,x.st_uid,x.st_nlink,x.st_mtime_ns)
    if state(info)!=state(after) or state(after)!=state(final):raise ValueError("file changed during read")
    return raw,info

def load_inventory(raw):
    # The new metadata retains a path-keyed map; this is an explicit derived
    # view, never a claim that it is the old list's original byte serialization.
    value=json.loads(raw)
    if type(value) is not dict:raise ValueError("frozen path-keyed source map required")
    rows=[]
    for path,row in sorted(value.items()):
        if type(path) is not str or type(row) is not dict or set(row)!={"mode","size","sha256","git_blob"}:
            raise ValueError("source map record shape differs")
        if row["mode"] not in B["source_physical_modes"]:
            raise ValueError("source map Git mode differs")
        rows.append({"path":path,"mode":row["mode"],"bytes":row["size"],
            "sha256":row["sha256"],"git_blob":row["git_blob"],
            "physical_mode":B["source_physical_modes"][row["mode"]]})
    return rows

def source_inventory():
    result=[]
    for row in INVENTORY:
        raw,info=read_regular(SOURCE/row["path"])
        actual={"path":row["path"],"mode":row["mode"],"bytes":len(raw),"sha256":digest(raw),
                "git_blob":blob(raw),"physical_mode":stat.S_IMODE(info.st_mode)}
        if actual!=row or bool(info.st_mode&0o111)!=(row["mode"]=="100755"):
            raise ValueError("frozen source differs: "+row["path"])
        result.append(actual)
    names=[]
    for directory,dirs,files in os.walk(SOURCE):
        dirs[:]=[name for name in dirs if name!=".git"]
        names.extend(str((Path(directory)/name).relative_to(SOURCE)) for name in files)
    if set(names)!={row["path"] for row in INVENTORY}:raise ValueError("source path set differs")
    return result

def metadata(phase):
    head,_=read_regular(SOURCE/".git/HEAD")
    index,_=read_regular(SOURCE/".git/index")
    if digest(head)!=B["raw_git"]["HEAD"]["sha256"] or digest(index)!=B["raw_git"]["index"]["sha256"]:
        raise ValueError("frozen live raw HEAD/index differs")
    (OUT/("live-index-"+phase+".bin")).write_bytes(index)
    observer=OUT/("observer-index-"+phase+".bin")
    observer.write_bytes(index)
    env=dict(os.environ,GIT_INDEX_FILE=str(observer),GIT_OPTIONAL_LOCKS="0")
    outputs={}
    for name,args in (("tree",["write-tree"]),("stages",["ls-files","--stage","-z"]),
                     ("patch",["diff","--cached","--binary","--full-index",B["base_tree"]])):
        try:
            result=subprocess.run([B["git"],*args],cwd=SOURCE,env=env,stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=10)
        except subprocess.TimeoutExpired as error:
            (OUT/(phase+"-git-"+name+".stdout.partial")).write_bytes(
                error.output if error.output is not None else b"")
            (OUT/(phase+"-git-"+name+".stderr.partial")).write_bytes(
                error.stderr if error.stderr is not None else b"")
            save(phase+"-git-"+name+".timeout.json",
                 {"timeout_seconds":10,"stdout_available":error.output is not None,
                  "stderr_available":error.stderr is not None,"retried":False})
            raise
        (OUT/(phase+"-git-"+name+".stdout")).write_bytes(result.stdout)
        (OUT/(phase+"-git-"+name+".stderr")).write_bytes(result.stderr)
        if result.returncode!=0 or result.stderr:raise ValueError("audit Git command failed: "+name)
        outputs[name]=result.stdout
    if outputs["tree"].decode().strip()!=B["source_tree"] or digest(outputs["patch"])!=B["patch_sha256"]:
        raise ValueError("frozen semantic tree/patch differs")
    stages={}
    for row in outputs["stages"].split(b"\0"):
        if not row:continue
        fields,path=row.split(b"\t",1)
        mode,object_id,stage=fields.split()
        if stage!=b"0":raise ValueError("nonzero index stage")
        stages[path.decode()]={"mode":mode.decode(),"git_blob":object_id.decode()}
    expected={row["path"]:{"mode":row["mode"],"git_blob":row["git_blob"]} for row in INVENTORY}
    if stages!=expected:raise ValueError("index mode/path/blob entries differ")
    if head!=read_regular(SOURCE/".git/HEAD")[0] or index!=read_regular(SOURCE/".git/index")[0]:
        raise ValueError("audit altered live HEAD/index")
    return {"HEAD":{"bytes":len(head),"sha256":digest(head)},
        "index":{"bytes":len(index),"sha256":digest(index)},
        "tree":outputs["tree"].decode().strip(),"stage_sha256":digest(outputs["stages"]),
        "patch_sha256":digest(outputs["patch"])}

def methods_unchanged():
    for row in B["methods"]:
        raw,_=read_regular(Path(row["path"]))
        if len(raw)!=row["bytes"] or digest(raw)!=row["sha256"]:
            raise ValueError("frozen method differs: "+row["path"])

def cases(suite):
    result=[]
    for case in suite:
        if isinstance(case,unittest.TestSuite):result.extend(cases(case))
        else:result.append(case)
    return result

SUMMARY={"schema":"hepta.audit.unified65-reference-vm-diagnostic.v1","status":"started",
    "tree":B["source_tree"],"published_base":B["published_base"],"expected_tests":2,
    "scope":"REFERENCE_VM_DIAGNOSTIC_ONLY","qualification_pass":False,
    "original_reference_max_steps":2000000,"diagnostic_max_steps":4000000,
    "original_2m_failure_relabelled":False,"wall_time_includes_instrumentation":True,
    "native_qualification_performed":False,"solver_qualification_performed":False,
    "qualification_seconds":120,"cleanup_seconds":3}
PROFILES=None
RUNTIME=None
ORIGINAL_MACHINE=None
DEADLINE_NS=None
SOURCE_BEFORE=None
META_BEFORE=None
try:
    if (B["phase"]!="reference_vm_diagnostic" or B["test_count"]!=2
        or B["qualification_seconds"]!=120 or B["cleanup_seconds"]!=3
        or B["diagnostic"]["original_reference_max_steps"]!=2000000
        or B["diagnostic"]["diagnostic_max_steps"]!=4000000
        or B["diagnostic"]["retry_or_step_escalation"] is not False):
        raise ValueError("fixed two-method diagnostic bounds differ")
    if sys.flags.isolated!=1 or not sys.dont_write_bytecode:
        raise ValueError("isolated no-bytecode source workload required")
    if any(key.startswith("HEPTA_HIA_") and key.endswith("_MANIFEST") for key in os.environ):
        raise ValueError("ambient owner selection is not silently cleared")
    manifest_raw=Path(B["source_manifest"]["path"]).read_bytes()
    if len(manifest_raw)!=B["source_manifest"]["bytes"] or digest(manifest_raw)!=B["source_manifest"]["sha256"]:
        raise ValueError("frozen complete source map differs")
    INVENTORY=load_inventory(manifest_raw)
    if len(INVENTORY)!=B["source_files"] or sum(row["bytes"] for row in INVENTORY)!=B["source_bytes"]:
        raise ValueError("frozen source denominator differs")
    methods_unchanged()
    if digest(Path(sys.executable).resolve().read_bytes())!=B["python_executable_sha256"] or digest(Path(B["git"]).read_bytes())!=B["git_sha256"]:
        raise ValueError("Python/Git identity differs")
    request=json.loads(read_regular(OUT/"process-owner.json.request.json")[0])
    command=[sys.executable,"-I","-B",B["workload"],str(binding_path),sys.argv[2]]
    if (request.get("command")!=command or request.get("cwd")!=str(SOURCE)
        or request.get("qualification_seconds")!=120 or request.get("cleanup_seconds")!=3
        or request.get("implementation_sha256")!=B["owner_sha256"]
        or request.get("deadline_ns")-request.get("started_ns")!=120_000_000_000):
        raise ValueError("original120+3 owner deadline differs")
    DEADLINE_NS=request["deadline_ns"]
    SOURCE_BEFORE=source_inventory()
    save("source-before.json",SOURCE_BEFORE)
    META_BEFORE=metadata("before")
    save("metadata-before.json",META_BEFORE)
    sys.path.insert(0,str(SOURCE))
    loader=unittest.TestLoader()
    suite=unittest.TestSuite()
    actual=[]
    for row in B["selectors"]:
        loaded=loader.loadTestsFromName(row["selector"])
        selected=cases(loaded)
        names=[case.id() for case in selected]
        if loader.errors or len(names)!=row["count"] or names!=row["test_ids"]:
            raise ValueError("exact original diagnostic method ID differs: "+row["selector"])
        for case in selected:
            module=sys.modules[case.__class__.__module__]
            expected=SOURCE/(case.__class__.__module__.replace(".","/")+".py")
            if Path(module.__file__).resolve()!=expected.resolve():
                raise ValueError("source test imported from another checkout")
        suite.addTests(selected)
        actual.extend(names)
    if len(actual)!=2 or len(set(actual))!=2 or actual!=B["diagnostic"]["exact_test_ids"]:
        raise ValueError("exact two original diagnostic IDs differ")
    save("selected-source-test-ids.json",{"count":2,"test_ids":actual,"selectors":B["selectors"],
        "diagnostic_only":True,"qualification_pass":False})
    profiler_path=Path(B["profile_method"]["path"])
    profiler_raw,_=read_regular(profiler_path)
    if (len(profiler_raw)!=B["profile_method"]["bytes"]
        or digest(profiler_raw)!=B["profile_method"]["sha256"]):
        raise ValueError("fixed private profiler changed")
    spec=importlib.util.spec_from_file_location("unified65_private_vm_profile",profiler_path)
    profiler=importlib.util.module_from_spec(spec);sys.modules[spec.name]=profiler;spec.loader.exec_module(profiler)
    from hepta import hia_program_runtime as runtime
    RUNTIME=runtime;ORIGINAL_MACHINE=runtime._Machine
    if Path(runtime.__file__).resolve()!=(SOURCE/"hepta/hia_program_runtime.py").resolve():
        raise ValueError("reference VM imported from another source")
    if list(profiler.EXPECTED_IDS)!=actual or profiler.ORIGINAL_STEPS!=2000000 or profiler.DIAGNOSTIC_STEPS!=4000000:
        raise ValueError("private profiler policy differs")
    PROFILES=profiler.DiagnosticProfiles(runtime,OUT)
    class DiagnosticResult(unittest.TextTestResult):
        def startTest(self,test):
            PROFILES.begin_case(test.id())
            super().startTest(test)
        def stopTest(self,test):
            try:PROFILES.end_case(test.id())
            finally:super().stopTest(test)
    with mock.patch.object(runtime,"_Machine",PROFILES.machine_type):
        result=unittest.TextTestRunner(verbosity=2,resultclass=DiagnosticResult).run(suite)
    if runtime._Machine is not ORIGINAL_MACHINE:
        raise ValueError("private VM class alias was not restored")
    SUMMARY["original_VM_class_restored"]=True
    SUMMARY.update(tests_run=result.testsRun,test_ids=actual,
        failures=[{"test":case.id(),"detail":detail} for case,detail in result.failures],
        errors=[{"test":case.id(),"detail":detail} for case,detail in result.errors],
        skipped=[{"test":case.id(),"reason":reason} for case,reason in result.skipped],
        expected_failures=[{"test":case.id(),"detail":detail} for case,detail in result.expectedFailures],
        unexpected_successes=[case.id() for case in result.unexpectedSuccesses])
    if (result.testsRun!=2 or not result.wasSuccessful() or result.errors or result.failures
        or result.skipped or result.expectedFailures or result.unexpectedSuccesses):
        raise AssertionError("two original methods did not both complete inside the fixed diagnostic window")
    if ([PROFILES.case_counts[name] for name in profiler.EXPECTED_IDS]!=[1,2]
        or len(PROFILES.machines)!=3 or not all(m.diagnostic_root_ended for m in PROFILES.machines)):
        raise ValueError("complete original diagnostic invocation set differs")
    SUMMARY["status"]="passed"
except BaseException as error:
    SUMMARY.update(status="failed",error_type=type(error).__name__,error=str(error),traceback=traceback.format_exc())
finally:
    try:
        if PROFILES is not None:
            profile_ref,profile_value=PROFILES.finish()
            SUMMARY["diagnostic_profile"]=profile_ref
            SUMMARY["profiled_machine_count"]=profile_value["machine_count"]
            SUMMARY["profiled_case_machine_counts"]=profile_value["actual_machine_counts"]
        if RUNTIME is not None:
            SUMMARY["original_VM_class_restored"]=RUNTIME._Machine is ORIGINAL_MACHINE
            if RUNTIME._Machine is not ORIGINAL_MACHINE:raise ValueError("private diagnostic VM class remains patched")
    except BaseException as error:
        SUMMARY.update(status="failed",profile_finalization_error_type=type(error).__name__,
            profile_finalization_error=str(error),profile_finalization_traceback=traceback.format_exc())
    try:
        if SOURCE_BEFORE is not None:
            after=source_inventory()
            save("source-after.json",after)
            SUMMARY["source_unchanged"]=after==SOURCE_BEFORE
            if after!=SOURCE_BEFORE:raise ValueError("source changed")
        if META_BEFORE is not None:
            after=metadata("after")
            save("metadata-after.json",after)
            SUMMARY["raw_head_index_and_semantic_tree_unchanged"]=after==META_BEFORE
            if after!=META_BEFORE:raise ValueError("Git identity changed")
        methods_unchanged()
        if read_regular(binding_path)[0]!=binding_raw:
            raise ValueError("source binding changed")
        if digest(Path(sys.executable).resolve().read_bytes())!=B["python_executable_sha256"] or digest(Path(B["git"]).read_bytes())!=B["git_sha256"]:
            raise ValueError("Python/Git identity changed")
    except BaseException as error:
        SUMMARY.update(status="failed",postcheck_error_type=type(error).__name__,
            postcheck_error=str(error),postcheck_traceback=traceback.format_exc())
    if DEADLINE_NS is not None and time.monotonic_ns()>=DEADLINE_NS:
        SUMMARY.update(status="failed",deadline_exceeded=True)
    SUMMARY["seconds"]=time.monotonic()-STARTED
    SUMMARY["binding_sha256"]=digest(binding_raw)
    save("qualification-summary.json",SUMMARY)
    print(json.dumps({key:SUMMARY.get(key) for key in
        ("status","tests_run","expected_tests","seconds","error_type","error","postcheck_error")},sort_keys=True),flush=True)
if DEADLINE_NS is not None and time.monotonic_ns()>=DEADLINE_NS:
    SUMMARY["status"]="failed"
sys.exit(0 if SUMMARY["status"]=="passed" else 1)
