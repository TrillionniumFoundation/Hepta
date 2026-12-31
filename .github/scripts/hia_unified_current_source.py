from __future__ import annotations
import ast, base64, hashlib, importlib.metadata, importlib.util, json, os
from pathlib import Path
import copy, lzma, shutil, stat, subprocess, sys, time, traceback, zipfile

START = time.monotonic_ns()
CHECKOUT = Path(sys.argv[1]).resolve(strict=True)
OUT = Path(sys.argv[2]).resolve()
OUT.mkdir(mode=0o700, parents=False, exist_ok=False)
ROOT = OUT / "source"
E = OUT / "evidence"
E.mkdir(mode=0o700)
TEMP = OUT / "tmp"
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
def run_phase(label, command, seconds):
    from tools.hia_selfhost_process_owner import run_owned
    implementation = ROOT/"tools/hia_selfhost_process_owner.py"
    owner_schema = "hepta.hia.selfhost-process-owner.v1"
    if label == "authors-owner":
        require(seconds == 300, "explicit source-author300 profile required")
        spec = INPUT["author_owner"]
        require(set(spec) == {"path", "bytes", "sha256", "git_blob"}
                and spec["path"] == ".github/scripts/hia_source_author_replay_owner.py",
                "complete external source-author owner selection required")
        owner_input = CHECKOUT/relative_name(spec["path"])
        owner_raw = exact_read(owner_input)
        require(len(owner_raw) == spec["bytes"] and digest(owner_raw) == spec["sha256"]
                and blob(owner_raw) == spec["git_blob"],
                "complete external author owner differs")
        owner_basis = exact_read(implementation)
        require(len(owner_basis) == 21476
                and digest(owner_basis) == "415fc329ce3feae64dc6d3dc10aa1863a992d7b6ac1e83bc0df6a4fbaf72ceea",
                "unchanged original Core process owner required")
        projected = owner_basis.decode("utf-8")
        for old, new in (
            ('"""Linux-only owner for one cold qualification and its ordinary descendants.',
             '"""Linux-only owner for one explicit 300-second source-author replay.'),
            ('SCHEMA = "hepta.hia.selfhost-process-owner.v1"',
             'SCHEMA = "hepta.audit.source-author-replay-owner.v1"'),
            ('QUALIFICATION_SECONDS = 180', 'QUALIFICATION_SECONDS = 300'),
        ):
            require(projected.count(old) == 1, "unique explicit external owner span required")
            projected = projected.replace(old, new)
        require(projected.encode("utf-8") == owner_raw,
                "external author owner contains an undeclared lifecycle change")
        input_files[str(owner_input)] = pin(owner_input, owner_raw)
        implementation = E/"AUTHOR_OWNER.py"
        create(implementation, owner_raw)
        input_files[str(implementation)] = pin(implementation, owner_raw)
        module_name = "_hia_explicit_source_author_owner_300"
        require(module_name not in sys.modules, "fresh external author owner module required")
        module = importlib.util.module_from_spec(
            importlib.util.spec_from_file_location(module_name, implementation))
        sys.modules[module_name] = module
        exec(compile(owner_raw, str(implementation), "exec", dont_inherit=True), module.__dict__)
        owner_schema = "hepta.audit.source-author-replay-owner.v1"
        require(module.SCHEMA == owner_schema and module.QUALIFICATION_SECONDS == 300
                and module.CLEANUP_SECONDS == 3, "external author owner profile differs")
        run_owned = module.run_owned
    else:
        require(label == "generation-owner" and seconds == 180,
                "unchanged original generation180 owner required")
    require(budget() > seconds+3, "whole570 has insufficient room for the declared phase: "+label)
    folder = E / label
    folder.mkdir(mode=0o700)
    environment = {"HOME":os.environ["HOME"],"PATH":os.environ["PATH"],
                   "LANG":"C.UTF-8","LC_ALL":"C.UTF-8","TZ":"UTC",
                   "PYTHONDONTWRITEBYTECODE":"1","PYTHONHASHSEED":"0","TMPDIR":str(TEMP)}
    returned = run_owned(command, cwd=ROOT, env=environment,
                         stdout_path=folder/"stdout.bin",stderr_path=folder/"stderr.bin",
                         receipt_path=folder/"owner.json",qualification_seconds=seconds,cleanup_seconds=3)
    create(folder/"RETURNED.json",wire(returned))
    report["phases"][label] = {"returned":returned,"command":command,
        "owner_schema":owner_schema,"owner_implementation":pin(implementation)}
    report["phases"][label]["admission"] = admit_owner(
        folder,returned,command,environment,seconds,os.getpid(),
        implementation=implementation,owner_schema=owner_schema)
    return returned


