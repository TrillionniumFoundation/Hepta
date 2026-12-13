"""Closed hosted binding helpers. No product module, test or compiler is imported here."""
from __future__ import annotations
import base64,hashlib,json,os,platform,re,shutil,stat,subprocess,sys,time,urllib.request
from pathlib import Path,PurePosixPath

REPOSITORY="TrillionniumFoundation/Hepta"
BRANCH="audit/typed-owned-qualification-a6095"
BASE="bd2e6a9bdb44a1a40f9eecb2eb55f3af7329c3ab"
BASE_TREE="ac7b49753e4df6bd04a03503cbd3432778d7bce0"
META_COMMIT="e06eb5fc631af625e7782fe59770a9bcfafda8f8"
META_TREE="04f00a127ae5f37390a33305db4c06f2efdb35d5"
META_RUN=49046932070
HEAD_TEXT="ref: refs/heads/authoring/typed-scalar-module-integration-a6095-v1\n"
GATES=("typed_source32_workload_v1.py","typed_source32_launcher_v1.py",
 "typed_matching_cold_observer_v1.py","typed_native6_workload_v1.py",
 "typed_native6_launcher_v1.py","typed_native6_child_v1.py")
CONTROLLERS=("github_typed_qualification_context_v1.py","github_typed_qualification_prepare_v1.py",
 "github_typed_qualification_driver_v1.py","github_typed_qualification_collect_v1.py")
ORIGINALS=("controller-api.json","run-api.json","jobs-api.json","candidate-freeze.json",
 "summary.json","launcher-summary.json","owned-result.json","actual-loader-inventory.json",
 "deferred-source-qualification.json","publication-projection.json","full-source-manifest.json")
LIMITS={"source_seconds":120,"cold_seconds":180,"native_seconds":180,
 "native_command_seconds":150,"compiler_seconds":20,"own_ELF_and_u64_child_seconds":2,
 "cleanup_seconds":3,"cold_capture_watchdog_seconds":195}
SOURCE_SPECS=(("tests.test_hia_scalar_modules_native.ScalarModuleSourceTests",6),
 ("tests.test_hia_integrated_workflow.CoreWorkflowContractTests",20),
 ("tests.test_hia_installed_fixture_resources.InstalledFixtureRoleInventoryTests",1),
 ("tests.test_hia_core_module_graph_native.CoreModuleGraphSourceTests",3),
 ("tests.test_hia_elf_linker.ElfLinkerSourceTests",2))
NATIVE_SPEC=("tests.test_hia_scalar_modules_native.ScalarModuleNativeTests",6)
OUT=None
DEADLINE=None
COMMANDS=[]
os.umask(0o077)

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
def plan(controller):
    data,_=regular(controller/"qualification-plan.json",1024*1024);p=json.loads(data)
    require(p["schema"]=="hepta.audit.typed-hosted-qualification-plan.v1"
      and p["enabled"] is True and p["status"]=="FINALIZED_FOR_ONE_HOSTED_CHAIN",
      "qualification plan is disabled/unbound")
    v=p["product"];m=p["original_metadata"];b=m["originals_bundle"]
    require(p["repository"]==REPOSITORY and p["controller_branch"]==BRANCH and p["python_pin"]=="3.14.10"
      and p["limits"]==LIMITS and p["qualification_order"]==["source32","cold","native6"]
      and p["one_fresh_cold_only"] is True and p["qualified_compiler_from_parent_allowed"] is False,
      "reviewed repository/order/limits differ")
    require(hex_value(v["commit"],40) and hex_value(v["tree"],40)
      and v["commit"] not in (BASE,META_COMMIT) and v["tree"]!=BASE_TREE
      and v["parent"]==BASE and v["parent_tree"]==BASE_TREE and v["source_count"]==3237
      and v["closure_files"]==1040 and positive(v["source_bytes"]) and hex_value(v["patch_sha256"],64),
      "actual new product commit/tree/full source is unbound")
    sm=v["source_manifest"]
    require(positive(sm["bytes"]) and hex_value(sm["sha256"],64) and hex_value(sm["git_blob"],40),
      "actual complete product manifest is unbound")
    require(m["controller_commit"]==META_COMMIT and m["controller_tree"]==META_TREE and m["run_id"]==META_RUN
      and positive(m["job_id"]) and positive(m["attempt"]) and m["result"]=="METADATA_ORIGINAL_PASS",
      "original metadata result/job is unbound")
    require(hex_value(b["blob"],40) and positive(b["bytes"]) and b["bytes"]<=4*1024*1024
      and hex_value(b["sha256"],64),"original metadata full bytes are unbound")
    require([(x["selector"],x["count"]) for x in p["selectors"]]==list(SOURCE_SPECS)+[NATIVE_SPEC]
      and all(len(x["test_ids"])==x["count"] and len(set(x["test_ids"]))==x["count"] for x in p["selectors"]),
      "exact32/6 selector declarations differ")
    require(len(p["authored_paths"])==13 and len(p["derived_paths"])==3
      and len(set(p["authored_paths"]+p["derived_paths"]))==16,"exact product delta differs")
    return data,p
