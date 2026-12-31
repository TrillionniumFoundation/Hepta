from __future__ import annotations
import ast, base64, copy, hashlib, importlib.metadata, importlib.util, json, os
from pathlib import Path
import shutil, stat, subprocess, sys, time, traceback, zipfile

START=time.monotonic_ns()
OLD_UMASK=os.umask(0o022)
CHECKOUT=Path(sys.argv[1]).resolve(strict=True)
OUT=Path(sys.argv[2]).resolve()
OUT.mkdir(mode=0o700,parents=False,exist_ok=False)
ROOT=OUT/"source"
E=OUT/"evidence"
E.mkdir(mode=0o700)
TEMP=OUT/"tmp"
TEMP.mkdir(mode=0o700)

def require(value, message):
    if not value:
        raise ValueError(message)

def wire(value):
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()

def create(path, data):
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, "wb") as stream:
        require(stream.write(data) == len(data), "incomplete evidence write")
        stream.flush(); os.fsync(stream.fileno())

def digest(data):
    return hashlib.sha256(data).hexdigest()

def pin(path, raw=None):
    raw = path.read_bytes() if raw is None else raw
    return {"path": str(path), "bytes": len(raw), "sha256": digest(raw)}

def budget():
    remaining = 570 - (time.monotonic_ns() - START) / 1e9
    require(remaining > 0, "fixed whole570 elapsed")
    return remaining

def git(root, *arguments, seconds=30, environment=None, data=None):
    result = subprocess.run(["git", *arguments], cwd=root, input=data,
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=min(seconds, budget()),
        env=environment, check=False)
    require(result.returncode == 0, "Git command failed: " + repr(arguments) + " " + result.stderr.decode(errors="replace"))
    return result.stdout

def snapshot(label):
    tree = git(ROOT, "ls-tree", "-r", "-z", "HEAD")
    rows = []
    for entry in tree.split(b"\0"):
        if not entry:
            continue
        budget()
        meta, path_raw = entry.split(b"\t", 1)
        mode, kind, oid = meta.decode().split()
        name = path_raw.decode("utf-8")
        require(kind == "blob" and not Path(name).is_absolute() and ".." not in Path(name).parts,
                "unexpected tracked source domain")
        path = ROOT / name
        a = path.lstat()
        if mode == "120000":
            require(stat.S_ISLNK(a.st_mode), "tracked symlink kind differs")
            raw = os.fsencode(os.readlink(path))
        else:
            require(mode in ("100644", "100755") and stat.S_ISREG(a.st_mode), "tracked regular file kind differs")
            require(bool(a.st_mode & 0o111) == (mode == "100755"), "tracked source mode differs")
            raw = path.read_bytes()
        b = path.lstat()
        require((a.st_dev,a.st_ino,a.st_mode,a.st_uid,a.st_gid,a.st_nlink,a.st_size,a.st_mtime_ns,a.st_ctime_ns) ==
                (b.st_dev,b.st_ino,b.st_mode,b.st_uid,b.st_gid,b.st_nlink,b.st_size,b.st_mtime_ns,b.st_ctime_ns),
                "source changed during complete read")
        blob = hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
        rows.append({"path":name,"mode":mode,"bytes":len(raw),"sha256":digest(raw),"git_blob":blob,"head_git_blob":oid})
    create(E / (label+".json"), wire(rows))
    create(E / (label+".tree.z"), tree)
    return rows

def semantic_rows(rows):
    return [{key:value for key,value in row.items() if key != "head_git_blob"} for row in rows]

def tool_snapshot():
    tools = {}
    for name in ("git","as","ld","readelf","nm","objcopy","gcc"):
        selected = shutil.which(name)
        require(selected is not None, "hosted prerequisite absent: "+name)
        tools[name] = pin(Path(selected).resolve(strict=True))
    tools["python"] = pin(Path(sys.executable).resolve(strict=True))
    return {"executables":tools,"python_version":sys.version,
            "packages":{name:importlib.metadata.version(name) for name in ("jsonschema","z3-solver","setuptools","wheel")},
            "private_H_tool_fence_claimed":False}