BASE = OUT / "published-source"
SLOTS = (
    "examples/hia_bootstrap/source_current_release_inventory.hepta",
    "examples/hia_bootstrap/source_release_cold_admit.hepta",
    "docs/HIA_NATIVE_SOURCE_AUTHORITY.json",
)
def full_copy_to_base(rows):
    BASE.mkdir(mode=0o700)
    for row in rows:
        require(row["mode"] in ("100644","100755"), "ordinary complete base sources required")
        source=ROOT/row["path"]
        a=source.lstat(); raw=source.read_bytes(); b=source.lstat()
        require((a.st_dev,a.st_ino,a.st_mode,a.st_uid,a.st_gid,a.st_nlink,a.st_size,a.st_mtime_ns,a.st_ctime_ns)
             ==(b.st_dev,b.st_ino,b.st_mode,b.st_uid,b.st_gid,b.st_nlink,b.st_size,b.st_mtime_ns,b.st_ctime_ns)
             and a.st_nlink==1 and digest(raw)==row["sha256"] and len(raw)==row["bytes"],
                "complete base changed during independent copy")
        target=BASE/row["path"];target.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
        create(target,raw);target.chmod(0o755 if row["mode"]=="100755" else 0o644)
        require(target.read_bytes()==raw and target.stat().st_nlink==1
                and (target.stat().st_dev,target.stat().st_ino)!=(a.st_dev,a.st_ino),
                "published golden must use an independent exact byte copy")
def recheck_base(rows):
    found=set()
    for directory, dirs, files in os.walk(BASE,followlinks=False):
        for name in dirs:
            require(not (Path(directory)/name).is_symlink(),"golden symlink directory appeared")
        for name in files: found.add((Path(directory)/name).relative_to(BASE).as_posix())
    require(found=={r["path"] for r in rows},"complete published golden domain changed")
    for row in rows:
        path=BASE/row["path"];before=path.lstat();raw=path.read_bytes();after=path.lstat()
        require(stat.S_ISREG(before.st_mode) and before.st_nlink==1
                and (before.st_dev,before.st_ino,before.st_mode,before.st_uid,before.st_gid,
                     before.st_nlink,before.st_size,before.st_mtime_ns,before.st_ctime_ns)
                  ==(after.st_dev,after.st_ino,after.st_mode,after.st_uid,after.st_gid,
                     after.st_nlink,after.st_size,after.st_mtime_ns,after.st_ctime_ns)
                and len(raw)==row["bytes"] and digest(raw)==row["sha256"]
                and bool(before.st_mode&0o111)==(row["mode"]=="100755"),
                "complete published golden source changed: "+row["path"])
def normal(value):
    if isinstance(value,bool): return int(value)
    if isinstance(value,dict): return {k:normal(v) for k,v in value.items()}
    if isinstance(value,list): return [normal(v) for v in value]
    return value
def canonical_rows(rows):
    return {r["path"]:{k:r[k] for k in ("mode","bytes","sha256","git_blob")} for r in rows}
def verify_final_generation(generation, rows):
    table={r["path"]:r for r in rows}
    folder=E/"generation/candidate-generation"
    paths=json.loads((folder/"PATHS.json").read_bytes())
    support_raw=(ROOT/"docs/HIA_SELFHOST_CORE_SUPPORT.json").read_bytes()
    support=json.loads(support_raw)
    files=support["source_identity"]["files"]
    require(set(files)==set(paths)-{"docs/HIA_SELFHOST_CORE_SUPPORT.json"}
            and all(table[name]["sha256"]==value for name,value in files.items()),
            "final SUPPORT must bind every actual complete source member")
    metadata=copy.deepcopy(support);del metadata["source_identity"]["files"]
    metadata_raw=json.dumps(normal(metadata),sort_keys=True,separators=(",",":"),
                            ensure_ascii=False,allow_nan=False).encode()
    require(metadata_raw==(folder/"METADATA.json").read_bytes(),
            "final semantic metadata differs from generated cold admission")
    path_table=b"".join(len(name.encode()).to_bytes(8,"little")+name.encode() for name in paths)
    require(path_table==(folder/"PATH_TABLE.bin").read_bytes(),"final exact ordered path table differs")
    for index,name in enumerate(SLOTS):
        raw=(ROOT/name).read_bytes()
        require(raw==(folder/("OUTPUT_"+str(index)+".bin")).read_bytes()
                and {"bytes":len(raw),"sha256":digest(raw)}==generation["candidate"]["generated"][name],
                "all final construction slot bytes must equal this generation")
    require(support_raw==wire(support),"SUPPORT serialization differs from its official writer")
    return {"source_count":len(paths),"metadata":{"bytes":len(metadata_raw),"sha256":digest(metadata_raw)},
            "path_table":{"bytes":len(path_table),"sha256":digest(path_table)},
            "all_three_complete_outputs_unchanged":True,"complete_source_digests_equal":True}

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

