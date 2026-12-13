"""Prepare one independent hosted metadata run; no semantic test or producer call."""
from __future__ import annotations
import ast,hashlib,json,os,platform,re,shutil,stat,subprocess,sys,time,traceback
from pathlib import Path,PurePosixPath
BASE="8db8023332d1ad4fc3b1af75aceadcd3afc71905"
TREE="e2a41f39647779a26fe9a32fb14b69111a8c5e43"
PAYLOAD_BLOB="1f2bea7f1d88afa91088ecce0ff49f1e2de88e0b"
PAYLOAD_SHA="c25b43b62d1f67ad400a80da96b01a1a7e6a2107860e1025007b1a5fc05ea20e"
PAYLOAD_SIZE=104820
CONTROLLER_PARENT=BASE
BASE_MAP_SHA="10f998377a315ad74f0ba3fa6f351a48afd1deba31a8a1b58e016a44926adb3a"
BASE_MAP_SIZE=824519
BASE_MAP_BLOB="46b890532a3a547ad5aff178b71d1fc2cf1629f5"
SEALED_INPUTS={
    "authoring":{"path":"audit-controller/sealed-inputs/unified-authoring-input.json",
      "bytes":PAYLOAD_SIZE,"sha256":PAYLOAD_SHA,"git_blob":PAYLOAD_BLOB},
    "base_manifest":{"path":"audit-controller/sealed-inputs/base-source-manifest.json",
      "bytes":BASE_MAP_SIZE,"sha256":BASE_MAP_SHA,"git_blob":BASE_MAP_BLOB}}
INPUT_TRANSPORT="CONTROLLER_CHECKOUT_SEALED_INPUTS_NO_HTTP"
START=time.monotonic()
DEADLINE=START+60.0
OUT=None
COMMANDS=[]
os.umask(0o077)
def require(ok,message):
    if not ok:raise ValueError(message)
def sha(data):return hashlib.sha256(data).hexdigest()
def blob(data):return hashlib.sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest()
def wire(value):return (json.dumps(value,indent=2,sort_keys=True,ensure_ascii=False,allow_nan=False)+"\n").encode()
def remaining(limit=10):
    value=min(limit,DEADLINE-time.monotonic())
    require(value>0,"preparation60-second deadline exhausted")
    return value
def create(path,data):
    path=Path(path);path.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
    with path.open("xb") as stream:stream.write(data)
def regular(path,limit=16*1024*1024):
    path=Path(path);before=path.lstat()
    require(stat.S_ISREG(before.st_mode) and before.st_nlink==1
      and before.st_uid==os.geteuid() and not before.st_mode&0o022
      and before.st_size<=limit,"owned bounded ordinary file required: "+str(path))
    with os.fdopen(os.open(path,os.O_RDONLY|os.O_NOFOLLOW),"rb") as stream:
        opened=os.fstat(stream.fileno());data=stream.read(limit+1);after=os.fstat(stream.fileno())
    final=path.lstat()
    state=lambda s:(s.st_dev,s.st_ino,s.st_size,s.st_mode,s.st_uid,s.st_nlink,s.st_mtime_ns,s.st_ctime_ns)
    require(state(before)==state(opened)==state(after)==state(final) and len(data)<=limit,
      "file custody changed: "+str(path))
    return data,before
def artifact(path):
    data=Path(path).read_bytes()
    return {"path":str(path),"bytes":len(data),"sha256":sha(data)}
def safe(name):
    require(type(name) is str and name and "\0" not in name and "\\" not in name,"invalid source path")
    path=PurePosixPath(name)
    require(not path.is_absolute() and path.as_posix()==name
      and all(p not in ("",".","..",".git") for p in path.parts),"unsafe source path")
    return name
def command(argv,cwd,env):
    limit=remaining(10);number=len(COMMANDS);start=time.monotonic()
    try:
        result=subprocess.run(argv,cwd=cwd,env=env,stdin=subprocess.DEVNULL,
          stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=limit)
    except subprocess.TimeoutExpired as error:
        create(OUT/("command-%02d.stdout.partial"%number),error.output if error.output is not None else b"")
        create(OUT/("command-%02d.stderr.partial"%number),error.stderr if error.stderr is not None else b"")
        COMMANDS.append({"argv":argv,"timeout_seconds":limit,"timed_out":True,
          "stdout_available":error.output is not None,"stderr_available":error.stderr is not None})
        raise
    create(OUT/("command-%02d.stdout"%number),result.stdout)
    create(OUT/("command-%02d.stderr"%number),result.stderr)
    COMMANDS.append({"argv":argv,"timeout_seconds":limit,"seconds":time.monotonic()-start,
      "returncode":result.returncode,"timed_out":False,
      "stdout":artifact(OUT/("command-%02d.stdout"%number)),
      "stderr":artifact(OUT/("command-%02d.stderr"%number))})
    require(result.returncode==0 and not result.stderr,"preparation Git command failed")
    return result.stdout
