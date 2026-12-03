"""Bind one independent original D9d artifact observation, never a native gate."""
import argparse,hashlib,json,os,pathlib,stat,subprocess,sys,time
HEAD="9dced38eee480f073d9692d9c09424292e5a52c1"
TREE="d8982e2b9280e7519090edb88a467eb820b52fbf"
READER_PIN={"bytes":19581,"sha256":"ccfeab5975894dc0c067d73a3c276dd64f38ac056bb787b965221a3c31b1b958"}
PATHS={".github/scripts/read_d9d_original_artifact.py",
       ".github/scripts/d9d_original_artifact_ci.py",
       ".github/scripts/test_d9d_original_artifact_reader.py",
       ".github/workflows/hia-d9d-original-artifact-readback.yml","README.md"}
def pairs(rows):
    out={}
    for key,value in rows:
        if key in out:raise ValueError("duplicate JSON key")
        out[key]=value
    return out
def parse(raw):return json.loads(raw,object_pairs_hook=pairs)
def pin(raw):return {"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}
def stamp(s):return (s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_nlink,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
def read(path,maximum=8<<20):
    path=pathlib.Path(path)
    if not path.is_absolute() or ".." in path.parts:raise ValueError("absolute ordinary path required")
    fds=[os.open("/",os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC)]
    try:
        for part in path.parts[1:-1]:
            fds.append(os.open(part,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC,dir_fd=fds[-1]))
        fds.append(os.open(path.name,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC,dir_fd=fds[-1]))
        before=os.fstat(fds[-1])
        if not stat.S_ISREG(before.st_mode) or before.st_nlink!=1 or before.st_uid!=os.getuid() or not 0<=before.st_size<=maximum:raise ValueError("bounded owned regular file required")
        data=[];amount=0
        while True:
            part=os.read(fds[-1],min(1<<20,maximum+1-amount))
            if not part:break
            data.append(part);amount+=len(part)
            if amount>maximum:raise ValueError("full read extent")
        if amount!=before.st_size or stamp(before)!=stamp(os.fstat(fds[-1])) or stamp(before)!=stamp(os.stat(path.name,dir_fd=fds[-2],follow_symlinks=False)):raise ValueError("file identity changed")
        return b"".join(data),before
    finally:
        for fd in reversed(fds):os.close(fd)
def dump(path,value):
    raw=(json.dumps(value,indent=2,sort_keys=True)+"\n").encode()
    fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
    try:
        view=memoryview(raw)
        while view:
            count=os.write(fd,view)
            if count<=0:raise OSError("short write")
            view=view[count:]
        os.fsync(fd)
    finally:os.close(fd)
    if read(path)[0]!=raw:raise ValueError("durable full readback differs")
    return pin(raw)
def git(root,*args):
    return subprocess.check_output(["git","--no-replace-objects","-C",str(root),*args],timeout=30,
        env={**os.environ,"GIT_NO_LAZY_FETCH":"1","GIT_ALLOW_PROTOCOL":"","GIT_TERMINAL_PROMPT":"0"})
def identity(root):
    commit=git(root,"rev-parse","HEAD").decode().strip()
    tree=git(root,"rev-parse","HEAD^{tree}").decode().strip()
    if commit!=os.environ["GITHUB_SHA"] or git(root,"status","--porcelain")!=b"":raise ValueError("observer checkout identity differs")
    files={}
    for row in git(root,"ls-tree","-r","-z","HEAD").split(b"\0"):
        if not row:continue
        metadata,name=row.split(b"\t",1);mode,kind,oid=metadata.decode().split();name=name.decode()
        if mode!="100644" or kind!="blob" or name not in PATHS:raise ValueError("observer tracked domain differs")
        raw,st=read(root/name);actual=hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()
        if actual!=oid or stat.S_IMODE(st.st_mode)!=0o644:raise ValueError("observer complete Git bytes/mode differ")
        files[name]={**pin(raw),"git_blob":actual,"mode":stat.S_IMODE(st.st_mode)}
    if set(files)!=PATHS:raise ValueError("observer exact five-file set differs")
    if {k:files[".github/scripts/read_d9d_original_artifact.py"][k] for k in ("bytes","sha256")}!=READER_PIN:raise ValueError("fixed reader pin differs")
    return {"commit":commit,"tree":tree,"files":files}
def prepare(args):
    args.root.mkdir(mode=0o700)
    value={"schema":"hepta.D9d.original-artifact-ci-preparation.v1","observer":identity(args.observer),
           "case":args.case,"head":HEAD,"tree":TREE,"reader_limit_seconds":300,
           "cleanup_limit_seconds":3,"native_executed":False,"original_gate_retried":False}
    dump(args.root/"prepare.json",value);print(json.dumps({"prepared":True,"case":args.case}),flush=True)
def finish(args):
    result={"schema":"hepta.D9d.original-artifact-ci-terminal.v1","passed":False,
        "returncode":args.returncode,"case":args.case,"head":HEAD,"tree":TREE,
        "reader_limit_seconds":300,"cleanup_limit_seconds":3,"native_executed":False,
        "original_gate_retried":False,"whole_cold_qualified":False}
    try:
        before=parse(read(args.root/"prepare.json")[0])
        if before["observer"]!=identity(args.observer) or before["case"]!=args.case:raise ValueError("observer source identity changed")
        if args.returncode!=0:raise ValueError("actual reader returncode "+str(args.returncode))
        output=args.root/"readback"
        if (output/"failure.json").exists() or any("late" in x.name.lower() for x in output.iterdir()):raise ValueError("reader failure or late marker present")
        raw,_=read(output/"report.json");report=parse(raw)
        if (report["status"]!="COMPLETE_TRANSPORT_READBACK" or report["head"]!=HEAD
            or report["source_input_public"]["case"]!=args.case or report["reader"]!=READER_PIN
            or report["native_executed"] is not False or report["original_gate_retried"] is not False
            or report["whole_cold_qualified"] is not False or not 0<report["elapsed_seconds"]<=300):
            raise ValueError("actual complete original artifact reader scope differs")
        logs={}
        for name in ("stdout","stderr"):
            body,_=read(args.root/("reader."+name),16<<20);logs[name]=pin(body)
            if name=="stdout":
                rows=body.splitlines()
                if not rows:raise ValueError("missing complete reader terminal")
                terminal=parse(rows[-1])
        if terminal["status"]!="COMPLETE_TRANSPORT_READBACK" or terminal["sha256"]!=pin(raw)["sha256"] or terminal["bytes"]!=len(raw):raise ValueError("captured terminal and report differ")
        elapsed=time.monotonic_ns()-args.start_ns
        if not 0<=elapsed<=300_000_000_000:raise TimeoutError("full observer admission exceeded 300 seconds")
        result.update(passed=True,output_complete=True,elapsed_ns=elapsed,report=pin(raw),logs=logs,
                      original_failed_job=report["source_input_public"]["original_failed_job"]["id"],
                      artifact=report["artifacts"][0]["zip"],physical_phase_export=report["physical_phase_export"])
    except BaseException as error:
        result.update(passed=False,status="HOLD",error_type=type(error).__name__,error=str(error),
                      elapsed_ns=time.monotonic_ns()-args.start_ns)
    dump(args.root/"terminal-admission.json",result)
    if time.monotonic_ns()-args.start_ns>300_000_000_000:
        dump(args.root/"late-admission.json",{"passed":False,"elapsed_ns":time.monotonic_ns()-args.start_ns})
        raise TimeoutError("durable observer admission exceeded 300 seconds")
    print(json.dumps(result,sort_keys=True),flush=True)
    if time.monotonic_ns()-args.start_ns>300_000_000_000:
        dump(args.root/"late-after-output.json",{"passed":False,"elapsed_ns":time.monotonic_ns()-args.start_ns})
        raise TimeoutError("flushed observer admission exceeded 300 seconds")
    if not result["passed"]:raise SystemExit(1)
def main():
    if not sys.flags.isolated or not sys.dont_write_bytecode or sys.flags.optimize:raise ValueError("isolated unoptimized Python required")
    p=argparse.ArgumentParser();p.add_argument("action",choices=("prepare","finish"))
    p.add_argument("--root",type=pathlib.Path,required=True);p.add_argument("--observer",type=pathlib.Path,required=True)
    p.add_argument("--case",choices=("formal","verified","core"),required=True)
    p.add_argument("--returncode",type=int);p.add_argument("--start-ns",type=int)
    a=p.parse_args()
    for path in (a.root,a.observer):
        if not path.is_absolute() or ".." in path.parts:raise ValueError("absolute private roots required")
    if a.action=="prepare":prepare(a)
    else:
        if a.returncode is None or a.start_ns is None:raise ValueError("actual terminal inputs required")
        finish(a)
if __name__=="__main__":main()
