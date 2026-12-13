from __future__ import annotations
import hashlib, json, os, signal, stat, subprocess, sys, time, traceback, unittest
from pathlib import Path

binding_path=Path(sys.argv[1])
binding_raw=binding_path.read_bytes()
if hashlib.sha256(binding_raw).hexdigest()!=sys.argv[2]:
    raise SystemExit("native binding SHA differs")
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

def frozen_inputs():
    observed={}
    for name in ("cold","nested","compiler","cold_observation"):
        row=B[name]
        raw,_=read_regular(Path(row["path"]))
        if len(raw)!=row["bytes"] or digest(raw)!=row["sha256"]:
            raise ValueError("current cold input changed: "+name)
        observed[name]={"path":row["path"],"bytes":len(raw),"sha256":digest(raw)}
    return observed

def cold_admission():
    cold=json.loads(Path(B["cold"]["path"]).read_bytes())
    nested=json.loads(Path(B["nested"]["path"]).read_bytes())
    observation=json.loads(Path(B["cold_observation"]["path"]).read_bytes())
    contract_raw=(SOURCE/"docs/HIA_SELFHOST_CORE_SUPPORT.json").read_bytes()
    closure={**json.loads(contract_raw)["source_identity"]["files"],
        "docs/HIA_SELFHOST_CORE_SUPPORT.json":digest(contract_raw)}
    manifest={row["path"]:row["sha256"] for row in INVENTORY}
    if len(closure)!=B["expected_source_closure"] or any(manifest.get(path)!=sha for path,sha in closure.items()):
        raise ValueError("matching cold closure does not bind frozen source")
    if (cold.get("status")!="COLD_SELFHOST_REPLAY_PASS"
        or len(cold.get("checks",{}))!=11 or not all(value is True for value in cold["checks"].values())
        or cold.get("qualification_wall_limit_seconds")!=180 or cold.get("cleanup_wall_limit_seconds")!=3
        or cold.get("source_manifest")!=closure
        or cold.get("nested_report")!=B["nested"]["path"] or cold.get("nested_report_sha256")!=B["nested"]["sha256"]):
        raise ValueError("exact original cold replay did not qualify")
    if (nested.get("status")!="SELF_HOSTED_FIXED_CORE_PASS" or len(nested.get("checks",{}))!=5049
        or nested.get("source_manifest")!=closure or nested.get("checkout",{}).get("kind")!="source_export"
        or not all(value is True for value in nested["checks"].values())
        or nested["generations"][-1]["produced_image"]!=B["compiler"]["path"]
        or nested["generations"][-1]["produced_sha256"]!=B["compiler"]["sha256"]):
        raise ValueError("matching cold compiler/nested qualification differs")
    if (observation.get("status")!="passed" or observation.get("source_tree")!=B["source_tree"]
        or observation.get("source_unchanged") is not True
        or observation.get("raw_head_index_and_semantic_tree_unchanged") is not True
        or observation.get("source_closure_files")!=B["expected_source_closure"]
        or observation.get("phase_count")!=38 or observation.get("nested_checks")!=5049
        or observation.get("cold_report")!=B["cold"] or observation.get("nested_report")!=B["nested"]):
        raise ValueError("current-source cold observation differs")
    owned=cold["process_owner"]
    if (owned.get("status")!="OWNED_PROCESS_COMPLETED" or owned.get("returncode")!=0
        or owned.get("supervisor_returncode")!=0 or owned.get("timed_out") is not False
        or owned.get("exit_observed_before_deadline") is not True
        or owned.get("cleanup",{}).get("complete") is not True
        or owned.get("cleanup",{}).get("observed_echild") is not True
        or owned.get("cleanup",{}).get("leader_reaped") is not True):
        raise ValueError("cold owner did not complete")

