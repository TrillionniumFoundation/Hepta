"""Closed exact4ff0 reference-VM diagnostic helpers; no product imports here."""
from __future__ import annotations
import hashlib,json,os,platform,re,shutil,stat,subprocess,sys,time
from pathlib import Path,PurePosixPath

REPOSITORY="TrillionniumFoundation/Hepta"
BRANCH="audit/hia-reference-vm-budget-diagnostic-a6095"
CONTROLLER_PARENT="55c82c72062cfb0759746f5a6f19a26234238680"
AUTHOR_COMMIT="33bc191ca295e12ed76ba5a9aa47ca5d87f0d752"
AUTHOR_TREE="53b0c6b84987495ee95d0b86e0f85cadc1acf37c"
AUTHOR_PARENT="aa089d4355f186012282455df34b366225802443"
SUBJECT_TREE="4ff0e4639ac6fed6252fbfa440bc2b4b021a8798"
SOURCE_MAP_SHA="f5c2ff6f4a0a0faaf27dbb31f0502b79eb07f4f981671a18d63e93a2aa3739f5"
HEAD_TEXT="ref: refs/heads/authoring/unified65-qualification-source\n"
METHODS=("github_unified65_qualification_context_v1.py",
 "github_unified65_qualification_prepare_v1.py","github_unified65_qualification_driver_v1.py",
 "github_unified65_qualification_collect_v1.py","unified65_materialize_workload_v1.py",
 "unified65_owned_launcher_v1.py","unified65_source95_workload_v1.py",
 "unified65_source95_launcher_v1.py","unified65_reference_vm_profile_v1.py")
PHASES=("materialize","reference_vm_diagnostic")
CAPTURES={"materialize":195,"reference_vm_diagnostic":135}
LIMITS={"materialize_seconds":180,"generation_command_seconds":30,"materialize_git_seconds":15,
 "source_seconds":120,"cleanup_seconds":3,
 "driver_precheck_seconds":60,"driver_postcheck_seconds":60,
 "bootstrap_seconds":60,"collector_seconds":60}