require(len(sys.argv)==5,"usage: RUN CHECKOUT CREATE_ONLY_OUTPUT INPUT_JSON INPUT_SHA256")
input_path=Path(sys.argv[3]).resolve(strict=True)
input_raw=exact_read(input_path)
require(digest(input_raw)==sys.argv[4],"complete frozen input SHA differs")
INPUT=json.loads(input_raw)
report={"schema":"hepta.audit.h67-current-main-source-cloud-recovery.v1","status":"FAIL",
    "scope":"complete published golden; combined authored input; three real slots; original110 maintenance",
    "budgets":{"whole_seconds":570,"generation_owner_seconds":180,"authors_owner_seconds":300,"cleanup_seconds":3},
    "author_budget_profile":"explicit-source-author110-300-v1",
    "original_product_source_aggregate180_requirement":False,
    "prior_aggregate180_failures_preserved":True,
    "aggregate180_qualification_inherited":False,
    "phases":{},"closure_errors":[],"original_91009_wrapper_replayed":False,
    "native_v2_profile_selected":False,"private_H_source_gate_claimed":False,
    "ordinary_source_qualified":False,"source_author_complete_gate_qualified":False,
    "cold_qualified":False,
    "installation_qualified":False,"release_qualified":False}
base_rows=base_physical=patched=phase_one=final_rows=final_physical=tools_before=None
input_files={}
create(E/"INPUT.json",input_raw)
create(E/"RUN.py",exact_read(Path(__file__).resolve(strict=True)))