def admit_owner(folder, returned, command=None, environment=None, qualification=None, parent=None, receipt_name="owner.json", *, implementation=None, owner_schema="hepta.hia.selfhost-process-owner.v1"):
    receipt_path = folder / receipt_name
    request_path = folder / (receipt_name + ".request.json")
    receipt_raw = receipt_path.read_bytes()
    request_raw = request_path.read_bytes()
    receipt = json.loads(receipt_raw)
    request = json.loads(request_raw)
    require(set(returned) == set(receipt) | {"supervisor_returncode","receipt_sha256"}
            and all(returned[key] == value for key,value in receipt.items()),
            "full owner receipt and exact two returned fields required")
    require(returned["receipt_sha256"] == digest(receipt_raw)
            and receipt["request_sha256"] == digest(request_raw), "owner complete byte pins differ")
    if command is not None:
        require(request["command"] == command and request["cwd"] == str(ROOT)
                and request["env"] == environment and request["parent_pid"] == parent,
                "actual owner command, HOME, cwd or parent differs")
    if qualification is not None:
        require(request["qualification_seconds"] == qualification and request["cleanup_seconds"] == 3
                and request["deadline_ns"]-request["started_ns"] == qualification*1_000_000_000,
                "original owner deadline or cleanup budget differs")
    implementation = ROOT/"tools/hia_selfhost_process_owner.py" if implementation is None else implementation
    require(request["schema"] == receipt["schema"] == owner_schema
            and request["implementation_sha256"] == receipt["implementation_sha256"]
            == digest(exact_read(implementation)),
            "complete selected owner schema or implementation differs")
    require(receipt["status"] == "OWNED_PROCESS_COMPLETED"
            and type(receipt["returncode"]) is int and receipt["returncode"] == 0
            and type(returned["supervisor_returncode"]) is int and returned["supervisor_returncode"] == 0
            and receipt["timed_out"] is False and receipt["exit_observed_before_deadline"] is True
            and receipt["interrupted_signals"] == [] and receipt["event_overflow"] is False,
            "original owner did not complete inside its fixed deadline")
    cleanup = receipt["cleanup"]
    require(cleanup["complete"] is True and cleanup["observed_echild"] is True
            and cleanup["leader_reaped"] is True and cleanup["deadline_exceeded"] is False
            and cleanup["errors"] == [] and cleanup["remaining_direct_children"] == []
            and cleanup["elapsed_ns"] <= 3_000_000_000, "original cleanup/ECHILD incomplete")
    return {"receipt":pin(receipt_path),"request":pin(request_path),
            "qualification_seconds":request["qualification_seconds"],
            "cleanup_seconds":request["cleanup_seconds"],"status":receipt["status"],
            "returncode":receipt["returncode"],"timed_out":receipt["timed_out"],
            "cleanup":cleanup}

def relative_name(value):
    require(type(value) is str and value and "\\" not in value
            and not Path(value).is_absolute() and Path(value).as_posix()==value
            and all(part not in ("",".","..") for part in Path(value).parts),
            "canonical relative source path required")
    return value

def exact_read(path):
    before=path.lstat()
    require(stat.S_ISREG(before.st_mode) and before.st_nlink==1,
            "ordinary single-link input required: "+str(path))
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC)
    def native(st):
        return (st.st_dev,st.st_ino,st.st_mode,st.st_uid,st.st_gid,
                st.st_nlink,st.st_size,st.st_mtime_ns,st.st_ctime_ns)
    try:
        require(native(os.fstat(fd))==native(before),"opened input identity differs")
        with os.fdopen(fd,"rb",closefd=False) as stream: raw=stream.read()
        require(native(os.fstat(fd))==native(before)
                and native(path.lstat())==native(before),"complete input changed")
    finally:
        os.close(fd)
    return raw

