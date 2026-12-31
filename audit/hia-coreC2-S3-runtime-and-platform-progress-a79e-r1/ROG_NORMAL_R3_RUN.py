import hashlib,json,os,pathlib,signal,stat,subprocess,sys,time,traceback
P=pathlib.Path
d=json.loads(sys.stdin.buffer.read()); root=P(d["root"]); root.mkdir(mode=0o700)
os.umask(0o022)
start=time.monotonic(); deadline=start+180
report={"schema":"hepta.audit.core-C2-normal-clone-mode-admission.v1","status":"FAIL","commands":[],"closure":[],"project_execution":False,"source_qualified":False}
def need(ok,msg):
    if not ok: raise RuntimeError(msg)
def tick(): need(time.monotonic()<deadline,"metadata 180 second deadline")
def save(name,raw):
    p=root/name
    with p.open("xb") as f: f.write(raw);f.flush();os.fsync(f.fileno())
    return {"path":str(p),"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}
def ident(st): return [st.st_dev,st.st_ino,st.st_mode,st.st_size,st.st_nlink,st.st_uid,st.st_gid,st.st_mtime_ns,st.st_ctime_ns]
def regular(p):
    tick(); a=p.lstat()
    need(stat.S_ISREG(a.st_mode) and a.st_nlink==1 and a.st_uid==os.getuid(),"not independent regular owned file: "+str(p))
    raw=p.read_bytes(); need(ident(p.lstat())==ident(a),"file identity changed: "+str(p))
    return raw,ident(a)
def tree(rootdir):
    rows=[]
    for parent,dirs,files in os.walk(rootdir,followlinks=False):
        for name in dirs:
            p=P(parent)/name
            need(not p.is_symlink() and p.is_dir(),"nonregular directory: "+str(p))
        for name in files:
            p=P(parent)/name; raw,key=regular(p)
            rows.append({"path":p.relative_to(rootdir).as_posix(),"identity":key,"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),"git_blob":hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()})
    return sorted(rows,key=lambda x:x["path"])
env={"HOME":os.environ["HOME"],"PATH":"/usr/bin:/bin","LANG":"C","LC_ALL":"C","GIT_CONFIG_NOSYSTEM":"1","GIT_OPTIONAL_LOCKS":"0"}
def run(args,label):
    tick(); argv=["/usr/bin/git","-c","core.hooksPath=/dev/null","-c","core.fsmonitor=false",*args]
    before=time.monotonic(); p=subprocess.Popen(argv,env=env,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,start_new_session=True)
    try: out,err=p.communicate(timeout=min(120,max(.001,deadline-time.monotonic())))
    except subprocess.TimeoutExpired:
        os.killpg(p.pid,signal.SIGKILL); out,err=p.communicate(timeout=3)
        save(label+".stdout",out);save(label+".stderr",err);raise
    report["commands"].append({"argv":argv,"returncode":p.returncode,"elapsed_s":time.monotonic()-before,"stdout":save(label+".stdout",out),"stderr":save(label+".stderr",err)})
    need(p.returncode==0,label+": "+err[-2000:].decode(errors="replace"))
    return out
before_donor=None; before_source=None
try:
    need(tuple(sys.version_info[:3])==(3,14,4),"original formal Python 3.14 profile")
    donor=P(d["donor"]); source=root/"source"
    need(donor.resolve()==donor and root.resolve()==root,"noncanonical path")
    rowsraw,rowsident=regular(P(d["rows_path"]))
    need(len(rowsraw)==d["rows"]["bytes"] and hashlib.sha256(rowsraw).hexdigest()==d["rows"]["sha256"],"complete rows identity")
    expected=json.loads(rowsraw); need(len(expected)==7303 and sum(x["bytes"] for x in expected)==296144282,"whole source totals")
    expectedmap={x["path"]:x for x in expected};need(len(expectedmap)==7303,"duplicate source path")
    before_donor=tree(donor)
    need(run(["-C",str(donor),"rev-parse","HEAD"],"donor-head").strip().decode()==d["head"],"donor head")
    fs=os.statvfs(root);need(fs.f_bavail*fs.f_frsize>=3*1024**3,"clone storage capacity under 3GiB")
    run(["clone","--local","--no-hardlinks","--no-checkout",str(donor),str(source)],"clone")
    run(["-C",str(source),"checkout","--detach",d["head"]],"checkout-C2")
    need(not (source/".git/objects/info/alternates").exists(),"shared object alternates")
    need(run(["-C",str(source),"rev-parse","HEAD^{tree}"],"tree-C2").strip().decode()==d["tree"],"Core tree")
    raw=run(["-C",str(source),"cat-file","commit",d["head"]],"raw-actual-C2")
    need(len(raw)==d["raw"]["bytes"] and hashlib.sha256(raw).hexdigest()==d["raw"]["sha256"],"actual commit raw")
    need(hashlib.sha1(b"commit "+str(len(raw)).encode()+b"\0"+raw).hexdigest()==d["head"],"commit identity")
    need([x[7:].decode() for x in raw.split(b"\n\n",1)[0].splitlines() if x.startswith(b"parent ")]==d["parents"],"sole parent")
    report["raw_commit"]=save("RAW_COMMIT.bin",raw)
    before_source=tree(source)
    workrows=[x for x in before_source if not x["path"].startswith(".git/")]
    need({x["path"] for x in workrows}==set(expectedmap),"exact whole source path set")
    for row in workrows:
        exp=expectedmap[row["path"]]
        need({k:row[k] for k in ("path","bytes","sha256","git_blob")}=={k:exp[k] for k in ("path","bytes","sha256","git_blob")},"whole source bytes "+row["path"])
        need(stat.S_IMODE(row["identity"][2])==int(exp["mode"],8)&0o7777,"whole source mode "+row["path"])
    need(not run(["-C",str(source),"status","--porcelain=v1","-z","--untracked-files=all"],"status-C2"),"source dirty")
    run(["-C",str(source),"fsck","--full","--no-reflogs"],"fsck-C2")
    report["shallow"]=run(["-C",str(source),"rev-parse","--is-shallow-repository"],"shallow-C2").decode().strip()
    shallow=source/".git/shallow"
    report["shallow_boundaries"]=shallow.read_text().splitlines() if shallow.exists() else []
    report["full_history_claim"]=False
    need(tree(source)==before_source,"source or Git changed across read-only controls")
    report["whole_source_record"]=save("SOURCE_BEFORE_AFTER.json",(json.dumps(before_source,sort_keys=True,indent=2)+"\n").encode())
    report.update({"head":d["head"],"tree":d["tree"],"source":str(source),"files":len(workrows),"bytes":sum(x["bytes"] for x in workrows),"mode_counts":{m:sum(stat.S_IMODE(x["identity"][2])==int(m,8) for x in workrows) for m in ("0644","0755")},"status":"PASS"})
except BaseException as e:
    report["error"]={"type":type(e).__name__,"message":str(e)}
    save("TRACEBACK.txt",traceback.format_exc().encode())
finally:
    if before_donor is not None:
        try:
            need(tree(P(d["donor"]))==before_donor,"frozen donor changed")
            report["donor_before_after"]=save("DONOR_BEFORE_AFTER.json",(json.dumps(before_donor,sort_keys=True,indent=2)+"\n").encode())
        except BaseException as e: report["closure"].append(str(e))
    report["elapsed_s"]=time.monotonic()-start
    if report["closure"] or report["elapsed_s"]>=180: report["status"]="FAIL"
    p=save("REPORT.json",(json.dumps(report,sort_keys=True,indent=2)+"\n").encode())
    print(json.dumps({"status":report["status"],"report":p,"source":report.get("source"),"head":report.get("head"),"source_modes":report.get("mode_counts"),"closure":report["closure"],"error":report.get("error")},sort_keys=True),flush=True)
sys.exit(0 if report["status"]=="PASS" else 1)