def original_deadline():
    raw,_=read_regular(OUT/"process-owner.json.request.json")
    request=json.loads(raw)
    command=[sys.executable,"-I","-B",B["workload"],str(binding_path),sys.argv[2]]
    if (request.get("command")!=command or request.get("cwd")!=str(SOURCE)
        or request.get("qualification_seconds")!=180 or request.get("cleanup_seconds")!=3
        or request.get("implementation_sha256")!=B["owner_sha256"]
        or request.get("deadline_ns")-request.get("started_ns")!=180_000_000_000):
        raise ValueError("original whole-phase owner deadline differs")
    return request["deadline_ns"]

def run_native(deadline):
    command=[sys.executable,"-I","-B",B["child"],str(binding_path),sys.argv[2]]
    environment=dict(os.environ,PYTHONDONTWRITEBYTECODE="1",
        HEPTA_HIA_SCALAR_MODULES_COLD_REPORT=B["cold"]["path"],
        HEPTA_HIA_SCALAR_MODULES_FIXTURE_EVIDENCE=str(OUT/"fixture-retained"))
    started=time.monotonic_ns()
    command_deadline=min(deadline,started+150_000_000_000)
    process=None
    result={"command":command,"command_seconds":150,"whole_phase_deadline_ns":deadline,
        "command_deadline_ns":command_deadline,"timed_out":False,"returncode":None}
    stdout=b""
    stderr=b""
    try:
        if time.monotonic_ns()>=command_deadline:raise TimeoutError("whole deadline exhausted before native launch")
        process=subprocess.Popen(command,cwd=SOURCE,env=environment,stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,stderr=subprocess.PIPE,start_new_session=True)
        result["pid"]=process.pid
        remaining=(command_deadline-time.monotonic_ns())/1e9
        if remaining<=0:raise subprocess.TimeoutExpired(command,0)
        stdout,stderr=process.communicate(timeout=remaining)
        result["returncode"]=process.returncode
        result["leader_reaped"]=process.poll() is not None
        if time.monotonic_ns()>=command_deadline:raise TimeoutError("native command deadline exceeded")
    except subprocess.TimeoutExpired as error:
        result["timed_out"]=True
        if error.output is not None:stdout=error.output
        if error.stderr is not None:stderr=error.stderr
        if process is not None and process.poll() is None:
            try:os.killpg(process.pid,signal.SIGKILL)
            except ProcessLookupError:pass
        if process is not None:
            try:
                drained_stdout,drained_stderr=process.communicate(timeout=3)
                if drained_stdout is not None:stdout=drained_stdout
                if drained_stderr is not None:stderr=drained_stderr
            except subprocess.TimeoutExpired as drain:
                if drain.output is not None:stdout=drain.output
                if drain.stderr is not None:stderr=drain.stderr
                result["capture_cleanup_incomplete"]=True
            result["returncode"]=process.returncode
            result["leader_reaped"]=process.poll() is not None
        raise TimeoutError("native150 or original whole180 deadline expired") from error
    finally:
        (OUT/"native-controls.stdout").write_bytes(stdout)
        (OUT/"native-controls.stderr").write_bytes(stderr)
        result["seconds"]=(time.monotonic_ns()-started)/1e9
        result["stdout_sha256"]=digest(stdout)
        result["stderr_sha256"]=digest(stderr)
        save("native-command.json",result)
    if result["returncode"]!=0:raise AssertionError("native6 command failed")
    return result

SUMMARY={"schema":"hepta.audit.typed-module-integration-native-controls.v1","status":"started",
    "source_tree":B["source_tree"],"published_base":B["published_base"],
    "scope":"FINITE_TYPED_SCALAR_MODULE_ABI_CONTROLS","expected_tests":6,
    "qualification_seconds":180,"cleanup_seconds":3,"test_command_seconds":150,
    "compiler_child_seconds":20,"package_qualification_performed":False,
    "solver_qualification_performed":False,"MCP_composition_qualified":False,
    "cold_report_sha256":B["cold"]["sha256"],"compiler_sha256":B["compiler"]["sha256"],
    "arm_target_native_execution":False,
    "own_linux_x86_64_linked_execution":True,"general_module_ABI_qualified":False}