def blob(raw):
    return hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()

def source_row(raw,mode):
    require(mode in ("100644","100755"),"ordinary source Git mode required")
    return {"mode":mode,"bytes":len(raw),"sha256":digest(raw),"git_blob":blob(raw)}

def canonical_rows(rows):
    return {r["path"]:{k:r[k] for k in ("mode","bytes","sha256","git_blob")} for r in rows}

def source_physical(folder, rows):
    observed={}
    for row in rows:
        path=folder/row["path"];raw=exact_read(path);st=path.lstat()
        require(len(raw)==row["bytes"] and digest(raw)==row["sha256"],
                "source physical pin differs: "+row["path"])
        observed[row["path"]]=(st.st_dev,st.st_ino,st.st_mode,st.st_uid,st.st_gid,
            st.st_nlink,st.st_size,st.st_mtime_ns,st.st_ctime_ns)
    return observed

def commit_current_tree(message):
    git(ROOT,"add","--all")
    tree=git(ROOT,"write-tree").decode().strip()
    env=dict(os.environ)
    env.update(GIT_AUTHOR_NAME="Hepta source observation",GIT_AUTHOR_EMAIL="components@hepta.invalid",
        GIT_COMMITTER_NAME="Hepta source observation",GIT_COMMITTER_EMAIL="components@hepta.invalid")
    commit=git(ROOT,"commit-tree",tree,"-p",INPUT["base_commit"],
        environment=env,data=(message+"\n").encode()).decode().strip()
    git(ROOT,"checkout","--detach",commit)
    require(git(ROOT,"rev-list","--parents","-n","1","HEAD").decode().split()==[commit,INPUT["base_commit"]],
            "unpublished candidate must have the real published base as sole parent")
    return commit,tree


def native(st):
    return (st.st_dev,st.st_ino,st.st_mode,st.st_uid,st.st_gid,
            st.st_nlink,st.st_size,st.st_mtime_ns,st.st_ctime_ns)
def exact_source_domain(expected):
    actual=[]
    for directory,dirs,files in os.walk(ROOT,followlinks=False):
        parent=Path(directory)
        if parent==ROOT:
            dirs[:]=[name for name in dirs if name!=".git"]
        for name in dirs:
            require(stat.S_ISDIR((parent/name).lstat().st_mode),"unexpected source directory kind")
        for name in files:
            path=parent/name
            require(stat.S_ISREG(path.lstat().st_mode),"unexpected source member kind")
            actual.append(path.relative_to(ROOT).as_posix())
    require(sorted(actual)==sorted(expected),"complete ordinary source membership differs")
def git_storage(label):
    directory=ROOT/".git"
    require(directory.is_dir() and not directory.is_symlink(),"ordinary private Git directory required")
    rows={}
    for path in sorted(directory.rglob("*")):
        st=path.lstat()
        require(not stat.S_ISLNK(st.st_mode),"Git symlink forbidden")
        if stat.S_ISDIR(st.st_mode):
            continue
        raw=exact_read(path)
        rows[path.relative_to(directory).as_posix()]={"bytes":len(raw),"sha256":digest(raw),
                                                    "native":native(path.lstat())}
    create(E/(label+".json"),wire(rows))
    return rows
def admit_pin(path,spec):
    raw=exact_read(path)
    require(set(spec)>={"bytes","sha256","git_blob"}
            and len(raw)==spec["bytes"] and digest(raw)==spec["sha256"]
            and blob(raw)==spec["git_blob"],"complete selected input differs: "+str(path))
    return raw

