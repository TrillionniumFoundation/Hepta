"""Private Git alternate-order repair; no source or qualification execution."""
from __future__ import annotations
import hashlib,json,os,stat,subprocess,sys,time,traceback
from pathlib import Path
START=time.monotonic()
DEADLINE=START+55
os.umask(0o077)
def require(ok,message):
    if not ok: raise RuntimeError(message)
def sha(raw): return hashlib.sha256(raw).hexdigest()
def gitblob(raw): return hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()
def remaining():
    value=DEADLINE-time.monotonic()
    require(value>0,"original metadata repair deadline exhausted")
    return value
def read(path,limit=16*1024*1024):
    path=Path(path);a=path.lstat()
    require(stat.S_ISREG(a.st_mode) and a.st_nlink==1 and a.st_uid==os.geteuid() and not a.st_mode&0o022,
            "owned stable ordinary file required: "+str(path))
    require(a.st_size<=limit,"file exceeds capture bound")
    with path.open("rb") as f:
        b=os.fstat(f.fileno());raw=f.read(limit+1);c=os.fstat(f.fileno())
    d=path.lstat()
    state=lambda s:(s.st_dev,s.st_ino,s.st_size,s.st_mode,s.st_uid,s.st_nlink,s.st_mtime_ns)
    require(state(a)==state(b)==state(c)==state(d) and len(raw)==a.st_size,"file changed")
    return raw,a
def create(path,raw):
    with Path(path).open("xb") as out:out.write(raw)
def save(path,value):create(path,(json.dumps(value,indent=2,sort_keys=True)+"\n").encode())
def source_snapshot():
    rows={}
    for path,row in sorted(MAP.items()):
        remaining();raw,st=read(SOURCE/path)
        actual={"mode":"100755" if st.st_mode&0o111 else "100644","size":len(raw),"sha256":sha(raw),"git_blob":gitblob(raw)}
        require(actual==row,"source bytes/mode/blob differs: "+path);rows[path]=actual
    names=[]
    for root,dirs,files in os.walk(SOURCE):
        dirs[:]=[name for name in dirs if name!=".git"]
        names.extend(str((Path(root)/name).relative_to(SOURCE)) for name in files)
    require(set(names)==set(MAP),"source path inventory differs")
    return rows
require(len(sys.argv)==3,"binding path and exact digest required")
binding_raw,_=read(Path(sys.argv[1]),65536)
require(sha(binding_raw)==sys.argv[2],"repair binding differs")
B=json.loads(binding_raw)
require(sha(Path(__file__).read_bytes())==B["method_sha256"],"repair method differs")
SOURCE=Path(B["source"]);OUT=Path(B["output"])
require(not OUT.exists() and OUT.parent.is_dir(),"create-only evidence directory required")
OUT.mkdir(mode=0o700)
create(OUT/"binding-original.json",binding_raw)
SUMMARY={"schema":"hepta.audit.private-git-alternate-order-repair.v1","status":"STARTED",
 "source_changed":False,"qualification_runs":0,"native_runs":0,"solver_runs":0,"target_runs":0,
 "whole_transport_seconds":60,"cooperative_metadata_seconds":55,"git_command_seconds":10,
 "historical_metadata_original_preserved":True,"changed":False}