try:
    require(INPUT["schema"]=="hepta.audit.h67-current-main-source-cloud-recovery-input.v1"
            and INPUT["ready"] is True,"explicit complete frozen candidate input required")
    require(INPUT["budgets"]==report["budgets"],"declared generation180/author300/+3 and whole570 budgets differ")
    require(INPUT["base_commit"]=="67bd311e8a30f0a5979d03a438b740931a8f4c10"
            and INPUT["base_tree"]=="5697d9954c36ea7f5651151c0999714f5733d290"
            and INPUT["base_files"]==7212 and INPUT["base_bytes"]==293780091,
            "reviewed complete published base identity differs")
    require(os.environ.get("GITHUB_REF_NAME")==INPUT["validation_branch"],
            "exact independent validation branch required")
    head=git(CHECKOUT,"rev-parse","HEAD").decode().strip()
    require(head==os.environ["GITHUB_SHA"],"actual validation checkout differs")
    parents=git(CHECKOUT,"rev-list","--parents","-n","1","HEAD").decode().split()[1:]
    require(parents==[INPUT["validation_parent"]],"exact sole validation parent required")
    require(git(CHECKOUT,"rev-parse",INPUT["base_commit"]+"^{tree}").decode().strip()==INPUT["base_tree"],
            "published base Git tree differs")
    report["validation_checkout"]={"commit":head,
        "tree":git(CHECKOUT,"rev-parse","HEAD^{tree}").decode().strip(),"parents":parents}
    require(type(INPUT["patches"])is list and INPUT["patches"],"nonempty exact authored manifest required")
    require(set(INPUT["excluded_paths"])=={
        "tools/generate_hia_checked_shift_proof.py",
        "tests/test_hia_checked_shift_native_proof.py",
        "docs/HIA_NATIVE_CHECKED_SHIFT_PROOF_COORDINATOR.md"},
        "separate P1 coordinator inputs must remain excluded from this P0 candidate")
    names=[relative_name(row["path"]) for row in INPUT["patches"]]
    require(len(names)==len(set(names)) and not set(names).intersection(SLOTS)
            and not set(names).intersection(INPUT["excluded_paths"]),
            "authored inputs must be unique and exclude construction slots and separate P1 domain")
    prior_umask=os.umask(0o022)
    try:
        clone=subprocess.run(["git","clone","--no-hardlinks","--no-checkout",str(CHECKOUT),str(ROOT)],
            cwd=OUT,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,
            timeout=min(120,budget()),check=False)
        create(E/"CLONE.stdout",clone.stdout);create(E/"CLONE.stderr",clone.stderr)
        require(clone.returncode==0,"independent full source clone failed")
        git(ROOT,"-c","core.autocrlf=false","checkout","--detach",INPUT["base_commit"])
    finally:
        os.umask(prior_umask)
    require(not (ROOT/".git/objects/info/alternates").exists()
            and git(ROOT,"status","--porcelain=v1","--untracked-files=all")==b"",
            "independent source clone must be clean and without alternates")
    base_rows=snapshot("SOURCE_BASE")
    base_table={r["path"]:r for r in base_rows}
    require(len(base_rows)==INPUT["base_files"] and sum(r["bytes"] for r in base_rows)==INPUT["base_bytes"]
            and all(r["git_blob"]==r["head_git_blob"] for r in base_rows),
            "complete published source bytes differ from its tree")
    for row in base_rows:
        require((ROOT/row["path"]).lstat().st_nlink==1
                and stat.S_IMODE((ROOT/row["path"]).lstat().st_mode)==(0o755 if row["mode"]=="100755" else 0o644),
                "complete published source mode or link count differs")
    full_copy_to_base(base_rows)
    base_physical=source_physical(BASE,base_rows)
    authored={}
    for patch in INPUT["patches"]:
        name=patch["path"];before=base_table.get(name)
        require((before["git_blob"] if before else None)==patch["before_blob"],
                "immutable authored preimage differs: "+name)
        after=patch["after"]
        require(set(after)=={"mode","bytes","sha256","git_blob"},"complete authored after row required")
        payload=CHECKOUT/relative_name(patch["payload"])
        raw=exact_read(payload)
        require(source_row(raw,after["mode"])==after,"complete authored payload differs: "+name)
        if name.endswith(".py"):
            ast.parse(raw,filename=name)
        input_files[str(payload)]=pin(payload,raw)
        target=ROOT/name
        if before is None:
            require(not target.exists() and not target.is_symlink(),"new authored destination already exists")
            target.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
            create(target,raw)
        else:
            require(exact_read(target)==exact_read(BASE/name),"complete authored before bytes differ")
            with target.open("wb") as stream:
                require(stream.write(raw)==len(raw),"short authored write")
                stream.flush();os.fsync(stream.fileno())
        target.chmod(0o755 if after["mode"]=="100755" else 0o644)
        require(source_row(exact_read(target),after["mode"])==after,"authored write readback differs")
        authored[name]={"before":({k:before[k] for k in ("mode","bytes","sha256","git_blob")} if before else None),
                        "after":after}
    authored_commit,authored_tree=commit_current_tree("Unpublished complete authored integration candidate")
    patched=snapshot("SOURCE_PATCHED")
    patched_map=canonical_rows(patched);base_map=canonical_rows(base_rows)
    require(set(patched_map)==set(base_map)|set(names),"complete authored domain differs")
    actual_authored={name:{"before":base_map.get(name),"after":row}
                     for name,row in patched_map.items() if row!=base_map.get(name)}
    require(actual_authored==authored,"complete candidate contains an undeclared change")
    report["authored_candidate"]={"commit":authored_commit,"tree":authored_tree,
        "parents":[INPUT["base_commit"]],"files":len(patched),
        "bytes":sum(row["bytes"] for row in patched),"changed":len(authored)}
    require(len(patched)==7224 and sum(row["bytes"] for row in patched)==294016068
            and authored_tree=="5292674fd495f1f96bf7e9d4ea655106e786f399",
            "complete actual pocket4 R4 sixty-input source must be reproduced")
    create(E/"AUTHORED_DELTA.json",wire(authored))
    for name in SLOTS:
        require(exact_read(ROOT/name)==exact_read(BASE/name),"construction full preimage differs")
        with (ROOT/name).open("wb") as stream:
            stream.flush();os.fsync(stream.fileno())
    before_generation=snapshot("SOURCE_EMPTY_SLOTS")
    require(set(INPUT["helpers"])=={"RENDER","COORDINATE"},"exact two explicit generation helpers required")
    for name,spec in INPUT["helpers"].items():
        path=CHECKOUT/relative_name(spec["path"]);raw=exact_read(path)
        require(len(raw)==spec["bytes"] and digest(raw)==spec["sha256"],"complete helper differs: "+name)
        input_files[str(path)]=pin(path,raw);create(E/(name+".py"),raw)
    sys.path.insert(0,str(ROOT))
    require(sys.version_info[:3]==(3,14,10),"fixed hosted Python version differs")
    tools_before=tool_snapshot()
    require(tools_before["packages"]==INPUT["required_versions"],"hosted package pins differ")
    report["hosted_tools"]=tools_before
    (E/"generation").mkdir(mode=0o700)
    run_phase("generation-owner",[sys.executable,"-I","-B",str(E/"COORDINATE.py"),
        str(BASE),str(ROOT),str(E/"generation"),str(E/"RENDER.py")],180)
    generated=json.loads((E/"generation/REPORT.json").read_bytes())
    require(generated["status"]=="PASS_EXPLICIT_CURRENT_CONSTRUCTION_GENERATION"
            and generated["original_91009_wrapper_replayed"] is False
            and generated["native_v2_missing_author_substituted"] is False
            and generated["native_calls"]==0,"exact ordinary-profile generation did not complete")
    paths=json.loads((E/"generation/candidate-generation/PATHS.json").read_bytes())
    new_tests={p["path"] for p in INPUT["patches"]
               if p["before_blob"] is None and p["path"].startswith("tests/") and p["path"].endswith(".py")}
    auto_python={p["path"] for p in INPUT["patches"]
                 if p["path"].startswith(("tools/","hepta/")) and p["path"].endswith(".py")}
    require(new_tests.issubset(INPUT["required_source_members"])
            and auto_python.issubset(paths)
            and set(INPUT["required_source_members"]).issubset(paths),
            "new non-glob tests/docs must be in actual complete source domain")
    report["generation_report"]=pin(E/"generation/REPORT.json")
    report["published_golden"]=generated["published_golden"]
    report["candidate_generation"]=generated["candidate"]["generated"]
    report["actual_source_members"]=len(paths)
    phase_one=snapshot("SOURCE_AFTER_GENERATION")
    phase_table={r["path"]:r for r in phase_one}
    before_table={r["path"]:r for r in before_generation}
    require(set(phase_table)==set(before_table),"generation changed full source membership")
    for name in phase_table:
        if name in SLOTS:
            require(phase_table[name]["bytes"]>0 and
                    {k:phase_table[name][k] for k in ("bytes","sha256")}==generated["candidate"]["generated"][name],
                    "complete construction output differs")
        else:
            require(phase_table[name]==before_table[name],"generation changed a non-slot member")
    expected=json.loads((E/"generation/candidate-generation/ORIGINAL_COMMANDS.json").read_bytes())
    require(expected==json.loads((E/"generation/published-golden/ORIGINAL_COMMANDS.json").read_bytes())
            and expected==INPUT["original_maintenance_commands"] and len(expected)==110,
            "all original110 maintenance labels/full argv/order must remain unchanged")

    extension=INPUT["maintenance_extension"]
    require(extension["schema"]=="hepta.audit.current-main-maintenance-output-extension.v1"
            and extension["base_generated_outputs"]==277
            and extension["additional_output_paths"]==["examples/hia_bootstrap/core_emitter_008.hepta"]
            and INPUT["expected_generated_outputs"]==278
            and extension["commands_unchanged"] is True,
            "explicit current-main original-maintenance output extension required")
    new_unit=extension["additional_output_paths"][0]
    require(new_unit not in base_table and new_unit in phase_table
            and {k:phase_table[new_unit][k] for k in ("mode","bytes","sha256","git_blob")}
                ==extension["new_unit"],
            "new current-main Core Emitter unit must be an exact complete source input")
    abi=json.loads(exact_read(ROOT/"docs/HIA_CORE_EMITTER_ABI.json"))
    require(abi["schema"]=="hepta.hia.core-emitter-abi.v1"
            and abi["units"]==["core_emitter_"+format(index,"03d") for index in range(9)]
            and set(abi["modes"])=={"_Emitter.__init__","_Emitter.ordered_blocks","_Emitter.label",
                "_Emitter.function_symbol","_Emitter.wrapper","_Emitter.emit_function","_Emitter.render"},
            "complete current seven-method ten-HIA Emitter declaration required")
    report["maintenance_extension"]=extension

    run_phase("authors-owner",[sys.executable,"-I","-B",str(ROOT/"tools/refresh_hia_derived.py"),
                                "--write","--report",str(E/"DERIVED.json")],300)
    derived=json.loads((E/"DERIVED.json").read_bytes())
    actual=[[row["stage"],row["arguments"]] for row in derived["author_records"]]
    require(derived["schema"]=="hepta.hia.derived-source-refresh.v1"
            and derived["status"]=="CURRENT" and derived["mode"]=="write"
            and derived["generated_outputs_replayed"]==INPUT["expected_generated_outputs"]==278
            and actual==expected and len(actual)==110
            and derived["original_author_stages"]==100
            and derived["installation_author_stages"]==2
            and derived["construction_author_stages"]==8
            and all(type(row["returncode"])is int and row["returncode"]==0
                    for row in derived["author_records"]),
            "complete original110 labels/argv/results and current278 unique outputs differ")
    emitter_records=[row for row in derived["author_records"] if row["stage"]=="core:core_emitter"]
    require(len(emitter_records)==1 and
            sorted(Path(line).name for line in emitter_records[0]["stdout"].splitlines())
                ==sorted(["core_emitter_pool.hepta"]+[name+".hepta" for name in abi["units"]]),
            "actual original Emitter author must replay the complete ten current HIA outputs")
    final_precommit=snapshot("SOURCE_AFTER_AUTHORS")
    final_table={row["path"]:row for row in final_precommit}
    require(set(final_table)==set(phase_table),"maintenance added or removed an undeclared source")
    changes=set(derived["changed"])
    require(changes=={name for name in final_table if final_table[name]!=phase_table[name]}
            and not changes.intersection(SLOTS),
            "actual maintenance delta or complete construction output changed")
    for patch in INPUT["patches"]:
        require({k:final_table[patch["path"]][k] for k in ("mode","bytes","sha256","git_blob")}==patch["after"],
                "maintenance changed an authored input: "+patch["path"])
    report["final_generation_relation"]=verify_final_generation(generated,final_precommit)
    report["derived_report"]=pin(E/"DERIVED.json")
    commit,tree=commit_current_tree("Unpublished complete generated integration source observation")
    final_rows=snapshot("SOURCE_FROZEN")
    require(semantic_rows(final_rows)==semantic_rows(final_precommit)
            and all(row["git_blob"]==row["head_git_blob"] for row in final_rows)
            and git(ROOT,"status","--porcelain=v1","--untracked-files=all")==b"",
            "final unpublished Git tree differs from complete generated bytes")
    final_physical=source_physical(ROOT,final_rows)
    create(E/"FINAL_COMMIT.raw",git(ROOT,"cat-file","commit",commit))
    final_map=canonical_rows(final_rows)
    recovery=INPUT["recovery"]
    require(recovery["schema"]=="hepta.audit.pocket4-r4-complete-source-recovery.v1"
            and recovery["pocket4_job"]=="1a2cac1c879-13a23-2069"
            and recovery["source"]["commit"]=="c892a628041b56e02d43a67f59457151975d2dfc"
            and recovery["source"]["tree"]=="fe0eaceb618d9c1946dd8c6fb07d40c6cc70e940",
            "complete actual R4 source recovery identity required")
    expected_paths={
        "docs/HIA_LANGUAGE_REGISTRY.json","docs/HIA_LANGUAGE_REGISTRY.md",
        "docs/HIA_MCP_CURRENT_AUTHOR_SOURCES_V1.json","docs/HIA_NATIVE_SOURCE_AUTHORITY.json",
        "docs/HIA_SELFHOST_CORE_SUPPORT.json","docs/HIA_SELFHOST_LANGUAGE_COVERAGE.json",
        "examples/hia_bootstrap/source_current_release_inventory.hepta",
        "examples/hia_bootstrap/source_release_cold_admit.hepta"}
    require(set(recovery["derived"])==expected_paths
            and len(final_map)==recovery["source"]["files"]==7224
            and sum(row["bytes"] for row in final_map.values())==recovery["source"]["bytes"]==294026316
            and tree==recovery["source"]["tree"]
            and len(wire(final_map))==recovery["rows"]["bytes"]==1787355
            and digest(wire(final_map))==recovery["rows"]["sha256"]
                =="f16eb4ea584fe8aebdd807a562279f8aade7e0720b1de335c9d279e24765224f",
            "complete newly generated source must equal actual R4 tree and every row")
    recovered={}
    for name in sorted(expected_paths):
        expected_row=recovery["derived"][name]
        raw=exact_read(ROOT/name)
        require(final_map[name]==expected_row and source_row(raw,expected_row["mode"])==expected_row,
                "complete original R4 derived bytes were not recovered: "+name)
        target=E/"recovered-derived"/name
        target.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
        create(target,raw)
        recovered[name]=pin(target,raw)
    report["recovery"]={"actual_R4_reference":recovery,"complete_rows_equal":True,
        "all_eight_derived_complete_bytes_equal":True,"recovered":recovered,
        "pocket4_physical_qualification_inherited":False,"pocket4_missing_owner_originals_replaced":False,
        "cloud_source_commit_is_new_actual_observation":True}
    publication={name:{"before":base_map.get(name),"after":row}
                 for name,row in final_map.items() if row!=base_map.get(name)}
    require(set(final_map)==set(base_map)|set(names),"final publication membership differs")
    create(E/"PUBLICATION_FILES.json",wire(publication))
    create(E/"FINAL_SOURCE_ROWS.json",wire(final_map))
    compressed=lzma.compress(wire(final_map),preset=6)
    dec=lzma.LZMADecompressor(memlimit=64*1024*1024)
    restored=dec.decompress(compressed)
    require(restored==wire(final_map) and dec.eof and dec.unused_data==b"",
            "complete preset6 source transport does not fit the original64MiB admission")
    create(E/"FINAL_SOURCE_ROWS.json.xz",compressed)
    with zipfile.ZipFile(E/"PUBLICATION_PAYLOAD.zip","x",compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for name in sorted(publication):
            raw=exact_read(ROOT/name)
            require(source_row(raw,publication[name]["after"]["mode"])==publication[name]["after"],
                    "publication payload differs")
            z.writestr("payload/"+name,raw)
            if publication[name]["before"] is not None:
                before_raw=exact_read(BASE/name)
                require(source_row(before_raw,publication[name]["before"]["mode"])==publication[name]["before"],
                        "complete publication preimage differs")
                z.writestr("before/"+name,before_raw)
        z.writestr("PUBLICATION_FILES.json",wire(publication))
        z.writestr("FINAL_SOURCE_ROWS.json",wire(final_map))
        z.writestr("AUTHORED_DELTA.json",wire(authored))
    report.update(status="PASS_EXPLICIT_UNIFIED_THREE_SLOT_ORIGINAL110_OBSERVATION",
        author_records=len(actual),generated_outputs_replayed=derived["generated_outputs_replayed"],
        final_source={"commit":commit,"tree":tree,"parents":[INPUT["base_commit"]],
            "files":len(final_rows),"bytes":sum(row["bytes"] for row in final_rows),"root":str(ROOT)},
        publication=pin(E/"PUBLICATION_FILES.json"),payload=pin(E/"PUBLICATION_PAYLOAD.zip"),
        rows=pin(E/"FINAL_SOURCE_ROWS.json"),rows_xz=pin(E/"FINAL_SOURCE_ROWS.json.xz"))
except BaseException as error:
    report.update(status="FAIL",error=repr(error),traceback=traceback.format_exc())
    traceback.print_exc()
finally:
    if base_rows is not None:
        try:
            recheck_base(base_rows)
            if base_physical is not None:
                require(source_physical(BASE,base_rows)==base_physical,
                        "complete published golden physical objects changed")
        except BaseException as error:
            report["closure_errors"].append("published golden: "+repr(error))
    if final_rows is not None:
        try:
            require(snapshot("SOURCE_AFTER")==final_rows
                    and source_physical(ROOT,final_rows)==final_physical
                    and git(ROOT,"status","--porcelain=v1","--untracked-files=all")==b"",
                    "complete final generated source or Git changed")
        except BaseException as error:
            report["closure_errors"].append("final source: "+repr(error))
    elif base_rows is not None:
        try:
            snapshot("SOURCE_FAILED_AFTER")
            report["failed_source_after"]=pin(E/"SOURCE_FAILED_AFTER.json")
        except BaseException as error:
            report["closure_errors"].append("failed source readback: "+repr(error))
    try:
        require(exact_read(input_path)==input_raw,"complete frozen input changed")
        for name,spec in input_files.items():
            require(pin(Path(name),exact_read(Path(name)))==spec,"complete helper or payload changed")
    except BaseException as error:
        report["closure_errors"].append("inputs: "+repr(error))
    if tools_before is not None:
        try:
            require(tool_snapshot()==tools_before,"complete hosted tools changed")
        except BaseException as error:
            report["closure_errors"].append("tools: "+repr(error))
    report["whole_elapsed_ns"]=time.monotonic_ns()-START
    if report["whole_elapsed_ns"]>570_000_000_000:
        report["closure_errors"].append("original whole570 elapsed")
    if report["closure_errors"]:
        report["status"]="FAIL"
    create(E/"REPORT.json",wire(report))

files=sorted(path for path in E.rglob("*") if path.is_file() and not path.is_symlink())
members=[{**pin(path),"relative_path":path.relative_to(E).as_posix()} for path in files]
create(E/"FULL_MEMBERS.json",wire(members))
archive=E/"UNIFIED_SOURCE_OBSERVATION_READBACK.zip"
with zipfile.ZipFile(archive,"x",compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
    for path in files+[E/"FULL_MEMBERS.json"]:
        z.writestr(path.relative_to(E).as_posix(),exact_read(path))
print("HIA_UNIFIED_SOURCE_REPORT "+json.dumps(report,sort_keys=True),flush=True)
selected=["REPORT.json","INPUT.json","DERIVED.json","AUTHOR_OWNER.py","generation/REPORT.json",
          "generation/published-golden/REPORT.json","generation/candidate-generation/REPORT.json",
          "AUTHORED_DELTA.json","PUBLICATION_FILES.json","FINAL_COMMIT.raw",
          "FINAL_SOURCE_ROWS.json","FULL_MEMBERS.json","RUN.py","COORDINATE.py","RENDER.py"]
selected.extend("recovered-derived/"+name for name in sorted(INPUT["recovery"]["derived"]))
for phase in ("generation-owner","authors-owner"):
    selected.extend(phase+"/"+name for name in ("owner.json","owner.json.request.json",
        "owner.json.stdout.log","owner.json.stderr.log","stdout.bin","stderr.bin","RETURNED.json"))
for rel in selected:
    path=E/rel
    if not path.is_file():
        continue
    raw=exact_read(path);data=base64.b64encode(raw).decode()
    parts=[data[i:i+4096] for i in range(0,len(data),4096)] or [""]
    print("HIA_UNIFIED_SOURCE_FILE "+json.dumps({"relative_path":rel,"pin":pin(path,raw),
          "count":len(parts)},sort_keys=True),flush=True)
    for index,part in enumerate(parts):
        print("HIA_UNIFIED_SOURCE_FILE_CHUNK "+json.dumps({"relative_path":rel,"index":index,
              "count":len(parts),"base64":part},sort_keys=True),flush=True)
print("HIA_UNIFIED_SOURCE_ARCHIVE "+json.dumps(pin(archive),sort_keys=True),flush=True)
final_elapsed_ns=time.monotonic_ns()-START
print("HIA_UNIFIED_SOURCE_FINAL_RETURN "+json.dumps({
    "schema":"hepta.audit.unified-source-final-budget-observation.v1",
    "elapsed_ns_including_archive_and_readback":final_elapsed_ns,
    "original_whole_seconds":570,
    "report_status":report["status"],
    "complete_before_final_return":final_elapsed_ns<=570_000_000_000,
    "ordinary_source_qualified":False,"release_qualified":False},sort_keys=True),flush=True)
raise SystemExit(0 if report["status"]=="PASS_EXPLICIT_UNIFIED_THREE_SLOT_ORIGINAL110_OBSERVATION"
                 and time.monotonic_ns()-START<=570_000_000_000 else 1)