require(len(sys.argv)==5,"usage: RUN CHECKOUT CREATE_ONLY_OUTPUT INPUT_JSON INPUT_SHA256")
input_path=Path(sys.argv[3]).resolve(strict=True)
input_raw=exact_read(input_path)
require(digest(input_raw)==sys.argv[4],"complete frozen input SHA differs")
INPUT=json.loads(input_raw)
report={"schema":"hepta.audit.current-main-ci17-official-support-observation.v1",
        "status":"FAIL","closure_errors":[],"phases":{},
        "scope":"one CI registration line and actual official support writer/check",
        "budgets":{"qualification_seconds":180,"cleanup_seconds":3,"whole_seconds":570},
        "previous_source_author_qualification_inherited":False,
        "cold_or_native_tests_executed":False}
inputs={}
base_rows=None;final_rows=None;final_physical=None;final_git=None;tools_before=None
try:
    require(INPUT["schema"]=="hepta.audit.current-main-ci17-official-support-input.v1"
            and INPUT["ready"] is True,"ready exact support input required")
    require(INPUT["budgets"]==report["budgets"],"original support observation budgets differ")
    require(INPUT["base_commit"]=="ba7f0c44c685afed039ca370c7856aca6488d554"
            and INPUT["base_tree"]=="fe0eaceb618d9c1946dd8c6fb07d40c6cc70e940"
            and INPUT["base_parents"]==["67bd311e8a30f0a5979d03a438b740931a8f4c10",
                                        "7f1074ed48cc3b7b574b9eddf1eb2d3daa2c53ee"],
            "actual reviewed current-main merge required")
    require(sys.version_info[:3]==(3,14,10),"selected hosted Python 3.14.10 required")
    for name,version in INPUT["required_versions"].items():
        require(importlib.metadata.version(name)==version,"selected hosted dependency differs")
    os.environ["GIT_OPTIONAL_LOCKS"]="0"
    tools_before=tool_snapshot()
    create(E/"TOOLS_BEFORE.json",wire(tools_before))
    create(E/"INPUT.json",input_raw)
    create(E/"RUN.py",exact_read(Path(__file__).resolve(strict=True)))
    inputs[str(input_path)]=pin(input_path,input_raw)
    runner_path=Path(__file__).resolve(strict=True)
    runner_raw=admit_pin(runner_path,INPUT["runner"])
    inputs[str(runner_path)]=pin(runner_path,runner_raw)
    for key in ("source_rows","workflow","child"):
        spec=INPUT[key];path=CHECKOUT/relative_name(spec["path"])
        raw=admit_pin(path,spec);inputs[str(path)]=pin(path,raw)
        if key=="source_rows": expected=json.loads(raw)
        elif key=="workflow": workflow_raw=raw
        else:
            child_raw=raw;ast.parse(raw,filename="CHILD.py")
            create(E/"CHILD.py",raw);child_path=E/"CHILD.py"
            inputs[str(child_path)]=pin(child_path,raw)
    require(len(expected)==7224 and sum(row["bytes"] for row in expected.values())==294026316,
            "complete observed base source rows required")
    git(CHECKOUT,"clone","--quiet","--no-local","--no-hardlinks",str(CHECKOUT),str(ROOT),seconds=120)
    git(ROOT,"checkout","--detach",INPUT["base_commit"],seconds=30)
    require(not (ROOT/".git/objects/info/alternates").exists(),"Git alternates forbidden")
    require(git(ROOT,"rev-parse","HEAD").decode().strip()==INPUT["base_commit"]
            and git(ROOT,"rev-parse","HEAD^{tree}").decode().strip()==INPUT["base_tree"]
            and git(ROOT,"rev-list","--parents","-n","1","HEAD").decode().split()
                ==[INPUT["base_commit"],*INPUT["base_parents"]],"actual merge object identity differs")
    create(E/"BASE_COMMIT.raw",git(ROOT,"cat-file","commit",INPUT["base_commit"]))
    base_rows=snapshot("SOURCE_BEFORE")
    require(canonical_rows(base_rows)==expected and all(row["git_blob"]==row["head_git_blob"] for row in base_rows),
            "complete actual merge source differs")
    exact_source_domain(expected)
    for row in base_rows:
        st=(ROOT/row["path"]).lstat()
        require(st.st_nlink==1 and stat.S_IMODE(st.st_mode)==(0o755 if row["mode"]=="100755" else 0o644),
                "ordinary source mode/link count differs")
    require(source_row(exact_read(ROOT/"tools/hia_selfhost_process_owner.py"),"100644")==INPUT["owner"],
            "original Core owner complete bytes differ")
    workflow_name=".github/workflows/hia-core.yml"
    support_name="docs/HIA_SELFHOST_CORE_SUPPORT.json"
    before_workflow=exact_read(ROOT/workflow_name)
    before_support=exact_read(ROOT/support_name)
    create(E/"WORKFLOW_BEFORE.yml",before_workflow)
    create(E/"SUPPORT_BEFORE.json",before_support)
    edits=INPUT["workflow_exact_edits"]
    require(len(edits)==1,"only the one reviewed CI registration span is permitted")
    projected=before_workflow.decode("utf-8")
    for edit in edits:
        require(projected.count(edit["before"])==1,"unique CI before span required")
        projected=projected.replace(edit["before"],edit["after"])
    require(projected.encode()==workflow_raw,"complete reviewed CI after bytes differ")
    target=ROOT/workflow_name
    with target.open("wb") as stream:
        require(stream.write(workflow_raw)==len(workflow_raw),"short CI write")
        stream.flush();os.fsync(stream.fileno())
    require(exact_read(target)==workflow_raw,"CI readback differs")
    pre_rows=snapshot("SOURCE_PRE_AUTHOR")
    wanted=copy.deepcopy(expected);wanted[workflow_name]=source_row(workflow_raw,"100644")
    require(canonical_rows(pre_rows)==wanted,"only the one CI source input may change")
    pre_physical=source_physical(ROOT,pre_rows)
    git_before=git_storage("GIT_BEFORE_OWNER")
    sys.path.insert(0,str(ROOT))
    from tools.hia_selfhost_process_owner import run_owned
    owner_folder=E/"support-owner";owner_folder.mkdir(mode=0o700)
    child_folder=E/"commands";child_folder.mkdir(mode=0o700)
    command=[sys.executable,"-I","-B",str(child_path),str(ROOT),str(child_folder)]
    environment={"HOME":os.environ["HOME"],"PATH":os.environ["PATH"],"LANG":"C.UTF-8",
        "LC_ALL":"C.UTF-8","TZ":"UTC","PYTHONDONTWRITEBYTECODE":"1","PYTHONHASHSEED":"0",
        "TMPDIR":str(TEMP),"GIT_OPTIONAL_LOCKS":"0"}
    require(budget()>183,"whole570 cannot contain the original180/+3 phase")
    returned=run_owned(command,cwd=ROOT,env=environment,stdout_path=owner_folder/"stdout.bin",
        stderr_path=owner_folder/"stderr.bin",receipt_path=owner_folder/"owner.json",
        qualification_seconds=180,cleanup_seconds=3)
    create(owner_folder/"RETURNED.json",wire(returned))
    report["phases"]["support-owner"]={"returned":returned,"command":command,
        "admission":admit_owner(owner_folder,returned,command,environment,180,os.getpid())}
    commands=json.loads(exact_read(child_folder/"REPORT.json"))
    require(commands["status"]=="PASS_OFFICIAL_SUPPORT_WRITE_AND_CHECK"
            and [row["arguments"] for row in commands["commands"]]==[
                ["tools/generate_hia_selfhost_contract.py"],
                ["tools/generate_hia_selfhost_contract.py","--check"]]
            and all(type(row["returncode"])is int and row["returncode"]==0 for row in commands["commands"]),
            "both complete official support command results required")
    for ordinal,row in enumerate(commands["commands"]):
        require(row["ordinal"]==ordinal and row["command"]==[sys.executable,"-B",*row["arguments"]]
                and row["cwd"]==str(ROOT),"official command invocation differs")
        for stream in ("stdout","stderr"):
            selected=child_folder/(str(ordinal)+"."+stream+".bin")
            require(pin(selected,exact_read(selected))==row[stream],"complete official command stream differs")
    report["commands_report"]=pin(child_folder/"REPORT.json")
    require(git_storage("GIT_AFTER_OWNER")==git_before,"author changed private Git storage")
    actual_support=exact_read(ROOT/support_name)
    original_support=json.loads(before_support);new_support=json.loads(actual_support)
    require(original_support["source_identity"]["files"][workflow_name]==expected[workflow_name]["sha256"],
            "original support does not bind the actual workflow")
    expected_support=copy.deepcopy(original_support)
    expected_support["source_identity"]["files"][workflow_name]=digest(workflow_raw)
    require(new_support==expected_support,"official support changed beyond the reviewed workflow digest")
    authored=snapshot("SOURCE_AFTER_AUTHOR")
    after_map=canonical_rows(authored)
    wanted[support_name]=source_row(actual_support,"100644")
    require(after_map==wanted,"official author changed an undeclared source member")
    exact_source_domain(wanted)
    now_physical=source_physical(ROOT,authored)
    require(all(now_physical[name]==value for name,value in pre_physical.items() if name!=support_name),
            "an unchanged source physical object moved during official generation")
    create(E/"WORKFLOW_AFTER.yml",workflow_raw)
    create(E/"SUPPORT_AFTER.json",actual_support)
    publication={name:{"before":expected[name],"after":after_map[name]}
                 for name in (workflow_name,support_name)}
    create(E/"PUBLICATION_FILES.json",wire(publication))
    create(E/"FINAL_SOURCE_ROWS.json",wire(after_map))
    commit,tree=commit_current_tree("Unpublished CI17 registration and official support generation observation")
    final_rows=snapshot("SOURCE_FROZEN")
    require(canonical_rows(final_rows)==after_map
            and all(row["git_blob"]==row["head_git_blob"] for row in final_rows)
            and git(ROOT,"status","--porcelain=v1","--untracked-files=all")==b"",
            "actual final ordinary source commit differs")
    final_physical=source_physical(ROOT,final_rows)
    final_git=git_storage("GIT_FROZEN")
    create(E/"FINAL_COMMIT.raw",git(ROOT,"cat-file","commit",commit))
    report.update(status="PASS_OFFICIAL_CI17_SUPPORT_WRITE_CHECK",
        source={"commit":commit,"tree":tree,"parents":[INPUT["base_commit"]],"files":len(final_rows),
                "bytes":sum(row["bytes"] for row in final_rows),"root":str(ROOT)},
        publication=pin(E/"PUBLICATION_FILES.json"),rows=pin(E/"FINAL_SOURCE_ROWS.json"),
        workflow=pin(E/"WORKFLOW_AFTER.yml"),support=pin(E/"SUPPORT_AFTER.json"),
        complete_expected_json_relation=True,ordinary_ci_executed=False)