def environment():
    require(os.environ.get("GITHUB_ACTIONS")=="true" and os.environ.get("GITHUB_REPOSITORY")==REPOSITORY
      and os.environ.get("GITHUB_EVENT_NAME")=="push"
      and os.environ.get("GITHUB_REF")=="refs/heads/"+BRANCH,"genuine isolated hosted controller push required")
    require(sys.version_info[:3]==(3,14,10) and platform.system()=="Linux"
      and platform.machine()=="x86_64" and sys.byteorder=="little"
      and os.environ.get("RUNNER_OS")=="Linux" and os.environ.get("RUNNER_ARCH")=="X64",
      "actual official Python3.14.10/Linux-x64 runner required")
    require(sys.flags.isolated==1 and sys.dont_write_bytecode,"isolated no-bytecode controller required")
    require(not any(k.startswith("HEPTA_HIA_") and k.endswith("_MANIFEST") for k in os.environ),
      "ambient owner selectors are rejected, not cleared")
    require(not any(k in os.environ for k in ("HEPTA_HIA_SCALAR_MODULES_COLD_REPORT",
      "HEPTA_HIA_SCALAR_MODULES_FIXTURE_EVIDENCE")),"old typed predecessor environment is refused")
    run=os.environ["GITHUB_RUN_ID"];attempt=os.environ["GITHUB_RUN_ATTEMPT"];commit=os.environ["GITHUB_SHA"]
    require(run.isdecimal() and attempt.isdecimal() and hex_value(commit,40),"actual hosted identity required")
    return {"kind":"github-actions-hosted","repository":REPOSITORY,"controller_commit":commit,
      "controller_ref":os.environ["GITHUB_REF"],"run_id":run,"run_attempt":attempt,
      "runner_os":os.environ["RUNNER_OS"],"runner_arch":os.environ["RUNNER_ARCH"],
      "python_version":list(sys.version_info[:3]),"python_argv":sys.executable,"uid":os.geteuid(),
      "platform":platform.platform(),"private_ai395_identity_inherited":False}
def task_path():
    temp=ordinary_dir(Path(os.environ["RUNNER_TEMP"]))
    return temp/("hepta-typed-owned-"+os.environ["GITHUB_RUN_ID"]+"-"+os.environ["GITHUB_RUN_ATTEMPT"])
def methods(controller):
    raw,_=regular(controller/"method-manifest.json",65536);r=json.loads(raw)
    require(r["schema"]=="hepta.audit.typed-hosted-methods.v1"
      and set(r["methods"])==set(GATES+CONTROLLERS),"closed controller method inventory required")
    for name,row in r["methods"].items():
        data,_=regular(controller/name);require(record_bytes(data)==row,"reviewed method differs: "+name)
    return raw,r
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
def git(binary,source,args,index=None,input_bytes=None):
    env=dict(os.environ,GIT_OPTIONAL_LOCKS="0",PYTHONDONTWRITEBYTECODE="1")
    if index is not None:env["GIT_INDEX_FILE"]=str(index)
    return command([binary,"-C",str(source),*args],source,env,input_bytes=input_bytes)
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

def capture_entry(argv,cwd,env,directory,request,phase,seconds):
    """Observe one entry process and pipes; never impersonate the formal owner.

    The unchanged child launcher/observer owns its actual 120/180+3 gate.
    This transport only waits for its own Popen leader and captures raw pipes.
    It never reports subreaper/ECHILD or a complete descendant inventory.
    """
    require({"source32":135,"cold":210,"native6":195}.get(phase)==seconds,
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
        require(declared.get("schema")=="hepta.audit.typed-hosted-entry-capture-request.v1"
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

def same_raw_git(source,frozen):
    require(art(source/".git/HEAD")==frozen["HEAD"] and art(source/".git/index")==frozen["index"],
      "live frozen HEAD/index changed")
def download_originals(pin):
    url="https://api.github.com/repos/"+REPOSITORY+"/git/blobs/"+pin["blob"]
    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self,req,fp,code,msg,headers,newurl):raise ValueError("fixed original input redirect refused")
    req=urllib.request.Request(url,headers={"Accept":"application/vnd.github+json","User-Agent":"Hepta-typed-owned/1"},method="GET")
    opener=urllib.request.build_opener(NoRedirect())
    with opener.open(req,timeout=remaining(10)) as response:
        require(response.status==200 and response.geturl()==url,"original immutable input endpoint differs")
        length=response.headers.get("Content-Length")
        require(length is None or int(length)<=8*1024*1024,"original envelope too large")
        parts=[];size=0
        while True:
            remaining();part=response.read(min(65536,8*1024*1024+1-size))
            if not part:break
            parts.append(part);size+=len(part);require(size<=8*1024*1024,"original envelope exceeded")
    envelope=b"".join(parts);value=json.loads(envelope)
    require(value.get("sha")==pin["blob"] and value.get("size")==pin["bytes"] and value.get("encoding")=="base64",
      "original immutable input envelope identity differs")
    raw=base64.b64decode(b"".join(value["content"].encode("ascii").split()),validate=True)
    require(record_bytes(raw)=={"bytes":pin["bytes"],"sha256":pin["sha256"],"git_blob":pin["blob"]},
      "original immutable bundle bytes differ")
    remaining();return envelope,raw