OUT=None
DEADLINE=None
COMMANDS=[]
NOTICE_BYTES=0
def notice(value):
    """Only a derived console notice; full original bytes remain in their files."""
    global NOTICE_BYTES
    raw=(json.dumps(value,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()
    require(NOTICE_BYTES+len(raw)<=8192,"first-party notice budget exhausted")
    sys.stdout.buffer.write(raw);sys.stdout.buffer.flush();NOTICE_BYTES+=len(raw)
os.umask(0o077)
SOURCE_SPECS=[["tests.test_hia_scalar_helper_native_frontend.ScalarHelperFrontendSourceTests.test_partial_module_representation_does_not_fabricate_or_admit_an_import",1],["tests.test_hia_scalar_helper_native_packet.ScalarHelperPacketSourceTests.test_independent_VM_full_frame_and_real_partial_import_not_admitted",1]]
DIAGNOSTIC_SPEC=json.loads("{\"schema\":\"hepta.audit.reference-vm-budget-diagnostic.v1\",\"exact_test_ids\":[\"tests.test_hia_scalar_helper_native_frontend.ScalarHelperFrontendSourceTests.test_partial_module_representation_does_not_fabricate_or_admit_an_import\",\"tests.test_hia_scalar_helper_native_packet.ScalarHelperPacketSourceTests.test_independent_VM_full_frame_and_real_partial_import_not_admitted\"],\"original_reference_max_steps\":2000000,\"diagnostic_max_steps\":4000000,\"diagnostic_machine_limit\":3,\"original_heap_bytes\":16777216,\"original_allocation_fail_at\":null,\"original_max_call_depth\":256,\"original_threshold_observation_step\":2000001,\"expected_machine_counts_if_both_original_methods_complete\":[1,2],\"instrumentation\":\"Task-private subclass delegates original invoke/tick, changes only the constructor step ceiling within unittest.mock.patch.object, and counts HIA calls/inclusive/exclusive ticks. No product file edits.\",\"raw_capture\":\"Exact JSON payload, final output buffer, and returned-prefix bytes when original result is a valid length. Original unittest assertions unchanged.\",\"checkpoints\":\"Machine start, original-budget crossing, terminal invoke. Interrupted execution retains latest observed lower-bound ticks without invented terminal total.\",\"one_attempt_per_original_method\":true,\"retry_or_step_escalation\":false,\"profile_wall_time_includes_instrumentation\":true,\"prior_2000000_step_failure_relabelled\":false,\"qualification_pass\":false,\"original_product_caps_unchanged\":{\"functions\":128,\"blocks\":1536,\"instructions\":8192},\"scope\":\"REFERENCE_VM_DIAGNOSTIC_ONLY_NOT_SOURCE95_CORE_COLD_NATIVE_MCP_OR_FORMAL\"}")

def require(value,message):
    if not value:raise ValueError(message)

def sha(data):return hashlib.sha256(data).hexdigest()

def blob(data):return hashlib.sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest()

def wire(value):return (json.dumps(value,sort_keys=True,indent=2,ensure_ascii=False,allow_nan=False)+"\n").encode()

def hex_value(value,length):return type(value) is str and re.fullmatch("[0-9a-f]{%d}"%length,value) is not None

def positive(value):return type(value) is int and value>0

def reset_clock(seconds):global DEADLINE;DEADLINE=time.monotonic()+seconds

def remaining(limit=10):
    require(DEADLINE is not None,"bounded stage clock required")
    left=min(limit,DEADLINE-time.monotonic())
    require(left>0,"hosted metadata/capture deadline exhausted")
    return left

def safe(name):
    require(type(name) is str and name and "\0" not in name and "\\" not in name,"invalid relative path")
    p=PurePosixPath(name)
    require(not p.is_absolute() and p.as_posix()==name
        and all(x not in ("",".","..",".git") for x in p.parts),"unsafe relative path")
    return name

def ordinary_dir(path):
    path=Path(path)
    require(path.is_dir() and not path.is_symlink() and path.resolve()==path,"ordinary absolute directory required")
    return path

def create(path,data):
    path=Path(path);ordinary_dir(path.parent)
    with path.open("xb") as stream:stream.write(data)

def mkdir(path):
    path=Path(path);ordinary_dir(path.parent);path.mkdir(mode=0o700);return path

def regular(path,limit=16*1024*1024,allow_writable=False):
    path=Path(path);before=path.lstat()
    require(stat.S_ISREG(before.st_mode) and before.st_nlink==1 and before.st_uid==os.geteuid()
      and (allow_writable or not before.st_mode&0o022) and before.st_size<=limit,"owned bounded regular file required: "+str(path))
    with os.fdopen(os.open(path,os.O_RDONLY|os.O_NOFOLLOW),"rb") as stream:
        opened=os.fstat(stream.fileno());data=stream.read(limit+1);after=os.fstat(stream.fileno())
    final=path.lstat()
    state=lambda s:(s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_nlink,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
    require(state(before)==state(opened)==state(after)==state(final) and len(data)<=limit,"file changed while read")
    return data,before

def art(path,limit=16*1024*1024):
    data,_=regular(path,limit);return {"path":str(path),"bytes":len(data),"sha256":sha(data)}

def checked_art(row):
    require(type(row) is dict and art(row["path"])==row,"original artifact identity differs")
    return json.loads(regular(row["path"])[0])

def record_bytes(data):return {"bytes":len(data),"sha256":sha(data),"git_blob":blob(data)}

def command(argv,cwd,env=None,limit=10,input_bytes=None,allow_stderr=False):
    n=len(COMMANDS);start=time.monotonic();timeout=remaining(limit)
    try:
        result=subprocess.run(argv,cwd=cwd,env=env,stdin=subprocess.DEVNULL if input_bytes is None else None,
          input=input_bytes,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=timeout,check=False)
    except subprocess.TimeoutExpired as e:
        if OUT is not None:
            create(OUT/("command-%03d.stdout.partial"%n),e.output if e.output is not None else b"")
            create(OUT/("command-%03d.stderr.partial"%n),e.stderr if e.stderr is not None else b"")
        COMMANDS.append({"argv":argv,"seconds":time.monotonic()-start,"timeout_seconds":timeout,
          "timed_out":True,"stdout_available":e.output is not None,"stderr_available":e.stderr is not None})
        raise
    require(OUT is not None,"command evidence directory required")
    stdout=OUT/("command-%03d.stdout"%n);stderr=OUT/("command-%03d.stderr"%n)
    create(stdout,result.stdout);create(stderr,result.stderr)
    COMMANDS.append({"argv":argv,"seconds":time.monotonic()-start,"timeout_seconds":timeout,
      "returncode":result.returncode,"timed_out":False,"stdout":art(stdout),"stderr":art(stderr),
      "stdin_bytes":len(input_bytes) if input_bytes is not None else None,
      "stdin_sha256":sha(input_bytes) if input_bytes is not None else None})
    require(result.returncode==0 and (allow_stderr or not result.stderr),"original command failed")
    remaining()
    return result.stdout

def stages(raw):
    rows={}
    for part in raw.split(b"\0"):
        if not part:continue
        fields,name=part.split(b"\t",1);mode,sha_id,stage=fields.split();name=safe(name.decode())
        require(stage==b"0" and name not in rows and mode in (b"100644",b"100755")
          and hex_value(sha_id.decode(),40),"invalid or duplicate stage row")
        rows[name]={"mode":mode.decode(),"git_blob":sha_id.decode()}
    return rows

def source_snapshot(root,expected):
    names=[]
    for directory,dirs,files in os.walk(root):
        dirs[:]=[n for n in dirs if n!=".git"]
        for n in dirs:require(not (Path(directory)/n).is_symlink(),"source directory symlink")
        names.extend(str((Path(directory)/n).relative_to(root)) for n in files)
    require(set(names)==set(expected) and len(names)==len(expected),"complete source path set differs")
    result={}
    for name,row in sorted(expected.items()):
        remaining();safe(name)
        require(set(row)=={"mode","size","sha256","git_blob"} and row["mode"] in ("100644","100755"),
          "original full source map shape differs")
        data,info=regular(root/name)
        got={"mode":"100755" if info.st_mode&0o111 else "100644","size":len(data),"sha256":sha(data),"git_blob":blob(data)}
        require(got==row,"source bytes/mode differ: "+name);result[name]=got
    return result

def binary(path):
    path=Path(path).resolve(strict=True);a=path.stat()
    require(stat.S_ISREG(a.st_mode),"resolved ordinary tool required")
    h=hashlib.sha256();size=0
    with path.open("rb") as stream:
        b=os.fstat(stream.fileno())
        while True:
            remaining();chunk=stream.read(1024*1024)
            if not chunk:break
            h.update(chunk);size+=len(chunk)
        c=os.fstat(stream.fileno())
    d=path.stat();state=lambda x:(x.st_dev,x.st_ino,x.st_mode,x.st_uid,x.st_nlink,x.st_size,x.st_mtime_ns,x.st_ctime_ns)
    require(state(a)==state(b)==state(c)==state(d) and size==a.st_size,"tool changed during hashing")
    return {"path":str(path),"bytes":size,"sha256":h.hexdigest()}

def accepted_owner(v,seconds):
    return (v.get("status")=="OWNED_PROCESS_COMPLETED" and v.get("returncode")==0
      and v.get("supervisor_returncode")==0 and v.get("timed_out") is False
      and v.get("exit_observed_before_deadline") is True
      and v.get("qualification_seconds")==seconds and v.get("cleanup_seconds")==3
      and v.get("cleanup",{}).get("complete") is True
      and v.get("cleanup",{}).get("leader_reaped") is True
      and v.get("cleanup",{}).get("observed_echild") is True)

def accepted_capture(v,seconds,request,phase):
    return (v.get("schema")=="hepta.audit.hosted-entry-capture.v1"
      and v.get("status")=="ENTRY_CAPTURE_COMPLETED" and v.get("phase")==phase
      and v.get("returncode")==0 and v.get("timed_out") is False
      and v.get("exit_observed_before_capture_deadline") is True
      and v.get("capture_watchdog_seconds")==seconds and v.get("capture_cleanup_seconds")==3
      and v.get("stdout_eof") is True and v.get("stderr_eof") is True
      and v.get("leader_reaped") is True and v.get("request")==request
      and type(v.get("seconds")) in (int,float) and 0<=v["seconds"]<=seconds
      and v.get("formal_owner_lifecycle_claimed") is False
      and v.get("descendant_reap_status")=="NOT_OBSERVED_BY_CAPTURE"
      and v.get("exception") is None)

def git(binary,source,args,index=None,input_bytes=None,limit=10):
    env=dict(os.environ,GIT_OPTIONAL_LOCKS="0",GIT_NO_REPLACE_OBJECTS="1",PYTHONDONTWRITEBYTECODE="1")
    if index is not None:env["GIT_INDEX_FILE"]=str(index)
    return command([binary,"--no-replace-objects","-C",str(source),*args],source,env,
                   limit=limit,input_bytes=input_bytes)

def plan(controller,enabled_required=True):
    raw,_=regular(controller/"qualification-plan.json",1024*1024);p=json.loads(raw)
    require(p["schema"]=="hepta.audit.unified65-reference-vm-diagnostic-plan.v1"
      and p["repository"]==REPOSITORY and p["controller_branch"]==BRANCH
      and p["python_pin"]=="3.14.10" and p["limits"]==LIMITS
      and p["capture_limits"]==CAPTURES and p["phase_order"]==list(PHASES)
      and p["controller_parent"]==CONTROLLER_PARENT and p["controller_complete_files"]==13,
      "closed qualification plan differs")
    if enabled_required:
        require(p["enabled"] is True and p["status"]=="REVIEWED_FOR_REFERENCE_VM_DIAGNOSTIC",
          "independent reference-VM diagnostic is disabled")
    require(p["author"]=={"commit":AUTHOR_COMMIT,"tree":AUTHOR_TREE,"parent":AUTHOR_PARENT,
      "source_count":3279,"source_bytes":85674995},"actual author checkout differs")
    s=p["subject"]
    require(s["tree"]==SUBJECT_TREE and s["source_count"]==3284 and s["source_bytes"]==86819881
      and s["authority_files"]==1086 and s["closure_files"]==1087 and s["core_closure_files"]==39
      and s["product_commit"] is None and s["source_export_kind"]=="unborn_source_export",
      "new source identity/authority differs; no predicted product commit is admitted")
    require(s["source_manifest"]=={"bytes":819991,"sha256":SOURCE_MAP_SHA,
      "git_blob":"d82d8a9ee9a8449218a7aee997d50f392ca18d56"},"full source identity map differs")
    require([(r["selector"],r["count"]) for r in p["source_selectors"]]==
      [tuple(x) for x in SOURCE_SPECS]
      and sum(r["count"] for r in p["source_selectors"])==2
      and all(len(r["test_ids"])==r["count"] and len(set(r["test_ids"]))==r["count"]
              for r in p["source_selectors"]),"exact two diagnostic method IDs differ")
    require(p["reference_vm_diagnostic"]==DIAGNOSTIC_SPEC and p["diagnostic_test_count"]==2
      and p["qualification_pass"] is False and p["cold_executed_in_this_controller"] is False
      and p["complete_Core_executed_in_this_controller"] is False,"diagnostic scope differs")
    require(len(p["generation_arguments"])==9 and len(p["generated"])==10
      and set(p["generated"])==set(p["author_generated_before"])
      and p["official_generation_rounds_for_materialization"]==1
      and p["original_metadata_rerun"] is False and p["new_qualification"] is False
      and p["formal_in_this_controller"] is False and p["module_native_tests_in_this_controller"] is False,
      "materialization and qualification scopes differ")
    require(p["original_metadata"]["controller_commit"]=="ea293ee06c0f2512c38243340f0f7f02c00a078c"
      and p["original_metadata"]["run_id"]==49106885661
      and p["original_metadata"]["job_id"]==151057458823
      and p["original_metadata"]["qualification_inherited"] is False,
      "original metadata identity must not become a qualification")
    return raw,p

def environment():
    require(os.environ.get("GITHUB_ACTIONS")=="true" and os.environ.get("GITHUB_REPOSITORY")==REPOSITORY
      and os.environ.get("GITHUB_EVENT_NAME")=="push"
      and os.environ.get("GITHUB_REF")=="refs/heads/"+BRANCH,"actual isolated hosted controller push required")
    require(sys.version_info[:3]==(3,14,10) and platform.system()=="Linux"
      and platform.machine()=="x86_64" and sys.byteorder=="little"
      and os.environ.get("RUNNER_OS")=="Linux" and os.environ.get("RUNNER_ARCH")=="X64",
      "actual Python3.14.10/Linux-x64 required")
    require(sys.flags.isolated==1 and sys.dont_write_bytecode,"isolated no-bytecode controller required")
    require(not any(k.startswith("HEPTA_HIA_") and
      (k.endswith("_MANIFEST") or k.endswith("_COLD_REPORT") or k.endswith("_FIXTURE_EVIDENCE"))
      for k in os.environ),"ambient native/cold selections are rejected rather than cleared")
    run=os.environ["GITHUB_RUN_ID"];attempt=os.environ["GITHUB_RUN_ATTEMPT"];commit=os.environ["GITHUB_SHA"]
    require(run.isdecimal() and attempt=="1" and hex_value(commit,40),"one original hosted attempt required")
    return {"kind":"github-actions-hosted","repository":REPOSITORY,"controller_commit":commit,
      "controller_ref":os.environ["GITHUB_REF"],"run_id":run,"run_attempt":attempt,
      "runner_os":os.environ["RUNNER_OS"],"runner_arch":os.environ["RUNNER_ARCH"],
      "python_version":list(sys.version_info[:3]),"python_argv":sys.executable,"uid":os.geteuid(),
      "platform":platform.platform(),"private_ai395_identity_inherited":False}

def task_path():
    temp=ordinary_dir(Path(os.environ["RUNNER_TEMP"]))
    return temp/("hepta-reference-vm-diagnostic-"+os.environ["GITHUB_RUN_ID"]+"-"+os.environ["GITHUB_RUN_ATTEMPT"])

def methods(controller):
    raw,_=regular(controller/"method-manifest.json",65536);v=json.loads(raw)
    require(v["schema"]=="hepta.audit.unified65-reference-vm-diagnostic-methods.v1"
      and set(v["methods"])==set(METHODS),"closed method inventory differs")
    for name,pin in v["methods"].items():
        require(record_bytes(regular(controller/name)[0])==pin,"frozen method differs: "+name)
    for name,pin in v["sealed"].items():
        require(name in ("qualification-plan.json","expected-source-manifest.json")
          and record_bytes(regular(controller/name)[0])==pin,"sealed qualification input differs")
    require(set(v["sealed"])=={"qualification-plan.json","expected-source-manifest.json"},
      "sealed inputs incomplete")
    w=v["workflow"];safe(w["path"])
    require(w["path"]==".github/workflows/hia-reference-vm-budget-diagnostic-a6095.yml"
      and record_bytes(regular(controller.parent/w["path"])[0])==
      {k:w[k] for k in ("bytes","sha256","git_blob")},"actual controller workflow differs")
    return raw,v

def expected_map(controller,p):
    raw,_=regular(controller/"expected-source-manifest.json",2*1024*1024)
    require(record_bytes(raw)==p["subject"]["source_manifest"],"fixed complete source map bytes differ")
    after=json.loads(raw)
    require(len(after)==3284 and sum(r["size"] for r in after.values())==86819881,
      "complete target source denominator differs")
    require({n:after[n] for n in p["generated"]}==p["generated"],"ten original generated pins differ")
    before={n:dict(r) for n,r in after.items()}
    for n,row in p["author_generated_before"].items():
        if row is None:before.pop(n)
        else:before[n]=dict(row)
    require(len(before)==3279 and sum(r["size"] for r in before.values())==85674995,
      "complete author source denominator differs")
    return raw,before,after

def complete_stage_map(expected):
    return {n:{"mode":r["mode"],"git_blob":r["git_blob"]} for n,r in expected.items()}

def same_raw_git(source,frozen):
    require(art(source/".git/HEAD")==frozen["HEAD"] and art(source/".git/index")==frozen["index"],
      "live frozen HEAD/index changed")

def capture_entry(argv,cwd,env,directory,request,phase,seconds):
    """Observe one entry process and pipes; never impersonate the formal owner.

    The unchanged child launcher/observer owns its actual 120/180+3 gate.
    This transport only waits for its own Popen leader and captures raw pipes.
    It never reports subreaper/ECHILD or a complete descendant inventory.
    """
    require(CAPTURES.get(phase)==seconds,
      "one closed hosted entry capture required")
    started=time.monotonic();deadline=started+seconds
    process=None;out=b"";err=b"";timed_out=False;stdout_eof=False;stderr_eof=False
    exit_before=False;leader_reaped=False;diagnostic=None;cleanup_seconds=0.0
    cleanup_start=None;cleanup_deadline=None
    signals=[]
    def keep(error):
        nonlocal out,err
        if error.output is not None:out=error.output
        if error.stderr is not None:err=error.stderr
    try:
        declared=checked_art(request)
        require(declared.get("schema")=="hepta.audit.unified65-entry-capture-request.v1"
          and declared.get("command")==argv and declared.get("cwd")==str(cwd)
          and declared.get("phase")==phase and declared.get("capture_watchdog_seconds")==seconds
          and declared.get("capture_cleanup_seconds")==3 and declared.get("original_limits")==LIMITS,
          "exact entry capture request differs")
        process=subprocess.Popen(argv,cwd=cwd,env=env,stdin=subprocess.DEVNULL,
          stdout=subprocess.PIPE,stderr=subprocess.PIPE,start_new_session=True)
        try:
            out,err=process.communicate(timeout=max(0.0,deadline-time.monotonic()))
            stdout_eof=True;stderr_eof=True;leader_reaped=process.returncode is not None
            exit_before=time.monotonic()<=deadline
            if not exit_before:timed_out=True
        except subprocess.TimeoutExpired as error:
            timed_out=True;keep(error)
            cleanup_start=time.monotonic();cleanup_deadline=cleanup_start+3
            # Signal only the Popen leader. Descendant cleanup belongs to the
            # unchanged formal owner; killing a launcher is not containment.
            if process.poll() is None:
                process.terminate();signals.append("terminate-own-leader")
            try:
                latest_out,latest_err=process.communicate(
                  timeout=max(0.0,cleanup_deadline-time.monotonic()))
                if latest_out is not None:out=latest_out
                if latest_err is not None:err=latest_err
                stdout_eof=True;stderr_eof=True
            except subprocess.TimeoutExpired as drain:
                keep(drain)
                if process.poll() is None:
                    process.kill();signals.append("kill-own-leader")
                try:
                    process.wait(timeout=max(0.0,cleanup_deadline-time.monotonic()))
                except subprocess.TimeoutExpired:
                    pass
            finally:
                leader_reaped=process.returncode is not None
                cleanup_seconds=time.monotonic()-cleanup_start
    except BaseException as error:
        diagnostic={"type":type(error).__name__,"message":str(error)}
        if process is not None and process.returncode is None:
            if cleanup_deadline is None:
                cleanup_start=time.monotonic();cleanup_deadline=cleanup_start+3
            try:
                process.kill();signals.append("kill-own-leader-after-capture-error")
                try:
                    latest_out,latest_err=process.communicate(
                      timeout=max(0.0,cleanup_deadline-time.monotonic()))
                    if latest_out is not None:out=latest_out
                    if latest_err is not None:err=latest_err
                    stdout_eof=True;stderr_eof=True
                except subprocess.TimeoutExpired as drain:
                    keep(drain)
            except BaseException as cleanup_error:
                diagnostic["cleanup_error"]={"type":type(cleanup_error).__name__,"message":str(cleanup_error)}
            finally:
                leader_reaped=process.returncode is not None
                cleanup_seconds=time.monotonic()-cleanup_start
    finally:
        if process is not None:
            for stream in (process.stdout,process.stderr):
                if stream is not None:stream.close()
    create(directory/"entry.stdout",out);create(directory/"entry.stderr",err)
    elapsed=time.monotonic()-started
    good=(process is not None and process.returncode==0 and not timed_out and exit_before
      and stdout_eof and stderr_eof and leader_reaped and diagnostic is None and elapsed<=seconds)
    return {"schema":"hepta.audit.hosted-entry-capture.v1","phase":phase,
      "status":"ENTRY_CAPTURE_COMPLETED" if good else "ENTRY_CAPTURE_FAILED",
      "request":request,"pid":None if process is None else process.pid,
      "returncode":None if process is None else process.returncode,
      "timed_out":timed_out,"exit_observed_before_capture_deadline":exit_before,
      "capture_watchdog_seconds":seconds,"capture_cleanup_seconds":3,
      "stdout_eof":stdout_eof,"stderr_eof":stderr_eof,"leader_reaped":leader_reaped,
      "stdout":art(directory/"entry.stdout"),"stderr":art(directory/"entry.stderr"),
      "seconds":elapsed,"cleanup_observation_seconds":cleanup_seconds,"signals":signals,
      "exception":diagnostic,"formal_owner_lifecycle_claimed":False,
      "descendant_reap_status":"NOT_OBSERVED_BY_CAPTURE",
      "formal_outcome_inferred_from_capture":False}