except BaseException as error:
    report.update(status="FAIL",error=repr(error),traceback=traceback.format_exc())
    traceback.print_exc()

finally:
    if final_rows is not None:
        try:
            require(snapshot("SOURCE_AFTER")==final_rows
                    and source_physical(ROOT,final_rows)==final_physical
                    and git_storage("GIT_AFTER")==final_git
                    and git(ROOT,"status","--porcelain=v1","--untracked-files=all")==b"",
                    "complete final source/Git changed")
            exact_source_domain(canonical_rows(final_rows))
        except BaseException as error:
            report["closure_errors"].append("final source/Git: "+repr(error))
    elif base_rows is not None:
        try:
            snapshot("SOURCE_FAILED_AFTER")
        except BaseException as error:
            report["closure_errors"].append("failed source readback: "+repr(error))
    try:
        require(exact_read(input_path)==input_raw,"complete frozen input changed")
        for name,spec in inputs.items():
            require(pin(Path(name),exact_read(Path(name)))==spec,"complete selected input changed")
    except BaseException as error:
        report["closure_errors"].append("inputs: "+repr(error))
    if tools_before is not None:
        try:
            tools_after=tool_snapshot()
            create(E/"TOOLS_AFTER.json",wire(tools_after))
            require(tools_after==tools_before,"hosted tool content or package identity changed")
        except BaseException as error:
            report["closure_errors"].append("tools: "+repr(error))
    os.umask(OLD_UMASK)
    report["whole_elapsed_ns"]=time.monotonic_ns()-START
    if report["whole_elapsed_ns"]>570_000_000_000:
        report["closure_errors"].append("whole570 elapsed")
    if report["closure_errors"]:
        report["status"]="FAIL"
    create(E/"REPORT.json",wire(report))

