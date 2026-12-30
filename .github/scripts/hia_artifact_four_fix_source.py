from __future__ import annotations
import ast, base64, hashlib, importlib.metadata, json, os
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

def admit_owner(folder, returned, command=None, environment=None, qualification=None, parent=None, receipt_name="owner.json"):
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
    require(receipt["implementation_sha256"] == digest((ROOT/"tools/hia_selfhost_process_owner.py").read_bytes()),
            "original owner implementation differs")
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
    require(budget() > seconds+3, "whole570 has insufficient room for the unchanged phase: "+label)
    folder = E / label
    folder.mkdir(mode=0o700)
    environment = {"HOME":os.environ["HOME"],"PATH":os.environ["PATH"],
                   "LANG":"C.UTF-8","LC_ALL":"C.UTF-8","TZ":"UTC",
                   "PYTHONDONTWRITEBYTECODE":"1","PYTHONHASHSEED":"0","TMPDIR":str(TEMP)}
    returned = run_owned(command, cwd=ROOT, env=environment,
                         stdout_path=folder/"stdout.bin",stderr_path=folder/"stderr.bin",
                         receipt_path=folder/"owner.json",qualification_seconds=seconds,cleanup_seconds=3)
    create(folder/"RETURNED.json",wire(returned))
    report["phases"][label] = {"returned":returned,"command":command}
    report["phases"][label]["admission"] = admit_owner(folder,returned,command,environment,seconds,os.getpid())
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

INPUT = json.loads("{\"schema\":\"hepta.audit.hosted-artifact-four-fix-source-input.v1\",\"base_commit\":\"57f980c0b889d24fc6235350b6d7b0fdf7f6a99c\",\"base_tree\":\"1c305c2af06c0e9c057631790dc94132f3fe6643\",\"branch\":\"codex/hia-artifact-cli-pin-observation-a79e-r1\",\"validation_parent\":\"9eba3bfc2917d00b67385825f113a9494cd575cf\",\"patches\":[{\"path\":\"tools/qualify_hia_selfhost_cli.py\",\"blob\":\"b593ab82aab4a061b0229143a42ddebfb1249585\",\"bytes\":13677,\"sha256\":\"f3d66feed518948d3cb81251c5bfbfc46ce050527804657a278f497af63667d0\",\"before\":{\"bytes\":12234,\"git_blob\":\"31a937cd9ac3956fbc8d198491af76438baa1c64\",\"head_git_blob\":\"31a937cd9ac3956fbc8d198491af76438baa1c64\",\"mode\":\"100644\",\"path\":\"tools/qualify_hia_selfhost_cli.py\",\"sha256\":\"251f730a360092e4e141c5cbafd1a0d6ecbed8cef8cc73e06ddf6929b1e64c4b\"}},{\"path\":\"tests/test_hia_artifact_delivery_descriptor.py\",\"blob\":\"7ca90919433d95ad42fe76b120355f772bf87f8c\",\"bytes\":9128,\"sha256\":\"5b8ef89fd082080e19133597dc11acf2575072d2b5ff32b78e49d701de28f03e\",\"before\":{\"bytes\":5956,\"git_blob\":\"01419a8453f4d4637c2d7ea034248587a22f3787\",\"head_git_blob\":\"01419a8453f4d4637c2d7ea034248587a22f3787\",\"mode\":\"100644\",\"path\":\"tests/test_hia_artifact_delivery_descriptor.py\",\"sha256\":\"ad690869a3b35e29f3c6aa96521d2649c2d812a737ea584faebe67766e9e08a7\"}},{\"path\":\"tools/hia_publication_native_build.py\",\"blob\":\"673aad2abbf1534c283cf25af948c0fd422f8ffb\",\"bytes\":5738,\"sha256\":\"166f9c1b0422ded45bf30ca16f487531bcbb8b43daeb05f3774237c773eed561\",\"before\":{\"bytes\":5738,\"git_blob\":\"1930cf2a1b8dbff18a19ebf8af04a89261a4983c\",\"head_git_blob\":\"1930cf2a1b8dbff18a19ebf8af04a89261a4983c\",\"mode\":\"100644\",\"path\":\"tools/hia_publication_native_build.py\",\"sha256\":\"51fd338361c099ca5f30049db1f846ee9014d6533690a4b6ed82476b4e2e4333\"}},{\"path\":\"tests/test_hia_artifact_publication_native.py\",\"blob\":\"64b138b9518412ce81bf4dc6e27beeae346c7eb2\",\"bytes\":23554,\"sha256\":\"f1e931250730f334c2f4f4f073baebf41c358ffdb14f0b21cfff1f62ff5b65a7\",\"before\":{\"bytes\":19670,\"git_blob\":\"adca8538a4b574e38e6fe8480b031fdc41e7964b\",\"head_git_blob\":\"adca8538a4b574e38e6fe8480b031fdc41e7964b\",\"mode\":\"100644\",\"path\":\"tests/test_hia_artifact_publication_native.py\",\"sha256\":\"0e0b139387f69152c54b7d5f4f4533a87bfcd539552badb613c1bef60dc3ed2a\"}}],\"helpers\":{\"RENDER\":{\"path\":\".github/scripts/hia_artifact_construction_render.py\",\"bytes\":9409,\"sha256\":\"5113789bc85e02ca6e88833eeafe73e30029b5d59fbb98a88669c7001b03167a\"},\"COORDINATE\":{\"path\":\".github/scripts/hia_artifact_construction_coordinate.py\",\"bytes\":4616,\"sha256\":\"341a14611c9058441bbb431c1f230a21cb8c426913cc1a250bc96248e6c22fb7\"}},\"budgets\":{\"whole_seconds\":570,\"generation_owner_seconds\":180,\"authors_owner_seconds\":180,\"cleanup_seconds\":3},\"required_versions\":{\"jsonschema\":\"4.26.0\",\"z3-solver\":\"4.15.4.0\",\"setuptools\":\"78.1.1\",\"wheel\":\"0.46.3\"},\"retained_failures\":[{\"run_id\":52850890316,\"job_id\":163607957467,\"status\":\"QUALIFICATION_TIMEOUT\",\"owner_seconds\":180,\"cleanup_seconds\":3}],\"recovered_native_v2_author\":{\"blob\":\"2a236573fd0da6ac640850655ad90c003fd84ba5\",\"bytes\":21168,\"sha256\":\"ce5b3c3fd8cbb68ceda46f7c49659a425938dada8a69c5cbdb330e0de0e6feeb\",\"included\":false,\"reason\":\"fixed57 authority lacks native-v2 metadata; current published ordinary slots must match exact public render\"}}")