SOURCE_BEFORE=None
META_BEFORE=None
INPUTS_BEFORE=None
try:
    manifest_raw=Path(B["source_manifest"]["path"]).read_bytes()
    if len(manifest_raw)!=B["source_manifest"]["bytes"] or digest(manifest_raw)!=B["source_manifest"]["sha256"]:raise ValueError("source manifest raw SHA differs")
    if B["test_count"]!=6 or B["qualification_seconds"]!=180 or B["cleanup_seconds"]!=3 or B["command_seconds"]!=150:
        raise ValueError("original native whole/command/cleanup bounds differ")
    INVENTORY=load_inventory(manifest_raw)
    if len(INVENTORY)!=B["source_files"] or sum(row["bytes"] for row in INVENTORY)!=B["source_bytes"]:
        raise ValueError("source manifest count/bytes differs")
    methods_unchanged()
    if sys.flags.isolated!=1 or not sys.dont_write_bytecode:raise ValueError("isolated no-bytecode Python required")
    if digest(Path(sys.executable).resolve().read_bytes())!=B["python_executable_sha256"]:
        raise ValueError("Python executable identity differs")
    if digest(Path(B["git"]).read_bytes())!=B["git_sha256"]:raise ValueError("Git executable identity differs")
    if any(key.startswith("HEPTA_HIA_") and key.endswith("_MANIFEST") for key in os.environ):
        raise ValueError("ambient native selection present")
    if any(key in os.environ for key in (
        "HEPTA_HIA_SCALAR_MODULES_COLD_REPORT", "HEPTA_HIA_SCALAR_MODULES_FIXTURE_EVIDENCE")):
        raise ValueError("typed module cold/evidence must originate from this binding")
    deadline=original_deadline()
    SOURCE_BEFORE=source_inventory()
    save("source-before.json",SOURCE_BEFORE)
    META_BEFORE=metadata("before")
    save("metadata-before.json",META_BEFORE)
    INPUTS_BEFORE=frozen_inputs()
    save("cold-inputs-before.json",INPUTS_BEFORE)
    cold_admission()
    SUMMARY["command"]=run_native(deadline)
    result=json.loads((OUT/"native-test-result.json").read_bytes())
    if (result.get("status")!="passed" or result.get("tests_run")!=6
        or result.get("failures") or result.get("errors") or result.get("skipped")
        or result.get("expected_failures") or result.get("unexpected_successes")
        or result.get("cold_report_sha256")!=B["cold"]["sha256"]):
        raise AssertionError("complete native6 did not pass")
    for key in ("tests_run","test_ids","failures","errors","skipped","expected_failures","unexpected_successes"):
        SUMMARY[key]=result[key]
    selection_path=OUT/"fixture-retained/selection.json"
    selection_raw,_=read_regular(selection_path)
    selection=json.loads(selection_raw)
    cold=json.loads(read_regular(Path(B["cold"]["path"]))[0])
    if (selection.get("schema")!="hepta.audit.typed-scalar-module-native-selection.v1"
        or selection.get("mode")!="MATCHING_SOURCE_COLD"
        or selection.get("cold_report_sha256")!=B["cold"]["sha256"]
        or selection.get("compiler_sha256")!=B["compiler"]["sha256"]
        or selection.get("source_manifest")!=cold["source_manifest"]):
        raise ValueError("actual typed module selections do not bind the current cold source")
    roles={
        "graph":("examples/hia_bootstrap/core_module_graph.hepta","hepta.hia.core-module-graph-native.v1"),
        "object":("examples/hia_bootstrap/scalar_module_object.hepta","hepta.hia.scalar-module-object-native.v1"),
        "linker":("examples/hia_bootstrap/elf_static_linker.hepta","hepta.hia.elf-linker-native.v1")}
    identities=selection.get("three_native_images")
    if type(identities) is not dict or set(identities)!=set(roles):
        raise ValueError("exact three typed module owner roles are required")
    for role,(source_path,schema) in roles.items():
        identity=identities[role]
        if (identity.get("role")!=role or identity.get("schema")!=schema
            or identity.get("host")!="linux-x86_64-lp64"
            or identity.get("source_sha256")!=cold["source_manifest"][source_path]
            or identity.get("compiler_sha256")!=B["compiler"]["sha256"]):
            raise ValueError("actual typed module owner identity differs: "+role)
        manifest_path=Path(identity["manifest_path"])
        if manifest_path!=OUT/"fixture-retained"/("build-"+role)/"manifest.json":
            raise ValueError("actual typed module manifest path differs: "+role)
        manifest_raw,_=read_regular(manifest_path)
        manifest=json.loads(manifest_raw)
        if (digest(manifest_raw)!=identity["manifest_sha256"] or manifest.get("schema")!=schema
            or manifest.get("source_sha256")!=identity["source_sha256"]
            or manifest.get("compiler_sha256")!=identity["compiler_sha256"]
            or manifest.get("image_sha256")!=identity["image_sha256"]):
            raise ValueError("actual typed module manifest bytes differ: "+role)
        image_path=Path(identity["image_path"])
        if image_path.parent!=manifest_path.parent:
            raise ValueError("typed module image escaped its fresh component directory")
        image_raw,_=read_regular(image_path)
        if digest(image_raw)!=identity["image_sha256"]:
            raise ValueError("actual typed module image bytes differ: "+role)
    retained=[]
    retained_root=OUT/"fixture-retained"
    for path in sorted(retained_root.rglob("*")):
        if path.is_symlink():raise ValueError("unexpected retained typed module symlink")
        if path.is_dir():continue
        raw,info=read_regular(path)
        retained.append({"path":str(path),"relative_path":str(path.relative_to(retained_root)),
            "bytes":len(raw),"sha256":digest(raw),"physical_mode":stat.S_IMODE(info.st_mode)})
    if not retained:raise ValueError("original typed module evidence was not retained")
    save("retained-fixture-manifest.json",{"source_tree":B["source_tree"],"files":retained,
        "scope":"FINITE_TYPED_SCALAR_MODULE_ABI_CONTROLS","general_module_ABI_qualified":False})
    SUMMARY["actual_native_selection"]=selection
    SUMMARY["selection_json"]={"path":str(selection_path),"bytes":len(selection_raw),"sha256":digest(selection_raw)}
    SUMMARY["native_test_result_sha256"]=digest((OUT/"native-test-result.json").read_bytes())
    retained_path=OUT/"retained-fixture-manifest.json"
    SUMMARY["retained_fixture_manifest"]={"path":str(retained_path),"bytes":retained_path.stat().st_size,
        "sha256":digest(retained_path.read_bytes())}
    SUMMARY["status"]="passed"