files=sorted(path for path in E.rglob("*") if path.is_file() and not path.is_symlink())
members=[{**pin(path),"relative_path":path.relative_to(E).as_posix()} for path in files]
create(E/"FULL_MEMBERS.json",wire(members))
archive=E/"CI17_SUPPORT_READBACK.zip"
with zipfile.ZipFile(archive,"x",compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
    for path in files+[E/"FULL_MEMBERS.json"]:
        z.writestr(path.relative_to(E).as_posix(),exact_read(path))
print("HIA_UNIFIED_SOURCE_REPORT "+json.dumps(report,sort_keys=True),flush=True)
selected=["REPORT.json","INPUT.json","RUN.py","CHILD.py","BASE_COMMIT.raw","FINAL_COMMIT.raw",
          "WORKFLOW_BEFORE.yml","WORKFLOW_AFTER.yml","SUPPORT_BEFORE.json","SUPPORT_AFTER.json",
          "PUBLICATION_FILES.json","FINAL_SOURCE_ROWS.json","FULL_MEMBERS.json",
          "TOOLS_BEFORE.json","TOOLS_AFTER.json","commands/REPORT.json"]
selected.extend("commands/"+str(n)+"."+stream+".bin" for n in range(2) for stream in ("stdout","stderr"))
selected.extend("support-owner/"+name for name in ("owner.json","owner.json.request.json",
    "owner.json.stdout.log","owner.json.stderr.log","stdout.bin","stderr.bin","RETURNED.json"))
for rel in selected:
    path=E/rel
    if not path.is_file(): continue
    raw=exact_read(path);data=base64.b64encode(raw).decode()
    chunks=[data[i:i+4096] for i in range(0,len(data),4096)] or [""]
    print("HIA_UNIFIED_SOURCE_FILE "+json.dumps({"relative_path":rel,"pin":pin(path,raw),
        "count":len(chunks)},sort_keys=True),flush=True)
    for index,chunk in enumerate(chunks):
        print("HIA_UNIFIED_SOURCE_FILE_CHUNK "+json.dumps({"relative_path":rel,"index":index,
            "count":len(chunks),"base64":chunk},sort_keys=True),flush=True)
print("HIA_UNIFIED_SOURCE_ARCHIVE "+json.dumps(pin(archive),sort_keys=True),flush=True)
elapsed=time.monotonic_ns()-START
print("HIA_UNIFIED_SOURCE_FINAL_RETURN "+json.dumps({
    "elapsed_ns_including_archive_and_readback":elapsed,"original_whole_seconds":570,
    "report_status":report["status"],"complete_before_final_return":elapsed<=570_000_000_000,
    "ordinary_ci_executed":False,"release_qualified":False},sort_keys=True),flush=True)
raise SystemExit(0 if report["status"]=="PASS_OFFICIAL_CI17_SUPPORT_WRITE_CHECK"
                 and time.monotonic_ns()-START<=570_000_000_000 else 1)