BEFORE=None;HEAD=None;INDEX=None;DONOR_FILES={}
try:
    raw,_=read(B["source_manifest"]["path"],4*1024*1024)
    require(len(raw)==B["source_manifest"]["bytes"] and sha(raw)==B["source_manifest"]["sha256"],"full frozen map differs")
    MAP=json.loads(raw)
    require(len(MAP)==B["source_files"] and sum(x["size"] for x in MAP.values())==B["source_bytes"],"source denominator differs")
    require(sha(Path(B["git"]).read_bytes())==B["git_sha256"] and sha(Path(sys.executable).resolve().read_bytes())==B["python_sha256"],"actual tools differ")
    HEAD,_=read(SOURCE/".git/HEAD",4096);INDEX,_=read(SOURCE/".git/index",2*1024*1024)
    require(sha(HEAD)==B["head_sha256"] and sha(INDEX)==B["index_sha256"],"raw live HEAD/index differs")
    BEFORE=source_snapshot();save(OUT/"source-before.json",BEFORE)
    authority_raw,_=read(B["authority_receipt"]["path"],65536)
    require(sha(authority_raw)==B["authority_receipt"]["sha256"],"original authority receipt changed")
    authority_report=json.loads(authority_raw)
    contract_raw,_=read(SOURCE/"docs/HIA_SELFHOST_CORE_SUPPORT.json")
    authority=json.loads(contract_raw)["source_identity"]["files"]
    require(type(authority) is dict and len(authority)==B["authority_count"]==authority_report["actual_authority_member_count"]
            and sha(contract_raw)==authority_report["contract"]["sha256"]
            and all(path in MAP and MAP[path]["sha256"]==value for path,value in authority.items()),
            "original generated authority no longer binds the same source")
    save(OUT/"authority-before.json",authority)
    alternate=SOURCE/".git/objects/info/alternates"
    original,original_stat=read(alternate,65536)
    expected=("\n".join(B["stores"])+ "\n").encode()
    require(original==expected,"new candidate alternate declaration differs")
    create(OUT/"alternates-before.bin",original)
    preorder=[];postorder=[];active=set();done=set()
    def visit(path):
        remaining();path=Path(path).resolve(strict=True)
        require(path.is_dir() and path not in active,"declared alternate DAG directory/cycle failure")
        if path in done:return
        require(len(preorder)<64,"alternate DAG exceeds original bound")
        active.add(path);preorder.append(str(path))
        item=path/"info/alternates"
        if item.exists():
            data,_=read(item,65536);DONOR_FILES[str(item)]=data
            for line in data.decode("utf-8").splitlines():
                require(line and "\0" not in line,"invalid alternate line")
                child=Path(line);visit(child if child.is_absolute() else path/child)
        else:DONOR_FILES[str(item)]=None
        active.remove(path);done.add(path);postorder.append(str(path))
    visit(B["stores"][0])
    require(preorder==B["stores"] and set(postorder)==set(preorder) and len(postorder)==len(set(postorder)),
            "frozen declared DAG changed or lost a store")
    updated=("\n".join(postorder)+"\n").encode()
    require(updated!=original,"leaf-first declaration unexpectedly already applied")
    save(OUT/"donor-alternate-files-before.json",{k:None if v is None else {"bytes":len(v),"sha256":sha(v)} for k,v in DONOR_FILES.items()})
    staged=alternate.with_name("alternates.audit-leaf-first-new")
    require(not staged.exists() and not staged.is_symlink(),"create-only alternate staging required")
    create(staged,updated);staged.chmod(stat.S_IMODE(original_stat.st_mode))
    require(read(alternate,65536)[0]==original,"original alternate changed before own replacement")
    staged.replace(alternate);SUMMARY["changed"]=True
    require(read(alternate,65536)[0]==updated,"new declaration publication differs")
    create(OUT/"alternates-after.bin",updated)
    observer=OUT/"observer.index";create(observer,INDEX)
    env={k:os.environ[k] for k in ("PATH","LANG","LC_ALL","TZ") if k in os.environ}
    env.update(GIT_INDEX_FILE=str(observer),GIT_OPTIONAL_LOCKS="0",PYTHONDONTWRITEBYTECODE="1")
    outputs={};commands=[]
    for name,args in (("tree",["write-tree"]),("stages",["ls-files","--stage","-z"]),
                     ("patch",["diff","--cached","--binary","--full-index",B["base_tree"]])):
        argv=[B["git"],"-C",str(SOURCE),*args];budget=min(10,remaining())
        stdout=stderr=b"";rc=None;timed_out=False;began=time.monotonic()
        try:
            result=subprocess.run(argv,env=env,cwd=SOURCE,stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=budget)
            stdout=result.stdout;stderr=result.stderr;rc=result.returncode
        except subprocess.TimeoutExpired as error:
            stdout=error.output or b"";stderr=error.stderr or b"";timed_out=True
            raise
        finally:
            create(OUT/(name+".stdout"),stdout);create(OUT/(name+".stderr"),stderr)
            commands.append({"name":name,"argv":argv,"returncode":rc,"timed_out":timed_out,
                "seconds":time.monotonic()-began,"timeout_seconds":budget,
                "stdout":{"bytes":len(stdout),"sha256":sha(stdout)},"stderr":{"bytes":len(stderr),"sha256":sha(stderr)}})
            save(OUT/("command-"+name+".json"),commands[-1])
        require(rc==0 and stderr==b"","audit Git still reports an error/warning")
        outputs[name]=stdout
    for name,row in B["original_git_stdout"].items():
        original_stdout,_=read(row["path"],1024*1024)
        require(len(original_stdout)==row["bytes"] and sha(original_stdout)==row["sha256"]
                and outputs[name]==original_stdout,"original Git stdout bytes changed: "+name)
    require(outputs["tree"].decode().strip()==B["source_tree"] and sha(outputs["patch"])==B["patch_sha256"],"semantic tree/patch changed")
    stages={}
    for row in outputs["stages"].split(b"\0"):
        if not row:continue
        fields,path=row.split(b"\t",1);mode,object_id,stage=fields.split()
        require(stage==b"0","nonzero stage");stages[path.decode()]={"mode":mode.decode(),"git_blob":object_id.decode()}
    require(stages=={p:{"mode":r["mode"],"git_blob":r["git_blob"]} for p,r in MAP.items()},"index entries differ")
    SUMMARY.update(status="PASS",stores_before=preorder,stores_after=postorder,commands=commands,
        source_tree=B["source_tree"],source_files=len(MAP),source_bytes=B["source_bytes"],
        alternates_before_sha256=sha(original),alternates_after_sha256=sha(updated),
        discarded_stores=[],donor_changes_requested=False)