def main():
    global OUT
    require(os.environ.get("GITHUB_ACTIONS")=="true"
      and os.environ.get("GITHUB_REPOSITORY")=="TrillionniumFoundation/Hepta"
      and os.environ.get("GITHUB_EVENT_NAME")=="push"
      and os.environ.get("GITHUB_REF")=="refs/heads/audit/hia-core-fixture-repair-metadata-a6095",
      "explicit reviewed controller-only branch push required")
    require(sys.version_info[:3]==(3,14,10) and platform.system()=="Linux"
      and platform.machine()=="x86_64" and sys.byteorder=="little"
      and os.environ.get("RUNNER_OS")=="Linux" and os.environ.get("RUNNER_ARCH")=="X64",
      "official3.14.10 Linux x64 hosted runner required")
    require(not any(k.startswith("HEPTA_HIA_") and k.endswith("_MANIFEST") for k in os.environ),
      "ambient native selections are refused, not cleared")
    run_id=os.environ["GITHUB_RUN_ID"];attempt=os.environ["GITHUB_RUN_ATTEMPT"]
    require(run_id.isdecimal() and attempt.isdecimal()
      and re.fullmatch("[0-9a-f]{40}",os.environ["GITHUB_SHA"]),"actual runner identity required")
    runner_temp=Path(os.environ["RUNNER_TEMP"])
    require(runner_temp.is_absolute() and runner_temp.resolve()==runner_temp,"ordinary runner temp required")
    task=runner_temp/("hepta-integrated-source-github-metadata-"+run_id+"-"+attempt)
    require(not task.exists(),"fresh independent hosted task required")
    task.mkdir(mode=0o700)
    OUT=task/"evidence/preparation";OUT.mkdir(mode=0o700,parents=True)
    frozen=task/"frozen-inputs";frozen.mkdir(mode=0o700)
    methods=task/"methods";methods.mkdir(mode=0o700)
    controller=Path(__file__).resolve().parent
    manifest_raw,_=regular(controller/"method-manifest.json",65536)
    manifest=json.loads(manifest_raw)
    require(manifest["schema"]=="hepta.audit.typed-workspace-unified-methods.v1"
      and manifest["enabled"] is True
      and manifest["published_parent"]==BASE and manifest["published_parent_tree"]==TREE
      and manifest["payload"]=={"blob":PAYLOAD_BLOB,"bytes":PAYLOAD_SIZE,"sha256":PAYLOAD_SHA}
      and manifest["sealed_controller_inputs"]==SEALED_INPUTS
      and manifest["input_transport"]==INPUT_TRANSPORT,
      "reviewed controller manifest differs")
    expected_names={"github_unified_prepare_v1.py","github_unified_metadata_workload_v1.py",
      "github_unified_metadata_launcher_v1.py","github_unified_collect_v1.py"}
    require(set(manifest["methods"])==expected_names,"exact four controller methods required")
    for name,row in manifest["methods"].items():
        data,_=regular(controller/name)
        require(len(data)==row["bytes"] and sha(data)==row["sha256"] and blob(data)==row["git_blob"],
          "controller method identity differs: "+name)
        ast.parse(data,filename=name)
        create(methods/name,data)
    publisher=manifest["publisher"]
    publisher_name="github_integrated_publish_blobs_v1.py"
    publisher_raw,_=regular(controller/publisher_name)
    require(publisher["method"]["path"]=="audit-controller/"+publisher_name
      and publisher["method"]["bytes"]==len(publisher_raw)
      and publisher["method"]["sha256"]==sha(publisher_raw)
      and publisher["method"]["git_blob"]==blob(publisher_raw)
      and publisher["allowed_paths"]==manifest["official_generated_paths"]
      and publisher["endpoint"]=="https://api.github.com/repos/TrillionniumFoundation/Hepta/git/blobs"
      and publisher["http_method"]=="POST" and publisher["retries"]==0
      and publisher["deadline_seconds"]==60 and publisher["cleanup_seconds"]==3
      and publisher["maximum_requests"]==31 and publisher["source_blob_requests"]==30
      and publisher["evidence_blob_requests"]==1
      and publisher["evidence_paths"]==["evidence/metadata-attempt01/summary.json"]
      and publisher["summary_excluded_from_product_source"] is True,
      "separate fixed thirty-source-plus-original-summary publisher differs")
    create(frozen/"controller-method-manifest.json",manifest_raw)
    # These are exact immutable bytes already reviewed and stored with this
    # controller checkout. No payload URL, token, alternate host or retry exists.
    sealed_raw={};sealed_observations={}
    sealed_stat=lambda s:[s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,
                          s.st_nlink,s.st_size,s.st_mtime_ns,s.st_ctime_ns]
    for role,row in SEALED_INPUTS.items():
        remaining()
        path=controller.parent/row["path"]
        require(path.resolve(strict=True)==path,"sealed controller input path is not canonical")
        data,info=regular(path,row["bytes"])
        require(len(data)==row["bytes"] and sha(data)==row["sha256"]
          and blob(data)==row["git_blob"],"exact sealed controller input differs: "+role)
        sealed_raw[role]=data
        sealed_observations[role]={"path":str(path),"controller_relative_path":row["path"],
          "bytes":len(data),"sha256":sha(data),"git_blob":blob(data),"stat":sealed_stat(info)}
        remaining()
    create(OUT/"sealed-input-read.json",wire({
      "schema":"hepta.audit.unified-sealed-controller-input-observation.v1",
      "transport":INPUT_TRANSPORT,"http_requests":0,"retries":0,
      "controller_commit":os.environ["GITHUB_SHA"],"source_parent":BASE,
      "files":sealed_observations,"inputs_are_not_generated_outputs":True,
      "qualified":False}))
    payload_raw=sealed_raw["authoring"]
    sealed_map_raw=sealed_raw["base_manifest"]
    create(frozen/"original-metadata-input-template.json",payload_raw)
    original_config=json.loads(payload_raw)
    require(original_config["schema"]=="hepta.audit.typed-workspace-unified.prepare-input.v1"
      and original_config["enabled"] is False
      and original_config["parent_binding_finalized"] is False
      and original_config["parent_source_binding_finalized"] is True
      and original_config["environment_binding_finalized"] is False
      and original_config["base_commit"]==BASE and original_config["base_tree"]==TREE
      and original_config["copy_tree"]==TREE
      and original_config["base_file_count"]==3303 and original_config["base_source_bytes"]==87540591
      and original_config["base_manifest_sha256"]==BASE_MAP_SHA
      and original_config["base_manifest_bytes"]==BASE_MAP_SIZE
      and original_config["base_manifest_git_blob"]==BASE_MAP_BLOB
      and original_config["changes"]==[] and original_config["authoring_paths"]==[]
      and len(original_config["derived_paths"])==30
      and original_config["expected_candidate_file_count"]==3303
      and original_config["expected_source_closure"]==1103
      and original_config["authoring_paths"]==manifest["authored_paths"]
      and original_config["derived_paths"]==manifest["official_generated_paths"],
      "exact published-source/thirty-derived source-bound/unbound-environment template required")
    changes={}
    for row in original_config["changes"]:
        name=safe(row["path"]);data=row["content"].encode("utf-8")
        require(name not in changes and row["mode"] in ("100644","100755")
          and len(data)==row["after"]["bytes"] and sha(data)==row["after"]["sha256"]
          and blob(data)==row["after"]["git_blob"],"exact authored bytes differ")
        changes[name]=row
    require(sorted(changes)==original_config["authoring_paths"],"complete author path set differs")
    create(frozen/"original-private-metadata-input.json",payload_raw)
    donor=Path(os.environ["GITHUB_WORKSPACE"])/"source-integrated"
    require(donor.is_dir() and donor.resolve()==donor and (donor/".git").is_dir()
      and not (donor/".git").is_symlink(),"ordinary independent exact integrated source checkout required")
    head_before,_=regular(donor/".git/HEAD",4096)
    index_before,_=regular(donor/".git/index",2*1024*1024)
    require(head_before==(BASE+"\n").encode(),"actual detached integrated source donor HEAD required")
    create(frozen/"donor-HEAD-before.bin",head_before)
    create(frozen/"donor-index-before.bin",index_before)
    private_index=OUT/"donor-private.index"
    create(private_index,index_before)
    selected_git=shutil.which("git")
    require(selected_git is not None,"normal runner Git required")
    git=str(Path(selected_git).resolve(strict=True))
    env=dict(os.environ,GIT_OPTIONAL_LOCKS="0",GIT_INDEX_FILE=str(private_index),PYTHONDONTWRITEBYTECODE="1")
    controller_root=controller.parent
    controller_commit=command([git,"-C",str(controller_root),"cat-file","commit",
                              os.environ["GITHUB_SHA"]],controller_root,env)
    require(hashlib.sha1(b"commit "+str(len(controller_commit)).encode()+b"\0"+controller_commit).hexdigest()
              ==os.environ["GITHUB_SHA"],"actual controller commit bytes differ")
    header=controller_commit.split(b"\n\n",1)[0].split(b"\n")
    parents=[line[7:].decode("ascii") for line in header if line.startswith(b"parent ")]
    trees=[line[5:].decode("ascii") for line in header if line.startswith(b"tree ")]
    require(parents==[CONTROLLER_PARENT] and manifest["controller_commit_parent"]==CONTROLLER_PARENT
      and len(trees)==1,"controller sole parent must be the actual integrated source commit, making it reachable")
    raw_tree=command([git,"-C",str(controller_root),"ls-tree","-rz",trees[0]],controller_root,env)
    actual_controller={}
    for row in raw_tree.split(b"\0"):
        if not row:continue
        fields,name=row.split(b"\t",1);mode,kind,object_id=fields.decode("ascii").split()
        name=safe(name.decode("utf-8"))
        require(mode=="100644" and kind=="blob" and name not in actual_controller,
          "isolated controller tree must contain ordinary unique files")
        actual_controller[name]={"mode":mode,"git_blob":object_id}
    expected_controller={"audit-controller/"+name:{"mode":"100644","git_blob":row["git_blob"]}
                         for name,row in manifest["methods"].items()}
    expected_controller[publisher["method"]["path"]]={"mode":"100644","git_blob":publisher["method"]["git_blob"]}
    expected_controller["audit-controller/method-manifest.json"]={"mode":"100644","git_blob":blob(manifest_raw)}
    workflow_row=manifest["workflow"]
    workflow_raw,_=regular(controller_root/workflow_row["path"])
    require(len(workflow_raw)==workflow_row["bytes"] and sha(workflow_raw)==workflow_row["sha256"]
      and blob(workflow_raw)==workflow_row["git_blob"],"actual controller workflow bytes differ")
    expected_controller[workflow_row["path"]]={"mode":"100644","git_blob":workflow_row["git_blob"]}
    expected_controller.update({row["path"]:{"mode":"100644","git_blob":row["git_blob"]}
                                for row in SEALED_INPUTS.values()})
    require(actual_controller==expected_controller and len(actual_controller)==9,
      "exact nine-file controller tree required; no inherited workflows")
    create(OUT/"controller-commit-original.bin",controller_commit)
    create(OUT/"controller-source-binding.json",wire({"controller_commit":os.environ["GITHUB_SHA"],
      "controller_tree":trees[0],"controller_parents":parents,"controller_files":actual_controller,
      "product_base":BASE,"product_tree":TREE,"controller_is_not_product_source":True}))
    require(command([git,"-C",str(donor),"rev-parse","HEAD"],donor,env).decode().strip()==BASE,
      "actual donor commit differs")
    require(command([git,"-C",str(donor),"rev-parse","HEAD^{tree}"],donor,env).decode().strip()==TREE,
      "actual complete donor tree differs")
    stages=command([git,"-C",str(donor),"ls-files","--stage","-z"],donor,env)
    declared={}
    for row in stages.split(b"\0"):
        if not row:continue
        fields,name=row.split(b"\t",1);mode,object_id,stage=fields.decode("ascii").split()
        path=safe(name.decode("utf-8"))
        require(mode in ("100644","100755") and stage=="0" and path not in declared
          and re.fullmatch("[0-9a-f]{40}",object_id),"original source index shape differs")
        declared[path]={"mode":mode,"git_blob":object_id}
    require(len(declared)==3303,"complete3303-file donor required")
    observed_index_tree=command([git,"-C",str(donor),"write-tree"],donor,env).decode().strip()
    require(observed_index_tree==TREE,"observed private donor index tree differs")
    actual={}
    for name,row in sorted(declared.items()):
        remaining()
        data,info=regular(donor/name)
        require(blob(data)==row["git_blob"] and bool(info.st_mode&0o111)==(row["mode"]=="100755"),
          "source bytes/mode differ from exact integrated index")
        actual[name]={"mode":row["mode"],"size":len(data),"sha256":sha(data),"git_blob":blob(data)}
    seen=set()
    for directory,dirs,files in os.walk(donor):
        dirs[:]=[name for name in dirs if name!=".git"]
        for name in dirs:
            require(not (Path(directory)/name).is_symlink(),"source directory symlink")
        seen.update((Path(directory)/name).relative_to(donor).as_posix() for name in files)
    require(seen==set(actual) and sum(r["size"] for r in actual.values())==87540591,
      "complete source path/byte denominator differs")
    map_raw=wire(actual)
    require(len(map_raw)==BASE_MAP_SIZE and sha(map_raw)==BASE_MAP_SHA
      and blob(map_raw)==BASE_MAP_BLOB and map_raw==sealed_map_raw,
      "actual checkout does not reproduce the exact sealed integrated source-map bytes")
    base_map=frozen/"base-source-manifest.json"
    create(base_map,map_raw)
    require(regular(donor/".git/HEAD")[0]==head_before
      and regular(donor/".git/index")[0]==index_before,"preparation modified live donor Git metadata")
    owner=donor/"tools/hia_selfhost_process_owner.py"
    require(sha(regular(owner)[0])==original_config["owner_sha256"],"original process owner differs")
    executable=Path(sys.executable).resolve(strict=True)
    tool_identities={git:artifact(git),str(executable):artifact(executable)}
    git_version=command([git,"--version"],donor,env).decode().strip()
    execution_environment={
      "kind":"github-actions-hosted","repository":os.environ["GITHUB_REPOSITORY"],
      "python_pin":"3.14.10","python_actual":sys.version,"python_executable":str(executable),
      "git_version":git_version,"system":platform.system(),"machine":platform.machine(),
      "kernel_release":platform.release(),"controller_commit":os.environ["GITHUB_SHA"],
      "controller_tree":trees[0],"controller_parent":CONTROLLER_PARENT,
      "controller_ref":os.environ["GITHUB_REF"],"workflow_ref":os.environ.get("GITHUB_WORKFLOW_REF"),
      "run_id":run_id,"run_attempt":attempt,"runner_name":os.environ.get("RUNNER_NAME"),
      "runner_os":os.environ["RUNNER_OS"],"runner_arch":os.environ["RUNNER_ARCH"],
      "runner_environment":os.environ.get("RUNNER_ENVIRONMENT"),
      "image_os":os.environ.get("ImageOS"),"image_version":os.environ.get("ImageVersion"),
      "private_python3_14_4_results_inherited":False,
      "metadata_is_not_source_VM_native_cold_or_solver_qualification":True}
    config=json.loads(json.dumps(original_config))
    config.update(status="OBSERVED_SOURCE_AND_ENVIRONMENT_BOUND_PREEXECUTION",
      enabled=True,parent_binding_finalized=True,environment_binding_finalized=True,
      unresolved_environment_fields=[],
      path_status="Actual hosted donor/method/map paths and source/tool identities observed by this original preparation.",
      donor_index_tree=observed_index_tree,
      environment_constraints={**original_config["environment_constraints"],
        "runtime_kind":"github-actions-hosted",
        "expected_python":[3,14,10],"expected_git":git,
        "donor_published_commit_materialized":True},
      donor=str(donor),base_manifest_path=str(base_map),
      donor_head_sha256=sha(head_before),donor_index_sha256=sha(index_before),
      tool_identities=tool_identities,candidate=str(task/"Hepta-metadata-attempt01"),
      output=str(task/"evidence/metadata-attempt01"),
      method_sha256=manifest["methods"]["github_unified_metadata_workload_v1.py"]["sha256"],
      launcher_sha256=manifest["methods"]["github_unified_metadata_launcher_v1.py"]["sha256"],
      workload_path=str(methods/"github_unified_metadata_workload_v1.py"),
      owner_path=str(owner),task_parent=str(runner_temp),execution_environment=execution_environment)
    allowed={"status","enabled","parent_binding_finalized","environment_binding_finalized",
      "unresolved_environment_fields","path_status","donor_index_tree","environment_constraints",
      "donor","base_manifest_path","donor_head_sha256","donor_index_sha256","tool_identities",
      "candidate","output","method_sha256","launcher_sha256","workload_path","owner_path",
      "task_parent","execution_environment"}
    changed={key for key in set(config)|set(original_config) if config.get(key)!=original_config.get(key)}
    require(changed<=allowed and config["changes"]==original_config["changes"]
      and config["qualification_seconds"]==180 and config["cleanup_seconds"]==3,
      "independent environment adaptation changed source, generation or original bounds")
    raw=wire(config);input_path=frozen/"metadata-input.json"
    create(input_path,raw)
    create(OUT/"input-adaptation.json",wire({"changed_runtime_fields":sorted(changed),
      "original_private_input":artifact(frozen/"original-private-metadata-input.json"),
      "new_input":artifact(input_path),"authored_source_unchanged":True,
      "original_helper_controller_preserved":"5714195b02ac093c3225a81a31b6a6d63925b2db",
      "new_metadata_method_declared":True,"all_prior_results_not_inherited":True}))
    create(OUT/"runner-provenance.json",wire(execution_environment))
    command_to_run=[sys.executable,"-I","-B",str(methods/"github_unified_metadata_launcher_v1.py"),
      str(input_path),sha(raw)]
    create(OUT/"next-command.json",wire({"scope":"METADATA_ONLY_NOT_QUALIFICATION",
      "command":command_to_run,"qualification_seconds":180,"cleanup_seconds":3,
      "not_yet_executed":True,"candidate":config["candidate"],
      "independent_from_unknown_private_download":True}))
    require(regular(donor/".git/HEAD")[0]==head_before
      and regular(donor/".git/index")[0]==index_before,"donor raw Git metadata changed")
    for name,row in manifest["methods"].items():
        require(sha(regular(controller/name)[0])==row["sha256"]
          and sha(regular(methods/name)[0])==row["sha256"],"controller method changed")
    require(regular(controller/publisher_name)[0]==publisher_raw,
      "fixed separate publisher changed during preparation")
    for role,row in SEALED_INPUTS.items():
        remaining()
        path=controller.parent/row["path"]
        require(path.resolve(strict=True)==path,"sealed input path changed before final binding")
        data,info=regular(path,row["bytes"])
        require(data==sealed_raw[role] and sealed_stat(info)==sealed_observations[role]["stat"],
          "sealed input bytes or custody changed before final binding")
    create(OUT/"sealed-input-final.json",wire({
      "schema":"hepta.audit.unified-sealed-controller-input-final.v1",
      "transport":INPUT_TRANSPORT,"files":sealed_observations,
      "actual_donor_map_byte_equal":True,"http_requests":0,"retries":0,
      "qualified":False}))
    remaining()
    output_path=Path(os.environ["GITHUB_OUTPUT"])
    with output_path.open("a") as output:output.write("input_sha256="+sha(raw)+"\n")
    return {"status":"PASS","scope":"PREPARATION_ONLY_NOT_METADATA_OR_QUALIFICATION",
      "task":str(task),"base_commit":BASE,"base_tree":TREE,"source_files":3303,
      "source_bytes":87540591,"full_base_manifest":artifact(base_map),"input":artifact(input_path),
      "payload":artifact(frozen/"original-metadata-input-template.json"),
      "controller_methods":manifest["methods"],"execution_environment":execution_environment,
      "tests_executed":0,"native_executed":0,"cold_executed":0,"solver_executed":0,
      "metadata_started":False,"http_requests":0,"retries":0,
      "input_transport":INPUT_TRANSPORT,
      "sealed_input_observation":artifact(OUT/"sealed-input-read.json"),
      "sealed_input_final":artifact(OUT/"sealed-input-final.json")}
if __name__=="__main__":
    summary={"status":"FAIL","scope":"PREPARATION_ONLY_NOT_METADATA_OR_QUALIFICATION"}
    code=1
    try:
        summary=main()
        remaining()
        code=0
    except BaseException as error:
        summary.update(status="FAIL",error_type=type(error).__name__,error=str(error),
                       traceback=traceback.format_exc())
    finally:
        summary.update(seconds=time.monotonic()-START,cooperative_deadline_seconds=60,commands=COMMANDS)
        if OUT is not None:create(OUT/"preparation-summary.json",wire(summary))
        marker={"schema":"hepta.audit.typed-workspace-unified.preparation-terminal.v1",
          "status":summary["status"],"scope":summary["scope"],"exit_code":code,
          "summary":artifact(OUT/"preparation-summary.json") if OUT is not None else None,
          "error_type":summary.get("error_type"),"qualification_executed":False}
        encoded=json.dumps(marker,sort_keys=True,separators=(",",":"))
        require(len(encoded.encode("utf-8"))+1<=8192,"bounded preparation log marker exceeded")
        print(encoded,flush=True)
        remaining()
    raise SystemExit(code)