except BaseException as error:
    SUMMARY.update(status="failed",error_type=type(error).__name__,error=str(error),traceback=traceback.format_exc())
finally:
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
        if INPUTS_BEFORE is not None:
            after=frozen_inputs()
            save("cold-inputs-after.json",after)
            SUMMARY["cold_inputs_unchanged"]=after==INPUTS_BEFORE
            if after!=INPUTS_BEFORE:raise ValueError("cold inputs changed")
        methods_unchanged()
        if read_regular(binding_path)[0]!=binding_raw:raise ValueError("native binding changed")
        if digest(Path(sys.executable).resolve().read_bytes())!=B["python_executable_sha256"] or digest(Path(B["git"]).read_bytes())!=B["git_sha256"]:
            raise ValueError("Python/Git tool bytes changed")
    except BaseException as error:
        SUMMARY.update(status="failed",postcheck_error_type=type(error).__name__,
            postcheck_error=str(error),postcheck_traceback=traceback.format_exc())
    SUMMARY["seconds"]=time.monotonic()-STARTED
    SUMMARY["binding_sha256"]=digest(binding_raw)
    save("qualification-summary.json",SUMMARY)
    print(json.dumps({key:SUMMARY.get(key) for key in
        ("status","tests_run","expected_tests","seconds","error_type","error","postcheck_error")},sort_keys=True),flush=True)
sys.exit(0 if SUMMARY["status"]=="passed" else 1)
