from __future__ import annotations
import hashlib, json, os, stat, subprocess, sys, time, traceback, unittest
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

SUMMARY={"schema":"hepta.audit.unified65-matching-cold-observation.v1","status":"started",
    "source_tree":B["source_tree"],"source_head":"unborn; published base is separate",
    "published_base":B["published_base"],"formal_qualification_seconds":180,"formal_cleanup_seconds":3,
    "formal_cli_launched":False,"formal_outcome":"NOT_STARTED"}
SOURCE_BEFORE=None
META_BEFORE=None
try:
    if OUT.exists():raise ValueError("fresh cold output directory already exists")
    OUT.mkdir(mode=0o700)
    (OUT/"tmp").mkdir()
    manifest_raw=Path(B["source_manifest"]["path"]).read_bytes()
    if len(manifest_raw)!=B["source_manifest"]["bytes"] or digest(manifest_raw)!=B["source_manifest"]["sha256"]:raise ValueError("source manifest raw SHA differs")
    INVENTORY=load_inventory(manifest_raw)
    if len(INVENTORY)!=B["source_files"] or sum(row["bytes"] for row in INVENTORY)!=B["source_bytes"]:
        raise ValueError("source manifest count/bytes differs")
    methods_unchanged()
    if (B["qualification_seconds"]!=180 or B["cleanup_seconds"]!=3
        or B["expected_source_closure"]!=1087):
        raise ValueError("frozen original cold limits/closure differ")
    if any(key.startswith("HEPTA_HIA_") and key.endswith("_MANIFEST") for key in os.environ):
        raise ValueError("ambient owner selection is not silently cleared")
    if digest((SOURCE/"tools/hia_selfhost_process_owner.py").read_bytes())!=B["owner_sha256"]:
        raise ValueError("original lifecycle owner bytes differ")
    if digest((SOURCE/"tools/replay_hia_selfhost_cold.py").read_bytes())!=B["replay_sha256"] or digest((SOURCE/"tools/qualify_hia_selfhost.py").read_bytes())!=B["qualifier_sha256"]:
        raise ValueError("official replay/qualifier bytes differ")
    if sys.flags.isolated!=1 or not sys.dont_write_bytecode:raise ValueError("isolated no-bytecode Python required")
    if digest(Path(sys.executable).resolve().read_bytes())!=B["python_executable_sha256"] or digest(Path(B["git"]).read_bytes())!=B["git_sha256"]:
        raise ValueError("Python/Git tool identity differs")
    prior_raw=Path(B["source_predecessor"]["path"]).read_bytes()
    if digest(prior_raw)!=B["source_predecessor"]["sha256"]:raise ValueError("original source gate report differs")
    prior=json.loads(prior_raw)
    if (prior.get("status")!="passed" or prior.get("tests_run")!=95 or prior.get("tree")!=B["source_tree"]
        or prior.get("source_unchanged") is not True
        or prior.get("raw_head_index_and_semantic_tree_unchanged") is not True
        or any(prior.get(key)!=[] for key in ("failures","errors","skipped","expected_failures","unexpected_successes"))):
        raise ValueError("required exact Source95 gate did not pass")
    prior_owner_raw=Path(B["source_predecessor_owner"]["path"]).read_bytes()
    if (len(prior_owner_raw)!=B["source_predecessor_owner"]["bytes"]
        or digest(prior_owner_raw)!=B["source_predecessor_owner"]["sha256"]):
        raise ValueError("original Source95 owner bytes differ")
    prior_owner=json.loads(prior_owner_raw)
    if (prior_owner.get("status")!="OWNED_PROCESS_COMPLETED" or prior_owner.get("returncode")!=0
        or prior_owner.get("supervisor_returncode")!=0 or prior_owner.get("timed_out") is not False
        or prior_owner.get("exit_observed_before_deadline") is not True
        or prior_owner.get("qualification_seconds")!=120 or prior_owner.get("cleanup_seconds")!=3
        or prior_owner.get("cleanup",{}).get("complete") is not True
        or prior_owner.get("cleanup",{}).get("observed_echild") is not True
        or prior_owner.get("cleanup",{}).get("leader_reaped") is not True):
        raise ValueError("Source95 whole lifecycle did not pass")
    core_raw=Path(B["core_predecessor"]["path"]).read_bytes()
    if (len(core_raw)!=B["core_predecessor"]["bytes"]
        or digest(core_raw)!=B["core_predecessor"]["sha256"]):
        raise ValueError("original complete Core result bytes differ")
    core=json.loads(core_raw)
    core_owner_raw=Path(B["core_predecessor_owner"]["path"]).read_bytes()
    if (len(core_owner_raw)!=B["core_predecessor_owner"]["bytes"]
        or digest(core_owner_raw)!=B["core_predecessor_owner"]["sha256"]):
        raise ValueError("original complete Core owner bytes differ")
    core_owner=json.loads(core_owner_raw)
    if (core.get("schema")!="hepta.audit.unified65-complete-core-controls.v1"
        or core.get("status")!="passed" or core.get("tree")!=B["source_tree"]
        or core.get("full_core_command_exit")!=0 or core.get("full_core_result",{}).get("status")!="PASS"
        or core.get("source_unchanged") is not True
        or core.get("raw_head_index_and_semantic_tree_unchanged") is not True
        or core_owner.get("status")!="OWNED_PROCESS_COMPLETED"
        or core_owner.get("returncode")!=0 or core_owner.get("supervisor_returncode")!=0
        or core_owner.get("timed_out") is not False
        or core_owner.get("exit_observed_before_deadline") is not True
        or core_owner.get("qualification_seconds")!=180 or core_owner.get("cleanup_seconds")!=3
        or core_owner.get("cleanup",{}).get("complete") is not True
        or core_owner.get("cleanup",{}).get("observed_echild") is not True
        or core_owner.get("cleanup",{}).get("leader_reaped") is not True):
        raise ValueError("new same-source complete Core prerequisite did not pass")
    SOURCE_BEFORE=source_inventory()
    save("source-before.json",SOURCE_BEFORE)
    META_BEFORE=metadata("before")
    save("metadata-before.json",META_BEFORE)
    report_path=OUT/"hia-cold.json"
    argv=[sys.executable,"-B",str(SOURCE/"tools/replay_hia_selfhost_cold.py"),"--output",str(report_path)]
    save("command.json",{"argv":argv,"cwd":str(SOURCE),"official_owner_seconds":180,
        "official_cleanup_seconds":3,"outer_capture_watchdog_seconds":195,
        "watchdog_scope":"outer metadata/CLI transport only; never extends official qualification",
        "source_manifest_sha256":B["source_manifest"]["sha256"]})
    environment=dict(os.environ,PYTHONDONTWRITEBYTECODE="1",TMPDIR=str(OUT/"tmp"))
    command_started=time.monotonic()
    process=subprocess.Popen(argv,cwd=SOURCE,env=environment,stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    SUMMARY.update(formal_cli_launched=True,formal_outcome="UNKNOWN")
    try:
        stdout,stderr=process.communicate(timeout=195)
    except subprocess.TimeoutExpired as error:
        stdout=error.output if error.output is not None else b""
        stderr=error.stderr if error.stderr is not None else b""
        (OUT/"cli.stdout.partial").write_bytes(stdout)
        (OUT/"cli.stderr.partial").write_bytes(stderr)
        SUMMARY["outer_capture_watchdog_expired"]=True
        # Request ordinary termination; do not claim containment or accept a late report.
        process.terminate()
        try:
            drained_stdout,drained_stderr=process.communicate(timeout=3)
            if drained_stdout is not None:stdout=drained_stdout
            if drained_stderr is not None:stderr=drained_stderr
        except subprocess.TimeoutExpired as drain:
            if drain.output is not None:stdout=drain.output
            if drain.stderr is not None:stderr=drain.stderr
        finally:
            (OUT/"cli.stdout.partial").write_bytes(stdout)
            (OUT/"cli.stderr.partial").write_bytes(stderr)
        raise RuntimeError("outer CLI watchdog expired; no report accepted")
    (OUT/"cli.stdout").write_bytes(stdout)
    (OUT/"cli.stderr").write_bytes(stderr)
    SUMMARY.update(cli_returncode=process.returncode,cli_seconds=time.monotonic()-command_started,
        cli_stdout_sha256=digest(stdout),cli_stderr_sha256=digest(stderr))
    if process.returncode!=0:raise RuntimeError("original cold CLI failed")
    cold_raw=report_path.read_bytes()
    cold=json.loads(cold_raw)
    SUMMARY["reported_formal_status"]=cold.get("status")
    owner=cold.get("process_owner",{})
    owner_ok=(owner.get("status")=="OWNED_PROCESS_COMPLETED" and owner.get("returncode")==0
        and owner.get("supervisor_returncode")==0 and owner.get("timed_out") is False
        and owner.get("exit_observed_before_deadline") is True
        and owner.get("cleanup",{}).get("complete") is True
        and owner.get("cleanup",{}).get("observed_echild") is True
        and owner.get("cleanup",{}).get("leader_reaped") is True)
    if not owner_ok:raise ValueError("original cold lifecycle is not completely accepted")
    if (cold.get("status")!="COLD_SELFHOST_REPLAY_PASS" or len(cold.get("checks",{}))!=11
        or not all(value is True for value in cold["checks"].values())
        or cold.get("qualification_wall_limit_seconds")!=180 or cold.get("cleanup_wall_limit_seconds")!=3):
        raise ValueError("official cold result/checks/budget differ")
    contract_raw=(SOURCE/"docs/HIA_SELFHOST_CORE_SUPPORT.json").read_bytes()
    contract=json.loads(contract_raw)
    expected_files={**contract["source_identity"]["files"],
        "docs/HIA_SELFHOST_CORE_SUPPORT.json":digest(contract_raw)}
    inventory_by_path={row["path"]:row["sha256"] for row in INVENTORY}
    if len(expected_files)!=B["expected_source_closure"] or any(inventory_by_path.get(path)!=sha for path,sha in expected_files.items()):
        raise ValueError("source closure differs from full frozen source")
    if cold["source_manifest"]!=expected_files:raise ValueError("cold source closure differs")
    nested_path=Path(cold["nested_report"])
    if nested_path!=OUT/"hia-cold.cold/qualification.json":raise ValueError("unexpected nested report path")
    nested_raw=nested_path.read_bytes()
    if digest(nested_raw)!=cold["nested_report_sha256"]:raise ValueError("nested report bytes differ")
    nested=json.loads(nested_raw)
    if (nested.get("status")!="SELF_HOSTED_FIXED_CORE_PASS" or nested.get("source_manifest")!=expected_files
        or nested.get("checkout",{}).get("kind")!="source_export" or len(nested.get("checks",{}))!=5049
        or not all(value is True for value in nested["checks"].values())):
        raise ValueError("original full nested source-export qualification did not pass")
    generations=nested["generations"]
    modified=nested["modified_generations"]
    if len(generations)!=3 or len(modified)!=3:raise ValueError("generation count differs")
    bh=[row["produced_sha256"] for row in generations]
    mh=[row["produced_sha256"] for row in modified]
    if not (bh[0]==bh[1]==bh[2] and mh[0]!=mh[1] and mh[1]==mh[2] and mh[2]!=bh[2]):
        raise ValueError("original fixed-point/control identities differ")
    retained=[]
    for family,rows in (("B",generations),("M",modified)):
        for number,row in enumerate(rows,1):
            path=Path(row["produced_image"])
            data=path.read_bytes()
            if digest(data)!=row["produced_sha256"]:raise ValueError("retained generation bytes differ")
            retained.append({"label":family+str(number),"path":str(path),"bytes":len(data),"sha256":digest(data)})
    save("generation-files.json",retained)
    phase_path=nested_path.with_suffix(".evidence")/"phase-index.json"
    phase_raw=phase_path.read_bytes()
    phases=json.loads(phase_raw)
    (OUT/"phase-index-original.json").write_bytes(phase_raw)
    if (len(phases.get("phases",[]))!=38 or phases.get("completed")!=38 or phases.get("exceptions")!=0
        or any(row.get("state")!="completed" or row.get("report_status")!="PASS" for row in phases["phases"])):
        raise ValueError("original phase completion/sealing result differs")
    SUMMARY.update(status="passed",formal_outcome="PASS",cold_report={"path":str(report_path),"bytes":len(cold_raw),"sha256":digest(cold_raw)},
        nested_report={"path":str(nested_path),"bytes":len(nested_raw),"sha256":digest(nested_raw)},
        phase_index={"path":str(phase_path),"bytes":len(phase_raw),"sha256":digest(phase_raw)},
        outer_checks=11,nested_checks=5049,phase_count=38,source_closure_files=len(expected_files),generation_sha256=bh,
        modified_generation_sha256=mh,retained_generation_files=retained,
        actual_nested_checkout=nested["checkout"],owner=owner,
        official_wall_seconds=cold["wall_elapsed_ns"]/1000000000)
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
        methods_unchanged()
        if read_regular(binding_path)[0]!=binding_raw:
            raise ValueError("cold binding changed")
        if digest(Path(sys.executable).resolve().read_bytes())!=B["python_executable_sha256"] or digest(Path(B["git"]).read_bytes())!=B["git_sha256"]:
            raise ValueError("Python/Git tool identity changed")
    except BaseException as error:
        SUMMARY.update(status="failed",postcheck_error_type=type(error).__name__,postcheck_error=str(error))
    SUMMARY["seconds"]=time.monotonic()-STARTED
    SUMMARY["binding_sha256"]=digest(binding_raw)
    if OUT.is_dir():
        save("summary.json",SUMMARY)
    print(json.dumps({key:SUMMARY.get(key) for key in
        ("status","seconds","cli_seconds","outer_checks","nested_checks","source_closure_files","error_type","error","postcheck_error")},sort_keys=True),flush=True)
sys.exit(0 if SUMMARY["status"]=="passed" else 1)