report={"schema":"hepta.audit.hosted-artifact-four-fix-source-generation.v1","status":"FAIL",
        "scope":"independent complete published golden rendering, explicit three-slot generation and original110 maintenance",
        "budgets":INPUT["budgets"],"phases":{},"closure_errors":[],
        "original_91009_wrapper_replayed":False,"native_v2_profile_selected":False,
        "private_H_source_gate_claimed":False,"ordinary_source_qualified":False,
        "cold_qualified":False,"installation_qualified":False,"release_qualified":False}
base_rows=phase_one=final_rows=tools_before=None
create(E/"INPUT.json",wire(INPUT));create(E/"RUN.py",Path(__file__).read_bytes())
try:
    require(os.environ.get("GITHUB_REF_NAME")==INPUT["branch"],"exact independent validation branch required")
    head=git(CHECKOUT,"rev-parse","HEAD").decode().strip()
    require(head==os.environ["GITHUB_SHA"],"actual workflow checkout differs")
    parents=git(CHECKOUT,"rev-list","--parents","-n","1","HEAD").decode().split()[1:]
    require(parents==[INPUT["validation_parent"]],"exact sole validation parent required")
    require(git(CHECKOUT,"rev-parse",INPUT["base_commit"]+"^{tree}").decode().strip()==INPUT["base_tree"],
            "full published57 tree differs")
    report["validation_checkout"]={"commit":head,"tree":git(CHECKOUT,"rev-parse","HEAD^{tree}").decode().strip(),"parents":parents}
    clone=subprocess.run(["git","clone","--no-hardlinks","--no-checkout",str(CHECKOUT),str(ROOT)],
        cwd=OUT,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,
        timeout=min(120,budget()),check=False)
    create(E/"CLONE.stdout",clone.stdout);create(E/"CLONE.stderr",clone.stderr)
    require(clone.returncode==0,"independent complete source clone failed")
    git(ROOT,"-c","core.autocrlf=false","checkout","--detach",INPUT["base_commit"])
    require(not (ROOT/".git/objects/info/alternates").exists()
            and git(ROOT,"status","--porcelain=v1","--untracked-files=all")==b"",
            "private complete source clone must be clean with no alternates")
    base_rows=snapshot("SOURCE_BASE");base_table={r["path"]:r for r in base_rows}
    require(len(base_rows)==7197 and sum(r["bytes"] for r in base_rows)==293360988
            and all(r["git_blob"]==r["head_git_blob"] for r in base_rows),
            "complete published source rows differ")
    full_copy_to_base(base_rows)
    for patch in INPUT["patches"]:
        require(base_table[patch["path"]]==patch["before"],"complete patch preimage differs")
        raw=(CHECKOUT/patch["path"]).read_bytes()
        require(len(raw)==patch["bytes"] and digest(raw)==patch["sha256"]
                and hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()==patch["blob"],
                "complete reviewed patch differs")
        with (ROOT/patch["path"]).open("wb") as stream:
            require(stream.write(raw)==len(raw),"short candidate write");stream.flush();os.fsync(stream.fileno())
    patched=snapshot("SOURCE_PATCHED")
    delta={r["path"] for r in patched if r!=base_table[r["path"]]}
    require(delta=={p["path"] for p in INPUT["patches"]},"candidate must contain exactly four primary repairs")
    for name in SLOTS:
        require((ROOT/name).read_bytes()==(BASE/name).read_bytes(),"construction preimage differs")
        with (ROOT/name).open("wb") as stream: stream.flush();os.fsync(stream.fileno())
    before_generation=snapshot("SOURCE_EMPTY_SLOTS")
    for name,spec in INPUT["helpers"].items():
        raw=(CHECKOUT/spec["path"]).read_bytes()
        require(len(raw)==spec["bytes"] and digest(raw)==spec["sha256"],"complete explicit helper differs: "+name)
        create(E/(name+".py"),raw)
    sys.path.insert(0,str(ROOT))
    require(sys.version_info[:3]==(3,14,10),"exact hosted Python version differs")
    tools_before=tool_snapshot()
    require(tools_before["packages"]==INPUT["required_versions"],"hosted tool package versions differ")
    report["hosted_tools"]=tools_before
    (E/"generation").mkdir(mode=0o700)
    run_phase("generation-owner",[sys.executable,"-I","-B",str(E/"COORDINATE.py"),
        str(BASE),str(ROOT),str(E/"generation"),str(E/"RENDER.py")],180)
    generated=json.loads((E/"generation/REPORT.json").read_bytes())
    require(generated["status"]=="PASS_EXPLICIT_CURRENT_CONSTRUCTION_GENERATION"
            and generated["original_91009_wrapper_replayed"] is False
            and generated["native_v2_missing_author_substituted"] is False
            and generated["native_calls"]==0,"explicit original-profile construction did not complete")
    report["generation_report"]=pin(E/"generation/REPORT.json")
    report["published_golden"]=generated["published_golden"]
    report["candidate_generation"]=generated["candidate"]["generated"]

    phase_one=snapshot("SOURCE_AFTER_GENERATION");phase_table={r["path"]:r for r in phase_one}
    before_table={r["path"]:r for r in before_generation}
    require(set(phase_table)==set(before_table),"generation changed complete source membership")
    for name in phase_table:
        if name in SLOTS:
            require(phase_table[name]["bytes"]>0 and
                    {k:phase_table[name][k] for k in ("bytes","sha256")}==generated["candidate"]["generated"][name],
                    "full generated construction row differs")
        else: require(phase_table[name]==before_table[name],"generation changed a non-slot source")
    expected=json.loads((E/"generation/candidate-generation/ORIGINAL_COMMANDS.json").read_bytes())
    require(expected==json.loads((E/"generation/published-golden/ORIGINAL_COMMANDS.json").read_bytes()),
            "all original maintenance stages and full arguments must remain identical")
    run_phase("authors-owner",[sys.executable,"-I","-B",str(ROOT/"tools/refresh_hia_derived.py"),
                                "--write","--report",str(E/"DERIVED.json")],180)
    derived=json.loads((E/"DERIVED.json").read_bytes())
    actual=[[row["stage"],row["arguments"]] for row in derived["author_records"]]
    require(derived["schema"]=="hepta.hia.derived-source-refresh.v1"
            and derived["status"]=="CURRENT" and derived["mode"]=="write"
            and derived["generated_outputs_replayed"]==277 and actual==expected
            and len(actual)==110 and derived["original_author_stages"]==100
            and derived["installation_author_stages"]==2 and derived["construction_author_stages"]==8
            and all(type(r["returncode"])is int and r["returncode"]==0 for r in derived["author_records"]),
            "complete original110 command and277 output maintenance result differs")
    final_precommit=snapshot("SOURCE_AFTER_AUTHORS");final_table={r["path"]:r for r in final_precommit}
    changes=set(derived["changed"])
    require(changes=={n for n in final_table if final_table[n]!=phase_table[n]}
            and not changes.intersection(SLOTS),"official publication delta or construction slots differ")
    report["final_generation_relation"]=verify_final_generation(generated,final_precommit)
    report["derived_report"]=pin(E/"DERIVED.json")
    git(ROOT,"add","--all")
    tree=git(ROOT,"write-tree").decode().strip()
    environment=dict(os.environ)
    environment.update(GIT_AUTHOR_NAME="Hepta component observation",GIT_AUTHOR_EMAIL="components@hepta.invalid",
        GIT_COMMITTER_NAME="Hepta component observation",GIT_COMMITTER_EMAIL="components@hepta.invalid")
    raw_commit=git(ROOT,"commit-tree",tree,"-p",INPUT["base_commit"],environment=environment,
        data=b"Unpublished artifact four-fix generated source observation\n")
    commit=raw_commit.decode().strip()
    git(ROOT,"checkout","--detach",commit)
    final_rows=snapshot("SOURCE_FROZEN")
    require(semantic_rows(final_rows)==semantic_rows(final_precommit)
            and all(r["git_blob"]==r["head_git_blob"] for r in final_rows)
            and git(ROOT,"status","--porcelain=v1","--untracked-files=all")==b"",
            "actual unpublished final Git/source bytes differ")
    create(E/"FINAL_COMMIT.raw",git(ROOT,"cat-file","commit",commit))
    final_map=canonical_rows(final_rows);base_map=canonical_rows(base_rows)
    publication={name:{"before":base_map[name],"after":row} for name,row in final_map.items() if row!=base_map[name]}
    create(E/"PUBLICATION_FILES.json",wire(publication))
    create(E/"FINAL_SOURCE_ROWS.json",wire(final_map))
    create(E/"FINAL_SOURCE_ROWS.json.xz",lzma.compress(wire(final_map),preset=6))
    with zipfile.ZipFile(E/"PUBLICATION_PAYLOAD.zip","x",compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for name in sorted(publication):
            z.writestr("payload/"+name,(ROOT/name).read_bytes())
            z.writestr("before/"+name,(BASE/name).read_bytes())
        z.writestr("PUBLICATION_FILES.json",wire(publication))
        z.writestr("FINAL_SOURCE_ROWS.json",wire(final_map))
    report.update(status="PASS_EXPLICIT_THREE_SLOT_ORIGINAL110_SOURCE_OBSERVATION",
        author_records=110,generated_outputs_replayed=277,
        final_source={"commit":commit,"tree":tree,"parents":[INPUT["base_commit"]],"files":len(final_rows),
                      "bytes":sum(r["bytes"] for r in final_rows),"root":str(ROOT)},
        publication=pin(E/"PUBLICATION_FILES.json"),payload=pin(E/"PUBLICATION_PAYLOAD.zip"),
        rows=pin(E/"FINAL_SOURCE_ROWS.json"),rows_xz=pin(E/"FINAL_SOURCE_ROWS.json.xz"))
except BaseException as error:
    report.update(status="FAIL",error=repr(error),traceback=traceback.format_exc())
    traceback.print_exc()
finally:
    if base_rows is not None:
        try: recheck_base(base_rows)
        except BaseException as error: report["closure_errors"].append("published golden: "+repr(error))
    if final_rows is not None:
        try:
            require(snapshot("SOURCE_AFTER")==final_rows
                    and git(ROOT,"status","--porcelain=v1","--untracked-files=all")==b"",
                    "complete final frozen source changed")
        except BaseException as error: report["closure_errors"].append("final source: "+repr(error))
    elif base_rows is not None:
        try:
            snapshot("SOURCE_FAILED_AFTER")
            report["failed_source_after"]=pin(E/"SOURCE_FAILED_AFTER.json")
        except BaseException as error: report["closure_errors"].append("failed source readback: "+repr(error))
    if tools_before is not None:
        try: require(tool_snapshot()==tools_before,"complete hosted tools changed")
        except BaseException as error: report["closure_errors"].append("tools: "+repr(error))
    report["whole_elapsed_ns"]=time.monotonic_ns()-START
    if report["whole_elapsed_ns"]>570_000_000_000: report["closure_errors"].append("original whole570 elapsed")
    if report["closure_errors"]: report["status"]="FAIL"
    create(E/"REPORT.json",wire(report))

files=sorted(path for path in E.rglob("*") if path.is_file() and not path.is_symlink())
members=[{**pin(path),"relative_path":path.relative_to(E).as_posix()} for path in files]
create(E/"FULL_MEMBERS.json",wire(members))
archive=E/"SOURCE_OBSERVATION_READBACK.zip"
with zipfile.ZipFile(archive,"x",compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
    for path in files+[E/"FULL_MEMBERS.json"]:
        z.writestr(path.relative_to(E).as_posix(),path.read_bytes())
print("HIA_ARTIFACT_SOURCE_REPORT "+json.dumps(report,sort_keys=True),flush=True)
selected=["REPORT.json","INPUT.json","DERIVED.json","generation/REPORT.json",
          "generation/published-golden/REPORT.json","generation/candidate-generation/REPORT.json",
          "PUBLICATION_FILES.json","FINAL_COMMIT.raw"]
for phase in ("generation-owner","authors-owner"):
    selected.extend(phase+"/"+name for name in ("owner.json","owner.json.request.json",
        "owner.json.stdout.log","owner.json.stderr.log","stdout.bin","stderr.bin","RETURNED.json"))
for rel in selected:
    path=E/rel
    if not path.is_file(): continue
    raw=path.read_bytes();data=base64.b64encode(raw).decode()
    parts=[data[i:i+4096] for i in range(0,len(data),4096)] or [""]
    print("HIA_ARTIFACT_SOURCE_FILE "+json.dumps({"relative_path":rel,"pin":pin(path,raw),"count":len(parts)},sort_keys=True),flush=True)
    for index,part in enumerate(parts):
        print("HIA_ARTIFACT_SOURCE_FILE_CHUNK "+json.dumps({"relative_path":rel,"index":index,"count":len(parts),"base64":part},sort_keys=True),flush=True)
raw=archive.read_bytes();data=base64.b64encode(raw).decode()
parts=[data[i:i+4096] for i in range(0,len(data),4096)]
print("HIA_ARTIFACT_SOURCE_ARCHIVE "+json.dumps(pin(archive,raw),sort_keys=True),flush=True)
for index,part in enumerate(parts):
    print("HIA_ARTIFACT_SOURCE_ARCHIVE_CHUNK "+json.dumps({"index":index,"count":len(parts),"base64":part},sort_keys=True),flush=True)
raise SystemExit(0 if report["status"]=="PASS_EXPLICIT_THREE_SLOT_ORIGINAL110_SOURCE_OBSERVATION" else 1)