except BaseException as error:
    SUMMARY.update(status="FAIL",error_type=type(error).__name__,error=str(error),traceback=traceback.format_exc())
finally:
    try:
        if BEFORE is not None:
            after=source_snapshot();save(OUT/"source-after.json",after)
            require(after==BEFORE,"source changed")
            SUMMARY["full_source_unchanged"]=True
            after_authority=json.loads(read(SOURCE/"docs/HIA_SELFHOST_CORE_SUPPORT.json")[0])["source_identity"]["files"]
            require(after_authority==authority and read(B["authority_receipt"]["path"],65536)[0]==authority_raw,
                    "original authority changed")
            SUMMARY["authority_unchanged"]=True
            SUMMARY["authority_count"]=len(authority)
        if HEAD is not None:
            require(read(SOURCE/".git/HEAD",4096)[0]==HEAD and read(SOURCE/".git/index",2*1024*1024)[0]==INDEX,"live HEAD/index changed")
            SUMMARY["live_head_index_unchanged"]=True
        for path,data in DONOR_FILES.items():
            if data is None:require(not Path(path).exists(),"donor declaration appeared")
            else:require(read(path,65536)[0]==data,"donor declaration changed")
        SUMMARY["donor_declarations_unchanged"]=True
        remaining()
    except BaseException as error:
        SUMMARY.update(status="FAIL",postcheck_error_type=type(error).__name__,postcheck_error=str(error))
    SUMMARY["seconds"]=time.monotonic()-START
    save(OUT/"summary.json",SUMMARY)
    print(json.dumps({k:SUMMARY.get(k) for k in ("status","seconds","source_tree","source_files","source_bytes","changed","full_source_unchanged","live_head_index_unchanged","donor_declarations_unchanged","error","postcheck_error")},sort_keys=True))
raise SystemExit(0 if SUMMARY["status"]=="PASS" else 1)
