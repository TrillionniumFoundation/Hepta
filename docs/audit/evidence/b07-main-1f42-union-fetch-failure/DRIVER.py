import ast,hashlib,json,os,pathlib,subprocess,sys,time,traceback
spec=json.load(sys.stdin)
base=pathlib.Path(spec["root"]); src=base/"Hepta"; ev=base/"preparation-v1"
base.mkdir(mode=0o755); ev.mkdir(); os.umask(0o022)
(ev/"DRIVER.py").write_text(spec.pop("driver_source"),encoding="utf-8")
(ev/"INPUTS.json").write_text(json.dumps(spec,sort_keys=True,indent=2)+"\n")
commands=[]
def run(argv, cwd=None, allowed=(0,)):
    n=len(commands); start=time.monotonic(); p=subprocess.run(argv,cwd=cwd,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    so=ev/(str(n).zfill(2)+".stdout"); se=ev/(str(n).zfill(2)+".stderr")
    so.write_bytes(p.stdout); se.write_bytes(p.stderr)
    commands.append({"argv":list(map(str,argv)),"cwd":str(cwd) if cwd else None,"returncode":p.returncode,"seconds":time.monotonic()-start,"stdout":str(so),"stdout_sha256":hashlib.sha256(p.stdout).hexdigest(),"stderr":str(se),"stderr_sha256":hashlib.sha256(p.stderr).hexdigest()})
    if p.returncode not in allowed: raise RuntimeError("command failed: "+str(argv))
    return p.stdout
def git(*args, root=None): return run(["git","-C",str(root or src),*args])
def pin(raw): return {"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),"git_blob":hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()}
def snapshot(label):
    paths=git("ls-files","-z").decode().split("\0"); out={p:hashlib.sha256((src/p).read_bytes()).hexdigest() for p in paths if p}
    raw=(json.dumps(out,sort_keys=True,indent=2)+"\n").encode(); (ev/(label+".json")).write_bytes(raw)
    return {"path":str(ev/(label+".json")),"files":len(out),"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}
result={"schema":"hepta.audit.b07-public-union-source-preparation.v1","status":"FAILED","qualification_run":False,"old_unknown_preparation_replayed":False,"source_branch_moved":False}
try:
    original=pathlib.Path(spec["original"])
    assert git("rev-parse","HEAD",root=original).decode().strip()==spec["b07"]
    assert not git("status","--porcelain=v1","--untracked-files=no",root=original)
    run(["git","clone","--shared","--no-checkout",str(original),str(src)])
    git("remote","set-url","origin","https://github.com/TrillionniumFoundation/Hepta.git")
    git("fetch","--no-tags","origin",spec["main"],spec["b07"],spec["evidence"])
    git("checkout","--detach",spec["main"])
    result["main_before"]=snapshot("main-before")
    written={}
    for row in spec["files"]:
        raw=git("show",row["source_ref"]+":"+row["source_path"])
        ident=pin(raw)
        assert ident["git_blob"]==row["git_blob"],row["path"]
        if "sha256" in row: assert ident["sha256"]==row["sha256"] and len(raw)==row["bytes"]
        path=src/row["path"];path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(raw);path.chmod(0o644)
        if path.suffix==".py": ast.parse(raw,filename=str(path))
        written[row["path"]]=ident
    before=pin((src/"docs/HIA_SELFHOST_CORE_SUPPORT.json").read_bytes())
    run([sys.executable,"-B","tools/generate_hia_selfhost_contract.py"],cwd=src)
    run([sys.executable,"-B","tools/generate_hia_selfhost_contract.py","--check"],cwd=src)
    paths=[r["path"] for r in spec["files"]]+["docs/HIA_SELFHOST_CORE_SUPPORT.json"]
    git("add","--",*paths);git("diff","--cached","--check")
    changed=git("diff","--cached","--name-only").decode().splitlines()
    assert set(changed)==set(paths),changed
    diff=git("diff","--cached","--binary");(ev/"SOURCE.diff").write_bytes(diff)
    contractdiff=git("diff","--cached","--","docs/HIA_SELFHOST_CORE_SUPPORT.json");(ev/"CONTRACT.diff").write_bytes(contractdiff)
    for p in paths:
        ident=pin((src/p).read_bytes())
        if p in written: assert ident==written[p]
        written[p]=ident
    result.update(status="SOURCE_PREPARED_NOT_QUALIFIED",head=git("rev-parse","HEAD").decode().strip(),tree=git("write-tree").decode().strip(),source_after=snapshot("source-after"),files=written,changed_paths=changed,contract_before=before,contract_after=written["docs/HIA_SELFHOST_CORE_SUPPORT.json"],diff=pin(diff),contract_diff=pin(contractdiff),python=sys.version)
    assert not git("status","--porcelain=v1","--untracked-files=no",root=original)
    assert git("rev-parse","HEAD",root=original).decode().strip()==spec["b07"]
except BaseException as e:
    result["error"]={"type":type(e).__name__,"message":str(e),"traceback":traceback.format_exc()}
finally:
    result["commands"]=commands
    raw=(json.dumps(result,sort_keys=True,indent=2)+"\n").encode();(ev/"RESULT.json").write_bytes(raw)
    print(json.dumps({"status":result["status"],"result":str(ev/"RESULT.json"),"result_sha256":hashlib.sha256(raw).hexdigest(),"bytes":len(raw),"tree":result.get("tree"),"error":result.get("error")},sort_keys=True),flush=True)
if result["status"]!="SOURCE_PREPARED_NOT_QUALIFIED":sys.exit(1)
